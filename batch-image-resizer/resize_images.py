"""Batch image resizer for Windows (works on any OS).

Resizes every JPG, JPEG, PNG and WEBP image in an input folder and saves the
results to a separate output folder. Originals are never modified.

Usage:
    python resize_images.py INPUT_FOLDER OUTPUT_FOLDER --width 800 --height 600
    python resize_images.py photos out --width 1200            (height follows aspect ratio)
    python resize_images.py photos out --width 800 --height 800 --no-keep-aspect
"""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

from PIL import Image, ImageOps

SUPPORTED = {".jpg", ".jpeg", ".png", ".webp"}


def target_size(orig: tuple[int, int], width: int | None, height: int | None, keep_aspect: bool) -> tuple[int, int]:
    ow, oh = orig
    if not width and not height:
        raise ValueError("Give --width, --height, or both.")
    if not keep_aspect:
        return (width or ow, height or oh)
    if width and height:
        scale = min(width / ow, height / oh)  # fit inside the box
    elif width:
        scale = width / ow
    else:
        scale = height / oh
    return (max(1, round(ow * scale)), max(1, round(oh * scale)))


def unique_path(path: Path) -> Path:
    if not path.exists():
        return path
    i = 1
    while True:
        candidate = path.with_name(f"{path.stem}_{i}{path.suffix}")
        if not candidate.exists():
            return candidate
        i += 1


def resize_one(src: Path, dst_dir: Path, width, height, keep_aspect, quality, overwrite) -> Path:
    with Image.open(src) as im:
        im = ImageOps.exif_transpose(im)  # respect camera rotation
        size = target_size(im.size, width, height, keep_aspect)
        out = im.resize(size, Image.Resampling.LANCZOS)
        dst = dst_dir / src.name
        if not overwrite:
            dst = unique_path(dst)
        ext = src.suffix.lower()
        save_kwargs = {}
        if ext in (".jpg", ".jpeg"):
            if out.mode in ("RGBA", "P", "LA"):
                out = out.convert("RGB")
            save_kwargs = {"quality": quality, "optimize": True, "subsampling": 0}
        elif ext == ".webp":
            save_kwargs = {"quality": quality, "method": 6}
        elif ext == ".png":
            save_kwargs = {"optimize": True}
        out.save(dst, **save_kwargs)
        return dst


def main(argv=None) -> int:
    p = argparse.ArgumentParser(description="Resize JPG/JPEG/PNG/WEBP images in bulk.")
    p.add_argument("input", type=Path, help="Folder with the original images")
    p.add_argument("output", type=Path, help="Folder for resized copies (created if missing)")
    p.add_argument("--width", type=int, help="Target width in pixels")
    p.add_argument("--height", type=int, help="Target height in pixels")
    p.add_argument("--no-keep-aspect", action="store_true", help="Stretch to exact width x height")
    p.add_argument("--quality", type=int, default=92, help="JPG/WEBP quality 1-100 (default 92)")
    p.add_argument("--recursive", action="store_true", help="Include subfolders")
    p.add_argument("--overwrite", action="store_true", help="Replace files already in the output folder")
    a = p.parse_args(argv)

    if not a.input.is_dir():
        print(f"Input folder not found: {a.input}", file=sys.stderr)
        return 2
    if a.input.resolve() == a.output.resolve():
        print("Output folder must be different from the input folder.", file=sys.stderr)
        return 2
    if not a.width and not a.height:
        print("Give --width, --height, or both.", file=sys.stderr)
        return 2
    a.output.mkdir(parents=True, exist_ok=True)

    pattern = "**/*" if a.recursive else "*"
    files = [f for f in a.input.glob(pattern) if f.is_file() and f.suffix.lower() in SUPPORTED]
    done = failed = 0
    for f in files:
        dst_dir = a.output / f.parent.relative_to(a.input) if a.recursive else a.output
        dst_dir.mkdir(parents=True, exist_ok=True)
        try:
            dst = resize_one(f, dst_dir, a.width, a.height, not a.no_keep_aspect, a.quality, a.overwrite)
            print(f"OK   {f.name} -> {dst}")
            done += 1
        except Exception as e:  # keep going on a bad file
            print(f"FAIL {f.name}: {e}", file=sys.stderr)
            failed += 1
    print(f"\nDone: {done} resized, {failed} failed, {len(files)} found.")
    return 0 if failed == 0 else 1


if __name__ == "__main__":
    sys.exit(main())
