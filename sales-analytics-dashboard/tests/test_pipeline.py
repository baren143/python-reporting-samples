import sys
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
from clean_data import clean, star  # noqa: E402


def raw():
    return pd.DataFrame({
        "Order ID": ["A1", "A2", "A2", "A3"], "Order Date": ["2025-01-05", "05/02/2025", "05/02/2025", "07-Mar-2025"],
        "Region": ["North", "north ", "north ", "South"], "City": ["Delhi", None, None, "Chennai"],
        "Channel": ["Online"] * 4, "Category": ["Fashion"] * 4, "Product": ["Tee", "Tee", "Tee", "Shoe"],
        "Unit Price": ["500", "500", "500", "2000"], "Quantity": ["2", None, None, "1"],
        "Discount %": ["0", "10", "10", "0"], "Sales Amount": ["1000", "₹900.00", "₹900.00", "2000"],
        "Customer ID": ["C1", "C1", "C1", "C2"]})


def test_clean():
    df, log = clean(raw())
    assert log["duplicates_removed"] == 1 and len(df) == 3
    assert set(df.region) == {"North", "South"}
    assert df.loc[df.order_id == "A2", "quantity"].item() == 2  # filled from amount
    assert df.loc[df.order_id == "A2", "order_date"].item() == pd.Timestamp("2025-02-05")
    assert df.sales_amount.sum() == 3900


def test_star_totals_match():
    df, _ = clean(raw())
    s = star(df)
    assert s["fact_sales"].sales_amount.sum() == df.sales_amount.sum()
    assert len(s["dim_product"]) == 2 and s["dim_date"].date.is_unique
