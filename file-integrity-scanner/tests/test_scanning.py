"""Normal scanning, empty folders, excludes and the read-only guarantee."""

from __future__ import annotations

import os
from dataclasses import replace
from pathlib import Path

import pytest

from file_integrity.scanner import scan_directory
from tests.conftest import sha, snapshot, write


def test_normal_scan_records_every_file(tree: Path, db, config) -> None:
    stats = scan_directory(tree, db, config)
    files = {r.path: r for r in db.all_files()}

    assert stats.files_seen == 10
    assert stats.files_hashed == 10
    assert stats.errors == 0
    assert len(files) == 10

    rec = files[str(tree.resolve() / "a.txt")]
    assert rec.name == "a.txt"
    assert rec.size == len(b"hello world")
    assert rec.sha256 == sha(b"hello world")
    assert rec.mtime == pytest.approx((tree / "a.txt").stat().st_mtime)
    assert rec.last_scanned


def test_empty_directory(tmp_path: Path, db, config) -> None:
    empty = tmp_path / "empty"
    (empty / "nested" / "also_empty").mkdir(parents=True)
    stats = scan_directory(empty, db, config)
    assert stats.files_seen == 0
    assert stats.errors == 0
    assert db.all_files() == []
    assert db.totals() == (0, 0)
    assert db.duplicate_groups() == []


def test_missing_directory_raises_clear_error(tmp_path: Path, db, config) -> None:
    with pytest.raises(FileNotFoundError):
        scan_directory(tmp_path / "does-not-exist", db, config)


def test_excluded_dirs_and_extensions(tree: Path, db, config) -> None:
    write(tree / "cache" / "big.dat", b"cached")
    write(tree / "tmp" / "x.txt", b"temp")
    write(tree / "notes.log", b"log line")
    cfg = config.with_extra_excludes(["cache", "tmp"], ["log"])
    scan_directory(tree, db, cfg)
    root = str(tree.resolve())
    rel = {r.path[len(root) + 1:] for r in db.all_files()}
    assert not any(p.startswith(("cache/", "tmp/")) for p in rel)
    assert not any(p.endswith(".log") for p in rel)
    assert len(rel) == 10


def test_symlinks_not_followed_by_default(tree: Path, db, config) -> None:
    os.symlink(tree / "a.txt", tree / "link_to_a.txt")
    scan_directory(tree, db, config)
    assert str(tree.resolve() / "link_to_a.txt") not in {r.path for r in db.all_files()}


def test_scanner_never_modifies_files(tree: Path, db, config) -> None:
    before = snapshot(tree)
    scan_directory(tree, db, config)
    scan_directory(tree, db, replace(config, chunk_size=3))
    assert snapshot(tree) == before


def test_own_database_inside_scanned_folder_is_skipped(tree: Path, config) -> None:
    from file_integrity.database import Database

    cfg = replace(config, database=tree / "state" / "scan.db", log_file=tree / "scan.log")
    (tree / "scan.log").write_text("log")
    with Database(cfg.database) as inside_db:
        scan_directory(tree, inside_db, cfg)
        second = scan_directory(tree, inside_db, cfg)
        paths = {r.path for r in inside_db.all_files()}
    assert not any(p.endswith(("scan.db", "scan.log")) for p in paths)
    assert second.files_hashed == 0
    assert second.files_unchanged == 10
