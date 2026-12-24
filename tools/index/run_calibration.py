"""Run one model configuration over the calibration sets in calibration/truth.json.

  python tools/index/run_calibration.py --model gemini-flash-latest --tiles 2x2 --sets keys
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(HERE.parent / "catalog"))
from catlib import archive_path  # noqa: E402
from index_pages import index_pages  # noqa: E402


def main() -> None:
    sys.stdout.reconfigure(encoding="utf-8")
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--model", required=True)
    ap.add_argument("--tiles", default="2x2")
    ap.add_argument("--sets", nargs="*", help="set ids to run (default: all)")
    ap.add_argument("--out-dir", default=r"D:\Claude\index\calib")
    a = ap.parse_args()
    cols, rows = (int(x) for x in a.tiles.lower().split("x"))
    truth = json.loads((HERE / "calibration" / "truth.json").read_text(encoding="utf-8"))
    out = Path(a.out_dir) / f"{a.model}-t{cols}x{rows}.jsonl"
    for s in truth["sets"]:
        if a.sets and s["id"] not in a.sets:
            continue
        index_pages(str(archive_path(s["dir"])), [str(p) for p in s["pages"]], s["source"], str(out), a.model,
                    tile_cols=cols, tile_rows=rows, files_by_page=s.get("files"))


if __name__ == "__main__":
    main()
