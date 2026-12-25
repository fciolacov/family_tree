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
| `corrections.jsonl` | Fixes made on the image to a model reading, by person id; reapplied at every load, and the model's reading is kept in `corrected` |
| `person_links.jsonl` | A record person that **is** a tree person, with status and evidence id. The only place where identity is stated |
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

## Search for a bot

`tools/catalog/load_facts.py` loads full-record readings (cause of death, residence, marriage number, notes); `build_db.py` builds the store; `tools/catalog/find.py` answers.

```
.venv\Scripts\python.exe tools\catalog\load_facts.py --source glavan-1911 --dir D:/FamilyArchive/work/pilot1911/out --reader claude-sonnet-5.6
.venv\Scripts\python.exe tools\catalog\build_db.py
.venv\Scripts\python.exe tools\catalog\find.py --surname Ciolacov --given Dumitru --years 1911
```

- A hard book is read by two models: `load_facts.py ... --second-dir <dir> --second-reader <name>`. Where they differ, a result shows `other_readings`; a name settled on the image has `checked_on_image`.
- A bot calls `find()` and writes its answer only from the returned records, citing `cite`. No model reads the images or the whole index at question time.
- A name hit is a candidate. Only `tree` in a result states who the person is. `similar_surnames` is a suggestion for the user, never a merge.
- Entries with someone who may be alive (born less than 110 years ago, or not known to be older) are hidden by default.
- Timing on 1,002,936 synthetic mentions (546 MB, this computer, median of 5): surname 13 ms, surname + given name + years 7 ms, place 63 ms, cause 184 ms.
