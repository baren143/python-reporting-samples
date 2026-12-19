"""Database consistency: one row per file, totals that add up, a healthy SQLite file."""

from __future__ import annotations

import sqlite3
from pathlib import Path

import pytest

from file_integrity.database import Database
from file_integrity.models import FileRecord
from file_integrity.scanner import scan_directory


def test_repeated_scans_never_duplicate_rows(tree: Path, db, config) -> None:
    for _ in range(3):
        scan_directory(tree, db, config)
    n_rows = db.conn.execute("SELECT COUNT(*) FROM files").fetchone()[0]
    n_paths = db.conn.execute("SELECT COUNT(DISTINCT path) FROM files").fetchone()[0]
    assert n_rows == n_paths == 10
    assert db.conn.execute("SELECT COUNT(*) FROM scans WHERE finished_at IS NOT NULL").fetchone()[0] == 3


def test_totals_match_files_on_disk(tree: Path, db, config) -> None:
    scan_directory(tree, db, config)
    on_disk = sum(p.stat().st_size for p in tree.rglob("*") if p.is_file())
    assert db.totals() == (10, on_disk)


def test_integrity_check_and_reopen(tree: Path, db, config) -> None:
    scan_directory(tree, db, config)
    assert db.integrity_ok()
    db.close()
    with Database(config.database) as again:
        assert len(again.all_files()) == 10
        assert again.integrity_ok()


def test_path_is_unique_at_schema_level(db) -> None:
    rec = ("/x/a", "a", 1, 1.0, "h", "t", "t")
    db.conn.execute("INSERT INTO files (path,name,size,mtime,sha256,first_seen,last_scanned) VALUES (?,?,?,?,?,?,?)", rec)
    with pytest.raises(sqlite3.IntegrityError):
        db.conn.execute("INSERT INTO files (path,name,size,mtime,sha256,first_seen,last_scanned) VALUES (?,?,?,?,?,?,?)", rec)


def test_upsert_updates_in_place(db) -> None:
    db.upsert_file(FileRecord("/x/a", "a", 1, 1.0, "h1", "2026-01-01"))
    db.upsert_file(FileRecord("/x/a", "a", 2, 2.0, "h2", "2026-01-02"))
    db.conn.commit()
    rows = db.conn.execute("SELECT size, sha256, first_seen, last_scanned FROM files").fetchall()
    assert len(rows) == 1
    assert tuple(rows[0]) == (2, "h2", "2026-01-01", "2026-01-02")


def test_failed_scan_rolls_back(tree: Path, db, config, monkeypatch) -> None:
    import file_integrity.scanner as scanner_mod

    def boom(*_a, **_k):
        raise RuntimeError("disk on fire")

    monkeypatch.setattr(scanner_mod, "sha256_file", boom)
    with pytest.raises(RuntimeError):
        scan_directory(tree, db, config)
    assert db.all_files() == []
