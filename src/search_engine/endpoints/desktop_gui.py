from __future__ import annotations

import sys
import tkinter as tk
from tkinter import font as tkfont
from tkinter import ttk
from typing import Any, Callable

from search_engine.datas.dtos.search_dtos import (
    AutocompleteSuggestionDTO,
    CorpusStatsDTO,
    DocumentDetailDTO,
    RankingMode,
    SearchHitDTO,
    SearchRequest,
    SearchResponseDTO,
    StandardVerificationReportDTO,
)
from search_engine.infrastructure.middleware.dependency_injection import (
    ApplicationContainer,
)
from search_engine.services.system_events.events import (
    AutocompleteQuery,
    GetCorpusStatsQuery,
    GetDocumentDetailQuery,
    RunStandardSuiteQuery,
    UnifiedSearchQuery,
)

# ---------------------------------------------------------------------------
# Color Palette — Editorial Paper & Slate with Deep Indigo → Ocean Teal Brand
# ---------------------------------------------------------------------------
BG_APP = "#F4F6F9"
BG_SEARCH_BAND = "#ECF2F8"
BG_SURFACE = "#FFFFFF"
BG_SUBTLE = "#F8FAFC"
BG_TINT_STRIP = "#F3F7FC"
BG_SEGMENT = "#EBEEF2"
BG_HOVER = "#F1F5F9"
BG_SELECTED = "#EFF6FF"
BG_WARNING = "#FFFBEB"
BG_PASS = "#F0FDF4"
BG_FAIL = "#FEF2F2"

BORDER_LIGHT = "#E2E8F0"
BORDER_BAND = "#DAE4F0"
BORDER_INPUT = "#C7D4E4"
BORDER_HOVER = "#94A3B8"
BORDER_WARNING = "#F3D19C"
BORDER_PASS = "#BBF7D0"
BORDER_FAIL = "#FECACA"

# Brand Accent System (Sapphire Indigo + Ocean Teal + Warm Amber)
BRAND_NAVY = "#0F1E46"
BRAND_INDIGO = "#1E40AF"
BRAND_TEAL_DARK = "#0F6B75"
BRAND_TEAL_TRACK = "#0A5058"
BRAND_TEAL_BORDER = "#1F838E"
BRAND_TEAL_HOVER = "#177E89"

ACCENT = "#2563EB"
ACCENT_HOVER = "#1D4ED8"
ACCENT_SOFT = "#DBEAFE"
ACCENT_TEXT = "#1E40AF"

TEAL = "#0D9488"
TEAL_HOVER = "#0F766E"
TEAL_SOFT = "#F0FDFA"
TEAL_BORDER = "#B2EFE4"
TEAL_TEXT = "#0F766E"

AMBER = "#D97706"
AMBER_SOFT = "#FEF3C7"

HEADER_GRADIENT_STOPS: tuple[tuple[float, str], ...] = (
    (0.0, BRAND_NAVY),
    (0.48, "#1D4ED8"),
    (1.0, BRAND_TEAL_DARK),
)
STRIPE_GRADIENT_STOPS: tuple[tuple[float, str], ...] = (
    (0.0, "#2563EB"),
    (0.58, "#0D9488"),
    (1.0, "#F59E0B"),
)
BUTTON_GRADIENT_REST: tuple[tuple[float, str], ...] = (
    (0.0, "#2563EB"),
    (1.0, "#0D9488"),
)
BUTTON_GRADIENT_HOVER: tuple[tuple[float, str], ...] = (
    (0.0, "#1D4ED8"),
    (1.0, "#0F766E"),
)
ACCENT_GRADIENT_STOPS: tuple[tuple[float, str], ...] = (
    (0.0, "#2563EB"),
    (1.0, "#0D9488"),
)

INK_PRIMARY = "#0F172A"
INK_BODY = "#334155"
INK_SECONDARY = "#475569"
INK_MUTED = "#64748B"
INK_PLACEHOLDER = "#94A3B8"
INK_ON_ACCENT = "#FFFFFF"
INK_HEADER_MUTED = "#CBE6EA"
INK_HEADER_LIGHT = "#ECFAFC"
INK_WARNING = "#92400E"
INK_PASS = "#15803D"
INK_FAIL = "#B91C1C"

HIGHLIGHT_BG = "#FEF08A"
HIGHLIGHT_FG = "#0F172A"

RANKING_LABELS: dict[RankingMode, str] = {
    RankingMode.TF_IDF: "TF-IDF",
    RankingMode.BM25: "BM25",
    RankingMode.HYBRID: "Hybrid",
}

RANKING_DESCRIPTIONS: dict[RankingMode, str] = {
    RankingMode.TF_IDF: "Normalized TF-IDF (Standard)",
    RankingMode.BM25: "Okapi BM25",
    RankingMode.HYBRID: "Hybrid Phrase Boost",
}


def _enable_dpi_awareness() -> None:
    if sys.platform != "win32":
        return
    try:
        import ctypes

        ctypes.windll.shcore.SetProcessDpiAwareness(1)
    except Exception:
        try:
            import ctypes

            ctypes.windll.user32.SetProcessDPIAware()
        except Exception:
            pass


def _pick_font_family(root: tk.Tk, candidates: tuple[str, ...], fallback: str) -> str:
    try:
        available = set(tkfont.families(root))
    except tk.TclError:
        return fallback
    for name in candidates:
        if name in available:
            return name
    return fallback


def _hex_to_rgb(color: str) -> tuple[int, int, int]:
    h = color.lstrip("#")
    return int(h[0:2], 16), int(h[2:4], 16), int(h[4:6], 16)


def _sample_gradient(stops: tuple[tuple[float, str], ...], t: float) -> str:
    t = max(0.0, min(1.0, t))
    if t <= stops[0][0]:
        return stops[0][1]
    for idx in range(len(stops) - 1):
        t0, c0 = stops[idx]
        t1, c1 = stops[idx + 1]
        if t <= t1:
            local = 0.0 if t1 == t0 else (t - t0) / (t1 - t0)
            r0, g0, b0 = _hex_to_rgb(c0)
            r1, g1, b1 = _hex_to_rgb(c1)
            r = int(round(r0 + (r1 - r0) * local))
            g = int(round(g0 + (g1 - g0) * local))
            b = int(round(b0 + (b1 - b0) * local))
            return f"#{r:02X}{g:02X}{b:02X}"
    return stops[-1][1]


def _create_app_icon(root: tk.Tk) -> tk.PhotoImage:
    """Create a crisp 32x32 Indigo→Teal gradient app icon using pure Tkinter."""
    size = 32
    img = tk.PhotoImage(master=root, width=size, height=size)
    radius = 7
    for y in range(size):
        for x in range(size):
            dx = 0
            dy = 0
            if x < radius:
                dx = radius - x
            elif x >= size - radius:
                dx = x - (size - radius - 1)
            if y < radius:
                dy = radius - y
            elif y >= size - radius:
                dy = y - (size - radius - 1)
            if dx * dx + dy * dy <= radius * radius:
                t = (x + y) / (2.0 * (size - 1))
                img.put(_sample_gradient(BUTTON_GRADIENT_REST, t), (x, y))

    # Crisp white magnifying lens centered in the icon
    cx, cy = 14.0, 14.0
    for y in range(size):
        for x in range(size):
            dist = ((x - cx) ** 2 + (y - cy) ** 2) ** 0.5
            if 5.2 <= dist <= 7.5:
                img.put("#FFFFFF", (x, y))
    for step in range(8):
        hx = 19 + step
        hy = 19 + step
        for ox in (-1, 0, 1):
            for oy in (-1, 0, 1):
                if abs(ox) + abs(oy) <= 1 and 0 <= hx + ox < size and 0 <= hy + oy < size:
                    img.put("#FFFFFF", (hx + ox, hy + oy))
    return img


class GradientBar(tk.Canvas):
    """Lightweight smooth linear gradient strip (horizontal or vertical)."""

    def __init__(
        self,
        parent: tk.Widget,
        stops: tuple[tuple[float, str], ...],
        *,
        orient: str = "horizontal",
        solid_color: str | None = None,
        width: int = 4,
        height: int = 3,
    ) -> None:
        self._stops = stops
        self._orient = orient
        self._solid_color = solid_color
        super().__init__(
            parent,
            width=width,
            height=height,
            bg=solid_color or stops[0][1],
            bd=0,
            highlightthickness=0,
        )
        self.bind("<Configure>", self._redraw)

    def set_solid(self, color: str | None) -> None:
        self._solid_color = color
        if color is not None:
            self.configure(bg=color)
        self._redraw()

    def _redraw(self, _event: Any = None) -> None:
        self.delete("grad")
        w = self.winfo_width()
        h = self.winfo_height()
        if w <= 1 or h <= 1:
            return
        if self._solid_color is not None:
            self.create_rectangle(0, 0, w, h, fill=self._solid_color, outline="", tags="grad")
            return
        if self._orient == "horizontal":
            steps = max(1, min(96, w // 3))
            step_w = w / steps
            for i in range(steps):
                t = i / max(1, steps - 1)
                x0 = int(i * step_w)
                x1 = int((i + 1) * step_w) + 1
                self.create_rectangle(
                    x0, 0, x1, h, fill=_sample_gradient(self._stops, t), outline="", tags="grad"
                )
        else:
            steps = max(1, min(48, h // 2))
            step_h = h / steps
            for i in range(steps):
                t = i / max(1, steps - 1)
                y0 = int(i * step_h)
                y1 = int((i + 1) * step_h) + 1
                self.create_rectangle(
                    0, y0, w, y1, fill=_sample_gradient(self._stops, t), outline="", tags="grad"
                )


class GradientButton(tk.Canvas):
    """Crisp primary action button with Indigo→Teal gradient fill and hover state."""

    def __init__(
        self,
        parent: tk.Widget,
        text: str,
        command: Callable[[], None],
        *,
        font: tuple[Any, ...],
        width: int = 92,
        height: int = 34,
    ) -> None:
        self._text = text
        self._command = command
        self._font = font
        self._hovered = False
        super().__init__(
            parent,
            width=width,
            height=height,
            bg=ACCENT,
            bd=0,
            highlightthickness=0,
            cursor="hand2",
        )
        self.bind("<Configure>", self._redraw)
        self.bind("<Enter>", self._on_enter)
        self.bind("<Leave>", self._on_leave)
        self.bind("<Button-1>", self._on_click)

    def _on_enter(self, _event: Any) -> None:
        self._hovered = True
        self._redraw()

    def _on_leave(self, _event: Any) -> None:
        self._hovered = False
        self._redraw()

    def _on_click(self, _event: Any) -> None:
        self._command()

    def _redraw(self, _event: Any = None) -> None:
        self.delete("all")
        w = max(2, self.winfo_width())
        h = max(2, self.winfo_height())
        stops = BUTTON_GRADIENT_HOVER if self._hovered else BUTTON_GRADIENT_REST
        steps = max(1, min(48, w // 2))
        step_w = w / steps
        for i in range(steps):
            t = i / max(1, steps - 1)
            x0 = int(i * step_w)
            x1 = int((i + 1) * step_w) + 1
            self.create_rectangle(
                x0, 0, x1, h, fill=_sample_gradient(stops, t), outline=""
            )
        self.create_text(
            w // 2,
            h // 2,
            text=self._text,
            font=self._font,
            fill=INK_ON_ACCENT,
            anchor="center",
        )


class FontPalette:
    def __init__(self, root: tk.Tk) -> None:
        if sys.platform == "win32":
            sans_candidates = ("Segoe UI", "Calibri", "Arial")
            mono_candidates = ("Consolas", "Cascadia Mono", "Courier New")
        elif sys.platform == "darwin":
            sans_candidates = ("SF Pro Text", "Helvetica Neue", "Helvetica")
            mono_candidates = ("Menlo", "Monaco", "Courier")
        else:
            sans_candidates = ("Inter", "Ubuntu", "Cantarell", "DejaVu Sans")
            mono_candidates = ("JetBrains Mono", "DejaVu Sans Mono", "Monospace")

        self.sans = _pick_font_family(root, sans_candidates, "TkDefaultFont")
        self.mono = _pick_font_family(root, mono_candidates, "TkFixedFont")

        self.brand = (self.sans, 12, "bold")
        self.doc_title = (self.sans, 15, "bold")
        self.section_title = (self.sans, 10, "bold")
        self.card_title = (self.sans, 10, "bold")
        self.body = (self.sans, 10)
        self.body_bold = (self.sans, 10, "bold")
        self.reader = (self.sans, 10)
        self.reader_bold = (self.sans, 10, "bold")
        self.input = (self.sans, 11)
        self.small = (self.sans, 9)
        self.small_bold = (self.sans, 9, "bold")
        self.caption = (self.sans, 8)
        self.caption_bold = (self.sans, 8, "bold")
        self.link = (self.sans, 9, "underline")
        self.link_bold = (self.sans, 10, "bold", "underline")
        self.metric_value = (self.sans, 16, "bold")
        self.mono_small = (self.mono, 9)
        self.mono_caption = (self.mono, 8)


class UIButton(tk.Frame):
    """Clean, flat button with primary, secondary, and ghost styles."""

    def __init__(
        self,
        parent: tk.Widget,
        text: str,
        command: Callable[[], None],
        *,
        font: tuple[Any, ...],
        variant: str = "secondary",
        active: bool = False,
        padx: int = 12,
        pady: int = 5,
    ) -> None:
        self._command = command
        self._variant = variant
        self._active = active
        self._hovered = False

        super().__init__(parent, bd=0, highlightthickness=1, cursor="hand2")
        self._label = tk.Label(
            self,
            text=text,
            font=font,
            bd=0,
            padx=padx,
            pady=pady,
            cursor="hand2",
        )
        self._label.pack(fill="both", expand=True)
        self._refresh()

        for widget in (self, self._label):
            widget.bind("<Button-1>", self._on_click)
            widget.bind("<Enter>", self._on_enter)
            widget.bind("<Leave>", self._on_leave)

    def set_active(self, active: bool) -> None:
        self._active = active
        self._refresh()

    def set_text(self, text: str) -> None:
        self._label.configure(text=text)

    def _on_enter(self, _event: Any) -> None:
        self._hovered = True
        self._refresh()

    def _on_leave(self, _event: Any) -> None:
        self._hovered = False
        self._refresh()

    def _on_click(self, _event: Any) -> None:
        self._command()

    def _refresh(self) -> None:
        if self._variant == "primary":
            bg = ACCENT_HOVER if self._hovered else ACCENT
            fg = INK_ON_ACCENT
            border = bg
        elif self._variant == "header_ghost":
            if self._active:
                bg = BG_SURFACE
                fg = BRAND_NAVY
                border = BG_SURFACE
            elif self._hovered:
                bg = BRAND_TEAL_HOVER
                fg = INK_ON_ACCENT
                border = "#2D9AA6"
            else:
                bg = BRAND_TEAL_DARK
                fg = INK_HEADER_LIGHT
                border = BRAND_TEAL_DARK
        elif self._variant == "ghost":
            if self._active:
                bg = ACCENT_SOFT
                fg = ACCENT_TEXT
                border = "#BFDBFE"
            elif self._hovered:
                bg = BG_HOVER
                fg = INK_PRIMARY
                border = BORDER_LIGHT
            else:
                bg = BG_SURFACE
                fg = INK_SECONDARY
                border = BG_SURFACE
        else:  # secondary
            if self._active:
                bg = BG_SELECTED
                fg = ACCENT_TEXT
                border = ACCENT
            elif self._hovered:
                bg = BG_HOVER
                fg = INK_PRIMARY
                border = BORDER_HOVER
            else:
                bg = BG_SURFACE
                fg = INK_BODY
                border = BORDER_INPUT

        self.configure(bg=bg, highlightbackground=border, highlightcolor=border)
        self._label.configure(bg=bg, fg=fg)


class SegmentedControl(tk.Frame):
    """Segmented switcher for ranking strategy selection (light or dark brand bar)."""

    def __init__(
        self,
        parent: tk.Widget,
        options: list[tuple[Any, str]],
        initial_value: Any,
        on_change: Callable[[Any], None],
        fonts: FontPalette,
        *,
        on_dark: bool = False,
    ) -> None:
        self._on_dark = on_dark
        track_bg = BRAND_TEAL_TRACK if on_dark else BG_SEGMENT
        track_border = BRAND_TEAL_BORDER if on_dark else BORDER_LIGHT
        super().__init__(
            parent,
            bg=track_bg,
            bd=0,
            padx=3,
            pady=3,
            highlightthickness=1,
            highlightbackground=track_border,
        )
        self._on_change = on_change
        self._value = initial_value
        self._fonts = fonts
        self._items: dict[Any, tuple[tk.Frame, tk.Label]] = {}

        for idx, (val, label) in enumerate(options):
            cell = tk.Frame(self, bd=0, highlightthickness=1, cursor="hand2")
            cell.pack(side="left", padx=(0 if idx == 0 else 2, 0))
            lbl = tk.Label(
                cell,
                text=label,
                padx=10,
                pady=4,
                bd=0,
                cursor="hand2",
            )
            lbl.pack()
            self._items[val] = (cell, lbl)

            for w in (cell, lbl):
                w.bind("<Button-1>", lambda _e, v=val: self._select(v))
                w.bind("<Enter>", lambda _e, v=val: self._on_hover(v, True))
                w.bind("<Leave>", lambda _e, v=val: self._on_hover(v, False))

        self._render()

    def _select(self, value: Any) -> None:
        if value == self._value:
            return
        self._value = value
        self._render()
        self._on_change(value)

    def _on_hover(self, value: Any, hovered: bool) -> None:
        if value == self._value:
            return
        cell, lbl = self._items[value]
        if self._on_dark:
            bg = "#13656F" if hovered else BRAND_TEAL_TRACK
            fg = INK_ON_ACCENT if hovered else INK_HEADER_LIGHT
        else:
            bg = "#E2E6EC" if hovered else BG_SEGMENT
            fg = INK_PRIMARY if hovered else INK_SECONDARY
        cell.configure(bg=bg, highlightbackground=bg)
        lbl.configure(bg=bg, fg=fg)

    def _render(self) -> None:
        for val, (cell, lbl) in self._items.items():
            selected = val == self._value
            if selected:
                cell.configure(
                    bg=BG_SURFACE,
                    highlightbackground=BG_SURFACE if self._on_dark else BORDER_INPUT,
                )
                lbl.configure(
                    bg=BG_SURFACE,
                    fg=BRAND_NAVY if self._on_dark else INK_PRIMARY,
                    font=self._fonts.small_bold,
                )
            else:
                idle_bg = BRAND_TEAL_TRACK if self._on_dark else BG_SEGMENT
                idle_fg = INK_HEADER_LIGHT if self._on_dark else INK_SECONDARY
                cell.configure(
                    bg=idle_bg,
                    highlightbackground=idle_bg,
                )
                lbl.configure(
                    bg=idle_bg,
                    fg=idle_fg,
                    font=self._fonts.small,
                )


class DocumentSearchApp:
    AUTOCOMPLETE_DEBOUNCE_MS: int = 260
    AUTOCOMPLETE_MIN_PREFIX_LEN: int = 2
    AUTOCOMPLETE_MAX_ROWS: int = 8

    EXAMPLE_QUERIES: tuple[str, ...] = (
        "dijkstra",
        "binary search",
        "cache memory",
        "inverted index",
        "microcontroller",
    )
    EXAMPLE_TYPOS: tuple[str, ...] = (
        "algoritm",
        "binaary serch",
        "netwrok",
    )

    def __init__(self, container: ApplicationContainer) -> None:
        _enable_dpi_awareness()

        self._container = container
        self._mediator = container.mediator

        self._root = tk.Tk()
        self._root.title("Document Search")
        self._root.configure(bg=BG_APP)
        self._dpi_scale: float = self._detect_dpi_scale()
        self._app_icon: tk.PhotoImage | None = None
        try:
            self._app_icon = _create_app_icon(self._root)
            self._root.iconphoto(True, self._app_icon)
        except tk.TclError:
            pass
        self._position_window()

        self._fonts = FontPalette(self._root)
        self._configure_ttk_styles()

        self._current_mode: RankingMode = RankingMode.TF_IDF
        self._current_hits: list[SearchHitDTO] = []
        self._selected_doc_id: str | None = None
        self._selected_detail: DocumentDetailDTO | None = None
        self._last_query: str = ""
        self._suggested_correction: str = ""

        # Right-pane state: "document" | "breakdown" | "index_info" | "tests"
        self._right_view: str = "document"
        self._last_test_report: StandardVerificationReportDTO | None = None

        # List item widget tracking for clean selection / hover updates
        self._list_rows: dict[str, dict[str, Any]] = {}
        self._wrap_labels: list[tk.Label] = []
        self._results_wrap_width: int = 380

        # Autocomplete state (preserves debounced typing & focus fixes)
        self._ac_suggestions: list[AutocompleteSuggestionDTO] = []
        self._ac_selected_idx: int = -1
        self._ac_active_prefix: str = ""
        self._ac_latency_ms: float = 0.0
        self._ac_after_id: str | None = None
        self._ac_visible: bool = False
        self._ac_rows: list[tuple[tk.Frame, tk.Frame, tk.Label, tk.Label]] = []
        self._suppress_autocomplete: bool = False
        self._last_root_size: tuple[int, int] = (0, 0)

        stats_res = self._mediator.send(GetCorpusStatsQuery())
        self._stats: CorpusStatsDTO | None = stats_res.value if stats_res.is_success else None

        self._build_layout()
        self._bind_global_shortcuts()
        self._load_initial_corpus()
        self._search_entry.focus_set()

    def _detect_dpi_scale(self) -> float:
        try:
            dpi = float(self._root.winfo_fpixels("1i"))
            return max(1.0, min(2.0, dpi / 96.0))
        except tk.TclError:
            return 1.0

    def _s(self, px: int) -> int:
        return max(1, int(round(px * self._dpi_scale)))

    def _position_window(self) -> None:
        screen_w = self._root.winfo_screenwidth()
        screen_h = self._root.winfo_screenheight()
        width = min(self._s(1020), max(self._s(820), screen_w - 120))
        height = min(self._s(660), max(self._s(540), screen_h - 120))
        pos_x = max(0, (screen_w - width) // 2)
        pos_y = max(0, (screen_h - height) // 2 - 20)
        self._root.geometry(f"{width}x{height}+{pos_x}+{pos_y}")
        self._root.minsize(self._s(780), self._s(520))

    def _configure_ttk_styles(self) -> None:
        style = ttk.Style(self._root)
        try:
            style.theme_use("clam")
        except tk.TclError:
            pass

        style.configure(
            "Clean.Vertical.TScrollbar",
            gripcount=0,
            background="#CBD5E1",
            darkcolor="#CBD5E1",
            lightcolor="#CBD5E1",
            troughcolor=BG_SURFACE,
            bordercolor=BG_SURFACE,
            arrowsize=0,
            width=self._s(8),
        )
        style.map(
            "Clean.Vertical.TScrollbar",
            background=[("active", "#94A3B8"), ("pressed", "#64748B")],
        )

        style.configure(
            "Clean.Treeview",
            background=BG_SURFACE,
            fieldbackground=BG_SURFACE,
            foreground=INK_PRIMARY,
            borderwidth=0,
            rowheight=self._s(28),
            font=self._fonts.small,
        )
        style.configure(
            "Clean.Treeview.Heading",
            background=BG_SUBTLE,
            foreground=INK_SECONDARY,
            relief="flat",
            borderwidth=1,
            font=self._fonts.caption_bold,
            padding=(self._s(6), self._s(6)),
        )
        style.map(
            "Clean.Treeview",
            background=[("selected", BG_SELECTED)],
            foreground=[("selected", INK_PRIMARY)],
        )
        style.map(
            "Clean.Treeview.Heading",
            background=[("active", BG_SEGMENT)],
        )

    # -----------------------------------------------------------------------
    # Layout Construction
    # -----------------------------------------------------------------------
    def _build_layout(self) -> None:
        self._build_header()
        self._build_search_section()
        self._build_status_bar()
        self._build_workspace()
        self._build_autocomplete_dropdown()

    def _build_header(self) -> None:
        header_wrap = tk.Frame(self._root, bg=BRAND_NAVY, bd=0)
        header_wrap.pack(fill="x", side="top")

        self._header_height = self._s(58)
        self._header_canvas = tk.Canvas(
            header_wrap,
            height=self._header_height,
            bg=BRAND_NAVY,
            bd=0,
            highlightthickness=0,
        )
        self._header_canvas.pack(fill="x")

        # Controls hosted inside the right side of the gradient header
        # (sits seamlessly over the right-hand ocean-teal anchor #0F6B75)
        self._header_controls = tk.Frame(self._header_canvas, bg=BRAND_TEAL_DARK, bd=0)

        tk.Label(
            self._header_controls,
            text="Ranking",
            font=self._fonts.small,
            bg=BRAND_TEAL_DARK,
            fg=INK_HEADER_MUTED,
            padx=8,
        ).pack(side="left")

        self._mode_segment = SegmentedControl(
            self._header_controls,
            options=[
                (RankingMode.TF_IDF, RANKING_LABELS[RankingMode.TF_IDF]),
                (RankingMode.BM25, RANKING_LABELS[RankingMode.BM25]),
                (RankingMode.HYBRID, RANKING_LABELS[RankingMode.HYBRID]),
            ],
            initial_value=self._current_mode,
            on_change=self._switch_mode,
            fonts=self._fonts,
            on_dark=True,
        )
        self._mode_segment.pack(side="left")

        tk.Frame(self._header_controls, bg=BRAND_TEAL_BORDER, width=1, height=self._s(20)).pack(
            side="left", padx=14
        )

        self._index_info_btn = UIButton(
            self._header_controls,
            text="Index Info",
            command=self._toggle_index_info,
            font=self._fonts.small,
            variant="header_ghost",
            padx=10,
            pady=5,
        )
        self._index_info_btn.pack(side="left", padx=(0, 6))

        self._test_cases_btn = UIButton(
            self._header_controls,
            text="Test Cases",
            command=self._open_standard_tests,
            font=self._fonts.small,
            variant="header_ghost",
            padx=10,
            pady=5,
        )
        self._test_cases_btn.pack(side="left")

        self._header_controls_win = self._header_canvas.create_window(
            0, 0, window=self._header_controls, anchor="e"
        )
        self._header_canvas.bind("<Configure>", self._redraw_header_banner)

        # Signature 3px Indigo → Teal → Amber gradient accent line beneath header
        GradientBar(
            header_wrap,
            STRIPE_GRADIENT_STOPS,
            orient="horizontal",
            height=3,
        ).pack(fill="x")

    def _redraw_header_banner(self, event: Any = None) -> None:
        c = self._header_canvas
        w = max(2, event.width if event else c.winfo_width())
        h = max(2, event.height if event else self._header_height)
        c.delete("banner")

        # Keep the right toolbar area solidly anchored to BRAND_TEAL_DARK so controls blend seamlessly
        ctrl_w = self._header_controls.winfo_reqwidth()
        pad_x = self._s(22)
        grad_end = max(int(w * 0.42), w - ctrl_w - pad_x - self._s(28))

        steps = max(1, min(110, grad_end // 4))
        step_w = grad_end / steps
        for i in range(steps):
            t = i / max(1, steps - 1)
            x0 = int(i * step_w)
            x1 = int((i + 1) * step_w) + 1
            c.create_rectangle(
                x0,
                0,
                x1,
                h,
                fill=_sample_gradient(HEADER_GRADIENT_STOPS, t),
                outline="",
                tags="banner",
            )
        if grad_end < w:
            c.create_rectangle(
                grad_end, 0, w, h, fill=BRAND_TEAL_DARK, outline="", tags="banner"
            )

        # Subtle diagonal sheen band across the left brand zone (very quiet)
        mid_y = h // 2

        # Crisp geometric brand emblem on the left (true alpha over gradient)
        box_s = self._s(30)
        bx0 = pad_x
        by0 = mid_y - box_s // 2
        bx1 = bx0 + box_s
        by1 = by0 + box_s
        c.create_rectangle(
            bx0,
            by0,
            bx1,
            by1,
            fill="#1D3E8A",
            outline="#60A5FA",
            width=1,
            tags="banner",
        )
        # Lens icon inside brand emblem
        lcx = bx0 + box_s * 0.44
        lcy = by0 + box_s * 0.44
        lrad = box_s * 0.21
        c.create_oval(
            lcx - lrad,
            lcy - lrad,
            lcx + lrad,
            lcy + lrad,
            outline="#FFFFFF",
            width=max(1.6, 1.6 * self._dpi_scale),
            tags="banner",
        )
        c.create_line(
            lcx + lrad * 0.72,
            lcy + lrad * 0.72,
            lcx + lrad * 1.55,
            lcy + lrad * 1.55,
            fill="#5EEAD4",
            width=max(1.8, 1.8 * self._dpi_scale),
            capstyle="round",
            tags="banner",
        )

        # Brand title + corpus summary painted natively on canvas
        title_x = bx1 + self._s(12)
        title_id = c.create_text(
            title_x,
            mid_y,
            text="Document Search",
            font=self._fonts.brand,
            fill=INK_ON_ACCENT,
            anchor="w",
            tags="banner",
        )
        bbox = c.bbox(title_id)
        sub_x = (bbox[2] if bbox else title_x + self._s(150)) + self._s(14)

        doc_summary = (
            f"{self._stats.document_count} documents · {self._stats.vocabulary_size:,} terms"
            if self._stats
            else "Ready"
        )
        # Only draw subtitle when there is plenty of room before the controls
        if sub_x + self._s(180) < w - ctrl_w - pad_x:
            c.create_text(
                sub_x,
                mid_y + self._s(1),
                text=doc_summary,
                font=self._fonts.small,
                fill="#BFDBFE",
                anchor="w",
                tags="banner",
            )

        c.coords(self._header_controls_win, w - pad_x, mid_y)
        c.tag_raise(self._header_controls_win)

    def _build_search_section(self) -> None:
        search_band = tk.Frame(self._root, bg=BG_SEARCH_BAND, bd=0)
        search_band.pack(fill="x", side="top")

        self._search_section = tk.Frame(search_band, bg=BG_SEARCH_BAND, padx=22, pady=14)
        self._search_section.pack(fill="x")

        tk.Frame(search_band, bg=BORDER_BAND, height=1).pack(fill="x")

        # Main search input container
        self._input_border = tk.Frame(
            self._search_section,
            bg=BG_SURFACE,
            bd=0,
            highlightthickness=1,
            highlightbackground=BORDER_INPUT,
            highlightcolor=ACCENT,
        )
        self._input_border.pack(fill="x")

        # Crisp vector search icon drawn on a DPI-scaled canvas
        icon_size = self._s(34)
        self._icon_canvas = tk.Canvas(
            self._input_border,
            width=icon_size,
            height=icon_size,
            bg=BG_SURFACE,
            bd=0,
            highlightthickness=0,
        )
        self._icon_canvas.pack(side="left", padx=(self._s(8), self._s(2)))
        r_cx = icon_size * 0.44
        r_cy = icon_size * 0.46
        r_rad = icon_size * 0.21
        self._icon_oval = self._icon_canvas.create_oval(
            r_cx - r_rad,
            r_cy - r_rad,
            r_cx + r_rad,
            r_cy + r_rad,
            outline=ACCENT,
            width=max(1.6, 1.6 * self._dpi_scale),
        )
        self._icon_handle = self._icon_canvas.create_line(
            r_cx + r_rad * 0.72,
            r_cy + r_rad * 0.72,
            r_cx + r_rad * 1.55,
            r_cy + r_rad * 1.55,
            fill=TEAL,
            width=max(1.8, 1.8 * self._dpi_scale),
            capstyle="round",
        )
        self._icon_canvas.bind("<Button-1>", lambda _e: self._search_entry.focus_set())

        # Entry + non-intrusive placeholder overlay container
        entry_wrap = tk.Frame(self._input_border, bg=BG_SURFACE)
        entry_wrap.pack(side="left", fill="both", expand=True)

        self._query_var = tk.StringVar()
        self._search_entry = tk.Entry(
            entry_wrap,
            textvariable=self._query_var,
            font=self._fonts.input,
            bg=BG_SURFACE,
            fg=INK_PRIMARY,
            insertbackground=ACCENT,
            selectbackground=ACCENT_SOFT,
            selectforeground=INK_PRIMARY,
            relief="flat",
            bd=0,
            highlightthickness=0,
        )
        self._search_entry.pack(fill="both", expand=True, padx=(2, 8), ipady=10)

        self._placeholder_lbl = tk.Label(
            entry_wrap,
            text="Search documents, algorithms, or concepts...",
            font=self._fonts.input,
            bg=BG_SURFACE,
            fg=INK_PLACEHOLDER,
            cursor="xterm",
        )
        self._placeholder_lbl.place(x=2, rely=0.5, anchor="w")
        self._placeholder_lbl.bind("<Button-1>", lambda _e: self._search_entry.focus_set())

        # Right-side Indigo→Teal gradient search button + conditional clear button
        search_btn_wrap = tk.Frame(self._input_border, bg=BG_SURFACE, padx=5, pady=4)
        search_btn_wrap.pack(side="right")

        self._search_btn = GradientButton(
            search_btn_wrap,
            text="Search",
            command=self._execute_search,
            font=self._fonts.small_bold,
            width=self._s(92),
            height=self._s(34),
        )
        self._search_btn.pack(side="right")

        self._clear_btn = tk.Label(
            self._input_border,
            text="×",
            font=(self._fonts.sans, 14),
            bg=BG_SURFACE,
            fg=INK_MUTED,
            padx=10,
            cursor="hand2",
        )
        self._clear_btn.bind("<Button-1>", lambda _e: self._clear_search())
        self._clear_btn.bind("<Enter>", lambda _e: self._clear_btn.configure(fg=INK_PRIMARY))
        self._clear_btn.bind("<Leave>", lambda _e: self._clear_btn.configure(fg=INK_MUTED))

        # Bind entry behaviors
        self._search_entry.bind("<FocusIn>", self._on_entry_focus_in)
        self._search_entry.bind("<FocusOut>", self._on_entry_focus_out)
        self._query_var.trace_add("write", self._on_query_changed)
        self._search_entry.bind("<Down>", self._on_arrow_down)
        self._search_entry.bind("<Up>", self._on_arrow_up)
        self._search_entry.bind("<Tab>", self._on_tab_complete)
        self._search_entry.bind("<Return>", self._on_enter_pressed)
        self._search_entry.bind("<Escape>", lambda _e: self._hide_autocomplete())

        # Quiet example queries strip (subtle clickable links)
        examples_bar = tk.Frame(self._search_section, bg=BG_SEARCH_BAND)
        examples_bar.pack(fill="x", pady=(8, 0))

        tk.Label(
            examples_bar,
            text="Try:",
            font=self._fonts.caption_bold,
            bg=BG_SEARCH_BAND,
            fg=ACCENT_TEXT,
        ).pack(side="left", padx=(2, 6))

        for idx, query_text in enumerate(self.EXAMPLE_QUERIES):
            if idx > 0:
                tk.Label(
                    examples_bar,
                    text="·",
                    font=self._fonts.caption,
                    bg=BG_SEARCH_BAND,
                    fg=BORDER_HOVER,
                ).pack(side="left", padx=4)
            self._create_example_link(examples_bar, query_text, hover_fg=ACCENT)

        tk.Label(
            examples_bar,
            text="     Typo demo:",
            font=self._fonts.caption_bold,
            bg=BG_SEARCH_BAND,
            fg=TEAL_TEXT,
        ).pack(side="left", padx=(8, 6))

        for idx, typo_text in enumerate(self.EXAMPLE_TYPOS):
            if idx > 0:
                tk.Label(
                    examples_bar,
                    text="·",
                    font=self._fonts.caption,
                    bg=BG_SEARCH_BAND,
                    fg=BORDER_HOVER,
                ).pack(side="left", padx=4)
            self._create_example_link(examples_bar, typo_text, hover_fg=TEAL_TEXT)

        # Gentle "Did you mean?" banner with refined warm amber left accent
        self._autocorrect_banner = tk.Frame(
            self._search_section,
            bg=BG_WARNING,
            bd=0,
            highlightthickness=1,
            highlightbackground=BORDER_WARNING,
        )
        tk.Frame(self._autocorrect_banner, bg=AMBER, width=4).pack(side="left", fill="y")
        ac_inner = tk.Frame(self._autocorrect_banner, bg=BG_WARNING, padx=14, pady=8)
        ac_inner.pack(side="left", fill="x", expand=True)

        tk.Label(
            ac_inner,
            text="Did you mean",
            font=self._fonts.small,
            bg=BG_WARNING,
            fg=INK_WARNING,
        ).pack(side="left")

        self._ac_suggestion_lbl = tk.Label(
            ac_inner,
            text="",
            font=self._fonts.link_bold,
            bg=BG_WARNING,
            fg=ACCENT,
            cursor="hand2",
        )
        self._ac_suggestion_lbl.pack(side="left", padx=(5, 0))
        self._ac_suggestion_lbl.bind("<Button-1>", lambda _e: self._apply_autocorrect())

        tk.Label(
            ac_inner,
            text="?",
            font=self._fonts.small,
            bg=BG_WARNING,
            fg=INK_WARNING,
        ).pack(side="left", padx=(1, 0))

        self._ac_meta_lbl = tk.Label(
            ac_inner,
            text="",
            font=self._fonts.caption,
            bg=BG_WARNING,
            fg=INK_MUTED,
            padx=10,
        )
        self._ac_meta_lbl.pack(side="left")

        UIButton(
            ac_inner,
            text="Use suggestion",
            command=self._apply_autocorrect,
            font=self._fonts.caption_bold,
            variant="secondary",
            padx=10,
            pady=3,
        ).pack(side="right")

    def _create_example_link(
        self, parent: tk.Widget, text: str, *, hover_fg: str = ACCENT
    ) -> None:
        lbl = tk.Label(
            parent,
            text=text,
            font=self._fonts.caption,
            bg=BG_SEARCH_BAND,
            fg=INK_SECONDARY,
            cursor="hand2",
        )
        lbl.pack(side="left")
        lbl.bind("<Button-1>", lambda _e, q=text: self._load_preset_and_search(q))
        lbl.bind(
            "<Enter>",
            lambda _e, w=lbl, c=hover_fg: w.configure(
                fg=c, font=(self._fonts.sans, 8, "underline")
            ),
        )
        lbl.bind(
            "<Leave>",
            lambda _e, w=lbl: w.configure(fg=INK_SECONDARY, font=self._fonts.caption),
        )

    def _build_workspace(self) -> None:
        workspace_wrap = tk.Frame(self._root, bg=BG_APP, padx=22)
        workspace_wrap.pack(fill="both", expand=True, pady=(12, 12))

        self._paned = tk.PanedWindow(
            workspace_wrap,
            orient="horizontal",
            bg=BG_APP,
            sashwidth=10,
            sashrelief="flat",
            bd=0,
            opaqueresize=True,
        )
        self._paned.pack(fill="both", expand=True)

        # ---- Left Pane: Results / Corpus List ----
        self._left_pane = tk.Frame(
            self._paned,
            bg=BG_SURFACE,
            bd=0,
            highlightthickness=1,
            highlightbackground=BORDER_LIGHT,
        )

        left_header = tk.Frame(self._left_pane, bg=BG_SUBTLE, padx=14, pady=10)
        left_header.pack(fill="x")
        tk.Frame(self._left_pane, bg=BORDER_LIGHT, height=1).pack(fill="x")

        self._results_title_lbl = tk.Label(
            left_header,
            text="All Documents",
            font=self._fonts.section_title,
            bg=BG_SUBTLE,
            fg=INK_PRIMARY,
        )
        self._results_title_lbl.pack(side="left")

        self._results_meta_lbl = tk.Label(
            left_header,
            text="",
            font=self._fonts.caption,
            bg=BG_SUBTLE,
            fg=INK_MUTED,
        )
        self._results_meta_lbl.pack(side="right")

        results_body = tk.Frame(self._left_pane, bg=BG_SURFACE)
        results_body.pack(fill="both", expand=True)

        self._results_canvas = tk.Canvas(
            results_body,
            bg=BG_SURFACE,
            bd=0,
            highlightthickness=0,
        )
        results_scroll = ttk.Scrollbar(
            results_body,
            orient="vertical",
            command=self._results_canvas.yview,
            style="Clean.Vertical.TScrollbar",
        )
        self._results_inner = tk.Frame(self._results_canvas, bg=BG_SURFACE)
        self._results_window_id = self._results_canvas.create_window(
            (0, 0), window=self._results_inner, anchor="nw"
        )
        self._results_canvas.configure(yscrollcommand=results_scroll.set)

        self._results_canvas.pack(side="left", fill="both", expand=True)
        results_scroll.pack(side="right", fill="y")

        self._results_inner.bind(
            "<Configure>",
            lambda _e: self._results_canvas.configure(
                scrollregion=self._results_canvas.bbox("all")
            ),
        )
        self._results_canvas.bind("<Configure>", self._on_results_canvas_configure)

        # ---- Right Pane: Reader / Score Breakdown / Index Info / Tests ----
        self._right_pane = tk.Frame(
            self._paned,
            bg=BG_SURFACE,
            bd=0,
            highlightthickness=1,
            highlightbackground=BORDER_LIGHT,
        )

        # Right pane top bar with clean inline tabs
        self._right_header = tk.Frame(self._right_pane, bg=BG_SUBTLE, padx=16)
        self._right_header.pack(fill="x")
        tk.Frame(self._right_pane, bg=BORDER_LIGHT, height=1).pack(fill="x")

        self._tabs_frame = tk.Frame(self._right_header, bg=BG_SUBTLE)
        self._tabs_frame.pack(side="left")

        self._tab_doc_wrap, self._tab_doc_lbl, self._tab_doc_bar = self._create_tab(
            self._tabs_frame, "Document", lambda: self._set_right_view("document")
        )
        self._tab_score_wrap, self._tab_score_lbl, self._tab_score_bar = self._create_tab(
            self._tabs_frame, "Score Breakdown", lambda: self._set_right_view("breakdown")
        )

        # Contextual title shown when viewing Index Info or Test Cases
        self._tool_header_frame = tk.Frame(self._right_header, bg=BG_SUBTLE, pady=10)
        self._tool_title_lbl = tk.Label(
            self._tool_header_frame,
            text="",
            font=self._fonts.section_title,
            bg=BG_SUBTLE,
            fg=INK_PRIMARY,
        )
        self._tool_title_lbl.pack(side="left")

        # Right side of right header (metadata or Back button)
        self._right_header_meta = tk.Label(
            self._right_header,
            text="",
            font=self._fonts.caption,
            bg=BG_SUBTLE,
            fg=INK_MUTED,
        )
        self._right_header_meta.pack(side="right", pady=10)

        self._back_to_doc_btn = UIButton(
            self._right_header,
            text="← Back to document",
            command=lambda: self._set_right_view("document"),
            font=self._fonts.caption_bold,
            variant="secondary",
            padx=10,
            pady=3,
        )

        # Stack container holding the 4 distinct right-pane views
        self._right_content = tk.Frame(self._right_pane, bg=BG_SURFACE)
        self._right_content.pack(fill="both", expand=True)

        self._build_document_view()
        self._build_breakdown_view()
        self._build_index_info_view()
        self._build_test_suite_view()

        # Add panes to PanedWindow with comfortable proportions (~37% / 63%)
        self._paned.add(self._left_pane, minsize=self._s(290), width=self._s(390))
        self._paned.add(self._right_pane, minsize=self._s(440))

    def _create_tab(
        self,
        parent: tk.Widget,
        label: str,
        command: Callable[[], None],
    ) -> tuple[tk.Frame, tk.Label, GradientBar]:
        wrap = tk.Frame(parent, bg=BG_SUBTLE, cursor="hand2")
        wrap.pack(side="left", padx=(0, 18))

        lbl = tk.Label(
            wrap,
            text=label,
            font=self._fonts.small_bold,
            bg=BG_SUBTLE,
            fg=INK_SECONDARY,
            pady=10,
            cursor="hand2",
        )
        lbl.pack()

        bar = GradientBar(
            wrap,
            ACCENT_GRADIENT_STOPS,
            orient="horizontal",
            solid_color=BG_SUBTLE,
            height=3,
        )
        bar.pack(fill="x")

        for w in (wrap, lbl):
            w.bind("<Button-1>", lambda _e: command())

        return wrap, lbl, bar

    def _build_document_view(self) -> None:
        self._doc_view = tk.Frame(self._right_content, bg=BG_SURFACE)

        self._doc_text_area = tk.Frame(self._doc_view, bg=BG_SURFACE)
        self._doc_text_area.pack(fill="both", expand=True)

        self._doc_text = tk.Text(
            self._doc_text_area,
            bg=BG_SURFACE,
            fg=INK_BODY,
            font=self._fonts.reader,
            relief="flat",
            bd=0,
            highlightthickness=0,
            padx=28,
            pady=22,
            wrap="word",
            spacing1=2,
            spacing2=4,
            spacing3=10,
            state="disabled",
            cursor="arrow",
            selectbackground=ACCENT_SOFT,
            selectforeground=INK_PRIMARY,
        )
        doc_scroll = ttk.Scrollbar(
            self._doc_text_area,
            orient="vertical",
            command=self._doc_text.yview,
            style="Clean.Vertical.TScrollbar",
        )
        self._doc_text.configure(yscrollcommand=doc_scroll.set)
        self._doc_text.pack(side="left", fill="both", expand=True)
        doc_scroll.pack(side="right", fill="y")

        self._doc_text.tag_configure(
            "doc_title",
            font=self._fonts.doc_title,
            foreground=INK_PRIMARY,
            spacing1=0,
            spacing3=4,
        )
        self._doc_text.tag_configure(
            "doc_meta",
            font=self._fonts.small,
            foreground=INK_MUTED,
            spacing1=0,
            spacing3=16,
        )
        self._doc_text.tag_configure(
            "doc_body",
            font=self._fonts.reader,
            foreground=INK_BODY,
        )
        self._doc_text.tag_configure(
            "title_hl",
            background=HIGHLIGHT_BG,
            foreground=HIGHLIGHT_FG,
            font=self._fonts.doc_title,
        )
        self._doc_text.tag_configure(
            "match_hl",
            background=HIGHLIGHT_BG,
            foreground=HIGHLIGHT_FG,
            font=self._fonts.reader_bold,
        )
        self._doc_text.tag_configure(
            "empty_heading",
            font=self._fonts.section_title,
            foreground=INK_PRIMARY,
            spacing3=6,
        )
        self._doc_text.tag_configure(
            "empty_body",
            font=self._fonts.body,
            foreground=INK_SECONDARY,
        )
        self._doc_text.tag_configure(
            "empty_accent",
            font=self._fonts.body_bold,
            foreground=ACCENT,
        )

        # Quiet bottom summary bar (shown only when a search query produced score data)
        self._doc_score_strip = tk.Frame(self._doc_view, bg=BG_TINT_STRIP)
        tk.Frame(self._doc_score_strip, bg=BORDER_BAND, height=1).pack(fill="x")
        strip_inner = tk.Frame(self._doc_score_strip, bg=BG_TINT_STRIP, padx=24, pady=9)
        strip_inner.pack(fill="x")

        self._doc_score_summary = tk.Label(
            strip_inner,
            text="",
            font=self._fonts.small,
            bg=BG_TINT_STRIP,
            fg=TEAL_TEXT,
        )
        self._doc_score_summary.pack(side="left")

        view_bd_link = tk.Label(
            strip_inner,
            text="View score breakdown →",
            font=self._fonts.small_bold,
            bg=BG_TINT_STRIP,
            fg=ACCENT,
            cursor="hand2",
        )
        view_bd_link.pack(side="right")
        view_bd_link.bind("<Button-1>", lambda _e: self._set_right_view("breakdown"))
        view_bd_link.bind("<Enter>", lambda _e: view_bd_link.configure(fg=ACCENT_HOVER))
        view_bd_link.bind("<Leave>", lambda _e: view_bd_link.configure(fg=ACCENT))

    def _build_breakdown_view(self) -> None:
        self._breakdown_view = tk.Frame(self._right_content, bg=BG_SURFACE)

        top_bar = tk.Frame(self._breakdown_view, bg=BG_SURFACE, padx=22, pady=14)
        top_bar.pack(fill="x", side="top")

        self._bd_title = tk.Label(
            top_bar,
            text="Score Breakdown",
            font=self._fonts.section_title,
            bg=BG_SURFACE,
            fg=INK_PRIMARY,
            anchor="w",
        )
        self._bd_title.pack(anchor="w")

        self._bd_subtitle = tk.Label(
            top_bar,
            text="Run a search to inspect how each query term contributes to this document's ranking.",
            font=self._fonts.small,
            bg=BG_SURFACE,
            fg=INK_MUTED,
            anchor="w",
            justify="left",
            pady=3,
        )
        self._bd_subtitle.pack(fill="x", anchor="w")
        top_bar.bind(
            "<Configure>",
            lambda e: self._bd_subtitle.configure(wraplength=max(240, e.width - 44)),
        )

        # Pack bottom footer BEFORE center expandable table so footer never clips
        footer_wrap = tk.Frame(self._breakdown_view, bg=BG_SUBTLE)
        footer_wrap.pack(fill="x", side="bottom")
        tk.Frame(footer_wrap, bg=BORDER_LIGHT, height=1).pack(fill="x")
        footer = tk.Frame(footer_wrap, bg=BG_SUBTLE, padx=22, pady=10)
        footer.pack(fill="x")

        self._bd_total_lbl = tk.Label(
            footer,
            text="",
            font=self._fonts.small_bold,
            bg=BG_SUBTLE,
            fg=INK_PRIMARY,
            anchor="w",
        )
        self._bd_total_lbl.pack(anchor="w")

        self._bd_legend_lbl = tk.Label(
            footer,
            text="TF: term occurrences  ·  DF: documents with term  ·  IDF: inverse document frequency",
            font=self._fonts.caption,
            bg=BG_SUBTLE,
            fg=INK_MUTED,
            anchor="w",
            justify="left",
            pady=2,
        )
        self._bd_legend_lbl.pack(fill="x", anchor="w")
        footer.bind(
            "<Configure>",
            lambda e: self._bd_legend_lbl.configure(wraplength=max(240, e.width - 44)),
        )

        table_wrap = tk.Frame(self._breakdown_view, bg=BG_SURFACE, padx=22)
        table_wrap.pack(fill="both", expand=True, pady=(0, 10))

        cols = ("term", "tf", "title", "norm_tf", "df", "idf", "score", "positions")
        self._bd_tree = ttk.Treeview(
            table_wrap,
            columns=cols,
            show="headings",
            style="Clean.Treeview",
            selectmode="none",
        )

        self._bd_col_specs = [
            ("term", "Term", 0.16, 70, "w"),
            ("tf", "TF", 0.06, 36, "e"),
            ("title", "Title", 0.07, 40, "e"),
            ("norm_tf", "Norm TF", 0.13, 68, "e"),
            ("df", "DF", 0.06, 36, "e"),
            ("idf", "IDF", 0.12, 66, "e"),
            ("score", "Score", 0.13, 68, "e"),
            ("positions", "   Positions", 0.27, 96, "w"),
        ]
        for col_id, label, _weight, minw, anchor in self._bd_col_specs:
            self._bd_tree.heading(col_id, text=label, anchor=anchor)
            self._bd_tree.column(col_id, width=minw, minwidth=minw, anchor=anchor, stretch=True)

        self._bd_tree.bind("<Configure>", self._resize_breakdown_columns)
        self._bd_tree.tag_configure("odd", background=BG_SUBTLE)
        self._bd_tree.tag_configure("even", background=BG_SURFACE)

        bd_scroll = ttk.Scrollbar(
            table_wrap,
            orient="vertical",
            command=self._bd_tree.yview,
            style="Clean.Vertical.TScrollbar",
        )
        self._bd_tree.configure(yscrollcommand=bd_scroll.set)
        self._bd_tree.pack(side="left", fill="both", expand=True)
        bd_scroll.pack(side="right", fill="y")

    def _resize_breakdown_columns(self, event: Any) -> None:
        avail = max(360, event.width - 4)
        for col_id, _label, weight, minw, _anchor in self._bd_col_specs:
            self._bd_tree.column(col_id, width=max(minw, int(avail * weight)))

    def _build_index_info_view(self) -> None:
        self._index_info_view = tk.Frame(self._right_content, bg=BG_SURFACE)

        canvas = tk.Canvas(self._index_info_view, bg=BG_SURFACE, bd=0, highlightthickness=0)
        scroll = ttk.Scrollbar(
            self._index_info_view,
            orient="vertical",
            command=canvas.yview,
            style="Clean.Vertical.TScrollbar",
        )
        self._index_info_inner = tk.Frame(canvas, bg=BG_SURFACE, padx=24, pady=20)
        win_id = canvas.create_window((0, 0), window=self._index_info_inner, anchor="nw")
        canvas.configure(yscrollcommand=scroll.set)

        canvas.pack(side="left", fill="both", expand=True)
        scroll.pack(side="right", fill="y")

        self._index_info_inner.bind(
            "<Configure>",
            lambda _e: canvas.configure(scrollregion=canvas.bbox("all")),
        )
        canvas.bind("<Configure>", lambda e: canvas.itemconfigure(win_id, width=e.width))
        self._index_info_canvas = canvas

    def _build_test_suite_view(self) -> None:
        self._test_view = tk.Frame(self._right_content, bg=BG_SURFACE)

        banner_wrap = tk.Frame(self._test_view, bg=BG_SURFACE, padx=22, pady=16)
        banner_wrap.pack(fill="x")

        self._test_banner = tk.Frame(
            banner_wrap,
            bg=BG_PASS,
            bd=0,
            highlightthickness=1,
            highlightbackground=BORDER_PASS,
            padx=14,
            pady=10,
        )
        self._test_banner.pack(fill="x")

        self._test_banner_title = tk.Label(
            self._test_banner,
            text="",
            font=self._fonts.body_bold,
            bg=BG_PASS,
            fg=INK_PASS,
        )
        self._test_banner_title.pack(side="left")

        UIButton(
            self._test_banner,
            text="Run again",
            command=lambda: self._open_standard_tests(force_rerun=True),
            font=self._fonts.caption_bold,
            variant="secondary",
            padx=10,
            pady=3,
        ).pack(side="right")

        self._test_banner_meta = tk.Label(
            self._test_banner,
            text="",
            font=self._fonts.small,
            bg=BG_PASS,
            fg=INK_SECONDARY,
            padx=12,
        )
        self._test_banner_meta.pack(side="right")

        table_wrap = tk.Frame(self._test_view, bg=BG_SURFACE, padx=22)
        table_wrap.pack(fill="both", expand=True, pady=(0, 16))

        cols = ("status", "category", "input", "actual", "time")
        self._test_tree = ttk.Treeview(
            table_wrap,
            columns=cols,
            show="headings",
            style="Clean.Treeview",
            selectmode="browse",
        )
        self._test_col_specs = [
            ("status", "Status", 0.09, 52, "center"),
            ("category", "Category", 0.18, 92, "w"),
            ("input", "Input", 0.17, 88, "w"),
            ("actual", "Result", 0.44, 160, "w"),
            ("time", "Time", 0.12, 64, "e"),
        ]
        for col_id, label, _weight, minw, anchor in self._test_col_specs:
            self._test_tree.heading(col_id, text=label, anchor=anchor)
            self._test_tree.column(col_id, width=minw, minwidth=minw, anchor=anchor, stretch=True)

        self._test_tree.bind("<Configure>", self._resize_test_columns)
        self._test_tree.tag_configure("pass_even", background=BG_SURFACE, foreground=INK_PRIMARY)
        self._test_tree.tag_configure("pass_odd", background=BG_SUBTLE, foreground=INK_PRIMARY)
        self._test_tree.tag_configure("fail", background=BG_FAIL, foreground=INK_FAIL)

        t_scroll = ttk.Scrollbar(
            table_wrap,
            orient="vertical",
            command=self._test_tree.yview,
            style="Clean.Vertical.TScrollbar",
        )
        self._test_tree.configure(yscrollcommand=t_scroll.set)
        self._test_tree.pack(side="left", fill="both", expand=True)
        t_scroll.pack(side="right", fill="y")

    def _resize_test_columns(self, event: Any) -> None:
        avail = max(380, event.width - 4)
        for col_id, _label, weight, minw, _anchor in self._test_col_specs:
            self._test_tree.column(col_id, width=max(minw, int(avail * weight)))

    def _build_status_bar(self) -> None:
        bar_wrap = tk.Frame(self._root, bg=BG_SURFACE)
        bar_wrap.pack(fill="x", side="bottom")
        tk.Frame(bar_wrap, bg=BORDER_LIGHT, height=1).pack(fill="x")

        bar = tk.Frame(bar_wrap, bg=BG_SURFACE, padx=22, pady=6)
        bar.pack(fill="x")

        tk.Label(
            bar,
            text="●",
            font=(self._fonts.sans, 7),
            bg=BG_SURFACE,
            fg=TEAL,
            padx=4,
        ).pack(side="left")

        self._status_left = tk.Label(
            bar,
            text="Ready",
            font=self._fonts.caption,
            bg=BG_SURFACE,
            fg=INK_MUTED,
        )
        self._status_left.pack(side="left")

        tk.Label(
            bar,
            text="Ctrl+K to focus search  ·  ↑↓ and Tab for suggestions",
            font=self._fonts.caption,
            bg=BG_SURFACE,
            fg=INK_MUTED,
        ).pack(side="right")

    def _build_autocomplete_dropdown(self) -> None:
        self._ac_dropdown = tk.Frame(
            self._root,
            bg=BG_SURFACE,
            bd=0,
            highlightthickness=1,
            highlightbackground=BORDER_INPUT,
        )

        self._ac_list_frame = tk.Frame(self._ac_dropdown, bg=BG_SURFACE, pady=4)
        self._ac_list_frame.pack(fill="x")

        for idx in range(self.AUTOCOMPLETE_MAX_ROWS):
            row = tk.Frame(self._ac_list_frame, bg=BG_SURFACE, cursor="hand2")
            bar = tk.Frame(row, bg=BG_SURFACE, width=3)
            bar.pack(side="left", fill="y")

            word_lbl = tk.Label(
                row,
                text="",
                font=self._fonts.body,
                bg=BG_SURFACE,
                fg=INK_PRIMARY,
                padx=14,
                pady=7,
                anchor="w",
                cursor="hand2",
            )
            word_lbl.pack(side="left", fill="x", expand=True)

            freq_lbl = tk.Label(
                row,
                text="",
                font=self._fonts.caption,
                bg=BG_SURFACE,
                fg=INK_MUTED,
                padx=14,
                pady=7,
                cursor="hand2",
            )
            freq_lbl.pack(side="right")

            for w in (row, bar, word_lbl, freq_lbl):
                w.bind(
                    "<Button-1>",
                    lambda _e, row_idx=idx: self._on_autocomplete_row_click(row_idx),
                )
                w.bind(
                    "<Enter>",
                    lambda _e, row_idx=idx: self._on_autocomplete_row_hover(row_idx),
                )

            self._ac_rows.append((row, bar, word_lbl, freq_lbl))

        # Quiet footer strip inside dropdown
        tk.Frame(self._ac_dropdown, bg=BORDER_LIGHT, height=1).pack(fill="x")
        ac_foot = tk.Frame(self._ac_dropdown, bg=BG_SUBTLE, padx=14, pady=5)
        ac_foot.pack(fill="x")

        self._ac_foot_left = tk.Label(
            ac_foot,
            text="",
            font=self._fonts.caption,
            bg=BG_SUBTLE,
            fg=INK_MUTED,
        )
        self._ac_foot_left.pack(side="left")

        self._ac_foot_right = tk.Label(
            ac_foot,
            text="↑↓ navigate · Tab complete · Enter search",
            font=self._fonts.caption,
            bg=BG_SUBTLE,
            fg=INK_MUTED,
        )
        self._ac_foot_right.pack(side="right")

    # -----------------------------------------------------------------------
    # Global Shortcuts & Responsive Scrolling
    # -----------------------------------------------------------------------
    def _bind_global_shortcuts(self) -> None:
        self._root.bind("<Control-k>", lambda _e: self._focus_search_box())
        self._root.bind("<Control-l>", lambda _e: self._focus_search_box())
        self._root.bind("<Button-1>", self._on_global_click)
        self._root.bind("<Configure>", self._on_root_configure)
        self._root.bind_all("<MouseWheel>", self._on_global_mousewheel)
        self._root.bind_all("<Button-4>", self._on_global_mousewheel)
        self._root.bind_all("<Button-5>", self._on_global_mousewheel)

    def _is_descendant(self, widget: Any, ancestor: tk.Widget) -> bool:
        if widget is None:
            return False
        try:
            return str(widget) == str(ancestor) or str(widget).startswith(str(ancestor) + ".")
        except Exception:
            return False

    def _on_global_mousewheel(self, event: Any) -> None:
        widget = self._root.winfo_containing(event.x_root, event.y_root)
        if widget is None:
            return
        if self._is_descendant(widget, self._left_pane):
            delta = -2 if (event.num == 4 or event.delta > 0) else 2
            self._results_canvas.yview_scroll(delta, "units")
        elif self._right_view == "index_info" and self._is_descendant(widget, self._index_info_view):
            delta = -2 if (event.num == 4 or event.delta > 0) else 2
            self._index_info_canvas.yview_scroll(delta, "units")

    def _on_results_canvas_configure(self, event: Any) -> None:
        self._results_canvas.itemconfigure(self._results_window_id, width=event.width)
        new_wrap = max(200, event.width - 44)
        if abs(new_wrap - self._results_wrap_width) >= 12:
            self._results_wrap_width = new_wrap
            for lbl in list(self._wrap_labels):
                if lbl.winfo_exists():
                    lbl.configure(wraplength=new_wrap)

    def _on_root_configure(self, event: Any) -> None:
        if event.widget is not self._root:
            return
        size = (event.width, event.height)
        if size != self._last_root_size:
            self._last_root_size = size
            if self._ac_visible:
                self._hide_autocomplete()

    def _focus_search_box(self) -> str:
        self._search_entry.focus_set()
        self._search_entry.selection_range(0, "end")
        return "break"

    def _on_global_click(self, event: Any) -> None:
        widget = event.widget
        if widget is not self._search_entry and not self._is_descendant(
            widget, self._ac_dropdown
        ):
            self._hide_autocomplete()

    def _on_entry_focus_in(self, _event: Any) -> None:
        self._input_border.configure(highlightbackground=ACCENT, highlightthickness=2)

    def _on_entry_focus_out(self, _event: Any) -> None:
        self._input_border.configure(highlightbackground=BORDER_INPUT, highlightthickness=1)
        self._cancel_autocomplete_timer()

    def _sync_input_decorations(self) -> None:
        has_text = bool(self._query_var.get())
        if has_text:
            self._placeholder_lbl.place_forget()
            if not self._clear_btn.winfo_ismapped():
                self._clear_btn.pack(side="right")
        else:
            self._placeholder_lbl.place(x=2, rely=0.5, anchor="w")
            if self._clear_btn.winfo_ismapped():
                self._clear_btn.pack_forget()

    # -----------------------------------------------------------------------
    # Initial Load & View Switching
    # -----------------------------------------------------------------------
    def _load_initial_corpus(self) -> None:
        self._set_right_view("document")
        self._render_results_list(None)
        docs = self._container.state.inverted_index.all_documents()
        if docs:
            self._select_document(docs[0].doc_id)

        if self._stats:
            self._status_left.configure(
                text=(
                    f"Ready · {self._stats.document_count} documents indexed in "
                    f"{self._stats.index_build_ms:.1f} ms"
                )
            )

    def _set_right_view(self, view: str) -> None:
        self._right_view = view

        for frame in (
            self._doc_view,
            self._breakdown_view,
            self._index_info_view,
            self._test_view,
        ):
            frame.pack_forget()

        is_tool = view in ("index_info", "tests")
        self._index_info_btn.set_active(view == "index_info")
        self._test_cases_btn.set_active(view == "tests")

        if is_tool:
            self._tabs_frame.pack_forget()
            self._right_header_meta.pack_forget()
            self._tool_header_frame.pack(side="left")
            self._back_to_doc_btn.pack(side="right", pady=7)
            if view == "index_info":
                self._tool_title_lbl.configure(text="Index Information")
                self._index_info_view.pack(fill="both", expand=True)
            else:
                self._tool_title_lbl.configure(text="Standard Test Cases")
                self._test_view.pack(fill="both", expand=True)
        else:
            self._tool_header_frame.pack_forget()
            self._back_to_doc_btn.pack_forget()
            self._tabs_frame.pack(side="left")
            self._right_header_meta.pack(side="right", pady=10)
            self._refresh_tab_styles()
            if view == "document":
                self._doc_view.pack(fill="both", expand=True)
            else:
                self._breakdown_view.pack(fill="both", expand=True)

    def _refresh_tab_styles(self) -> None:
        doc_active = self._right_view == "document"
        self._tab_doc_lbl.configure(
            fg=BRAND_NAVY if doc_active else INK_MUTED,
            font=self._fonts.small_bold if doc_active else self._fonts.small,
        )
        self._tab_doc_bar.set_solid(None if doc_active else BG_SUBTLE)

        bd_active = self._right_view == "breakdown"
        self._tab_score_lbl.configure(
            fg=BRAND_NAVY if bd_active else INK_MUTED,
            font=self._fonts.small_bold if bd_active else self._fonts.small,
        )
        self._tab_score_bar.set_solid(None if bd_active else BG_SUBTLE)

    def _switch_mode(self, mode: RankingMode) -> None:
        self._current_mode = mode
        if self._query_var.get().strip():
            self._execute_search()
        elif self._selected_doc_id:
            self._select_document(self._selected_doc_id)

    def _load_preset_and_search(self, query_text: str) -> None:
        self._suppress_autocomplete = True
        self._query_var.set(query_text)
        self._sync_input_decorations()
        self._search_entry.focus_set()
        self._search_entry.icursor("end")
        self._hide_autocomplete()
        self._execute_search()
        self._suppress_autocomplete = False

    def _clear_search(self) -> None:
        self._suppress_autocomplete = True
        self._query_var.set("")
        self._sync_input_decorations()
        self._suppress_autocomplete = False
        self._last_query = ""
        self._hide_autocomplete()
        self._autocorrect_banner.pack_forget()
        self._current_hits = []
        self._render_results_list(None)
        docs = self._container.state.inverted_index.all_documents()
        if docs:
            self._select_document(docs[0].doc_id)
        if self._stats:
            self._status_left.configure(
                text=f"Showing all {self._stats.document_count} indexed documents"
            )
        self._search_entry.focus_set()

    # -----------------------------------------------------------------------
    # Debounced Live Autocomplete
    # -----------------------------------------------------------------------
    @staticmethod
    def _extract_trailing_prefix(raw: str) -> str:
        if not raw or not raw[-1].isalnum():
            return ""
        idx = len(raw) - 1
        while idx >= 0 and raw[idx].isalnum():
            idx -= 1
        return raw[idx + 1 :]

    def _cancel_autocomplete_timer(self) -> None:
        if self._ac_after_id is not None:
            try:
                self._root.after_cancel(self._ac_after_id)
            except tk.TclError:
                pass
            self._ac_after_id = None

    def _on_query_changed(self, *_args: Any) -> None:
        self._sync_input_decorations()
        if self._suppress_autocomplete:
            return
        self._cancel_autocomplete_timer()
        if self._ac_visible:
            self._ac_suggestions = []
            self._ac_selected_idx = -1
            self._ac_dropdown.place_forget()
            self._ac_visible = False

        raw = self._query_var.get()
        trailing = self._extract_trailing_prefix(raw)
        if len(trailing) < self.AUTOCOMPLETE_MIN_PREFIX_LEN:
            return
        self._ac_after_id = self._root.after(
            self.AUTOCOMPLETE_DEBOUNCE_MS,
            self._run_debounced_autocomplete,
        )

    def _run_debounced_autocomplete(self) -> None:
        self._ac_after_id = None
        if self._suppress_autocomplete:
            return
        if self._root.winfo_viewable() and self._root.focus_get() is not self._search_entry:
            return

        raw = self._query_var.get()
        trailing = self._extract_trailing_prefix(raw)
        if len(trailing) < self.AUTOCOMPLETE_MIN_PREFIX_LEN:
            self._hide_autocomplete()
            return

        res = self._mediator.send(
            AutocompleteQuery(raw_input=raw, limit=self.AUTOCOMPLETE_MAX_ROWS)
        )
        if not res.is_success or res.value is None or not res.value.suggestions:
            self._hide_autocomplete()
            return

        suggestions = list(res.value.suggestions)
        if (
            len(suggestions) == 1
            and suggestions[0].completed_query.lower() == raw.lower()
        ):
            self._hide_autocomplete()
            return

        self._ac_suggestions = suggestions
        self._ac_selected_idx = 0
        self._ac_active_prefix = res.value.active_prefix
        self._ac_latency_ms = res.value.latency_ms
        self._render_autocomplete_dropdown()

    def _on_autocomplete_row_click(self, row_idx: int) -> None:
        if 0 <= row_idx < len(self._ac_suggestions):
            self._accept_autocomplete(self._ac_suggestions[row_idx], execute_now=True)

    def _on_autocomplete_row_hover(self, row_idx: int) -> None:
        if 0 <= row_idx < len(self._ac_suggestions) and row_idx != self._ac_selected_idx:
            self._ac_selected_idx = row_idx
            self._refresh_autocomplete_highlight()

    def _render_autocomplete_dropdown(self) -> None:
        self._ac_foot_left.configure(
            text=f'Suggestions for "{self._ac_active_prefix}" ({self._ac_latency_ms:.2f} ms)'
        )

        count = len(self._ac_suggestions)
        for idx, (row, _bar, word_lbl, freq_lbl) in enumerate(self._ac_rows):
            if idx < count:
                item = self._ac_suggestions[idx]
                word_lbl.configure(text=item.completed_query)
                suffix = "occurrence" if item.frequency == 1 else "occurrences"
                freq_lbl.configure(text=f"{item.frequency} {suffix}")
                if not row.winfo_ismapped():
                    row.pack(fill="x")
            else:
                row.pack_forget()

        self._refresh_autocomplete_highlight()

        bw = self._input_border.winfo_width()
        if bw <= 1:
            return
        bx = self._input_border.winfo_rootx() - self._root.winfo_rootx()
        by = (
            self._input_border.winfo_rooty()
            - self._root.winfo_rooty()
            + self._input_border.winfo_height()
            + 3
        )
        self._ac_dropdown.place(x=bx, y=by, width=bw)
        self._ac_dropdown.lift()
        self._ac_visible = True

    def _refresh_autocomplete_highlight(self) -> None:
        count = len(self._ac_suggestions)
        for idx in range(count):
            row, bar, word_lbl, freq_lbl = self._ac_rows[idx]
            selected = idx == self._ac_selected_idx
            row_bg = BG_SELECTED if selected else BG_SURFACE
            bar_col = ACCENT if selected else BG_SURFACE
            row.configure(bg=row_bg)
            bar.configure(bg=bar_col)
            word_lbl.configure(
                bg=row_bg,
                fg=ACCENT_TEXT if selected else INK_PRIMARY,
                font=self._fonts.body_bold if selected else self._fonts.body,
            )
            freq_lbl.configure(
                bg=row_bg,
                fg=ACCENT_TEXT if selected else INK_MUTED,
            )

    def _hide_autocomplete(self) -> None:
        self._cancel_autocomplete_timer()
        self._ac_suggestions = []
        self._ac_selected_idx = -1
        if self._ac_visible:
            self._ac_dropdown.place_forget()
            self._ac_visible = False

    def _on_arrow_down(self, _event: Any) -> str | None:
        if not self._ac_visible or not self._ac_suggestions:
            return None
        self._ac_selected_idx = (self._ac_selected_idx + 1) % len(self._ac_suggestions)
        self._refresh_autocomplete_highlight()
        return "break"

    def _on_arrow_up(self, _event: Any) -> str | None:
        if not self._ac_visible or not self._ac_suggestions:
            return None
        self._ac_selected_idx = (self._ac_selected_idx - 1) % len(self._ac_suggestions)
        self._refresh_autocomplete_highlight()
        return "break"

    def _on_tab_complete(self, _event: Any) -> str:
        if self._ac_suggestions:
            idx = max(0, self._ac_selected_idx)
            self._accept_autocomplete(self._ac_suggestions[idx], execute_now=False)
        return "break"

    def _on_enter_pressed(self, _event: Any) -> str:
        self._hide_autocomplete()
        self._execute_search()
        return "break"

    def _accept_autocomplete(
        self,
        suggestion: AutocompleteSuggestionDTO,
        execute_now: bool,
    ) -> None:
        self._suppress_autocomplete = True
        self._query_var.set(suggestion.completed_query)
        self._sync_input_decorations()
        self._search_entry.icursor("end")
        self._hide_autocomplete()
        self._suppress_autocomplete = False
        if execute_now:
            self._execute_search()

    def _apply_autocorrect(self) -> None:
        if not self._suggested_correction:
            return
        self._suppress_autocomplete = True
        self._query_var.set(self._suggested_correction)
        self._sync_input_decorations()
        self._search_entry.icursor("end")
        self._suppress_autocomplete = False
        self._execute_search()

    # -----------------------------------------------------------------------
    # Search Execution & Results Rendering
    # -----------------------------------------------------------------------
    def _execute_search(self) -> None:
        self._hide_autocomplete()
        raw_query = self._query_var.get().strip()
        self._last_query = raw_query

        if not raw_query:
            self._autocorrect_banner.pack_forget()
            self._current_hits = []
            self._render_results_list(None)
            docs = self._container.state.inverted_index.all_documents()
            if docs:
                self._select_document(docs[0].doc_id)
            return

        res = self._mediator.send(
            UnifiedSearchQuery(
                SearchRequest(
                    query=raw_query,
                    mode=self._current_mode,
                    page=1,
                    page_size=30,
                )
            )
        )
        if not res.is_success or res.value is None:
            self._results_title_lbl.configure(text="Search Error")
            self._results_meta_lbl.configure(text=res.error or "Request failed", fg=INK_FAIL)
            self._status_left.configure(text=f"Error: {res.error or 'Search failed'}")
            return

        payload = res.value
        self._update_autocorrect_banner(payload)
        self._render_results_list(payload)

        count = payload.results.total_count
        noun = "result" if count == 1 else "results"
        self._status_left.configure(
            text=(
                f'{count} {noun} for "{raw_query}" using '
                f"{RANKING_DESCRIPTIONS[payload.mode]} ({payload.latency_ms:.2f} ms)"
            )
        )

        if payload.results.items:
            if self._right_view in ("index_info", "tests"):
                self._set_right_view("document")
            self._select_document(payload.results.items[0].doc_id)
        else:
            self._render_no_hits_view(payload)

    def _update_autocorrect_banner(self, payload: SearchResponseDTO) -> None:
        ac = payload.autocorrect
        if ac.has_correction:
            self._suggested_correction = ac.suggested_query
            self._ac_suggestion_lbl.configure(text=ac.suggested_query)
            changes = ", ".join(
                f"{c.original_token} → {c.corrected_token}" for c in ac.corrections
            )
            self._ac_meta_lbl.configure(text=f"({changes})")
            self._autocorrect_banner.pack(fill="x", pady=(10, 0))
        else:
            self._suggested_correction = ""
            self._autocorrect_banner.pack_forget()

    def _render_results_list(self, payload: SearchResponseDTO | None) -> None:
        self._list_rows.clear()
        self._wrap_labels.clear()
        for child in self._results_inner.winfo_children():
            child.destroy()

        if payload is None:
            docs = self._container.state.inverted_index.all_documents()
            self._results_title_lbl.configure(text=f"All Documents ({len(docs)})")
            self._results_meta_lbl.configure(text="Click a document to read", fg=INK_MUTED)
            self._render_corpus_list(docs)
            self._results_canvas.yview_moveto(0.0)
            return

        hits = list(payload.results.items)
        self._current_hits = hits
        noun = "Result" if payload.results.total_count == 1 else "Results"
        self._results_title_lbl.configure(text=f"{payload.results.total_count} {noun}")
        self._results_meta_lbl.configure(
            text=f"{payload.latency_ms:.2f} ms · {RANKING_LABELS[payload.mode]}",
            fg=TEAL_TEXT,
        )

        if not hits:
            empty = tk.Frame(self._results_inner, bg=BG_SURFACE, padx=20, pady=36)
            empty.pack(fill="x")
            tk.Label(
                empty,
                text="No matching documents",
                font=self._fonts.section_title,
                bg=BG_SURFACE,
                fg=INK_PRIMARY,
                anchor="w",
            ).pack(anchor="w")

            hint = (
                f'Try searching for "{payload.autocorrect.suggested_query}" using the suggestion above.'
                if payload.autocorrect.has_correction
                else "Try different keywords or check your spelling."
            )
            hint_lbl = tk.Label(
                empty,
                text=hint,
                font=self._fonts.small,
                bg=BG_SURFACE,
                fg=INK_SECONDARY,
                justify="left",
                anchor="w",
                wraplength=self._results_wrap_width,
                pady=6,
            )
            hint_lbl.pack(anchor="w")
            self._wrap_labels.append(hint_lbl)
            return

        for idx, hit in enumerate(hits):
            self._create_hit_row(hit, show_divider=(idx > 0))

        self._results_canvas.yview_moveto(0.0)

    def _render_corpus_list(self, docs: list[Any]) -> None:
        for idx, doc in enumerate(docs):
            if idx > 0:
                tk.Frame(self._results_inner, bg="#EEF0F4", height=1).pack(
                    fill="x", padx=14
                )

            row = tk.Frame(self._results_inner, bg=BG_SURFACE, cursor="hand2")
            row.pack(fill="x")

            accent_bar = GradientBar(
                row,
                ACCENT_GRADIENT_STOPS,
                orient="vertical",
                solid_color=BG_SURFACE,
                width=4,
            )
            accent_bar.pack(side="left", fill="y")

            body = tk.Frame(row, bg=BG_SURFACE, padx=14, pady=10, cursor="hand2")
            body.pack(side="left", fill="both", expand=True)

            title_lbl = tk.Label(
                body,
                text=doc.title,
                font=self._fonts.card_title,
                bg=BG_SURFACE,
                fg=INK_PRIMARY,
                anchor="w",
                justify="left",
                wraplength=self._results_wrap_width,
                cursor="hand2",
            )
            title_lbl.pack(fill="x")
            self._wrap_labels.append(title_lbl)

            sub_lbl = tk.Label(
                body,
                text=f"{doc.doc_id}  ·  {doc.token_count} words",
                font=self._fonts.caption,
                bg=BG_SURFACE,
                fg=INK_MUTED,
                anchor="w",
                cursor="hand2",
            )
            sub_lbl.pack(fill="x", pady=(3, 0))

            bg_widgets = [row, body, title_lbl, sub_lbl]
            self._list_rows[doc.doc_id] = {
                "accent": accent_bar,
                "bg_widgets": bg_widgets,
                "title": title_lbl,
            }

            for w in (row, accent_bar, body, title_lbl, sub_lbl):
                w.bind("<Button-1>", lambda _e, d_id=doc.doc_id: self._select_document(d_id))
                w.bind("<Enter>", lambda _e, d_id=doc.doc_id: self._set_row_hover(d_id, True))
                w.bind("<Leave>", lambda _e, d_id=doc.doc_id: self._set_row_hover(d_id, False))

    def _create_hit_row(self, hit: SearchHitDTO, *, show_divider: bool) -> None:
        if show_divider:
            tk.Frame(self._results_inner, bg="#EEF0F4", height=1).pack(fill="x", padx=14)

        row = tk.Frame(self._results_inner, bg=BG_SURFACE, cursor="hand2")
        row.pack(fill="x")

        accent_bar = GradientBar(
            row,
            ACCENT_GRADIENT_STOPS,
            orient="vertical",
            solid_color=BG_SURFACE,
            width=4,
        )
        accent_bar.pack(side="left", fill="y")

        body = tk.Frame(row, bg=BG_SURFACE, padx=14, pady=12, cursor="hand2")
        body.pack(side="left", fill="both", expand=True)

        # Top row: rank + title + clean score pill
        top_row = tk.Frame(body, bg=BG_SURFACE, cursor="hand2")
        top_row.pack(fill="x")

        rank_lbl = tk.Label(
            top_row,
            text=f"{hit.rank}.",
            font=self._fonts.small_bold,
            bg=BG_SURFACE,
            fg=ACCENT if hit.rank == 1 else TEAL_TEXT,
            cursor="hand2",
        )
        rank_lbl.pack(side="left", anchor="n", padx=(0, 6))

        score_bg = ACCENT_SOFT if hit.rank == 1 else TEAL_SOFT
        score_fg = ACCENT_TEXT if hit.rank == 1 else TEAL_TEXT
        score_border = "#BFDBFE" if hit.rank == 1 else TEAL_BORDER
        score_wrap = tk.Frame(
            top_row,
            bg=score_bg,
            highlightthickness=1,
            highlightbackground=score_border,
            cursor="hand2",
        )
        score_wrap.pack(side="right", anchor="n", padx=(8, 0))
        score_pill = tk.Label(
            score_wrap,
            text=f"{hit.score:.4f}",
            font=self._fonts.mono_caption,
            bg=score_bg,
            fg=score_fg,
            padx=6,
            pady=1,
            cursor="hand2",
        )
        score_pill.pack()

        title_lbl = tk.Label(
            top_row,
            text=hit.title,
            font=self._fonts.card_title,
            bg=BG_SURFACE,
            fg=INK_PRIMARY,
            anchor="w",
            justify="left",
            wraplength=max(160, self._results_wrap_width - 80),
            cursor="hand2",
        )
        title_lbl.pack(side="left", fill="x", expand=True)
        self._wrap_labels.append(title_lbl)

        # Snippet
        snip_lbl = tk.Label(
            body,
            text=hit.snippet,
            font=self._fonts.small,
            bg=BG_SURFACE,
            fg=INK_SECONDARY,
            anchor="w",
            justify="left",
            wraplength=self._results_wrap_width,
            cursor="hand2",
        )
        snip_lbl.pack(fill="x", pady=(5, 7))
        self._wrap_labels.append(snip_lbl)

        # Bottom quiet metadata row (teal matched term pills + word count)
        meta_row = tk.Frame(body, bg=BG_SURFACE, cursor="hand2")
        meta_row.pack(fill="x")

        clickable_widgets: list[tk.Widget] = [
            row,
            accent_bar,
            body,
            top_row,
            rank_lbl,
            title_lbl,
            score_wrap,
            score_pill,
            snip_lbl,
            meta_row,
        ]
        bg_widgets: list[tk.Widget] = [row, body, top_row, rank_lbl, title_lbl, snip_lbl, meta_row]

        for term in hit.matched_terms[:4]:
            tag_wrap = tk.Frame(
                meta_row,
                bg=TEAL_SOFT,
                highlightthickness=1,
                highlightbackground=TEAL_BORDER,
                cursor="hand2",
            )
            tag_wrap.pack(side="left", padx=(0, 5))
            tag = tk.Label(
                tag_wrap,
                text=term,
                font=self._fonts.caption,
                bg=TEAL_SOFT,
                fg=TEAL_TEXT,
                padx=6,
                pady=1,
                cursor="hand2",
            )
            tag.pack()
            clickable_widgets.extend((tag_wrap, tag))

        words_lbl = tk.Label(
            meta_row,
            text=f"{hit.token_count} words",
            font=self._fonts.caption,
            bg=BG_SURFACE,
            fg=INK_MUTED,
            cursor="hand2",
        )
        words_lbl.pack(side="right")
        clickable_widgets.append(words_lbl)
        bg_widgets.append(words_lbl)

        self._list_rows[hit.doc_id] = {
            "accent": accent_bar,
            "bg_widgets": bg_widgets,
            "title": title_lbl,
        }

        for w in clickable_widgets:
            w.bind("<Button-1>", lambda _e, d_id=hit.doc_id: self._select_document(d_id))
            w.bind("<Enter>", lambda _e, d_id=hit.doc_id: self._set_row_hover(d_id, True))
            w.bind("<Leave>", lambda _e, d_id=hit.doc_id: self._set_row_hover(d_id, False))

    def _set_row_hover(self, doc_id: str, hovered: bool) -> None:
        if doc_id == self._selected_doc_id:
            return
        info = self._list_rows.get(doc_id)
        if not info:
            return
        bg = BG_HOVER if hovered else BG_SURFACE
        info["accent"].set_solid(bg)
        for w in info["bg_widgets"]:
            w.configure(bg=bg)

    def _refresh_list_selection(self) -> None:
        for doc_id, info in self._list_rows.items():
            selected = doc_id == self._selected_doc_id
            bg = BG_SELECTED if selected else BG_SURFACE
            info["accent"].set_solid(None if selected else BG_SURFACE)
            for w in info["bg_widgets"]:
                w.configure(bg=bg)
            info["title"].configure(fg=ACCENT_TEXT if selected else INK_PRIMARY)

    # -----------------------------------------------------------------------
    # Document Detail & Score Breakdown
    # -----------------------------------------------------------------------
    def _select_document(self, doc_id: str) -> None:
        self._selected_doc_id = doc_id
        self._refresh_list_selection()

        detail_res = self._mediator.send(
            GetDocumentDetailQuery(
                doc_id=doc_id,
                query=self._last_query,
                mode=self._current_mode,
            )
        )
        if not detail_res.is_success or detail_res.value is None:
            return

        self._selected_detail = detail_res.value
        self._render_document_detail(detail_res.value)

        if self._right_view in ("index_info", "tests"):
            self._set_right_view("document")

    def _render_document_detail(self, detail: DocumentDetailDTO) -> None:
        self._right_header_meta.configure(
            text=f"{detail.token_count} words · {detail.unique_token_count} unique"
        )

        # Update Score Breakdown tab caption
        term_count = len(detail.term_breakdown)
        self._tab_score_lbl.configure(
            text=f"Score Breakdown ({term_count})" if term_count else "Score Breakdown"
        )

        # Render article-style document view
        self._doc_text.configure(state="normal")
        self._doc_text.delete("1.0", "end")

        raw = detail.raw_content
        first_nl = raw.find("\n")
        if first_nl > 0:
            title_part = raw[:first_nl].rstrip("\r")
            body_offset = first_nl + 1
            while body_offset < len(raw) and raw[body_offset] in ("\r", "\n"):
                body_offset += 1
            body_part = raw[body_offset:]

            self._doc_text.insert("end", title_part + "\n", "doc_title")
            meta_line = f"{detail.doc_id}  ·  {detail.token_count} words  ·  {detail.unique_token_count} unique terms\n"
            self._doc_text.insert("end", meta_line, "doc_meta")

            body_start_index = self._doc_text.index("end-1c")
            self._doc_text.insert("end", body_part, "doc_body")

            # Apply match highlights across both title and body accurately
            for start_ch, end_ch in detail.highlight_spans:
                if end_ch <= len(title_part):
                    self._doc_text.tag_add(
                        "title_hl", f"1.0+{start_ch}c", f"1.0+{end_ch}c"
                    )
                elif start_ch >= body_offset:
                    rel_s = start_ch - body_offset
                    rel_e = end_ch - body_offset
                    self._doc_text.tag_add(
                        "match_hl",
                        f"{body_start_index}+{rel_s}c",
                        f"{body_start_index}+{rel_e}c",
                    )
        else:
            self._doc_text.insert("end", raw, "doc_body")
            for start_ch, end_ch in detail.highlight_spans:
                self._doc_text.tag_add("match_hl", f"1.0+{start_ch}c", f"1.0+{end_ch}c")

        self._doc_text.see("1.0")
        self._doc_text.configure(state="disabled")

        # Bottom summary strip for active search
        if detail.term_breakdown:
            total = sum(row.term_score for row in detail.term_breakdown)
            n_terms = len(detail.term_breakdown)
            term_word = "term" if n_terms == 1 else "terms"
            self._doc_score_summary.configure(
                text=(
                    f"Matched {n_terms} {term_word}  ·  "
                    f"{RANKING_LABELS[self._current_mode]} base score: {total:.6f}"
                )
            )
            if not self._doc_score_strip.winfo_ismapped():
                self._doc_score_strip.pack(
                    fill="x", side="bottom", before=self._doc_text_area
                )
        else:
            self._doc_score_strip.pack_forget()

        self._render_breakdown_table(detail)

    def _render_breakdown_table(self, detail: DocumentDetailDTO) -> None:
        for item_id in self._bd_tree.get_children():
            self._bd_tree.delete(item_id)

        mode_name = RANKING_DESCRIPTIONS[self._current_mode]
        self._bd_title.configure(text=f"{detail.title}")

        if not detail.term_breakdown:
            self._bd_subtitle.configure(
                text="Enter a search query above to view per-term TF, DF, IDF, score, and token positions."
            )
            self._bd_total_lbl.configure(text="No active query terms for this document.")
            return

        self._bd_subtitle.configure(
            text=f'{detail.doc_id}  ·  Query "{self._last_query}"  ·  {mode_name}'
        )

        total_score = 0.0
        for idx, row in enumerate(detail.term_breakdown):
            total_score += row.term_score
            pos_str = ", ".join(str(p) for p in row.positions[:10])
            if len(row.positions) > 10:
                pos_str += f" (+{len(row.positions) - 10})"
            tag = "odd" if idx % 2 else "even"
            self._bd_tree.insert(
                "",
                "end",
                values=(
                    row.term,
                    row.term_frequency,
                    row.title_frequency,
                    f"{row.normalized_tf:.6f}",
                    row.document_frequency,
                    f"{row.idf:.6f}",
                    f"{row.term_score:.6f}",
                    f"   {pos_str}",
                ),
                tags=(tag,),
            )

        doc_count = self._stats.document_count if self._stats else 30
        self._bd_total_lbl.configure(
            text=f"Base Term Score: {total_score:.6f}   (Corpus N = {doc_count} documents)"
        )

    def _render_no_hits_view(self, payload: SearchResponseDTO) -> None:
        self._selected_doc_id = None
        self._selected_detail = None
        self._set_right_view("document")
        self._right_header_meta.configure(text="0 matches")
        self._tab_score_lbl.configure(text="Score Breakdown")
        self._doc_score_strip.pack_forget()

        self._doc_text.configure(state="normal")
        self._doc_text.delete("1.0", "end")
        self._doc_text.insert("end", "No matching documents found\n", "empty_heading")
        self._doc_text.insert(
            "end",
            f'Your search for "{payload.query}" did not match any document in the index.\n\n',
            "empty_body",
        )
        if payload.autocorrect.has_correction:
            self._doc_text.insert("end", "Suggested correction: ", "empty_body")
            self._doc_text.insert(
                "end", f'"{payload.autocorrect.suggested_query}"\n', "empty_accent"
            )
            self._doc_text.insert(
                "end",
                'Click "Use suggestion" in the banner above to run the corrected search.',
                "empty_body",
            )
        self._doc_text.configure(state="disabled")

        for item_id in self._bd_tree.get_children():
            self._bd_tree.delete(item_id)
        self._bd_title.configure(text="Score Breakdown")
        self._bd_subtitle.configure(text=f'No matches found for "{payload.query}".')
        self._bd_total_lbl.configure(text="")

    # -----------------------------------------------------------------------
    # Index Info & Standard Test Cases Views
    # -----------------------------------------------------------------------
    def _toggle_index_info(self) -> None:
        self._hide_autocomplete()
        if self._right_view == "index_info":
            self._set_right_view("document")
            return

        stats_res = self._mediator.send(GetCorpusStatsQuery())
        if not stats_res.is_success or stats_res.value is None:
            return
        st = stats_res.value
        self._stats = st
        self._populate_index_info(st)
        self._set_right_view("index_info")

    def _populate_index_info(self, st: CorpusStatsDTO) -> None:
        for child in self._index_info_inner.winfo_children():
            child.destroy()

        # 4 clean summary metric cards
        cards_row = tk.Frame(self._index_info_inner, bg=BG_SURFACE)
        cards_row.pack(fill="x", pady=(0, 18))
        for col in range(4):
            cards_row.grid_columnconfigure(col, weight=1, uniform="stat")

        metrics = [
            (str(st.document_count), "Documents", BRAND_NAVY),
            (f"{st.total_tokens:,}", "Total Words", ACCENT),
            (f"{st.vocabulary_size:,}", "Unique Terms", TEAL),
            (f"{st.index_build_ms:.1f} ms", "Index Build", AMBER),
        ]
        for col, (value, label, stripe_color) in enumerate(metrics):
            card = tk.Frame(
                cards_row,
                bg=BG_SURFACE,
                bd=0,
                highlightthickness=1,
                highlightbackground=BORDER_LIGHT,
            )
            card.grid(row=0, column=col, sticky="nsew", padx=(0 if col == 0 else 8, 0))
            tk.Frame(card, bg=stripe_color, height=3).pack(fill="x")
            card_inner = tk.Frame(card, bg=BG_SURFACE, padx=14, pady=12)
            card_inner.pack(fill="both", expand=True)
            tk.Label(
                card_inner,
                text=value,
                font=self._fonts.metric_value,
                bg=BG_SURFACE,
                fg=INK_PRIMARY,
                anchor="w",
            ).pack(anchor="w")
            tk.Label(
                card_inner,
                text=label,
                font=self._fonts.caption,
                bg=BG_SURFACE,
                fg=INK_MUTED,
                anchor="w",
                pady=2,
            ).pack(anchor="w")

        sections = [
            (
                "Positional Inverted Index",
                "Separate-chaining hash table with 64-bit FNV-1a hashing",
                [
                    ("Average Document Length", f"{st.avg_document_length:.1f} words"),
                    ("Hash Bucket Capacity", f"{st.hash_bucket_capacity:,}"),
                    ("Occupied Buckets", f"{st.hash_occupied_buckets:,}"),
                    ("Load Factor", f"{st.hash_load_factor:.4f}"),
                    ("Collision Chains", f"{st.hash_collision_chains} (max length {st.hash_max_chain_length})"),
                ],
            ),
            (
                "Autocomplete Engine",
                "Prefix Trie paired with a Binary Heap for frequency-ranked completions",
                [
                    ("Trie Nodes", f"{st.trie_node_count:,}"),
                    ("Indexed Vocabulary", f"{st.vocabulary_size:,} terms"),
                ],
            ),
            (
                "Autocorrect Engine",
                "Burkhard-Keller metric tree with Wagner-Fischer Levenshtein edit distance",
                [
                    ("BK-Tree Nodes", f"{st.bk_tree_size:,}"),
                    ("Corpus Checksum (SHA-256)", st.corpus_fingerprint[:16]),
                ],
            ),
        ]

        for heading, desc, rows in sections:
            sec = tk.Frame(self._index_info_inner, bg=BG_SURFACE, pady=8)
            sec.pack(fill="x")

            tk.Label(
                sec,
                text=heading,
                font=self._fonts.section_title,
                bg=BG_SURFACE,
                fg=INK_PRIMARY,
                anchor="w",
            ).pack(anchor="w")
            tk.Label(
                sec,
                text=desc,
                font=self._fonts.small,
                bg=BG_SURFACE,
                fg=INK_MUTED,
                anchor="w",
                pady=2,
            ).pack(anchor="w")

            box = tk.Frame(
                sec,
                bg=BG_SURFACE,
                highlightthickness=1,
                highlightbackground=BORDER_LIGHT,
            )
            box.pack(fill="x", pady=(8, 4))

            for r_idx, (k, v) in enumerate(rows):
                if r_idx > 0:
                    tk.Frame(box, bg="#EEF0F4", height=1).pack(fill="x")
                line = tk.Frame(box, bg=BG_SURFACE, padx=14, pady=8)
                line.pack(fill="x")
                tk.Label(
                    line,
                    text=k,
                    font=self._fonts.small,
                    bg=BG_SURFACE,
                    fg=INK_SECONDARY,
                ).pack(side="left")
                tk.Label(
                    line,
                    text=v,
                    font=self._fonts.mono_small,
                    bg=BG_SURFACE,
                    fg=INK_PRIMARY,
                ).pack(side="right")

    def _open_standard_tests(self, *, force_rerun: bool = False) -> None:
        self._hide_autocomplete()
        if self._right_view == "tests" and not force_rerun:
            self._set_right_view("document")
            return

        res = self._mediator.send(RunStandardSuiteQuery())
        if not res.is_success or res.value is None:
            return

        rep = res.value
        self._last_test_report = rep

        banner_bg = BG_PASS if rep.all_passed else BG_FAIL
        banner_border = BORDER_PASS if rep.all_passed else BORDER_FAIL
        banner_fg = INK_PASS if rep.all_passed else INK_FAIL
        status_text = (
            f"All {rep.passed_count} of {rep.total_count} standard test cases passed"
            if rep.all_passed
            else f"{rep.passed_count} of {rep.total_count} test cases passed"
        )

        self._test_banner.configure(
            bg=banner_bg,
            highlightbackground=banner_border,
        )
        self._test_banner_title.configure(text=status_text, bg=banner_bg, fg=banner_fg)
        self._test_banner_meta.configure(
            text=f"{rep.total_duration_ms:.2f} ms",
            bg=banner_bg,
        )

        for item_id in self._test_tree.get_children():
            self._test_tree.delete(item_id)

        cat_short = {
            "SEARCH & RANKING": "Search",
            "AUTOCOMPLETE (TRIE)": "Autocomplete",
            "AUTOCORRECT (BK-TREE + DP)": "Autocorrect",
        }
        for idx, case in enumerate(rep.cases):
            tag = "fail" if not case.passed else ("pass_odd" if idx % 2 else "pass_even")
            friendly_cat = cat_short.get(case.category.upper(), case.category.title())
            self._test_tree.insert(
                "",
                "end",
                values=(
                    "Pass" if case.passed else "Fail",
                    friendly_cat,
                    case.input_text,
                    case.actual,
                    f"{case.latency_ms:.2f} ms",
                ),
                tags=(tag,),
            )

        self._status_left.configure(
            text=f"Verification complete: {rep.passed_count}/{rep.total_count} passed in {rep.total_duration_ms:.2f} ms"
        )
        self._set_right_view("tests")

    def run(self) -> None:
        try:
            self._root.mainloop()
        finally:
            self._container.shutdown()


def launch_desktop_gui(container: ApplicationContainer) -> None:
    app = DocumentSearchApp(container)
    app.run()
