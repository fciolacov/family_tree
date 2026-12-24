"""Check the archive folder against catalog/files.jsonl.

Errors (exit 1): a catalogued file is missing (or, with --hash, changed); an id, path or hash occurs twice; a file
in familysearch/, contributed/ or reference/ is not catalogued; a file is in a folder that contradicts its `publish`
rule; an unknown source. Files waiting in inbox/ are only counted.

  python tools/catalog/check_files.py [--hash]
"""
from __future__ import annotations

import argparse
import hashlib
from collections import Counter
from concurrent.futures import ThreadPoolExecutor

from catlib import CATALOG, archive_path, read_jsonl, utf8_stdout

RULE = {"familysearch": "link-only", "contributed": "private", "reference": "local"}


def main() -> None:
    utf8_stdout()
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--hash", action="store_true", help="also compare every SHA-256 (reads all files)")
    a = ap.parse_args()
    files = read_jsonl(CATALOG / "files.jsonl")
    sources = {s["id"] for s in read_jsonl(CATALOG / "sources.jsonl")}
    bad = []
    for key in ("id", "path", "sha256"):
        bad += [f"{key} twice: {v}" for v, n in Counter(f[key].lower() for f in files).items() if n > 1]
    for f in files:
        if RULE.get(f["path"].split("/")[0]) != f["publish"]:
            bad.append(f"{f['id']}: publish '{f['publish']}' does not fit {f['path']}")
        if f.get("source") and f["source"] not in sources:
            bad.append(f"{f['id']}: unknown source {f['source']}")

    def look(f: dict) -> str | None:
        p = archive_path(f["path"])
        if not p.exists():
            return f"missing: {f['path']}"
        if a.hash and hashlib.sha256(p.read_bytes()).hexdigest() != f["sha256"]:
            return f"changed: {f['path']}"
        return None

    with ThreadPoolExecutor(4) as ex:
        bad += [r for r in ex.map(look, files) if r]
    root = archive_path("")
    known = {f["path"].lower() for f in files}
    for top in RULE:
        for p in (root / top).rglob("*"):
            if p.is_file() and p.relative_to(root).as_posix().lower() not in known:
                bad.append(f"not catalogued: {p.relative_to(root).as_posix()}")
    waiting = sum(p.is_file() for p in (root / "inbox").rglob("*"))
    print(f"{len(files)} catalogued files, {sum('url' in f for f in files)} with a direct FamilySearch link, "
          f"{waiting} waiting in inbox/")
    if bad:
        raise SystemExit(f"PROBLEMS ({len(bad)}):\n  " + "\n  ".join(bad[:40]))
    print("OK")


if __name__ == "__main__":
    main()
