"""Transliterate (pre-1918) Russian Cyrillic into the Latin forms used in this research. No model needed.

Scheme: the research's usual forms (Afanasiy, Feodor, Ioann, Arabadzhi, Mariya): й -> y, х -> kh,
ж -> zh, ч -> ch, ц -> ts, ю -> yu, я -> ya; old letters ѣ -> e, і -> i, ѳ -> f, ѵ -> i; final ъ and
ь dropped (ь inside a word -> '). Bracketed editorial marks and "?" are kept as they are.

  python tools/catalog/translit.py "Афанасій Ивановъ Чолакъ"      -> Afanasiy Ivanov Cholak
"""
from __future__ import annotations

import re
import sys

_MAP = {
    "а": "a", "б": "b", "в": "v", "г": "g", "д": "d", "е": "e", "ё": "e", "ж": "zh", "з": "z",
    "и": "i", "й": "y", "к": "k", "л": "l", "м": "m", "н": "n", "о": "o", "п": "p", "р": "r",
    "с": "s", "т": "t", "у": "u", "ф": "f", "х": "kh", "ц": "ts", "ч": "ch", "ш": "sh",
    "щ": "shch", "ъ": "", "ы": "y", "ь": "'", "э": "e", "ю": "yu", "я": "ya",
    "ѣ": "e", "і": "i", "ї": "i", "ѳ": "f", "ѵ": "i", "є": "e", "ґ": "g",
}


def translit(text: str) -> str:
    text = text.replace("дж", "dzh").replace("Дж", "Dzh").replace("ДЖ", "DZH")
    # soft sign before a vowel or at word end is not written in these name forms
    text = re.sub(r"ь(?=[\s,.;:)\]]|$)", "", text)
    out = []
    for ch in text:
        low = ch.lower()
        if low in _MAP:
            lat = _MAP[low]
            out.append(lat.capitalize() if ch != low and lat else lat)
        elif ch == "I" or ch == "i":            # Latin I typed in place of Cyrillic І
            out.append(ch)
        else:
            out.append(ch)
    s = "".join(out)
    return re.sub(r"(?<=[aeiouy])y(?=[aeiou])", "y", s)


_GEN = (("ія", "ій"), ("ия", "ий"), ("ая", "ай"), ("іи", "ія"), ("ова", "овъ"), ("ева", "евъ"), ("ина", "инъ"))


def nominative(name: str) -> tuple[str, bool]:
    """Men's names written in the genitive ("Стефана Пантелеимонова Чолака", of Stefan Panteleimonov
    Cholak, as fathers appear in death entries) -> nominative. Returns (name, sure): sure is False when a
    word has an ending the rule cannot resolve (e.g. Кириллы, Папалы): flag it for a human look."""
    out, sure = [], True
    for w in name.split():
        for a, b in _GEN:
            if w.endswith(a):
                w = w[:-len(a)] + b
                break
        else:
            if re.search(r"[бвгджзклмнпрстфхцчшщ]а$", w):
                w = w[:-1]
            elif re.search(r"[ыи]$", w):
                sure = False
        out.append(w)
    return " ".join(out), sure


if __name__ == "__main__":
    try:
        sys.stdout.reconfigure(encoding="utf-8")
    except AttributeError:
        pass
    print(translit(" ".join(sys.argv[1:])))
