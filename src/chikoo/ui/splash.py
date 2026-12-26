"""Compact animated CHIKOO wordmark and tagline splash screen."""

from __future__ import annotations

import time

from rich.align import Align
from rich.console import Console
from rich.live import Live
from rich.panel import Panel
from rich.text import Text

from chikoo import TAGLINE, __version__
from chikoo.platform.os_helpers import terminal_supports_unicode
from chikoo.ui.theme import PALETTE

WORDMARK_UNICODE = [
    " ██████╗██╗  ██╗██╗██╗  ██╗ ██████╗  ██████╗ ",
    "██╔════╝██║  ██║██║██║ ██╔╝██╔═══██╗██╔═══██╗",
    "██║     ███████║██║█████╔╝ ██║   ██║██║   ██║",
    "██║     ██╔══██║██║██╔═██╗ ██║   ██║██║   ██║",
    "╚██████╗██║  ██║██║██║  ██╗╚██████╔╝╚██████╔╝",
    " ╚═════╝╚═╝  ╚═╝╚═╝╚═╝  ╚═╝ ╚═════╝  ╚═════╝ ",
]

WORDMARK_ASCII = [
    "  ___ _  _ ___ _  _____   ___  ",
    " / __| || |_ _| |/ / _ \\ / _ \\ ",
    "| (__| __ || || ' < (_) | (_) |",
    " \\___|_||_|___|_|\\_\\___/ \\___/ ",
]

_SWEEP_COLORS = [
    "#1F4E4A",
    "#358079",
    PALETTE["dim_border"],
    PALETTE["sea_glass"],
    PALETTE["mint"],
]


def _render_banner(
    *,
    frame_index: int | None,
    use_color: bool,
    use_unicode: bool,
) -> Panel:
    art_lines = WORDMARK_UNICODE if use_unicode else WORDMARK_ASCII
    body = Text()

    for line_idx, line in enumerate(art_lines):
        if frame_index is None or not use_color:
            body.append(line + "\n", style=PALETTE["sea_glass"] if use_color else "")
        else:
            color_idx = min(
                max(0, frame_index - line_idx),
                len(_SWEEP_COLORS) - 1,
            )
            body.append(line + "\n", style=f"bold {_SWEEP_COLORS[color_idx]}")

    if frame_index is None or frame_index >= len(art_lines):
        tagline_style = f"bold {PALETTE['ivory']}" if use_color else ""
        meta_style = PALETTE["muted_sage"] if use_color else ""
    else:
        tagline_style = PALETTE["muted_sage"] if use_color else ""
        meta_style = PALETTE["dim_border"] if use_color else ""

    body.append(f"\n{TAGLINE}\n", style=tagline_style)
    body.append(f"v{__version__}  •  local-first terminal media CLI", style=meta_style)

    box_style = PALETTE["dim_border"] if use_color else ""
    return Panel(
        Align.center(body),
        border_style=box_style,
        padding=(1, 2),
    )


def show_splash(
    console: Console,
    *,
    animate: bool = True,
    use_color: bool = True,
) -> None:
    """Render the Chikoo wordmark & tagline with a brief, Ctrl+C-safe sweep."""
    use_unicode = terminal_supports_unicode()

    if not animate:
        console.print(_render_banner(frame_index=None, use_color=use_color, use_unicode=use_unicode))
        return

    art_lines = WORDMARK_UNICODE if use_unicode else WORDMARK_ASCII
    total_frames = len(art_lines) + len(_SWEEP_COLORS)

    try:
        with Live(
            _render_banner(frame_index=0, use_color=use_color, use_unicode=use_unicode),
            console=console,
            refresh_per_second=16,
            transient=False,
        ) as live:
            for frame in range(1, total_frames):
                live.update(
                    _render_banner(
                        frame_index=frame,
                        use_color=use_color,
                        use_unicode=use_unicode,
                    )
                )
                time.sleep(0.055)
            live.update(
                _render_banner(frame_index=None, use_color=use_color, use_unicode=use_unicode)
            )
    except KeyboardInterrupt:
        console.print(_render_banner(frame_index=None, use_color=use_color, use_unicode=use_unicode))
