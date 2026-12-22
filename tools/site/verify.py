"""Check that a page built from the JSON sources is equivalent to a reference page.

  1. data: every data value evaluated in V8 in both pages, compared in full (shared objects expanded);
  2. code and markup: the template extracted from the new page equals the old page's template, after
     the SRC.x additions (folded into SRC) are set aside;
  3. rendering: Edge headless screenshots of both pages (languages x desktop/phone), compared pixel
     by pixel. A throwaway browser profile is used.

  python tools/site/verify.py [--old <reference.html>] [--new <built.html>] [--private] [--no-shots]

Without --new it builds a fresh copy into build/site/ (never over the real pages) and compares it with
--old (default: the published page; with --private: the private page). Use --old with a saved copy
of a page, e.g. from git history, to see that a refactoring of the template or data changed nothing.
"""
from __future__ import annotations

import argparse
import json
import os
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from build import PRIVATE, PUBLIC, build  # noqa: E402
from extract import REPO, apply_edits, extract  # noqa: E402

EDGE = Path(r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe")
SHOTS = REPO / "build" / "site" / "verify"
VIEWS = [("desktop", 1400, 1000), ("phone", 390, 844)]
LANGS = ["pt", "en", "uk"]


def diff_paths(a, b, path="", out=None, limit=10):
    out = [] if out is None else out
    if len(out) >= limit:
        return out
    if type(a) is not type(b):
        out.append(f"{path}: type {type(a).__name__} vs {type(b).__name__}")
    elif isinstance(a, dict):
        for k in sorted(set(a) | set(b)):
            if k not in a or k not in b:
                out.append(f"{path}.{k}: only in {'new' if k not in a else 'old'}")
            else:
                diff_paths(a[k], b[k], f"{path}.{k}", out, limit)
    elif isinstance(a, list):
        if len(a) != len(b):
            out.append(f"{path}: length {len(a)} vs {len(b)}")
        for i, (x, y) in enumerate(zip(a, b)):
            diff_paths(x, y, f"{path}[{i}]", out, limit)
    elif a != b:
        out.append(f"{path}: {str(a)[:60]!r} vs {str(b)[:60]!r}")
    return out


def check_data(old_html: str, new_html: str) -> bool:
    old_v, old_e = extract(old_html, keep_refs=False)
    new_v, new_e = extract(new_html, keep_refs=False)
    ok = True
    for n in old_v:
        d = diff_paths(old_v[n], new_v.get(n))
        if d:
            ok = False
            print(f"  ✗ data {n}: " + "; ".join(d))
    print(f"  {'✓' if ok else '✗'} data: {len(old_v)} values compared in full")
    # code/markup: same template once the data spans are blanked out
    t_old = apply_edits(old_html, [(a, b, t) for a, b, t in old_e])
    t_new = apply_edits(new_html, [(a, b, t) for a, b, t in new_e])
    same = t_old == t_new
    if not same:
        import difflib
        d = list(difflib.unified_diff(t_old.splitlines(), t_new.splitlines(), lineterm="", n=0))[:20]
        print("  ✗ code/markup differ:\n    " + "\n    ".join(d))
    print(f"  {'✓' if same else '✗'} code and markup outside the data: identical ({len(t_old):,} chars)")
    return ok and same


def shoot(page: Path, out: Path, lang: str, w: int, h: int, profile: str) -> None:
    url = page.resolve().as_uri() + f"?lang={lang}"
    cmd = [str(EDGE), "--headless=new", "--disable-gpu", "--hide-scrollbars", "--no-first-run",
           f"--user-data-dir={profile}", f"--window-size={w},{h}", "--virtual-time-budget=6000",
           f"--screenshot={out}", url]
    subprocess.run(cmd, capture_output=True, timeout=120)


def check_shots(old: Path, new: Path) -> bool:
    SHOTS.mkdir(parents=True, exist_ok=True)
    ok = True
    for lang in LANGS:
        for view, w, h in VIEWS:
            for attempt in range(3):   # the page itself has a few pixels of render noise: retake before failing
                if _pair(old, new, lang, view, w, h, last=attempt == 2):
                    break
            else:
                ok = False
    return ok


def _pair(old: Path, new: Path, lang: str, view: str, w: int, h: int, last: bool) -> bool:
    from PIL import Image, ImageChops
    res = []
    for tag, page in (("old", old), ("new", new)):
        prof = tempfile.mkdtemp(prefix="edge-verify-")
        try:
            f = SHOTS / f"{lang}-{view}-{tag}.png"
            if f.exists():
                f.unlink()
            shoot(page, f, lang, w, h, prof)
            res.append(f)
        finally:
            shutil.rmtree(prof, ignore_errors=True)
    if not all(f.exists() for f in res):
        print(f"  ✗ {lang} {view}: screenshot missing")
        return False
    a, b = (Image.open(f).convert("RGB") for f in res)
    bbox = ImageChops.difference(a, b).getbbox() if a.size == b.size else (0, 0) + a.size
    if bbox:
        print(f"  {'✗' if last else '…'} {lang} {view}: pixels differ in box {bbox}" + ("" if last else ", retaking"))
        return False
    print(f"  ✓ {lang} {view}: identical ({a.size[0]}x{a.size[1]})")
    return True


def main() -> None:
    try:
        sys.stdout.reconfigure(encoding="utf-8")
    except AttributeError:
        pass
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--old", type=Path, help="reference page (default: the published page, or the private one with --private)")
    ap.add_argument("--new", type=Path, help="an already-built page to check (default: build a fresh one first)")
    ap.add_argument("--private", action="store_true", help="build with the private overlay")
    ap.add_argument("--no-shots", action="store_true")
    a = ap.parse_args()
    old = a.old or (PRIVATE if a.private else PUBLIC)
    if a.new is None:  # always check what the current JSON + template produce, never a stale build
        name = "check-private.html" if a.private else "check.html"
        a.new = build(REPO / "build" / "site" / name, private=a.private)
    old_html, new_html = old.read_text(encoding="utf-8"), a.new.read_text(encoding="utf-8")
    print(f"Old: {old} ({len(old_html):,} chars)\nNew: {a.new} ({len(new_html):,} chars)")
    ok = check_data(old_html, new_html)
    if not a.no_shots:
        ok = check_shots(old, a.new) and ok
    print("RESULT:", "equivalent" if ok else "DIFFERENT")
    sys.stdout.flush()
    os._exit(0 if ok else 1)


if __name__ == "__main__":
    main()
