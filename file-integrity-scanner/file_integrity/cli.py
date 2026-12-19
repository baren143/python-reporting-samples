"""Command-line interface: scan, report, duplicates."""

from __future__ import annotations

import argparse
import logging
import sys
from pathlib import Path

from . import __version__
from .config import Config, load_config, split_list
from .database import Database
from .logging_setup import setup_logging
from .reports import FORMATS, collect, human_size, render, write_report
from .scanner import scan_directory

LOG = logging.getLogger("file_integrity")


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="scanner.py",
        description="Scan a folder, hash every file with SHA-256, find duplicates and report. Never changes your files.",
    )
    parser.add_argument("--config", type=Path, help="path to config file (default: ./config.ini if present)")
    parser.add_argument("--db", type=Path, help="SQLite database file (overrides the config)")
    parser.add_argument("--log-level", choices=["DEBUG", "INFO", "WARNING", "ERROR", "CRITICAL"], help="overrides the config")
    parser.add_argument("--version", action="version", version=f"%(prog)s {__version__}")
    sub = parser.add_subparsers(dest="command", required=True)

    scan = sub.add_parser("scan", help="scan a directory recursively")
    scan.add_argument("path", type=Path, help="directory to scan")
    scan.add_argument("--exclude", default="", help="extra folder names to skip, comma separated (e.g. cache,tmp)")
    scan.add_argument("--exclude-ext", default="", help="extra file extensions to skip, comma separated (e.g. .log,.tmp)")
    scan.add_argument("--full", action="store_true", help="re-hash every file, even ones that look unchanged")

    report = sub.add_parser("report", help="write a report of the last scan results")
    report.add_argument("--format", choices=FORMATS, default="txt", help="report format (default: txt)")
    report.add_argument("--output", type=Path, help="file to write; use - to print to the screen")

    sub.add_parser("duplicates", help="list duplicate files on the screen")
    return parser


def apply_overrides(config: Config, args: argparse.Namespace) -> Config:
    from dataclasses import replace

    if args.db:
        config = replace(config, database=args.db)
    if args.log_level:
        config = replace(config, log_level=args.log_level)
    return config


def cmd_scan(args: argparse.Namespace, config: Config) -> int:
    config = config.with_extra_excludes(split_list(args.exclude), split_list(args.exclude_ext))
    with Database(config.database) as db:
        stats = scan_directory(args.path, db, config, force_rehash=args.full)
    print(
        f"Scanned {stats.root}\n"
        f"  files found:     {stats.files_seen}\n"
        f"  hashed:          {stats.files_hashed}\n"
        f"  unchanged:       {stats.files_unchanged}\n"
        f"  skipped:         {stats.files_skipped}\n"
        f"  errors:          {stats.errors}\n"
        f"  removed from db: {stats.removed_from_db}"
    )
    return 0


def cmd_report(args: argparse.Namespace, config: Config) -> int:
    with Database(config.database) as db:
        data = collect(db, ignore_empty=config.ignore_empty_files)
    if args.output and str(args.output) == "-":
        sys.stdout.write(render(data, args.format))
        return 0
    if args.output:
        target = write_report(data, args.format, args.output.parent if str(args.output.parent) else Path("."), args.output.name)
    else:
        target = write_report(data, args.format, config.report_dir)
    print(f"Report written to {target}")
    return 0


def cmd_duplicates(args: argparse.Namespace, config: Config) -> int:
    with Database(config.database) as db:
        groups = db.duplicate_groups(ignore_empty=config.ignore_empty_files)
    if not groups:
        print("No duplicate files found.")
        return 0
    wasted = sum(g.wasted_bytes for g in groups)
    print(f"{len(groups)} duplicate groups, {human_size(wasted)} wasted\n")
    for i, g in enumerate(groups, start=1):
        print(f"Group {i}: {g.count} x {human_size(g.size)}  sha256={g.sha256[:16]}...")
        for path in g.paths:
            print(f"  {path}")
    return 0


COMMANDS = {"scan": cmd_scan, "report": cmd_report, "duplicates": cmd_duplicates}


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    try:
        config = apply_overrides(load_config(args.config), args)
    except (OSError, ValueError) as exc:
        print(f"Config error: {exc}", file=sys.stderr)
        return 2
    setup_logging(config.log_level, config.log_file)
    try:
        return COMMANDS[args.command](args, config)
    except (FileNotFoundError, NotADirectoryError) as exc:
        LOG.error("%s", exc)
        return 2
    except Exception:  # last-resort guard so the user sees one clear line, details in the log
        LOG.exception("Unexpected error")
        return 1
