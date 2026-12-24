"""List the child folders (waypoint id and title) and the image count of a FamilySearch waypoint
JSON response saved to a file.

  python waypoints.py D:\\FamilyArchive\\work\\cholak\\wp.json
"""
from __future__ import annotations

import argparse
import re

from _common import load_json, utf8_stdout


def main() -> None:
    utf8_stdout()
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("path")
    a = ap.parse_args()
    j = load_json(a.path)
    sds = j.get("sourceDescriptions") or []
    self_uri = sds[0].get("about") if sds else None
    images = 0
    for sd in sds:
        about = str(sd.get("about") or "")
        if "ark:/61903/" in about:
            images += 1
            continue
        m = re.search(r"/waypoints/([^?]+)", about)
        if not m or about == self_uri:
            continue
        titles = sd.get("titles") or []
        title = next((t.get("value") for t in titles if t.get("lang") == "en"), None) or (titles[0].get("value") if titles else "")
        print(f"{m.group(1)}\t{title}")
    print(f"images: {images}")


if __name__ == "__main__":
    main()
