"""Every command from the brief works, and the reports carry every required figure."""

from __future__ import annotations

import csv
import io
import json
import subprocess
import sys
from pathlib import Path

from file_integrity.cli import main
from file_integrity.config import load_config

PROJECT = Path(__file__).resolve().parents[1]


def run(tmp_path: Path, *args: str) -> subprocess.CompletedProcess:
    """Run 'python scanner.py ...' exactly as the user would."""
    return subprocess.run(
        [sys.executable, str(PROJECT / "scanner.py"), "--db", str(tmp_path / "cli.db"), *args],
        capture_output=True, text=True, cwd=tmp_path, check=False,
    )


def test_commands_from_the_brief(tree: Path, tmp_path: Path) -> None:
    r = run(tmp_path, "scan", str(tree))
    assert r.returncode == 0, r.stderr
    assert "hashed:          10" in r.stdout

    r = run(tmp_path, "report", "--format", "json")
    assert r.returncode == 0, r.stderr
    report_file = tmp_path / r.stdout.strip().split("Report written to ")[1]
    data = json.loads(report_file.read_text())
    assert data["summary"]["total_files_scanned"] == 10
    assert data["summary"]["duplicate_groups"] == 2

    r = run(tmp_path, "duplicates")
    assert r.returncode == 0
    assert "2 duplicate groups" in r.stdout

    write_cache = tree / "cache" / "c.txt"
    write_cache.parent.mkdir()
    write_cache.write_text("cached")
    r = run(tmp_path, "scan", str(tree), "--exclude", "cache,tmp")
    assert r.returncode == 0
    assert "files found:     10" in r.stdout


def test_report_contents_all_formats(tree: Path, tmp_path: Path, capsys) -> None:
    db = str(tmp_path / "r.db")
    assert main(["--db", db, "scan", str(tree)]) == 0
    capsys.readouterr()

    assert main(["--db", db, "report", "--format", "json", "--output", "-"]) == 0
    j = json.loads(capsys.readouterr().out)
    s = j["summary"]
    assert s["total_files_scanned"] == 10
    assert s["total_storage_bytes"] == sum(p.stat().st_size for p in tree.rglob("*") if p.is_file())
    assert s["duplicate_groups"] == 2
    assert s["wasted_storage_bytes"] == 22 + 5002
    assert sum(len(g["files"]) for g in j["duplicates"]) == 5

    assert main(["--db", db, "report", "--format", "csv", "--output", "-"]) == 0
    text = capsys.readouterr().out
    rows = list(csv.DictReader(io.StringIO("\n".join(l for l in text.splitlines() if not l.startswith("#")))))
    assert len(rows) == 5
    assert "# wasted_storage_bytes,5024" in text

    assert main(["--db", db, "report", "--format", "txt", "--output", "-"]) == 0
    txt = capsys.readouterr().out
    for label in ("Total files scanned:   10", "Duplicate groups:      2", "Wasted storage:", "Total storage size:"):
        assert label in txt


def test_report_on_empty_database(tmp_path: Path, capsys) -> None:
    assert main(["--db", str(tmp_path / "e.db"), "report", "--format", "txt", "--output", "-"]) == 0
    assert "No duplicate files found." in capsys.readouterr().out


def test_bad_path_gives_clean_error(tmp_path: Path) -> None:
    r = run(tmp_path, "scan", str(tmp_path / "nope"))
    assert r.returncode == 2
    assert "Traceback" not in r.stderr
    assert "Directory not found" in r.stderr


def test_example_config_loads() -> None:
    cfg = load_config(PROJECT / "config.example.ini")
    assert cfg.database == PROJECT / "state" / "file_integrity.db"
    assert "node_modules" in cfg.exclude_dirs
    assert ".tmp" in cfg.exclude_extensions
    assert cfg.chunk_size == 1024 * 1024
    assert cfg.log_level == "INFO"


def test_config_file_used_from_cli(tree: Path, tmp_path: Path) -> None:
    ini = tmp_path / "my.ini"
    ini.write_text("[storage]\ndatabase = store/x.db\n[scan]\nexclude_dirs = backup\n[logging]\nlevel = WARNING\n")
    r = subprocess.run([sys.executable, str(PROJECT / "scanner.py"), "--config", str(ini), "scan", str(tree)],
                       capture_output=True, text=True, cwd=tmp_path)
    assert r.returncode == 0, r.stderr
    assert (tmp_path / "store" / "x.db").exists()
    assert "files found:     9" in r.stdout
    assert "INFO" not in r.stderr
