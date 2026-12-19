"""Rescans only re-hash what changed, and keep the database in step with the disk."""

from __future__ import annotations

import os
import time
from pathlib import Path

import file_integrity.scanner as scanner_mod
from file_integrity.scanner import scan_directory
from tests.conftest import sha, write


def test_second_scan_skips_unchanged_files(tree: Path, db, config, monkeypatch) -> None:
    scan_directory(tree, db, config)
    calls: list[str] = []
    real = scanner_mod.sha256_file
    monkeypatch.setattr(scanner_mod, "sha256_file", lambda p, c: calls.append(str(p)) or real(p, c))

    stats = scan_directory(tree, db, config)
    assert stats.files_unchanged == 10
    assert stats.files_hashed == 0
    assert calls == []


def test_changed_new_and_deleted_files(tree: Path, db, config) -> None:
    scan_directory(tree, db, config)
    root = tree.resolve()

    changed = tree / "unique.bin"
    changed.write_bytes(b"new content, different size")
    os.utime(changed, (time.time() + 5, time.time() + 5))
    write(tree / "new.txt", b"brand new")
    (tree / "sub" / "deep" / "a_copy2.txt").unlink()

    stats = scan_directory(tree, db, config)
    files = {r.path: r for r in db.all_files()}

    assert stats.files_hashed == 2  # changed + new
    assert stats.removed_from_db == 1
    assert files[str(root / "unique.bin")].sha256 == sha(b"new content, different size")
    assert str(root / "new.txt") in files
    assert str(root / "sub" / "deep" / "a_copy2.txt") not in files
    hello = next(g for g in db.duplicate_groups() if g.sha256 == sha(b"hello world"))
    assert hello.count == 2


def test_last_scanned_is_updated(tree: Path, db, config) -> None:
    scan_directory(tree, db, config)
    first = db.get_file(str(tree.resolve() / "a.txt")).last_scanned
    db.conn.execute("UPDATE files SET last_scanned = '2000-01-01T00:00:00+00:00'")
    db.conn.commit()
    scan_directory(tree, db, config)
    again = db.get_file(str(tree.resolve() / "a.txt")).last_scanned
    assert again != "2000-01-01T00:00:00+00:00"
    assert again >= first


def test_force_rehash(tree: Path, db, config) -> None:
    scan_directory(tree, db, config)
    stats = scan_directory(tree, db, config, force_rehash=True)
    assert stats.files_hashed == 10
    assert stats.files_unchanged == 0


def test_scanning_a_subfolder_leaves_other_rows_alone(tree: Path, db, config) -> None:
    scan_directory(tree, db, config)
    scan_directory(tree / "sub", db, config)
    assert len(db.all_files()) == 10
