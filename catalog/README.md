# Catalog

The catalog of files, pages, entries and the people written in them. The JSON/JSONL files here are the source of truth (in git). `build/catalog.sqlite` is built from them and can be deleted at any time.

| File | Holds |
|---|---|
| `places.json` | Villages, with the name as written and the evidence |
| `sources.jsonl` | Books and image sets (archive reference, FamilySearch group, status) |
| `images.jsonl` | One line per image: page type, legibility, whether its file label was checked |
| `media.jsonl` | One line per image used as evidence: folio, FamilySearch link, how the match was checked, `publish` rule, its file in `files.jsonl` (`file`, `local`) and the SHA-256 |
| `evidence.jsonl` | One line per record that supports a tree person: type, folio/entry/family, source, media, what the record says, `proven` / `probable` / `hypothesis` |
| `archive.json` | The archive root on this computer (`D:/FamilyArchive`); all other paths are relative to it |
| `files.jsonl` | One line per file in the archive: id (= file name), path, source, folio, image number, FamilySearch link, who sent it, `publish` rule, SHA-256, what the page shows and its `old_names` (`old_names_wrong` = names that described another page) |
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

The archive (`D:/FamilyArchive`, not in git):

| Folder | Holds | Rule |
|---|---|---|
| `familysearch/<village>/<metric-books, censuses, confession-lists>/<year>/` | Pages of books that are on FamilySearch, also when a contributor sent the photo | Never uploaded, not even to a private cloud |
| `contributed/<village>/...` | Photos of records whose archive reference is not known yet | Private |
| `families/<family>/documents`, `photos` | A family's own papers and photos; catalogued only in `private/` | Private |
| `reference/` | Articles, lists, datasets | Local |
| `inbox/` | Everything new, until it is identified | Private |
| `work/<task>/` | Crops, thumbnails, page lists, reading notes; not catalogued | Local |

File names are `<village>_<year>_<type>_<folio>_<image>.jpg` (`f` folio, `v` verso, `i` image number in the volume, `s` number in the downloaded run, `ph` contributor's photo number). **People are never in a file name**: they go into `evidence.jsonl`, and `research/archive-index.md` finds a file by person. A new file gets a line in `files.jsonl`; then run `check_files.py` and `build_index.py`.

Build and query (from the repo root):

```
.venv\Scripts\python.exe tools\catalog\load_readings.py --source keys-1912 --reader claude-opus=<opus.jsonl> --reader claude-sonnet=<sonnet.jsonl> --verified-labels p149 p190
.venv\Scripts\python.exe tools\catalog\build_db.py
.venv\Scripts\python.exe tools\catalog\check_files.py --hash
.venv\Scripts\python.exe tools\catalog\build_index.py
.venv\Scripts\python.exe tools\catalog\connected.py cholak --out D:\Claude\catalog\links.md
```

Edges in the store are only what one record states: `child_of`, `godparent_of`, `surety_for`, `married`, `parents_of_same_child`. A link between two surnames is a fact about a record, not proof that the families are related.
