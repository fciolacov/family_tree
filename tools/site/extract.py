"""RETIRED as a tool (21 Dec 2026): the JSON files are now the source and the HTML is generated.
Its functions (extract, apply_edits, MANIFEST) are still used by build.py, verify.py and overlay.py.
Running it rewrites the JSON files from the HTML, so it refuses unless given --force.

Original purpose, one-time extraction: move the data of the public tree page into JSON files plus a template.

Reads "Cholak - Family Tree (public).html" (never writes it) and writes:
  catalog/tree/cholak/{people,relations,shared,countries,news}.json   the family data
  site/cholak/{ui,map,map-geo}.json                                    interface texts and map data
  site/cholak/template.html                                            the page with @@NAME@@ placeholders

Values are evaluated in V8, so helper calls such as born(1912) are stored as their result. Objects
shared through a constant (SRC.conf, B.proven, GLAVAN, ...) are kept as {"$ref": "SRC.conf"};
functions as {"$js": "<source>"}; Sets as {"$set": [...]}. build.py turns them back into JavaScript.

  python tools/site/extract.py
"""
from __future__ import annotations

import json
import os
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from jsparse import JS, script_blocks  # noqa: E402

REPO = Path(__file__).resolve().parents[2]
PAGE = REPO / "Cholak - Family Tree (public).html"
SITE = REPO / "site" / "cholak"
TREE = REPO / "catalog" / "tree" / "cholak"

SHARED = ["GLAVAN", "GL_SP", "GL_SPq", "SP", "BESS", "B", "SRC", "TH_GL"]
# name -> (file, key inside the file or None when the file holds just that value)
MANIFEST = {
    "UI": (SITE / "ui.json", "UI"), "CT": (SITE / "ui.json", "CT"),
    "NEWS_UI": (SITE / "ui.json", "NEWS_UI"), "MAP_UI": (SITE / "ui.json", "MAP_UI"),
    **{n: (TREE / "shared.json", n) for n in SHARED},
    "P": (TREE / "people.json", None),
    "MARRIAGES": (TREE / "relations.json", "MARRIAGES"), "LINKS": (TREE / "relations.json", "LINKS"),
    "TIER": (TREE / "relations.json", "TIER"), "DIRECT": (TREE / "relations.json", "DIRECT"),
    "CTRY": (TREE / "countries.json", "CTRY"),
    "NEWS": (TREE / "news.json", None),
    "MAP_GEO": (SITE / "map-geo.json", None),
    "PLACES": (SITE / "map.json", "PLACES"), "MV": (SITE / "map.json", "MV"), "PT": (SITE / "map.json", "PT"),
    "SHIP": (SITE / "map.json", "SHIP"), "LMAP": (SITE / "map.json", "LMAP"),
    "LCOL": (SITE / "map.json", "LCOL"), "LSTY": (SITE / "map.json", "LSTY"),
}
BLOCK_NAMES = {   # which names each inline script block holds, and the helpers needed to evaluate them
    1: {"data": ["UI", *SHARED, "P", "MARRIAGES", "LINKS", "TIER", "DIRECT", "CTRY", "CT"],
        "helpers": ["born", "bornc", "same", "tierOf"], "iife": False},
    2: {"data": ["NEWS", "NEWS_UI"], "helpers": [], "iife": False},
    3: {"data": ["MAP_GEO", "PLACES", "MV", "PT", "SHIP", "MAP_UI", "LMAP", "LCOL", "LSTY"],
        "helpers": ["WK", "same4"], "iife": True},
}


def u16_index(s: str):
    """Map a UTF-16 offset (Acorn's positions) to a Python string index."""
    table, u = [], 0
    for i, ch in enumerate(s):
        table.append((u, i))
        u += 2 if ord(ch) > 0xFFFF else 1
    lookup = {a: b for a, b in table}
    lookup[u] = len(s)
    return lambda off: lookup[off]


def extract(html: str, keep_refs: bool = True) -> tuple[dict, list[tuple[int, int, str]]]:
    """Returns (values by name, edits) where an edit replaces html[a:b] with text.
    keep_refs=False writes shared objects out in full (for comparing two pages)."""
    values, edits = {}, []
    blocks = script_blocks(html)
    for bi, spec in BLOCK_NAMES.items():
        a, b = blocks[bi]
        src = html[a:b]
        py = u16_index(src)
        js = JS()
        try:
            stmts = js.statements(src, iife=spec["iife"])
            wanted = set(spec["data"]) | set(spec["helpers"])
            for s in stmts:
                name = s.get("name")
                is_src_add = bool(name) and name.startswith("SRC.") and "SRC" in spec["data"]
                if name not in wanted and not is_src_add:
                    continue
                code = src[py(s["start"]):py(s["end"])]
                err = js.run(code, name)
                if err:
                    raise RuntimeError(f"block {bi}: could not evaluate {name}: {err}")
                if is_src_add:     # folded into SRC in shared.json: drop the statement
                    edits.append((a + py(s["start"]), a + py(s["end"]), ""))
                elif name in spec["data"]:
                    i0, i1 = s["init"]
                    edits.append((a + py(i0), a + py(i1), f"@@{name}@@"))
            missing = [n for n in spec["data"] if not any(e[2] == f"@@{n}@@" for e in edits)]
            if missing:
                raise RuntimeError(f"block {bi}: not found: {missing}")
            values.update(js.export(spec["data"], SHARED if bi == 1 and keep_refs else []))
        finally:
            js.close()
    return values, edits


def write_outputs(values: dict, template: str) -> None:
    files: dict[Path, dict] = {}
    for name, (path, key) in MANIFEST.items():
        if key is None:
            files[path] = values[name]
        else:
            files.setdefault(path, {})[key] = values[name]
    for path, data in files.items():
        path.parent.mkdir(parents=True, exist_ok=True)
        indent = None if path.name == "map-geo.json" else 1
        path.write_text(json.dumps(data, ensure_ascii=False, indent=indent) + "\n", encoding="utf-8")
        print(f"  {path.relative_to(REPO)}  ({path.stat().st_size:,} bytes)")
    (SITE / "template.html").write_text(template, encoding="utf-8", newline="")
    print(f"  {(SITE / 'template.html').relative_to(REPO)}  ({len(template):,} chars)")


def apply_edits(html: str, edits: list[tuple[int, int, str]]) -> str:
    out, last = [], 0
    for a, b, text in sorted(edits):
        out.append(html[last:a])
        out.append(text)
        last = b
    out.append(html[last:])
    return "".join(out)


def main() -> None:
    try:
        sys.stdout.reconfigure(encoding="utf-8")
    except AttributeError:
        pass
    if "--force" not in sys.argv:
        print("extract.py is retired: the JSON files are the source now (edit them, then run build.py).\n"
              "Running it would overwrite catalog/tree/cholak/*.json and site/cholak/* from the HTML. "
              "Use --force only to recover from a hand edit of the page.")
        return
    html = PAGE.read_text(encoding="utf-8")
    values, edits = extract(html)
    print(f"Extracted {len(values)} values from {PAGE.name}:")
    write_outputs(values, apply_edits(html, edits))


if __name__ == "__main__":
    main()
    sys.stdout.flush()
    os._exit(0)   # mini-racer's V8 threads can keep the process alive
