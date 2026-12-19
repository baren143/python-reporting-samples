"""Recursive directory scan with incremental re-hashing."""

from __future__ import annotations

import logging
import os
from datetime import datetime, timezone
from pathlib import Path

from .config import Config
from .database import Database
from .hasher import sha256_file
from .models import FileRecord, ScanStats

LOG = logging.getLogger(__name__)


def utc_now() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def own_files(db: Database, config: Config) -> set[str]:
    """The scanner's own database, journal and log files, which must never be scanned."""
    base = str(db.path.resolve())
    paths = {base, base + "-journal", base + "-wal", base + "-shm"}
    if config.log_file is not None:
        paths.add(str(Path(config.log_file).resolve()))
    return paths


def is_excluded_file(name: str, config: Config) -> bool:
    lower = name.lower()
    return any(lower.endswith(ext) for ext in config.exclude_extensions)


def scan_directory(root: Path, db: Database, config: Config, force_rehash: bool = False) -> ScanStats:
    """Scan ``root`` recursively and store results in ``db``.

    * A file whose size and modification time match the stored row is not re-hashed
      (pass ``force_rehash=True`` to hash everything again).
    * Unreadable files and folders are logged, counted and skipped; the scan carries on.
    * Rows for files that have disappeared from ``root`` are removed from the database.
    * Files are only ever opened for reading.
    * The scanner's own database and log files are skipped if they sit inside ``root``.
    """
    root = Path(root).expanduser().resolve()
    if not root.exists():
        raise FileNotFoundError(f"Directory not found: {root}")
    if not root.is_dir():
        raise NotADirectoryError(f"Not a directory: {root}")

    stats = ScanStats(root=str(root), started_at=utc_now())
    scan_id = db.start_scan(str(root), stats.started_at)
    stored_before = db.paths_under(str(root))
    seen: set[str] = set()
    skip_own = own_files(db, config)
    LOG.info("Scanning %s", root)

    def on_walk_error(err: OSError) -> None:
        stats.errors += 1
        stats.error_details.append((str(err.filename), err.strerror or str(err)))
        LOG.warning("Cannot read directory %s: %s", err.filename, err.strerror or err)

    with db.transaction():
        for dirpath, dirnames, filenames in os.walk(root, onerror=on_walk_error, followlinks=config.follow_symlinks):
            # Prune excluded folders in place so os.walk never enters them.
            dirnames[:] = sorted(d for d in dirnames if d not in config.exclude_dirs)
            for name in sorted(filenames):
                path = Path(dirpath) / name
                key = str(path)
                if key in skip_own or is_excluded_file(name, config):
                    stats.files_skipped += 1
                    continue
                if path.is_symlink() and not config.follow_symlinks:
                    stats.files_skipped += 1
                    continue
                stats.files_seen += 1
                try:
                    st = path.stat()
                    if not path.is_file():
                        stats.files_skipped += 1
                        continue
                    seen.add(key)
                    now = utc_now()
                    existing = db.get_file(key)
                    if not force_rehash and existing and existing.size == st.st_size and existing.mtime == st.st_mtime:
                        db.touch_file(key, now)
                        stats.files_unchanged += 1
                        continue
                    digest = sha256_file(path, config.chunk_size)
                    db.upsert_file(FileRecord(key, name, st.st_size, st.st_mtime, digest, now))
                    stats.files_hashed += 1
                    LOG.debug("Hashed %s", key)
                except OSError as exc:
                    # Keep any older row out of the "gone" list: the file exists, we just can't read it now.
                    seen.add(key)
                    stats.errors += 1
                    stats.error_details.append((key, exc.strerror or str(exc)))
                    LOG.warning("Skipping %s: %s", key, exc.strerror or exc)

        gone = stored_before - seen
        if gone:
            stats.removed_from_db = db.remove_paths(gone)
            LOG.info("Removed %d database rows for files that no longer exist", stats.removed_from_db)

    stats.finished_at = utc_now()
    db.finish_scan(scan_id, stats)
    LOG.info(
        "Scan finished: %d files, %d hashed, %d unchanged, %d skipped, %d errors",
        stats.files_seen, stats.files_hashed, stats.files_unchanged, stats.files_skipped, stats.errors,
    )
    return stats
