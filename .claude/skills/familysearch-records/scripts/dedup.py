"""Find re-photographed spreads (the same spread filmed twice, one after the other) so readers skip them.

Method: for each full image, the ink profile down two handwriting columns (rows of ink summed across the
column). Neighbouring images n and n+1 are compared by correlation, allowing a vertical shift. The printed
form is the same on every page, so whole-image pixel comparisons do not work; the handwriting rows do.

Calibrated 2026-12-23 on the Şop-Taraclia 1919 births (64 known duplicate pairs, 63 known distinct pairs):
duplicates 0.56-1.0 (60 of 64 at >= 0.85), distinct pairs at most 0.78. So:
  score >= --dup (0.85)       duplicate: skip the second image
  score <  --distinct (0.80)  different spreads
  in between                  unsure: both are kept (read both)
A missed duplicate only costs a second reading; a false duplicate would lose a page, so the
thresholds err on the side of keeping.

  python dedup.py <dir>\\full --out <dir>\\dedup [--cols 0.26:0.46,0.57:0.76] [--pages 2-129]

--cols: two (or more) x-ranges of handwriting columns, as fractions of the spread width
(default: parents and godparents columns of the usual births form). Writes <out>.json and prints the
list of distinct scans. Image names: <n>.jpg or zero-padded (001.jpg).
"""
from __future__ import annotations

import argparse
import json
import re
from pathlib import Path

from PIL import Image, ImageOps

from _common import parse_pages

ROWS, COLW, SHIFT = 300, 40, 20


def profile(path: Path, x0: float, x1: float) -> list[float]:
    with Image.open(path) as im:
        w, h = im.size
        im.draft("L", (w // 4, h // 4))
        g = im.convert("L")
        w, h = g.size
        c = g.crop((int(w * x0), int(h * .25), int(w * x1), int(h * .95)))
        c = ImageOps.autocontrast(c).resize((COLW, ROWS), Image.BILINEAR)
        px = c.tobytes()
    rows = [sum(255 - px[r * COLW + x] for x in range(COLW)) for r in range(ROWS)]
    m = sum(rows) / ROWS
    return [v - m for v in rows]


def corr(a: list[float], b: list[float]) -> float:
    best = -1.0
    for s in range(-SHIFT, SHIFT + 1):
        lo, hi = max(0, s), min(ROWS, ROWS + s)
        num = sum(a[i] * b[i - s] for i in range(lo, hi))
        da = sum(a[i] * a[i] for i in range(lo, hi)) ** .5
        db = sum(b[i - s] * b[i - s] for i in range(lo, hi)) ** .5
        if da and db:
            best = max(best, num / (da * db))
    return best


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("dir")
    ap.add_argument("--out", required=True)
    ap.add_argument("--cols", default="0.26:0.46,0.57:0.76")
    ap.add_argument("--pages", nargs="*")
    ap.add_argument("--dup", type=float, default=0.85)
    ap.add_argument("--distinct", type=float, default=0.80)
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
    prof = {n: [profile(files[n], x0, x1) for x0, x1 in cols] for n in nums}
    pairs, dup_of, unsure = [], {}, []
    for n in nums:
        if n + 1 not in prof:
            continue
        score = round(sum(corr(p, q) for p, q in zip(prof[n], prof[n + 1])) / len(cols), 3)
        pairs.append([n, n + 1, score])
        if score >= a.dup and n not in dup_of:
            dup_of[n + 1] = n
        elif score >= a.distinct:
            unsure.append([n, n + 1, score])
    distinct = [n for n in nums if n not in dup_of]
    Path(a.out + ".json").write_text(json.dumps(
        {"distinct": distinct, "duplicate_of": dup_of, "unsure": unsure, "pairs": pairs, "cols": cols,
         "thresholds": {"dup": a.dup, "distinct": a.distinct}}, indent=1), encoding="utf-8")
    print(f"{len(nums)} images, {len(dup_of)} duplicates skipped, {len(unsure)} unsure pairs kept, "
          f"{len(distinct)} to read")
    print("distinct:", ",".join(map(str, distinct)))
    if unsure:
        print("unsure (both kept):", "; ".join(f"{x}-{y}:{s}" for x, y, s in unsure))


if __name__ == "__main__":
    main()
