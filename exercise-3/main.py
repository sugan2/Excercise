import pandas as pd

# 1. Create sample raw orders data (includes duplicate OrderIDs and different dates/statuses)
raw_data = [
    {"OrderID": "ORD-101", "OrderDate": "2026-01-05", "UpdatedAt": "2026-01-05 09:00:00", "ValidationStatus": "Failed"},
    {"OrderID": "ORD-101", "OrderDate": "2026-01-05", "UpdatedAt": "2026-01-05 14:30:00", "ValidationStatus": "Passed"},  # Latest for ORD-101
    {"OrderID": "ORD-102", "OrderDate": "2026-01-12", "UpdatedAt": "2026-01-12 11:15:00", "ValidationStatus": "Failed"},
    {"OrderID": "ORD-103", "OrderDate": "2026-01-20", "UpdatedAt": "2026-01-20 08:00:00", "ValidationStatus": "Passed"},
    {"OrderID": "ORD-103", "OrderDate": "2026-01-20", "UpdatedAt": "2026-01-20 16:45:00", "ValidationStatus": "Failed"},  # Latest for ORD-103
    {"OrderID": "ORD-201", "OrderDate": "2026-02-03", "UpdatedAt": "2026-02-03 10:00:00", "ValidationStatus": "Failed"},
    {"OrderID": "ORD-202", "OrderDate": "2026-02-14", "UpdatedAt": "2026-02-14 12:00:00", "ValidationStatus": "Passed"},
    {"OrderID": "ORD-203", "OrderDate": "2026-02-19", "UpdatedAt": "2026-02-19 15:20:00", "ValidationStatus": "Passed"},
    {"OrderID": "ORD-204", "OrderDate": "2026-02-25", "UpdatedAt": "2026-02-25 17:10:00", "ValidationStatus": "Failed"},
]

df = pd.DataFrame(raw_data)

# Convert timestamps and dates to proper datetime types
df["UpdatedAt"] = pd.to_datetime(df["UpdatedAt"])
df["OrderDate"] = pd.to_datetime(df["OrderDate"])

# 2. Power Query equivalent: Sort latest first by UpdatedAt, then keep first per OrderID
df_deduped = (
    df.sort_values(by="UpdatedAt", ascending=False)
      .drop_duplicates(subset=["OrderID"], keep="first")
      .sort_values(by="OrderDate")
      .reset_index(drop=True)
)

print("--- DEDUPLICATED ORDERS (LATEST RECORD KEPT) ---")
print(df_deduped)
print()

# 3. DAX measure equivalent: % of orders failing validation by month
df_deduped["Month"] = df_deduped["OrderDate"].dt.to_period("M").astype(str)
df_deduped["IsFailed"] = (df_deduped["ValidationStatus"] == "Failed").astype(int)

monthly_summary = (
    df_deduped.groupby("Month", as_index=False)
    .agg(
        TotalOrders=("OrderID", "nunique"),
        FailedOrders=("IsFailed", "sum"),
    )
)
monthly_summary["PctFailingValidation"] = (
    monthly_summary["FailedOrders"] / monthly_summary["TotalOrders"] * 100
).round(1)

print("--- MONTHLY VALIDATION FAILURE % ---")
print(monthly_summary)

# Save outputs to CSV files inside your PyCharm project folder
df_deduped.drop(columns=["Month", "IsFailed"]).to_csv("cleaned_orders.csv", index=False)
monthly_summary.to_csv("monthly_validation_summary.csv", index=False)