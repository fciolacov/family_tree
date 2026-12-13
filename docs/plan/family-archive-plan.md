# Family Archive Plan

Cholak family research · December 2026

This plan covers how to store, protect, catalog and link every record, photo and finding, using a download and extraction pipeline that spends tokens only where they matter. Section 8 holds the measured comparison of AI models that sets which model does which job.

Slides: [Family-Archive-Plan.pptx](Family-Archive-Plan.pptx), built from [family-archive-plan.json](family-archive-plan.json) with `tools/pptx/Build-Deck.ps1`.

---

## 1. Starting point

| | |
|---|---|
| 4.1 GB | Raw work files: page lists, thumbnails, crops, JSON |
| 3,449 | Downloaded church-book page images, organized by year and book |
| 99 | Key record images in Downloads, named by place, year, event, people and page |
| 2 | Tree pages, private and public, edited by hand and mirrored manually |

**Gaps:**
- There is no single catalog, so the source of each fact lives in file names, `CHECKED.md` and the handoff notes.
- The pages can't link to the record images.

## 2. Goals

- **Sustainable.** One source of truth. Every page, note and list is generated from it.
- **Protected.** Living people, applications and archive copies stay private.
- **Linkable.** Every fact points to its evidence.
- **Lean.** Scripts do the mechanical work, small models triage, and the large model only judges.

## 3. Storage and rights

| Layer | What it holds | Where | Protection |
|---|---|---|---|
| Raw (~4 GB, can be downloaded again) | Whole books, thumbnails, crops, page lists | Local disk, by book | Never in git, never linked |
| Evidence (100–500 files) | Family photos, documents, archive copies | Cloudflare R2, private bucket | Worker + Cloudflare Access (one-time email code) |
| Catalog (a few MB of text) | Metadata, transcriptions, coverage, people | git, `catalog/` | `visibility` and `living` fields filter the public page |

Evidence files are stored under their SHA-256 hash, with web (1600 px) and thumbnail versions. R2 keys are DPAPI-encrypted.

**Rights rules:**
- **FamilySearch:** link to the exact page, never re-host.
- **Family photos:** ours to host, crediting the photographer.
- **Archive copies:** private by default; the public page shows only the citation.
- **Living people:** private everywhere.
- **Pending:** a legal check under Brazilian law (copyright, image rights, LGPD), European law (GDPR) and Ukrainian/Moldovan law.

## 4. Catalog (source of truth)

| File | One entry per | Key fields |
|---|---|---|
| `sources.jsonl` | Book or image group | TH id, fond/opis/file, village, year, record type, FamilySearch link |
| `coverage.jsonl` | Reading done | Source, pages, book part, surnames searched, result (negative results too) |
| `images.jsonl` | Image or photo | SHA-256, source, scan, entry no., people, fs_ark, fs_access, rights, visibility |
| `entries.jsonl` | Extracted record | Cyrillic + Latin + translation, Julian/Gregorian dates, confidence, model, checker |
| `people.json` | Person | Id, names, relations, living flag, evidence ids |
| `names.json` | Name group | Variants: Cholak, Ciolac, Ciolacov, Чолак (Cholak); Ioann = Ivan = João |

`build.ps1` generates these from the catalog:
- the private tree page and the filtered public tree page;
- the "latest discoveries" panel;
- the `research/*.md` notes;
- a SQLite search index.

## 5. Search

- **Phonetic keys:** Daitch-Mokotoff Soundex on the Latin form.
- **Name table:** `names.json`.
- **Full-text index:** SQLite FTS5.
- **Embeddings:** not now, because the records are mostly proper names.

## 6. Download and extraction pipeline

Updated with the calibration results in section 8.

| Tier | Who | Task |
|---|---|---|
| 0 · No model | PowerShell scripts | Download, thumbnails, blank pages, hashes, crops; check coverage first |
| 1 · Triage | **Gemini Flash-Lite on 2×2 tiles** (Batch API) | Page type, year, entry count, blank pages, fixed-schema JSON |
| 2 · Transcription | **Sonnet** reader agent | Names and entries on the pages triage flagged |
| 3 · Judgment | **Opus**, main session | Prove relationships and update the catalog |
| Double read | **Opus + Sonnet**, independently | Key family entries only; disagreements go to review |

**Token rules:**
- Never re-read a covered page.
- Use structured JSON output.
- Use crops or tiles instead of whole spreads.
- Agents return short reports.
- Right-size the model for each task.
- The FamilySearch token stays in tier 0.

## 7. Links, backup, growth, order of work

**Links.** Both tree pages come from the same catalog.
- FamilySearch facts link to the exact image page.
- On the private page, photos and archive copies open from the evidence store after a one-time email code.
- The public page shows only citations and allowed photos.

**Backup (3-2-1):**
- local D:;
- Google Drive (G:);
- Cloudflare R2 for evidence;
- the catalog in git and GitHub.

Move the Drive cache from C: to D:, and use `rclone copy` with a backup folder, never a mirror.

**Growth:**
- Cloudflare D1 when several people edit;
- one JSON per person (an app) when the page gets heavy;
- GEDCOM 7 for exchange with other sites.

**Order of work:**
1. Catalog schema, then migrate the 99 key images, the checked list and the handoff. Check every key image against its label first (see 8.4).
2. `build.ps1`: both tree pages, the discoveries panel and the research notes.
3. Split the agents (triage on Gemini Flash-Lite tiles, reader on Sonnet) and add the coverage filter.
4. Set up R2, the Worker and Access.
5. Set up backups: move the Drive cache to D:, check the quota, schedule rclone.
6. Legal check under Brazilian and European law.

---

## 8. AI model comparison (calibration, 13 Dec 2026)

**Rule followed:** measure confidence, test cheaper models on pages with known content, and never accept invented facts or links.

### 8.1 Method

- **Prompt and schema.** Every model got the same prompt and JSON schema: `tools/index/page-index.prompt.v1.md` and `page-index.schema.json`.
- **Ground truth.** Checked on the images: `tools/index/calibration/truth.json`.
  - **Golitsa 1887 births:** 21 pages with exact entry counts and 7 known people.
  - **Glavan 1912 keys:** 12 key images, labels checked on the images (see 8.4), with 9 known Cholak mentions.
- **Images.** Each page was cut into 2×2 overlapping tiles (`New-Tiles.ps1`, 6% overlap).
- **Blind reading.** Claude agents read the tiles under neutral names (k01–k12), so the file names could not reveal the answer.
- **Gemini.** It received only the image bytes. Costs come from `usageMetadata`.
- **Scoring.** `Score-Calibration.ps1` counts known people found, extra Cholak readings, phantom entries and false surnames.

### 8.2 Results vs Opus: Glavan 1912, the same 12 pages

| Model | Cholak mentions found (of 9) | Name quality | Cost / page | Cost vs Opus | Time / page |
|---|---|---|---|---|---|
| Opus 5.5 | **9** | Reference | ~$0.14 | — | ~31 s |
| Sonnet 5.5 | **9** | Near-identical to Opus | ~$0.07 | **−50%** | ~26 s |
| Haiku 5.5 | 3 | Drops surnames ("Mikhail ;", "Vasily Tonsk?") | ~$0.004 | −97% | ~34 s |
| Gemini Flash-Lite, 2×2 tiles | 2 | Weak on names | ~$0.004 (batch ~$0.002) | −97% | 11–30 s |
| Gemini Flash-Lite, whole page | 1 | Misread Stefan as "Spiridon" at 0.9 confidence | ~$0.003 | −98% | ~8 s |
| Gemini Flash | incomplete | Free tier returned 429 | ~$0.031 | −78% | ~91 s |
| Gemini Pro | not tested | No free tier (429) | — | — | — |

**Notes:**
- **Claude costs** come from agent token counts (~25k tokens per page, including agent overhead), so they are approximate. Direct API calls would cost less, but the ratios hold.
- **Prices per million tokens (input/output):**
  - Opus $4/$20, Sonnet $2/$10, Haiku $0.10/$0.50;
  - Gemini Flash-Lite $0.30/$2.50;
  - Gemini Flash $0.75/$3.75 until 31 Dec 2026.

### 8.3 Results: Golitsa 1887 births (21 pages)

| Model | Entry counts exact | Named people found (of 7) | Phantom entries | False surnames |
|---|---|---|---|---|
| Opus | all | 7 | 0 | 0 |
| Gemini Flash-Lite, whole page | all | 2 | 0 | 0 |
| Gemini Flash-Lite, 2×2 tiles | all | **7** | 0 | 0 |
| Gemini Flash, 2×2 tiles | all | 7 | 0 | 0 |

**Agreement with Opus on the same 10 pages** (surname / full name):

| Model | Surname | Full name |
|---|---|---|
| Flash-Lite, whole page | 15% | 9% |
| Flash-Lite, tiles | 42% | 37% |
| Flash (4 pages) | 22% | 19% |

### 8.4 Findings

1. **Tiles beat resolution.** Gemini caps each image at about 1,100 tokens, and `mediaResolution` doesn't change that. Cutting the page into four tiles raised Flash-Lite from 2 to 7 of 7 names on Golitsa.
2. **No invented entries.** On a blank form and on a monthly-totals page, every Claude model answered "0 entries", and no model produced phantom entries on Golitsa.
3. **Declared confidence is not proof.** Flash-Lite gave 0.9 confidence to a wrong name. Confidence must be measured against known pages, not taken from the model.
4. **Sonnet matches Opus for reading.** It found the same entries with the same Cyrillic transcriptions at half the cost.
5. **Six of the 12 Glavan 1912 key images are mislabeled.** Verified on the images:

| File label | What the image actually holds |
|---|---|
| p187 (Dorofey) | Blank births form (folio 235) |
| p186 (Maria, daughter of Filipp Georgiev) | December 1912 totals page: 7 boys, 4 girls (folio 234) |
| p185 (godfather Dimitriy) | No. 103, 23 Dec: Дорофей (Dorofey), son of Николай Филипповъ Чолакъ (Nikolai Filippov Cholak) and Евва Петрова (Evva Petrova) |
| p183 (Vasiliy and Georgiy) | No. 97, 12 Dec: Stefan, godfather Димитрій Ивановъ Чолакъ (Dimitriy Ivanov Cholak) |
| p214 (death of Maria, daughter of Ivan Vasiliev) | Death no. 35, 25 Jun: Василій Петровъ Чолакогло (Vasiliy Petrov Cholakoglo), 73 (folio 276) |
| p215 (death of Vasiliy Petrov) | No Cholak; deaths 27 Jun – 7 Jul (folio 277) |

**Labels that are correct:** p149, p190, p192, p194, p219, p222.

**The pattern:** births are shifted 2 images, deaths 1.

**Not yet located** (perhaps on p181, p184 and p213, but this is unverified):
- the births of Vasiliy, son of Ivan Vasiliev Cholakoglu, and Georgiy, son of Stefan Panteleimonov Cholak;
- the birth of Maria, daughter of Filipp Georgiev Cholak;
- the death of Maria, daughter of Ivan Vasiliev Cholak.

### 8.5 Decision

| Job | Model | Why |
|---|---|---|
| Page triage (type, year, entry count, blank) | Gemini Flash-Lite, 2×2 tiles, Batch API | Exact counts, ~$0.002 per page |
| Names and transcription | Sonnet | Same result as Opus at half the cost |
| Double read of key entries, judgment | Opus | Reference quality |
| Not used for names | Haiku, Gemini Flash-Lite whole page | Lost or misread names |
| To retest on a paid key | Gemini Flash, Gemini Pro | The free tier blocked the test; it also lets Google use the data |

### 8.6 Reproduce

```powershell
cd tools\index
.\Run-Calibration.ps1 -Model gemini-flash-lite-latest -TileCols 2 -TileRows 2 -Sets keys
.\Score-Calibration.ps1 -Files (Get-ChildItem D:\Claude\index\calib\keys12\*.jsonl).FullName -Truth .\calibration\truth.json -HitsOut hits.csv
```

The raw outputs are in `D:\Claude\index\calib\`; `blind-map.json` maps k01–k12 to the file names.
