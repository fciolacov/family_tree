"""Shared helpers for the family catalog: paths, JSON(L) I/O, name normalisation, surname clusters.

The catalog's source of truth is plain JSON/JSONL under catalog/ (in git). SQLite is built from it
(build_db.py) into build/catalog.sqlite, which is not in git and can be rebuilt at any time.
"""
from __future__ import annotations

import json
import os
import re
import sys
import unicodedata
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]
CATALOG = REPO / "catalog"
BUILD = REPO / "build"
DB_PATH = BUILD / "catalog.sqlite"


def utf8_stdout() -> None:
    for s in (sys.stdout, sys.stderr):
        try:
            s.reconfigure(encoding="utf-8")
        except AttributeError:
            pass


def archive_path(rel: str) -> Path:
    """Absolute path of an archive file. The catalog stores relative paths; the root is in catalog/archive.json
    (or the environment variable FAMILY_ARCHIVE). An absolute path is returned unchanged."""
    root = os.environ.get("FAMILY_ARCHIVE") or read_json(CATALOG / "archive.json")["root"]
    return Path(root) / rel


def read_json(path: Path):
    return json.loads(Path(path).read_text(encoding="utf-8-sig"))


def read_jsonl(path: Path) -> list[dict]:
    out = []
    with open(path, encoding="utf-8-sig") as f:
        for line in f:
            line = line.strip()
            if line:
                out.append(json.loads(line))
    return out


def write_jsonl(path: Path, rows: list[dict]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with open(path, "w", encoding="utf-8", newline="\n") as f:
        for r in rows:
            f.write(json.dumps(r, ensure_ascii=False, sort_keys=False) + "\n")


# --- name normalisation ---------------------------------------------------------------------
_LAT_RULES = [("dzh", "j"), ("zh", "j"), ("kh", "h"), ("iy", "i"), ("ii", "i"), ("yi", "i"),
              ("y", "i"), ("ie", "e"), ("ph", "f"), ("th", "t"), ("w", "v"), ("ts", "c")]
_CYR_MAP = str.maketrans({"і": "и", "ї": "и", "й": "и", "ѣ": "е", "ё": "е", "ѳ": "ф", "ѵ": "и", "ы": "и",
                          "ъ": "", "ь": ""})


def norm_latin(s: str | None) -> str:
    """Lower-case Latin key that ignores transliteration choices (Vasiliy = Vasilii = Vasili)."""
    if not s:
        return ""
    s = unicodedata.normalize("NFKD", s).encode("ascii", "ignore").decode().lower()
    s = re.sub(r"[^a-z]", "", s)
    for a, b in _LAT_RULES:
        s = s.replace(a, b)
    return re.sub(r"(.)\1+", r"\1", s)


def norm_cyr(s: str | None) -> str:
    """Key for a Cyrillic string as written: old letters folded, hard/soft signs dropped."""
    if not s:
        return ""
    s = s.lower().translate(_CYR_MAP)
    s = re.sub(r"[^а-я ]", " ", s)
    return " ".join(s.split())


def surname_base(s: str | None) -> str:
    """Normalised surname with the feminine ending removed (Prodanova -> prodanov)."""
    k = norm_latin(s)
    if re.search(r"(ov|ev|in)a$", k):
        k = k[:-1]
    return k


# Spellings of one given name in Church Slavonic, Russian, Bulgarian, Romanian and Portuguese records.
_GIVEN = {norm_latin(v): norm_latin(names[0]) for names in (
    ("Ivan", "Ioann", "Ioan", "Ion", "Joan", "Joao", "Yanko"), ("Afanasiy", "Atanas", "Tanas", "Afanasie", "Atanasie"),
    ("Feodor", "Todor", "Teodor", "Fedor", "Fyodor"), ("Georgiy", "Gheorghe", "Georgi", "Egor"),
    ("Dimitriy", "Dmitriy", "Dimitar", "Dumitru", "Mito", "Mitya"), ("Nikolay", "Nicolae", "Nikola"),
    ("Vasiliy", "Vasile", "Vasil"), ("Panteleimon", "Panteley", "Pantelei"), ("Petr", "Petru", "Petar"),
    ("Stefan", "Stepan"), ("Mikhail", "Mihail", "Mihai"), ("Damyan", "Damian", "Demyan"),
    ("Elisaveta", "Elizaveta"), ("Paraskoviya", "Paraskeva", "Praskovya"), ("Akilina", "Akelina", "Akulina"),
    ("Khristina", "Hristina", "Cristina")) for v in names}


def given_key(s: str | None) -> str:
    """Search key of a given name: Ioann, Ivan and Ioan give the same key. For finding, never for proof."""
    k = norm_latin(s)
    return _GIVEN.get(k, k)


def age_years(s: str | None) -> float | None:
    """'1 1/2 г' -> 1.5, '3 м' -> 0.25, '2 н' -> 0.04, '1 д' -> 0; no unit means years."""
    m = re.match(r"\s*(\d+)?\s*(1/2|½)?\s*([a-zа-я]?)", (s or "").lower())
    if not m or not (m.group(1) or m.group(2)):
        return None
    n = int(m.group(1) or 0) + (0.5 if m.group(2) else 0)
    return round(n / {"м": 12, "m": 12, "н": 52, "д": 365}.get(m.group(3), 1), 2)


class Clusters:
    """Surname clusters: explicit ones from catalog/names.json, otherwise one cluster per base form."""

    def __init__(self, names_file: Path | None = None):
        spec = read_json(names_file or CATALOG / "names.json")
        self.explicit = [(c["id"], c["label"], re.compile(c["latin_regex"], re.I),
                          re.compile(c["cyrillic_regex"], re.I) if c.get("cyrillic_regex") else None)
                         for c in spec["clusters"]]
        self.labels = {c["id"]: c["label"] for c in spec["clusters"]}

    def assign(self, surname_latin: str | None, as_written: str | None = None) -> tuple[str | None, str]:
        """(cluster id, how): how is 'names.json' for an explicit rule, 'auto' for a base-form cluster."""
        lat = surname_latin or ""
        for cid, _label, rx_lat, rx_cyr in self.explicit:
            if lat and rx_lat.search(lat):
                return cid, "names.json"
        base = surname_base(lat)
        if not base:
            return None, ""
        if base not in self.labels:
            self.labels[base] = re.sub(r"a$", "", lat.strip()) if re.search(r"(ov|ev|in)a$", lat.strip()) else lat.strip()
        return base, "auto"

    def label(self, cid: str | None) -> str:
        return self.labels.get(cid or "", cid or "?")
