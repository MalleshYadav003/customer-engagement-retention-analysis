import streamlit as st
import pandas as pd
import plotly.express as px
from pathlib import Path

st.set_page_config(page_title="Customer Engagement & Retention", page_icon="📊", layout="wide")

st.title("Customer Engagement & Product Utilization Analytics")
st.caption("Retention strategy dashboard | MBA Business Analytics project")

@st.cache_data
def load_data(uploaded_file=None):
    if uploaded_file is not None:
        return pd.read_csv(uploaded_file)
    candidates = [
        Path("mallesh.project.csv"),
        Path("data/mallesh.project.csv"),
        Path("customer_engagement.csv"),
        Path("data/customer_engagement.csv"),
    ]
    for path in candidates:
        if path.exists():
            return pd.read_csv(path)
    return None

uploaded = st.sidebar.file_uploader("Upload customer CSV (optional)", type=["csv"])
df = load_data(uploaded)

if df is None:
    st.warning("Dataset not found. Add mallesh.project.csv to the repository root, or upload your CSV using the sidebar.")
    st.stop()

# Normalize column names for matching, while preserving original names for display.
normalized = {str(c).strip().lower().replace(" ", "").replace("_", ""): c for c in df.columns}

def find_col(*names):
    for name in names:
        key = name.lower().replace(" ", "").replace("_", "")
        if key in normalized:
            return normalized[key]
    return None

churn_col = find_col("Exited", "Churn", "IsChurned", "Attrition")
country_col = find_col("Geography", "Country")
gender_col = find_col("Gender")
age_col = find_col("Age")
products_col = find_col("NumOfProducts", "NumberOfProducts", "ProductCount")
active_col = find_col("IsActiveMember", "ActiveMember", "IsActive")
balance_col = find_col("Balance")
salary_col = find_col("EstimatedSalary", "Salary")
engagement_col = find_col("EngagementProfile", "Engagement")
depth_col = find_col("ProductDepthBand", "ProductDepth")
relationship_col = find_col("RelationshipStrengthIndex", "RelationshipStrength")
risk_col = find_col("AtRiskPremiumCustomer", "AtRiskCustomer")

if churn_col is None:
    st.error("A churn column was not found. Expected one of: Exited, Churn, IsChurned, Attrition.")
    st.write("Columns found:", list(df.columns))
    st.stop()

def as_binary(series):
    if pd.api.types.is_numeric_dtype(series):
        return pd.to_numeric(series, errors="coerce").fillna(0).astype(int).clip(0, 1)
    mapping = {"yes": 1, "true": 1, "churned": 1, "exited": 1, "left": 1,
               "no": 0, "false": 0, "retained": 0, "active": 0, "stayed": 0}
    return series.astype(str).str.strip().str.lower().map(mapping)

data = df.copy()
data["_churn"] = as_binary(data[churn_col])
if data["_churn"].isna().all():
    st.error(f"Could not interpret values in '{churn_col}' as churn/no-churn. Check the dataset values.")
    st.write(df[churn_col].value_counts(dropna=False))
    st.stop()
data["_churn"] = data["_churn"].fillna(0).astype(int)

st.sidebar.header("Dashboard filters")
filtered = data.copy()

for col, label in [(country_col, "Country"), (gender_col, "Gender"), (engagement_col, "Engagement profile"), (depth_col, "Product depth")]:
    if col:
        options = sorted(filtered[col].dropna().astype(str).unique().tolist())
        chosen = st.sidebar.multiselect(label, options, default=options)
        filtered = filtered[filtered[col].astype(str).isin(chosen)]

if age_col:
    ages = pd.to_numeric(filtered[age_col], errors="coerce").dropna()
    if not ages.empty:
        lo, hi = int(ages.min()), int(ages.max())
        if lo < hi:
            selected_age = st.sidebar.slider("Age range", lo, hi, (lo, hi))
            filtered = filtered[pd.to_numeric(filtered[age_col], errors="coerce").between(*selected_age)]

if filtered.empty:
    st.info("No records match the selected filters.")
    st.stop()

total = len(filtered)
churned = int(filtered["_churn"].sum())
retained = total - churned
churn_rate = churned / total * 100

c1, c2, c3, c4 = st.columns(4)
c1.metric("Customers", f"{total:,}")
c2.metric("Churned", f"{churned:,}")
c3.metric("Retained", f"{retained:,}")
c4.metric("Churn rate", f"{churn_rate:.1f}%")

tab1, tab2, tab3, tab4, tab5 = st.tabs([
    "Overview", "Engagement", "Product utilization", "Churn drivers", "At-risk customers"
])

with tab1:
    left, right = st.columns(2)
    with left:
        status = pd.DataFrame({"Status": ["Retained", "Churned"], "Customers": [retained, churned]})
        st.plotly_chart(px.pie(status, names="Status", values="Customers", hole=0.48, title="Customer retention split"), use_container_width=True)
    with right:
        if country_col:
            by_country = filtered.groupby(country_col, dropna=False)["_churn"].agg(["count", "sum"]).reset_index()
            by_country["Churn rate (%)"] = by_country["sum"] / by_country["count"] * 100
            st.plotly_chart(px.bar(by_country, x=country_col, y="Churn rate (%)", title="Churn rate by country", text_auto=".1f"), use_container_width=True)
        else:
            st.info("Country column not available.")
    st.subheader("Dataset preview")
    st.dataframe(filtered.head(20), use_container_width=True, hide_index=True)

with tab2:
    left, right = st.columns(2)
    with left:
        if engagement_col:
            counts = filtered[engagement_col].fillna("Unknown").astype(str).value_counts().rename_axis("Engagement profile").reset_index(name="Customers")
            st.plotly_chart(px.bar(counts, x="Engagement profile", y="Customers", title="Customers by engagement profile"), use_container_width=True)
        else:
            st.info("EngagementProfile column not found.")
    with right:
        if active_col:
            active = pd.to_numeric(filtered[active_col], errors="coerce")
            labels = active.map({1: "Active", 0: "Inactive"}).fillna("Unknown").value_counts().rename_axis("Membership").reset_index(name="Customers")
            st.plotly_chart(px.pie(labels, names="Membership", values="Customers", hole=.4, title="Active vs inactive members"), use_container_width=True)
        else:
            st.info("Active-member column not found.")
    if relationship_col and engagement_col:
        st.plotly_chart(px.box(filtered, x=engagement_col, y=relationship_col, color=engagement_col, title="Relationship strength by engagement profile"), use_container_width=True)

with tab3:
    left, right = st.columns(2)
    with left:
        if products_col:
            product_counts = filtered[products_col].value_counts().sort_index().rename_axis("Number of products").reset_index(name="Customers")
            st.plotly_chart(px.bar(product_counts, x="Number of products", y="Customers", title="Customer count by number of products"), use_container_width=True)
        else:
            st.info("Product-count column not found.")
    with right:
        if depth_col:
            depth_counts = filtered[depth_col].fillna("Unknown").astype(str).value_counts().rename_axis("Product depth").reset_index(name="Customers")
            st.plotly_chart(px.pie(depth_counts, names="Product depth", values="Customers", hole=.4, title="Product depth distribution"), use_container_width=True)
        else:
            st.info("ProductDepthBand column not found.")
    if products_col:
        temp = filtered.copy()
        temp["_product_count"] = pd.to_numeric(temp[products_col], errors="coerce")
        summary = temp.groupby("_product_count")["_churn"].agg(["count", "sum"]).reset_index()
        summary["Churn rate (%)"] = summary["sum"] / summary["count"] * 100
        st.plotly_chart(px.bar(summary, x="_product_count", y="Churn rate (%)", title="Churn rate by product count", text_auto=".1f"), use_container_width=True)

with tab4:
    left, right = st.columns(2)
    with left:
        if gender_col:
            gender = filtered.groupby(gender_col)["_churn"].agg(["count", "sum"]).reset_index()
            gender["Churn rate (%)"] = gender["sum"] / gender["count"] * 100
            st.plotly_chart(px.bar(gender, x=gender_col, y="Churn rate (%)", title="Churn rate by gender", text_auto=".1f"), use_container_width=True)
        else:
            st.info("Gender column not found.")
    with right:
        if age_col:
            temp = filtered.copy()
            temp["_age"] = pd.to_numeric(temp[age_col], errors="coerce")
            temp = temp.dropna(subset=["_age"])
            if not temp.empty:
                temp["Age group"] = pd.cut(temp["_age"], bins=[0, 25, 35, 45, 55, 65, 120], labels=["18–25", "26–35", "36–45", "46–55", "56–65", "65+"], include_lowest=True)
                age_summary = temp.groupby("Age group", observed=False)["_churn"].agg(["count", "sum"]).reset_index()
                age_summary["Churn rate (%)"] = age_summary["sum"] / age_summary["count"].replace(0, pd.NA) * 100
                st.plotly_chart(px.bar(age_summary, x="Age group", y="Churn rate (%)", title="Churn rate by age group", text_auto=".1f"), use_container_width=True)
        else:
            st.info("Age column not found.")
    if balance_col:
        if salary_col:
            st.plotly_chart(px.scatter(filtered, x=balance_col, y=salary_col, color=filtered["_churn"].astype(str), title="Balance vs estimated salary", labels={"color": "Churn (1=yes)"}), use_container_width=True)
        else:
            st.plotly_chart(px.histogram(filtered, x=balance_col, color=filtered["_churn"].astype(str), title="Balance distribution by churn status"), use_container_width=True)

with tab5:
    st.subheader("At-risk customer review")
    if risk_col:
        risk_flag = as_binary(filtered[risk_col]).fillna(0).astype(int)
        risk_data = filtered[risk_flag == 1].copy()
        st.metric("Flagged at-risk customers", f"{len(risk_data):,}")
    elif active_col and balance_col:
        active_flag = pd.to_numeric(filtered[active_col], errors="coerce").fillna(0)
        balance = pd.to_numeric(filtered[balance_col], errors="coerce")
        threshold = balance.quantile(.75)
        risk_data = filtered[(active_flag == 0) & (balance >= threshold)].copy()
        st.metric("Potentially at-risk customers", f"{len(risk_data):,}")
        st.caption("Fallback definition: inactive customers with balances in the top 25% of the filtered dataset. This is an analytical flag, not a validated prediction.")
    else:
        risk_data = filtered.iloc[0:0].copy()
        st.info("At-risk analysis requires AtRiskPremiumCustomer, or both IsActiveMember and Balance.")
    if not risk_data.empty:
        show_cols = [c for c in [country_col, gender_col, age_col, balance_col, products_col, active_col, relationship_col, churn_col] if c]
        st.dataframe(risk_data[show_cols].head(500), use_container_width=True, hide_index=True)
        st.download_button("Download at-risk customer list", risk_data[show_cols].to_csv(index=False).encode("utf-8"), "at_risk_customers.csv", "text/csv")
    else:
        st.caption("No customers are currently flagged in this filtered selection.")

st.divider()
st.subheader("Export filtered data")
st.download_button("Download filtered dataset", filtered.drop(columns=["_churn"], errors="ignore").to_csv(index=False).encode("utf-8"), "filtered_customer_data.csv", "text/csv")
st.caption("This dashboard describes historical patterns and associations. It does not forecast future churn. Remove direct identifiers before publishing customer data.")
