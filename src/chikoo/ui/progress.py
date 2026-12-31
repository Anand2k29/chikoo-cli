"""Honest Rich progress renderer featuring Chikoo's animated animal mascots.

- Known size: animal glides left-to-right matching real `%` and shows `X / Y MB`.
- Unknown size: explicitly prints `Downloading unknown size` and bounces the
  animal smoothly ONLY while real bytes arrive.
- Stalled / waiting: animal switches to its resting/sleeping pose (never fakes motion!).
- Completion: transient live area vanishes and morphs cleanly into a 1-line summary.
"""

from __future__ import annotations

import time

from rich.console import Console, Group
from rich.live import Live
from rich.text import Text

from chikoo.core.downloader import ProgressEvent
from chikoo.platform.os_helpers import terminal_supports_unicode
from chikoo.ui.mascots import Mascot, render_mascot_track, resolve_mascot


def format_bytes_rate(bps: float | None) -> str:
    """Format transfer speed without fabricating values."""
    if bps is None or bps <= 0:
        return "—"
    units = ("B/s", "KB/s", "MB/s", "GB/s")
    value = bps
    for unit in units:
        if value < 1024 or unit == units[-1]:
            return f"{value:.1f} {unit}"
        value /= 1024
    return f"{value:.1f} GB/s"


def format_eta(seconds: int | None) -> str:
    """Format ETA seconds without fabricating values."""
    if seconds is None or seconds < 0:
        return "—"
    hours, remainder = divmod(int(seconds), 3600)
    minutes, secs = divmod(remainder, 60)
    if hours > 0:
        return f"{hours}:{minutes:02d}:{secs:02d}"
    return f"{minutes:02d}:{secs:02d}"


def format_size_pair(downloaded: int | None, total: int | None) -> str:
    """Format downloaded / total bytes cleanly; always labels unknown sizes honestly."""
    if downloaded is None:
        return "size unknown" if total is None or total <= 0 else f"0.0 / {total / (1024 * 1024):.1f} MB"
    dl_mb = downloaded / (1024 * 1024)
    if total is None or total <= 0:
        return f"{dl_mb:.1f} MB received"
    tot_mb = total / (1024 * 1024)
    return f"{dl_mb:.1f} / {tot_mb:.1f} MB"


def _shorten(text: str, limit: int = 48) -> str:
    clean = (text or "Preparing...").replace("\n", " ").strip()
    if len(clean) <= limit:
        return clean
    return clean[: limit - 1] + "…"


class DownloadProgressRenderer:
    """Thread-safe UI adapter displaying real ProgressEvent data with a mascot runner."""

    def __init__(
        self,
        console: Console,
        *,
        animate: bool = True,
        total_items: int = 1,
        mascot_key: str = "cat",
    ) -> None:
        self.console = console
        self.animate = animate
        self.total_items = max(1, total_items)
        self.mascot: Mascot = resolve_mascot(mascot_key)
        self._unicode_ok = terminal_supports_unicode()
        self._live: Live | None = None
        self._step = 0
        self._last_downloaded: int | None = None
        self._last_byte_change = time.monotonic()
        self._last_printed_key = ""
        self._saw_finished = False
        self._last_event: ProgressEvent | None = None
        self._sixel_mode = False
        self._sixel_origin_saved = False
        self._last_sixel_data: str = ""
        self._last_sixel_pad: int = 0
        self._last_sixel_paint_at: float = 0.0
        self._last_sixel_status: str = ""
        self._companion = None
        if self.animate and not getattr(self.console, "no_color", False):
            from chikoo.ui.companion import ChikooCompanion, GraphicsBackend

            self._companion = ChikooCompanion(
                animate=self.animate,
                use_color=not getattr(self.console, "no_color", False),
                is_tty=bool(getattr(self.console, "is_terminal", False)),
                color_system=getattr(self.console, "color_system", None),
                track_width=36,
            )
            if not self._companion.enabled:
                self._companion = None
            elif self._companion.backend == GraphicsBackend.SIXEL:
                self._sixel_mode = True

    def _clean_bar(self, percent: float | None, *, stalled: bool, width: int = 36) -> str:
        """Sleek companion progress bar (avoids showing a second duplicate text mascot)."""
        fill = "━" if self._unicode_ok else "="
        empty = "─" if self._unicode_ok else "-"
        if percent is not None:
            clamped = max(0.0, min(100.0, percent))
            filled = int(round((clamped / 100.0) * width))
            return f"{fill * filled}{empty * max(0, width - filled)}"
        if stalled:
            return empty * width
        # Honest indeterminate sweep only as real bytes arrive
        seg = 8
        pos = self._step % max(1, (width - seg) * 2)
        if pos > width - seg:
            pos = (width - seg) * 2 - pos
        return f"{empty * pos}{fill * seg}{empty * max(0, width - seg - pos)}"

    def _format_status_lines(self, event: ProgressEvent | None) -> tuple[str, str, str, bool]:
        if event is None:
            return (
                "Preparing…",
                f"{self._clean_bar(None, stalled=True)}   —",
                "waiting for data…  ·  ctrl+c pauses safely",
                True,
            )
        idx = event.item_index or 1
        tot = event.total_items or self.total_items
        item_tag = f"[{idx}/{tot}] " if tot > 1 else ""
        title = _shorten(event.title or event.filename or "Media")

        now = time.monotonic()
        if event.status == "downloading":
            if event.downloaded_bytes is not None and event.downloaded_bytes != self._last_downloaded:
                self._last_downloaded = event.downloaded_bytes
                self._last_byte_change = now
                self._step += 1
            elif event.percent is not None:
                self._step += 1
                self._last_byte_change = now
        elif event.status == "postprocessing":
            self._step += 1
            self._last_byte_change = now

        stalled = event.status == "downloading" and (now - self._last_byte_change) > 2.5
        if event.status == "postprocessing":
            title = f"Processing: {_shorten(event.title, 34)}"
        elif event.status == "finished":
            title = f"Saved: {_shorten(event.title, 40)}"
        elif event.status == "error":
            title = f"Error: {_shorten(event.error or event.title, 40)}"
        elif event.status == "cancelled":
            title = "Paused safely"

        bar = self._clean_bar(event.percent, stalled=stalled or event.status == "cancelled")
        pct_text = f"{event.percent:5.1f}%" if event.percent is not None else "  —  "
        speed_text = format_bytes_rate(event.speed_bps)
        eta_text = format_eta(event.eta_seconds)
        size_known = event.total_bytes is not None and event.total_bytes > 0
        size_pair = format_size_pair(event.downloaded_bytes, event.total_bytes)

        if stalled:
            status_line = f"{size_pair}  ·  waiting for data…  ·  ctrl+c pauses safely"
        elif event.status == "postprocessing":
            status_line = "Merging / finalizing with FFmpeg…"
        elif event.total_bytes is None or not size_known:
            if event.percent is not None:
                status_line = f"{size_pair}  ·  ok {event.completed_count}  ·  fail {event.failed_count}  ·  ctrl+c pauses safely"
            else:
                status_line = f"Downloading unknown size  ·  {size_pair}  ·  ctrl+c pauses safely"
        else:
            status_line = f"Downloading: {size_pair}  ·  ok {event.completed_count}  ·  fail {event.failed_count}  ·  ctrl+c pauses safely"
        return (
            f"{item_tag}{title}",
            f"{bar}   {pct_text}  ·  {speed_text}  ·  ETA {eta_text}",
            status_line,
            stalled,
        )

    def _render_sixel_screen(self, event: ProgressEvent | None, *, force: bool = False) -> None:
        if self._companion is None:
            return
        frame = self._companion.render_sixel_frame(force=force)
        frame_changed = False
        if frame is not None:
            new_data, new_pad = frame
            if new_data != self._last_sixel_data or new_pad != self._last_sixel_pad:
                frame_changed = True
            self._last_sixel_data, self._last_sixel_pad = new_data, new_pad
        if not self._last_sixel_data:
            return

        now = time.monotonic()
        cur_status = event.status if event is not None else "init"
        status_changed = cur_status != self._last_sixel_status
        # Avoid hammering Windows Terminal with redundant Sixel erases (prevents black flicker/torch)
        if not force and not frame_changed and not status_changed and (now - self._last_sixel_paint_at) < 0.09:
            return
        self._last_sixel_paint_at = now
        self._last_sixel_status = cur_status

        title, bar_line, status_line, stalled = self._format_status_lines(event)
        rail = "│" if self._unicode_ok else "|"
        out = self.console.file
        color_title = "\x1b[1;38;2;140;234;215m"
        color_bar = "\x1b[38;2;92;206;185m" if not stalled else "\x1b[38;2;242;193;78m"
        color_muted = "\x1b[38;2;139;166;159m"
        color_border = "\x1b[38;2;43;91;86m"
        reset = "\x1b[0m"
        pad = " " * self._last_sixel_pad

        # Wrap clear + Sixel + text in DEC Synchronized Output (mode 2026) so the GPU
        # swaps the complete frame atomically with zero black flash or "torch" trail.
        buf = (
            "\x1b[?2026h"
            "\x1b[u\x1b[0m\x1b[0J"
            f"{pad}{self._last_sixel_data}\r\n"
            f"{color_border}{rail}{reset}  {color_title}{title}{reset}\r\n"
            f"{color_border}{rail}{reset}  {color_bar}{bar_line}{reset}\r\n"
            f"{color_border}{rail}{reset}  {color_muted}{status_line}{reset}"
            "\x1b[?2026l"
        )
        try:
            out.write(buf)
            out.flush()
        except (OSError, UnicodeEncodeError):
            try:
                out.write("\x1b[?2026l\x1b[0m")
                out.flush()
            except OSError:
                pass

    def _build_renderable(self, event: ProgressEvent | None) -> Text | Group:
        rail = "│" if self._unicode_ok else "|"
        txt = Text()
        if event is None:
            track = render_mascot_track(
                mascot=self.mascot,
                percent=None,
                step=0,
                stalled=True,
                unicode_ok=self._unicode_ok,
                width=36,
            )
            txt.append(f"{rail}\n", style="chikoo.border")
            txt.append(f"{rail}  Preparing…\n", style="chikoo.muted")
            txt.append(f"{rail}  {track}   —\n", style="chikoo.accent")
            txt.append(f"{rail}  waiting for data…  ·  ctrl+c pauses safely", style="chikoo.muted")
            if self._companion is not None:
                sprite = self._companion.render_rich(rail_prefix=f"{rail}  ")
                if sprite is not None:
                    return Group(Text(f"{rail}", style="chikoo.border"), sprite, txt)
            return txt

        idx = event.item_index or 1
        tot = event.total_items or self.total_items
        item_tag = f"[{idx}/{tot}] " if tot > 1 else ""
        title = _shorten(event.title or event.filename or "Media")

        now = time.monotonic()
        if event.status == "downloading":
            if event.downloaded_bytes is not None and event.downloaded_bytes != self._last_downloaded:
                self._last_downloaded = event.downloaded_bytes
                self._last_byte_change = now
                self._step += 1
            elif event.percent is not None:
                self._step += 1
                self._last_byte_change = now
        elif event.status == "postprocessing":
            self._step += 1
            self._last_byte_change = now

        stalled = event.status == "downloading" and (now - self._last_byte_change) > 2.5
        if event.status == "postprocessing":
            title = f"Processing: {_shorten(event.title, 34)}"
        elif event.status == "finished":
            title = f"Saved: {_shorten(event.title, 40)}"
        elif event.status == "error":
            title = f"Error: {_shorten(event.error or event.title, 40)}"
        elif event.status == "cancelled":
            title = "Paused safely"

        track = (
            self._clean_bar(event.percent, stalled=stalled or event.status == "cancelled")
            if self._companion is not None
            else render_mascot_track(
                mascot=self.mascot,
                percent=event.percent,
                step=self._step,
                stalled=stalled or event.status == "cancelled",
                unicode_ok=self._unicode_ok,
                width=36,
            )
        )
        pct_text = f"{event.percent:5.1f}%" if event.percent is not None else "  —  "
        speed_text = format_bytes_rate(event.speed_bps)
        eta_text = format_eta(event.eta_seconds)
        size_known = event.total_bytes is not None and event.total_bytes > 0
        size_pair = format_size_pair(event.downloaded_bytes, event.total_bytes)

        if stalled:
            status_line = f"{size_pair}  ·  waiting for data…  ·  ctrl+c pauses safely"
        elif event.status == "postprocessing":
            status_line = "Merging / finalizing with FFmpeg…"
        elif event.total_bytes is None or not size_known:
            if event.percent is not None:
                status_line = f"{size_pair}  ·  ok {event.completed_count}  ·  fail {event.failed_count}  ·  ctrl+c pauses safely"
            else:
                status_line = f"Downloading unknown size  ·  {size_pair}  ·  ctrl+c pauses safely"
        else:
            status_line = f"Downloading: {size_pair}  ·  ok {event.completed_count}  ·  fail {event.failed_count}  ·  ctrl+c pauses safely"

        txt.append(f"{rail}\n", style="chikoo.border")
        txt.append(f"{rail}  ", style="chikoo.border")
        txt.append(f"{item_tag}{title}\n", style="chikoo.title")
        txt.append(f"{rail}  ", style="chikoo.border")
        txt.append(track, style="chikoo.accent" if not stalled else "chikoo.warn")
        txt.append(f"   {pct_text}  ·  {speed_text}  ·  ETA {eta_text}\n", style="chikoo.key")
        txt.append(f"{rail}  {status_line}", style="chikoo.muted")
        if self._companion is not None:
            sprite = self._companion.render_rich(
                force=(event.status in {"finished", "error", "cancelled"}),
                rail_prefix=f"{rail}  ",
            )
            if sprite is not None:
                return Group(Text(f"{rail}", style="chikoo.border"), sprite, txt)
        return txt

    def __enter__(self) -> DownloadProgressRenderer:
        if self.animate and self._sixel_mode and self._companion is not None:
            # Reserve 12 rows safely so cursor never drifts even at bottom of console
            out = self.console.file
            out.write("\x1b[0m\x1b[?25l" + ("\n" * 12) + "\x1b[12A\r\x1b[s")
            out.flush()
            self._sixel_origin_saved = True
            self._render_sixel_screen(None, force=True)
            return self
        if self.animate:
            self._live = Live(
                self._build_renderable(None),
                console=self.console,
                refresh_per_second=10,
                transient=True,
            )
            self._live.__enter__()
        return self

    def __exit__(self, exc_type, exc, tb) -> None:
        if self._sixel_mode and self._sixel_origin_saved:
            if (
                exc_type is None
                and self._companion is not None
                and self._saw_finished
                and self._last_event is not None
            ):
                try:
                    for _ in range(5):
                        self._render_sixel_screen(self._last_event, force=True)
                        time.sleep(0.13)
                except KeyboardInterrupt:
                    pass
            out = self.console.file
            try:
                out.write("\x1b[?2026l\x1b[u\x1b[0J\x1b[0m\x1b[?25h")
                out.flush()
            except OSError:
                pass
            self._sixel_origin_saved = False
            return
        if (
            exc_type is None
            and self._live is not None
            and self._companion is not None
            and self._saw_finished
            and self._last_event is not None
        ):
            # Brief post-download celebration (zero impact on download throughput)
            try:
                for _ in range(6):
                    self._live.update(self._build_renderable(self._last_event))
                    time.sleep(0.11)
            except KeyboardInterrupt:
                pass
        if self._live is not None:
            self._live.__exit__(exc_type, exc, tb)
            self._live = None
        if self._companion is not None:
            cleanup = self._companion.cleanup_sequence()
            if cleanup:
                self.console.file.write(cleanup)
                self.console.file.flush()

    def update(self, event: ProgressEvent) -> None:
        """Render a single `ProgressEvent` honestly without inventing metrics."""
        self._last_event = event
        if event.status == "finished":
            tot = event.total_items or self.total_items
            idx = event.item_index or 1
            if idx >= tot:
                self._saw_finished = True
        if self._companion is not None:
            self._companion.observe(
                status=event.status,
                percent=event.percent,
                downloaded_bytes=event.downloaded_bytes,
            )
        if self._sixel_mode and self._sixel_origin_saved:
            self._render_sixel_screen(event, force=(event.status in {"finished", "error", "cancelled"}))
            return
        if self._live is not None:
            self._live.update(self._build_renderable(event))
            return

        # Static fallback for redirected output / --no-animation
        idx = event.item_index or 1
        tot = event.total_items or self.total_items
        if event.status == "downloading":
            bucket = int(event.percent) // 25 if event.percent is not None else -1
            key = f"{idx}:{bucket}"
            if key == self._last_printed_key:
                return
            self._last_printed_key = key

        pct_str = f"{event.percent:5.1f}%" if event.percent is not None else "unknown size"
        size_str = format_size_pair(event.downloaded_bytes, event.total_bytes)
        speed_str = format_bytes_rate(event.speed_bps)
        eta_str = format_eta(event.eta_seconds)
        title = _shorten(event.title or event.filename or "Media", 40)
        self.console.print(
            f"[{idx}/{tot}] {title} | {pct_str} | {size_str} | {speed_str} | ETA {eta_str} | ok:{event.completed_count} fail:{event.failed_count}"
        )
