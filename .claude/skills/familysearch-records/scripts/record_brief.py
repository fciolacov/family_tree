"""Compact view of FamilySearch record persona JSON files (from /platform/records/personas/<id>):
title, people with facts and roles, relationships, image ark.

  python record_brief.py rec1.json rec2.json
"""
from __future__ import annotations

import argparse
import re
from pathlib import Path

from _common import first_title, tail, utf8_stdout
import json


def main() -> None:
    utf8_stdout()
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("files", nargs="+")
    a = ap.parse_args()
    for file in a.files:
        raw = Path(file).read_text(encoding="utf-8-sig")
        j = json.loads(raw)
        title = next((t for t in (first_title(sd) for sd in j.get("sourceDescriptions") or []) if t), None)
        print(f"=== {file} : {title}")
        names = {}
        for p in j.get("persons") or []:
            n = None
            if p.get("names"):
                forms = p["names"][0].get("nameForms") or []
                n = forms[0].get("fullText") if forms else None
            names["#" + str(p.get("id"))] = n
            facts = "; ".join(
                f"{tail(x.get('type'))} {(x.get('date') or {}).get('original')} {(x.get('place') or {}).get('original')} {x.get('value')}"
                for x in p.get("facts") or [])
            age = next((v.get("text") for fld in p.get("fields") or [] for v in fld.get("values") or []
                        if re.search("AGE", str(v.get("labelId")))), None)
            print(f"  {n} [{tail((p.get('gender') or {}).get('type'))}] age={age} :: {facts}")
        for r in j.get("relationships") or []:
            print(f"  rel {tail(r.get('type'))}: {names.get((r.get('person1') or {}).get('resource'))}"
                  f" -> {names.get((r.get('person2') or {}).get('resource'))}")
        m = re.search(r"ark:/61903/3:1:[0-9A-Z-]+", raw)
        print(f"  image: {m.group(0) if m else ''}")


if __name__ == "__main__":
    main()
