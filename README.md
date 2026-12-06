# family_tree
Bunch of features referring researching and building your family tree

## Contents

| Path | What it is |
|---|---|
| `Cholak - Family Tree (public).html` | Interactive family tree of João Ciolacov / Ioann Cholak (Glavan, Bessarabia → São Paulo), in Portuguese (BR), English, Ukrainian and Bulgarian, with a phone layout. Public version: living and recently deceased people are left out. Open it in a browser; add `?lang=pt`, `en`, `uk` or `bg` to the address to pick the language. |
| `research/` | The research behind the tree, in Markdown: the proven line, the 1911 and 1916 Glavan confession lists, the Cholak branches, the sources searched, next steps and draft archive requests. Start with `research/README.md`. |
| `.claude/skills/familysearch-records/` | Claude Code skill: browse, download, read and translate FamilySearch record images (PowerShell scripts plus reading guides). |
| `.claude/agents/metric-book-reader.md` | Claude Code agent that transcribes and translates already-downloaded church-book pages. It never receives the FamilySearch token. |

## Using the skill and agent

Open Claude Code in this folder, then:
- type `/familysearch-records`, or just paste a FamilySearch link;
- ask "use o agente metric-book-reader para ler ...", or type `@agent-metric-book-reader`.

Requirements: Windows with PowerShell 5.1 and `curl.exe`. No Python needed.
The FamilySearch session id (`fssessionid`) is pasted into the chat when needed and is never stored in this repository.
