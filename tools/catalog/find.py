"""Find people in the catalog store. Made for a bot: import find() or run it and read the JSON.

  python tools/catalog/find.py --surname Ciolacov --given João --years 1900-1912
  python tools/catalog/find.py --surname Cholak --role deceased --cause diarreia
  python tools/catalog/find.py --text "Кишиневъ"          (free text, Cyrillic or Latin; word prefixes match)

Reads build/catalog.sqlite (run build_db.py first), read-only. Every hit carries its source, page, entry and
reading status, so an answer can always cite the record. Names match by spelling group (names.json, given_key):
a hit is a candidate, never proof of identity; only `tree` links are conclusions.
People who may be alive are left out unless include_living is set.
"""
from __future__ import annotations

import argparse
import difflib
import json
import re
import sqlite3
from functools import lru_cache

from catlib import DB_PATH, Clusters, given_key, norm_latin, utf8_stdout


def connect(path=DB_PATH) -> sqlite3.Connection:
    db = sqlite3.connect(f"file:{path}?mode=ro", uri=True)
    db.row_factory = sqlite3.Row
    return db


@lru_cache(maxsize=1)
def _clusters() -> Clusters:
    return Clusters()


def similar_surnames(db, surname: str, n: int = 5) -> list[str]:
    """Surname groups spelled almost like this one: to suggest, not to merge."""
    cid = _clusters().assign(surname)[0] or ""
    labels = dict(db.execute("SELECT id, label FROM clusters"))
    return [labels[c] for c in difflib.get_close_matches(cid, labels, n + 1, 0.75) if c != cid][:n]


def find(db, surname=None, given=None, patronymic=None, years=None, role=None, event=None, place=None,
         cause=None, text=None, limit=20, include_living=False) -> dict:
    where, args = [], []

    def add(sql, *values):
        where.append(sql)
        args.extend(values)

    if surname:
        add("rp.cluster = ?", _clusters().assign(surname)[0])
    if given:
        add("rp.given_key = ?", given_key(given))
    if years:
        add("rp.year BETWEEN ? AND ?", *years)
    if patronymic:
        add("rp.patronymic_key LIKE ?", norm_latin(patronymic)[:5] + "%")
    if role:
        add("rp.role = ?", role)
    if event:
        add("e.event = ?", event)
    if place:
        add("(rp.residence LIKE ? OR ? GLOB '*[^ -~]*')", f"%{place}%", place)  # Cyrillic: the text index decides
    match = []
    for column, value in (("cause", cause), ("place", place), (None, text)):
        words = re.findall(r"\w+", value or "")
        if value and not words:
            raise ValueError("the search text has no words")
        match += [(f"{column}: " if column else "") + f'"{w}"*' for w in words]
    if match:
        add("e.id IN (SELECT entry FROM record_text WHERE record_text MATCH ?)", " AND ".join(match))
    if not where:
        raise ValueError("give at least one search field")
    if not include_living:
        where.append("e.maybe_living = 0")
    ids = [r[0] for r in db.execute(
        "SELECT DISTINCT e.id FROM record_persons rp JOIN entries e ON e.id = rp.entry WHERE "
        + " AND ".join(where) + " ORDER BY e.year, e.event_date, e.id LIMIT ?", (*args, limit + 1))]
    out = {"records": [record(db, i) for i in ids[:limit]], "more": len(ids) > limit}
    if surname and not ids:
        out["similar_surnames"] = similar_surnames(db, surname)
    return out


def record(db, entry_id: str) -> dict:
    e = db.execute("""SELECT e.*, i.page, s.json AS source_json FROM entries e JOIN images i ON i.id = e.image
                      JOIN sources s ON s.id = e.source WHERE e.id = ?""", (entry_id,)).fetchone()
    src = json.loads(e["source_json"])
    people = []
    for p in db.execute("""SELECT rp.*, l.tree, l.person, l.status AS link_status FROM record_persons rp
                           LEFT JOIN person_links l ON l.mention = rp.id WHERE rp.entry = ? ORDER BY rp.rowid""", (entry_id,)):
        q = {"role": p["role"], "name": " ".join(x for x in (p["given"], p["patronymic"], p["surname"]) if x),
             "as_written": p["as_written"]}
        for k in ("side", "relation", "age", "marriage_no", "residence", "confidence"):
            if p[k]:
                q[k] = p[k]
        if p["surname_source"] == "father":
            q["surname_from_father"] = True
        if p["corrected"]:
            q["checked_on_image"] = True
        elif p["second_read"] == "differs":  # two readers, two names: show both, never pick one silently
            q["other_readings"] = [" ".join(x for x in (o["reading"][k] for k in ("given", "patronymic", "surname")) if x)
                                   for o in json.loads(p["second_json"]).values() if o["agree"] == "differs"]
        if p["person"]:
            q["tree"] = {"family": p["tree"], "person": p["person"], "status": p["link_status"]}
        people.append(q)
    r = {"id": e["id"], "event": e["event"], "date": e["event_date"] or e["date_as_written"], "entry_no": e["entry_no"]}
    for k in ("cause", "cause_as_written", "marginal_notes", "other_facts", "doubts"):
        if e[k]:
            r[k] = e[k]
    r |= {"people": people, "status": e["status"],
          "cite": f"{src.get('archive_ref') or src['id']}, FamilySearch {src.get('familysearch', '')}, {e['page']}, entry {e['entry_no'] or '?'}"}
    return r


def main() -> None:
    utf8_stdout()
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    for f in ("surname", "given", "patronymic", "role", "event", "place", "cause", "text"):
        ap.add_argument(f"--{f}")
    ap.add_argument("--years", type=lambda s: tuple(int(x) for x in (s.split("-") * 2)[:2]), help="1911 or 1900-1912")
    ap.add_argument("--limit", type=int, default=20)
    ap.add_argument("--include-living", action="store_true")
    a = vars(ap.parse_args())
    try:
        print(json.dumps(find(connect(), **a), ensure_ascii=False, indent=1))
    except ValueError as err:
        ap.error(str(err))


if __name__ == "__main__":
    main()
