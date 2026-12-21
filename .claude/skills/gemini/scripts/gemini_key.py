"""Store, test, or remove the Gemini (Google AI Studio) API key.

The key is encrypted with Windows DPAPI (current-user scope) and saved to
%APPDATA%\\gemini\\api-key.dpapi, with the file's permissions limited to the current user.
Only this Windows account on this machine can decrypt it. It is never written to the
repository, an environment variable, or the console. The file format is the same one
PowerShell's ConvertFrom-SecureString writes (hex of the DPAPI blob of the UTF-16 key).

  python gemini_key.py --set      # prompts for the key (input hidden); run it in your own terminal
  python gemini_key.py --test     # checks that the stored key works
  python gemini_key.py --remove   # deletes the stored key
"""
from __future__ import annotations

import argparse
import getpass
import os
import subprocess
import sys

from gemini import KEY_FILE, list_models


def set_key() -> None:
    import win32crypt  # pywin32

    key = getpass.getpass("Paste Gemini API key (input hidden): ").strip()
    if not key:
        raise SystemExit("Empty key, nothing saved.")
    blob = win32crypt.CryptProtectData(key.encode("utf-16-le"), None, None, None, None, 0)
    KEY_FILE.parent.mkdir(parents=True, exist_ok=True)
    KEY_FILE.write_text(blob.hex(), encoding="ascii")
    user = os.environ["USERNAME"]
    subprocess.run(["icacls", str(KEY_FILE.parent), "/inheritance:r", "/grant:r", f"{user}:(OI)(CI)F"], check=True, capture_output=True)
    subprocess.run(["icacls", str(KEY_FILE), "/inheritance:r", "/grant:r", f"{user}:F"], check=True, capture_output=True)
    print(f"Key encrypted and saved to {KEY_FILE}")


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    g = ap.add_mutually_exclusive_group(required=True)
    g.add_argument("--set", action="store_true")
    g.add_argument("--test", action="store_true")
    g.add_argument("--remove", action="store_true")
    a = ap.parse_args()
    if a.set:
        set_key()
    elif a.remove:
        if KEY_FILE.exists():
            KEY_FILE.unlink()
            print("Key removed.")
        else:
            print("No key stored.")
    else:
        print(f"Key OK: {len(list_models())} models available.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
