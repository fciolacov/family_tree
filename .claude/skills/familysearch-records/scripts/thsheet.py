"""Contact sheet of numbered thumbnails <n>.jpg in a folder: small labelled cells, a map of the book.

  python thsheet.py <dir>\\th --out <dir>\\map.jpg [--cols 20]
"""
from __future__ import annotations

import argparse
import math
from pathlib import Path

from PIL import Image, ImageDraw

from _common import font

W, H = 150, 120


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("dir")
    ap.add_argument("--out", required=True)
    ap.add_argument("--cols", type=int, default=20)
    a = ap.parse_args()
    files = sorted((p for p in Path(a.dir).glob("*.jpg") if p.stat().st_size > 1000 and p.stem.isdigit()),
                   key=lambda p: int(p.stem))
    rows = max(1, math.ceil(len(files) / a.cols))
    sheet = Image.new("RGB", (W * a.cols, H * rows), "white")
    draw = ImageDraw.Draw(sheet)
    f = font(14)
    for k, p in enumerate(files):
        x, y = (k % a.cols) * W, (k // a.cols) * H
        try:
            with Image.open(p) as im:
                sheet.paste(im.convert("RGB").resize((W - 2, H - 2)), (x, y))
        except OSError:
            pass
        draw.text((x + 2, y + 2), p.stem, fill="red", font=f)
    sheet.save(a.out, "JPEG", quality=90)
    print(f"files: {len(files)}")


if __name__ == "__main__":
    main()
