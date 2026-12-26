"""Honest Rich progress renderer driven by real yt-dlp ProgressEvent snapshots."""

from __future__ import annotations

from rich.console import Console
from rich.progress import (
    BarColumn,
    Progress,
    SpinnerColumn,
    TaskID,
    TextColumn,
)

from chikoo.core.downloader import ProgressEvent
from chikoo.platform.os_helpers import terminal_supports_unicode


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
    """Format downloaded / total bytes cleanly when known."""
    if downloaded is None:
        return "—"
    dl_mb = downloaded / (1024 * 1024)
    if total is None or total <= 0:
        return f"{dl_mb:.1f} MB"
    tot_mb = total / (1024 * 1024)
    return f"{dl_mb:.1f}/{tot_mb:.1f} MB"


def _shorten(text: str, limit: int = 44) -> str:
    clean = (text or "Preparing...").replace("\n", " ").strip()
    if len(clean) <= limit:
        return clean
    return clean[: limit - 1] + "…"


class DownloadProgressRenderer:
    """Thread-safe UI adapter displaying real ProgressEvent data."""

    def __init__(
        self,
        console: Console,
        *,
        animate: bool = True,
        total_items: int = 1,
    ) -> None:
        self.console = console
        self.animate = animate
        self.total_items = max(1, total_items)
        self._progress: Progress | None = None
        self._task_id: TaskID | None = None
        self._last_printed_status: str = ""

    def __enter__(self) -> DownloadProgressRenderer:
        if self.animate:
            spinner_name = "dots" if terminal_supports_unicode() else "line"
            self._progress = Progress(
                SpinnerColumn(spinner_name=spinner_name, style="chikoo.accent"),
                TextColumn("[chikoo.text]{task.fields[item_tag]}[/chikoo.text]"),
                TextColumn("[chikoo.title]{task.description}[/chikoo.title]"),
                BarColumn(
                    bar_width=24,
                    style="chikoo.border",
                    complete_style="chikoo.accent",
                    finished_style="chikoo.ok",
                ),
                TextColumn("[chikoo.key]{task.fields[pct_text]}[/chikoo.key]"),
                TextColumn("[chikoo.muted]{task.fields[speed_text]}[/chikoo.muted]"),
                TextColumn("[chikoo.muted]ETA {task.fields[eta_text]}[/chikoo.muted]"),
                TextColumn("[chikoo.muted]{task.fields[counters]}[/chikoo.muted]"),
                console=self.console,
                refresh_per_second=8,
                transient=False,
            )
            self._progress.__enter__()
            self._task_id = self._progress.add_task(
                "Preparing...",
                total=100.0,
                completed=0.0,
                item_tag=f"[1/{self.total_items}]",
                pct_text="—",
                speed_text="—",
                eta_text="—",
                counters="ok:0 fail:0",
            )
        return self

    def __exit__(self, exc_type, exc, tb) -> None:
        if self._progress is not None:
            self._progress.__exit__(exc_type, exc, tb)
            self._progress = None
            self._task_id = None

    def update(self, event: ProgressEvent) -> None:
        """Render a single `ProgressEvent` without inventing metrics."""
        idx = event.item_index or 1
        tot = event.total_items or self.total_items
        item_tag = f"[{idx}/{tot}]"
        pct_text = f"{event.percent:5.1f}%" if event.percent is not None else "   —"
        speed_text = format_bytes_rate(event.speed_bps)
        eta_text = format_eta(event.eta_seconds)
        counters = f"ok:{event.completed_count} fail:{event.failed_count}"
        title = _shorten(event.title or event.filename or "Media")

        if event.status == "postprocessing":
            title = f"Merging / converting: {_shorten(event.title, 26)}"
        elif event.status == "finished":
            title = f"Saved: {_shorten(event.title, 36)}"
        elif event.status == "error":
            title = f"Error: {_shorten(event.error or event.title, 36)}"
        elif event.status == "cancelled":
            title = "Cancelled safely"

        if self._progress is not None and self._task_id is not None:
            completed = event.percent if event.percent is not None else 0.0
            self._progress.update(
                self._task_id,
                description=title,
                completed=completed,
                item_tag=item_tag,
                pct_text=pct_text,
                speed_text=speed_text,
                eta_text=eta_text,
                counters=counters,
            )
            return

        # Static fallback for redirected output / --no-animation
        if event.status == "downloading":
            key = f"{idx}:{int(event.percent or -1) // 25}"
            if key == self._last_printed_status:
                return
            self._last_printed_status = key
        self.console.print(
            f"{item_tag} {title} | {pct_text.strip()} | {speed_text} | ETA {eta_text} | {counters}"
        )
