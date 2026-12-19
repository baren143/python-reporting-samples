"""Large files are hashed correctly in chunks."""

from __future__ import annotations

import hashlib
from dataclasses import replace
from pathlib import Path

import file_integrity.hasher as hasher
from file_integrity.scanner import scan_directory

SIZE = 64 * 1024 * 1024  # 64 MB


def make_large(path: Path) -> str:
    """Write SIZE bytes of non-repeating data and return its SHA-256."""
    digest = hashlib.sha256()
    block = bytes(range(256)) * 4096  # 1 MB
    with open(path, "wb") as fh:
        for i in range(SIZE // len(block)):
            chunk = i.to_bytes(4, "big") + block[4:]
            fh.write(chunk)
            digest.update(chunk)
    return digest.hexdigest()


def test_large_file_hash_matches(tmp_path: Path, db, config) -> None:
    data = tmp_path / "big"
    data.mkdir()
    expected = make_large(data / "large.bin")
    stats = scan_directory(data, db, replace(config, chunk_size=1024 * 1024))
    rec = db.all_files()[0]
    assert stats.errors == 0
    assert rec.size == SIZE
    assert rec.sha256 == expected


def test_large_file_is_read_in_chunks(tmp_path: Path, monkeypatch) -> None:
    path = tmp_path / "large.bin"
    expected = make_large(path)
    reads: list[int] = []
    real_open = open

    class Spy:
        def __init__(self, fh):
            self.fh = fh

        def read(self, n=-1):
            reads.append(n)
            return self.fh.read(n)

        def __enter__(self):
            return self

        def __exit__(self, *exc):
            self.fh.close()

    monkeypatch.setattr(hasher, "open", lambda p, mode="r": Spy(real_open(p, mode)), raising=False)
    assert hasher.sha256_file(path, chunk_size=256 * 1024) == expected
    assert reads and max(reads) == 256 * 1024 and -1 not in reads
