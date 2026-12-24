"""Fetch the page list of a FamilySearch image group (TH-... id).

Writes "<order> <apid>" lines to <out-dir>\\<group-id>.txt. The token is only used for this
request and is never written anywhere.

  python fs_pages.py TH-7741-145637-30328-27 --out-dir D:\\FamilyArchive\\work\\cholak\\gl12 --token <fssessionid>
"""
from __future__ import annotations

import argparse
import re
import sys
from pathlib import Path

from _common import DAS, http_get, utf8_stdout


def main() -> int:
    utf8_stdout()
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("group_id")
    ap.add_argument("--out-dir", required=True)
    ap.add_argument("--token")
    a = ap.parse_args()
    out_dir = Path(a.out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    code, body = http_get(f"{DAS}/{a.group_id}/children", a.token)
    xml = body.decode("utf-8", "replace")
    if code == 401:
        print("401 Bad or Expired session: ask the user for a fresh fssessionid.")
        return 1
    rows = []
    for tag in re.findall(r'<[^>]*\bapid="[^"]*"[^>]*>', xml):
        apid = re.search(r'apid="([^"]*)"', tag).group(1)
        m = re.search(r'order="([0-9]+)"', tag)
        if apid and m:
            rows.append((int(m.group(1)), apid))
    if not rows:
        print(f"No pages parsed (HTTP {code}). Response starts with:\n{xml[:300]}")
        return 1
    out = out_dir / f"{a.group_id}.txt"
    out.write_text("".join(f"{o} {apid}\n" for o, apid in sorted(rows)), encoding="ascii")
    print(f"pages: {len(rows)} -> {out}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
