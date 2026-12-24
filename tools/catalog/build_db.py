"""Build build/catalog.sqlite from the catalog JSON/JSONL (the files in git stay the source of truth).

Tables: sources, images, media, evidence, coverage, entries, record_persons, clusters, edges, plus the views
cluster_links (edges between different surname clusters) and person_view.

Edges are what a single record states, never conclusions:
  births     child_of (child -> father, child -> mother), godparent_of (godparent -> child),
             parents_of_same_child (father <-> mother)
  marriages  married (groom <-> bride), surety_for (surety -> groom, surety -> bride)
  deaths     child_of (deceased -> father / mother)
A surname inherited from the father (surname_source = 'father') counts for the person's own cluster,
and links clusters too: it is the father's surname, written in the same record.

  python tools/catalog/build_db.py
"""
from __future__ import annotations

import json
import sqlite3

from catlib import BUILD, CATALOG, DB_PATH, Clusters, read_json, read_jsonl, utf8_stdout

SCHEMA = """
CREATE TABLE sources  (id TEXT PRIMARY KEY, kind TEXT, place TEXT, year TEXT, json TEXT);
CREATE TABLE images   (id TEXT PRIMARY KEY, source TEXT, page TEXT, file TEXT, label_verified INT,
                       page_type TEXT, legibility REAL, notes TEXT);
CREATE TABLE coverage (image TEXT, level TEXT, readers TEXT, entries INT, entry_counts_agree INT, date TEXT);
CREATE TABLE entries  (id TEXT PRIMARY KEY, image TEXT, source TEXT, event TEXT, entry_no TEXT,
                       column_ TEXT, date_as_written TEXT, reader TEXT, status TEXT);
CREATE TABLE record_persons (id TEXT PRIMARY KEY, entry TEXT, role TEXT, as_written TEXT, given TEXT,
                       patronymic TEXT, surname TEXT, surname_source TEXT, age TEXT, confidence REAL,
                       cluster TEXT, cluster_how TEXT, second_read TEXT, second_json TEXT);
CREATE TABLE media    (id TEXT PRIMARY KEY, source TEXT, folio TEXT, url TEXT, publish TEXT, check_ TEXT, json TEXT);
CREATE TABLE evidence (id TEXT PRIMARY KEY, tree TEXT, person TEXT, type TEXT, year TEXT, source TEXT, media TEXT,
                       folio TEXT, entry TEXT, family TEXT, says TEXT, status TEXT);
CREATE TABLE clusters (id TEXT PRIMARY KEY, label TEXT, how TEXT);
CREATE TABLE edges    (src TEXT, dst TEXT, type TEXT, entry TEXT, kind TEXT DEFAULT 'recorded');
CREATE INDEX ix_rp_entry ON record_persons(entry);
CREATE INDEX ix_rp_cluster ON record_persons(cluster);
CREATE INDEX ix_edges_src ON edges(src);
CREATE INDEX ix_edges_dst ON edges(dst);

CREATE VIEW person_view AS
  SELECT rp.*, e.event, e.entry_no, e.column_, e.date_as_written, e.image, i.page, i.label_verified
  FROM record_persons rp JOIN entries e ON e.id = rp.entry JOIN images i ON i.id = e.image;

-- one row per edge whose two ends have surnames (written, or the father's in the same record) in different clusters
CREATE VIEW cluster_links AS
  SELECT a.cluster AS cluster_a, b.cluster AS cluster_b, ed.type, ed.entry, ed.src, ed.dst
  FROM edges ed
  JOIN record_persons a ON a.id = ed.src
  JOIN record_persons b ON b.id = ed.dst
  WHERE a.cluster IS NOT NULL AND b.cluster IS NOT NULL AND a.cluster <> b.cluster
    AND a.surname_source IN ('written', 'father') AND b.surname_source IN ('written', 'father');
"""


def edges_for(event: str, persons: list[dict]) -> list[tuple[str, str, str]]:
    by = {}
    for p in persons:
        by.setdefault(p["role"], []).append(p["id"])
    out = []
    first = lambda r: by.get(r, [None])[0]
    if event == "births":
        child, father, mother = first("child"), first("father"), first("mother")
        for parent in (father, mother):
            if child and parent:
                out.append((child, parent, "child_of"))
        if father and mother:
            out.append((father, mother, "parents_of_same_child"))
        for g in by.get("godparent", []):
            if child:
                out.append((g, child, "godparent_of"))
    elif event == "marriages":
        groom, bride = first("groom"), first("bride")
        if groom and bride:
            out.append((groom, bride, "married"))
        for s in by.get("surety", []):
            for party in (groom, bride):
                if party:
                    out.append((s, party, "surety_for"))
    elif event == "deaths":
        dec = first("deceased")
        for parent in (first("father"), first("mother")):
            if dec and parent:
                out.append((dec, parent, "child_of"))
    return out


def main() -> None:
    utf8_stdout()
    BUILD.mkdir(exist_ok=True)
    if DB_PATH.exists():
        DB_PATH.unlink()
    db = sqlite3.connect(DB_PATH)
    db.executescript(SCHEMA)
    clusters = Clusters()
    cluster_how = {}

    for s in read_jsonl(CATALOG / "sources.jsonl"):
        db.execute("INSERT INTO sources VALUES (?,?,?,?,?)",
                   (s["id"], s.get("kind"), s.get("place"), s.get("year"), json.dumps(s, ensure_ascii=False)))
    for i in read_jsonl(CATALOG / "images.jsonl"):
        db.execute("INSERT INTO images VALUES (?,?,?,?,?,?,?,?)",
                   (i["id"], i["source"], i["page"], i.get("file"), int(bool(i.get("label_verified"))),
                    i.get("page_type"), i.get("legibility"), i.get("notes")))
    for c in read_jsonl(CATALOG / "coverage.jsonl"):
        db.execute("INSERT INTO coverage VALUES (?,?,?,?,?,?)",
                   (c["image"], c["level"], ",".join(c["readers"]), c["entries"], int(c["entry_counts_agree"]), c["date"]))

    for m in read_jsonl(CATALOG / "media.jsonl"):
        db.execute("INSERT INTO media VALUES (?,?,?,?,?,?,?)",
                   (m["id"], m["source"], m.get("folio"), m.get("url"), m["publish"], m.get("check"),
                    json.dumps(m, ensure_ascii=False)))
    for v in read_jsonl(CATALOG / "evidence.jsonl"):
        db.execute("INSERT INTO evidence VALUES (?,?,?,?,?,?,?,?,?,?,?,?)",
                   tuple(v.get(k) for k in ("id", "tree", "person", "type", "year", "source", "media", "folio",
                                            "entry", "family", "says", "status")))

    n_e = n_p = n_ed = 0
    for shard in sorted((CATALOG / "index").glob("*.jsonl")):
        for e in read_jsonl(shard):
            db.execute("INSERT INTO entries VALUES (?,?,?,?,?,?,?,?,?)",
                       (e["id"], e["image"], e["source"], e["event"], e["entry_no"], e.get("column", ""),
                        e.get("date_as_written"), e.get("reader"), e.get("status")))
            n_e += 1
            for p in e["persons"]:
                cid, how = clusters.assign(p.get("surname"), p.get("as_written"))
                if cid:
                    cluster_how.setdefault(cid, how)
                reads = p.get("second_reads", {})
                worst = min((c["agree"] for c in reads.values()),
                            key=["differs", "missing", "close", "same"].index, default=None)
                db.execute("INSERT INTO record_persons VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?)",
                           (p["id"], e["id"], p["role"], p.get("as_written"), p.get("given"), p.get("patronymic"),
                            p.get("surname"), p.get("surname_source"), p.get("age"), p.get("confidence"),
                            cid, how or None, worst, json.dumps(reads, ensure_ascii=False) if reads else None))
                n_p += 1
            for src, dst, typ in edges_for(e["event"], e["persons"]):
                db.execute("INSERT INTO edges (src, dst, type, entry) VALUES (?,?,?,?)", (src, dst, typ, e["id"]))
                n_ed += 1
    for cid, how in cluster_how.items():
        db.execute("INSERT INTO clusters VALUES (?,?,?)", (cid, clusters.label(cid), how))
    db.commit()
    n_links = db.execute("SELECT COUNT(*) FROM cluster_links").fetchone()[0]
    print(f"{DB_PATH}: {n_e} entries, {n_p} record persons, {len(cluster_how)} surname clusters, "
          f"{n_ed} edges, {n_links} links between clusters")
    db.close()


if __name__ == "__main__":
    main()
