"""Duplicate grouping and wasted-space maths."""

from __future__ import annotations

from dataclasses import replace
from pathlib import Path

from file_integrity.scanner import scan_directory
from tests.conftest import sha


def test_duplicate_groups_are_correct(tree: Path, db, config) -> None:
    scan_directory(tree, db, config)
    groups = db.duplicate_groups()
    by_hash = {g.sha256: g for g in groups}

    assert len(groups) == 2
    hello = by_hash[sha(b"hello world")]
    assert hello.count == 3
    assert hello.wasted_bytes == 2 * len(b"hello world")

    photo = by_hash[sha(b"\xff\xd8" + b"x" * 5000)]
    assert photo.count == 2
    assert photo.wasted_bytes == 5002


def test_same_size_different_content_is_not_duplicate(tree: Path, db, config) -> None:
    scan_directory(tree, db, config)
    for g in db.duplicate_groups():
        assert not any(p.endswith("same_size_1.txt") for p in g.paths)


def test_empty_files_ignored_by_default_but_optional(tree: Path, db, config) -> None:
    scan_directory(tree, db, config)
    assert all(g.size > 0 for g in db.duplicate_groups(ignore_empty=True))
    with_empty = db.duplicate_groups(ignore_empty=False)
    assert len(with_empty) == 3
    empty_group = next(g for g in with_empty if g.size == 0)
    assert empty_group.wasted_bytes == 0


def test_groups_sorted_by_wasted_space(tree: Path, db, config) -> None:
    scan_directory(tree, db, config)
    wasted = [g.wasted_bytes for g in db.duplicate_groups()]
    assert wasted == sorted(wasted, reverse=True)
