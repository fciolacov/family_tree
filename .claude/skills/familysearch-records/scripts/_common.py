"""Shared helpers for the FamilySearch scripts. Not run directly."""
from __future__ import annotations

import json
import sys
import urllib.error
import urllib.request
from pathlib import Path

DAS = "https://sg30p0.familysearch.org/service/records/storage/dascloud/das/v2"
DZ = "https://sg30p0.familysearch.org/service/records/storage/deepzoomcloud/dz/v1"


def utf8_stdout() -> None:
    sys.stdout.reconfigure(encoding="utf-8")


def parse_pages(spec) -> list[int]:
    """'140-187', '52,73,93', or a list of such strings -> sorted unique ints."""
    if isinstance(spec, str):
        spec = [spec]
    out: set[int] = set()
    for item in spec or []:
        for part in str(item).split(","):
            part = part.strip()
            if not part:
                continue
            a, sep, b = part.partition("-")
            if sep:
                out.update(range(int(a), int(b) + 1))
            else:
                out.add(int(part))
    return sorted(out)


def http_get(url: str, token: str | None = None, timeout: int = 120) -> tuple[int, bytes]:
    """GET a URL; returns (status, body). The token goes only into the Authorization header."""
    headers = {"User-Agent": "Mozilla/5.0"}
    if token:
        headers["Authorization"] = f"Bearer {token}"
    req = urllib.request.Request(url, headers=headers)
    try:
        with urllib.request.urlopen(req, timeout=timeout) as r:
            return r.status, r.read()
    except urllib.error.HTTPError as e:
        return e.code, e.read()
    except (urllib.error.URLError, TimeoutError) as e:
        return 0, str(e).encode()


def load_json(path: str | Path):
    return json.loads(Path(path).read_text(encoding="utf-8-sig"))


def first_title(sd) -> str | None:
    titles = sd.get("titles") or []
    return titles[0].get("value") if titles else None


def tail(uri: str | None) -> str:
    return (uri or "").rsplit("/", 1)[-1]


def font(size: int):
    from PIL import ImageFont
    try:
        return ImageFont.truetype("arialbd.ttf", size)
    except OSError:
        return ImageFont.load_default(size)
