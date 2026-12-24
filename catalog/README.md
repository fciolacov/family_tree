# Catalog

The catalog of files, pages, entries and the people written in them. The JSON/JSONL files here are the source of truth (in git). `build/catalog.sqlite` is built from them and can be deleted at any time.

| File | Holds |
|---|---|
| `places.json` | Villages, with the name as written and the evidence |
| `sources.jsonl` | Books and image sets (archive reference, FamilySearch group, status) |
| `images.jsonl` | One line per image: page type, legibility, whether its file label was checked |
| `media.jsonl` | One line per image used as evidence: folio, FamilySearch link, how the match was checked, `publish` rule, local copy and its SHA-256 |
| `evidence.jsonl` | One line per record that supports a tree person: type, folio/entry/family, source, media, what the record says, `proven` / `probable` / `hypothesis` |
| `files.jsonl` | One line per received or downloaded file in `D:\Downloads`: SHA-256, whether its name matches the page (`ok`, `wrong-name`, `no-name`), what it shows and the right name or page |
| `coverage.jsonl` | Per image: indexed or double-read, by which readers, whether entry counts agree |
| `index/<source>.jsonl` | One line per entry, with its **record persons**: what is written, nothing concluded |
| `names.json` | Surname clusters (spellings of one surname; a cluster is not a family) |

Rules:
- An entry id is its position on the page (`<source>/<page>:n<k>`), because boys and girls are numbered in separate columns and a number can occur twice on one page.
- A missing surname may be taken from the father **in the same record** (`surname_source: "father"`); nothing else is inferred.
- `second_reads` keeps each other reader's verdict: `same`, `close` (same given name and surname), `differs` (with that reading).
- Status `model-read` means no human has checked the entry yet.
- **FamilySearch**: images are never uploaded or re-hosted, only linked (`publish: "link-only"`), for personal use, and every fact from there cites it. Photos from contacts and archive copies are `private`.
- The tree pages list the records of each card from `evidence.jsonl` (`tools/site/build.py`). A new record in a card needs an evidence line; run `tools/catalog/check_evidence.py --files` afterwards.

Build and query (from the repo root):

```
.venv\Scripts\python.exe tools\catalog\load_readings.py --source keys-1912 --reader claude-opus=<opus.jsonl> --reader claude-sonnet=<sonnet.jsonl> --verified-labels p149 p190
.venv\Scripts\python.exe tools\catalog\build_db.py
.venv\Scripts\python.exe tools\catalog\connected.py cholak --out D:\Claude\catalog\links.md
```

Edges in the store are only what one record states: `child_of`, `godparent_of`, `surety_for`, `married`, `parents_of_same_child`. A link between two surnames is a fact about a record, not proof that the families are related.
