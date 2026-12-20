from pathlib import Path
import numpy as np
import pandas as pd
from sklearn.compose import ColumnTransformer
from sklearn.ensemble import RandomForestClassifier
from sklearn.impute import SimpleImputer
from sklearn.metrics import classification_report, roc_auc_score
from sklearn.model_selection import train_test_split
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import OneHotEncoder


def load_processed_data(path: str) -> pd.DataFrame:
    file_path = Path(path)
    if file_path.suffix == ".parquet":
        return pd.read_parquet(file_path)
    if file_path.suffix in {".xlsx", ".xls"}:
        return pd.read_excel(file_path)
    return pd.read_csv(file_path)


def build_cohort_retention(
    df: pd.DataFrame,
    customer_col: str = "customer_id",
    order_date_col: str = "order_date",
) -> pd.DataFrame:
    """Monthly cohort retention table (values as percentages)."""
    tx = df[[customer_col, order_date_col]].dropna().copy()
    tx[order_date_col] = pd.to_datetime(tx[order_date_col])

    tx["order_month"] = tx[order_date_col].dt.to_period("M")
    tx["cohort_month"] = tx.groupby(customer_col)["order_month"].transform("min")
    tx["cohort_index"] = (tx["order_month"] - tx["cohort_month"]).apply(lambda x: x.n)

    cohort_counts = (
        tx.groupby(["cohort_month", "cohort_index"])[customer_col]
        .nunique()
        .unstack(fill_value=0)
    )
    cohort_sizes = cohort_counts.iloc[:, 0].replace(0, np.nan)
    retention = cohort_counts.divide(cohort_sizes, axis=0).round(4) * 100
    return retention


def compute_rfm_engagement(
    df: pd.DataFrame,
    customer_col: str = "customer_id",
    date_col: str = "order_date",
    revenue_col: str = "revenue",
    order_col: str | None = None,
) -> pd.DataFrame:
    """Customer-level RFM + composite engagement score (1-5 scale)."""
    data = df.copy()
    data[date_col] = pd.to_datetime(data[date_col])
    snapshot_date = data[date_col].max() + pd.Timedelta(days=1)

    agg_spec = {
        "recency_days": (date_col, lambda s: (snapshot_date - s.max()).days),
        "monetary": (revenue_col, "sum"),
    }
    if order_col and order_col in data.columns:
        agg_spec["frequency"] = (order_col, "nunique")
    else:
        agg_spec["frequency"] = (date_col, "count")

    rfm = data.groupby(customer_col).agg(**agg_spec).reset_index()

    rfm["r_score"] = pd.qcut(rfm["recency_days"], 5, labels=[5, 4, 3, 2, 1], duplicates="drop").astype(float)
    rfm["f_score"] = pd.qcut(rfm["frequency"].rank(method="first"), 5, labels=[1, 2, 3, 4, 5]).astype(float)
    rfm["m_score"] = pd.qcut(rfm["monetary"].rank(method="first"), 5, labels=[1, 2, 3, 4, 5]).astype(float)

    rfm["engagement_score"] = rfm[["r_score", "f_score", "m_score"]].mean(axis=1).round(2)
    return rfm


def train_churn_baseline(
    df: pd.DataFrame,
    target_col: str = "churned",
    drop_cols: list[str] | None = None,
) -> Pipeline:
    """Baseline churn classifier for customer-level processed tables."""
    drop_set = set(drop_cols or []) | {target_col}
    feature_cols = [c for c in df.columns if c not in drop_set]

    X = df[feature_cols]
    y = df[target_col].astype(int)

    num_cols = X.select_dtypes(include=[np.number]).columns.tolist()
    cat_cols = [c for c in X.columns if c not in num_cols]

    preprocessor = ColumnTransformer(
        transformers=[
            ("num", SimpleImputer(strategy="median"), num_cols),
            (
                "cat",
                Pipeline([
                    ("imputer", SimpleImputer(strategy="most_frequent")),
                    ("ohe", OneHotEncoder(handle_unknown="ignore")),
                ]),
                cat_cols,
            ),
        ]
    )

    clf = Pipeline([
        ("prep", preprocessor),
        ("model", RandomForestClassifier(n_estimators=300, random_state=42, class_weight="balanced")),
    ])

    X_train, X_test, y_train, y_test = train_test_split(
        X, y, test_size=0.2, random_state=42, stratify=y
    )
    clf.fit(X_train, y_train)

    probs = clf.predict_proba(X_test)[:, 1]
    preds = (probs >= 0.5).astype(int)
    print(f"ROC-AUC: {roc_auc_score(y_test, probs):.4f}")
    print(classification_report(y_test, preds, digits=3))
    return clf


if __name__ == "__main__":
    # Replace with your processed file path in data/processed/
    processed_path = "data/processed/customer_engagement_processed.csv"
    df = load_processed_data(processed_path)
    print("Shape:", df.shape)
    print("Columns:", list(df.columns))

    # Branch A: Transaction-level processed data
    if {"customer_id", "order_date"}.issubset(df.columns):
        retention = build_cohort_retention(df)
        print("\nCohort Retention (%):\n", retention.head())
        if "revenue" in df.columns:
            rfm = compute_rfm_engagement(df)
            print("\nRFM Sample:\n", rfm.head())

    # Branch B: Customer-level table with a churn/retention target
    if "churned" in df.columns:
        train_churn_baseline(df, target_col="churned", drop_cols=["customer_id"])
