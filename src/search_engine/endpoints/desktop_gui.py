from __future__ import annotations

import tkinter as tk
from typing import Any, Callable

from search_engine.datas.dtos.search_dtos import (
    AutocompleteSuggestionDTO,
    CorpusStatsDTO,
    DocumentDetailDTO,
    RankingMode,
    SearchHitDTO,
    SearchRequest,
    SearchResponseDTO,
    TermContributionDTO,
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

BG_BASE = "#0A0C10"
BG_PANEL = "#0F1319"
BG_ELEVATED = "#141A22"
BG_HOVER = "#1B2330"
BG_SELECTED = "#18202C"
BG_ALERT = "#1A120E"

BORDER_HAIRLINE = "#252D3A"
BORDER_STRONG = "#364152"
ACCENT_ORANGE = "#FF5A1F"
ACCENT_ORANGE_DIM = "#6B2912"
ACCENT_CYAN = "#22D3EE"
ACCENT_EMERALD = "#10B981"
ACCENT_RED = "#EF4444"

INK_PRIMARY = "#E6EDF3"
INK_SECONDARY = "#94A0B0"
INK_MUTED = "#637082"
INK_ON_ACCENT = "#090B0E"

HIGHLIGHT_BG = "#3D2010"
HIGHLIGHT_FG = "#FFB38A"

FONT_SANS = ("DejaVu Sans", 10)
FONT_SANS_BOLD = ("DejaVu Sans", 10, "bold")
FONT_TITLE = ("DejaVu Sans", 12, "bold")
FONT_CARD_TITLE = ("DejaVu Sans", 10, "bold")
FONT_MONO = ("DejaVu Sans Mono", 9)
FONT_MONO_BOLD = ("DejaVu Sans Mono", 9, "bold")
FONT_MONO_SMALL = ("DejaVu Sans Mono", 8)
FONT_INPUT = ("DejaVu Sans Mono", 12)


class SharpButton(tk.Frame):
    def __init__(
        self,
        parent: tk.Widget,
        text: str,
        command: Callable[[], None],
        *,
        primary: bool = False,
        active: bool = False,
        padx: int = 12,
        pady: int = 6,
        font: tuple[Any, ...] = FONT_MONO_BOLD,
    ) -> None:
        self._command = command
        self._primary = primary
        self._active = active
        border_col = ACCENT_ORANGE if (primary or active) else BORDER_STRONG
        super().__init__(
            parent,
            bg=BG_ELEVATED,
            bd=0,
            highlightthickness=1,
            highlightbackground=border_col,
            highlightcolor=border_col,
            cursor="hand2",
        )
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
        self._apply_colors(hovered=False)

        for widget in (self, self._label):
            widget.bind("<Button-1>", self._on_click)
            widget.bind("<Enter>", lambda _e: self._apply_colors(hovered=True))
            widget.bind("<Leave>", lambda _e: self._apply_colors(hovered=False))

    def set_active(self, active: bool) -> None:
        self._active = active
        self._apply_colors(hovered=False)

    def _apply_colors(self, hovered: bool) -> None:
        if self._primary:
            bg = "#FF703D" if hovered else ACCENT_ORANGE
            fg = INK_ON_ACCENT
            border = ACCENT_ORANGE
        elif self._active:
            bg = "#231915" if not hovered else "#2D1F19"
            fg = ACCENT_ORANGE
            border = ACCENT_ORANGE
        else:
            bg = BG_HOVER if hovered else BG_ELEVATED
            fg = INK_PRIMARY if hovered else INK_SECONDARY
            border = ACCENT_ORANGE if hovered else BORDER_STRONG

        self.configure(bg=bg, highlightbackground=border, highlightcolor=border)
        self._label.configure(bg=bg, fg=fg)

    def _on_click(self, _event: Any) -> None:
        self._command()


class SharpSearchApp:
    AUTOCOMPLETE_DEBOUNCE_MS: int = 260
    AUTOCOMPLETE_MIN_PREFIX_LEN: int = 2
    AUTOCOMPLETE_MAX_ROWS: int = 8

    PRESET_QUERIES: tuple[str, ...] = (
        "dijkstra",
        "binary search",
        "cache memory",
        "inverted index",
        "microcontroller",
    )
    PRESET_TYPOS: tuple[str, ...] = (
        "algoritm",
        "dijksta",
        "microcontroler",
        "netwrok",
        "binaary serch",
    )

    def __init__(self, container: ApplicationContainer) -> None:
        self._container = container
        self._mediator = container.mediator

        self._root = tk.Tk()
        self._root.title("DSA Document Search Engine")
        self._root.geometry("1380x860")
        self._root.minsize(1060, 680)
        self._root.configure(bg=BG_BASE)

        self._current_mode: RankingMode = RankingMode.TF_IDF
        self._mode_buttons: dict[RankingMode, SharpButton] = {}
        self._current_hits: list[SearchHitDTO] = []
        self._selected_doc_id: str | None = None
        self._last_query: str = ""
        self._suggested_correction: str = ""
        self._card_frames: dict[str, tk.Frame] = {}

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
        self._show_telemetry_overview()
        self._search_entry.focus_set()

    def _build_layout(self) -> None:
        header = tk.Frame(
            self._root,
            bg=BG_PANEL,
            bd=0,
            highlightthickness=1,
            highlightbackground=BORDER_HAIRLINE,
        )
        header.pack(fill="x", side="top")

        accent_square = tk.Frame(header, bg=ACCENT_ORANGE, width=5, bd=0)
        accent_square.pack(side="left", fill="y")

        title_box = tk.Frame(header, bg=BG_PANEL, padx=16, pady=10)
        title_box.pack(side="left")

        tk.Label(
            title_box,
            text="DSA DOCUMENT SEARCH ENGINE",
            font=FONT_TITLE,
            bg=BG_PANEL,
            fg=INK_PRIMARY,
            anchor="w",
        ).pack(anchor="w")

        stats_text = (
            f"CORPUS: {self._stats.document_count} DOCS  |  "
            f"{self._stats.total_tokens:,} TOKENS  |  "
            f"{self._stats.vocabulary_size:,} UNIQUE VOCAB  |  "
            f"INDEXED IN {self._stats.index_build_ms:.2f} ms"
            if self._stats
            else "CORPUS READY"
        )
        tk.Label(
            title_box,
            text=stats_text,
            font=FONT_MONO_SMALL,
            bg=BG_PANEL,
            fg=INK_SECONDARY,
            anchor="w",
        ).pack(anchor="w", pady=(2, 0))

        controls_box = tk.Frame(header, bg=BG_PANEL, padx=16, pady=10)
        controls_box.pack(side="right")

        tk.Label(
            controls_box,
            text="STRATEGY:",
            font=FONT_MONO_SMALL,
            bg=BG_PANEL,
            fg=INK_MUTED,
            padx=6,
        ).pack(side="left")

        for mode, label in (
            (RankingMode.TF_IDF, "TF-IDF [STD]"),
            (RankingMode.BM25, "OKAPI BM25"),
            (RankingMode.HYBRID, "HYBRID PHRASE"),
        ):
            btn = SharpButton(
                controls_box,
                text=label,
                command=lambda m=mode: self._switch_mode(m),
                active=(mode == self._current_mode),
                padx=10,
                pady=5,
                font=FONT_MONO_SMALL,
            )
            btn.pack(side="left", padx=(0, 4))
            self._mode_buttons[mode] = btn

        tk.Frame(controls_box, bg=BORDER_HAIRLINE, width=1, height=22).pack(
            side="left", padx=10
        )

        SharpButton(
            controls_box,
            text="INDEX STATS",
            command=self._show_telemetry_overview,
            padx=10,
            pady=5,
            font=FONT_MONO_SMALL,
        ).pack(side="left", padx=(0, 6))

        SharpButton(
            controls_box,
            text="RUN TEST CASES",
            command=self._run_standard_verification,
            primary=True,
            padx=12,
            pady=5,
            font=FONT_MONO_SMALL,
        ).pack(side="left")

        self._search_section = tk.Frame(self._root, bg=BG_BASE, padx=18, pady=14)
        self._search_section.pack(fill="x", side="top")

        self._input_border = tk.Frame(
            self._search_section,
            bg=BG_ELEVATED,
            bd=0,
            highlightthickness=1,
            highlightbackground=BORDER_STRONG,
            highlightcolor=ACCENT_ORANGE,
        )
        self._input_border.pack(fill="x")

        prompt_lbl = tk.Label(
            self._input_border,
            text="QUERY >",
            font=FONT_MONO_BOLD,
            bg="#181F2A",
            fg=ACCENT_ORANGE,
            padx=14,
            pady=11,
        )
        prompt_lbl.pack(side="left", fill="y")

        tk.Frame(self._input_border, bg=BORDER_HAIRLINE, width=1).pack(
            side="left", fill="y"
        )

        self._query_var = tk.StringVar()
        self._search_entry = tk.Entry(
            self._input_border,
            textvariable=self._query_var,
            font=FONT_INPUT,
            bg=BG_ELEVATED,
            fg=INK_PRIMARY,
            insertbackground=ACCENT_ORANGE,
            selectbackground=ACCENT_ORANGE_DIM,
            selectforeground=INK_PRIMARY,
            relief="flat",
            bd=0,
            highlightthickness=0,
        )
        self._search_entry.pack(side="left", fill="both", expand=True, padx=12, ipady=8)

        self._search_entry.bind(
            "<FocusIn>",
            lambda _e: self._input_border.configure(highlightbackground=ACCENT_ORANGE),
        )
        self._search_entry.bind(
            "<FocusOut>",
            self._on_entry_focus_out,
        )
        self._query_var.trace_add("write", self._on_query_changed)
        self._search_entry.bind("<Down>", self._on_arrow_down)
        self._search_entry.bind("<Up>", self._on_arrow_up)
        self._search_entry.bind("<Tab>", self._on_tab_complete)
        self._search_entry.bind("<Return>", self._on_enter_pressed)
        self._search_entry.bind("<Escape>", lambda _e: self._hide_autocomplete())

        exec_btn = SharpButton(
            self._input_border,
            text="SEARCH",
            command=self._execute_search,
            primary=True,
            padx=18,
            pady=10,
        )
        exec_btn.pack(side="right")

        clear_btn = SharpButton(
            self._input_border,
            text="CLEAR",
            command=self._clear_search,
            padx=12,
            pady=10,
        )
        clear_btn.pack(side="right")

        preset_bar = tk.Frame(self._search_section, bg=BG_BASE, pady=8)
        preset_bar.pack(fill="x")

        tk.Label(
            preset_bar,
            text="QUERIES:",
            font=FONT_MONO_SMALL,
            bg=BG_BASE,
            fg=INK_MUTED,
        ).pack(side="left", padx=(0, 6))

        for q_preset in self.PRESET_QUERIES:
            SharpButton(
                preset_bar,
                text=q_preset,
                command=lambda q=q_preset: self._load_preset_and_search(q),
                padx=8,
                pady=3,
                font=FONT_MONO_SMALL,
            ).pack(side="left", padx=(0, 4))

        tk.Label(
            preset_bar,
            text="  |  TYPOS:",
            font=FONT_MONO_SMALL,
            bg=BG_BASE,
            fg=INK_MUTED,
        ).pack(side="left", padx=(6, 6))

        for t_preset in self.PRESET_TYPOS:
            SharpButton(
                preset_bar,
                text=t_preset,
                command=lambda t=t_preset: self._load_preset_and_search(t),
                padx=8,
                pady=3,
                font=FONT_MONO_SMALL,
            ).pack(side="left", padx=(0, 4))

        self._autocorrect_banner = tk.Frame(
            self._search_section,
            bg=BG_ALERT,
            bd=0,
            highlightthickness=1,
            highlightbackground=ACCENT_ORANGE,
        )
        tk.Frame(self._autocorrect_banner, bg=ACCENT_ORANGE, width=4).pack(
            side="left", fill="y"
        )
        ac_inner = tk.Frame(self._autocorrect_banner, bg=BG_ALERT, padx=12, pady=8)
        ac_inner.pack(side="left", fill="x", expand=True)

        tk.Label(
            ac_inner,
            text="DID YOU MEAN:",
            font=FONT_MONO_BOLD,
            bg=BG_ALERT,
            fg=INK_SECONDARY,
        ).pack(side="left")

        self._ac_suggestion_lbl = tk.Label(
            ac_inner,
            text="",
            font=("DejaVu Sans Mono", 10, "bold", "underline"),
            bg=BG_ALERT,
            fg=ACCENT_ORANGE,
            padx=8,
            cursor="hand2",
        )
        self._ac_suggestion_lbl.pack(side="left")
        self._ac_suggestion_lbl.bind("<Button-1>", lambda _e: self._apply_autocorrect())

        self._ac_meta_lbl = tk.Label(
            ac_inner,
            text="",
            font=FONT_MONO_SMALL,
            bg=BG_ALERT,
            fg=INK_MUTED,
            padx=6,
        )
        self._ac_meta_lbl.pack(side="left")

        SharpButton(
            ac_inner,
            text="APPLY",
            command=self._apply_autocorrect,
            primary=True,
            padx=10,
            pady=3,
            font=FONT_MONO_SMALL,
        ).pack(side="right")

        workspace = tk.Frame(self._root, bg=BG_BASE, padx=18)
        workspace.pack(fill="both", expand=True, pady=(0, 12))
        workspace.grid_columnconfigure(0, weight=46, uniform="split")
        workspace.grid_columnconfigure(1, weight=54, uniform="split")
        workspace.grid_rowconfigure(0, weight=1)

        left_pane = tk.Frame(
            workspace,
            bg=BG_PANEL,
            bd=0,
            highlightthickness=1,
            highlightbackground=BORDER_HAIRLINE,
        )
        left_pane.grid(row=0, column=0, sticky="nsew", padx=(0, 6))

        left_header = tk.Frame(
            left_pane,
            bg=BG_ELEVATED,
            padx=12,
            pady=8,
            highlightthickness=1,
            highlightbackground=BORDER_HAIRLINE,
        )
        left_header.pack(fill="x")

        tk.Label(
            left_header,
            text="RANKED DOCUMENTS",
            font=FONT_MONO_BOLD,
            bg=BG_ELEVATED,
            fg=INK_PRIMARY,
        ).pack(side="left")

        self._results_telemetry_lbl = tk.Label(
            left_header,
            text="READY",
            font=FONT_MONO_SMALL,
            bg=BG_ELEVATED,
            fg=ACCENT_CYAN,
        )
        self._results_telemetry_lbl.pack(side="right")

        results_body = tk.Frame(left_pane, bg=BG_PANEL)
        results_body.pack(fill="both", expand=True)

        self._results_canvas = tk.Canvas(
            results_body,
            bg=BG_PANEL,
            bd=0,
            highlightthickness=0,
        )
        results_scrollbar = tk.Scrollbar(
            results_body,
            orient="vertical",
            command=self._results_canvas.yview,
            bg=BG_ELEVATED,
            troughcolor=BG_BASE,
            activebackground=ACCENT_ORANGE,
            bd=0,
            relief="flat",
            width=10,
        )
        self._results_inner = tk.Frame(self._results_canvas, bg=BG_PANEL)
        self._results_window_id = self._results_canvas.create_window(
            (0, 0), window=self._results_inner, anchor="nw"
        )
        self._results_canvas.configure(yscrollcommand=results_scrollbar.set)

        self._results_canvas.pack(side="left", fill="both", expand=True)
        results_scrollbar.pack(side="right", fill="y")

        self._results_inner.bind(
            "<Configure>",
            lambda _e: self._results_canvas.configure(
                scrollregion=self._results_canvas.bbox("all")
            ),
        )
        self._results_canvas.bind(
            "<Configure>",
            lambda e: self._results_canvas.itemconfigure(
                self._results_window_id, width=e.width
            ),
        )
        self._bind_mousewheel(self._results_canvas)

        right_pane = tk.Frame(
            workspace,
            bg=BG_PANEL,
            bd=0,
            highlightthickness=1,
            highlightbackground=BORDER_HAIRLINE,
        )
        right_pane.grid(row=0, column=1, sticky="nsew", padx=(6, 0))
        right_pane.grid_rowconfigure(1, weight=58)
        right_pane.grid_rowconfigure(3, weight=42)
        right_pane.grid_columnconfigure(0, weight=1)

        doc_header = tk.Frame(
            right_pane,
            bg=BG_ELEVATED,
            padx=12,
            pady=8,
            highlightthickness=1,
            highlightbackground=BORDER_HAIRLINE,
        )
        doc_header.grid(row=0, column=0, sticky="ew")

        self._doc_header_title = tk.Label(
            doc_header,
            text="DOCUMENT VIEW",
            font=FONT_MONO_BOLD,
            bg=BG_ELEVATED,
            fg=INK_PRIMARY,
        )
        self._doc_header_title.pack(side="left")

        self._doc_header_meta = tk.Label(
            doc_header,
            text="DATASET/DOCS",
            font=FONT_MONO_SMALL,
            bg=BG_ELEVATED,
            fg=INK_SECONDARY,
        )
        self._doc_header_meta.pack(side="right")

        doc_text_frame = tk.Frame(right_pane, bg=BG_PANEL)
        doc_text_frame.grid(row=1, column=0, sticky="nsew")

        self._doc_text = tk.Text(
            doc_text_frame,
            bg=BG_PANEL,
            fg=INK_PRIMARY,
            font=FONT_SANS,
            relief="flat",
            bd=0,
            highlightthickness=0,
            padx=16,
            pady=14,
            wrap="word",
            spacing1=3,
            spacing3=5,
            state="disabled",
            cursor="arrow",
        )
        doc_scroll = tk.Scrollbar(
            doc_text_frame,
            orient="vertical",
            command=self._doc_text.yview,
            bg=BG_ELEVATED,
            troughcolor=BG_BASE,
            activebackground=ACCENT_ORANGE,
            bd=0,
            relief="flat",
            width=10,
        )
        self._doc_text.configure(yscrollcommand=doc_scroll.set)
        self._doc_text.pack(side="left", fill="both", expand=True)
        doc_scroll.pack(side="right", fill="y")

        self._doc_text.tag_configure("doc_title", font=FONT_TITLE, foreground=INK_PRIMARY)
        self._doc_text.tag_configure("doc_meta", font=FONT_MONO_SMALL, foreground=INK_MUTED)
        self._doc_text.tag_configure(
            "match_hl",
            background=HIGHLIGHT_BG,
            foreground=HIGHLIGHT_FG,
            font=FONT_SANS_BOLD,
        )
        self._doc_text.tag_configure("mono_pass", font=FONT_MONO_BOLD, foreground=ACCENT_EMERALD)
        self._doc_text.tag_configure("mono_fail", font=FONT_MONO_BOLD, foreground=ACCENT_RED)
        self._doc_text.tag_configure("mono_head", font=FONT_MONO_BOLD, foreground=ACCENT_ORANGE)
        self._doc_text.tag_configure("mono_body", font=FONT_MONO, foreground=INK_PRIMARY)
        self._doc_text.tag_configure("mono_dim", font=FONT_MONO_SMALL, foreground=INK_SECONDARY)

        math_header = tk.Frame(
            right_pane,
            bg=BG_ELEVATED,
            padx=12,
            pady=7,
            highlightthickness=1,
            highlightbackground=BORDER_HAIRLINE,
        )
        math_header.grid(row=2, column=0, sticky="ew")

        self._math_header_lbl = tk.Label(
            math_header,
            text="TERM SCORE BREAKDOWN",
            font=FONT_MONO_BOLD,
            bg=BG_ELEVATED,
            fg=ACCENT_ORANGE,
        )
        self._math_header_lbl.pack(side="left")

        math_frame = tk.Frame(right_pane, bg=BG_BASE)
        math_frame.grid(row=3, column=0, sticky="nsew")

        self._math_text = tk.Text(
            math_frame,
            bg="#0C1016",
            fg=INK_PRIMARY,
            font=FONT_MONO_SMALL,
            relief="flat",
            bd=0,
            highlightthickness=0,
            padx=14,
            pady=10,
            wrap="none",
            state="disabled",
        )
        self._math_text.pack(fill="both", expand=True)
        self._math_text.tag_configure("tbl_head", foreground=ACCENT_CYAN, font=FONT_MONO_BOLD)
        self._math_text.tag_configure("tbl_row", foreground=INK_PRIMARY, font=FONT_MONO_SMALL)
        self._math_text.tag_configure("tbl_dim", foreground=INK_MUTED, font=FONT_MONO_SMALL)
        self._math_text.tag_configure("tbl_accent", foreground=ACCENT_ORANGE, font=FONT_MONO_BOLD)

        status_bar = tk.Frame(
            self._root,
            bg=BG_PANEL,
            padx=18,
            pady=5,
            highlightthickness=1,
            highlightbackground=BORDER_HAIRLINE,
        )
        status_bar.pack(fill="x", side="bottom")

        self._status_left = tk.Label(
            status_bar,
            text="InvertedIndex · PrefixTrie · BinaryHeap · BKTree · Levenshtein DP · MergeSort",
            font=FONT_MONO_SMALL,
            bg=BG_PANEL,
            fg=INK_MUTED,
        )
        self._status_left.pack(side="left")

        tk.Label(
            status_bar,
            text="[CTRL+K] FOCUS  [UP/DOWN/TAB] AUTOCOMPLETE  [ENTER] SEARCH",
            font=FONT_MONO_SMALL,
            bg=BG_PANEL,
            fg=INK_MUTED,
        ).pack(side="right")

        self._ac_dropdown = tk.Frame(
            self._root,
            bg="#0D1117",
            bd=0,
            highlightthickness=1,
            highlightbackground=ACCENT_ORANGE,
        )
        ac_head = tk.Frame(self._ac_dropdown, bg="#131923", padx=10, pady=4)
        ac_head.pack(fill="x")
        self._ac_head_left = tk.Label(
            ac_head,
            text="",
            font=FONT_MONO_SMALL,
            bg="#131923",
            fg=INK_MUTED,
        )
        self._ac_head_left.pack(side="left")
        self._ac_head_right = tk.Label(
            ac_head,
            text="",
            font=FONT_MONO_SMALL,
            bg="#131923",
            fg=ACCENT_CYAN,
        )
        self._ac_head_right.pack(side="right")

        for idx in range(self.AUTOCOMPLETE_MAX_ROWS):
            row = tk.Frame(self._ac_dropdown, bg="#0D1117", cursor="hand2")
            bar = tk.Frame(row, bg="#0D1117", width=3)
            bar.pack(side="left", fill="y")
            word_lbl = tk.Label(
                row,
                text="",
                font=FONT_MONO,
                bg="#0D1117",
                fg=INK_PRIMARY,
                padx=12,
                pady=6,
                anchor="w",
                cursor="hand2",
            )
            word_lbl.pack(side="left", fill="x", expand=True)
            freq_lbl = tk.Label(
                row,
                text="",
                font=FONT_MONO_SMALL,
                bg="#0D1117",
                fg=INK_SECONDARY,
                padx=12,
                pady=6,
                cursor="hand2",
            )
            freq_lbl.pack(side="right")
            for w in (row, word_lbl, freq_lbl):
                w.bind(
                    "<Button-1>",
                    lambda _e, row_idx=idx: self._on_autocomplete_row_click(row_idx),
                )
            self._ac_rows.append((row, bar, word_lbl, freq_lbl))

    def _bind_global_shortcuts(self) -> None:
        self._root.bind("<Control-k>", lambda _e: self._focus_search_box())
        self._root.bind("<Control-l>", lambda _e: self._focus_search_box())
        self._root.bind("<Button-1>", self._on_global_click)
        self._root.bind("<Configure>", self._on_root_configure)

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
        if widget is not self._search_entry and not str(widget).startswith(
            str(self._ac_dropdown)
        ):
            self._hide_autocomplete()

    def _bind_mousewheel(self, canvas: tk.Canvas) -> None:
        def _on_wheel(event: Any) -> None:
            if event.num == 4 or event.delta > 0:
                canvas.yview_scroll(-2, "units")
            elif event.num == 5 or event.delta < 0:
                canvas.yview_scroll(2, "units")

        canvas.bind("<Enter>", lambda _e: self._attach_wheel(_on_wheel))
        canvas.bind("<Leave>", lambda _e: self._detach_wheel())

    def _attach_wheel(self, handler: Callable[[Any], None]) -> None:
        self._root.bind_all("<MouseWheel>", handler)
        self._root.bind_all("<Button-4>", handler)
        self._root.bind_all("<Button-5>", handler)

    def _detach_wheel(self) -> None:
        self._root.unbind_all("<MouseWheel>")
        self._root.unbind_all("<Button-4>")
        self._root.unbind_all("<Button-5>")

    def _switch_mode(self, mode: RankingMode) -> None:
        self._current_mode = mode
        for m, btn in self._mode_buttons.items():
            btn.set_active(m == mode)
        if self._query_var.get().strip():
            self._execute_search()

    def _load_preset_and_search(self, query_text: str) -> None:
        self._suppress_autocomplete = True
        self._query_var.set(query_text)
        self._search_entry.icursor("end")
        self._hide_autocomplete()
        self._execute_search()
        self._suppress_autocomplete = False

    def _clear_search(self) -> None:
        self._suppress_autocomplete = True
        self._query_var.set("")
        self._suppress_autocomplete = False
        self._hide_autocomplete()
        self._autocorrect_banner.pack_forget()
        self._current_hits = []
        self._render_results_list(None)
        self._show_telemetry_overview()
        self._search_entry.focus_set()

    def _on_entry_focus_out(self, _event: Any) -> None:
        self._input_border.configure(highlightbackground=BORDER_STRONG)
        self._cancel_autocomplete_timer()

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

    def _render_autocomplete_dropdown(self) -> None:
        self._ac_head_left.configure(
            text=f"SUGGESTIONS FOR '{self._ac_active_prefix}'"
        )
        self._ac_head_right.configure(
            text=f"{self._ac_latency_ms:.3f} ms · [TAB] COMPLETE"
        )

        count = len(self._ac_suggestions)
        for idx, (row, _bar, word_lbl, freq_lbl) in enumerate(self._ac_rows):
            if idx < count:
                item = self._ac_suggestions[idx]
                word_lbl.configure(text=item.completed_query)
                freq_lbl.configure(text=f"FREQ: {item.frequency:>2d}")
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
        )
        self._ac_dropdown.place(x=bx, y=by, width=bw)
        self._ac_dropdown.lift()
        self._ac_visible = True

    def _refresh_autocomplete_highlight(self) -> None:
        count = len(self._ac_suggestions)
        for idx in range(count):
            row, bar, word_lbl, freq_lbl = self._ac_rows[idx]
            selected = idx == self._ac_selected_idx
            row_bg = BG_HOVER if selected else "#0D1117"
            bar_col = ACCENT_ORANGE if selected else "#0D1117"
            row.configure(bg=row_bg)
            bar.configure(bg=bar_col)
            word_lbl.configure(
                bg=row_bg,
                fg=ACCENT_ORANGE if selected else INK_PRIMARY,
                font=FONT_MONO_BOLD if selected else FONT_MONO,
            )
            freq_lbl.configure(bg=row_bg)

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
        self._search_entry.icursor("end")
        self._suppress_autocomplete = False
        self._execute_search()

    def _execute_search(self) -> None:
        self._hide_autocomplete()
        raw_query = self._query_var.get().strip()
        self._last_query = raw_query

        if not raw_query:
            self._autocorrect_banner.pack_forget()
            self._render_results_list(None)
            self._show_telemetry_overview()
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
            self._results_telemetry_lbl.configure(
                text=f"ERROR: {res.error}", fg=ACCENT_RED
            )
            return

        payload = res.value
        self._update_autocorrect_banner(payload)
        self._render_results_list(payload)

        if payload.results.items:
            self._select_document(payload.results.items[0].doc_id)
        else:
            self._render_no_hits_inspector(payload)

    def _update_autocorrect_banner(self, payload: SearchResponseDTO) -> None:
        ac = payload.autocorrect
        if ac.has_correction:
            self._suggested_correction = ac.suggested_query
            self._ac_suggestion_lbl.configure(text=ac.suggested_query)
            details = ", ".join(
                f"'{c.original_token}' -> '{c.corrected_token}' [ED:{c.edit_distance}]"
                for c in ac.corrections
            )
            self._ac_meta_lbl.configure(
                text=f"({details}  |  VISITED: {ac.total_nodes_visited}/{ac.vocabulary_size} NODES)"
            )
            self._autocorrect_banner.pack(fill="x", pady=(4, 0))
        else:
            self._suggested_correction = ""
            self._autocorrect_banner.pack_forget()

    def _render_results_list(self, payload: SearchResponseDTO | None) -> None:
        self._card_frames.clear()
        for child in self._results_inner.winfo_children():
            child.destroy()

        if payload is None:
            self._results_telemetry_lbl.configure(
                text="READY", fg=ACCENT_CYAN
            )
            self._render_all_corpus_directory()
            return

        hits = list(payload.results.items)
        self._current_hits = hits
        self._results_telemetry_lbl.configure(
            text=(
                f"{payload.results.total_count} MATCHES  |  "
                f"{payload.latency_ms:.2f} ms  |  "
                f"{payload.mode.value}"
            ),
            fg=ACCENT_CYAN,
        )

        if not hits:
            empty_box = tk.Frame(self._results_inner, bg=BG_PANEL, padx=20, pady=36)
            empty_box.pack(fill="x")
            tk.Label(
                empty_box,
                text="NO MATCHING DOCUMENTS",
                font=FONT_MONO_BOLD,
                bg=BG_PANEL,
                fg=ACCENT_ORANGE,
            ).pack(anchor="w")
            hint = (
                f"Click 'APPLY' above to search '{payload.autocorrect.suggested_query}'."
                if payload.autocorrect.has_correction
                else "No indexed documents matched the query terms."
            )
            tk.Label(
                empty_box,
                text=hint,
                font=FONT_SANS,
                bg=BG_PANEL,
                fg=INK_SECONDARY,
                pady=6,
            ).pack(anchor="w")
            return

        max_score = hits[0].score if hits[0].score > 0 else 1.0
        for hit in hits:
            self._create_hit_card(hit, max_score)

        self._results_canvas.yview_moveto(0.0)

    def _render_all_corpus_directory(self) -> None:
        docs = self._container.state.inverted_index.all_documents()
        for idx, doc in enumerate(docs, start=1):
            row = tk.Frame(
                self._results_inner,
                bg=BG_PANEL,
                bd=0,
                highlightthickness=1,
                highlightbackground=BORDER_HAIRLINE,
                cursor="hand2",
            )
            row.pack(fill="x", padx=8, pady=(6 if idx == 1 else 3, 3))
            self._card_frames[doc.doc_id] = row

            inner = tk.Frame(row, bg=BG_PANEL, padx=10, pady=8, cursor="hand2")
            inner.pack(fill="x")

            top = tk.Frame(inner, bg=BG_PANEL, cursor="hand2")
            top.pack(fill="x")

            tk.Label(
                top,
                text=f"DOC-{idx:02d}",
                font=FONT_MONO_SMALL,
                bg="#18202B",
                fg=INK_SECONDARY,
                padx=6,
                pady=1,
            ).pack(side="left")

            tk.Label(
                top,
                text=doc.title,
                font=FONT_CARD_TITLE,
                bg=BG_PANEL,
                fg=INK_PRIMARY,
                padx=8,
                anchor="w",
            ).pack(side="left", fill="x", expand=True)

            tk.Label(
                top,
                text=f"{doc.token_count} WORDS",
                font=FONT_MONO_SMALL,
                bg=BG_PANEL,
                fg=INK_MUTED,
            ).pack(side="right")

            tk.Label(
                inner,
                text=doc.doc_id,
                font=FONT_MONO_SMALL,
                bg=BG_PANEL,
                fg=INK_MUTED,
                anchor="w",
            ).pack(anchor="w", pady=(3, 0))

            for w in (row, inner, top):
                w.bind(
                    "<Button-1>",
                    lambda _e, d_id=doc.doc_id: self._select_document(d_id),
                )

    def _create_hit_card(self, hit: SearchHitDTO, max_score: float) -> None:
        is_selected = hit.doc_id == self._selected_doc_id
        border_col = ACCENT_ORANGE if is_selected else BORDER_HAIRLINE
        surface = BG_SELECTED if is_selected else BG_PANEL

        card = tk.Frame(
            self._results_inner,
            bg=surface,
            bd=0,
            highlightthickness=1,
            highlightbackground=border_col,
            cursor="hand2",
        )
        card.pack(fill="x", padx=8, pady=(6 if hit.rank == 1 else 3, 3))
        self._card_frames[hit.doc_id] = card

        left_bar = tk.Frame(
            card,
            bg=ACCENT_ORANGE if (is_selected or hit.rank == 1) else BORDER_STRONG,
            width=4,
        )
        left_bar.pack(side="left", fill="y")

        body = tk.Frame(card, bg=surface, padx=12, pady=10, cursor="hand2")
        body.pack(side="left", fill="both", expand=True)

        row1 = tk.Frame(body, bg=surface, cursor="hand2")
        row1.pack(fill="x")

        rank_lbl = tk.Label(
            row1,
            text=f"#{hit.rank:02d}",
            font=FONT_MONO_BOLD,
            bg=ACCENT_ORANGE if hit.rank == 1 else "#1B2330",
            fg=INK_ON_ACCENT if hit.rank == 1 else INK_PRIMARY,
            padx=6,
            pady=1,
        )
        rank_lbl.pack(side="left")

        title_lbl = tk.Label(
            row1,
            text=hit.title,
            font=FONT_CARD_TITLE,
            bg=surface,
            fg=INK_PRIMARY,
            padx=8,
            anchor="w",
        )
        title_lbl.pack(side="left", fill="x", expand=True)

        score_lbl = tk.Label(
            row1,
            text=f"SCORE {hit.score:.6f}",
            font=FONT_MONO_BOLD,
            bg=surface,
            fg=ACCENT_ORANGE if hit.rank == 1 else ACCENT_CYAN,
        )
        score_lbl.pack(side="right")

        row2 = tk.Frame(body, bg=surface, pady=4, cursor="hand2")
        row2.pack(fill="x")

        meta_str = (
            f"{hit.doc_id}  |  MATCHED {len(hit.matched_terms)}/{hit.query_term_count} TERMS "
            f"[{', '.join(hit.matched_terms)}]  |  {hit.token_count} TOKENS"
        )
        meta_lbl = tk.Label(
            row2,
            text=meta_str,
            font=FONT_MONO_SMALL,
            bg=surface,
            fg=INK_MUTED,
            anchor="w",
        )
        meta_lbl.pack(anchor="w")

        bar_track = tk.Frame(body, bg="#1B222D", height=3)
        bar_track.pack(fill="x", pady=(2, 6))
        ratio = max(0.04, min(1.0, hit.score / max_score))
        bar_fill = tk.Frame(
            bar_track,
            bg=ACCENT_ORANGE if hit.rank == 1 else ACCENT_CYAN,
            height=3,
        )
        bar_fill.place(relx=0, rely=0, relwidth=ratio, relheight=1.0)

        snip_lbl = tk.Label(
            body,
            text=hit.snippet,
            font=("DejaVu Sans", 9),
            bg=surface,
            fg=INK_SECONDARY,
            justify="left",
            anchor="w",
            wraplength=520,
        )
        snip_lbl.pack(fill="x")

        def _select(_e: Any) -> None:
            self._select_document(hit.doc_id)

        for widget in (card, body, row1, row2, rank_lbl, title_lbl, score_lbl, meta_lbl, snip_lbl):
            widget.bind("<Button-1>", _select)

    def _select_document(self, doc_id: str) -> None:
        self._selected_doc_id = doc_id

        for c_doc, card in self._card_frames.items():
            card.configure(
                highlightbackground=ACCENT_ORANGE if c_doc == doc_id else BORDER_HAIRLINE
            )

        detail_res = self._mediator.send(
            GetDocumentDetailQuery(
                doc_id=doc_id,
                query=self._last_query,
                mode=self._current_mode,
            )
        )
        if not detail_res.is_success or detail_res.value is None:
            return

        self._render_document_detail(detail_res.value)

    def _render_document_detail(self, detail: DocumentDetailDTO) -> None:
        self._doc_header_title.configure(text=f"DOCUMENT // {detail.doc_id}")
        self._doc_header_meta.configure(
            text=(
                f"{detail.token_count} WORDS  |  "
                f"{detail.unique_token_count} UNIQUE  |  "
                f"SHA256:{detail.sha256_hex[:12]}"
            )
        )

        self._doc_text.configure(state="normal")
        self._doc_text.delete("1.0", "end")
        self._doc_text.insert("1.0", detail.raw_content)

        first_newline = detail.raw_content.find("\n")
        if first_newline > 0:
            self._doc_text.tag_add("doc_title", "1.0", f"1.0+{first_newline}c")

        for start_ch, end_ch in detail.highlight_spans:
            self._doc_text.tag_add(
                "match_hl",
                f"1.0+{start_ch}c",
                f"1.0+{end_ch}c",
            )
        self._doc_text.configure(state="disabled")

        self._render_term_breakdown_table(detail.doc_id, detail.term_breakdown)

    def _render_term_breakdown_table(
        self,
        doc_id: str,
        breakdown: tuple[TermContributionDTO, ...],
    ) -> None:
        self._math_header_lbl.configure(
            text=f"TERM SCORE BREAKDOWN // {self._current_mode.value} ({doc_id})"
        )
        self._math_text.configure(state="normal")
        self._math_text.delete("1.0", "end")

        if not breakdown:
            self._math_text.insert(
                "end",
                "Run a search query to view per-term TF, DF, IDF, score, and token positions.\n",
                "tbl_dim",
            )
            self._math_text.configure(state="disabled")
            return

        header_line = (
            f"{'TERM':<18} {'RAW_TF':>6} {'TITLE':>5} {'NORM_TF':>10} "
            f"{'DF':>4} {'IDF':>10} {'TERM_SCORE':>12}   {'POSITIONS'}\n"
        )
        sep_line = "-" * 96 + "\n"
        self._math_text.insert("end", header_line, "tbl_head")
        self._math_text.insert("end", sep_line, "tbl_dim")

        total_score = 0.0
        for row in breakdown:
            total_score += row.term_score
            pos_preview = ", ".join(str(p) for p in row.positions[:10])
            if len(row.positions) > 10:
                pos_preview += ", ..."
            line = (
                f"{row.term:<18} {row.term_frequency:>6d} {row.title_frequency:>5d} "
                f"{row.normalized_tf:>10.6f} {row.document_frequency:>4d} "
                f"{row.idf:>10.6f} {row.term_score:>12.6f}   [{pos_preview}]\n"
            )
            self._math_text.insert("end", line, "tbl_row")

        self._math_text.insert("end", sep_line, "tbl_dim")
        self._math_text.insert(
            "end",
            f"BASE SCORE = {total_score:.6f}   (N = {self._stats.document_count if self._stats else 30} DOCUMENTS)\n",
            "tbl_accent",
        )
        self._math_text.configure(state="disabled")

    def _render_no_hits_inspector(self, payload: SearchResponseDTO) -> None:
        self._doc_header_title.configure(text="NO MATCHING DOCUMENTS")
        self._doc_header_meta.configure(text=f"QUERY: {payload.query}")
        self._doc_text.configure(state="normal")
        self._doc_text.delete("1.0", "end")
        self._doc_text.insert("end", "NO DIRECT INDEX MATCHES\n\n", "mono_head")
        self._doc_text.insert(
            "end",
            f"Query '{payload.query}' produced no matches in the inverted index.\n",
            "mono_body",
        )
        if payload.autocorrect.has_correction:
            self._doc_text.insert(
                "end",
                f"\nSuggested correction: '{payload.autocorrect.suggested_query}'\n",
                "mono_pass",
            )
        self._doc_text.configure(state="disabled")
        self._render_term_breakdown_table("NONE", ())

    def _show_telemetry_overview(self) -> None:
        stats_res = self._mediator.send(GetCorpusStatsQuery())
        if not stats_res.is_success or stats_res.value is None:
            return
        st = stats_res.value
        self._stats = st

        self._doc_header_title.configure(text="INDEX DIAGNOSTICS")
        self._doc_header_meta.configure(text=f"SHA256:{st.corpus_fingerprint[:14]}")

        self._doc_text.configure(state="normal")
        self._doc_text.delete("1.0", "end")
        self._doc_text.insert(
            "end",
            "DATA STRUCTURES & INDEX SUMMARY\n",
            "mono_head",
        )
        self._doc_text.insert("end", "=" * 68 + "\n\n", "mono_dim")

        telemetry_block = (
            f"1. POSITIONAL INVERTED INDEX (CustomHashMap + FNV-1a 64-bit)\n"
            f"   - Documents Indexed       : {st.document_count}\n"
            f"   - Total Corpus Tokens     : {st.total_tokens:,}\n"
            f"   - Unique Vocabulary Terms : {st.vocabulary_size:,}\n"
            f"   - Avg Document Length     : {st.avg_document_length:.2f} words\n"
            f"   - Bucket Capacity         : {st.hash_bucket_capacity:,}\n"
            f"   - Occupied Buckets        : {st.hash_occupied_buckets:,} (Load Factor: {st.hash_load_factor:.4f})\n"
            f"   - Collision Chains        : {st.hash_collision_chains} (Max Chain: {st.hash_max_chain_length})\n\n"
            f"2. PREFIX TRIE + BINARY HEAP (Autocomplete)\n"
            f"   - Trie Nodes              : {st.trie_node_count:,}\n\n"
            f"3. BK-TREE + LEVENSHTEIN DP (Autocorrect)\n"
            f"   - BK-Tree Vocabulary Nodes: {st.bk_tree_size:,}\n"
            f"   - Index Build Time        : {st.index_build_ms:.3f} ms\n"
        )
        self._doc_text.insert("end", telemetry_block, "mono_body")
        self._doc_text.configure(state="disabled")

        if not self._current_hits:
            self._render_results_list(None)
        self._render_term_breakdown_table("CORPUS", ())

    def _run_standard_verification(self) -> None:
        res = self._mediator.send(RunStandardSuiteQuery())
        if not res.is_success or res.value is None:
            return
        rep = res.value

        self._doc_header_title.configure(
            text="STANDARD_TEST_CASES.MD VERIFICATION"
        )
        self._doc_header_meta.configure(
            text=f"{rep.passed_count}/{rep.total_count} PASSED IN {rep.total_duration_ms:.2f} ms"
        )

        self._doc_text.configure(state="normal")
        self._doc_text.delete("1.0", "end")

        banner_tag = "mono_pass" if rep.all_passed else "mono_fail"
        status_word = "ALL 16/16 TEST CASES PASSED" if rep.all_passed else "TEST FAILURE DETECTED"
        self._doc_text.insert(
            "end",
            f"[{status_word}]  ({rep.total_duration_ms:.2f} ms)\n",
            banner_tag,
        )
        self._doc_text.insert("end", "=" * 72 + "\n\n", "mono_dim")

        current_cat = ""
        for case in rep.cases:
            if case.category != current_cat:
                current_cat = case.category
                self._doc_text.insert("end", f"// {current_cat}\n", "mono_head")

            badge = "[PASS]" if case.passed else "[FAIL]"
            tag = "mono_pass" if case.passed else "mono_fail"
            self._doc_text.insert("end", f"  {badge} ", tag)
            self._doc_text.insert(
                "end",
                f"Input: {case.input_text!r:<18} ({case.latency_ms:.3f} ms)\n",
                "mono_body",
            )
            self._doc_text.insert(
                "end",
                f"         Actual  : {case.actual}\n",
                "mono_dim",
            )
        self._doc_text.configure(state="disabled")

    def run(self) -> None:
        try:
            self._root.mainloop()
        finally:
            self._container.shutdown()


def launch_desktop_gui(container: ApplicationContainer) -> None:
    app = SharpSearchApp(container)
    app.run()
