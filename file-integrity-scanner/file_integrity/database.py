"""SQLite storage: one row per file path, plus a log of scans and errors."""

from __future__ import annotations

import logging
import sqlite3
from collections.abc import Iterable, Iterator
from contextlib import contextmanager
from pathlib import Path

from .models import DuplicateGroup, FileRecord, ScanStats

LOG = logging.getLogger(__name__)

SCHEMA = """
CREATE TABLE IF NOT EXISTS files (
    id           INTEGER PRIMARY KEY AUTOINCREMENT,
    path         TEXT    NOT NULL UNIQUE,
    name         TEXT    NOT NULL,
    size         INTEGER NOT NULL,
    mtime        REAL    NOT NULL,
    sha256       TEXT    NOT NULL,
    first_seen   TEXT    NOT NULL,
    last_scanned TEXT    NOT NULL
);
CREATE INDEX IF NOT EXISTS idx_files_sha256 ON files(sha256);

CREATE TABLE IF NOT EXISTS scans (
    id              INTEGER PRIMARY KEY AUTOINCREMENT,
    root            TEXT    NOT NULL,
    started_at      TEXT    NOT NULL,
    finished_at     TEXT,
    files_seen      INTEGER NOT NULL DEFAULT 0,
    files_hashed    INTEGER NOT NULL DEFAULT 0,
    files_unchanged INTEGER NOT NULL DEFAULT 0,
    files_skipped   INTEGER NOT NULL DEFAULT 0,
    errors          INTEGER NOT NULL DEFAULT 0,
    removed_from_db INTEGER NOT NULL DEFAULT 0
);

CREATE TABLE IF NOT EXISTS scan_errors (
    id       INTEGER PRIMARY KEY AUTOINCREMENT,
    scan_id  INTEGER NOT NULL REFERENCES scans(id) ON DELETE CASCADE,
    path     TEXT    NOT NULL,
    message  TEXT    NOT NULL
);
"""


class Database:
    """Thin wrapper around a SQLite connection."""

    def __init__(self, path: Path) -> None:
        self.path = Path(path)
        self.path.parent.mkdir(parents=True, exist_ok=True)
        self.conn = sqlite3.connect(self.path)
        self.conn.row_factory = sqlite3.Row
        self.conn.execute("PRAGMA foreign_keys = ON")
        self.conn.executescript(SCHEMA)
        self.conn.commit()

    def close(self) -> None:
        self.conn.close()

    def __enter__(self) -> "Database":
        return self

    def __exit__(self, *exc: object) -> None:
        self.close()

    @contextmanager
    def transaction(self) -> Iterator[sqlite3.Connection]:
        """Commit on success, roll back on any error."""
        try:
            yield self.conn
            self.conn.commit()
        except Exception:
            self.conn.rollback()
            raise

    # --- files -------------------------------------------------------------

    def get_file(self, path: str) -> FileRecord | None:
        row = self.conn.execute(
            "SELECT path, name, size, mtime, sha256, last_scanned FROM files WHERE path = ?", (path,)
        ).fetchone()
        return FileRecord(**dict(row)) if row else None

    def upsert_file(self, record: FileRecord) -> None:
        """Insert a file, or update the existing row for that path (never a second row)."""
        self.conn.execute(
            """
            INSERT INTO files (path, name, size, mtime, sha256, first_seen, last_scanned)
            VALUES (:path, :name, :size, :mtime, :sha256, :last_scanned, :last_scanned)
            ON CONFLICT(path) DO UPDATE SET
                name = excluded.name,
                size = excluded.size,
                mtime = excluded.mtime,
                sha256 = excluded.sha256,
                last_scanned = excluded.last_scanned
            """,
            record.__dict__,
        )

    def touch_file(self, path: str, when: str) -> None:
        """Mark an unchanged file as seen in this scan."""
        self.conn.execute("UPDATE files SET last_scanned = ? WHERE path = ?", (when, path))

    def paths_under(self, root: str) -> set[str]:
        """Every stored path inside ``root`` (used to spot files that have gone)."""
        prefix = root.rstrip("/") + "/"
        rows = self.conn.execute(
            "SELECT path FROM files WHERE path = ? OR substr(path, 1, ?) = ?", (root, len(prefix), prefix)
        )
        return {r["path"] for r in rows}

    def remove_paths(self, paths: Iterable[str]) -> int:
        """Drop database rows for files that no longer exist. Never touches the files themselves."""
        paths = list(paths)
        self.conn.executemany("DELETE FROM files WHERE path = ?", [(p,) for p in paths])
        return len(paths)

    def all_files(self) -> list[FileRecord]:
        rows = self.conn.execute("SELECT path, name, size, mtime, sha256, last_scanned FROM files ORDER BY path")
        return [FileRecord(**dict(r)) for r in rows]

    def totals(self) -> tuple[int, int]:
        """(number of files, total bytes) across the database."""
        row = self.conn.execute("SELECT COUNT(*) AS n, COALESCE(SUM(size), 0) AS s FROM files").fetchone()
        return int(row["n"]), int(row["s"])

    def duplicate_groups(self, ignore_empty: bool = True) -> list[DuplicateGroup]:
        """Groups of two or more files with the same hash, largest waste first."""
        min_size = 1 if ignore_empty else 0
        rows = self.conn.execute(
            """
            SELECT sha256, size, path FROM files
            WHERE size >= ? AND sha256 IN (
                SELECT sha256 FROM files WHERE size >= ? GROUP BY sha256 HAVING COUNT(*) > 1
            )
            ORDER BY sha256, path
            """,
            (min_size, min_size),
        )
        grouped: dict[str, tuple[int, list[str]]] = {}
        for r in rows:
            grouped.setdefault(r["sha256"], (r["size"], []))[1].append(r["path"])
        groups = [DuplicateGroup(sha, size, tuple(paths)) for sha, (size, paths) in grouped.items()]
        return sorted(groups, key=lambda g: (-g.wasted_bytes, g.sha256))

    # --- scans -------------------------------------------------------------

    def start_scan(self, root: str, started_at: str) -> int:
        cur = self.conn.execute("INSERT INTO scans (root, started_at) VALUES (?, ?)", (root, started_at))
        self.conn.commit()
        return int(cur.lastrowid)

    def finish_scan(self, scan_id: int, stats: ScanStats) -> None:
        with self.transaction() as conn:
            conn.execute(
                """
                UPDATE scans SET finished_at = ?, files_seen = ?, files_hashed = ?, files_unchanged = ?,
                       files_skipped = ?, errors = ?, removed_from_db = ?
                WHERE id = ?
                """,
                (
                    stats.finished_at, stats.files_seen, stats.files_hashed, stats.files_unchanged,
                    stats.files_skipped, stats.errors, stats.removed_from_db, scan_id,
                ),
            )
            conn.executemany(
                "INSERT INTO scan_errors (scan_id, path, message) VALUES (?, ?, ?)",
                [(scan_id, p, m) for p, m in stats.error_details],
            )

    def last_scan(self) -> sqlite3.Row | None:
        return self.conn.execute("SELECT * FROM scans ORDER BY id DESC LIMIT 1").fetchone()

    def integrity_ok(self) -> bool:
        """SQLite's own consistency check."""
        return self.conn.execute("PRAGMA integrity_check").fetchone()[0] == "ok"
