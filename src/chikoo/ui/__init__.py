"""Terminal UI theme, palette, and Questionary styling for Chikoo CLI."""

from __future__ import annotations

from rich.console import Console
from rich.theme import Theme

# Distinctive Chikoo palette: deep ink/forest, mint/sea-glass, warm ivory, restrained amber
PALETTE = {
    "ink_bg": "#0B1F1E",
    "forest_panel": "#12302D",
    "sea_glass": "#6EE7C8",
    "mint": "#99F2D9",
    "ivory": "#F5EFE0",
    "muted_sage": "#8DA9A3",
    "amber": "#F0B95A",
    "coral": "#F28B82",
    "dim_border": "#2D5A55",
}


def build_rich_theme() -> Theme:
    """Create the Rich Theme used across all Chikoo panels and progress views."""
    return Theme(
        {
            "chikoo.title": f"bold {PALETTE['sea_glass']}",
            "chikoo.subtitle": f"{PALETTE['ivory']}",
            "chikoo.accent": f"{PALETTE['mint']}",
            "chikoo.muted": f"{PALETTE['muted_sage']}",
            "chikoo.warn": f"bold {PALETTE['amber']}",
            "chikoo.error": f"bold {PALETTE['coral']}",
            "chikoo.ok": f"bold {PALETTE['sea_glass']}",
            "chikoo.border": f"{PALETTE['dim_border']}",
            "chikoo.key": f"bold {PALETTE['amber']}",
            "chikoo.text": f"{PALETTE['ivory']}",
        }
    )


def create_console(*, use_color: bool = True) -> Console:
    """Create a configured Rich Console respecting color/TTY preferences."""
    return Console(
        theme=build_rich_theme(),
        no_color=not use_color,
        highlight=False,
        soft_wrap=False,
    )


def build_questionary_style(*, use_color: bool = True):
    """Build a Questionary Style matching the Chikoo terminal palette."""
    from questionary import Style

    if not use_color:
        return Style([])

    return Style(
        [
            ("qmark", f"fg:{PALETTE['amber']} bold"),
            ("question", f"fg:{PALETTE['ivory']} bold"),
            ("answer", f"fg:{PALETTE['sea_glass']} bold"),
            ("pointer", f"fg:{PALETTE['sea_glass']} bold"),
            ("highlighted", f"fg:{PALETTE['ink_bg']} bg:{PALETTE['sea_glass']} bold"),
            ("selected", f"fg:{PALETTE['mint']}"),
            ("separator", f"fg:{PALETTE['dim_border']}"),
            ("instruction", f"fg:{PALETTE['muted_sage']}"),
            ("text", f"fg:{PALETTE['ivory']}"),
            ("disabled", f"fg:{PALETTE['muted_sage']} italic"),
        ]
    )
