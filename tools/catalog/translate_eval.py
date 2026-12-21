"""Test which model translates metric-book phrases well enough, at what cost.

All items go in ONE request per model (one system prompt, short JSON out): that is also how the
pipeline should call a model for translation. Scores English against checked references
(tools/catalog/eval/translate_refs.json); Portuguese is kept for a human look.

  python tools/catalog/translate_eval.py --model gemini-flash-lite-latest
  python tools/catalog/translate_eval.py --write-prompt prompt.txt          # for a Claude agent run
  python tools/catalog/translate_eval.py --score-file claude-haiku.json --label claude-haiku
"""
from __future__ import annotations

import argparse
import importlib.util
import json
import re
import time
from pathlib import Path

from catlib import REPO, norm_latin, utf8_stdout

REFS = Path(__file__).parent / "eval" / "translate_refs.json"
OUT = Path(r"D:\Claude\index\translate")
PRICES = {  # USD per million tokens (input, output), as in docs/plan section 12
    "gemini-flash-lite-latest": (0.30, 2.50), "gemini-flash-latest": (0.75, 3.75),
    "claude-haiku": (0.10, 0.50), "claude-sonnet": (2.0, 10.0), "claude-opus": (4.0, 20.0)}

SYSTEM = """You translate short phrases from 19th/early-20th-century Bessarabian church books, censuses
and confession lists (pre-1918 Russian, Ukrainian, Romanian) into English and Brazilian Portuguese.
Rules: translate, do not explain. Keep every number. Keep [brackets], "?" and abbreviations' expansions
in brackets as given. Never change, complete or guess a personal name: transliterate it
(Афанасій -> Afanasiy, Христина -> Hristina, Іоаннъ -> Ioann, Ѳеодоръ -> Feodor). Return JSON only:
[{"id": "...", "en": "...", "pt": "..."}] for every item."""

SCHEMA = {"type": "ARRAY", "items": {"type": "OBJECT", "properties": {
    "id": {"type": "STRING"}, "en": {"type": "STRING"}, "pt": {"type": "STRING"}},
    "required": ["id", "en", "pt"]}}

STOP = {"the", "a", "an", "of", "to", "in", "at", "on", "and"}


def prompt(items: list[dict]) -> str:
    return "Items:\n" + json.dumps([{"id": i["id"], "text": i["text"]} for i in items], ensure_ascii=False, indent=0)


def tokens(s: str) -> list[str]:
    return [norm_latin(t) for t in re.findall(r"[A-Za-zÀ-ÿ']+|\d+", s) if t.lower() not in STOP and norm_latin(t) or t.isdigit()]


def score(items: list[dict], answers: list[dict]) -> dict:
    by = {a.get("id"): a for a in answers}
    rows, passed = [], 0
    for it in items:
        a = by.get(it["id"], {})
        en = a.get("en", "")
        ref = [t for t in tokens(it["ref_en"]) if t]
        got = [t for t in tokens(en) if t]
        hit = sum(1 for t in ref if any(g == t or (len(t) >= 5 and g[:5] == t[:5]) for g in got))
        recall = hit / len(ref) if ref else 1.0
        nums_ok = all(n in re.findall(r"\d+", en) for n in re.findall(r"\d+", it["text"]))
        ok = bool(en) and recall >= 0.8 and nums_ok
        passed += ok
        rows.append({"id": it["id"], "kind": it["kind"], "text": it["text"], "ref_en": it["ref_en"], "en": en,
                     "pt": a.get("pt", ""), "recall": round(recall, 2), "numbers_ok": nums_ok, "pass": ok})
    return {"passed": passed, "total": len(items), "rows": rows}


def report(label: str, res: dict, usage: dict | None) -> None:
    print(f"\n== {label}: {res['passed']}/{res['total']} pass (recall >= 0.8 and all numbers kept)")
    if usage:
        print(f"   tokens in {usage['in']}, out {usage['out']}, cost ${usage['cost']:.5f} "
              f"(${usage['cost'] / res['total'] * 1000:.3f} per 1000 phrases)")
    for r in res["rows"]:
        if not r["pass"]:
            print(f"   ✗ {r['id']} {r['text'][:50]!r}: got {r['en']!r} | ref {r['ref_en']!r}")


def main() -> None:
    utf8_stdout()
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--model")
    ap.add_argument("--write-prompt")
    ap.add_argument("--score-file")
    ap.add_argument("--label")
    a = ap.parse_args()
    items = json.loads(REFS.read_text(encoding="utf-8"))
    OUT.mkdir(parents=True, exist_ok=True)

    if a.write_prompt:
        Path(a.write_prompt).write_text(SYSTEM + "\n\n" + prompt(items) + "\n", encoding="utf-8")
        print(f"wrote {a.write_prompt}")
        return
    if a.score_file:
        res = score(items, json.loads(Path(a.score_file).read_text(encoding="utf-8-sig")))
        label = a.label or Path(a.score_file).stem
        (OUT / f"{label}-scored.json").write_text(json.dumps(res, ensure_ascii=False, indent=1), encoding="utf-8")
        report(label, res, None)
        return

    spec = importlib.util.spec_from_file_location("gemini", REPO / ".claude/skills/gemini/scripts/gemini.py")
    gem = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(gem)
    t0 = time.time()
    resp = gem.generate(prompt(items), model=a.model, system=SYSTEM, temperature=0, schema=SCHEMA)
    text, finish = gem.response_text(resp)
    um = resp.get("usageMetadata", {})
    tin = um.get("promptTokenCount", 0)
    tout = um.get("candidatesTokenCount", 0) + um.get("thoughtsTokenCount", 0)
    pin, pout = PRICES.get(a.model, (0, 0))
    usage = {"in": tin, "out": tout, "cost": tin * pin / 1e6 + tout * pout / 1e6,
             "seconds": round(time.time() - t0, 1), "model_version": resp.get("modelVersion"), "finish": finish}
    answers = json.loads(text)
    res = score(items, answers)
    res["usage"] = usage
    (OUT / f"{a.model}-scored.json").write_text(json.dumps(res, ensure_ascii=False, indent=1), encoding="utf-8")
    report(f"{a.model} ({usage['model_version']}, {usage['seconds']} s)", res, usage)


if __name__ == "__main__":
    main()
