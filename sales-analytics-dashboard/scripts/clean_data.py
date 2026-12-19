"""Step 1: clean the raw sales file and build a star schema for SQL and Power BI."""
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]


def clean(raw: pd.DataFrame) -> tuple[pd.DataFrame, dict]:
    log = {"rows_raw": len(raw)}
    df = raw.copy()
    df.columns = [c.strip() for c in df.columns]
    for c in df.columns:
        if df[c].dtype == object or pd.api.types.is_string_dtype(df[c]):
            df[c] = df[c].astype("string").str.strip()
    df["Region"] = df["Region"].str.title()
    before = len(df); df = df.drop_duplicates(subset="Order ID"); log["duplicates_removed"] = before - len(df)
    df["Order Date"] = pd.to_datetime(df["Order Date"], format="mixed", dayfirst=True, errors="coerce")
    log["bad_dates_removed"] = int(df["Order Date"].isna().sum()); df = df.dropna(subset=["Order Date"])
    df["Sales Amount"] = pd.to_numeric(df["Sales Amount"].astype(str).str.replace(r"[^\d.\-]", "", regex=True), errors="coerce")
    for c in ["Unit Price", "Quantity", "Discount %"]:
        df[c] = pd.to_numeric(df[c], errors="coerce")
    miss_q = df["Quantity"].isna()
    df.loc[miss_q, "Quantity"] = (df.loc[miss_q, "Sales Amount"] / (df.loc[miss_q, "Unit Price"] * (1 - df.loc[miss_q, "Discount %"] / 100))).round()
    log["quantity_filled_from_amount"] = int(miss_q.sum())
    log["missing_city_set_unknown"] = int(df["City"].isna().sum()); df["City"] = df["City"].fillna("Unknown")
    df["Quantity"] = df["Quantity"].astype(int)
    df = df.rename(columns=lambda c: c.lower().replace(" %", "_pct").replace(" ", "_"))
    log["rows_clean"] = len(df)
    return df.sort_values("order_date").reset_index(drop=True), log


def star(df: pd.DataFrame) -> dict[str, pd.DataFrame]:
    prod = df[["category", "product", "unit_price"]].drop_duplicates("product").reset_index(drop=True)
    prod.insert(0, "product_id", range(1, len(prod) + 1))
    geo = df[["region", "city"]].drop_duplicates().reset_index(drop=True)
    geo.insert(0, "geo_id", range(1, len(geo) + 1))
    dates = pd.DataFrame({"date": pd.date_range(df.order_date.min(), df.order_date.max())})
    dates["year"] = dates.date.dt.year; dates["quarter"] = "Q" + dates.date.dt.quarter.astype(str)
    dates["month_num"] = dates.date.dt.month; dates["month"] = dates.date.dt.strftime("%b")
    dates["year_month"] = dates.date.dt.strftime("%Y-%m"); dates["weekday"] = dates.date.dt.day_name()
    fact = (df.merge(prod[["product_id", "product"]], on="product").merge(geo, on=["region", "city"])
              [["order_id", "order_date", "customer_id", "product_id", "geo_id", "channel", "quantity", "discount_pct", "sales_amount"]])
    return {"fact_sales": fact, "dim_product": prod, "dim_geo": geo, "dim_date": dates}


if __name__ == "__main__":
    raw = pd.read_csv(ROOT / "data/raw/sales_raw.csv", dtype=str)
    df, log = clean(raw)
    df.to_csv(ROOT / "data/clean/sales_clean.csv", index=False)
    for name, t in star(df).items():
        t.to_csv(ROOT / f"data/clean/{name}.csv", index=False)
    pd.Series(log).to_csv(ROOT / "outputs/cleaning_log.csv", header=["value"])
    for k, v in log.items():
        print(f"{k}: {v}")
