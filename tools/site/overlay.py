"""Private overlay: the private tree page = the public data + a small patch kept out of git.

The overlay file (private/cholak-overlay.json, git-ignored because it holds living people) has:
  "values":   {NAME: patch}      patches for the data values (P, LINKS, UI, ...)
  "template": [{"old", "new", "regex"?}]   text replacements in the template, each must match once

A patch is always an object:
  {"$value": v}                         replace with v
  {"$delete": true}                     remove this key
  {"$text": [{"old", "new"}, ...]}      edit a long text: each old part must occur exactly once in the
                                        public text; all are replaced together
  {"$list": [{"replace": [...], "with": [...]}, {"after": x, "insert": [...]}]}
                                        edit a list by content (not by position), so items added to
                                        the public list later still reach the private page
  {key: patch, ..., "$insert_after": {prev_key or "^": {new_key: value, ...}}}
                                        edit an object key by key; new keys keep their position
Because list edits are anchored on content, a public change to an anchored item makes the build
stop with a clear error instead of silently producing a wrong private page.

  python tools/site/overlay.py --from-page "Cholak - Family Tree.html"   (re)create the overlay
"""
from __future__ import annotations

import argparse
import difflib
import json
import os
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

REPO = Path(__file__).resolve().parents[2]
OVERLAY = REPO / "private" / "cholak-overlay.json"
PRIVATE_PAGE = REPO / "Cholak - Family Tree.html"


# ---------- apply ----------
def apply(base, patch, path="$"):
    if not isinstance(patch, dict):
        raise ValueError(f"{path}: a patch must be an object")
    if "$value" in patch:
        return patch["$value"]
    if "$text" in patch:
        if not isinstance(base, str):
            raise ValueError(f"{path}: text patch on a non-string")
        spans = []   # all anchors are located in the original text, then replaced together
        for e in patch["$text"]:
            n = base.count(e["old"])
            if n != 1:
                raise ValueError(f"{path}: overlay text anchor found {n} times in the public text (needs 1): {e['old'][:120]!r}")
            i = base.find(e["old"])
            spans.append((i, i + len(e["old"]), e["new"]))
        spans.sort()
        if any(spans[k][1] > spans[k + 1][0] for k in range(len(spans) - 1)):
            raise ValueError(f"{path}: overlay text edits overlap")
        for i, j, new in reversed(spans):
            base = base[:i] + new + base[j:]
        return base
    if "$list" in patch:
        if not isinstance(base, list):
            raise ValueError(f"{path}: list patch on a non-list")
        out = list(base)
        for op in patch["$list"]:
            if "replace" in op:
                old, i = op["replace"], _find(out, op["replace"])
                if i < 0:
                    raise ValueError(f"{path}: overlay anchor not found in the public data: {json.dumps(old, ensure_ascii=False)[:200]}")
                out[i:i + len(old)] = op["with"]
            else:
                i = -1 if op["after"] == "^" else _find(out, [op["after"]])
                if op["after"] != "^" and i < 0:
                    raise ValueError(f"{path}: overlay anchor not found in the public data: {json.dumps(op['after'], ensure_ascii=False)[:200]}")
                out[i + 1:i + 1] = op["insert"]
        return out
    if not isinstance(base, dict):
        raise ValueError(f"{path}: object patch on a non-object")
    inserts = patch.get("$insert_after", {})
    for k in patch:
        if not k.startswith("$") and k not in base:
            raise ValueError(f"{path}.{k}: key not in the public data")
    for k in inserts:
        if k != "^" and k not in base:
            raise ValueError(f"{path}: insert anchor {k!r} not in the public data")
    out = dict(inserts.get("^", {}))
    for k, v in base.items():
        p = patch.get(k)
        if p is None:
            out[k] = v
        elif not p.get("$delete"):
            out[k] = apply(v, p, f"{path}.{k}")
        out.update(inserts.get(k, {}))
    return out


def _find(seq, sub):
    n = len(sub)
    hits = [i for i in range(len(seq) - n + 1) if seq[i:i + n] == sub]
    if len(hits) > 1:
        raise ValueError(f"overlay anchor matches {len(hits)} places: {json.dumps(sub, ensure_ascii=False)[:200]}")
    return hits[0] if hits else -1


def apply_template(template: str, edits: list[dict]) -> str:
    import re
    for e in edits:
        if e.get("regex"):
            template, n = re.subn(e["old"], lambda m: e["new"], template, flags=re.M)
        else:
            n = template.count(e["old"])
            template = template.replace(e["old"], e["new"])
        if n != 1:
            raise ValueError(f"template overlay edit matched {n} times (needs 1): {e['old'][:120]!r}")
    return template


def load() -> dict | None:
    return json.loads(OVERLAY.read_text(encoding="utf-8")) if OVERLAY.exists() else None


# ---------- diff (to create the overlay from an existing private page) ----------
def diff(a, b):
    """Patch p with apply(a, p) == b (key order included), or None when equal."""
    if a == b and json.dumps(a, ensure_ascii=False) == json.dumps(b, ensure_ascii=False):
        return None
    if isinstance(a, dict) and isinstance(b, dict):
        bk = list(b)
        if [k for k in a if k in b] != [k for k in bk if k in a]:
            return {"$value": b}             # keys reordered: replace whole
        p, ins, prev = {}, {}, "^"
        for k in bk:
            if k in a:
                prev = k
            else:
                ins.setdefault(prev, {})[k] = b[k]
        for k in a:
            if k not in b:
                p[k] = {"$delete": True}
            else:
                d = diff(a[k], b[k])
                if d is not None:
                    p[k] = d
        if ins:
            p["$insert_after"] = ins
        return p
    if isinstance(a, list) and isinstance(b, list):
        sa = [json.dumps(x, ensure_ascii=False, sort_keys=True) for x in a]
        sb = [json.dumps(x, ensure_ascii=False, sort_keys=True) for x in b]
        ops = []
        for tag, i1, i2, j1, j2 in difflib.SequenceMatcher(None, sa, sb, autojunk=False).get_opcodes():
            if tag == "equal":
                continue
            if tag == "insert":
                ops.append({"after": a[i1 - 1] if i1 else "^", "insert": b[j1:j2]})
            else:
                ops.append({"replace": a[i1:i2], "with": b[j1:j2]})
        p = {"$list": ops}
        try:
            if json.dumps(apply(a, p), ensure_ascii=False) == json.dumps(b, ensure_ascii=False):
                return p
        except ValueError:
            pass
        return {"$value": b}                 # anchors not unique: replace whole
    if isinstance(a, str) and isinstance(b, str) and len(a) > 200:
        p = {"$text": _diff_text(a, b)}
        try:
            if apply(a, p) == b:
                return p
        except ValueError:
            pass
    return {"$value": b}


def _diff_text(a: str, b: str) -> list[dict]:
    """Word-level replacements in a long text, each widened until its old text is unique."""
    import re
    ta, tb = re.findall(r"\w+|\W", a), re.findall(r"\w+|\W", b)
    pos = [0]
    for t in ta:
        pos.append(pos[-1] + len(t))
    edits = []
    for tag, i1, i2, j1, j2 in difflib.SequenceMatcher(None, ta, tb, autojunk=False).get_opcodes():
        if tag == "equal":
            continue
        c = 3
        while True:
            lo, hi = max(0, i1 - c), min(len(ta), i2 + c)
            old = a[pos[lo]:pos[hi]]
            if a.count(old) == 1 or (lo == 0 and hi == len(ta)):
                break
            c += 3
        edits.append({"old": old, "new": a[pos[lo]:pos[i1]] + "".join(tb[j1:j2]) + a[pos[i2]:pos[hi]]})
    # merge edits whose contexts overlap, so each applies cleanly after the previous one
    merged = []
    for e in edits:
        if merged and merged[-1]["_hi"] > a.find(e["old"]):
            prev = merged[-1]
            s0 = a.find(prev["old"])
            s1 = a.find(e["old"])
            end = max(s0 + len(prev["old"]), s1 + len(e["old"]))
            prev["old"] = a[s0:end]
            prev["new"] = None  # recomputed below
            prev["_hi"] = end
        else:
            s = a.find(e["old"])
            merged.append({**e, "_hi": s + len(e["old"])})
    out = []
    for m in merged:
        if m["new"] is None:   # recompute the merged span's replacement from the two full texts
            s0 = a.find(m["old"]); s1 = s0 + len(m["old"])
            sm = difflib.SequenceMatcher(None, a, b, autojunk=False)
            def map_pos(i):
                for blk in sm.get_matching_blocks():
                    if blk.a <= i <= blk.a + blk.size:
                        return blk.b + (i - blk.a)
                return None
            b0, b1 = map_pos(s0), map_pos(s1)
            if b0 is None or b1 is None:
                return [{"old": a, "new": b}]
            m["new"] = b[b0:b1]
        out.append({"old": m["old"], "new": m["new"]})
    return out


def diff_template(a: str, b: str) -> list[dict]:
    la, lb = a.splitlines(keepends=True), b.splitlines(keepends=True)
    edits = []
    for tag, i1, i2, j1, j2 in difflib.SequenceMatcher(None, la, lb, autojunk=False).get_opcodes():
        if tag == "equal":
            continue
        c = 0
        while True:   # widen the context until the old text is unique
            lo, hi = max(0, i1 - c), min(len(la), i2 + c)
            old = "".join(la[lo:hi])
            if old and a.count(old) == 1:
                break
            c += 1
        new = "".join(la[lo:i1] + lb[j1:j2] + la[i2:hi])
        edits.append({"old": old, "new": new})
    return edits


def main() -> None:
    try:
        sys.stdout.reconfigure(encoding="utf-8")
    except AttributeError:
        pass
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--from-page", type=Path, required=True, help="the private page to take the differences from")
    a = ap.parse_args()
    from build import load_values
    from extract import apply_edits, extract
    html = a.from_page.read_text(encoding="utf-8")
    values, edits = extract(html)
    priv_template = apply_edits(html, edits)
    pub_values = load_values()
    pub_template = (REPO / "site" / "cholak" / "template.html").read_text(encoding="utf-8")
    out = {"values": {}, "template": diff_template(pub_template, priv_template)}
    for name in pub_values:
        d = diff(pub_values[name], values[name])
        if d is not None:
            out["values"][name] = d
    # the public version stamp changes at every commit: match that line by pattern, not by text
    for e in out["template"]:
        if e["old"].startswith("const BUILD = {") and e["old"].count("\n") == 1 and e["new"] == "":
            e.update(old=r"^const BUILD = \{[^}]*\};.*\n", regex=True)
    OVERLAY.parent.mkdir(parents=True, exist_ok=True)
    OVERLAY.write_text(json.dumps(out, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    print(f"Wrote {OVERLAY.relative_to(REPO)}: values {sorted(out['values'])}, {len(out['template'])} template edits")


if __name__ == "__main__":
    main()
    sys.stdout.flush()
    os._exit(0)
