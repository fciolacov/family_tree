# family_tree
Bunch of features referring researching and building your family tree

## Contents

| Path | What it is |
|---|---|
| `Cholak - Family Tree (public).html` | Interactive family tree of João Ciolacov / Ioann Cholak (Glavan, Bessarabia → São Paulo), in Portuguese (BR), English, Ukrainian and Bulgarian, with a phone layout. Public version: living and recently deceased people are left out. Open it in a browser; add `?lang=pt`, `en`, `uk` or `bg` to the address to pick the language. |
| `.githooks/pre-commit` | Stamps the public tree's footer with its version and commit date/time (see below). |
| `research/` | The research behind the tree, in Markdown: the proven line, the 1911 and 1916 Glavan confession lists, the Cholak branches, the sources searched, next steps and draft archive requests. Start with `research/README.md`. |
| `.claude/skills/familysearch-records/` | Claude Code skill: browse, download, read and translate FamilySearch record images (Python scripts plus reading guides). |
| `.claude/agents/metric-book-reader.md` | Claude Code agent that transcribes and translates already-downloaded church-book pages. It never receives the FamilySearch token. |

## Version stamp

The public tree's footer shows "Version N · committed <date, time>". A pre-commit hook writes it into the `const BUILD = {...}` line whenever the page is part of a commit. N is the number of commits that changed the page, so the first stamped commit gets the next number. Turn the hook on once per clone:

```
git config core.hooksPath .githooks
```

The commit hash can't be shown, because it depends on the file's own content. Commits made on the GitHub website skip the hook, so their stamp stays at the previous version.

## Using the skill and agent

Open Claude Code in this folder, then:
- type `/familysearch-records`, or just paste a FamilySearch link;
- ask "use o agente metric-book-reader para ler ...", or type `@agent-metric-book-reader`.

Requirements: Windows, Python 3.13 and PowerShell (PowerPoint for the slide builder). Set up once: `python -m venv .venv` then `.venv\Scripts\pip install -r requirements.txt`.
The FamilySearch session id (`fssessionid`) is pasted into the chat when needed and is never stored in this repository.
