"""Print a Family Tree person's family (from /platform/tree/persons/<id>/families) and,
optionally, the attached sources (from /platform/tree/persons/<id>/sources).

  python person_summary.py families.json [--sources sources.json]
"""
from __future__ import annotations

import argparse

from _common import first_title, load_json, tail, utf8_stdout


def main() -> None:
    utf8_stdout()
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("families_json")
    ap.add_argument("--sources")
    a = ap.parse_args()
    f = load_json(a.families_json)
    print("=== PERSONS")
    for p in f.get("persons") or []:
        d = p.get("display") or {}
        print(f"{p.get('id')} | {d.get('name')} | {d.get('gender')} | b. {d.get('birthDate')} {d.get('birthPlace')}"
              f" | d. {d.get('deathDate')} {d.get('deathPlace')}")
        for fact in p.get("facts") or []:
            print(f"     fact: {tail(fact.get('type'))} {(fact.get('date') or {}).get('original')} {(fact.get('place') or {}).get('original')}")
    print("=== RELATIONSHIPS")
    for r in f.get("relationships") or []:
        print(f"{tail(r.get('type'))}: {(r.get('person1') or {}).get('resourceId')} - {(r.get('person2') or {}).get('resourceId')}")
    for r in f.get("childAndParentsRelationships") or []:
        print(f"child {(r.get('child') or {}).get('resourceId')} of father {(r.get('parent1') or {}).get('resourceId')}"
              f" / mother {(r.get('parent2') or {}).get('resourceId')}")
    if a.sources:
        s = load_json(a.sources)
        print("=== SOURCES")
        for sd in s.get("sourceDescriptions") or []:
            print(f"- {first_title(sd)} | {sd.get('about')}")


if __name__ == "__main__":
    main()
