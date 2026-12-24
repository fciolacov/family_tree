"""Check the evidence chain: person -> evidence -> source / media -> link.

Rules enforced (exit 1 when broken):
  - every evidence line names an existing tree person, source and media of that source;
  - FamilySearch sources and media are "link-only", with a familysearch.org link or an archive reference;
  - every source has a provider and an archive reference, so it can always be cited;
  - every media line matches its file in files.jsonl;
  - with --files: every local file exists and still has the recorded SHA-256.
Then it lists people without evidence and FamilySearch sources that still lack a direct link.

  python tools/catalog/check_evidence.py [--files]
"""
from __future__ import annotations

import argparse
import hashlib

from catlib import CATALOG, archive_path, read_json, read_jsonl, utf8_stdout

TYPES = {"baptism", "marriage", "death", "census", "confession_list", "passenger_list",
         "foreigner_registration", "passport"}
STATUS = {"proven", "probable", "hypothesis"}


def main() -> None:
    utf8_stdout()
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--files", action="store_true", help="also check local files and hashes")
    a = ap.parse_args()
    sources = {s["id"]: s for s in read_jsonl(CATALOG / "sources.jsonl")}
    media = {m["id"]: m for m in read_jsonl(CATALOG / "media.jsonl")}
    evidence = list(read_jsonl(CATALOG / "evidence.jsonl"))
    trees = {t: read_json(CATALOG / "tree" / t / "people.json") for t in {e["tree"] for e in evidence}}
    bad = []

    files = {f["id"]: f for f in read_jsonl(CATALOG / "files.jsonl")}
    for m in media.values():
        f = files.get(m.get("file"))
        if not f or f["path"] != m["local"] or f["sha256"] != m["sha256"]:
            bad.append(f"{m['id']}: does not match its line in files.jsonl ({m.get('file')})")
        s = sources.get(m["source"])
        if not s:
            bad.append(f"{m['id']}: unknown source {m['source']}")
        elif s.get("provider") == "familysearch" and "publish" in m and m["publish"] not in ("link-only", "private"):
            bad.append(f"{m['id']}: a FamilySearch image may only be linked")
        if "url" in m and not m["url"].startswith("https://www.familysearch.org/ark:/61903/3:1:"):
            bad.append(f"{m['id']}: unexpected link {m['url']}")
        if a.files and "local" in m:
            f = archive_path(m["local"])
            if not f.exists():
                bad.append(f"{m['id']}: file missing: {f}")
            elif hashlib.sha256(f.read_bytes()).hexdigest() != m["sha256"]:
                bad.append(f"{m['id']}: file changed since it was catalogued: {f}")
    ids = set()
    for e in evidence:
        if e["id"] in ids:
            bad.append(f"{e['id']}: duplicate id")
        ids.add(e["id"])
        s = sources.get(e["source"])
        if e["person"] not in trees[e["tree"]]:
            bad.append(f"{e['id']}: no such person in the tree")
        if e["type"] not in TYPES or e["status"] not in STATUS:
            bad.append(f"{e['id']}: unknown type or status")
        if not s or not s.get("provider") or not s.get("archive_ref"):
            bad.append(f"{e['id']}: source {e['source']} is missing or cannot be cited")
        if e.get("media") and media.get(e["media"], {}).get("source") != e["source"]:
            bad.append(f"{e['id']}: media {e['media']} does not belong to source {e['source']}")

    used = {e["source"] for e in evidence}
    print(f"{len(evidence)} evidence lines, {len(media)} media ({sum('url' in m for m in media.values())} direct links), "
          f"{len(used)} sources used")
    for t, people in trees.items():
        have = {e["person"] for e in evidence if e["tree"] == t}
        print(f"{t}: {len(have)} of {len(people)} cards have evidence; without: "
              + ", ".join(p for p in people if p not in have))
    print("FamilySearch sources without a direct link: "
          + (", ".join(sorted(i for i in used if sources[i]["provider"] == "familysearch" and not sources[i].get("url"))) or "none"))
    if bad:
        raise SystemExit("PROBLEMS:\n  " + "\n  ".join(bad))
    print("OK")


if __name__ == "__main__":
    main()
