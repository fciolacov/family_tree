"""Contact sheet of numbered pages <from>..<to> in a folder (files named <n>.jpg), 8 per row.

  python sheetn.py <dir> 140 187 --out sheet.jpg
"""
from __future__ import annotations

import argparse
import math
from pathlib import Path

from PIL import Image, ImageDraw

from _common import font

W, H, COLS = 400, 320, 8


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("dir")
    ap.add_argument("first", type=int)
    ap.add_argument("last", type=int)
    ap.add_argument("--out", required=True)
    a = ap.parse_args()
    files = [p for n in range(a.first, a.last + 1) if (p := Path(a.dir) / f"{n}.jpg").exists()]
    rows = max(1, math.ceil(len(files) / COLS))
    sheet = Image.new("RGB", (W * COLS, H * rows), "white")
    draw = ImageDraw.Draw(sheet)
    f = font(26)
    for k, p in enumerate(files):
        x, y = (k % COLS) * W, (k // COLS) * H
        with Image.open(p) as im:
            sheet.paste(im.convert("RGB").resize((W, H)), (x, y))
        draw.text((x + 4, y + 4), p.stem, fill="red", font=f)
    sheet.save(a.out)
    print(f"files: {len(files)}")


if __name__ == "__main__":
    main()
