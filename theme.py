"""Тёмная тема программы: цвета и стили в духе сайта Northstar."""

from tkinter import font as tkfont
from tkinter import ttk

PAPER = "#121214"
SURFACE = "#19191C"
PANEL = "#202023"
CONTROL = "#252528"
LINE = "#2E2E32"
LINE_STRONG = "#414146"
INK = "#F4F4F5"
MUTED = "#A5A29E"
ACCENT = "#83D4A5"
ACCENT_HOVER = "#9BE0B9"
ACCENT_INK = "#101012"
SELECTED = "#22332B"


def pick_font(root):
    """Берёт Manrope, если она установлена, иначе Segoe UI."""
    families = set(tkfont.families(root))
    return "Manrope" if "Manrope" in families else "Segoe UI"


def apply_theme(root):
    """Настраивает общие цвета окна и стили виджетов ttk."""
    family = pick_font(root)
    root.configure(bg=PAPER)
    root.option_add("*Font", (family, 10))
    root.option_add("*TCombobox*Listbox.background", CONTROL)
    root.option_add("*TCombobox*Listbox.foreground", INK)
    root.option_add("*TCombobox*Listbox.selectBackground", ACCENT)
    root.option_add("*TCombobox*Listbox.selectForeground", ACCENT_INK)

    style = ttk.Style(root)
    style.theme_use("clam")
    style.configure(".", background=PAPER, foreground=INK, font=(family, 10))
    style.configure("TFrame", background=PAPER)
    style.configure("TLabel", background=PAPER, foreground=INK)
    style.configure("Muted.TLabel", background=PAPER, foreground=MUTED)
    style.configure(
        "TLabelframe", background=SURFACE, bordercolor=LINE, relief="solid"
    )
    style.configure(
        "TLabelframe.Label", background=SURFACE, foreground=MUTED,
        font=(family, 9, "bold"),
    )
    style.configure(
        "TButton", background=CONTROL, foreground=INK, bordercolor=LINE,
        padding=(12, 6), relief="flat",
    )
    style.map(
        "TButton",
        background=[("active", PANEL), ("pressed", LINE)],
        bordercolor=[("active", LINE_STRONG)],
    )
    style.configure(
        "Accent.TButton", background=ACCENT, foreground=ACCENT_INK,
        bordercolor=ACCENT, padding=(12, 6), font=(family, 10, "bold"),
    )
    style.map(
        "Accent.TButton",
        background=[("active", ACCENT_HOVER), ("pressed", ACCENT_HOVER)],
        bordercolor=[("active", ACCENT_HOVER)],
    )
    style.configure(
        "TEntry", fieldbackground=CONTROL, foreground=INK, insertcolor=INK,
        bordercolor=LINE_STRONG, lightcolor=LINE_STRONG, darkcolor=LINE_STRONG,
        padding=6,
    )
    style.map("TEntry", bordercolor=[("focus", ACCENT)],
              lightcolor=[("focus", ACCENT)], darkcolor=[("focus", ACCENT)])
    style.configure(
        "TCombobox", fieldbackground=CONTROL, background=CONTROL,
        foreground=INK, arrowcolor=MUTED, bordercolor=LINE_STRONG,
        padding=5,
    )
    style.map(
        "TCombobox",
        fieldbackground=[("readonly", CONTROL)],
        foreground=[("readonly", INK)],
        selectbackground=[("readonly", CONTROL)],
        selectforeground=[("readonly", INK)],
        bordercolor=[("focus", ACCENT)],
    )
    style.configure(
        "Treeview", background=SURFACE, fieldbackground=SURFACE,
        foreground=INK, bordercolor=LINE, rowheight=30, relief="flat",
    )
    style.configure(
        "Treeview.Heading", background=PANEL, foreground=MUTED,
        bordercolor=LINE, relief="flat", font=(family, 9, "bold"),
        anchor="w", padding=(8, 6),
    )
    style.map(
        "Treeview",
        background=[("selected", SELECTED)],
        foreground=[("selected", ACCENT)],
    )
    style.map("Treeview.Heading", background=[("active", CONTROL)])
    style.configure(
        "Vertical.TScrollbar", background=CONTROL, troughcolor=SURFACE,
        bordercolor=SURFACE, lightcolor=CONTROL, darkcolor=CONTROL,
        arrowcolor=MUTED, relief="flat", gripcount=0,
    )
    style.map("Vertical.TScrollbar", background=[("active", LINE_STRONG)])


def style_text(widget):
    """Тёмные цвета для tk.Text и tk.Listbox (ttk их не оформляет)."""
    widget.configure(
        background=CONTROL,
        foreground=INK,
        insertbackground=INK,
        selectbackground=ACCENT,
        selectforeground=ACCENT_INK,
        relief="flat",
        highlightthickness=1,
        highlightbackground=LINE_STRONG,
        highlightcolor=ACCENT,
        padx=8,
        pady=6,
    )


def style_listbox(widget):
    widget.configure(
        background=CONTROL,
        foreground=INK,
        selectbackground=ACCENT,
        selectforeground=ACCENT_INK,
        relief="flat",
        highlightthickness=1,
        highlightbackground=LINE_STRONG,
        highlightcolor=ACCENT,
    )


def style_window(window):
    window.configure(bg=PAPER)
