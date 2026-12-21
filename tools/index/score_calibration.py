"""Score index JSONL files against calibration/truth.json, one row per configuration.

  python tools/index/score_calibration.py D:\\Claude\\index\\calib\\keys12\\*.jsonl --hits-out hits.csv
"""
from __future__ import annotations

import argparse
import csv
import glob
import json
import re
import sys
from collections import defaultdict
from pathlib import Path
from statistics import mean

HERE = Path(__file__).resolve().parent


def persons(rec):
    for e in (rec.get("result") or {}).get("entries") or []:
        yield from e.get("persons") or []


def given_matches(p, prefixes) -> bool:
    g = re.sub(r"[^a-z]", "", str(p.get("given_latin") or "").lower())
    return any(g.startswith(x) for x in prefixes)


def text_of(p) -> str:
    return f"{p.get('surname_latin') or ''} {p.get('as_written') or ''}"


def latin(p) -> str:
    return f"{p.get('given_latin') or ''} {p.get('patronymic_latin') or ''} {p.get('surname_latin') or ''}"


def score(files: list[str], truth_path: Path, hits_out: str | None = None) -> list[dict]:
    truth = json.loads(truth_path.read_text(encoding="utf-8"))
    sets = {s["id"]: s for s in truth["sets"]}
    rows = []
    for pattern in files:
        for f in glob.glob(pattern) or [pattern]:
            for line in Path(f).read_text(encoding="utf-8").splitlines():
                if line.strip():
                    rows.append(json.loads(line))
    groups = defaultdict(list)
    for r in rows:
        if r.get("ok"):
            groups[r["config"]].append(r)

    hits, report = [], []
    for cfg, grp in groups.items():
        by_key = {f"{r['source']}|{r['scan']}": r for r in grp}
        out = {"config": cfg, "model_version": grp[0].get("model_version")}

        g = sets.get("golitsa1887")
        if g:
            absent = re.compile(g["absent_surname_regex"], re.I)
            exact = abs_err = n_pages = phantom = fp = 0
            for pg in g["pages"]:
                r = by_key.get(f"{g['source']}|{pg}")
                if not r:
                    continue
                n_pages += 1
                want = int(g["entry_counts"][str(pg)])
                got = len((r.get("result") or {}).get("entries") or [])
                exact += want == got
                abs_err += abs(want - got)
                if want == 0:
                    phantom += got
                fp += sum(1 for p in persons(r) if absent.search(text_of(p)))
            pf = pn = 0
            for tp in g["persons"]:
                r = by_key.get(f"{g['source']}|{tp['page']}")
                if not r:
                    continue
                pn += 1
                pf += any(p.get("role") == tp["role"] and given_matches(p, tp["given"]) for p in persons(r))
            out.update(golitsa_pages=n_pages, entry_count_exact=f"{exact}/{n_pages}", entry_count_abs_err=abs_err,
                       phantom_entries_blank_page=phantom, golitsa_named_found=f"{pf}/{pn}", false_surname_hits=fp)

        v = sets.get("glavan1912")
        if v:
            rx = re.compile(v["surname_regex"], re.I)
            known = {str(tp["page"]) for tp in v["persons"]}
            vf = vn = other = 0
            for tp in v["persons"]:
                r = by_key.get(f"{v['source']}|{tp['page']}")
                if not r:
                    continue
                vn += 1
                vf += any(rx.search(text_of(p)) and given_matches(p, tp["given"]) for p in persons(r))
            for pg in v["pages"]:
                r = by_key.get(f"{v['source']}|{pg}")
                if not r:
                    continue
                for p in persons(r):
                    if rx.search(text_of(p)):
                        if str(pg) not in known:
                            other += 1
                        hits.append({"config": cfg, "page": pg, "known_page": str(pg) in known, "role": p.get("role"),
                                     "as_written": p.get("as_written"), "latin": latin(p), "confidence": p.get("confidence")})
            out.update(cholak_known_found=f"{vf}/{vn}", cholak_hits_other_pages=other)

        k = sets.get("keys")
        if k:
            rx = re.compile(k["surname_regex"], re.I)
            kf = kn = extra = 0
            c_found, c_extra = [], []
            for pg in k["pages"]:
                r = by_key.get(f"{k['source']}|{pg}")
                if not r:
                    continue
                want = [tp for tp in k["persons"] if tp["page"] == pg]
                chol = [p for p in persons(r) if rx.search(text_of(p))]
                used = set()
                for tp in want:
                    kn += 1
                    m = next((p for p in chol if given_matches(p, tp["given"])), None)
                    if m:
                        kf += 1
                        c_found.append(float(m.get("confidence") or 0))
                        used.add(str(m.get("as_written")))
                for p in chol:
                    if str(p.get("as_written")) not in used:
                        extra += 1
                        c_extra.append(float(p.get("confidence") or 0))
                        hits.append({"config": cfg, "page": pg, "known_page": True, "role": p.get("role"),
                                     "as_written": p.get("as_written"), "latin": latin(p), "confidence": p.get("confidence")})
            out.update(keys_pages=sum(1 for pg in k["pages"] if f"{k['source']}|{pg}" in by_key),
                       keys_cholak_found=f"{kf}/{kn}", keys_extra_cholak_readings=extra,
                       conf_found=round(mean(c_found), 2) if c_found else None,
                       conf_extra=round(mean(c_extra), 2) if c_extra else None)

        usage = [r.get("usage") or {} for r in grp]
        out.update(pages=len(grp),
                   avg_seconds=round(mean(r.get("ms") or 0 for r in grp) / 1000, 1),
                   avg_tokens_in=int(mean(u.get("input") or 0 for u in usage)),
                   avg_tokens_out=int(mean((u.get("output") or 0) + (u.get("thinking") or 0) for u in usage)),
                   failed_pages=sum(1 for r in rows if r.get("config") == cfg and not r.get("ok")))
        report.append(out)

    if hits_out:
        with open(hits_out, "w", newline="", encoding="utf-8-sig") as f:
            w = csv.DictWriter(f, fieldnames=["config", "page", "known_page", "role", "as_written", "latin", "confidence"])
            w.writeheader()
            w.writerows(hits)
    return report


def main() -> None:
    sys.stdout.reconfigure(encoding="utf-8")
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("files", nargs="+", help="JSONL files or glob patterns")
    ap.add_argument("--truth", default=str(HERE / "calibration" / "truth.json"))
    ap.add_argument("--hits-out", help="optional CSV of surname hits, to check by eye")
    ap.add_argument("--columns", nargs="*", help="only print these columns")
    a = ap.parse_args()
    report = score(a.files, Path(a.truth), a.hits_out)
    cols = a.columns or list(dict.fromkeys(c for r in report for c in r))
    print("\t".join(cols))
    for r in report:
        print("\t".join("" if r.get(c) is None else str(r.get(c)) for c in cols))
    if a.hits_out:
        print(f"Hits written to {a.hits_out}")


if __name__ == "__main__":
    main()
