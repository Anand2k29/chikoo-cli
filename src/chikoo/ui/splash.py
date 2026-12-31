"""Full-width responsive CHIKOO hero banner with optional Sixel mascot & quick commands."""

from __future__ import annotations

import gzip
import random
import shutil
import time
from pathlib import Path

from rich import box
from rich.align import Align
from rich.console import Console, Group
from rich.live import Live
from rich.panel import Panel
from rich.rule import Rule
from rich.table import Table
from rich.text import Text

from chikoo import CAPABILITY_STRIP, TAGLINE, __version__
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

LAUNCH_TIPS: tuple[str, ...] = (
    "Paste a 2-hour video link and trim just 01:20-03:45 in one step.",
    "Have a 100-video playlist? Pick just 1-5, 8 instead of downloading everything.",
    "Combine or compress local MP3/MP4 files inside Menu 6.",
    "Add subtitles (en / hi / auto) or MP3 cover art from 'Customize extras'.",
    "Copy any link first — Chikoo offers to grab it right from your clipboard.",
    "Pick your favorite animated progress mascot (Cat, Fish, Bird, Bunny, Turtle, Duck) in Menu 7.",
)

_SETTLED_ROW_COLORS = [
    "#B6F5E7",
    "#8CEAD7",
    PALETTE["mint"],
    PALETTE["sea_glass"],
    "#47A79B",
    "#358079",
]

_SHIMMER_COLOR = "#F4F7F3"
_DIM_COLOR = "#1F4E4A"
_SWEEP_FRAMES = 16
_MASCOT_SLOT_COLS = 22  # Clean reserved space for 180px Sixel hero sprite right beside 'C'


def pick_launch_tip() -> str:
    """Return one concise feature discovery tip for the entrance frame."""
    return random.choice(LAUNCH_TIPS)


def _try_load_hero_sixel(console: Console, *, animate: bool, use_color: bool) -> str | None:
    """Load the crisp 180x180 hero Sixel mascot ONLY when running on a real Sixel terminal."""
    if not animate or not use_color or not getattr(console, "is_terminal", False):
        return None
    try:
        from chikoo.ui.companion.assets import _locate_asset_dir, load_sixel_hd_pack
        from chikoo.ui.companion.capabilities import GraphicsBackend, detect_graphics_backend

        backend = detect_graphics_backend(
            is_tty=bool(getattr(console, "is_terminal", False)),
            use_color=use_color,
            animate=animate,
            color_system=getattr(console, "color_system", None),
        )
        if backend != GraphicsBackend.SIXEL:
            return None
        asset_dir = _locate_asset_dir()
        if asset_dir is not None:
            hero_gz = asset_dir / "hero_sixel.txt.gz"
            if hero_gz.is_file():
                return gzip.decompress(hero_gz.read_bytes()).decode("ascii")
        pack = load_sixel_hd_pack()
        if pack is None:
            return None
        seq = pack.frames_for("downloading")
        return seq[0].data if seq else None
    except Exception:
        return None


def _render_wordmark(
    *,
    wave_pos: int | None,
    use_color: bool,
    use_unicode: bool,
) -> Text:
    art = WORDMARK_UNICODE if use_unicode else WORDMARK_ASCII
    out = Text(no_wrap=True)

    for row_idx, line in enumerate(art):
        if not use_color:
            out.append(line)
        elif wave_pos is None:
            color = _SETTLED_ROW_COLORS[min(row_idx, len(_SETTLED_ROW_COLORS) - 1)]
            out.append(line, style=f"bold {color}")
        else:
            for col_idx, ch in enumerate(line):
                if ch == " ":
                    out.append(ch)
                    continue
                diag = col_idx + row_idx * 2
                dist = diag - wave_pos
                if -2 <= dist <= 2:
                    color = _SHIMMER_COLOR
                elif -5 <= dist < -2 or 2 < dist <= 5:
                    color = PALETTE["mint"]
                elif dist < -5:
                    color = _SETTLED_ROW_COLORS[min(row_idx, len(_SETTLED_ROW_COLORS) - 1)]
                else:
                    color = _DIM_COLOR
                out.append(ch, style=f"bold {color}")
        if row_idx < len(art) - 1:
            out.append("\n")
    return out


def _shorten_home_path(raw: str, max_len: int = 30) -> str:
    """Display a friendly compact path (replacing home dir with `~`)."""
    p = Path(raw).expanduser()
    try:
        home = Path.home()
        rel = p.relative_to(home)
        text = f"~/{rel.as_posix()}"
    except Exception:
        text = p.as_posix()
    if len(text) <= max_len:
        return text
    return "…" + text[-(max_len - 1) :]


def _disk_summary(target_dir: str) -> tuple[str, float] | None:
    """Return `(label, used_ratio)` from real local disk stats, or None."""
    try:
        probe = Path(target_dir).expanduser()
        while not probe.exists() and probe != probe.parent:
            probe = probe.parent
        usage = shutil.disk_usage(probe)
        if usage.total <= 0:
            return None
        free_gb = usage.free / (1024**3)
        used_ratio = max(0.0, min(1.0, (usage.total - usage.free) / usage.total))
        label = f"{free_gb:.1f} GB free" if free_gb >= 1.0 else f"{usage.free / (1024**2):.0f} MB free"
        return label, used_ratio
    except Exception:
        return None


def _build_workspace_block(*, use_color: bool, use_unicode: bool) -> Text:
    """Build the warm, personal right-side YOUR WORKSPACE snapshot (zero dev clutter)."""
    from chikoo.storage.history import HistoryStore
    from chikoo.storage.settings import SettingsStore

    save_dir = "~/Downloads"
    defaults = "1080p · MP4 · numbered"
    mascot_name = "Seed Sprite"
    activity_text = "Ready for your first download"
    disk_info: tuple[str, float] | None = None

    try:
        settings = SettingsStore().load()
        save_dir = _shorten_home_path(settings.default_output_dir, max_len=30)
        num_lbl = {"pad3": "001-", "pad2": "01-", "title": "Title", "custom": "Custom"}.get(
            settings.numbering_style, settings.numbering_style
        )
        defaults = f"{settings.default_quality} · {settings.default_container.upper()} · {num_lbl}"
        mascot_name = f"Seed Sprite ({settings.mascot.title()} fallback)"
        disk_info = _disk_summary(settings.default_output_dir)
    except Exception:
        pass

    activity_jobs = 0
    activity_failed = 0
    try:
        jobs = HistoryStore().list_jobs()
        if jobs:
            activity_jobs = len(jobs)
            activity_failed = sum(1 for j in jobs if getattr(j, "status", "") in {"failed", "partial"})
    except Exception:
        pass

    def _row(label: str, value: str, value_style: str = "chikoo.text") -> None:
        block.append(f"  {label:<11}", style="chikoo.muted" if use_color else "")
        block.append(f"{value}\n", style=value_style if use_color else "")

    block = Text(no_wrap=True)
    block.append("YOUR WORKSPACE\n", style="chikoo.key" if use_color else "")
    _row("Save to", save_dir, "chikoo.accent")
    _row("Defaults", defaults, "chikoo.text")

    if disk_info is not None:
        free_lbl, used_ratio = disk_info
        bar_w = 10
        filled = max(1, min(bar_w, int(round(used_ratio * bar_w))))
        fill_ch = "━" if use_unicode else "="
        empty_ch = "─" if use_unicode else "-"
        bar_color = "chikoo.warn" if used_ratio >= 0.90 else "chikoo.accent"
        block.append(f"  {'Storage':<11}", style="chikoo.muted" if use_color else "")
        block.append(f"{fill_ch * filled}", style=bar_color if use_color else "")
        block.append(f"{empty_ch * (bar_w - filled)}  ", style="chikoo.border" if use_color else "")
        block.append(f"{free_lbl}\n", style="chikoo.text" if use_color else "")
    else:
        _row("Storage", "Local-first storage", "chikoo.text")

    block.append(f"  {'Activity':<11}", style="chikoo.muted" if use_color else "")
    if activity_jobs:
        noun = "job" if activity_jobs == 1 else "jobs"
        extra = f" · {activity_failed} resumable" if activity_failed else ""
        block.append(f"{activity_jobs} saved {noun}{extra}  ", style="chikoo.text" if use_color else "")
        block.append("[C] Clear", style=f"bold {PALETTE['amber']}" if use_color else "")
        block.append("\n")
    else:
        block.append(f"{activity_text}\n", style="chikoo.text" if use_color else "")

    _row("Companion", mascot_name, "chikoo.muted")

    block.append("\nSHORTCUTS\n", style="chikoo.key" if use_color else "")
    block.append("  1–7 jump · ↑↓ · ", style="chikoo.muted" if use_color else "")
    block.append("C clear history", style=f"bold {PALETTE['amber']}" if use_color else "")
    block.append(" · Enter · i info", style="chikoo.muted" if use_color else "")
    return block


def _hero_right_width(panel_width: int, *, reserve_mascot: bool) -> int:
    """Shared right-column width so panel layout and Sixel mascot column stay locked."""
    raw = panel_width - 82 if reserve_mascot else panel_width - 62
    return min(58, max(52, raw))


def _build_hero_panel(
    *,
    wave_pos: int | None,
    use_color: bool,
    use_unicode: bool,
    panel_width: int,
    reserve_mascot: bool = False,
) -> tuple[Panel, int]:
    """Build the full-width responsive rounded hero panel and return `(panel, total_rows_est)`."""
    wordmark = _render_wordmark(wave_pos=wave_pos, use_color=use_color, use_unicode=use_unicode)
    divider = Rule(
        style="chikoo.border" if use_color else "",
        characters="─" if use_unicode else "-",
    )
    meta_line = Text(TAGLINE, style="chikoo.text" if use_color else "", justify="center")
    capabilities = Text(
        CAPABILITY_STRIP,
        style="chikoo.accent" if use_color else "",
        justify="center",
    )

    panel_title = Text()
    panel_title.append(" CHIKOO ", style="chikoo.title" if use_color else "")
    panel_title.append(f"v{__version__} ", style="chikoo.muted" if use_color else "")

    # Require mathematically enough room so CHIKOO (45) + mascot (24) + divider (3) + right (54)
    # + padding/borders (6) never wrap into scrambled lines.
    wide_dashboard = panel_width >= 136 and use_unicode
    if wide_dashboard:
        left_grid = Table.grid(padding=(0, 2))
        if reserve_mascot:
            # Leave clean blank slot on the left for the native 144px Sixel Chikoo Seed Sprite
            left_grid.add_column(width=_MASCOT_SLOT_COLS, no_wrap=True)
            left_grid.add_column(justify="left")
            centered_wordmark = Text("\n")
            centered_wordmark.append_text(wordmark)
            left_grid.add_row(Text("\n" * 7), centered_wordmark)
        else:
            left_grid.add_column(justify="center")
            left_grid.add_row(wordmark)

        left_stack = Group(
            Align.center(left_grid),
            Text(""),
            Align.center(meta_line),
            divider,
            Align.center(capabilities),
        )

        right_w = _hero_right_width(panel_width, reserve_mascot=reserve_mascot)
        right_block = _build_workspace_block(use_color=use_color, use_unicode=use_unicode)

        outer = Table.grid(expand=True)
        outer.add_column(ratio=1)
        outer.add_column(width=3, justify="center")
        outer.add_column(width=right_w, no_wrap=True)
        vert_rule = Text(
            "\n".join(["│"] * (11 if reserve_mascot else 10)),
            style="chikoo.border" if use_color else "",
        )
        outer.add_row(left_stack, vert_rule, right_block)

        panel = Panel(
            outer,
            title=panel_title,
            title_align="left",
            box=box.ROUNDED,
            border_style="chikoo.border" if use_color else "",
            padding=(1, 2),
            width=panel_width,
        )
        return panel, (15 if reserve_mascot else 14)

    body = Group(
        Align.center(wordmark),
        Text(""),
        Align.center(meta_line),
        divider,
        Align.center(capabilities),
    )
    panel = Panel(
        body,
        title=panel_title,
        title_align="center",
        box=box.ROUNDED if use_unicode else box.ASCII,
        border_style="chikoo.border" if use_color else "",
        padding=(1, 2),
        width=panel_width,
    )
    return panel, 13


def _hero_mascot_col(panel_width: int) -> int:
    """Compute the exact 1-based terminal column placing the 180px mascot right beside 'C'."""
    inner_w = panel_width - 6  # borders (2) + horizontal padding (4)
    right_w = _hero_right_width(panel_width, reserve_mascot=True)
    left_col_w = max(69, inner_w - 3 - right_w)
    grid_w = _MASCOT_SLOT_COLS + 2 + len(WORDMARK_UNICODE[0])
    grid_offset = max(0, (left_col_w - grid_w) // 2)
    return 4 + grid_offset + 2


def _paint_hero_sixel_mascot(
    console: Console,
    sixel_data: str,
    panel_rows: int,
    *,
    panel_width: int,
) -> None:
    """Paint the native 180x180 Sixel Chikoo Seed Sprite cleanly beside 'C', above the tagline."""
    out = console.file
    # Measure from exact bottom of the rendered panel: top border (1) + top padding (1) = 2 rows down
    up = max(4, panel_rows - 2)
    col = _hero_mascot_col(panel_width)
    try:
        out.write(
            "\x1b[?2026h"
            "\x1b[s"
            f"\x1b[{up}A\x1b[{col}G"
            f"{sixel_data}"
            "\x1b[u"
            "\x1b[0m"
            "\x1b[?2026l"
        )
        out.flush()
    except (OSError, UnicodeEncodeError):
        try:
            out.write("\x1b[?2026l\x1b[0m")
            out.flush()
        except OSError:
            pass


def _render_compact_header(
    console: Console,
    *,
    use_color: bool,
    use_unicode: bool,
    tip: str,
) -> None:
    star = "✦" if use_unicode else "*"
    console.print(_render_wordmark(wave_pos=None, use_color=use_color, use_unicode=use_unicode))
    meta = Text()
    meta.append(f"CHIKOO  v{__version__}  ·  ", style="chikoo.title" if use_color else "")
    meta.append(TAGLINE, style="chikoo.text" if use_color else "")
    console.print(meta)
    console.print(Text(CAPABILITY_STRIP, style="chikoo.accent" if use_color else ""))
    tip_line = Text()
    tip_line.append(f"{star} Tip: ", style="chikoo.key" if use_color else "")
    tip_line.append(tip, style="chikoo.muted" if use_color else "")
    console.print(tip_line)


def _print_tip_line(console: Console, *, use_color: bool, use_unicode: bool, tip: str) -> None:
    star = "✦" if use_unicode else "*"
    tip_line = Text()
    tip_line.append(f"  {star} Tip: ", style="chikoo.key" if use_color else "")
    tip_line.append(tip, style="chikoo.muted" if use_color else "")
    console.print(tip_line)


def render_entrance_header(
    console: Console,
    *,
    use_color: bool = True,
    tip: str | None = None,
) -> None:
    """Print the settled responsive CHIKOO hero banner + tip."""
    unicode_ok = terminal_supports_unicode()
    chosen_tip = tip or pick_launch_tip()
    term_w = console.width or 80

    if not unicode_ok or term_w < 60:
        _render_compact_header(
            console,
            use_color=use_color,
            use_unicode=unicode_ok,
            tip=chosen_tip,
        )
        return

    panel_w = term_w if term_w >= 136 else min(88, term_w)
    panel, _rows = _build_hero_panel(
        wave_pos=None,
        use_color=use_color,
        use_unicode=unicode_ok,
        panel_width=panel_w,
        reserve_mascot=False,
    )
    console.print(panel)
    _print_tip_line(console, use_color=use_color, use_unicode=unicode_ok, tip=chosen_tip)


def show_splash(
    console: Console,
    *,
    animate: bool = True,
    use_color: bool = True,
    tip: str | None = None,
    show_tip: bool = True,
) -> None:
    """Animate the CHIKOO shimmer sweep across the full-width hero banner and persist."""
    unicode_ok = terminal_supports_unicode()
    chosen_tip = tip or pick_launch_tip()
    term_w = console.width or 80

    if not animate or not unicode_ok or term_w < 60:
        render_entrance_header(console, use_color=use_color, tip=chosen_tip)
        return

    panel_w = term_w if term_w >= 136 else min(88, term_w)
    hero_sixel = _try_load_hero_sixel(console, animate=animate, use_color=use_color) if panel_w >= 136 else None
    reserve_mascot = hero_sixel is not None

    max_diag = len(WORDMARK_UNICODE[0]) + len(WORDMARK_UNICODE) * 2
    wave_positions = [
        int((i / max(1, _SWEEP_FRAMES - 1)) * (max_diag + 8)) - 4
        for i in range(_SWEEP_FRAMES)
    ]

    panel0, panel_rows = _build_hero_panel(
        wave_pos=wave_positions[0],
        use_color=use_color,
        use_unicode=unicode_ok,
        panel_width=panel_w,
        reserve_mascot=reserve_mascot,
    )

    try:
        with Live(panel0, console=console, refresh_per_second=24, transient=False) as live:
            for pos in wave_positions[1:]:
                time.sleep(0.032)
                p, _ = _build_hero_panel(
                    wave_pos=pos,
                    use_color=use_color,
                    use_unicode=unicode_ok,
                    panel_width=panel_w,
                    reserve_mascot=reserve_mascot,
                )
                live.update(p)
            time.sleep(0.035)
            p_final, panel_rows = _build_hero_panel(
                wave_pos=None,
                use_color=use_color,
                use_unicode=unicode_ok,
                panel_width=panel_w,
                reserve_mascot=reserve_mascot,
            )
            live.update(p_final)
    except KeyboardInterrupt:
        p_final, panel_rows = _build_hero_panel(
            wave_pos=None,
            use_color=use_color,
            use_unicode=unicode_ok,
            panel_width=panel_w,
            reserve_mascot=reserve_mascot,
        )
        console.print(p_final)

    if hero_sixel is not None:
        # Compute exact rendered row height (never guesses if terminal wrapped a line)
        render_opts = console.options.update_width(console.width or panel_w)
        exact_rows = len(console.render_lines(p_final, render_opts, pad=False))
        _paint_hero_sixel_mascot(console, hero_sixel, exact_rows, panel_width=panel_w)

    if show_tip:
        _print_tip_line(console, use_color=use_color, use_unicode=unicode_ok, tip=chosen_tip)
