"""Configuration loading from an INI file (standard library configparser)."""

from __future__ import annotations

import configparser
import logging
from dataclasses import dataclass, field, replace
from pathlib import Path

LOG = logging.getLogger(__name__)

DEFAULT_CONFIG_NAME = "config.ini"


@dataclass(frozen=True)
class Config:
    """Settings for a run. Relative paths are resolved against the config file's folder."""

    database: Path = Path("file_integrity.db")
    report_dir: Path = Path("reports")
    exclude_dirs: frozenset[str] = field(default_factory=lambda: frozenset({".git", "__pycache__"}))
    exclude_extensions: frozenset[str] = field(default_factory=frozenset)
    follow_symlinks: bool = False
    chunk_size: int = 1024 * 1024
    ignore_empty_files: bool = True
    log_level: str = "INFO"
    log_file: Path | None = None

    def with_extra_excludes(self, dirs: list[str] | None, extensions: list[str] | None) -> "Config":
        """Return a copy with CLI excludes added to the configured ones."""
        new_dirs = self.exclude_dirs | frozenset(d for d in (dirs or []) if d)
        new_exts = self.exclude_extensions | frozenset(normalise_extension(e) for e in (extensions or []) if e)
        return replace(self, exclude_dirs=new_dirs, exclude_extensions=new_exts)


def split_list(value: str) -> list[str]:
    """Split a comma separated config value into clean items."""
    return [item.strip() for item in value.split(",") if item.strip()]


def normalise_extension(ext: str) -> str:
    """Turn 'LOG', '.log' or 'log' into '.log'."""
    ext = ext.strip().lower()
    return ext if ext.startswith(".") else f".{ext}"


def load_config(path: Path | None = None) -> Config:
    """Load settings from ``path``; fall back to defaults when the file is missing.

    When no path is given, ``config.ini`` in the current folder is used if present.
    """
    if path is None:
        candidate = Path.cwd() / DEFAULT_CONFIG_NAME
        if not candidate.exists():
            LOG.debug("No config file found, using defaults")
            return Config()
        path = candidate

    path = Path(path)
    if not path.exists():
        raise FileNotFoundError(f"Config file not found: {path}")

    parser = configparser.ConfigParser()
    try:
        parser.read(path, encoding="utf-8")
    except configparser.Error as exc:
        raise ValueError(f"Could not parse config file {path}: {exc}") from exc

    base = path.resolve().parent
    defaults = Config()

    def resolve(value: str) -> Path:
        p = Path(value).expanduser()
        return p if p.is_absolute() else base / p

    db = parser.get("storage", "database", fallback=str(defaults.database))
    report_dir = parser.get("storage", "report_dir", fallback=str(defaults.report_dir))
    excl_dirs = parser.get("scan", "exclude_dirs", fallback=",".join(sorted(defaults.exclude_dirs)))
    excl_exts = parser.get("scan", "exclude_extensions", fallback="")
    log_file = parser.get("logging", "file", fallback="").strip()

    chunk_kb = parser.getint("scan", "chunk_size_kb", fallback=defaults.chunk_size // 1024)
    if chunk_kb <= 0:
        raise ValueError("scan.chunk_size_kb must be a positive number")

    level = parser.get("logging", "level", fallback=defaults.log_level).upper()
    if level not in {"DEBUG", "INFO", "WARNING", "ERROR", "CRITICAL"}:
        raise ValueError(f"Unknown log level in config: {level}")

    return Config(
        database=resolve(db),
        report_dir=resolve(report_dir),
        exclude_dirs=frozenset(split_list(excl_dirs)),
        exclude_extensions=frozenset(normalise_extension(e) for e in split_list(excl_exts)),
        follow_symlinks=parser.getboolean("scan", "follow_symlinks", fallback=defaults.follow_symlinks),
        chunk_size=chunk_kb * 1024,
        ignore_empty_files=parser.getboolean("duplicates", "ignore_empty_files", fallback=defaults.ignore_empty_files),
        log_level=level,
        log_file=resolve(log_file) if log_file else None,
    )
