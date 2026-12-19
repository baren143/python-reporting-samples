"""JSON, CSV and plain-text reports built from the database."""

from __future__ import annotations

import csv
import io
import json
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path

from .database import Database
from .models import DuplicateGroup

FORMATS = ("json", "csv", "txt")


@dataclass(frozen=True)
class ReportData:
    generated_at: str
    total_files: int
    total_size: int
    duplicate_groups: list[DuplicateGroup]
    last_scan_root: str | None
    last_scan_errors: int

    @property
    def wasted_bytes(self) -> int:
        return sum(g.wasted_bytes for g in self.duplicate_groups)

    @property
    def duplicate_files(self) -> int:
        return sum(g.count for g in self.duplicate_groups)


def human_size(num: int) -> str:
    """1536 -> '1.5 KB'."""
    size = float(num)
    for unit in ("B", "KB", "MB", "GB", "TB"):
        if size < 1024 or unit == "TB":
            return f"{int(size)} B" if unit == "B" else f"{size:.1f} {unit}"
        size /= 1024
    return f"{num} B"


def collect(db: Database, ignore_empty: bool = True) -> ReportData:
    total_files, total_size = db.totals()
    last = db.last_scan()
    return ReportData(
        generated_at=datetime.now(timezone.utc).isoformat(timespec="seconds"),
        total_files=total_files,
        total_size=total_size,
        duplicate_groups=db.duplicate_groups(ignore_empty=ignore_empty),
        last_scan_root=last["root"] if last else None,
        last_scan_errors=int(last["errors"]) if last else 0,
    )


def to_json(data: ReportData) -> str:
    payload = {
        "generated_at": data.generated_at,
        "last_scan_root": data.last_scan_root,
        "summary": {
            "total_files_scanned": data.total_files,
            "total_storage_bytes": data.total_size,
            "total_storage_human": human_size(data.total_size),
            "duplicate_groups": len(data.duplicate_groups),
            "duplicate_files": data.duplicate_files,
            "wasted_storage_bytes": data.wasted_bytes,
            "wasted_storage_human": human_size(data.wasted_bytes),
            "errors_in_last_scan": data.last_scan_errors,
        },
        "duplicates": [
            {
                "sha256": g.sha256,
                "size_bytes": g.size,
                "copies": g.count,
                "wasted_bytes": g.wasted_bytes,
                "files": list(g.paths),
            }
            for g in data.duplicate_groups
        ],
    }
    return json.dumps(payload, indent=2) + "\n"


def to_csv(data: ReportData) -> str:
    """One row per duplicate file, with the summary as commented lines at the top."""
    buf = io.StringIO()
    buf.write(f"# generated_at,{data.generated_at}\n")
    buf.write(f"# total_files_scanned,{data.total_files}\n")
    buf.write(f"# total_storage_bytes,{data.total_size}\n")
    buf.write(f"# duplicate_groups,{len(data.duplicate_groups)}\n")
    buf.write(f"# wasted_storage_bytes,{data.wasted_bytes}\n")
    writer = csv.writer(buf, lineterminator="\n")
    writer.writerow(["group", "sha256", "size_bytes", "copies_in_group", "path"])
    for i, g in enumerate(data.duplicate_groups, start=1):
        for path in g.paths:
            writer.writerow([i, g.sha256, g.size, g.count, path])
    return buf.getvalue()


def to_txt(data: ReportData) -> str:
    lines = [
        "FILE INTEGRITY REPORT",
        "=" * 60,
        f"Generated:             {data.generated_at}",
        f"Last scanned folder:   {data.last_scan_root or '-'}",
        f"Total files scanned:   {data.total_files}",
        f"Total storage size:    {human_size(data.total_size)} ({data.total_size} bytes)",
        f"Duplicate groups:      {len(data.duplicate_groups)}",
        f"Wasted storage:        {human_size(data.wasted_bytes)} ({data.wasted_bytes} bytes)",
        f"Errors in last scan:   {data.last_scan_errors}",
        "",
    ]
    if not data.duplicate_groups:
        lines.append("No duplicate files found.")
    for i, g in enumerate(data.duplicate_groups, start=1):
        lines.append(f"Group {i}: {g.count} copies of {human_size(g.size)}, wasting {human_size(g.wasted_bytes)}")
        lines.append(f"  SHA-256: {g.sha256}")
        lines.extend(f"  - {p}" for p in g.paths)
        lines.append("")
    return "\n".join(lines).rstrip() + "\n"


RENDERERS = {"json": to_json, "csv": to_csv, "txt": to_txt}


def render(data: ReportData, fmt: str) -> str:
    fmt = fmt.lower()
    if fmt not in RENDERERS:
        raise ValueError(f"Unknown report format '{fmt}'. Choose from: {', '.join(FORMATS)}")
    return RENDERERS[fmt](data)


def write_report(data: ReportData, fmt: str, out_dir: Path, filename: str | None = None) -> Path:
    """Write a report file into ``out_dir`` and return its path."""
    out_dir.mkdir(parents=True, exist_ok=True)
    stamp = datetime.now(timezone.utc).strftime("%Y%m%d-%H%M%S")
    target = out_dir / (filename or f"report-{stamp}.{fmt.lower()}")
    target.write_text(render(data, fmt), encoding="utf-8")
    return target
