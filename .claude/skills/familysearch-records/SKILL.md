---
name: familysearch-records
description: Browse, download, read and translate FamilySearch record images and Family Tree data. Covers image groups (TH-...), image arks (3:1:...), waypoint folders, metric books from Bessarabia (Russian Empire and Romanian era) and Family Tree searches. Use when the user pastes a FamilySearch link or fssessionid, asks to read or translate a church book page, wants a register searched for a family, or continues a genealogy research session (e.g. the Cholak/Glavan research).
---

# FamilySearch records: download, read, translate

Reference files (read them when needed):
- `reference/api.md`: endpoints that work, errors, collection ids.
- `reference/reading.md`: column layouts of metric books, old orthography, Romanian terms, name equivalences, Julian dates, how to transcribe.

Scripts live in `scripts/` next to this file. Run them with the **PowerShell tool** as `& "<skill dir>\scripts\x.ps1" ...`, because `powershell -File` is blocked by the execution policy. Python is not installed: don't use it.

## 1. Session token: rules

- The user pastes a fresh `fssessionid` value from their signed-in browser. Use it as `Authorization: Bearer <token>`.
- **Never write the token to any file**: not to scripts, notes, memory, handoff files or logs. Pass it only as a command argument (`-Token`) or in a curl header.
- **Never pass the token to a subagent.** Download first, then give the agent local image paths.
- A **401 "Bad or Expired session"** means it expired. Ask the user for a new one, and don't retry in a loop.
- At the end of the session, remind the user to **sign out of FamilySearch** so the token stops working.

## 2. Where files go

- Work files (page lists, thumbnails, crops, JSON): `D:\Claude\<task>\...` (e.g. `D:\Claude\cholak\gl9\`). Never C:.
- Key record images worth keeping: copy to `D:\Downloads\<Village>_<year>_<event>_<names>_p<scan>.jpg`.
- Research notes: if the task has a handoff file or a CHECKED list (e.g. `D:\Claude\cholak\CHOLAK_RESEARCH_HANDOFF.md`, `CHECKED.md`), read it first, and update it at the end with what was read and found.

## 3. Workflow for a book (TH- image group)

The goal is to look at as few full images as possible: each one costs a lot of context.

1. **Page list**
   `& scripts\fs_pages.ps1 -GroupId TH-xxxx -OutDir D:\Claude\<task>\<book> -Token <t>`
   This writes `<GroupId>.txt` with one "order apid" pair per line.
2. **Map of the book**
   - `& scripts\fs_download.ps1 -ListFile <txt> -OutDir <dir>\th -Kind thumb` downloads every thumbnail (no token needed).
   - `& scripts\thsheet.ps1 <dir>\th <dir>\map.jpg 20` builds a contact sheet.
   - Look at the map and find the title pages (large centred text), the section starts (births / marriages / deaths) and the blank pages.
3. **Title pages**: download the full images of the candidate title pages only, then read them with `heads.ps1` (top strip of each page, stacked) to identify the village and year of each section.
4. **Full images of the needed section only**
   `& scripts\fs_download.ps1 -ListFile <txt> -OutDir <dir>\full -Orders (140..187) -Kind full -Token <t>`
   The script skips files it already has and flags small (probably blank) pages.
5. **Read** with crops instead of whole spreads:
   `& scripts\trio.ps1 <dir>\full 140,141,142,143,144,145 <dir>\r X0 X1 Y0`
   This puts the same column of 3 pages side by side in one PNG; `reference/reading.md` has the X/Y values for each book part. Then Read the PNGs.
   For many pages, or when only a list of matches is needed, delegate the reading to the `metric-book-reader` agent (section 5).
6. **Zoom** into a single entry when a name is unclear: crop a narrower window (e.g. `trio.ps1 <dir> 149 <out> 0.30 0.45 0.40`) before deciding.

For **image arks in waypoint folders** (Moldova collection 1943763 and similar):
- Fetch the folder JSON from `api.familysearch.org/platform/records/waypoints/...` (curl with the token), save it, and list it with `scripts\list.ps1`.
- If the order looks wrong, walk the `images/<ark>` "next" links.
- Download each image with the deepzoom URL.

## 4. Fetching with curl

The user's settings allow `Bash(curl *familysearch.org*)`. A single plain command runs without a prompt:

```
curl -s -H "Authorization: Bearer $T" -o D:/Claude/<task>/x.jpg "https://sg30p0.familysearch.org/service/records/storage/deepzoomcloud/dz/v1/<ark>/dist.jpg"
```

Write the token literally in the command (shell variables don't persist between calls). Don't echo it into files.

## 5. Delegating reading to the `metric-book-reader` agent

Use it when there are more than about 6 spreads to read, or several sections in parallel. Give it:
- the local image folder and the page numbers (already downloaded: **the agent has no token and must not get one**);
- the book part (births, marriages or deaths), the village, the year and the calendar;
- what to look for: surnames with all variants, given names, and the people of interest with their known facts;
- where to write its transcription file (`D:\Claude\<task>\<book>\transcript_<part>_<pages>.md`).

It returns the matching entries transcribed and translated, plus a list of pages it could not read. Check any key entry yourself on the original crop before treating it as proven.

## 6. Reporting findings

- Quote each entry with its scan number, entry number and date as written (Julian).
- Separate **proven** facts (stated in a record), **probable** ones (consistent ages or names) and **hypotheses**.
- Record negative results too ("1913–1922 marriages read: no X"). They save future sessions from repeating the work.
- Update the task's CHECKED list and handoff file before ending.
