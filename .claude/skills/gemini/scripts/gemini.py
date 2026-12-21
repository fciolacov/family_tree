"""Send a prompt (optionally with images/PDFs) to the Google Gemini API (AI Studio key).

The API key is never stored in plain text. It is read from a DPAPI-encrypted file
(%APPDATA%\\gemini\\api-key.dpapi) that only the current Windows user on this machine can
decrypt, decrypted in memory, and sent in the x-goog-api-key header (never in the URL, so
it does not end up in logs). Manage the key with gemini_key.py.

Examples:
  python gemini.py "Say hello"
  python gemini.py "Transcribe this page" --file page1.jpg page2.jpg --model gemini-pro-latest
  python gemini.py --list-models
  python gemini.py "Index this page" --file p.jpg --schema schema.json --temperature 0 --raw-json
    (--schema: a JSON file with a Gemini responseSchema; the answer is then JSON of that shape.
     --raw-json prints the whole API response, including usageMetadata and modelVersion.)

Import it to call Gemini from other scripts: generate(), response_text(), list_models().
"""
from __future__ import annotations

import argparse
import base64
import json
import os
import sys
import time
import urllib.error
import urllib.request
from pathlib import Path

KEY_FILE = Path(os.environ.get("APPDATA", "")) / "gemini" / "api-key.dpapi"
BASE = "https://generativelanguage.googleapis.com/v1beta"
MIME = {
    ".jpg": "image/jpeg", ".jpeg": "image/jpeg", ".png": "image/png", ".webp": "image/webp",
    ".gif": "image/gif", ".heic": "image/heic", ".pdf": "application/pdf", ".txt": "text/plain",
    ".md": "text/plain", ".html": "text/html", ".csv": "text/csv",
}
RETRY_CODES = (0, 429, 500, 502, 503, 504)


class GeminiError(RuntimeError):
    pass


def load_key() -> str:
    """Decrypt the stored key (DPAPI, current user). Raises if no key is stored."""
    import win32crypt  # pywin32

    if not KEY_FILE.exists():
        raise GeminiError(f"No API key stored at {KEY_FILE}. Run gemini_key.py --set first.")
    blob = bytes.fromhex(KEY_FILE.read_text(encoding="ascii").strip())
    _desc, data = win32crypt.CryptUnprotectData(blob, None, None, None, 0)
    return data.decode("utf-16-le")


def _request(url: str, key: str, body: bytes | None = None, timeout: int = 600) -> dict:
    headers = {"x-goog-api-key": key}
    if body is not None:
        headers["Content-Type"] = "application/json; charset=utf-8"
    req = urllib.request.Request(url, data=body, headers=headers, method="POST" if body else "GET")
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return json.loads(r.read().decode("utf-8"))


def list_models(key: str | None = None) -> list[dict]:
    key = key or load_key()
    r = _request(f"{BASE}/models?pageSize=200", key)
    return [
        {"model": m["name"].removeprefix("models/"), "displayName": m.get("displayName"),
         "inputTokenLimit": m.get("inputTokenLimit")}
        for m in r.get("models", []) if "generateContent" in m.get("supportedGenerationMethods", [])
    ]


def generate(prompt: str, files=(), model: str = "gemini-flash-latest", system: str | None = None,
             temperature: float | None = None, schema: str | Path | None = None,
             media_resolution: str | None = None, retries: int = 3, key: str | None = None) -> dict:
    """Call generateContent and return the raw API response (a dict)."""
    parts = []
    for f in files:
        p = Path(f)
        mime = MIME.get(p.suffix.lower())
        if not mime:
            raise GeminiError(f"Unsupported file type: {p}")
        parts.append({"inline_data": {"mime_type": mime, "data": base64.b64encode(p.read_bytes()).decode("ascii")}})
    parts.append({"text": prompt})
    body: dict = {"contents": [{"role": "user", "parts": parts}]}
    if system:
        body["system_instruction"] = {"parts": [{"text": system}]}
    gen: dict = {}
    if temperature is not None:
        gen["temperature"] = temperature
    if schema:
        gen["responseMimeType"] = "application/json"
        gen["responseSchema"] = schema if isinstance(schema, dict) else json.loads(Path(schema).read_text(encoding="utf-8"))
    if media_resolution:
        gen["mediaResolution"] = "MEDIA_RESOLUTION_" + media_resolution.upper()
    if gen:
        body["generationConfig"] = gen
    data = json.dumps(body, ensure_ascii=False).encode("utf-8")
    if len(data) > 19 * 1024 * 1024:
        print(f"warning: request is {len(data) / 2**20:.1f} MB; the inline limit is ~20 MB", file=sys.stderr)

    key = key or load_key()
    url = f"{BASE}/models/{model}:generateContent"
    for attempt in range(1, retries + 2):
        try:
            return _request(url, key, data)
        except urllib.error.HTTPError as e:
            code, msg = e.code, e.read().decode("utf-8", "replace")[:500]
        except (urllib.error.URLError, TimeoutError, ConnectionError) as e:
            code, msg = 0, str(e)
        if attempt <= retries and code in RETRY_CODES:
            print(f"Gemini API {code}, retry {attempt} of {retries}", file=sys.stderr)
            time.sleep(10 * attempt * attempt)
            continue
        raise GeminiError(f"Gemini API error ({code}): {msg}")
    raise GeminiError("unreachable")


def response_text(resp: dict) -> tuple[str, str | None]:
    """The answer text (thought parts left out) and the finish reason."""
    cands = resp.get("candidates") or []
    if not cands:
        raise GeminiError(f"No candidates returned. promptFeedback: {json.dumps(resp.get('promptFeedback'))}")
    c = cands[0]
    text = "".join(p.get("text", "") for p in c.get("content", {}).get("parts", []) if p.get("text") and not p.get("thought"))
    return text, c.get("finishReason")


def main() -> int:
    sys.stdout.reconfigure(encoding="utf-8")
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("prompt", nargs="?")
    ap.add_argument("--file", nargs="*", default=[])
    ap.add_argument("--system")
    ap.add_argument("--model", default="gemini-flash-latest")
    ap.add_argument("--temperature", type=float)
    ap.add_argument("--out-file")
    ap.add_argument("--raw-json", action="store_true")
    ap.add_argument("--schema")
    ap.add_argument("--retries", type=int, default=3)
    ap.add_argument("--media-resolution", choices=["low", "medium", "high"])
    ap.add_argument("--list-models", action="store_true")
    a = ap.parse_args()
    try:
        if a.list_models:
            for m in list_models():
                print(f"{m['model']}\t{m['displayName']}\t{m['inputTokenLimit']}")
            return 0
        if not a.prompt:
            ap.error("a prompt is required")
        resp = generate(a.prompt, a.file, a.model, a.system, a.temperature, a.schema, a.media_resolution, a.retries)
        if a.raw_json:
            out = json.dumps(resp, ensure_ascii=False)
        else:
            out, finish = response_text(resp)
            if finish and finish != "STOP":
                print(f"warning: finishReason {finish}", file=sys.stderr)
        if a.out_file:
            Path(a.out_file).write_text(out, encoding="utf-8")
            print(f"Saved to {a.out_file}")
        else:
            print(out)
        return 0
    except GeminiError as e:
        print(e, file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.exit(main())
