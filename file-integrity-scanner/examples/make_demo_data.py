#!/usr/bin/env python3
"""Build the small demo folder used for the example reports.

Usage: python examples/make_demo_data.py /path/to/demo/data
It only creates new files inside the folder you name.
"""

import random
import sys
from pathlib import Path


def main(target: Path) -> None:
    random.seed(7)
    rb = random.randbytes
    for sub in ["photos/2025", "backup/photos", "documents", "cache", "tmp", "music"]:
        (target / sub).mkdir(parents=True, exist_ok=True)
    img, doc, song = rb(2_400_000), rb(180_000), rb(4_200_000)
    files = {
        "photos/2025/beach.jpg": img,
        "backup/photos/beach.jpg": img,
        "backup/photos/beach (1).jpg": img,
        "documents/invoice_march.pdf": doc,
        "documents/invoice_march_copy.pdf": doc,
        "documents/notes.txt": b"Meeting notes\n",
        "music/track01.mp3": song,
        "backup/track01.mp3": song,
        "photos/2025/sunset.jpg": rb(1_900_000),
        "cache/thumb.db": rb(50_000),
        "tmp/session.tmp": b"x",
    }
    for rel, content in files.items():
        (target / rel).write_bytes(content)
    print(f"Demo data written to {target}")


if __name__ == "__main__":
    if len(sys.argv) != 2:
        sys.exit(__doc__)
    main(Path(sys.argv[1]))
