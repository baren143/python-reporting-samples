"""Command line entry point. Usage: python run_tool.py [--config config.ini]"""
from __future__ import annotations

import argparse
import configparser
import logging
import sys
from pathlib import Path

from data_tool.core import Config, run


def load_config(path: Path) -> Config:
    cp = configparser.ConfigParser()
    if not cp.read(path, encoding="utf-8"):
        raise SystemExit(f"Config file not found: {path}")
    s = cp["tool"]
    lst = lambda k: [x.strip() for x in s.get(k, "").split(",") if x.strip()]
    base = path.parent
    return Config(
        input_dir=(base / s.get("input_dir", "input")).resolve(),
        output_dir=(base / s.get("output_dir", "output")).resolve(),
        group_by=lst("group_by"), sum_columns=lst("sum_columns"), date_columns=lst("date_columns"),
        dedupe=s.getboolean("dedupe", True), drop_empty_rows=s.getboolean("drop_empty_rows", True),
        archive_processed=s.getboolean("archive_processed", False))


def main(argv=None) -> int:
    p = argparse.ArgumentParser(description="Combine, clean and summarise CSV/Excel files.")
    p.add_argument("--config", type=Path, default=Path(__file__).with_name("config.ini"))
    a = p.parse_args(argv)
    cfg = load_config(a.config)
    cfg.output_dir.mkdir(parents=True, exist_ok=True)
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s",
                        handlers=[logging.StreamHandler(), logging.FileHandler(cfg.output_dir / "run.log", encoding="utf-8")])
    return 0 if run(cfg) else 1


if __name__ == "__main__":
    sys.exit(main())
