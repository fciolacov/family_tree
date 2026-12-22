# family_tree
Bunch of features referring researching and building your family tree

## Contents

| Path | What it is |
|---|---|
| `Cholak - Family Tree (public).html` | Interactive family tree of João Ciolacov / Ioann Cholak (Glavan, Bessarabia → São Paulo), in Portuguese (BR), English, Ukrainian, Bulgarian and Romanian, with a phone layout. Public version: living and recently deceased people are left out. Open it in a browser; add `?lang=pt`, `en`, `uk`, `bg` or `ro` to the address to pick the language. **Generated, do not edit:** built by `tools/site/build.py` from the JSON in `catalog/tree/cholak/` and `site/cholak/` (see `site/README.md`). |
| `catalog/tree/cholak/`, `site/cholak/` | The tree's sources: people, links, sources and news (JSON), interface texts, map data and the page template. |
| `tools/site/` | `build.py` (builds the pages; `--test` for a marked test copy, `--check` to detect hand edits), `verify.py` (compares a build with a reference page), `overlay.py` (the private page's overlay). |
| `.githooks/pre-commit` | Refuses a hand-edited tree page, stamps the version and commit date/time into the template and rebuilds the page (see below). |
| `research/` | The research behind the tree, in Markdown: the proven line, the 1911 and 1916 Glavan confession lists, the Cholak branches, the sources searched, next steps and draft archive requests. Start with `research/README.md`. |
| `.claude/skills/familysearch-records/` | Claude Code skill: browse, download, read and translate FamilySearch record images (Python scripts plus reading guides). |
| `.claude/skills/family-site/` | Claude Code skill: add findings to the tree (JSON format, content rules, build and check). |
| `.claude/agents/metric-book-reader.md` | Claude Code agent that transcribes and translates already-downloaded church-book pages. It never receives the FamilySearch token. |

## Version stamp

The public tree's footer shows "Version N · committed <date, time>". A pre-commit hook writes it into the `const BUILD = {...}` line of `site/cholak/template.html` and rebuilds the page whenever the page or its sources are part of a commit. N is the number of commits that changed the page, so the first stamped commit gets the next number. Turn the hook on once per clone:

```
git config core.hooksPath .githooks
```

The commit hash can't be shown, because it depends on the file's own content. Commits made on the GitHub website skip the hook, so their stamp stays at the previous version (and the page is not rebuilt: edit the sources locally instead).

## Using the skill and agent

Open Claude Code in this folder, then:
- type `/familysearch-records`, or just paste a FamilySearch link;
- ask "use o agente metric-book-reader para ler ...", or type `@agent-metric-book-reader`;
- to put findings into the tree, type `/family-site` (or just ask): it edits the JSON and rebuilds the pages.

Requirements: Windows, Python 3.13 and PowerShell (PowerPoint for the slide builder). Set up once: `python -m venv .venv` then `.venv\Scripts\pip install -r requirements.txt`.
The FamilySearch session id (`fssessionid`) is pasted into the chat when needed and is never stored in this repository.
