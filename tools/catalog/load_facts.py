"""Load full-record readings (tools/index/page-index.prompt.v2.md, one JSON per scan) into the catalog.

Writes catalog/index/<source>.jsonl and the source's lines in images.jsonl and coverage.jsonl.
Corrections made by a person or a stronger model on the image live in catalog/corrections.jsonl, so a
reload never loses them; the model's own reading stays in the entry under "corrected".

  python tools/catalog/load_facts.py --source glavan-1911 --dir D:/FamilyArchive/work/pilot1911/out --reader claude-sonnet-5.6

A hard book is read twice, by two models that do not see each other: --second-dir and --second-reader add the
other reading to each person (second_reads: same, close, differs, missing), so that find.py can say what to check.

A reading named f163.json is a folio (page id "f163"); 017.json is a scan number (page id "p017"). --scans gives a
JSON object {"f163": "<id in files.jsonl>"} that ties each page to its image file.
"""
from __future__ import annotations

import argparse
import re
from difflib import SequenceMatcher
from datetime import date
from pathlib import Path

from catlib import CATALOG, norm_latin, read_json, read_jsonl, utf8_stdout, write_jsonl

INHERITS = {"births": {"child", "mother"}, "deaths": {"deceased"}}
SIDE = {"surety_groom": "groom", "surety_bride": "bride"}
PERSON = {"patronymic_latin": "patronymic", "relation": "relation", "age": "age", "marriage_no": "marriage_no",
          "status_as_written": "status", "residence_as_written": "residence_as_written",
          "residence_latin": "residence", "religion": "religion"}
ENTRY = {"event_date": "event_date", "rite_date": "rite_date", "cause_as_written": "cause_as_written",
         "cause_pt": "cause", "burial_place": "burial_place", "officiants": "officiants",
         "other_facts": "other_facts", "doubts": "doubts"}


def text(v) -> str:
    if isinstance(v, dict):
        return "; ".join(text(x) for x in v.values() if x not in (None, "", []))
    if isinstance(v, list):
        return " | ".join(text(x) for x in v)
    return "" if v is None else str(v).strip()


def doubtful(p: dict) -> dict:
    """A model marks a doubt inside a name with (?) or ?: keep it in as_written, not in the search fields."""
    marked = False
    for k in ("given_latin", "patronymic_latin", "surname_latin"):
        if "?" in (p.get(k) or ""):
            p[k], marked = " ".join(re.sub(r"\([^)]*\)", "", p[k]).split()), True
    if marked:
        p["confidence"] = min(p.get("confidence") or 0.6, 0.6)
    return p


def full(p: dict) -> list[str]:
    return [norm_latin(p.get(k)) or "" for k in ("given_latin", "patronymic_latin", "surname_latin")]


def second_read(entry: dict, others: list[dict]) -> list[dict | None]:
    """The other reading's person for each person of this entry (same section, number and sex, then role and name)."""
    key = lambda e: (e["event"], re.sub(r"\D", "", text(e.get("no"))), e.get("sex") if e["event"] != "marriages" else None)
    other = next((o for o in others if key(o) == key(entry)), None)
    left = list(other["persons"]) if other else []
    out = []
    for p in entry["persons"]:
        same_role = [q for q in left if q["role"] == p["role"]]
        best = max(same_role, key=lambda q: SequenceMatcher(None, " ".join(full(p)), " ".join(full(q))).ratio(), default=None)
        if best:
            left.remove(best)
        out.append(best)
    return out


def verdict(p: dict, q: dict | None) -> dict:
    if q is None:
        return {"agree": "missing"}
    a, b = full(p), full(q)
    if " ".join(filter(None, a)) == " ".join(filter(None, b)):  # "Trifon Dimov": patronymic or surname, same reading
        return {"agree": "same"}
    return {"agree": "close" if (a[0], a[2]) == (b[0], b[2]) else "differs",
            "reading": {"as_written": q.get("as_written", ""), "given": q.get("given_latin", ""),
                        "patronymic": q.get("patronymic_latin", ""), "surname": q.get("surname_latin", "")}}


def main() -> None:
    utf8_stdout()
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--source", required=True)
    ap.add_argument("--dir", required=True)
    ap.add_argument("--reader", required=True)
    ap.add_argument("--scans")
    ap.add_argument("--second-dir")
    ap.add_argument("--second-reader")
    a = ap.parse_args()
    if bool(a.second_dir) != bool(a.second_reader):
        ap.error("--second-dir and --second-reader go together")
    if a.source not in {s["id"] for s in read_jsonl(CATALOG / "sources.jsonl")}:
        raise SystemExit(f"add {a.source} to catalog/sources.jsonl first")
    path = CATALOG / "corrections.jsonl"
    fixes = {c["person"]: c for c in (read_jsonl(path) if path.exists() else [])}
    used, entries, images, coverage = set(), [], [], []
    scans = read_json(Path(a.scans)) if a.scans else {}
    unknown = set(scans.values()) - {r["id"] for r in read_jsonl(CATALOG / "files.jsonl")}
    if unknown:
        raise SystemExit(f"not in files.jsonl: {sorted(unknown)}")

    for f in sorted(Path(a.dir).glob("*.json")):
        d = read_json(f)
        page = f.stem if f.stem.startswith("f") else f"p{f.stem}"
        image = f"{a.source}/{page}"
        found = d.get("entries") or []
        for e in found:
            e["event"] = e.get("event") or d["page_type"]  # a spread can hold two sections
            e["persons"] = [doubtful(p) for p in e["persons"]]
        other = []
        if a.second_dir:
            d2 = read_json(Path(a.second_dir) / f.name)
            other = d2.get("entries") or []
            for e in other:
                e["event"] = e.get("event") or d2["page_type"]
                e["persons"] = [doubtful(p) for p in e["persons"]]
        images.append({"id": image, "source": a.source, "page": page, "file": scans.get(f.stem), "label_verified": True,
                       "page_type": d["page_type"], "legibility": d.get("legibility"), "folio": text(d.get("folio")),
                       "notes": text(d.get("notes"))})
        coverage.append({"image": image, "level": "double-read" if a.second_dir else "indexed",
                         "readers": [a.reader] + ([a.second_reader] if a.second_dir else []), "entries": len(found),
                         "entry_counts_agree": not a.second_dir or len(other) == len(found), "date": date.today().isoformat()})
        for i, e in enumerate(found, 1):
            eid = f"{image}:n{i}"
            out = {"id": eid, "image": image, "source": a.source, "event": e["event"], "entry_no": re.sub(r"\s*\([жм]\)$", "", text(e.get("no"))),
                   "column": {"m": "male", "f": "female"}.get(e.get("sex"), "")}
            out |= {new: text(e[old]) for old, new in ENTRY.items() if text(e.get(old))}
            if text(e.get("marginal_notes")):
                out["marginal_notes"] = text(e["marginal_notes"])
            out |= {"date_as_written": "", "reader": a.reader, "status": "model-read"}
            persons, twins = [], second_read(e, other)
            for j, p in enumerate(e["persons"], 1):
                r = {"id": f"{eid}:r{j}", "role": "surety" if p["role"] in SIDE else p["role"]}
                if p["role"] in SIDE:
                    r["side"] = SIDE[p["role"]]
                r |= {"as_written": p.get("as_written", ""), "given": p.get("given_latin", ""),
                      "surname": p.get("surname_latin", "")}
                r["surname_source"] = "written" if r["surname"] else ""
                r |= {new: text(p[old]) for old, new in PERSON.items() if text(p.get(old))}
                r["confidence"] = p.get("confidence")
                if a.second_dir:
                    r["second_reads"] = {a.second_reader: verdict(p, twins[j - 1])}
                persons.append(r)
            for r in persons:  # corrections first, so that an inherited surname is the corrected one
                c = fixes.get(r["id"])
                if c:
                    used.add(r["id"])
                    r["corrected"] = {k: r.get(k, "") for k in c["set"]}
                    r.update(c["set"])
            fam = next((r["surname"] for r in persons if r["role"] == "father"), "")
            for r in persons:
                if not r["surname"] and fam and r["role"] in INHERITS.get(e["event"], ()):
                    r["surname"], r["surname_source"] = fam, "father"
            entries.append(out | {"persons": persons})

    lost = [k for k in fixes if k.startswith(a.source + "/") and k not in used]
    if lost:
        raise SystemExit(f"corrections that match no person: {lost}")
    write_jsonl(CATALOG / "index" / f"{a.source}.jsonl", entries)
    for name, rows in (("images.jsonl", images), ("coverage.jsonl", coverage)):
        keep = [r for r in read_jsonl(CATALOG / name) if not r.get("id", r.get("image", "")).startswith(a.source + "/")]
        write_jsonl(CATALOG / name, keep + rows)
    print(f"{a.source}: {len(images)} images, {len(entries)} entries, "
          f"{sum(len(e['persons']) for e in entries)} record persons, {len(used)} corrected")


if __name__ == "__main__":
    main()
