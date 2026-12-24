"""Build the tree pages from site/cholak/template.html + the JSON data files.

Since 21 Dec 2026 the JSON files are the source; the HTML pages are generated. Never edit the HTML.

  python tools/site/build.py            writes "Cholak - Family Tree (public).html" and, when
                                        private/cholak-overlay.json exists, "Cholak - Family Tree.html"
  python tools/site/build.py --test     writes build/site/Cholak - Family Tree (test).html only, with
                                        "(TEST)" in the tab title and a "<next>-test" version stamp
  python tools/site/build.py --check    exits 1 if the published page differs from a fresh build
                                        (i.e. someone edited the HTML by hand)
  python tools/site/build.py --out <file.html> [--private]   any other target
"""
from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from extract import MANIFEST, REPO, SITE  # noqa: E402
import overlay  # noqa: E402

PUBLIC = REPO / "Cholak - Family Tree (public).html"
PRIVATE = overlay.PRIVATE_PAGE
DEFAULT_OUT = PUBLIC
TEST_OUT = REPO / "build" / "site" / "Cholak - Family Tree (test).html"
STAMP_RE = re.compile(r'^const BUILD = \{v:("?[\w-]+"?), date:"[^"]*"\};', re.M)


def js(v) -> str:
    """JSON-ish data -> JavaScript source. {"$ref"}, {"$js"}, {"$set"} become code."""
    if isinstance(v, dict):
        if set(v) == {"$ref"}:
            return v["$ref"]
        if set(v) == {"$js"}:
            return v["$js"]
        if set(v) == {"$set"}:
            return "new Set(" + js(v["$set"]) + ")"
        return "{" + ",".join(json.dumps(k, ensure_ascii=False) + ":" + js(x) for k, x in v.items()) + "}"
    if isinstance(v, list):
        return "[" + ",".join(js(x) for x in v) + "]"
    s = json.dumps(v, ensure_ascii=False)
    return s.replace("</script", "<\\/script")


def load_evidence(tree: str = "cholak") -> dict:
    """Person -> its records for the page, from catalog/{evidence,media,sources}.jsonl. Only citations and
    links leave the catalog: never local paths, hashes or images."""
    cat = REPO / "catalog"
    rows = lambda n: [json.loads(x) for x in (cat / n).read_text(encoding="utf-8").splitlines() if x.strip()]
    sources = {s["id"]: s for s in rows("sources.jsonl")}
    media = {m["id"]: m for m in rows("media.jsonl")}
    out = {}
    for e in rows("evidence.jsonl"):
        if e["tree"] != tree:
            continue
        s, m = sources[e["source"]], media.get(e.get("media")) or {}
        item = {"t": e["type"], "y": e["year"], "s": e["status"], "p": s["provider"], "c": s["cite"],
                "l": {k: e[k] for k in ("folio", "scan", "entry", "family") if e.get(k)}}
        if m.get("url"):
            item["u"] = m["url"]
        elif s.get("url"):
            item["u"], item["start"] = s["url"], 1        # only the start of the book or list is known
        out.setdefault(e["person"], []).append(item)
    return out


def load_values() -> dict:
    cache, values = {}, {}
    for name, (path, key) in MANIFEST.items():
        if path not in cache:
            cache[path] = json.loads(path.read_text(encoding="utf-8"))
        values[name] = cache[path] if key is None else cache[path][key]
    values["EVID"] = load_evidence()
    return values


def test_stamp(template: str) -> str:
    """Mark a test build: tab title gets "(TEST)", footer version becomes "<n+1>-test" + now."""
    from datetime import datetime
    m = re.search(r'^const BUILD = \{v:(\d+), date:"[^"]*"\};', template, flags=re.M)
    if not m:
        raise SystemExit("version stamp line not found in the template")
    now = datetime.now().astimezone().isoformat(timespec="seconds")
    stamp = f'const BUILD = {{v:"{int(m.group(1)) + 1}-test", date:"{now}"}};'
    template = template[:m.start()] + stamp + template[m.end():]
    return template.replace("<title>Cholak - Family Tree</title>", "<title>Cholak - Family Tree (TEST)</title>", 1)


def render(test: bool = False, private: bool = False) -> str:
    template = (SITE / "template.html").read_text(encoding="utf-8")
    values = load_values()
    if test:
        template = test_stamp(template)
    if private:
        ov = overlay.load()
        if ov is None:
            raise SystemExit(f"no private overlay at {overlay.OVERLAY}")
        try:
            template = overlay.apply_template(template, ov.get("template", []))
            for name, patch in ov.get("values", {}).items():
                values[name] = overlay.apply(values[name], patch, name)
        except ValueError as e:
            raise SystemExit(f"private overlay no longer fits the public data: {e}\n"
                             f"Fix {overlay.OVERLAY.relative_to(REPO)} (see tools/site/overlay.py).")
    used = set()

    def sub(m):   # one top-level entry per line (a person, a link, a news item): readable git diffs
        used.add(m.group(1))
        v = values[m.group(1)]
        if isinstance(v, dict) and not (set(v) <= {"$ref", "$js", "$set"}):
            return "{\n" + ",\n".join(json.dumps(k, ensure_ascii=False) + ":" + js(x) for k, x in v.items()) + "\n}"
        if isinstance(v, list):
            return "[\n" + ",\n".join(js(x) for x in v) + "\n]"
        return js(v)

    html = re.sub(r"@@([A-Z_a-z]+)@@", sub, template)
    unused = set(values) - used
    if unused:
        raise SystemExit(f"data not used by the template: {sorted(unused)}")
    return html


def build(out: Path, test: bool = False, private: bool = False) -> Path:
    html = render(test=test, private=private)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(html, encoding="utf-8", newline="")
    return out


def check() -> bool:
    """True when the published page equals a fresh build (the version stamp line set aside)."""
    if not PUBLIC.exists():
        return True
    norm = lambda s: STAMP_RE.sub("", s.replace("\r\n", "\n"))   # git may check files out with CRLF
    have = norm(PUBLIC.read_text(encoding="utf-8"))
    want = norm(render())
    return have == want


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--out", type=Path)
    ap.add_argument("--private", action="store_true", help="with --out: apply the private overlay")
    ap.add_argument("--test", action="store_true", help="test build: own file name, (TEST) title, test version stamp")
    ap.add_argument("--check", action="store_true", help="fail if the published page was edited by hand")
    a = ap.parse_args()
    if a.check:
        if check():
            print(f"OK: {PUBLIC.name} matches the JSON sources")
            return
        raise SystemExit(f"{PUBLIC.name} differs from a build of the JSON sources: it was edited by hand.\n"
                         "Make the change in catalog/tree/cholak/*.json or site/cholak/* and run build.py.")
    if a.test or a.out:
        p = build(a.out or TEST_OUT, test=a.test, private=a.private)
        print(f"Built {p} ({p.stat().st_size:,} bytes)")
        return
    p = build(PUBLIC)
    print(f"Built {p.name} ({p.stat().st_size:,} bytes)")
    if overlay.load() is not None:
        p = build(PRIVATE, private=True)
        print(f"Built {p.name} ({p.stat().st_size:,} bytes, private, not in git)")
    else:
        print(f"(no {overlay.OVERLAY.relative_to(REPO)}: private page not built)")


if __name__ == "__main__":
    main()
