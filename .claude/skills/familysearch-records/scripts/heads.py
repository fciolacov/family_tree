"""Stack a horizontal strip (fractions of the page) of each page vertically, labelled.
A cheap way to read the headers of many pages at once.

  python heads.py <dir> --pages 52,73,93 --out heads.jpg [--y0 0 --y1 0.18 --x0 0 --x1 1]
"""
from __future__ import annotations

import argparse
from pathlib import Path

from PIL import Image, ImageDraw

from _common import font, parse_pages

WIDTH = 1800


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("dir")
    ap.add_argument("--pages", nargs="+", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--y0", type=float, default=0.0)
    ap.add_argument("--y1", type=float, default=0.18)
    ap.add_argument("--x0", type=float, default=0.0)
    ap.add_argument("--x1", type=float, default=1.0)
    a = ap.parse_args()
    f = font(34)
    strips = []
    for p in parse_pages(a.pages):
        with Image.open(Path(a.dir) / f"{p}.jpg") as src:
            w, h = src.size
            box = (int(w * a.x0), int(h * a.y0), int(w * a.x1), int(h * a.y1))
            crop = src.crop(box).convert("RGB")
        crop = crop.resize((WIDTH, int(WIDTH * crop.height / crop.width)))
        ImageDraw.Draw(crop).text((4, 4), str(p), fill="red", font=f)
        strips.append(crop)
    sheet = Image.new("RGB", (WIDTH, sum(s.height for s in strips)), "white")
    y = 0
    for s in strips:
        sheet.paste(s, (0, y))
        y += s.height
    sheet.save(a.out, "JPEG", quality=90)
    print("ok")


if __name__ == "__main__":
    main()
