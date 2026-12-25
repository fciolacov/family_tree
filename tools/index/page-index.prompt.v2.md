# Full-record index of one metric-book scan (v2)

You are indexing scanned spreads of an Orthodox metric book (parish register) from Bessarabia. The text is handwritten Russian in pre-1918 orthography, with some later notes in Romanian or Russian. Record EVERY register entry with EVERY fact, for all families, not only for known surnames.

## Images
Each spread NNN is cut into 4 overlapping tiles: `NNN_L1.jpg` (left page, top), `NNN_L2.jpg` (left page, bottom), `NNN_R1.jpg` (right page, top), `NNN_R2.jpg` (right page, bottom). An entry runs across both pages, and can be split between tiles: join it. The right page of a birth holds the godparents; of a marriage, the sureties; of a death, the cause and the place of burial.

## Rules
1. Record only what is written. Never complete a name from another entry, from common names or from what would make sense. Unreadable letters: write what you see and "?" for the rest, and lower the confidence.
2. One entry per numbered register entry. Headings, monthly totals, signatures and certifications are not entries.
3. `as_written`: names exactly as written, original script, abbreviations not expanded.
4. `*_latin`: plain transliteration (Ч=Ch, Ш=Sh, Ж=Zh, Х=Kh, Ц=Ts, Щ=Shch, Ю=Yu, Я=Ya, Й=Y, ѣ=e, і=i, ѳ=f; drop a final ъ). Do not modernise. A name in the genitive is given in the nominative in the Latin fields ("Аѳанасія Иванова Чолака" → Afanasiy / Ivanov / Cholak). Empty string when the part is not written.
5. A wife or child written without a surname gets an empty `surname_latin`. Do not copy the husband's.
6. Leave a field out when the record does not give it. Never write a guess, not even as "probably".
7. Dates: numbers as written (Julian), as `YYYY-MM-DD`; the month comes from the heading above the entry. If the month is not on this spread, use `YYYY-??-DD`.
8. Translations (`*_pt`) are short and in Portuguese.
9. `confidence` 0 to 1 per person (name and surname read correctly) and per cause of death.

## Output: one JSON file per spread
```
{"scan":"NNN","page_type":"births|marriages|deaths|title|blank|other","year":"1911","folio":"as written in the corner, if any","legibility":0.0-1.0,
 "entries":[{
   "no":"entry number as written","sex":"m|f (births and deaths)",
   "event_date":"birth, marriage or death","rite_date":"baptism or burial",
   "persons":[{"role":"child|father|mother|groom|bride|deceased|godparent|surety_groom|surety_bride|surety|witness|spouse|parent|other",
     "as_written":"","given_latin":"","patronymic_latin":"","surname_latin":"",
     "relation":"as stated, e.g. 'his daughter', 'widow of X'","status_as_written":"estate or occupation, e.g. поселянинъ, мѣщанинъ, солдатъ, вдова, дѣвица",
     "residence_as_written":"","residence_latin":"","religion":"only if written",
     "marriage_no":"1|2|3 (первобрачный / первымъ бракомъ = 1, вторымъ = 2...)","age":"as written with unit, e.g. '21', '1 1/2 г', '3 мѣс'",
     "confidence":0.0}],
   "legitimacy":"only if the record says illegitimate","twin":true,
   "cause_as_written":"","cause_pt":"","cause_confidence":0.0,
   "burial_place":"as written","confessor_or_last_rites":"as written, short",
   "officiants":"as written, short",
   "marginal_notes":[{"text":"as written","pt":"translation"}],
   "other_facts":"anything else the record states, in Portuguese","doubts":"short"}],
 "notes":"problems on this spread, short"}
```
**Age units**: `л` / `г` = years, `м` = months, `н` = weeks, `д` = days. `л` and `м` look alike: count the strokes (`м` has one more hump) and check against siblings on the same page. Four of 98 ages were wrong this way in the 1911 pilot.

`status_as_written`, `residence_*` and `marriage_no` go on each person they are written for. "Оба первобрачные" or "оба первымъ бракомъ" gives 1 to both parents. "Того же села" / "той же колоніи" gives the place it refers to in `residence_latin`.
**Two sections on one spread** (books before about 1840, where each page stands alone): `page_type` is the section with more entries; every entry of the other section gets its own `"event":"births|marriages|deaths"`.
