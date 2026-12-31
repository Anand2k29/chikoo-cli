"""Reusable Rich display panels and tables for Chikoo screens."""

from __future__ import annotations

from rich import box
from rich.console import Console
from rich.markup import escape as markup_escape
from rich.panel import Panel
from rich.table import Table

from chikoo.core.audio_merge import (
    AudioTrack,
    MergeOptions,
    can_stream_copy,
    format_timestamp,
    total_duration_seconds,
)
from chikoo.core.dependencies import DependencyReport
from chikoo.core.metadata import MediaPreview, format_duration, format_file_size
from chikoo.core.options import DownloadOptions, format_selector_note
from chikoo.storage.history import DownloadJob
from chikoo.ui.prompts import NAV_FOOTER


def render_footer(console: Console) -> None:
    """Print the consistent keyboard navigation footer."""
    console.print(f"[chikoo.muted]{NAV_FOOTER}[/chikoo.muted]")


def render_dependency_table(console: Console, report: DependencyReport) -> None:
    """Display dependency check statuses clearly."""
    table = Table(
        title="Dependency Health Check",
        box=box.ROUNDED,
        border_style="chikoo.border",
        header_style="chikoo.title",
        show_lines=False,
    )
    table.add_column("Component", style="chikoo.text", no_wrap=True)
    table.add_column("Status", no_wrap=True)
    table.add_column("Details", style="chikoo.muted")
    table.add_column("Purpose", style="chikoo.text")

    for item in report.statuses:
        if item.installed:
            status_cell = "[chikoo.ok]OK[/chikoo.ok]"
        elif item.required:
            status_cell = "[chikoo.error]MISSING[/chikoo.error]"
        else:
            status_cell = "[chikoo.warn]OPTIONAL[/chikoo.warn]"
        details = markup_escape(item.version or item.location or item.install_hint)
        table.add_row(item.name, status_cell, details, markup_escape(item.purpose))

    console.print(table)


def render_preview_panel(console: Console, preview: MediaPreview) -> None:
    """Show metadata preview before asking download options."""
    lines = [
        f"[chikoo.title]Title:[/chikoo.title] [chikoo.text]{preview.title}[/chikoo.text]",
        f"[chikoo.title]Source:[/chikoo.title] {preview.site}",
    ]
    if preview.uploader:
        lines.append(f"[chikoo.title]Channel:[/chikoo.title] {preview.uploader}")
    if preview.is_playlist:
        lines.append(f"[chikoo.title]Type:[/chikoo.title] Playlist ({preview.item_count} items detected)")
    else:
        lines.append(
            f"[chikoo.title]Duration:[/chikoo.title] {format_duration(preview.duration_seconds)}"
        )
        if preview.available_heights:
            heights_text = ", ".join(f"{h}p" for h in preview.available_heights[-6:])
            lines.append(f"[chikoo.title]Detected resolutions:[/chikoo.title] {heights_text}")
    console.print(
        Panel(
            "\n".join(lines),
            title="Media Preview",
            border_style="chikoo.border",
            padding=(0, 2),
        )
    )


def build_mini_bar(value: int | None, max_value: int, *, width: int = 10, unicode_ok: bool = True) -> str:
    """Build a crisp proportional size bar (`━━━━━─────`) when size is known."""
    if value is None or value <= 0 or max_value <= 0:
        return ""
    filled = max(1, min(width, int(round((value / max_value) * width))))
    full_ch = "━" if unicode_ok else "#"
    empty_ch = "─" if unicode_ok else "-"
    return f"{full_ch * filled}{empty_ch * (width - filled)}"


def render_job_confirmation(
    console: Console,
    *,
    label: str,
    url_or_count: str,
    options: DownloadOptions,
    estimated_bytes: int | None = None,
    free_bytes: int | None = None,
) -> None:
    """Show final download plan summary before requesting user confirmation."""
    mode = f"Audio MP3 ({options.audio_bitrate} kbps)" if options.audio_only else f"{options.quality} / {options.container.upper()}"
    if estimated_bytes:
        mode = f"{mode}  ({format_file_size(estimated_bytes)})"
    extras = options.active_extras_summary
    extras_text = " · ".join(extras) if extras else "None (default)"
    lines = [
        f"[chikoo.title]Task:[/chikoo.title]        {markup_escape(label)}",
        f"[chikoo.title]Target:[/chikoo.title]      {markup_escape(url_or_count)}",
        f"[chikoo.title]Format:[/chikoo.title]      {markup_escape(mode)}",
        f"[chikoo.title]Destination:[/chikoo.title] {markup_escape(str(options.output_dir))}",
        f"[chikoo.title]Extras:[/chikoo.title]      {markup_escape(extras_text)}",
        f"[chikoo.title]Skip exist.:[/chikoo.title] {'Yes' if options.skip_existing else 'No'}",
    ]
    if free_bytes is not None:
        lines.append(f"[chikoo.title]Disk free:[/chikoo.title]   {format_file_size(free_bytes).lstrip('~')}")
    lines.append(f"[chikoo.title]Note:[/chikoo.title]        [chikoo.muted]{markup_escape(format_selector_note(options))}[/chikoo.muted]")
    if options.is_playlist:
        lines.append(
            f"[chikoo.title]Numbering:[/chikoo.title]   {options.numbering_style}  •  "
            f"Playlist folder: {'Yes' if options.playlist_subfolder else 'No'}"
        )
    console.print(
        Panel(
            "\n".join(lines),
            title="Ready to Download",
            border_style="chikoo.warn",
            padding=(0, 2),
        )
    )


def render_history_table(console: Console, jobs: list[DownloadJob]) -> None:
    """Render recent jobs in a clean numbered table."""
    table = Table(
        title="Recent Downloads",
        box=box.ROUNDED,
        border_style="chikoo.border",
        header_style="chikoo.title",
    )
    table.add_column("#", style="chikoo.key", no_wrap=True)
    table.add_column("Title", style="chikoo.text")
    table.add_column("Type", style="chikoo.muted", no_wrap=True)
    table.add_column("Status", no_wrap=True)
    table.add_column("OK/Fail", style="chikoo.muted", no_wrap=True)
    table.add_column("Updated", style="chikoo.muted", no_wrap=True)

    for idx, job in enumerate(jobs, start=1):
        status_style = {
            "completed": "chikoo.ok",
            "partial": "chikoo.warn",
            "cancelled": "chikoo.warn",
            "failed": "chikoo.error",
        }.get(job.status, "chikoo.muted")
        title = (job.title or job.source_url)[:38]
        updated = job.updated_at[:16].replace("T", " ")
        table.add_row(
            str(idx),
            title,
            job.job_type,
            f"[{status_style}]{job.status}[/{status_style}]",
            f"{job.completed_count}/{job.failed_count}",
            updated,
        )

    console.print(table)


def render_merge_preview_table(
    console: Console,
    tracks: list[AudioTrack],
    *,
    gap_seconds: float = 0.0,
) -> None:
    """Display discovered MP3 tracks with duration, bitrate, and size."""
    table = Table(
        title=f"MP3 Tracks Found ({len(tracks)})",
        box=box.ROUNDED,
        border_style="chikoo.border",
        header_style="chikoo.title",
    )
    table.add_column("#", style="chikoo.key", no_wrap=True)
    table.add_column("Track", style="chikoo.text")
    table.add_column("Duration", style="chikoo.muted", no_wrap=True)
    table.add_column("Bitrate", style="chikoo.muted", no_wrap=True)
    table.add_column("Size", style="chikoo.muted", no_wrap=True)

    visible_tracks = tracks if len(tracks) <= 15 else [*tracks[:10], None, *tracks[-3:]]
    for entry in visible_tracks:
        if entry is None:
            table.add_row("…", f"[chikoo.muted]({len(tracks) - 13} more tracks hidden)[/chikoo.muted]", "…", "…", "…")
            continue
        idx = tracks.index(entry) + 1
        dur = format_timestamp(entry.duration_seconds) if entry.duration_seconds is not None else "—"
        br = f"{entry.bitrate_kbps} k" if entry.bitrate_kbps else "—"
        sz = format_file_size(entry.size_bytes).lstrip("~") or "—"
        name = markup_escape(entry.display_name)
        if entry.unreadable:
            name = f"[chikoo.warn]{name} (unreadable)[/chikoo.warn]"
        table.add_row(str(idx), name, dur, br, sz)

    console.print(table)

    tot_dur = total_duration_seconds(tracks, gap_seconds=gap_seconds)
    tot_bytes = sum(t.size_bytes for t in tracks)
    dur_text = format_timestamp(tot_dur) if tot_dur is not None else "Unknown"
    size_text = format_file_size(tot_bytes).lstrip("~") or "—"
    copy_ok, copy_note = can_stream_copy(tracks, gap_seconds=gap_seconds)
    note_style = "chikoo.ok" if copy_ok else "chikoo.muted"
    console.print(
        f"[chikoo.title]Total duration:[/chikoo.title] {dur_text}   •   "
        f"[chikoo.title]Current size:[/chikoo.title] {size_text}   •   "
        f"[{note_style}]{markup_escape(copy_note)}[/{note_style}]"
    )


def render_merge_confirmation(
    console: Console,
    *,
    options: MergeOptions,
    order_label: str,
    estimated_bytes: int | None,
    use_stream_copy: bool,
) -> None:
    """Display the final MP3 merge plan before requesting user confirmation."""
    preset = options.preset
    mode = (
        "Fast copy (no re-encode via FFmpeg)"
        if use_stream_copy
        else f"{preset.bitrate_kbps} kbps {'mono' if preset.channels == 1 else 'stereo'}, "
        f"{(preset.sample_rate or 44100) / 1000:g} kHz (re-encode via FFmpeg)"
    )
    tot_dur = total_duration_seconds(options.tracks, gap_seconds=options.gap_seconds)
    dur_text = format_timestamp(tot_dur) if tot_dur is not None else "Unknown"
    size_text = format_file_size(estimated_bytes) if estimated_bytes else "Unknown"
    gap_text = f"{options.gap_seconds:g}s" if options.gap_seconds > 0 else "0s (gapless)"
    norm_text = "On (loudnorm · ~2× slower)" if options.normalize_volume else "Off"

    lines = [
        f"[chikoo.title]Tracks:[/chikoo.title]       {len(options.tracks)} MP3 files ({markup_escape(order_label)})",
        f"[chikoo.title]Quality:[/chikoo.title]      {markup_escape(mode)}",
        f"[chikoo.title]Silence gap:[/chikoo.title]  {gap_text}",
        f"[chikoo.title]Normalize:[/chikoo.title]    {norm_text}",
        f"[chikoo.title]Total length:[/chikoo.title] {dur_text}   •   [chikoo.title]Estimated size:[/chikoo.title] {size_text}",
        f"[chikoo.title]Output file:[/chikoo.title]  {markup_escape(str(options.output_path))}",
    ]
    if options.export_tracklist:
        tl_path = options.output_path.with_suffix(".tracklist.txt")
        lines.append(f"[chikoo.title]Tracklist:[/chikoo.title]    {markup_escape(str(tl_path))}")
    lines.append("[chikoo.title]Originals:[/chikoo.title]    Kept safe (never deleted automatically)")

    console.print(
        Panel(
            "\n".join(lines),
            title="Confirm MP3 Merge Plan",
            border_style="chikoo.warn",
            padding=(0, 2),
        )
    )
