#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
GeoPhoto Processor - modern desktop UI for photo_terrain.py
Scientific Field Photography Management
Built for Nkodia Hardy - Marien Ngouabi University (UMNG)

Double-click the launcher (Launch_GeoPhotoProcessor.bat) to open this app.

All processing logic lives in photo_terrain.py, which must sit in the same
folder. This file is only the user interface; it calls the engine's functions.
"""

from __future__ import annotations

import csv
import queue
import sys
import threading
import traceback
from datetime import datetime
from pathlib import Path
from types import SimpleNamespace

import tkinter as tk
from tkinter import filedialog, messagebox, font as tkfont

# --- load the processing engine -------------------------------------------- #
sys.path.insert(0, str(Path(__file__).resolve().parent))
try:
    import photo_terrain as engine
except Exception as exc:  # pragma: no cover
    _r = tk.Tk()
    _r.withdraw()
    messagebox.showerror(
        "GeoPhoto Processor",
        "Could not load photo_terrain.py:\n\n"
        + str(exc)
        + "\n\nBoth files must be in the same folder.",
    )
    sys.exit(1)

# --------------------------------------------------------------------------- #
#  Palette & metadata
# --------------------------------------------------------------------------- #
APP_TITLE = "GEO PHOTO PROCESSOR"
APP_SUBTITLE = "Scientific Field Photography Management"
AUTHOR = "Nkodia Hardy"
INSTITUTION = "Marien Ngouabi University — UMNG"
FOOTER = "© Nkodia Hardy | UMNG"

PAGE = "#eef1f6"       # soft light-gray background
CARD = "#ffffff"
SHADOW = "#d6dde7"
BORDER = "#e6eaf1"
HEADER = "#16294a"     # dark blue header
HEADER_SUB = "#b9c8e0"
INK = "#1f2733"
MUTED = "#6b7684"
FIELD = "#f4f6fa"      # input field fill
BLUE = "#2f6fed"
BLUE_D = "#2560d4"
ORANGE = "#ef8a2b"
ORANGE_D = "#d9761a"
GREEN = "#2fae66"
GREEN_D = "#268f54"
RED = "#d94b4b"

FONT = "Segoe UI"
EMOJI = "Segoe UI Emoji"
SYM = "Segoe UI Symbol"


# --------------------------------------------------------------------------- #
#  Small drawing helpers
# --------------------------------------------------------------------------- #
def round_points(x1, y1, x2, y2, r):
    """Point list for a smooth rounded rectangle (use with smooth=True)."""
    r = min(r, (x2 - x1) / 2, (y2 - y1) / 2)
    return [
        x1 + r, y1, x2 - r, y1, x2, y1, x2, y1 + r, x2, y2 - r, x2, y2,
        x2 - r, y2, x1 + r, y2, x1, y2, x1, y2 - r, x1, y1 + r, x1, y1,
    ]


def draw_round_rect(cv, x1, y1, x2, y2, r, **kw):
    return cv.create_polygon(round_points(x1, y1, x2, y2, r), smooth=True, **kw)


# --------------------------------------------------------------------------- #
#  Rounded, shadowed card
# --------------------------------------------------------------------------- #
class Card(tk.Frame):
    PAD = 18
    OFF = 6      # shadow offset
    RAD = 16

    def __init__(self, parent, title=None, icon=None):
        super().__init__(parent, bg=PAGE)
        self.cv = tk.Canvas(self, bg=PAGE, highlightthickness=0, bd=0)
        self.cv.pack(fill="both", expand=True)
        self.inner = tk.Frame(self.cv, bg=CARD)
        self._win = self.cv.create_window(self.PAD, self.PAD, anchor="nw",
                                          window=self.inner)
        if title:
            head = tk.Frame(self.inner, bg=CARD)
            head.pack(fill="x", pady=(0, 10))
            if icon:
                tk.Label(head, text=icon, bg=CARD, fg=BLUE,
                         font=(EMOJI, 12)).pack(side="left", padx=(0, 8))
            tk.Label(head, text=title, bg=CARD, fg=INK,
                     font=(FONT, 12, "bold")).pack(side="left")
        self.body = tk.Frame(self.inner, bg=CARD)
        self.body.pack(fill="both", expand=True)

        self._cw = self._ch = 0
        self.cv.bind("<Configure>", self._on_canvas)
        self.inner.bind("<Configure>", self._on_inner)

    def _redraw(self):
        w, h = self._cw, self._ch
        if w < 4 or h < 4:
            return
        self.cv.delete("bg")
        cw, ch = w - self.OFF, h - self.OFF
        draw_round_rect(self.cv, self.OFF, self.OFF, w, h, self.RAD,
                        fill=SHADOW, outline="", tags="bg")
        draw_round_rect(self.cv, 1, 1, cw, ch, self.RAD,
                        fill=CARD, outline=BORDER, width=1, tags="bg")
        self.cv.tag_lower("bg")

    def _on_canvas(self, e):
        neww = e.width
        if neww != self._cw:
            self._cw = neww
            self.cv.itemconfigure(self._win, width=neww - self.OFF - 2 * self.PAD)
            self._redraw()

    def _on_inner(self, e):
        newh = e.height + 2 * self.PAD + self.OFF
        if newh != self._ch:
            self._ch = newh
            self.cv.configure(height=newh)
            self._redraw()


# --------------------------------------------------------------------------- #
#  Flat rounded button (canvas based)
# --------------------------------------------------------------------------- #
class FlatButton(tk.Canvas):
    def __init__(self, parent, text, command, bg=BLUE, hover=BLUE_D, fg="white",
                 width=140, height=38, radius=10, font=(FONT, 10, "bold"),
                 icon="", bg_page=CARD):
        super().__init__(parent, width=width, height=height, bg=bg_page,
                         highlightthickness=0, bd=0)
        self._cmd = command
        self._bg, self._hover, self._fg = bg, hover, fg
        self._radius, self._font, self._icon, self._text = radius, font, icon, text
        self._enabled = True
        self.bind("<Configure>", lambda e: self._draw(self._bg))
        self.bind("<Enter>", lambda e: self._enabled and self._draw(self._hover))
        self.bind("<Leave>", lambda e: self._enabled and self._draw(self._bg))
        self.bind("<Button-1>", self._click)

    def _draw(self, color):
        self.delete("all")
        w = int(self["width"]) if not self.winfo_width() else self.winfo_width()
        h = int(self["height"]) if not self.winfo_height() else self.winfo_height()
        draw_round_rect(self, 1, 1, w - 1, h - 1, self._radius,
                        fill=color if self._enabled else "#b9c2d0", outline="")
        label = (self._icon + "  " if self._icon else "") + self._text
        self.create_text(w // 2, h // 2, text=label, fill=self._fg,
                         font=self._font)

    def _click(self, _):
        if self._enabled and self._cmd:
            self._cmd()

    def set_text(self, text, icon=None):
        self._text = text
        if icon is not None:
            self._icon = icon
        self._draw(self._bg)

    def set_enabled(self, on: bool):
        self._enabled = on
        self._draw(self._bg)


# --------------------------------------------------------------------------- #
#  Custom check row
# --------------------------------------------------------------------------- #
class CheckRow(tk.Frame):
    def __init__(self, parent, text, var: tk.BooleanVar, accent=BLUE):
        super().__init__(parent, bg=CARD, cursor="hand2")
        self.var, self.accent = var, accent
        self.box = tk.Canvas(self, width=20, height=20, bg=CARD,
                             highlightthickness=0, bd=0)
        self.box.pack(side="left")
        self.lbl = tk.Label(self, text=text, bg=CARD, fg=INK, font=(FONT, 10))
        self.lbl.pack(side="left", padx=(8, 0))
        for w in (self, self.box, self.lbl):
            w.bind("<Button-1>", self._toggle)
        var.trace_add("write", lambda *_: self._draw())
        self._draw()

    def _draw(self):
        self.box.delete("all")
        on = self.var.get()
        draw_round_rect(self.box, 2, 2, 18, 18, 5,
                        fill=self.accent if on else CARD,
                        outline=self.accent if on else "#c3ccd8", width=2)
        if on:
            self.box.create_text(10, 10, text="✓", fill="white",
                                 font=(SYM, 11, "bold"))

    def _toggle(self, _):
        self.var.set(not self.var.get())


# --------------------------------------------------------------------------- #
#  2x2 position selector with corner thumbnails
# --------------------------------------------------------------------------- #
class PositionGrid(tk.Frame):
    CELLS = [("top-left", 0, 0), ("top-right", 0, 1),
             ("bottom-left", 1, 0), ("bottom-right", 1, 1)]

    def __init__(self, parent, var: tk.StringVar):
        super().__init__(parent, bg=CARD)
        self.var = var
        self.canvases = {}
        for value, r, c in self.CELLS:
            cv = tk.Canvas(self, width=58, height=42, bg=CARD,
                           highlightthickness=0, bd=0, cursor="hand2")
            cv.grid(row=r, column=c, padx=4, pady=4)
            cv.bind("<Button-1>", lambda e, v=value: self.var.set(v))
            self.canvases[value] = cv
        var.trace_add("write", lambda *_: self._draw())
        self._draw()

    def _draw(self):
        sel = self.var.get()
        for value, cv in self.canvases.items():
            cv.delete("all")
            on = value == sel
            draw_round_rect(cv, 2, 2, 56, 40, 8,
                            fill="#eaf1ff" if on else "#f6f8fb",
                            outline=BLUE if on else "#d7deea",
                            width=2 if on else 1)
            # mini photo frame
            draw_round_rect(cv, 12, 10, 46, 32, 4, fill="white",
                            outline="#c3ccd8", width=1)
            # marker dot in the matching corner
            mx = 18 if value.endswith("left") else 40
            my = 15 if value.startswith("top") else 27
            col = BLUE if on else "#aab4c4"
            cv.create_oval(mx - 3, my - 3, mx + 3, my + 3, fill=col, outline="")


# --------------------------------------------------------------------------- #
#  Horizontal slider (canvas based, drag the knob)
# --------------------------------------------------------------------------- #
class Slider(tk.Canvas):
    PAD = 12
    H = 30

    def __init__(self, parent, var: tk.DoubleVar, lo, hi, on_change=None):
        super().__init__(parent, height=self.H, bg=CARD,
                         highlightthickness=0, bd=0, cursor="hand2")
        self.var, self.lo, self.hi, self.on_change = var, lo, hi, on_change
        self.bind("<Configure>", lambda e: self._draw())
        self.bind("<Button-1>", self._set_from_x)
        self.bind("<B1-Motion>", self._set_from_x)
        var.trace_add("write", lambda *_: self._draw())

    def _draw(self):
        self.delete("all")
        w = self.winfo_width() or 300
        cy = self.H // 2
        x0, x1 = self.PAD, w - self.PAD
        frac = (float(self.var.get()) - self.lo) / (self.hi - self.lo)
        frac = max(0.0, min(1.0, frac))
        kx = x0 + frac * (x1 - x0)
        # track, filled part, knob
        draw_round_rect(self, x0, cy - 3, x1, cy + 3, 3, fill="#dbe2ec", outline="")
        if kx > x0:
            draw_round_rect(self, x0, cy - 3, kx, cy + 3, 3, fill=BLUE, outline="")
        self.create_oval(kx - 9, cy - 9, kx + 9, cy + 9, fill="white",
                         outline=BLUE, width=2)

    def _set_from_x(self, e):
        w = self.winfo_width() or 300
        x0, x1 = self.PAD, w - self.PAD
        frac = (e.x - x0) / max(1, (x1 - x0))
        frac = max(0.0, min(1.0, frac))
        self.var.set(round(self.lo + frac * (self.hi - self.lo), 4))
        if self.on_change:
            self.on_change()


# --------------------------------------------------------------------------- #
#  Rounded progress bar with alphanumeric feedback
# --------------------------------------------------------------------------- #
class ProgressBar(tk.Canvas):
    def __init__(self, parent, height=30, bg_page=PAGE):
        super().__init__(parent, height=height, bg=bg_page,
                         highlightthickness=0, bd=0)
        self._h = height
        self._value = 0
        self._max = 100
        self._text = ""
        self.bind("<Configure>", lambda e: self._draw())

    def _draw(self):
        self.delete("all")
        w = self.winfo_width() or 400
        h = self._h
        r = h // 2
        draw_round_rect(self, 1, 3, w - 1, h - 3, r, fill="#dbe2ec", outline="")
        frac = (self._value / self._max) if self._max else 0
        frac = max(0.0, min(1.0, frac))
        if frac > 0:
            fw = max(h, int((w - 2) * frac))
            draw_round_rect(self, 1, 3, fw, h - 3, r, fill=BLUE, outline="")
        if self._text:
            self.create_text(w // 2, h // 2, text=self._text, fill=INK,
                             font=(FONT, 9, "bold"))

    def set(self, value, maximum, text):
        self._value, self._max, self._text = value, maximum, text
        self._draw()


# --------------------------------------------------------------------------- #
#  Application
# --------------------------------------------------------------------------- #
class Application(tk.Tk):
    SPIN = "⠋⠙⠹⠸⠼⠴⠦⠧⠇⠏"

    def __init__(self):
        super().__init__()
        self.title(f"{APP_TITLE}  v{engine.APP_VERSION}")
        self.configure(bg=PAGE)
        self.geometry("760x900")
        self.minsize(720, 680)

        self.messages: queue.Queue = queue.Queue()
        self.running = False
        self._spin_i = 0

        self._make_vars()
        self._build()
        self.after(80, self._pump)

    # ------------------------------------------------------------------ #
    def _make_vars(self):
        self.v_folder = tk.StringVar()
        self.v_zone = tk.StringVar(value=engine.PREFIXE_DEFAUT)
        self.v_locality = tk.StringVar()
        self.v_copyright = tk.StringVar(value=engine.COPYRIGHT_DEFAUT)
        self.v_quality = tk.IntVar(value=85)
        self.v_size = tk.IntVar(value=2000)
        self.v_position = tk.StringVar(value="bottom-right")
        self.v_wm_size = tk.DoubleVar(value=0.015)   # watermark text size (fraction of width)
        self.v_reduce = tk.BooleanVar(value=True)
        self.v_watermark = tk.BooleanVar(value=True)
        self.v_csv = tk.BooleanVar(value=True)
        self.v_recursive = tk.BooleanVar(value=False)
        self.v_dry = tk.BooleanVar(value=False)

    # ------------------------------------------------------------------ #
    #  Layout
    # ------------------------------------------------------------------ #
    def _build(self):
        self._build_header()

        # scrollable body
        outer = tk.Frame(self, bg=PAGE)
        outer.pack(fill="both", expand=True)
        self.scroll = tk.Canvas(outer, bg=PAGE, highlightthickness=0, bd=0)
        vbar = tk.Scrollbar(outer, orient="vertical", command=self.scroll.yview)
        self.scroll.configure(yscrollcommand=vbar.set)
        vbar.pack(side="right", fill="y")
        self.scroll.pack(side="left", fill="both", expand=True)
        self.page = tk.Frame(self.scroll, bg=PAGE)
        self._page_win = self.scroll.create_window((0, 0), window=self.page,
                                                   anchor="nw")
        self.page.bind("<Configure>", lambda e: self.scroll.configure(
            scrollregion=self.scroll.bbox("all")))
        self.scroll.bind("<Configure>", lambda e: self.scroll.itemconfigure(
            self._page_win, width=e.width))
        self.bind_all("<MouseWheel>",
                      lambda e: self.scroll.yview_scroll(int(-e.delta / 120), "units"))

        wrap = tk.Frame(self.page, bg=PAGE)
        wrap.pack(fill="both", expand=True, padx=18, pady=(14, 4))

        self._build_folder_card(wrap)
        self._build_identity_card(wrap)
        self._build_image_card(wrap)
        self._build_options_card(wrap)
        self._build_cta(wrap)
        self._build_log(wrap)

        self._build_footer()
        self._update_preview()

    def _build_header(self):
        head = tk.Frame(self, bg=HEADER, height=98)
        head.pack(fill="x")
        head.pack_propagate(False)
        row = tk.Frame(head, bg=HEADER)
        row.pack(expand=True)

        logo = tk.Canvas(row, width=58, height=58, bg=HEADER,
                         highlightthickness=0, bd=0)
        logo.pack(side="left", padx=(0, 14))
        self._draw_globe(logo)

        txt = tk.Frame(row, bg=HEADER)
        txt.pack(side="left")
        tk.Label(txt, text=APP_TITLE, bg=HEADER, fg="white",
                 font=(FONT, 19, "bold")).pack(anchor="w")
        tk.Label(txt, text=APP_SUBTITLE, bg=HEADER, fg=HEADER_SUB,
                 font=(FONT, 9, "italic")).pack(anchor="w")
        tk.Label(txt, text=f"{AUTHOR}  ·  {INSTITUTION}", bg=HEADER,
                 fg=HEADER_SUB, font=(FONT, 9)).pack(anchor="w")

    def _draw_globe(self, cv):
        cx, cy, r = 29, 29, 24
        cv.create_oval(cx - r, cy - r, cx + r, cy + r, outline="white", width=2)
        cv.create_oval(cx - r // 2, cy - r, cx + r // 2, cy + r, outline="white", width=2)
        cv.create_line(cx - r, cy, cx + r, cy, fill="white", width=2)
        cv.create_line(cx, cy - r, cx, cy + r, fill="white", width=2)
        cv.create_arc(cx - r, cy - r + 8, cx + r, cy + r - 8, start=0, extent=180,
                      style="arc", outline="white", width=1)
        cv.create_arc(cx - r, cy - r + 8, cx + r, cy + r - 8, start=180, extent=180,
                      style="arc", outline="white", width=1)

    # ---- folder card ---- #
    def _build_folder_card(self, parent):
        card = Card(parent, "Photo folder", "📁")
        card.pack(fill="x", pady=(0, 12))
        b = card.body

        bar = tk.Frame(b, bg=FIELD, highlightthickness=1,
                       highlightbackground="#d7deea")
        bar.pack(fill="x")
        tk.Label(bar, text="📁", bg=FIELD, font=(EMOJI, 11)).pack(
            side="left", padx=(10, 4), pady=6)
        tk.Entry(bar, textvariable=self.v_folder, bd=0, bg=FIELD, fg=INK,
                 font=(FONT, 10), relief="flat").pack(
            side="left", fill="x", expand=True, ipady=4)
        FlatButton(bar, "Select...", self._choose_folder, icon="",
                   width=110, height=32, bg_page=FIELD).pack(
            side="right", padx=6, pady=4)

        self.lbl_count = tk.Label(b, text="No folder selected.", bg=CARD,
                                  fg=MUTED, font=(FONT, 9))
        self.lbl_count.pack(anchor="w", pady=(8, 0))

    # ---- identity card ---- #
    def _build_identity_card(self, parent):
        card = Card(parent, "Identification", "🏷")
        card.pack(fill="x", pady=(0, 12))
        b = card.body

        grid = tk.Frame(b, bg=CARD)
        grid.pack(fill="x")
        grid.columnconfigure(1, weight=1)
        grid.columnconfigure(3, weight=1)

        tk.Label(grid, text="Zone code", bg=CARD, fg=MUTED,
                 font=(FONT, 9)).grid(row=0, column=0, sticky="w", padx=(0, 6))
        self._field(grid, self.v_zone, width=10).grid(row=0, column=1, sticky="w")
        tk.Label(grid, text="Locality", bg=CARD, fg=MUTED,
                 font=(FONT, 9)).grid(row=0, column=2, sticky="w", padx=(18, 6))
        self._field(grid, self.v_locality).grid(row=0, column=3, sticky="ew")

        tk.Label(grid, text="Copyright", bg=CARD, fg=MUTED,
                 font=(FONT, 9)).grid(row=1, column=0, sticky="w",
                                      padx=(0, 6), pady=(10, 0))
        self._field(grid, self.v_copyright).grid(
            row=1, column=1, columnspan=3, sticky="ew", pady=(10, 0))

        # live tag pills
        tk.Label(b, text="Tags", bg=CARD, fg=MUTED,
                 font=(FONT, 9)).pack(anchor="w", pady=(12, 2))
        self.cv_tags = tk.Canvas(b, height=32, bg=CARD, highlightthickness=0, bd=0)
        self.cv_tags.pack(fill="x")

        # before / after preview
        tk.Label(b, text="Rename preview", bg=CARD, fg=MUTED,
                 font=(FONT, 9)).pack(anchor="w", pady=(10, 2))
        self.cv_preview = tk.Canvas(b, height=34, bg=CARD,
                                    highlightthickness=0, bd=0)
        self.cv_preview.pack(fill="x")

        for v in (self.v_zone, self.v_locality):
            v.trace_add("write", lambda *_: self._update_preview())
        self.cv_tags.bind("<Configure>", lambda e: self._update_preview())
        self.cv_preview.bind("<Configure>", lambda e: self._update_preview())

    def _field(self, parent, var, width=None):
        f = tk.Frame(parent, bg=FIELD, highlightthickness=1,
                     highlightbackground="#d7deea")
        e = tk.Entry(f, textvariable=var, bd=0, bg=FIELD, fg=INK,
                     font=(FONT, 10), relief="flat",
                     width=width if width else 0)
        e.pack(fill="x", padx=8, ipady=4)
        return f

    def _pill(self, cv, x, y, text, fill, fg="white", icon="", pad=11):
        f = tkfont.Font(family=FONT, size=9, weight="bold")
        label = (icon + " " if icon else "") + text
        tw = f.measure(label)
        h = 22
        draw_round_rect(cv, x, y, x + tw + 2 * pad, y + h, h // 2,
                        fill=fill, outline="")
        cv.create_text(x + pad, y + h // 2, text=label, anchor="w",
                       fill=fg, font=(FONT, 9, "bold"))
        return x + tw + 2 * pad

    def _update_preview(self):
        zone = engine.sans_accents(self.v_zone.get()) or engine.PREFIXE_DEFAUT
        loc = engine.sans_accents(self.v_locality.get()) or "Locality"

        cv = self.cv_tags
        cv.delete("all")
        x = self._pill(cv, 2, 5, zone, BLUE, icon="🧭")
        self._pill(cv, x + 8, 5, loc, ORANGE, icon="📍")

        cv = self.cv_preview
        cv.delete("all")
        x = self._pill(cv, 2, 6, "DSC_0042.JPG", GREEN, icon="📄")
        cv.create_text(x + 16, 17, text="→", fill=MUTED, font=(FONT, 13, "bold"))
        self._pill(cv, x + 32, 6, f"{zone}_{loc}_0042.jpg", ORANGE, icon="🖼")

    # ---- image settings card ---- #
    def _build_image_card(self, parent):
        card = Card(parent, "Image settings", "🎛")
        card.pack(fill="x", pady=(0, 12))
        b = card.body

        r1 = tk.Frame(b, bg=CARD)
        r1.pack(fill="x")
        tk.Label(r1, text="JPEG quality", bg=CARD, fg=MUTED,
                 font=(FONT, 9)).pack(side="left")
        tk.Spinbox(r1, from_=40, to=95, textvariable=self.v_quality, width=5,
                   font=(FONT, 10), relief="flat", bg=FIELD,
                   buttonbackground=FIELD).pack(side="left", padx=(6, 2))
        tk.Label(r1, text="%", bg=CARD, fg=MUTED, font=(FONT, 9)).pack(side="left")
        tk.Label(r1, text="Max side", bg=CARD, fg=MUTED,
                 font=(FONT, 9)).pack(side="left", padx=(22, 0))
        tk.Spinbox(r1, from_=0, to=8000, increment=200, textvariable=self.v_size,
                   width=7, font=(FONT, 10), relief="flat", bg=FIELD,
                   buttonbackground=FIELD).pack(side="left", padx=(6, 2))
        tk.Label(r1, text="px  (0 = original size)", bg=CARD, fg=MUTED,
                 font=(FONT, 9)).pack(side="left")

        head = tk.Frame(b, bg=CARD)
        head.pack(fill="x", pady=(14, 2))
        tk.Label(head, text="Watermark text size", bg=CARD, fg=MUTED,
                 font=(FONT, 9)).pack(side="left")
        self.lbl_wm = tk.Label(head, text="", bg=CARD, fg=BLUE, font=(FONT, 9, "bold"))
        self.lbl_wm.pack(side="right")
        Slider(b, self.v_wm_size, 0.008, 0.050).pack(fill="x")

        tk.Label(b, text="Copyright position", bg=CARD, fg=MUTED,
                 font=(FONT, 9)).pack(anchor="w", pady=(12, 4))
        PositionGrid(b, self.v_position).pack(anchor="w")

        tk.Label(b, text="Live preview", bg=CARD, fg=MUTED,
                 font=(FONT, 9)).pack(anchor="w", pady=(12, 4))
        self.cv_wm_preview = tk.Canvas(b, height=150, bg=CARD,
                                       highlightthickness=0, bd=0)
        self.cv_wm_preview.pack(fill="x")
        self.cv_wm_preview.bind("<Configure>", lambda e: self._draw_wm_preview())
        for v in (self.v_wm_size, self.v_position, self.v_copyright):
            v.trace_add("write", lambda *_: self._draw_wm_preview())
        self._draw_wm_preview()

    def _draw_wm_preview(self):
        """Mock photo showing the watermark at the current size and corner."""
        cv = getattr(self, "cv_wm_preview", None)
        if cv is None:
            return
        ratio = float(self.v_wm_size.get())
        if hasattr(self, "lbl_wm"):
            self.lbl_wm.config(text=f"{ratio*100:.1f}% of width")

        cv.delete("all")
        W = cv.winfo_width() or 600
        H = 150
        # photo frame (landscape) centered in the canvas
        pw = min(W - 4, int(H * 1.5))
        px0 = (W - pw) // 2
        py0, py1, px1 = 4, H - 4, (W - pw) // 2 + pw
        draw_round_rect(cv, px0, py0, px1, py1, 8, fill="#8a99a8", outline="#6f7f8f")
        # a simple "horizon" to suggest an outcrop/landscape
        cv.create_rectangle(px0, (py0 + py1) // 2, px1, py1, fill="#9c8f79", outline="")

        text = self.v_copyright.get() or engine.COPYRIGHT_DEFAUT
        fpx = max(6, int(ratio * pw))              # same rule as the engine
        f = tkfont.Font(family=FONT, size=-fpx, weight="bold")
        tw = f.measure(text)
        th = f.metrics("linespace")
        pos = self.v_position.get()
        pad = max(3, int(fpx * 0.30))
        margin = max(4, int(pw * 0.012))
        if pos.endswith("right"):
            tx = px1 - tw - margin - pad
        elif pos.endswith("center"):
            tx = px0 + (pw - tw) // 2
        else:
            tx = px0 + margin + pad
        ty = py0 + margin + pad if pos.startswith("top") else py1 - th - margin - pad
        # translucent-looking band + shadow + white text (as the engine draws it)
        draw_round_rect(cv, tx - pad, ty - pad, tx + tw + pad, ty + th + pad,
                        max(2, pad // 2), fill="#2b2b2b", outline="")
        cv.create_text(tx + 1, ty + 1, text=text, anchor="nw", fill="#111111", font=f)
        cv.create_text(tx, ty, text=text, anchor="nw", fill="white", font=f)

    # ---- options card ---- #
    def _build_options_card(self, parent):
        card = Card(parent, "Options", "⚙")
        card.pack(fill="x", pady=(0, 12))
        b = card.body

        grid = tk.Frame(b, bg=CARD)
        grid.pack(fill="x")
        grid.columnconfigure(0, weight=1)
        grid.columnconfigure(1, weight=1)
        CheckRow(grid, "Reduce copy file size", self.v_reduce).grid(
            row=0, column=0, sticky="w", pady=3)
        CheckRow(grid, "Burn copyright on image", self.v_watermark).grid(
            row=1, column=0, sticky="w", pady=3)
        CheckRow(grid, "Create CSV inventory", self.v_csv).grid(
            row=0, column=1, sticky="w", pady=3, padx=(20, 0))
        CheckRow(grid, "Include sub-folders", self.v_recursive).grid(
            row=1, column=1, sticky="w", pady=3, padx=(20, 0))
        CheckRow(grid, "Simulation (writes no file)", self.v_dry,
                 accent=ORANGE).grid(row=2, column=0, columnspan=2,
                                     sticky="w", pady=3)

        safe = tk.Frame(b, bg=CARD)
        safe.pack(fill="x", pady=(12, 0))
        tk.Label(safe, text="✓", bg=CARD, fg=GREEN,
                 font=(SYM, 12, "bold")).pack(side="left")
        tk.Label(safe, text="Originals are always kept intact", bg=CARD, fg=GREEN_D,
                 font=(FONT, 9, "bold")).pack(side="left", padx=(6, 0))

    # ---- CTA + progress ---- #
    def _build_cta(self, parent):
        holder = tk.Frame(parent, bg=PAGE)
        holder.pack(fill="x", pady=(2, 6))
        self.btn = FlatButton(holder, "START PROCESSING", self._start,
                              bg=GREEN, hover=GREEN_D, icon="▶",
                              height=48, radius=12, font=(FONT, 12, "bold"),
                              bg_page=PAGE)
        self.btn.pack(fill="x")
        self.progress = ProgressBar(holder, height=30, bg_page=PAGE)
        self.progress.pack(fill="x", pady=(8, 0))

    # ---- log ---- #
    def _build_log(self, parent):
        card = Card(parent, "Log", "📝")
        card.pack(fill="both", expand=True, pady=(6, 4))
        b = card.body
        frame = tk.Frame(b, bg="#12161d")
        frame.pack(fill="both", expand=True)
        self.log = tk.Text(frame, height=9, wrap="none", bg="#12161d",
                           fg="#d4d9e0", insertbackground="#d4d9e0",
                           font=("Consolas", 9), relief="flat", bd=0,
                           padx=10, pady=8, state="disabled")
        sb = tk.Scrollbar(frame, command=self.log.yview)
        self.log.configure(yscrollcommand=sb.set)
        sb.pack(side="right", fill="y")
        self.log.pack(fill="both", expand=True)

    def _build_footer(self):
        foot = tk.Frame(self, bg=HEADER)
        foot.pack(fill="x")
        tk.Label(foot, text=FOOTER, bg=HEADER, fg=HEADER_SUB,
                 font=(FONT, 9)).pack(pady=6)

    # ------------------------------------------------------------------ #
    #  Interactions
    # ------------------------------------------------------------------ #
    def _choose_folder(self):
        path = filedialog.askdirectory(title="Choose the photo folder")
        if path:
            self.v_folder.set(path)
            self._count()

    def _count(self):
        folder = Path(self.v_folder.get())
        if not folder.is_dir():
            self.lbl_count.config(text="Folder not found.", fg=RED)
            return
        photos = engine.lister_photos(folder, self.v_recursive.get(), Path("///none"))
        size = sum(p.stat().st_size for p in photos)
        self.lbl_count.config(
            text=f"{len(photos)} photo(s) detected  —  {self._fsize(size)}",
            fg=GREEN_D if photos else RED)

    @staticmethod
    def _fsize(b):
        return f"{b/1e9:.2f} GB" if b >= 1e9 else f"{b/1e6:.0f} MB"

    def _log(self, text):
        self.log.config(state="normal")
        self.log.insert("end", text + "\n")
        self.log.see("end")
        self.log.config(state="disabled")

    # ------------------------------------------------------------------ #
    #  Queue pump (Tk is not thread-safe)
    # ------------------------------------------------------------------ #
    def _pump(self):
        try:
            while True:
                kind, payload = self.messages.get_nowait()
                if kind == "log":
                    self._log(payload)
                elif kind == "progress":
                    done, total = payload
                    pct = int(100 * done / total) if total else 0
                    self.progress.set(done, total,
                                      f"{pct}%  ({done}/{total} files processed)")
                elif kind == "done":
                    self._finish(True, payload)
                elif kind == "error":
                    self._finish(False, payload)
        except queue.Empty:
            pass
        if self.running:
            self._spin_i = (self._spin_i + 1) % len(self.SPIN)
            self.btn.set_text("PROCESSING…", icon=self.SPIN[self._spin_i])
        self.after(90, self._pump)

    def _finish(self, ok, message):
        self.running = False
        self.btn.set_enabled(True)
        self.btn.set_text("START PROCESSING", icon="▶")
        (messagebox.showinfo if ok else messagebox.showerror)(
            "GeoPhoto Processor", message)

    # ------------------------------------------------------------------ #
    #  Start / worker
    # ------------------------------------------------------------------ #
    def _start(self):
        if self.running:
            return
        folder = Path(self.v_folder.get().strip())
        if not folder.is_dir():
            messagebox.showwarning("GeoPhoto Processor",
                                   "Please select the folder that holds your photos.")
            return
        locality = engine.sans_accents(self.v_locality.get())
        if not locality:
            messagebox.showwarning("GeoPhoto Processor",
                                   "The locality name is required.")
            return

        args = SimpleNamespace(
            locality=locality,
            prefix=engine.sans_accents(self.v_zone.get()) or engine.PREFIXE_DEFAUT,
            copyright=self.v_copyright.get() or engine.COPYRIGHT_DEFAUT,
            artist=engine.ARTIST_EXIF,
            quality=max(1, min(95, self.v_quality.get())),
            max_size=self.v_size.get() if self.v_reduce.get() else 0,
            position=self.v_position.get(),
            font_ratio=self.v_wm_size.get(),
            opacity=200,
            no_watermark=not self.v_watermark.get(),
        )

        self.log.config(state="normal")
        self.log.delete("1.0", "end")
        self.log.config(state="disabled")
        self.progress.set(0, 100, "")
        self.running = True
        self.btn.set_enabled(False)

        threading.Thread(
            target=self._worker,
            args=(folder, args, self.v_recursive.get(), self.v_csv.get(),
                  self.v_dry.get()),
            daemon=True,
        ).start()

    def _worker(self, folder, args, recursive, make_csv, dry):
        try:
            out = folder / f"{engine.PREFIXE_SORTIE}{args.locality}"
            photos = engine.lister_photos(folder, recursive, out)
            if not photos:
                self.messages.put(("error", "No photo found in this folder."))
                return

            self.messages.put(("log", f"Source    : {folder}"))
            self.messages.put(("log", f"Output    : {out}"))
            self.messages.put(("log", f"Copyright : {args.copyright}"))
            self.messages.put(("log", f"Photos    : {len(photos)}"))
            if dry:
                self.messages.put(("log", ">>> SIMULATION: no file will be written."))
            self.messages.put(("log", "-" * 60))

            taken: set[str] = set()
            rows: list[dict] = []
            ok = skipped = errors = dups = 0
            av_total = ap_total = 0

            for i, src in enumerate(photos, 1):
                number = engine.numero_photo(src.stem)
                base = f"{args.prefix}_{args.locality}_{number}"
                name, n, dup = base + ".jpg", 2, False
                while name.lower() in taken:
                    name = f"{base}-{n}.jpg"
                    n += 1
                    dup = True
                taken.add(name.lower())
                if dup:
                    dups += 1
                    self.messages.put(("log", f"  [!] Duplicate number: {src.name} "
                                              f"becomes {name} (nothing overwritten)."))

                dst = out / name
                tag = f"[{i}/{len(photos)}] {src.name} -> {name}"

                if dry:
                    self.messages.put(("log", tag))
                    ok += 1
                elif dst.exists():
                    self.messages.put(("log", tag + "  (already exists, skipped)"))
                    skipped += 1
                else:
                    try:
                        av, ap = engine.traiter(src, dst, args)
                        av_total += av
                        ap_total += ap
                        gain = 100 * (1 - ap / av) if av else 0
                        self.messages.put(
                            ("log", f"{tag}  {av/1e6:.1f} MB -> {ap/1e6:.1f} MB "
                                    f"({-gain:+.0f} %)"))
                        lat, lon = engine.lire_gps(src)
                        rows.append({
                            "new_name": name,
                            "original_name": src.name,
                            "original_path": str(src),
                            "locality": args.locality,
                            "number": number,
                            "latitude": "" if lat is None else lat,
                            "longitude": "" if lon is None else lon,
                            "original_size_MB": round(av / 1e6, 2),
                            "output_size_MB": round(ap / 1e6, 2),
                        })
                        ok += 1
                    except Exception as e:
                        self.messages.put(("log", f"{tag}  [FAILED] {e}"))
                        errors += 1

                self.messages.put(("progress", (i, len(photos))))

            self.messages.put(("log", "-" * 60))
            summary = (f"Processed: {ok}   Skipped: {skipped}   "
                       f"Renamed duplicates: {dups}   Errors: {errors}")
            self.messages.put(("log", summary))
            if av_total:
                gain = 100 * (ap_total / av_total - 1)
                size_line = (f"Size     : {self._fsize(av_total)} -> "
                             f"{self._fsize(ap_total)}  ({gain:+.0f} %)")
                self.messages.put(("log", size_line))
                summary += "\n" + size_line

            if make_csv and rows:
                stamp = datetime.now().strftime("%Y%m%d_%H%M%S")
                csv_path = out / f"inventory_{args.locality}_{stamp}.csv"
                with open(csv_path, "w", newline="", encoding="utf-8-sig") as f:
                    w = csv.DictWriter(f, fieldnames=list(rows[0].keys()), delimiter=";")
                    w.writeheader()
                    w.writerows(rows)
                self.messages.put(("log", f"Inventory : {csv_path}"))

            self.messages.put(("done", summary + f"\n\nOutput folder:\n{out}"))

        except Exception:
            self.messages.put(("error", "Unexpected error:\n\n" + traceback.format_exc()))


if __name__ == "__main__":
    Application().mainloop()
