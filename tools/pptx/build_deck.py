"""Turn a deck JSON (content only) into a .pptx with the helpers in pptdeck.py.

  python tools/pptx/build_deck.py docs/plan/family-archive-plan.json docs/plan/Family-Archive-Plan.pptx [--png-dir DIR]

Slide types: cover, statement, stats, cards, grid, table, tablecards, rows, flow, steps.
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from pptdeck import Deck  # noqa: E402


def build(spec: dict, out: str, png_dir: str | None = None) -> int:
    d = Deck(spec["palette"], spec.get("headFont", "Cambria"), spec.get("bodyFont", "Calibri"))
    M, W = d.M, d.W - 2 * d.M

    def lead(s, text, y, color="soft"):
        if text:
            t = d.text(s, text, M, y, W, 24, size=16, color=color, fit=True)
            return y + t.Height
        return y

    try:
        for sl in spec["slides"]:
            bg = sl.get("bg") or "paper"
            s = d.slide(bg, sl.get("notes"))
            kind = sl["type"]
            if kind in ("cover", "statement"):
                d.text(s, sl["eyebrow"].upper(), M, 150, W, 18, size=13, bold=True,
                       color="onDark" if bg == "accent" else "eyebrowDark")
                t = d.text(s, sl["title"], M, 176, W, 70, size=54, bold=True, head=True, color="onDark", fit=True)
                d.text(s, sl.get("lead", ""), M, t.Top + t.Height + 20, 760, 60, size=18,
                       color="onDark" if bg == "accent" else "onDarkSoft", fit=True)
            elif kind == "stats":
                y = d.header(s, sl["eyebrow"], sl["title"])
                y = d.card_row(s, y, sl["cards"])
                lead(s, sl.get("lead"), y + 24)
            elif kind == "cards":
                y = d.header(s, sl["eyebrow"], sl["title"])
                y = d.card_row(s, y + 8, sl["cards"])
                lead(s, sl.get("lead"), y + 24)
            elif kind == "grid":
                y = d.header(s, sl["eyebrow"], sl["title"])
                c = sl["cards"]
                y = d.card_row(s, y, c[0:3])
                d.card_row(s, y + 18, c[3:6])
            elif kind == "table":
                y = d.header(s, sl["eyebrow"], sl["title"])
                t = d.table(s, y, sl["cols"], sl["header"], sl["rows"], highlight=set(sl.get("highlight") or []))
                if sl.get("note"):
                    d.text(s, sl["note"], M, t.Top + t.Height + 16, W, 20, size=14, color="soft", fit=True)
            elif kind == "tablecards":
                y = d.header(s, sl["eyebrow"], sl["title"])
                t = d.table(s, y, sl["cols"], sl["header"], sl["rows"])
                d.card_row(s, t.Top + t.Height + 20, sl["cards"])
            elif kind == "rows":
                y = d.header(s, sl["eyebrow"], sl["title"])
                d.rows(s, y + 4, sl["rows"])
            elif kind == "flow":
                y = d.header(s, sl["eyebrow"], sl["title"])
                top, cw = y + 16, 190
                a = d.card_row(s, top, [sl["steps"][0]], x=M, w=cw, min_h=120)
                d.arrow(s, M + cw + 12, top + 49)
                d.card_row(s, top, [sl["steps"][1]], x=M + cw + 60, w=cw, min_h=120)
                d.arrow(s, M + 2 * cw + 72, top + 49)
                ox = M + 2 * cw + 120
                ow, oy = d.W - M - ox, top
                for o in sl["outputs"]:
                    b = d.box(s, ox, oy, ow, 26, fill="card", line="teal", name="Output")
                    d.set_text(b.TextFrame.TextRange, o, 14, "ink", bold=True)
                    b.TextFrame.MarginLeft = 12
                    b.TextFrame.VerticalAnchor = 3
                    oy += 32
                lead(s, sl.get("lead"), max(a, oy) + 28)
            elif kind == "steps":
                y = d.header(s, sl["eyebrow"], sl["title"])
                y = d.steps(s, y + 8, sl["steps"])
                if sl.get("note"):
                    d.text(s, sl["note"], M, y + 8, W, 20, size=14, color="soft", fit=True)
            else:
                raise ValueError(f"Unknown slide type '{kind}'")
        d.save(out, png_dir)
        return len(spec["slides"])
    finally:
        d.close()


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("json")
    ap.add_argument("out")
    ap.add_argument("--png-dir")
    a = ap.parse_args()
    spec = json.loads(Path(a.json).read_text(encoding="utf-8"))
    n = build(spec, a.out, a.png_dir)
    print(f"Saved {Path(a.out).resolve()} ({n} slides)")


if __name__ == "__main__":
    main()
