"""Cleans a messy sales export and writes a formatted Excel workbook.

Usage: python clean_report.py messy_sales_export.csv cleaned_sales_report.xlsx
"""
import sys, re
import pandas as pd
from openpyxl.styles import Font, PatternFill, Alignment
from openpyxl.utils import get_column_letter

SHOP_FIX = {"hilltop": "Hill Top"}

DATE_FORMATS = ["%Y-%m-%d", "%d/%m/%Y", "%d-%b-%Y"]

def parse_date(text):
    """Accepts the date formats seen in the export; anything else raises."""
    for fmt in DATE_FORMATS:
        try:
            return pd.to_datetime(text.strip(), format=fmt).date()
        except ValueError:
            pass
    raise ValueError(f"Unknown date format: {text!r}")

def clean(df):
    log = {"rows in": len(df)}
    df = df.copy()
    df["Shop"] = df["Shop"].astype(str).str.strip().str.lower().replace(SHOP_FIX).str.title()
    df["Product"] = df["Product"].astype(str).str.strip().str.title()
    df["Amount"] = df["Amount"].astype(str).str.replace(r"[,\s]", "", regex=True).astype(float)
    df["Date"] = df["Date"].map(parse_date)
    before = len(df); df = df.drop_duplicates(); log["duplicate rows removed"] = before - len(df)
    missing = df["Qty"].isna() | (df["Qty"].astype(str).str.strip() == "")
    log["rows with missing qty set aside"] = int(missing.sum())
    review = df[missing]; df = df[~missing]
    df["Qty"] = df["Qty"].astype(int)
    log["rows out"] = len(df)
    return df.sort_values(["Date", "Invoice"]), review, log

def style(ws):
    head = PatternFill("solid", fgColor="1F4E78")
    for c in ws[1]:
        c.font = Font(bold=True, color="FFFFFF"); c.fill = head; c.alignment = Alignment(horizontal="center")
    for i, col in enumerate(ws.columns, 1):
        ws.column_dimensions[get_column_letter(i)].width = max(12, max(len(str(c.value or "")) for c in col) + 2)
    ws.freeze_panes = "A2"

def main(src, dst):
    raw = pd.read_csv(src, dtype=str, keep_default_na=False)
    df, review, log = clean(raw)
    by_shop = df.groupby("Shop").agg(Invoices=("Invoice", "count"), Qty=("Qty", "sum"), Amount=("Amount", "sum")).reset_index()
    by_product = df.groupby("Product").agg(Qty=("Qty", "sum"), Amount=("Amount", "sum")).reset_index()
    with pd.ExcelWriter(dst, engine="openpyxl") as xw:
        df.to_excel(xw, sheet_name="Clean data", index=False)
        by_shop.to_excel(xw, sheet_name="By shop", index=False)
        by_product.to_excel(xw, sheet_name="By product", index=False)
        review.to_excel(xw, sheet_name="Needs review", index=False)
        pd.DataFrame(list(log.items()), columns=["Check", "Count"]).to_excel(xw, sheet_name="Cleaning log", index=False)
        for ws in xw.book.worksheets: style(ws)
    for k, v in log.items(): print(f"{k}: {v}")
    return raw, df, by_shop, log

if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2])
