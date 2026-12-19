"""Shared fixtures: a temporary tree of files and a fresh database."""

from __future__ import annotations

import hashlib
import os
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from file_integrity.config import Config  # noqa: E402
from file_integrity.database import Database  # noqa: E402


def write(path: Path, content: bytes) -> Path:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(content)
    return path


def sha(content: bytes) -> str:
    return hashlib.sha256(content).hexdigest()


def snapshot(root: Path) -> dict[str, tuple[bytes, int]]:
    """Content and modification time (ns) of every file, to prove nothing changed."""
    out = {}
    for dirpath, _dirs, files in os.walk(root):
        for f in files:
            p = Path(dirpath) / f
            out[str(p)] = (p.read_bytes(), p.stat().st_mtime_ns)
    return out


@pytest.fixture(autouse=True)
def reset_logging():
    """The CLI sets up logging handlers; drop them after each test so they don't outlive pytest's capture."""
    import logging

    yield
    root = logging.getLogger()
    for handler in list(root.handlers):
        root.removeHandler(handler)


@pytest.fixture
def tree(tmp_path: Path) -> Path:
    """A small folder with two duplicate groups, a unique file and an empty file."""
    data = tmp_path / "data"
    write(data / "a.txt", b"hello world")
    write(data / "sub" / "a_copy.txt", b"hello world")
    write(data / "sub" / "deep" / "a_copy2.txt", b"hello world")
    write(data / "photo.jpg", b"\xff\xd8" + b"x" * 5000)
    write(data / "backup" / "photo_old.jpg", b"\xff\xd8" + b"x" * 5000)
    write(data / "unique.bin", b"only one of these")
    write(data / "same_size_1.txt", b"aaaa")
    write(data / "same_size_2.txt", b"bbbb")
    write(data / "empty1.txt", b"")
    write(data / "empty2.txt", b"")
    return data


@pytest.fixture
def config(tmp_path: Path) -> Config:
    return Config(database=tmp_path / "db" / "test.db", report_dir=tmp_path / "reports", chunk_size=4096)


@pytest.fixture
def db(config: Config):
    database = Database(config.database)
    yield database
    database.close()
