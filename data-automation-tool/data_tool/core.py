"""Core steps: load, clean, summarise, write report."""
from __future__ import annotations

import logging
import re
from dataclasses import dataclass, field
from datetime import datetime
from pathlib import Path

import pandas as pd

log = logging.getLogger("data_tool")
READABLE = {".csv", ".xlsx", ".xls", ".xlsm"}


@dataclass
class Config:
    input_dir: Path
    output_dir: Path
    group_by: list[str] = field(default_factory=list)
    sum_columns: list[str] = field(default_factory=list)
    date_columns: list[str] = field(default_factory=list)
    dedupe: bool = True
    drop_empty_rows: bool = True
    archive_processed: bool = False


def snake(name: str) -> str:
    s = re.sub(r"[^0-9a-zA-Z]+", "_", str(name)).strip("_").lower()
    return s or "column"


def load_folder(folder: Path) -> pd.DataFrame:
    frames = []
    for f in sorted(folder.iterdir()):
        if f.suffix.lower() not in READABLE or f.name.startswith("~$"):
            continue
        try:
            if f.suffix.lower() == ".csv":
                df = pd.read_csv(f, dtype=str, encoding_errors="replace")
                df["source_file"] = f.name
                frames.append(df)
            else:
                for sheet, df in pd.read_excel(f, sheet_name=None, dtype=str).items():
                    df["source_file"] = f"{f.name}:{sheet}"
                    frames.append(df)
            log.info("Loaded %s", f.name)
        except Exception as e:
            log.warning("Skipped %s: %s", f.name, e)
    if not frames:
        return pd.DataFrame()
    for df in frames:
        df.columns = [snake(c) for c in df.columns]
    return pd.concat(frames, ignore_index=True, sort=False)


def to_number(series: pd.Series) -> pd.Series:
    cleaned = series.astype(str).str.replace(r"[^\d.\-]", "", regex=True).replace({"": None, "-": None, ".": None})
    return pd.to_numeric(cleaned, errors="coerce")


def clean(df: pd.DataFrame, cfg: Config) -> tuple[pd.DataFrame, dict]:
    stats = {"rows_in": len(df)}
    df = df.copy()
    for c in df.columns:
        if df[c].dtype == object or pd.api.types.is_string_dtype(df[c]):
            df[c] = df[c].astype("string").str.strip().replace({"": pd.NA, "nan": pd.NA, "NaN": pd.NA, "None": pd.NA})
    if cfg.drop_empty_rows:
        data_cols = [c for c in df.columns if c != "source_file"]
        before = len(df)
        df = df.dropna(how="all", subset=data_cols)
        stats["empty_rows_removed"] = before - len(df)
    for c in [snake(x) for x in cfg.date_columns]:
        if c in df:
            df[c] = pd.to_datetime(df[c], errors="coerce", dayfirst=True, format="mixed")
    for c in [snake(x) for x in cfg.sum_columns]:
        if c in df:
            df[c] = to_number(df[c])
    if cfg.dedupe:
        before = len(df)
        df = df.drop_duplicates(subset=[c for c in df.columns if c != "source_file"])
        stats["duplicates_removed"] = before - len(df)
    stats["rows_out"] = len(df)
    stats["missing_values"] = {c: int(n) for c, n in df.isna().sum().items() if n}
    return df.reset_index(drop=True), stats


def summarise(df: pd.DataFrame, cfg: Config) -> pd.DataFrame | None:
    groups = [snake(g) for g in cfg.group_by if snake(g) in df]
    sums = [snake(s) for s in cfg.sum_columns if snake(s) in df]
    if not groups or not sums:
        return None
    out = df.groupby(groups, dropna=False)[sums].sum().reset_index()
    out["row_count"] = df.groupby(groups, dropna=False).size().values
    return out.sort_values(sums[0], ascending=False)


def write_report(df: pd.DataFrame, summary: pd.DataFrame | None, stats: dict, out_dir: Path) -> Path:
    out_dir.mkdir(parents=True, exist_ok=True)
    stamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    path = out_dir / f"report_{stamp}.xlsx"
    info = [("Generated", datetime.now().strftime("%Y-%m-%d %H:%M")),
            ("Rows read", stats["rows_in"]),
            ("Empty rows removed", stats.get("empty_rows_removed", 0)),
            ("Duplicates removed", stats.get("duplicates_removed", 0)),
            ("Rows in clean data", stats["rows_out"])]
    info += [(f"Missing: {c}", n) for c, n in stats["missing_values"].items()]
    with pd.ExcelWriter(path, engine="openpyxl") as xw:
        pd.DataFrame(info, columns=["Item", "Value"]).to_excel(xw, sheet_name="Overview", index=False)
        if summary is not None:
            summary.to_excel(xw, sheet_name="Summary", index=False)
        df.to_excel(xw, sheet_name="Clean data", index=False)
        for ws in xw.book.worksheets:
            ws.freeze_panes = "A2"
            for col in ws.columns:
                width = max(len(str(c.value)) if c.value is not None else 0 for c in col[:200])
                ws.column_dimensions[col[0].column_letter].width = min(max(10, width + 2), 50)
    df.to_csv(out_dir / f"clean_{stamp}.csv", index=False)
    return path


def run(cfg: Config) -> Path | None:
    df = load_folder(cfg.input_dir)
    if df.empty:
        log.warning("No CSV or Excel files found in %s", cfg.input_dir)
        return None
    clean_df, stats = clean(df, cfg)
    report = write_report(clean_df, summarise(clean_df, cfg), stats, cfg.output_dir)
    log.info("Report written: %s (%d rows)", report, stats["rows_out"])
    if cfg.archive_processed:
        arch = cfg.input_dir / "processed"
        arch.mkdir(exist_ok=True)
        for f in cfg.input_dir.iterdir():
            if f.is_file() and f.suffix.lower() in READABLE:
                f.rename(arch / f.name)
    return report
