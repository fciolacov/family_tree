"""Cut an image into cols x rows overlapping JPEG tiles (6% overlap), column by column.

Import make_tiles(), or run it directly to tile several files:
  python tools/index/tiles.py a.jpg b.jpg --out-dir D:\\x --cols 2 --rows 2
"""
from __future__ import annotations

import argparse
from pathlib import Path

from PIL import Image

OVERLAP = 0.06


def make_tiles(file: str | Path, cols: int, rows: int, out_dir: str | Path) -> list[str]:
    """Return the tile paths in reading order (column by column, top to bottom).
    With a 1x1 grid, return the file itself. Existing tiles are reused."""
    file = Path(file)
    if cols * rows <= 1:
        return [str(file)]
    out_dir = Path(out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    paths: list[str] = []
    with Image.open(file) as img:
        w, h = img.size
        tw, th = w / cols, h / rows
        ox, oy = tw * OVERLAP, th * OVERLAP
        for c in range(cols):
            for r in range(rows):
                p = out_dir / f"{file.stem}_c{c}r{r}.jpg"
                if not p.exists():
                    box = (int(max(0, c * tw - ox)), int(max(0, r * th - oy)),
                           int(min(w, (c + 1) * tw + ox)), int(min(h, (r + 1) * th + oy)))
                    img.crop(box).convert("RGB").save(p, "JPEG", quality=90)
                paths.append(str(p))
    return paths


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("files", nargs="+")
    ap.add_argument("--out-dir", required=True)
    ap.add_argument("--cols", type=int, default=2)
    ap.add_argument("--rows", type=int, default=2)
    a = ap.parse_args()
    for f in a.files:
        make_tiles(f, a.cols, a.rows, a.out_dir)
        print(f"tiled {f}")


if __name__ == "__main__":
    main()
