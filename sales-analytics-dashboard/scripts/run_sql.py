"""Step 2: load the star schema into SQLite and run every query in sql/queries.sql."""
import re
import sqlite3
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
DB = ROOT / "data/sales.db"


def build_db() -> sqlite3.Connection:
    DB.unlink(missing_ok=True)
    con = sqlite3.connect(DB)
    for name in ["fact_sales", "dim_product", "dim_geo", "dim_date"]:
        pd.read_csv(ROOT / f"data/clean/{name}.csv").to_sql(name, con, index=False)
    return con


def run_queries(con) -> dict[str, pd.DataFrame]:
    text = (ROOT / "sql/queries.sql").read_text(encoding="utf-8")
    results = {}
    for block in re.split(r"^-- name: ", text, flags=re.M)[1:]:
        name, sql = block.split("\n", 1)
        results[name.strip()] = pd.read_sql_query(sql, con)
    return results


if __name__ == "__main__":
    con = build_db()
    out = ROOT / "outputs/sql_results"; out.mkdir(parents=True, exist_ok=True)
    for name, df in run_queries(con).items():
        df.to_csv(out / f"{name}.csv", index=False)
        print(f"\n== {name} ==\n{df.head(5).to_string(index=False)}")
