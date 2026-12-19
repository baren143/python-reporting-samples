"""Runs the whole pipeline: clean -> SQL -> analysis, insights, charts and Excel dashboard.
Put your sales file at data/raw/sales_raw.csv first (or run scripts/make_sample_data.py for demo data)."""
import runpy
from pathlib import Path

ROOT = Path(__file__).resolve().parent
for step in ["clean_data", "run_sql", "analysis"]:
    print(f"\n######## {step} ########")
    runpy.run_path(str(ROOT / "scripts" / f"{step}.py"), run_name="__main__")
