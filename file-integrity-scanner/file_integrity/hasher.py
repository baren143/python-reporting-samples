"""SHA-256 hashing that reads files in chunks, so large files use little memory."""

from __future__ import annotations

import hashlib
from pathlib import Path

DEFAULT_CHUNK = 1024 * 1024


def sha256_file(path: Path, chunk_size: int = DEFAULT_CHUNK) -> str:
    """Return the hex SHA-256 of ``path``. The file is opened read-only."""
    digest = hashlib.sha256()
    with open(path, "rb") as handle:
        while chunk := handle.read(chunk_size):
            digest.update(chunk)
    return digest.hexdigest()
