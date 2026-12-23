"""Make one reading image per spread with only the columns that matter (entry number/dates/names), side by side.

Why: an image costs the reader about the same whatever its size (it is scaled to ~1568 px on the long side).
A whole spread (e.g. 4000 x 3000) arrives at ~39 % of its resolution; the name columns alone arrive at
~55-65 %, so the reader sees the handwriting more sharply for the same cost and needs fewer zooms.

  python namestrip.py <dir>\\full --pages 2-129 --out <dir>\\strips --cols 0.03:0.46,0.57:0.76 [--y0 0.10 --y1 0.99]
  python namestrip.py <dir>\\full --dedup <dir>\\dedup.json --out <dir>\\strips --cols ...

--cols: x-ranges (fractions of the spread width) to keep, left to right. Typical values are in
reference/reading.md (section "Column strips"). Always check the first strip by eye: if a column is cut,
widen the range. Output: <out>\\s<NNN>.png, labelled with the scan number. Pages that are not ordinary
entry spreads (title pages, summaries) should be read whole instead.
"""
from __future__ import annotations

import argparse
import json
import re
from pathlib import Path

from PIL import Image, ImageDraw

from _common import font, parse_pages

MAX = 1568
GAP = 12


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("dir")
    ap.add_argument("--pages", nargs="*")
    ap.add_argument("--dedup", help="dedup.json from dedup.py: read only its 'distinct' scans")
    ap.add_argument("--out", required=True)
    ap.add_argument("--cols", required=True)
    ap.add_argument("--y0", type=float, default=0.10)
    ap.add_argument("--y1", type=float, default=0.99)
    a = ap.parse_args()
    cols = [tuple(float(v) for v in c.split(":")) for c in a.cols.split(",")]
    files = {}
    for p in Path(a.dir).glob("*.jpg"):
        m = re.fullmatch(r"0*(\d+)", p.stem)
        if m:
            files[int(m.group(1))] = p
    nums = sorted(files)
    if a.pages:
        keep = set(parse_pages(a.pages))
        nums = [n for n in nums if n in keep]
    if a.dedup:
        keep = set(json.loads(Path(a.dedup).read_text(encoding="utf-8"))["distinct"])
        nums = [n for n in nums if n in keep]
    out = Path(a.out)
    out.mkdir(parents=True, exist_ok=True)
    f = font(28)
    scales = []
    for n in nums:
        with Image.open(files[n]) as src:
            w, h = src.size
            parts = [src.crop((int(w * x0), int(h * a.y0), int(w * x1), int(h * a.y1))).convert("L")
                     for x0, x1 in cols]
        sw = sum(p.width for p in parts) + GAP * (len(parts) - 1)
        sh = max(p.height for p in parts) + 40
        sheet = Image.new("L", (sw, sh), 255)
        x = 0
        for p in parts:
            sheet.paste(p, (x, 40))
            x += p.width + GAP
        k = min(1.0, MAX / max(sw, sh))
        if k < 1:
            sheet = sheet.resize((int(sw * k), int(sh * k)), Image.LANCZOS)
        ImageDraw.Draw(sheet).text((4, 2), f"scan {n}", fill=0, font=f)
        sheet.save(out / f"s{n:03d}.png")
        scales.append(k)
    print(f"{len(nums)} strips in {out}; resolution kept: {min(scales):.0%}-{max(scales):.0%} "
          f"(a whole spread would keep ~{MAX / max(Image.open(files[nums[0]]).size):.0%})")


if __name__ == "__main__":
    main()
