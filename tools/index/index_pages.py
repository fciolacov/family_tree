"""Build a name index of register pages with Gemini: one JSON line per page, appended to --out.

Each line records the source, the image file and its SHA-256, the model and the exact model
version, the prompt version, the time taken, the token usage and the extracted result.
Pages already indexed with the same configuration are skipped, so a run can be stopped and
resumed. The output is a finding aid: names must be checked on the image before they count
as facts.

  python tools/index/index_pages.py --dir D:\\FamilyArchive\\familysearch\\golitsa\\metric-books\\1887-1890 --pages golitsa_1887-1890_metric_s0008 \\
      --source golitsa-1887-d58 --model gemini-flash-lite-latest --tiles 2x2 \\
      --out D:\\Claude\\index\\calib\\golitsa1887.flash-lite.jsonl
"""
from __future__ import annotations

import argparse
import hashlib
import importlib.util
import json
import sys
import time
from datetime import datetime
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent.parent
sys.path.insert(0, str(HERE))
from tiles import make_tiles  # noqa: E402


def load_gemini():
    path = ROOT / ".claude" / "skills" / "gemini" / "scripts" / "gemini.py"
    spec = importlib.util.spec_from_file_location("gemini", path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def parse_pages(spec: list[str]) -> list[str]:
    """'8-28', '149', '8,9,10' or names like 'Glavan_1912_x_p187' -> list of base names."""
    out: list[str] = []
    for item in spec:
        for part in item.split(","):
            part = part.strip()
            if not part:
                continue
            a, sep, b = part.partition("-")
            if sep and a.isdigit() and b.isdigit():
                out += [str(n) for n in range(int(a), int(b) + 1)]
            else:
                out.append(part)
    return out


def sha256(path: Path) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def index_pages(dir: str, pages: list[str], source: str, out: str, model: str = "gemini-flash-lite-latest",
                prompt_version: str = "v1", ext: str = ".jpg", media_resolution: str = "high", tag: str = "",
                tile_cols: int = 1, tile_rows: int = 1, tile_dir: str = r"D:\Claude\index\tiles",
                files_by_page: dict[str, str] | None = None) -> int:
    gemini = load_gemini()
    key = gemini.load_key()
    config = f"{model}|{prompt_version}|{media_resolution}|t{tile_cols}x{tile_rows}{tag}"
    schema = HERE / "page-index.schema.json"
    prompt = (HERE / f"page-index.prompt.{prompt_version}.md").read_text(encoding="utf-8")
    out_path = Path(out)
    out_path.parent.mkdir(parents=True, exist_ok=True)

    done = set()
    if out_path.exists():
        for line in out_path.read_text(encoding="utf-8").splitlines():
            if line.strip():
                o = json.loads(line)
                if o.get("ok"):
                    done.add(f"{o['file']}|{o['config']}")

    n = 0
    for p in pages:
        file = Path(dir) / ((files_by_page or {}).get(str(p)) or f"{p}{ext}")
        if f"{file.name}|{config}" in done:
            continue
        if not file.exists():
            print(f"warning: missing {file}", file=sys.stderr)
            continue
        sha = sha256(file)
        rec = {
            "source": source, "file": file.name, "scan": str(p), "sha256": sha,
            "model": model, "model_version": None, "prompt_version": prompt_version,
            "media_resolution": media_resolution, "config": config,
            "at": datetime.now().isoformat(timespec="seconds"), "ms": 0, "usage": None,
            "ok": False, "error": None, "result": None,
        }
        t0 = time.monotonic()
        try:
            tdir = Path(tile_dir) / f"{source}_{sha[:8]}_{model}_{tile_cols}x{tile_rows}"
            files = make_tiles(file, tile_cols, tile_rows, tdir)
            p2 = prompt
            if len(files) > 1:
                p2 = (f"The image is given as {len(files)} overlapping tiles of ONE scan, in order: column by column "
                      "from left to right, and top to bottom within each column. An entry's columns may continue "
                      "across tiles; list each entry only once.\n\n" + prompt)
            r = gemini.generate(p2, files, model=model, schema=schema, media_resolution=media_resolution or None, key=key)
            text, finish = gemini.response_text(r)
            um = r.get("usageMetadata", {})
            rec["model_version"] = r.get("modelVersion")
            rec["usage"] = {"input": um.get("promptTokenCount"), "output": um.get("candidatesTokenCount"),
                            "thinking": um.get("thoughtsTokenCount"), "finish": finish}
            rec["result"] = json.loads(text)
            rec["ok"] = True
        except Exception as e:  # recorded in the line, the run goes on
            rec["error"] = str(e)[:400]
        rec["ms"] = int((time.monotonic() - t0) * 1000)
        with open(out_path, "a", encoding="utf-8") as f:
            f.write(json.dumps(rec, ensure_ascii=False) + "\n")
        n += 1
        entries = len((rec["result"] or {}).get("entries") or [])
        print(f"{model} {source} {file.name} ok={rec['ok']} {rec['ms'] // 1000}s entries={entries}")
    print(f"Done: {n} page(s) indexed into {out}")
    return n


def main() -> None:
    sys.stdout.reconfigure(encoding="utf-8")
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--dir", required=True)
    ap.add_argument("--pages", required=True, nargs="+", help="e.g. 8-28 or 149,150 or file base names")
    ap.add_argument("--source", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--model", default="gemini-flash-lite-latest")
    ap.add_argument("--prompt-version", default="v1")
    ap.add_argument("--ext", default=".jpg")
    ap.add_argument("--media-resolution", default="high", choices=["", "low", "medium", "high"])
    ap.add_argument("--tag", default="")
    ap.add_argument("--tiles", default="1x1", help="COLSxROWS, e.g. 2x2: each tile gets its own image-token budget")
    ap.add_argument("--tile-dir", default=r"D:\Claude\index\tiles")
    a = ap.parse_args()
    cols, rows = (int(x) for x in a.tiles.lower().split("x"))
    index_pages(a.dir, parse_pages(a.pages), a.source, a.out, a.model, a.prompt_version, a.ext,
                a.media_resolution, a.tag, cols, rows, a.tile_dir)


if __name__ == "__main__":
    main()
