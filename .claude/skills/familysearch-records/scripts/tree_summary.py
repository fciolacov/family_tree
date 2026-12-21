"""Summarise FamilySearch tree-search results: one line per person.

  python tree_summary.py search1.json search2.json
"""
from __future__ import annotations

import argparse

from _common import load_json, utf8_stdout


def main() -> None:
    utf8_stdout()
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("files", nargs="+")
    a = ap.parse_args()
    for f in a.files:
        j = load_json(f)
        print(f"=== {f}  (results: {j.get('results')})")
        for e in j.get("entries") or []:
            people = ((e.get("content") or {}).get("gedcomx") or {}).get("persons") or []
            p = next((x for x in people if x.get("id") == e.get("id")), people[0] if people else {})
            d = p.get("display") or {}
            print(f"{e.get('id')} | {d.get('name')} | b. {d.get('birthDate')} {d.get('birthPlace')}"
                  f" | d. {d.get('deathDate')} {d.get('deathPlace')}")


if __name__ == "__main__":
    main()
