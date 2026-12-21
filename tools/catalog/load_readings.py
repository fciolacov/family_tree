"""Load model readings of metric-book pages (tools/index JSONL) into the catalog as entries + record persons.

Two or more readings of the same pages make a double read: the first reader is the reference
reading; the others are compared person by person and the agreement is stored. Nothing is merged
into a tree person here: record persons are what is written, nothing more.

  python tools/catalog/load_readings.py --source keys-1912 ^
      --reader claude-opus=D:\\Claude\\index\\calib\\claude-opus-keys-mapped.jsonl ^
      --reader claude-sonnet=D:\\Claude\\index\\calib\\claude-sonnet-keys-mapped.jsonl ^
      --verified-labels p149 p190 p192 p194 p219 p222

Writes catalog/index/<source>.jsonl (one line per entry) and updates catalog/images.jsonl and
catalog/coverage.jsonl for the images of that source.
"""
from __future__ import annotations

import argparse
import re
from collections import defaultdict
from datetime import date

from catlib import CATALOG, norm_cyr, norm_latin, read_jsonl, utf8_stdout, write_jsonl

# Who inherits the father's surname when the record leaves it implicit.
INHERITS_FROM_FATHER = {"births": {"child", "mother"}, "deaths": {"deceased"}}


def image_key(scan: str) -> str:
    m = re.search(r"_p(\d+)$", scan) or re.search(r"(\d+)$", scan)
    return f"p{m.group(1)}" if m else scan


def entry_num(s: str | None) -> str:
    m = re.search(r"\d+", s or "")
    return m.group(0) if m else ""


def match_entry(ref: list[dict], i: int, other: list[dict]) -> dict | None:
    """The other reader's version of ref[i]: same position when both list the same entries in the
    same order (numbers equal, ignoring notes like '(female column)'); else the same number, if unique."""
    if len(ref) == len(other) and all(entry_num(a.get("entry_no")) == entry_num(b.get("entry_no")) or
                                      not entry_num(b.get("entry_no")) or "?" in (b.get("entry_no") or "")
                                      for a, b in zip(ref, other)):
        return other[i]
    n = entry_num(ref[i].get("entry_no"))
    same = [b for b in other if entry_num(b.get("entry_no")) == n]
    return same[0] if len(same) == 1 else None


def person_key(p: dict) -> tuple[str, str, str]:
    return (norm_latin(p.get("given_latin")), norm_latin(p.get("patronymic_latin")), norm_latin(p.get("surname_latin")))


def compare(ref: dict, other: dict | None) -> str:
    """'same' (identical as written or identical Latin keys), 'close' (same given + surname), 'differs', 'missing'."""
    if other is None:
        return "missing"
    if norm_cyr(ref.get("as_written")) and norm_cyr(ref.get("as_written")) == norm_cyr(other.get("as_written")):
        return "same"
    a, b = person_key(ref), person_key(other)
    if a == b:
        return "same"
    if a[0] == b[0] and a[2] == b[2]:
        return "close"
    return "differs"


def main() -> None:
    utf8_stdout()
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--source", required=True, help="source id from catalog/sources.jsonl")
    ap.add_argument("--reader", action="append", required=True, help="name=path.jsonl; the first is the reference")
    ap.add_argument("--verified-labels", nargs="*", default=[], help="images whose file label was checked on the image")
    a = ap.parse_args()

    readers = []
    for spec in a.reader:
        name, path = spec.split("=", 1)
        pages = {}
        for r in read_jsonl(path):
            if r.get("ok") and r.get("result"):
                pages[image_key(r["scan"])] = r
        readers.append((name, pages))
    ref_name, ref_pages = readers[0]

    entries, images, coverage = [], [], []
    for img in sorted(ref_pages, key=lambda k: int(re.sub(r"\D", "", k) or 0)):
        rec = ref_pages[img]
        res = rec["result"]
        ptype = res.get("page_type", "other")
        image_id = f"{a.source}/{img}"
        images.append({"id": image_id, "source": a.source, "page": img, "file": rec.get("file"),
                       "label_verified": img in a.verified_labels, "page_type": ptype,
                       "legibility": res.get("legibility"), "notes": res.get("notes", "")})
        others = [(n, p[img]["result"]) for n, p in readers[1:] if img in p]
        coverage.append({"image": image_id, "level": "double-read" if others else "indexed",
                         "readers": [ref_name] + [n for n, _ in others], "entries": len(res.get("entries", [])),
                         "entry_counts_agree": all(len(o.get("entries", [])) == len(res.get("entries", [])) for _, o in others),
                         "date": date.today().isoformat()})

        ref_entries = res.get("entries", [])
        for i, e in enumerate(ref_entries):
            # Books number boys and girls in separate columns, so an entry number can occur twice
            # on a page: the id is the position on the page, the number is kept as written.
            eid = f"{image_id}:n{i + 1}"
            # same role, same position inside that role -> same person in the other reading
            by_role_other = {}
            for n, o in others:
                oe = match_entry(ref_entries, i, o.get("entries", []))
                groups = defaultdict(list)
                for op in (oe or {}).get("persons", []):
                    groups[op["role"]].append(op)
                by_role_other[n] = groups
            seen = defaultdict(int)
            father = next((p for p in e["persons"] if p["role"] == "father"), None)
            persons = []
            for j, p in enumerate(e["persons"]):
                k = seen[p["role"]]
                seen[p["role"]] += 1
                rp = {"id": f"{eid}:r{j + 1}", "role": p["role"], "as_written": p.get("as_written", ""),
                      "given": p.get("given_latin", ""), "patronymic": p.get("patronymic_latin", ""),
                      "surname": p.get("surname_latin", ""), "surname_source": "written" if p.get("surname_latin") else "",
                      "age": p.get("age", ""), "confidence": p.get("confidence")}
                if not rp["surname"] and father and father.get("surname_latin") \
                        and p["role"] in INHERITS_FROM_FATHER.get(ptype, set()):
                    rp["surname"], rp["surname_source"] = father["surname_latin"], "father"
                checks = {}
                for n, groups in by_role_other.items():
                    lst = groups.get(p["role"], [])
                    op = lst[k] if k < len(lst) else None
                    checks[n] = {"agree": compare(p, op)}
                    if op is not None and checks[n]["agree"] != "same":
                        checks[n]["reading"] = {"as_written": op.get("as_written", ""), "given": op.get("given_latin", ""),
                                                "patronymic": op.get("patronymic_latin", ""), "surname": op.get("surname_latin", "")}
                if checks:
                    rp["second_reads"] = checks
                persons.append(rp)
            raw_no = e.get("entry_no", "")
            column = "female" if re.search(r"female|жен", raw_no, re.I) else ""
            entries.append({"id": eid, "image": image_id, "source": a.source, "event": ptype,
                            "entry_no": (re.search(r"\d+\??", raw_no) or re.search(r".*", raw_no)).group(0),
                            "entry_no_as_read": raw_no, "column": column,
                            "date_as_written": e.get("date_as_written", ""),
                            "reader": ref_name, "status": "model-read", "persons": persons})

    write_jsonl(CATALOG / "index" / f"{a.source}.jsonl", entries)
    for name, rows in (("images.jsonl", images), ("coverage.jsonl", coverage)):
        path = CATALOG / name
        keep = [r for r in (read_jsonl(path) if path.exists() else [])
                if not str(r.get("id", r.get("image", ""))).startswith(a.source + "/")]
        write_jsonl(path, keep + rows)
    n_p = sum(len(e["persons"]) for e in entries)
    agree = defaultdict(int)
    for e in entries:
        for p in e["persons"]:
            for c in p.get("second_reads", {}).values():
                agree[c["agree"]] += 1
    print(f"{a.source}: {len(images)} images, {len(entries)} entries, {n_p} record persons; "
          f"second read: {dict(agree)}")


if __name__ == "__main__":
    main()
