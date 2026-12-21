"""Helpers that build PowerPoint decks through PowerPoint's COM interface (pywin32).

Works with PowerPoint 2010 or later on Windows. Canvas: 960 x 540 points (16:9). Colors are hex
strings without '#', or names from the palette. Text helpers understand **bold** markup and
"\\n" paragraph breaks.
"""
from __future__ import annotations

import os
from pathlib import Path

import pythoncom
import win32com.client

ALIGN = {"left": 1, "center": 2, "right": 3}
ANCHOR = {"top": 1, "middle": 3, "bottom": 4}
ROUNDED, OVAL, RIGHT_ARROW = 5, 9, 33
NO_GRID_STYLE = "{2D5ABB26-0587-4C30-8999-92F81FD0307C}"


def _put_indexed(obj, name: str, index: int, value) -> None:
    """Set an indexed COM property, e.g. Adjustments.Item(1) = 0.05."""
    dispid = obj._oleobj_.GetIDsOfNames(name)
    obj._oleobj_.Invoke(dispid, 0, pythoncom.DISPATCH_PROPERTYPUT, False, index, value)


class Deck:
    W, H, M = 960, 540, 48

    def __init__(self, palette: dict, head_font: str = "Cambria", body_font: str = "Calibri"):
        self.p = palette
        self.head_font, self.body_font = head_font, body_font
        self.app = win32com.client.DispatchEx("PowerPoint.Application")
        self.pres = self.app.Presentations.Add(0)          # 0 = no window
        self.pres.PageSetup.SlideWidth = self.W
        self.pres.PageSetup.SlideHeight = self.H

    # --- colors and text -------------------------------------------------------------------
    def color(self, name_or_hex: str) -> int:
        h = self.p.get(name_or_hex, name_or_hex).lstrip("#")
        r, g, b = int(h[0:2], 16), int(h[2:4], 16), int(h[4:6], 16)
        return r + 256 * g + 65536 * b                     # COM wants BGR order

    def set_text(self, tr, text: str, size: float = 14, color: str = "ink", bold: bool = False,
                 head: bool = False, align: str = "left", space_after: float = 0) -> None:
        parts = text.split("**")
        plain, runs = "", []
        for k, part in enumerate(parts):
            if k % 2 == 1 and part:
                runs.append((len(plain) + 1, len(part)))
            plain += part
        tr.Text = plain.replace("\r\n", "\r").replace("\n", "\r")
        f = tr.Font
        f.Name = self.head_font if head else self.body_font
        f.Size = size
        f.Color.RGB = self.color(color)
        f.Bold = -1 if bold else 0
        f.Italic = 0
        pf = tr.ParagraphFormat
        pf.Alignment = ALIGN[align]
        pf.SpaceAfter = space_after
        pf.SpaceBefore = 0
        for start, length in runs:
            tr.Characters(start, length).Font.Bold = -1

    # --- shapes ------------------------------------------------------------------------------
    def slide(self, background: str = "paper", notes: str | None = None):
        s = self.pres.Slides.Add(self.pres.Slides.Count + 1, 12)   # 12 = blank layout
        s.FollowMasterBackground = 0
        s.Background.Fill.Solid()
        s.Background.Fill.ForeColor.RGB = self.color(background)
        if notes:
            s.NotesPage.Shapes.Placeholders(2).TextFrame.TextRange.Text = notes
        return s

    def text(self, s, text: str, x, y, w, h=20, size=14, color="ink", bold=False, head=False,
             align="left", anchor="top", space_after=0, fit=False, name=None):
        """A text box with no inner margins. fit=True grows the box to its text (read .Height after)."""
        sh = s.Shapes.AddTextbox(1, x, y, w, h)
        tf = sh.TextFrame
        tf.WordWrap = -1
        tf.AutoSize = 0
        tf.MarginLeft = tf.MarginRight = tf.MarginTop = tf.MarginBottom = 0
        tf.VerticalAnchor = ANCHOR[anchor]
        self.set_text(tf.TextRange, text, size, color, bold, head, align, space_after)
        if fit:
            tf.AutoSize = 1
        else:
            sh.Height = h
        if name:
            sh.Name = name
        return sh

    def box(self, s, x, y, w, h, fill="card", line=None, radius=0.05, name=None, kind=ROUNDED):
        sh = s.Shapes.AddShape(kind, x, y, w, h)
        if kind == ROUNDED:
            _put_indexed(sh.Adjustments, "Item", 1, radius)
        sh.Fill.Visible = -1
        sh.Fill.Solid()
        sh.Fill.ForeColor.RGB = self.color(fill)
        if line:
            sh.Line.Visible = -1
            sh.Line.ForeColor.RGB = self.color(line)
            sh.Line.Weight = 0.75
        else:
            sh.Line.Visible = 0
        sh.Shadow.Visible = 0
        if name:
            sh.Name = name
        return sh

    def header(self, s, eyebrow: str, title: str, dark: bool = False) -> float:
        """Eyebrow + title at fixed positions; content starts at y = 124."""
        m, w = self.M, self.W - 2 * self.M
        self.text(s, eyebrow.upper(), m, 38, w, 16, size=12, bold=True,
                  color="eyebrowDark" if dark else "accent", name="Eyebrow")
        self.text(s, title, m, 56, w, 48, size=32, bold=True, head=True,
                  color="onDark" if dark else "ink", name="Title")
        return 124

    def card_text(self, s, x, y, w, card: dict, title_color="accent", pad=16):
        """Card text: optional big number, title paragraph, body paragraphs."""
        paras = []
        if card.get("big"):
            paras.append(card["big"])
        if card.get("title"):
            paras.append(card["title"])
        paras += card.get("text", "").split("\n")
        sh = self.text(s, "\n".join(paras), x + pad, y + pad, w - 2 * pad, 40, size=15, color="soft",
                       space_after=6, fit=True)
        tr = sh.TextFrame.TextRange
        i = 1
        if card.get("big"):
            p = tr.Paragraphs(i)
            p.Font.Name, p.Font.Size, p.Font.Bold = self.head_font, 36, -1
            p.Font.Color.RGB = self.color("accent")
            i += 1
        if card.get("title"):
            p = tr.Paragraphs(i)
            p.Font.Name, p.Font.Size, p.Font.Bold = self.head_font, 20, -1
            p.Font.Color.RGB = self.color(title_color)
        return sh

    def card_row(self, s, y, cards: list, gap=18, x=None, w=None, min_h=0) -> float:
        """A row of equal-width cards sharing the tallest card's height. Returns the bottom y."""
        x = self.M if x is None else x
        w = self.W - 2 * self.M if w is None else w
        n = len(cards)
        cw = (w - (n - 1) * gap) / n
        h_max = min_h
        for i, c in enumerate(cards):
            t = self.card_text(s, x + i * (cw + gap), y, cw, c, "accent" if i % 2 == 0 else "teal")
            h_max = max(h_max, t.Height + 32)
        for i in range(n):
            b = self.box(s, x + i * (cw + gap), y, cw, h_max, fill="card", line="line", name=f"Card {i + 1}")
            b.ZOrder(1)                                     # send behind its text
        return y + h_max

    def table(self, s, y, col_pct: list, header: list, rows: list, highlight=(), size=14, x=None, w=None):
        """Dark header row, hairline row rules, optional highlighted rows (1-based body rows)."""
        x = self.M if x is None else x
        w = self.W - 2 * self.M if w is None else w
        nr, nc = len(rows) + 1, len(header)
        sh = s.Shapes.AddTable(nr, nc, x, y, w, nr * 20)
        t = sh.Table
        try:
            t.ApplyStyle(NO_GRID_STYLE, False)
        except pythoncom.com_error:
            pass
        for c in range(1, nc + 1):
            t.Columns(c).Width = w * col_pct[c - 1] / 100
        for r in range(1, nr + 1):
            for c in range(1, nc + 1):
                cell = t.Cell(r, c)
                tf = cell.Shape.TextFrame
                tf.MarginLeft, tf.MarginRight, tf.MarginTop, tf.MarginBottom = 7, 7, 5, 5
                if r == 1:
                    self.set_text(tf.TextRange, header[c - 1], size, "onDark", bold=True)
                    cell.Shape.Fill.Visible = -1
                    cell.Shape.Fill.Solid()
                    cell.Shape.Fill.ForeColor.RGB = self.color("ink")
                else:
                    self.set_text(tf.TextRange, str(rows[r - 2][c - 1]), size, "ink")
                    if (r - 1) in highlight:
                        cell.Shape.Fill.Visible = -1
                        cell.Shape.Fill.Solid()
                        cell.Shape.Fill.ForeColor.RGB = self.color("hl")
                    else:
                        cell.Shape.Fill.Visible = 0
                bd = cell.Borders(3)                        # bottom rule
                bd.Visible = -1
                bd.ForeColor.RGB = self.color("line")
                bd.Weight = 0.75
            t.Rows(r).Height = 14
        sh.Name = "Table"
        return sh

    def rows(self, s, y, rows: list, label_w=190, gap=10) -> float:
        """Label column + text column rows separated by hairlines. Returns the bottom y."""
        m, w = self.M, self.W - 2 * self.M
        for row in rows:
            ln = s.Shapes.AddLine(m, y, m + w, y)
            ln.Line.ForeColor.RGB = self.color("line")
            ln.Line.Weight = 1
            y += gap
            k = self.text(s, row["k"], m, y, label_w, 24, size=20, bold=True, head=True, color="accent", fit=True)
            v = self.text(s, row["v"], m + label_w + 20, y + 2, w - label_w - 20, 24, size=15, color="ink", fit=True)
            y += max(k.Height, v.Height + 2) + gap
        return y

    def steps(self, s, y, steps: list, pitch=44) -> float:
        """Numbered steps with a filled circle per number. Returns the bottom y."""
        m = self.M
        for i, text in enumerate(steps, 1):
            c = self.box(s, m, y, 30, 30, fill="accent", kind=OVAL, name=f"Step {i}")
            self.set_text(c.TextFrame.TextRange, str(i), 15, "onDark", bold=True, head=True, align="center")
            c.TextFrame.MarginLeft = c.TextFrame.MarginRight = 0
            c.TextFrame.VerticalAnchor = 3
            self.text(s, text, m + 46, y + 5, self.W - 2 * m - 46, 22, size=16, color="ink")
            y += pitch
        return y

    def arrow(self, s, x, y, w=36, h=22):
        return self.box(s, x, y, w, h, fill="accent", kind=RIGHT_ARROW, name="Arrow")

    # --- output ------------------------------------------------------------------------------
    def save(self, path: str | Path, png_dir: str | Path | None = None) -> None:
        path = os.path.abspath(path)
        if os.path.exists(path):
            os.remove(path)
        self.pres.SaveAs(path, 24)                          # 24 = .pptx
        if png_dir:
            png_dir = Path(png_dir).resolve()
            png_dir.mkdir(parents=True, exist_ok=True)
            for s in self.pres.Slides:
                s.Export(str(png_dir / f"slide-{s.SlideIndex:02d}.png"), "PNG", 1280, 720)

    def close(self) -> None:
        try:
            if self.pres is not None:
                self.pres.Close()
        finally:
            if self.app is not None:
                self.app.Quit()
            self.pres = self.app = None
