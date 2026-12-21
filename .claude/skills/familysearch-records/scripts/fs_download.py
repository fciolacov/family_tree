"""Download pages of an image group as <out-dir>\\<order>.jpg. Skips files that already exist.

thumb = small preview (works without a session); full = full-resolution image via deepzoom
(needs the session token, which is never stored).

  python fs_download.py <list.txt> --out-dir <dir>\\th --kind thumb
  python fs_download.py <list.txt> --out-dir <dir>\\full --orders 140-187 --kind full --token <fssessionid>
"""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

from _common import DAS, DZ, http_get, parse_pages, utf8_stdout


def main() -> int:
    utf8_stdout()
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("list_file", help='"<order> <apid>" lines, from fs_pages.py')
    ap.add_argument("--out-dir", required=True)
    ap.add_argument("--orders", nargs="*", help="e.g. 52,73,93 or 140-187 (default: all)")
    ap.add_argument("--kind", choices=["thumb", "full"], default="thumb")
    ap.add_argument("--token", help="required for full images; never stored")
    a = ap.parse_args()
    if a.kind == "full" and not a.token:
        ap.error("full images need --token (the fssessionid value)")
    out_dir = Path(a.out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    pages = {}
    for line in Path(a.list_file).read_text(encoding="utf-8").splitlines():
        parts = line.split()
        if len(parts) >= 2:
            pages[int(parts[0])] = parts[1]
    orders = parse_pages(a.orders) if a.orders else sorted(pages)

    ok = skipped = 0
    failed: list[str] = []
    for o in orders:
        apid = pages.get(o)
        if not apid:
            failed.append(f"{o}(no apid)")
            continue
        dest = out_dir / f"{o}.jpg"
        if dest.exists() and dest.stat().st_size > 1000:
            skipped += 1
            continue
        if a.kind == "thumb":
            code, body = http_get(f"{DAS}/{apid}/thumb_p200.jpg")
        else:
            code, body = http_get(f"{DZ}/{apid}/dist.jpg", a.token)
        if code == 401:
            print(f"401 Bad or Expired session: ask the user for a fresh fssessionid. Stopped at order {o}.")
            break
        if code != 200:
            failed.append(f"{o}({code})")
            continue
        dest.write_bytes(body)
        ok += 1
    print(f"downloaded: {ok}  skipped(existing): {skipped}  failed: {len(failed)} {' '.join(failed)}")
    # Full images under ~150 KB are usually blank pages or covers. (Thumbnail sizes, 3-8 KB, don't
    # separate blank pages from title pages: use the thsheet.py contact sheet for that.)
    if a.kind == "full":
        for o in orders:
            f = out_dir / f"{o}.jpg"
            if f.exists() and f.stat().st_size < 150_000:
                print(f"small (maybe blank): {o} {f.stat().st_size // 1024} KB")
    return 0


if __name__ == "__main__":
    sys.exit(main())
