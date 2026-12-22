# Site sources

Since 21 Dec 2026 the tree pages are **generated**. The JSON files and the template are the source;
`Cholak - Family Tree (public).html` and the private `Cholak - Family Tree.html` are build outputs.
**Never edit the HTML pages.** The pre-commit hook refuses a hand-edited page.

| Where | What |
|---|---|
| `site/cholak/template.html` | The page: markup, styles and code, with `@@NAME@@` where data goes, and the `const BUILD` version stamp |
| `site/cholak/ui.json` | Interface texts in five languages (UI, CT, NEWS_UI, MAP_UI) |
| `site/cholak/map.json`, `map-geo.json` | Places, coordinates, routes and the map outlines |
| `catalog/tree/cholak/people.json` | The people (cards, dates, notes, sources) |
| `catalog/tree/cholak/relations.json` | Marriages, links, relevance tiers, the direct line |
| `catalog/tree/cholak/shared.json` | Shared texts: places, badges and the sources (`SRC`) |
| `catalog/tree/cholak/countries.json`, `news.json` | Country timeline per person; the latest-discoveries list |
| `private/cholak-overlay.json` | **Not in git** (living people). The private page's differences from the public data |

In the data, `{"$ref": "SRC.conf"}` points to a shared object, `{"$js": "..."}` is a small function kept as code, and `{"$set": [...]}` is a JavaScript Set.

## Commands

```
.venv\Scripts\python.exe tools\site\build.py          # writes the public page (+ the private one if the overlay exists)
.venv\Scripts\python.exe tools\site\build.py --test   # build\site\Cholak - Family Tree (test).html, marked TEST, to look at first
.venv\Scripts\python.exe tools\site\build.py --check  # is the public page what the JSON makes? (the hook runs this)
.venv\Scripts\python.exe tools\site\verify.py --old <saved page.html>   # data, code and screenshots vs a reference page
```

`verify.py` is for changes that should not change the page (refactoring the template or the data
format): save the page first, make the change, then compare. Add `--private` for the private page.

## Making a change

1. Edit the JSON (or the template for layout and code). Keep all 5 languages (pt, en, uk, bg, ro) in step.
2. Run `build.py --test` and open the test page; check that it renders without errors and the links do not cross.
3. Run `build.py`, then commit. The hook stamps the version into the template, rebuilds and adds the page.

## The private page

`Cholak - Family Tree.html` = the public data + `private/cholak-overlay.json`. Public changes reach
it automatically at every build. The overlay holds only what is private: living people's cards and
links, the texts that mention them, and a few template lines (no version stamp in its footer).

The overlay patches by content, not by position (format in `tools/site/overlay.py`). If a public
change touches something the overlay is anchored on, the build stops and names the anchor: fix the
overlay entry. To change the private part, edit the overlay, or build the private page, edit a copy
of it and run `tools\site\overlay.py --from-page <that copy>` to recompute the overlay.

## History

The data was extracted once from the hand-edited page by `tools/site/extract.py` (now retired; it
refuses to run without `--force`). Both pages were verified equivalent (data, code and Edge
screenshots in 3 languages × desktop/phone) before the switch. Backups of the last hand-edited
pages: `build/backup/2026-12-21-before-switch/` (local only).
