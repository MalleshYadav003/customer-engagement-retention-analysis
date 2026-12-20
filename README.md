# Customer Engagement & Product Utilization Analytics for Retention Strategy

## Project overview
This project analyzes customer engagement and product utilization to understand their relationship with bank customer churn. It includes a processed dataset, transparent derived indicators, and a Streamlit dashboard.

## Dataset
- Source file: `European_Bank.csv` (provided for this project)
- Processed file: `processed_customer_engagement.csv`
- Rows after exact-duplicate removal: 10,000
- Customer ID duplicates: 0
- Missing values in the original columns: 0
- Target: `Exited` (1 = customer exited, 0 = retained)

The uploaded dataset includes a `Year` column in addition to the columns listed in the project brief. It is preserved in the processed output.

## Derived columns
- `EngagementProfile`: mutually exclusive rule-based customer profile.
- `ProductDepthBand`: 1 product, 2 products, or 3-4 products.
- `HighBalanceFlag`: balance at or above the dataset's 75th percentile.
- `HighSalaryFlag`: estimated salary at or above the dataset's 75th percentile.
- `AtRiskPremiumCustomer`: inactive member with a balance at or above the dataset's 75th percentile.
- `SalaryBalanceMismatch`: high estimated salary (75th percentile or above) and balance below the dataset median.
- `RelationshipStrengthIndex`: 0-100 rule-based score; 50 points for active status and up to 50 points based on product count (maximum 4).
- `StickyCustomerFlag`: active member with at least 2 products.

Thresholds are calculated from the supplied dataset and should not be interpreted as universal banking standards. Product count is only a proxy for product depth because individual product types are not included.

## Engagement profile rules
1. Active engaged (2+ products): active member with 2 or more products.
2. Active low-product (1 product): active member with exactly 1 product.
3. Inactive high-balance: inactive member with balance at or above the dataset's 75th percentile.
4. Inactive disengaged: all other inactive members.

## Run locally
1. Install Python 3.9 or newer.
2. Place `app.py`, `requirements.txt`, and `processed_customer_engagement.csv` in the same folder.
3. Install dependencies:
   ```bash
   pip install -r requirements.txt
   ```
4. Start the dashboard:
   ```bash
   streamlit run app.py
   ```

## Deploy on Streamlit Community Cloud
1. Push these files to a GitHub repository.
2. Open Streamlit Community Cloud and connect your GitHub account.
3. Select the repository and branch.
4. Set the main file path to `app.py`.
5. Deploy.

## GitHub upload checklist
- `app.py`
- `requirements.txt`
- `processed_customer_engagement.csv`
- `README.md`
- `data_dictionary.md`
- `research_summary.md`

## Important privacy note
The dataset contains customer identifiers and surnames. Do not make customer-level identifiable data publicly available unless you have permission. For a public GitHub repository, remove `CustomerId` and `Surname` or make the repository private. This project output retains them to support your local analysis; create an anonymized copy before public sharing.

## Limitations
- The dataset is observational; relationships do not prove causation.
- `Exited` is a historical churn label, not a live prediction.
- No transaction frequency, digital login, product category, or customer-contact history is provided.
- The relationship score is a transparent analytical index, not a validated credit or churn model.
