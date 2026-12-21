"""Families (surname clusters) linked to one cluster in the catalog store, with the record evidence.

  python tools/catalog/connected.py cholak [--out report.md]

Reads build/catalog.sqlite (run build_db.py first). Every line names the image, the entry and the
names as written (Cyrillic, then Latin), plus whether the second reader agreed. A link between two
surnames is a fact about a record, not proof that two families are related.
"""
from __future__ import annotations

import argparse
import sqlite3
from collections import defaultdict
from pathlib import Path

from catlib import DB_PATH, utf8_stdout

VERB = {"godparent_of": "godparent", "surety_for": "surety", "married": "marriage",
        "parents_of_same_child": "parents of one child"}
AGREE = {"same": "✓", "close": "≈", "differs": "✗", "missing": "–", None: ""}


def name(p) -> str:
    lat = " ".join(x for x in (p["given"], p["patronymic"], p["surname"]) if x)
    inf = ""
    if p["surname_source"] == "father":
        inf = " (husband's surname)" if p["role"] == "mother" else " (father's surname)"
    return f"{p['as_written']} ({lat}{inf}) {AGREE[p['second_read']]}".strip()


def where(p) -> str:
    v = "" if p["label_verified"] else "*"
    no = f"№{p['entry_no']}" + (" f" if p["column_"] == "female" else "")
    return f"{p['page']}{v} {no}"


def main() -> None:
    utf8_stdout()
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("cluster")
    ap.add_argument("--out")
    a = ap.parse_args()
    db = sqlite3.connect(DB_PATH)
    db.row_factory = sqlite3.Row
    P = {r["id"]: r for r in db.execute("SELECT * FROM person_view")}
    labels = {r["id"]: r["label"] for r in db.execute("SELECT id, label FROM clusters")}
    me = a.cluster
    L = []
    out = L.append

    cov = db.execute("SELECT COUNT(*) n, SUM(level='double-read') d, SUM(entry_counts_agree) c FROM coverage").fetchone()
    out(f"# Families linked to {labels.get(me, me)} in the catalog\n")
    out(f"Coverage: {cov['n']} images, {cov['d']} double-read, entry counts agree on {cov['c']}. "
        f"✓ second reader agrees, ≈ same given name and surname, ✗ differs. "
        f"`*` = image whose file label was not verified (the page number is the key file's, not a scan number). "
        f"A surety is linked to both groom and bride: the reading does not record which side he stood for.\n")

    mine = [p for p in P.values() if p["cluster"] == me]
    out(f"## {labels.get(me, me)} people as written ({len(mine)})\n")
    out("| Image, entry | Event | Role | As written (Latin) | Date as written |")
    out("|---|---|---|---|---|")
    for p in sorted(mine, key=lambda p: (int(p["page"][1:]), p["entry"], p["id"])):
        out(f"| {where(p)} | {p['event']} | {p['role']} | {name(p)} | {p['date_as_written'] or ''} |")

    links = defaultdict(list)
    for r in db.execute("SELECT * FROM cluster_links WHERE cluster_a = ? OR cluster_b = ?", (me, me)):
        other = r["cluster_b"] if r["cluster_a"] == me else r["cluster_a"]
        links[other].append(r)
    out(f"\n## Linked surnames ({len(links)})\n")
    out("| Surname | Links | Kinds |")
    out("|---|---|---|")
    order = sorted(links, key=lambda c: (-len({r["entry"] for r in links[c]}), labels.get(c, c)))
    for c in order:
        kinds = defaultdict(set)
        for r in links[c]:
            kinds[VERB.get(r["type"], r["type"])].add(r["entry"])
        k = ", ".join(f"{v} ×{len(s)}" for v, s in sorted(kinds.items()))
        out(f"| {labels.get(c, c)} | {len({r['entry'] for r in links[c]})} | {k} |")

    out("\n## Evidence\n")
    for c in order:
        out(f"**{labels.get(c, c)}**")
        for entry in sorted({r["entry"] for r in links[c]}):
            rs = [r for r in links[c] if r["entry"] == entry]
            parts = []
            for r in rs:
                s, d = P[r["src"]], P[r["dst"]]
                parts.append(f"{name(s)} — {VERB.get(r['type'], r['type'])} → {name(d)}")
            p0 = P[rs[0]["src"]]
            out(f"- {where(p0)} ({p0['event']}, {p0['date_as_written'] or 'no date'}): " + "; ".join(parts))
        out("")

    text = "\n".join(L)
    print(text)
    if a.out:
        Path(a.out).write_text(text + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
