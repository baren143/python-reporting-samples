"""Unreadable files and folders must not stop the scan."""

from __future__ import annotations

import os
from pathlib import Path

import pytest

import file_integrity.scanner as scanner_mod
from file_integrity.scanner import scan_directory

IS_ROOT = hasattr(os, "geteuid") and os.geteuid() == 0


def test_unreadable_file_is_logged_and_skipped(tree: Path, db, config, monkeypatch, caplog) -> None:
    """Simulated PermissionError works the same whether or not tests run as root."""
    real = scanner_mod.sha256_file
    bad = str(tree.resolve() / "unique.bin")

    def flaky(path, chunk_size):
        if str(path) == bad:
            raise PermissionError(13, "Permission denied", str(path))
        return real(path, chunk_size)

    monkeypatch.setattr(scanner_mod, "sha256_file", flaky)
    stats = scan_directory(tree, db, config)

    assert stats.errors == 1
    assert stats.files_hashed == 9
    assert bad not in {r.path for r in db.all_files()}
    assert "Permission denied" in caplog.text
    row = db.conn.execute("SELECT path, message FROM scan_errors").fetchone()
    assert row["path"] == bad


@pytest.mark.skipif(IS_ROOT, reason="root can read any file, so chmod 000 has no effect")
def test_real_permission_denied_file_and_folder(tree: Path, db, config) -> None:
    locked_file = tree / "locked.txt"
    locked_file.write_text("secret")
    locked_dir = tree / "locked_dir"
    locked_dir.mkdir()
    (locked_dir / "inside.txt").write_text("hidden")
    locked_file.chmod(0)
    locked_dir.chmod(0)
    try:
        stats = scan_directory(tree, db, config)
    finally:
        locked_file.chmod(0o644)
        locked_dir.chmod(0o755)
    assert stats.errors == 2
    assert stats.files_hashed == 10


def test_unreadable_folder_simulated(tree: Path, db, config, monkeypatch) -> None:
    real_walk = os.walk

    def walk_with_error(top, onerror=None, followlinks=False):
        if onerror:
            onerror(PermissionError(13, "Permission denied", str(Path(top) / "private")))
        yield from real_walk(top, onerror=onerror, followlinks=followlinks)

    monkeypatch.setattr(scanner_mod.os, "walk", walk_with_error)
    stats = scan_directory(tree, db, config)
    assert stats.errors == 1
    assert stats.files_hashed == 10


def test_file_vanishing_mid_scan_is_handled(tree: Path, db, config, monkeypatch) -> None:
    real = scanner_mod.sha256_file

    def vanish(path, chunk_size):
        if Path(path).name == "photo.jpg":
            raise FileNotFoundError(2, "No such file or directory", str(path))
        return real(path, chunk_size)

    monkeypatch.setattr(scanner_mod, "sha256_file", vanish)
    stats = scan_directory(tree, db, config)
    assert stats.errors == 1
    assert stats.files_hashed == 9
