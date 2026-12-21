"""Crop the same column (fractions x0..x1, y0..1) of each spread and place 3 per image side by side.
Writes <out-prefix>_<first page>.png for each group of three.

  python trio.py <dir>\\full --pages 140-145 --out-prefix <dir>\\r [--x0 0.22 --x1 0.50 --y0 0.14]
"""
from __future__ import annotations

import argparse
from pathlib import Path

from PIL import Image, ImageDraw

from _common import font, parse_pages

TW, TH = 730, 1900


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("dir")
    ap.add_argument("--pages", nargs="+", required=True)
    ap.add_argument("--out-prefix", required=True)
    ap.add_argument("--x0", type=float, default=0.22)
    ap.add_argument("--x1", type=float, default=0.50)
    ap.add_argument("--y0", type=float, default=0.14)
    a = ap.parse_args()
    pages = parse_pages(a.pages)
    f = font(36)
    for i in range(0, len(pages), 3):
        group = pages[i:i + 3]
        sheet = Image.new("RGB", (TW * len(group), TH), "white")
        draw = ImageDraw.Draw(sheet)
        for k, p in enumerate(group):
            with Image.open(Path(a.dir) / f"{p}.jpg") as src:
                w, h = src.size
                crop = src.crop((int(w * a.x0), int(h * a.y0), int(w * a.x1), h)).convert("RGB")
            sheet.paste(crop.resize((TW, TH)), (k * TW, 0))
            draw.text((k * TW + 5, 5), str(p), fill="red", font=f)
        sheet.save(f"{a.out_prefix}_{group[0]}.png")
    print("ok")


if __name__ == "__main__":
    main()
