"""Plain data classes shared by the scanner, database and reports."""

from __future__ import annotations

from dataclasses import dataclass, field


@dataclass(frozen=True)
class FileRecord:
    """One file as stored in the database."""

    path: str
    name: str
    size: int
    mtime: float
    sha256: str
    last_scanned: str


@dataclass
class ScanStats:
    """Counters for a single scan run."""

    root: str
    files_seen: int = 0
    files_hashed: int = 0
    files_unchanged: int = 0
    files_skipped: int = 0
    errors: int = 0
    removed_from_db: int = 0
    started_at: str = ""
    finished_at: str = ""
    error_details: list[tuple[str, str]] = field(default_factory=list)


@dataclass(frozen=True)
class DuplicateGroup:
    """Files that share the same SHA-256 hash."""

    sha256: str
    size: int
    paths: tuple[str, ...]

    @property
    def count(self) -> int:
        return len(self.paths)

    @property
    def wasted_bytes(self) -> int:
        """Space used by every copy after the first one."""
        return self.size * (self.count - 1)
