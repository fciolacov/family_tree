---
name: familysearch-records
description: Browse, download, read and translate FamilySearch record images and Family Tree data. Covers image groups (TH-...), image arks (3:1:...), waypoint folders, metric books from Bessarabia (Russian Empire and Romanian era) and Family Tree searches. Use when the user pastes a FamilySearch link or fssessionid, asks to read or translate a church book page, wants a register searched for a family, or continues a genealogy research session (e.g. the Cholak/Glavan research).
---

# FamilySearch records: download, read, translate

Reference files (read them when needed):
- `reference/api.md`: endpoints that work, errors, collection ids.
- `reference/reading.md`: column layouts of metric books, old orthography, Romanian terms, name equivalences, Julian dates, how to transcribe.

Scripts live in `scripts/` next to this file. They are Python 3: run them with the repo venv, `.venv\Scripts\python.exe <skill dir>\scripts\x.py ...` (from the repo root; `python -m venv .venv` + `pip install -r requirements.txt` sets it up). Each script has `--help`.

## 1. Session token: rules

- The user pastes a fresh `fssessionid` value from their signed-in browser. Use it as `Authorization: Bearer <token>`.
- **Never write the token to any file**: not to scripts, notes, memory, handoff files or logs. Pass it only as a command argument (`--token`) or in a curl header.
- **Never pass the token to a subagent.** Download first, then give the agent local image paths.
- A **401 "Bad or Expired session"** means it expired. Ask the user for a new one, and don't retry in a loop.
- At the end of the session, remind the user to **sign out of FamilySearch** so the token stops working.

## 1b. Standing search list: genealogy of João Ciolacov / Ioann Cholak

In **every** register read for this genealogy, look for all four families, in any role (parent, mother's maiden name, godparent, surety, witness, deceased), with all variants. The variants come from the research so far (`D:\FamilyArchive\work\cholak\CHOLAK_RESEARCH_HANDOFF.md` §3 and the Topal/Morak/Arabadzhi notes); check that file for new variants before each session.
- **Cholak**: Чолак, Чолаков, Чолакогло/Чалакогло, Челак, Чулаков, Чолакоглу; Cholak, Cholakov, Ciolacov, Ciolac, Celac, Ciclac.
- **Topal** (also recorded as "Terziev" for Yani Gospodinov): Топал, Топалов; Topal, Topala, Topalov.
- **Morakov**: Морак, Мораков/Моракова; Moracov, Morakov, Morac(a). Also flag Sarakov/Saracov (similar-looking) and Gulov/Gulova (Matrona's probable first husband).
- **Arabadzhi**: Арабаджи, Арабаджиев; Arabadzhi, Arabagi, Arabadji, Arabagiu. At Taraclia (Akkerman) the scribe also writes the same men as "Rabadji".
Pass this list to every `metric-book-reader` brief, and report a negative result for each surname that is not found.

## 2. Where files go

- Work files (page lists, thumbnails, crops, JSON): `D:\FamilyArchive\work\<task>\...` (e.g. `D:\FamilyArchive\work\cholak\gl9\`). Never C:.
- Page images worth keeping: `D:\FamilyArchive\familysearch\<village>\<metric-books|censuses|confession-lists>\<year>\<village>_<year>_<type>_<folio>_<image>.jpg`, with a line in `catalog/files.jsonl` (folders and naming: `catalog/README.md`). Never put people's names in a file name (46 of 177 were wrong): they go into `evidence.jsonl`. Then run `tools\catalog\check_files.py` and `build_index.py`. To find a file by person: `research/archive-index.md`.
- Files people send: `D:\FamilyArchive\inbox\<sender>\` until the page is identified.
- Never upload anything from `D:\FamilyArchive\familysearch\`, not even to a private cloud.
- Research notes: if the task has a handoff file or a CHECKED list (e.g. `D:\FamilyArchive\work\cholak\CHOLAK_RESEARCH_HANDOFF.md`, `CHECKED.md`), read it first, and update it at the end with what was read and found.

## 3. Workflow for a book (TH- image group)

The goal is to look at as few full images as possible: each one costs a lot of context.

1. **Page list**
   `python scripts\fs_pages.py TH-xxxx --out-dir D:\FamilyArchive\work\<task>\<book> --token <t>`
   This writes `<GroupId>.txt` with one "order apid" pair per line.
2. **Map of the book**
   - `python scripts\fs_download.py <txt> --out-dir <dir>\th --kind thumb` downloads every thumbnail (no token needed).
   - `python scripts\thsheet.py <dir>\th --out <dir>\map.jpg --cols 20` builds a contact sheet.
   - Look at the map and find the title pages (large centred text), the section starts (births / marriages / deaths) and the blank pages.
3. **Title pages**: download the full images of the candidate title pages only, then read them with `heads.py` (top strip of each page, stacked) to identify the village and year of each section.
4. **Full images of the needed section only**
   `python scripts\fs_download.py <txt> --out-dir <dir>\full --orders 140-187 --kind full --token <t>`
   The script skips files it already has and flags small (probably blank) pages.
5. **Read** with crops instead of whole spreads:
   `python scripts\trio.py <dir>\full --pages 140-145 --out-prefix <dir>\r --x0 X0 --x1 X1 --y0 Y0`
   This puts the same column of 3 pages side by side in one PNG; `reference/reading.md` has the X/Y values for each book part. Then Read the PNGs.
   For many pages, or when only a list of matches is needed, delegate the reading to the `metric-book-reader` agent (section 5).
6. **Zoom** into a single entry when a name is unclear: crop a narrower window (e.g. `trio.py <dir> --pages 149 --out-prefix <out> --x0 0.30 --x1 0.45 --y0 0.40`) before deciding.

For **image arks in waypoint folders** (Moldova collection 1943763 and similar):
- Fetch the folder JSON from `api.familysearch.org/platform/records/waypoints/...` (curl with the token), save it, and list it with `scripts\waypoints.py <saved.json>`.
- If the order looks wrong, walk the `images/<ark>` "next" links.
- Download each image with the deepzoom URL.

## 4. Fetching with curl

The user's settings allow `Bash(curl *familysearch.org*)`. A single plain command runs without a prompt:

```
curl -s -H "Authorization: Bearer $T" -o D:/FamilyArchive/work/<task>/x.jpg "https://sg30p0.familysearch.org/service/records/storage/deepzoomcloud/dz/v1/<ark>/dist.jpg"
```

Write the token literally in the command (shell variables don't persist between calls). Don't echo it into files.

## 5. Delegating reading to the `metric-book-reader` agent

The agent runs on **Sonnet** (set in `.claude/agents/metric-book-reader.md`): on the Dec 2026 calibration it found the same entries as Opus at about half the cost. You (the caller) verify every match on the original before it counts.

**Prepare the book before delegating** (this is what saves the usage limit; most of the cost of a reading agent is mapping the book, finding duplicates and re-opening full spreads):
1. **Map it yourself** from the thumbnail contact sheet: the scan ranges of each part (births, marriages, deaths), title pages, summaries.
2. **Remove re-shoots**: `python scripts\dedup.py <dir>\full --out <dir>\dedup --pages <range> --cols <two name columns>`. It keeps both images whenever it is unsure (calibrated 2026-12-23 on two books: 0 pages wrongly skipped; a few duplicates kept).
3. **Make name-column strips** for each part, with the column ranges of that form (`reference/reading.md`, "Column strips"):
   `python scripts\namestrip.py <dir>\full --dedup <dir>\dedup.json --pages <part range> --out <dir>\strips_<part> --cols <ranges>`.
   Read the first strip of each part yourself to check that no column is cut. Title pages, summaries and odd pages stay whole.
4. **Give the agent**: the strips folder and the list of strips; the full-image folder (for its zooms); the part, village, year and calendar; the search list (section 1b) and the people of interest; the transcription file path. Tell it the book is already mapped and deduplicated.
5. **Split** big books into agents of about 30–40 strips each (one part per agent where possible).

Without strips (a few spreads, or an unusual layout), give it:
- the local image folder and the page numbers (already downloaded: **the agent has no token and must not get one**);
- the book part (births, marriages or deaths), the village, the year and the calendar;
- what to look for: surnames with all variants, given names, and the people of interest with their known facts;
- where to write its transcription file (`D:\FamilyArchive\work\<task>\<book>\transcript_<part>_<pages>.md`; the final version is copied to `research/transcripts/`).

It returns the matching entries transcribed and translated, plus a list of pages it could not read. Check any key entry yourself on the original crop before treating it as proven.

## 6. Reporting findings

- Quote each entry with its scan number, entry number and date as written (Julian).
- Separate **proven** facts (stated in a record), **probable** ones (consistent ages or names) and **hypotheses**.
- Record negative results too ("1913–1922 marriages read: no X"). They save future sessions from repeating the work.
- Update the task's CHECKED list and handoff file before ending.

## 7. Bringing findings into the tree

The tree pages are generated from JSON: **never edit `Cholak - Family Tree (public).html` or `Cholak - Family Tree.html`**.
Use the `family-site` skill (`.claude/skills/family-site/SKILL.md`). It has the files, the data format, the content
rules (every proven person gets a card of their own, group cards only for unproven people, the folded news panel,
all 5 languages, living people only in the private overlay) and the build-and-check workflow.
