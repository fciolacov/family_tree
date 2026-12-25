# Bessarabian Families Archive Plan

From the Cholak line to the families of the Bulgarian colonies of Bessarabia · December 2026

This plan grows the Cholak research into a shared archive for families of the Bessarabian colonies. The work starts in Glavan. From there, each family's research follows its own line to other villages: for the Cholak, Staryi Troyan and Golitsa. Families join by invitation only, and each family chooses which of its connected families to include. It covers how to read the church books once for every family, how to keep each family's data private until it chooses to share, how to store and link the evidence, and which AI model does which job, based on measured results.

Slides: [Family-Archive-Plan.pptx](Family-Archive-Plan.pptx), built from [family-archive-plan.json](family-archive-plan.json) with `tools/pptx/build_deck.py`.

> **Update, 24 Dec 2026:** storage now targets Google Cloud (Cloud Storage, Cloud Run, Firestore) instead of Cloudflare R2, FamilySearch images are linked only, and the evidence chain exists (`catalog/evidence.jsonl`, `media.jsonl`). See [Family-Archive-Strategy.pptx](Family-Archive-Strategy.pptx). Local files are now in `D:/FamilyArchive`, by rights, village and book; folders and naming are in [catalog/README.md](../../catalog/README.md).

---

## 1. Starting point

| | |
|---|---|
| 1 family | The Cholak line, proven or very probable over five generations: Doycho (d. before 1835) → Yanko → Ivan → Afanasiy → João (Glavan 1912 – São Paulo 1987) |
| 3 villages | Sources found for Glavan, Staryi Troyan and Golitsa (`research/04-sources-searched.md`) |
| 3,449 | Church-book page images downloaded |
| 13 + 14 | Image groups on FamilySearch from the Odesa and Izmail archives (1887–1925), plus 14 files of Moldova church books (1832–1858) |

**The gap:** every page so far was read for one surname. The register entries around each Cholak entry hold other families: for example Topal, Morakov, Prodanov, Nastradin, Arabadzhi and Vaziyan, as brides, godparents and sureties. Those names were seen and then dropped.

## 2. Why expand to other families

- **Same books, same village.** The colonists of Glavan were baptized, married and buried in the same parish, so one reading of a book serves every family in it.
- **Families are linked.** Marriages, godparents and sureties tie the families together, and each link can help prove another family's line.
- **The same history.** The colonists came from Bulgaria to the Bessarabian colonies in the early 19th century. Some moved between colonies, for example from Staryi Troyan to Glavan in 1847. Many emigrated, as the Cholak did to Brazil in 1926.
- **Descendants are scattered.** They live in Brazil, Bulgaria, Moldova, Ukraine and elsewhere, often with family stories but without access to the books or the Cyrillic script.

## 3. Goals

| Goal | Meaning |
|---|---|
| Sustainable | One catalog as the source of truth; every page is generated from it |
| Protected | Living people, applications and archive copies stay private; each family controls what it shares |
| Linkable | Every fact points to its evidence |
| Lean | Scripts do the mechanical work, small models triage, the large model only judges |
| Shared | A page is read once and indexed for every person on it, so a new family costs nothing for books already read |
| Invited and consent-based | Families join by invitation only; a family's tree is published only when a descendant who acts as its steward agrees |
| Scoped per family | Each family sets its own villages and chooses which connected families to include |

## 4. The village book is the unit of work

```
Source (book, year, village)
  → Page index: every entry, every person in it, as written        (shared by all families)
    → Record persons: one name in one entry, with its role         (never merged automatically)
      → Tree persons: one real person, linked to the record persons that prove them   (per family)
        → Family pages, village pages, person pages, name search, GEDCOM export
```

| Layer | What it is | Made by | Example |
|---|---|---|---|
| Index entry | One register entry: date, entry number, page and every person in it | Pipeline tiers 1–2 | Glavan 1912 births, no. 103 |
| Record person | A name as written in one entry, with its role | Pipeline; never merged automatically | "Николай Филипповъ Чолакъ (Nikolai Filippov Cholak)", father |
| Tree person | One real person, linked to the record persons that prove them, with a confidence level | Researcher, with evidence | Afanasiy Ivanov Cholak, b. 12 Aug 1887 |
| Family group | Surnames, their spellings, home villages and stewards | Families, with consent | Cholak / Cholakov / Chulakov / Ciolacov: Staryi Troyan, Glavan |

Keeping record persons apart from tree persons is what makes a shared index safe. The index only states what is written. A claim that two names are the same person lives in one family's tree, with its evidence, and can be reviewed or undone.

### 4.1 Scope is set per family

**Villages follow the family's line.** Glavan is the shared base and is indexed first. A family adds a village to its scope only when its line leads there. That village's books are then indexed once, and every invited family benefits.

| Family | Villages in scope | Why |
|---|---|---|
| Cholak | Glavan; Staryi Troyan; Golitsa | Born and married in Glavan. The family came from Staryi Troyan in 1847 (censuses of 1835 and 1850). Golitsa was searched for Afanasiy's 1887 birth |
| Topal (pilot) | Glavan, then wherever the line leads | Anastasia Nikolaeva Topal married Afanasiy Cholak in Glavan, 1909 |
| Morakov (pilot) | Glavan, then wherever the line leads | Matrona Morakova, daughter of Vasiliy and Fekla Morakov, Afanasiy's second wife |

**Connected families are selectable.** The index shows which families are connected to a family, and how:
- by marriage;
- as godparents, sureties or witnesses;
- as neighbours in a census household.

Each connection is a choice, recorded in `families.json`:
- **Research scope.** A connection marked *selected* is researched: its line is followed in the index and in new books. One left unselected is only listed.
- **Pages.** On a family page the viewer can switch each selected connected family's branches on or off. Only connected families that are invited and have consented can be switched on.

Example for the Cholak: Topal and Morakov selected (marriage), Prodanov and Nastradin listed (sureties), not researched until selected.

## 5. Catalog (source of truth)

| File | One entry per | Key fields |
|---|---|---|
| `places.json` | Village or colony | Names in Russian, Bulgarian, Romanian and Ukrainian; uezd and parish; today's country and district; archive fonds; FamilySearch groups |
| `sources.jsonl` | Book or image group | TH id, fond/opis/file, village, years, record types, FamilySearch link |
| `entries.jsonl` | Register entry | Source, scan, entry no., date (Julian and Gregorian), event, transcription; model, confidence, checker |
| `record-persons.jsonl` | Name in one entry | Entry id, role, as written, Latin form, phonetic key |
| `people.json` | Tree person | Id, names, relations, living flag, linked record persons, evidence, family ids |
| `families.json` | Family group | Surnames and spellings, villages in scope, connected families (with the type of link and selected or listed), stewards, invitation and consent dates, visibility |
| `names.json` | Name group | Variants across scripts: Cholak, Ciolac, Чолак (Cholak); Ioann = Ivan = Yanko = João |
| `coverage.jsonl` | Reading done | Source, pages, level (triaged / indexed / double-read), result |
| `images.jsonl` | Image or photo | SHA-256, source, scan, people, fs_ark, rights, visibility, family id |

Coverage now records how deeply a page was read, not which surname was searched. "Indexed" means every person on the page is in the index, so no surname search of that page is ever needed again.

## 6. Pages

| Page | Shows | Who sees it |
|---|---|---|
| Hub: Bessarabian families | The villages, the invited families, the latest finds, name search | Public: lists only the families that chose public |
| Village page | History, the books that survive and how much of each is indexed, a map | Public; names of non-invited families appear only as written in the index |
| Family page | The tree, branches, evidence links, open questions, and a selector to show or hide each connected family's branches | Public version filtered; full version for the family's private group |
| Person page | Every record that mentions the person, with links to the FamilySearch image | Same rules as the family page |

Every page is generated by `build.py` from the catalog. The current Cholak pages become the first family page, and the journey map and the latest-discoveries panel are reused for every family.

## 7. Storage, rights and consent

**Storage layers:**

| Layer | What it holds | Where | Protection |
|---|---|---|---|
| Raw (~4 GB now, grows by village) | Whole books, thumbnails, crops, page lists | Local disk, by book | Never in git, never linked |
| Evidence | Family photos, documents, archive copies, one folder per family | Cloudflare R2, private bucket | Worker + Cloudflare Access, one access group per family |
| Catalog | Index, trees, metadata | git | `visibility`, `living` and family consent filter the public pages |

**Rights and consent:**
- **FamilySearch:** link to the exact image, never re-host. **Before scaling up:** check FamilySearch's terms on automated downloading, and on publishing an index built from its images.
- **Each family's data:** published only with the steward's consent. Living people stay private.
- **Photos from contributors:** a short contributor agreement that records who owns each photo and what may be shown.
- **Archive copies:** private by default; the public pages show only the citation.
- **Legal check, pending:** Brazilian law (copyright, image rights, LGPD), EU law (GDPR), and Ukrainian and Moldovan law, now also for other families' data.

## 8. Bringing in a new family

1. **Invitation and intake.** Families join by invitation only. The invited descendant becomes the steward, brings names, places, stories, documents and photos, and agrees to the contributor terms.
2. **Locate and scope.** Match the names and places to a village and years, using `names.json` and `places.json`. Then set the family's villages and choose which connected families to select.
3. **Search the index.** Books already indexed answer immediately, at no new reading cost.
4. **Targeted reading.** Only books not yet indexed are triaged and read.
5. **Proof.** Link record persons to tree persons, with evidence and a confidence level. Key entries get a double read.
6. **Family page.** Build the family page, then the steward reviews it and chooses private or public.

**First pilots:** **Topal** and **Morakov**. They are already joined to the Cholak line by marriage: Anastasia Nikolaeva Topal (∞ 1909) and Matrona Morakova, daughter of Vasiliy and Fekla Morakov.

## 9. Download and extraction pipeline

| Tier | Who | Task |
|---|---|---|
| 0 · No model | Python scripts | Download, thumbnails, blank pages, hashes, tiles; check coverage first |
| 1 · Triage | Gemini Flash-Lite on 2×2 tiles (Batch API) | Page type, year, entry count, blank pages |
| 2 · Index | Sonnet | Every entry and every person on non-blank pages, as fixed-schema JSON |
| 3 · Judgment | Opus, main session | Link record persons to tree persons; prove relationships |
| Double read | Opus + Sonnet, independently | Key entries of a family's line; disagreements go to review |
| Quality check | Opus on a 5% sample per book | Measures the error rate of each book's index; a book above the threshold is re-read |

**Token rules:**
- **Index once.** A page is read once for all names, never once per surname.
- **Never re-read.** Skip pages already in `coverage.jsonl`.
- **Structured output.** Every model answers in fixed-schema JSON.
- **Tiles, not whole spreads.**
- **Short reports.** Agents return ten lines at most.
- **The FamilySearch token stays in tier 0.**

**Cost of indexing.** These are estimates built from the per-page costs measured in section 12:

| Step | Per page | All 3,449 pages downloaded today |
|---|---|---|
| Triage, Flash-Lite tiles, batch | ~$0.002 | ~$7 |
| Index, Sonnet | ~$0.07 as an agent; about half with the Batch API | ~$240 as an agent, ~$120 in batch |
| Quality check, Opus, 5% sample | ~$0.14 on 1 page in 20 | ~$24 |
| Each new family, books already indexed | $0 | $0 |

Blank pages, title pages and totals pages are dropped at triage, so the real cost is lower.

## 10. Search and links across families

- **Name search:** phonetic keys (Daitch-Mokotoff Soundex) on the Latin form, plus `names.json`. Cholak, Chelak and Chulakov land together, and so do Ioann, Ivan and Yanko.
- **Full-text index:** SQLite FTS5 over transcriptions and notes.
- **Family network:** who stood as godparent, surety or witness for whom, by village and decade. This points to the families most likely to be related, and to the right page for a missing record.
- **Migrations:** moves between colonies (Staryi Troyan → Glavan, 1847) and emigration (ship lists, Brazilian registrations) are linked to the same tree persons.
- **Embeddings:** not now, because the records are mostly proper names. Revisit for free-text stories that families contribute.

## 11. Backup, growth, roadmap

**Backup (3-2-1):**
- local D:;
- Google Drive (G:);
- R2 for evidence;
- the catalog in git and GitHub.

Use `rclone copy` with a backup folder, never a mirror.

**Growth:**

| Part | Room today | Tight when | Next step |
|---|---|---|---|
| Catalog | Tens of thousands of entries | Stewards of other families edit | Cloudflare D1 + an edit screen with review |
| Index | One village | Several villages | Batch API and parallel agents, one book at a time |
| Pages | One family | Dozens of families | One JSON per family and per village: an app |
| Evidence | 10 GB free | Many contributed photos | About $0.015 per GB a month |
| Exchange | — | Families keep trees elsewhere | GEDCOM 7 export and import per family |

**Roadmap:**
1. **Cholak catalog.** Migrate the 99 key images after checking each label against its image (6 of 12 in Glavan 1912 were wrong), plus the checked list and the handoff.
2. **`build.py` with templates** for the hub, village, family and person pages; the Cholak pages become the first family page. *Started 21 Dec 2026:* the Cholak tree pages (public and private) are now generated by `tools/site/build.py` from JSON in `catalog/tree/cholak/` and `site/cholak/` (see `site/README.md`).
3. **Glavan village index.** Index the Glavan books already read for the Cholak (1909, 1912, 1913–1922) and the censuses, then publish the village page with its coverage.
4. **Pilot families: Topal and Morakov.** They are joined by marriage, so their trees can be built from the index.
5. **Invite families.** Invitations, intake, contributor terms, one access group per family, stewards, and the connected-family selector on the family pages.
6. **Villages per family.** Follow each family's line out of Glavan; for the Cholak, Staryi Troyan and Golitsa. Read the Glavan books not yet read (1908, 1911, 1923–1925). Add GEDCOM 7 exchange.

**In parallel:**
- the legal check, including FamilySearch's terms;
- Cloudflare account and domain;
- Drive cache moved to D:.

**Decided (20 Dec 2026):**

| Decision | Choice |
|---|---|
| Focus | Glavan now |
| Villages | Set per family, following its line (Cholak: Staryi Troyan, Golitsa) |
| Connected families | Selectable per family, for research and on the pages |
| Who can join | Invited families only |

**Still open:**

| Decision | Why it matters |
|---|---|
| Monthly budget for indexing | Sets how many books a month can be read |
| Domain and Cloudflare | Needed for private family groups and contributed photos |

---

## 12. AI model comparison (calibration, 13 Dec 2026)

**Rule followed:** measure confidence, test cheaper models on pages with known content, and never accept invented facts or links.

### 12.1 Method

- **Prompt and schema.** Every model got the same prompt and JSON schema: `tools/index/page-index.prompt.v1.md` and `page-index.schema.json`.
- **Ground truth.** Checked on the images: `tools/index/calibration/truth.json`.
  - **Golitsa 1887 births:** 21 pages with exact entry counts and 7 known people.
  - **Glavan 1912 keys:** 12 key images, labels checked on the images (see 12.4), with 9 known Cholak mentions.
- **Images.** Each page was cut into 2×2 overlapping tiles (`tiles.py`, 6% overlap).
- **Blind reading.** Claude agents read the tiles under neutral names (k01–k12), so the file names could not reveal the answer.
- **Gemini.** It received only the image bytes. Costs come from `usageMetadata`.
- **Scoring.** `score_calibration.py` counts known people found, extra Cholak readings, phantom entries and false surnames.

### 12.2 Results vs Opus: Glavan 1912, the same 12 pages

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
- **Claude costs** come from agent token counts (~25k tokens per page, including agent overhead), so they are approximate.
- **Prices per million tokens (input/output):**
  - Opus $4/$20, Sonnet $2/$10, Haiku $0.10/$0.50;
  - Gemini Flash-Lite $0.30/$2.50;
  - Gemini Flash $0.75/$3.75 until 31 Dec 2026.

### 12.3 Results: Golitsa 1887 births (21 pages)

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

### 12.4 Findings

1. **Tiles beat resolution.** Gemini caps each image at about 1,100 tokens. Four tiles raised Flash-Lite from 2 to 7 of 7 names on Golitsa.
2. **No invented entries.** On a blank form and a monthly-totals page, every Claude model answered "0 entries", and no model produced phantom entries on Golitsa.
3. **Declared confidence is not proof.** Flash-Lite gave 0.9 confidence to a wrong name.
4. **Sonnet matches Opus for reading** at half the cost. That is why Sonnet builds the shared index.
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

**Not yet located:**
- the births of Vasiliy, son of Ivan Vasiliev Cholakoglu, and Georgiy, son of Stefan Panteleimonov Cholak;
- the birth of Maria, daughter of Filipp Georgiev Cholak;
- the death of Maria, daughter of Ivan Vasiliev Cholak.

### 12.5 Decision

| Job | Model | Why |
|---|---|---|
| Page triage | Gemini Flash-Lite, 2×2 tiles, Batch API | Exact counts, ~$0.002 per page |
| Shared index (names, transcription) | Sonnet | Same result as Opus at half the cost |
| Judgment, double read, quality sample | Opus | Reference quality |
| Not used for names | Haiku, Gemini Flash-Lite whole page | Lost or misread names |
| To retest on a paid key | Gemini Flash, Gemini Pro | The free tier blocked the test; it also lets Google use the data |

### 12.7 Cost of indexing every family and fact (24 Dec 2026, estimate)

**Volume, Glavan.** About 2,900 scans (1832–1930 church books, censuses, 1839 confession list), about 2,450 after removing repeats and blanks. Repeats: about 24% in the 1832–1858 books. Blanks: about 12% in the 1908–1930 books.

**Per useful page, Sonnet 5.6.** 2×2 tiles are about 19k input tokens. Names only: ~$0.07 as an agent (measured), ~$0.035 in batch. Names and facts: ~$0.04–0.07 in batch, ~$0.08–0.14 without it; the thinking tokens are assumed, not measured.

| Step | Glavan, 2,450 pages | New village, per 1,000 scans |
|---|---|---|
| Triage (Flash-Lite, batch) | ~$6 | ~$2 |
| Names and facts (Sonnet, batch) | ~$100–170 | ~$34–59 |
| 5% quality sample (Opus, batch) | ~$10–17 | ~$3–6 |
| Double read of key entries, 10% (Opus, batch) | ~$20–34 | ~$7–12 |
| Linking persons (Opus, 1–2 passes over the index) | ~$25–80 | ~$9–28 |
| **Total** | **~$160–310** | **~$55–105** |

**Pilot done (24 Dec 2026): Glavan 1911, scans 5-84, read in full by Sonnet 5.6** (7 agents, `tools/index/page-index.prompt.v2.md`). Output: `D:\FamilyArchive\work\pilot1911\glavan-1911-registros.xlsx` (305 entries, 1,148 person mentions) and one JSON per scan.

| Measure | Result |
|---|---|
| Entries found | 305: 88 boys, 87 girls, 32 marriages, 98 deaths; same totals as the earlier independent count |
| Four-family entries of the earlier reading (Cholak, Topal, Arabadzhi, Muratkov, Sarakov) | 67 of 67 found |
| Blind check, 28 entries, one Opus reader | dates 50/50, names 104/106, marriage numbers 36/36, causes of death 10/10 |
| Ages at death, all 98 checked on the image | 94 right; 4 with years read as months |
| Tokens (7 agents) | 1.71 M cache write, 12.1 M cache read, 0.25 M output |
| Cost at API prices | ~$8.0 = ~$0.10 per page as agents (measured); ~$0.03 per page in batch (estimate) |

With these figures the "Names and facts" line for Glavan is ~$75-80 in batch or ~$245-255 as agents; the other lines are unchanged, so the total is ~$135-220 with batch. The 1911 handwriting is clear: do not assume the same accuracy for the 1832-1858 books.

**Hard book tested (24 Dec 2026): Glavan 1840**, 14 spreads, 41 entries, small blurred hand. Read by Sonnet 5.6 and by Opus 5.6, neither seeing the other (6 tiles per spread). Work files: `D:\FamilyArchive\work\pilot1840\`.

| Measure | Sonnet 5.6 | Opus 5.6 |
|---|---|---|
| Entries found (book's own totals: 41) | 41 | 41 |
| Dates right, of the 77 | 75 | 77 |
| Causes of death, against the blind check | 4/4 | 4/4 |
| Name words exact or nearly, blind check of 16 entries (158 words) | 152 | 153 |
| Disputed readings settled on the image or by the censuses (42): right | 12 | 30 |
| Cost per spread as agents, API prices (measured) | $0.21 | $0.35 |
| Cost per spread in batch (estimate from the output tokens and 19k input) | ~$0.05 | ~$0.08 |

- The two readings give the same name for 110 of 181 persons; most other differences are endings. Agreement is not proof: both can make the same error.
- The judge of the disputes and of the blind check was also Opus, so its lead over Sonnet may be overstated.
- Where Opus was wrong it was mostly н for п (Kanov/Kapov, Nasev/Pasev). The surnames of the 1835, 1850 and 1859 censuses settled these.
- **Pipeline for hard books:** Opus reads, Sonnet reads separately, code compares (`load_facts.py --second-dir`), and only the disputes go to the image with the census surnames as a checklist. ~$0.13 per spread in batch (estimate), ~$0.56 as agents (measured), plus the check of the disputes. Clear books (1908 onward): Sonnet alone, with a sample check.
- Give each reading agent its own temporary folder.
- The "Names and facts" total above was scaled from the clear 1911 book. The old books cost more per spread with this pipeline (see below).

**Second and third hard books done (24 Dec 2026): Glavan 1845 and 1847**, 57 spreads, 138 entries (75 births, 12 marriages, 51 deaths), same pipeline.

| Measure | 1845 | 1847 |
|---|---|---|
| Spreads / entries | 27 / 73 | 30 / 65 |
| Entry counts: Opus, Sonnet and the clerk's own totals | agree | agree |
| Event dates equal in both readings | 70 of 73 | 65 of 65 |
| Names equal in both readings | 186 of 286 | 214 of 258 |
| Corrections to the Opus reading, made on the image | 10 | 4 |
| Cost per spread, API prices, measured: Sonnet + Opus | $0.15 + $0.25 | $0.13 + $0.25 |

- Both readings together cost $22.00, $0.39 per spread, without the check of the disputes. That is less than the $0.56 of the 1840 pilot.
- The judge of the disputes was again Opus. Doubtful readings that the image did not settle stay marked.
- About 650 scans of the other 1832-1858 Glavan books are on disk, about 500 after removing repeats (24%): ~$190 as agents at this rate, before the check of the disputes. This is an estimate; blank and other-village pages would lower it.

**Before scaling:** add a step that unifies surname spellings (Gozhul/Gozhgul, Kapov/Karov, Muratkov/Muratov); recheck ages and low-confidence names; settle the FamilySearch terms on sending images to an AI API; set the monthly budget.

### 12.6 Reproduce

```powershell
cd tools\index
..\..\.venv\Scripts\python.exe run_calibration.py --model gemini-flash-lite-latest --tiles 2x2 --sets keys
..\..\.venv\Scripts\python.exe score_calibration.py D:\Claude\index\calib\keys12\*.jsonl --hits-out hits.csv
```

The raw outputs are in `D:\Claude\index\calib\`; `blind-map.json` maps k01–k12 to the file names.
