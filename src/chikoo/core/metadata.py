"""Media metadata preview using yt-dlp's Python API."""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass, field
from typing import Any

from chikoo.core.errors import DependencyError, MetadataError, friendly_error_message
from chikoo.core.options import validate_url


@dataclass(frozen=True)
class MediaPreview:
    """Lightweight metadata preview displayed before download confirmation."""

    url: str
    title: str
    site: str = "Unknown"
    uploader: str = ""
    duration_seconds: int | None = None
    is_playlist: bool = False
    item_count: int = 1
    available_heights: tuple[int, ...] = ()
    estimated_sizes: tuple[tuple[str, int], ...] = field(default_factory=tuple)  # (quality, bytes)
    entries: tuple[tuple[str, str], ...] = field(default_factory=tuple)  # (url, title)

    def estimated_size_for(self, quality: str) -> int | None:
        """Return estimated total download size in bytes for a quality key, if known."""
        for key, size_bytes in self.estimated_sizes:
            if key == quality:
                return size_bytes
        return None


def format_file_size(num_bytes: int | float | None) -> str:
    """Format an approximate byte count as KB/MB/GB without inventing values."""
    if num_bytes is None or num_bytes <= 0:
        return ""
    value = float(num_bytes)
    for unit in ("B", "KB", "MB", "GB"):
        if value < 1024 or unit == "GB":
            if unit in {"B", "KB"}:
                return f"~{value:.0f} {unit}"
            return f"~{value:.1f} {unit}"
        value /= 1024
    return f"~{value:.1f} GB"


def format_duration(seconds: int | float | None) -> str:
    """Format duration seconds as HH:MM:SS or MM:SS; returns 'Unknown' when missing."""
    if seconds is None or seconds < 0:
        return "Unknown"
    total = int(seconds)
    hours, remainder = divmod(total, 3600)
    minutes, secs = divmod(remainder, 60)
    if hours > 0:
        return f"{hours}:{minutes:02d}:{secs:02d}"
    return f"{minutes}:{secs:02d}"


def _extract_heights(info: dict[str, Any]) -> tuple[int, ...]:
    heights: set[int] = set()
    for fmt in info.get("formats") or []:
        if not isinstance(fmt, dict):
            continue
        height = fmt.get("height")
        vcodec = fmt.get("vcodec")
        if isinstance(height, int) and height > 0 and vcodec != "none":
            heights.add(height)
    return tuple(sorted(heights))


def _format_size_bytes(fmt: dict[str, Any], duration_seconds: int | None) -> int | None:
    for key in ("filesize", "filesize_approx"):
        val = fmt.get(key)
        if isinstance(val, (int, float)) and val > 0:
            return int(val)
    if duration_seconds and duration_seconds > 0:
        rate_kbps = fmt.get("tbr") or fmt.get("vbr") or fmt.get("abr")
        if isinstance(rate_kbps, (int, float)) and rate_kbps > 0:
            return int((rate_kbps * 1000.0 / 8.0) * duration_seconds)
    return None


def _estimate_quality_sizes(
    info: dict[str, Any],
    duration_seconds: int | None,
) -> tuple[tuple[str, int], ...]:
    """Estimate download size in bytes for standard quality caps using real format metadata."""
    formats = [f for f in (info.get("formats") or []) if isinstance(f, dict)]
    if not formats:
        return ()

    best_audio_bytes = 0
    best_audio_abr = -1.0
    video_candidates: list[tuple[int, int, bool, int]] = []  # (height, is_mp4, video_only, bytes)

    for fmt in formats:
        vcodec = fmt.get("vcodec")
        acodec = fmt.get("acodec")
        size = _format_size_bytes(fmt, duration_seconds)
        if not size:
            continue
        if vcodec == "none" and acodec != "none":
            abr = float(fmt.get("abr") or fmt.get("tbr") or 0.0)
            if abr > best_audio_abr:
                best_audio_abr = abr
                best_audio_bytes = size
        elif isinstance(fmt.get("height"), int) and fmt["height"] > 0 and vcodec != "none":
            is_mp4 = 1 if fmt.get("ext") == "mp4" else 0
            video_only = acodec == "none"
            video_candidates.append((fmt["height"], is_mp4, video_only, size))

    if not video_candidates:
        return ()

    targets: list[tuple[str, int | None]] = [
        ("480p", 480),
        ("720p", 720),
        ("1080p", 1080),
        ("1440p", 1440),
        ("2160p", 2160),
        ("best", None),
    ]
    results: list[tuple[str, int]] = []
    for label, cap in targets:
        matching = [c for c in video_candidates if cap is None or c[0] <= cap]
        if not matching:
            continue
        best_vid = max(matching, key=lambda c: (c[0], c[1], c[3]))
        total_bytes = best_vid[3] + (best_audio_bytes if best_vid[2] else 0)
        if total_bytes > 0:
            results.append((label, total_bytes))
    return tuple(results)


def _default_ydl_factory(opts: dict[str, Any]) -> Any:
    try:
        import yt_dlp
    except ImportError as exc:
        raise DependencyError(
            "yt-dlp is not installed. Run: python -m pip install yt-dlp"
        ) from exc
    return yt_dlp.YoutubeDL(opts)


def fetch_preview(
    raw_url: str,
    *,
    expect_playlist: bool = False,
    debug: bool = False,
    ydl_factory: Callable[[dict[str, Any]], Any] | None = None,
) -> MediaPreview:
    """Fetch metadata for a single URL or playlist without downloading media."""
    url = validate_url(raw_url)
    opts: dict[str, Any] = {
        "skip_download": True,
        "quiet": True,
        "no_warnings": True,
        "extract_flat": "in_playlist",
        "noplaylist": not expect_playlist,
        "color": "no_color",
    }
    factory = ydl_factory or _default_ydl_factory

    try:
        with factory(opts) as ydl:
            info = ydl.extract_info(url, download=False)
    except DependencyError:
        raise
    except Exception as exc:
        raise MetadataError(friendly_error_message(exc, debug=debug)) from exc

    if not isinstance(info, dict):
        raise MetadataError("No media metadata was returned for this URL.")

    is_playlist = info.get("_type") == "playlist" or bool(info.get("entries"))
    site = str(info.get("extractor_key") or info.get("extractor") or "Unknown")
    title = str(info.get("title") or "Untitled media")
    uploader = str(info.get("uploader") or info.get("channel") or "")

    if is_playlist:
        raw_entries = [e for e in (info.get("entries") or []) if isinstance(e, dict)]
        entries: list[tuple[str, str]] = []
        for entry in raw_entries:
            entry_url = str(entry.get("url") or entry.get("webpage_url") or "")
            entry_title = str(entry.get("title") or "Untitled item")
            if entry_url and not entry_url.startswith(("http://", "https://")):
                entry_url = str(entry.get("webpage_url") or entry_url)
            if entry_url:
                entries.append((entry_url, entry_title))
        return MediaPreview(
            url=url,
            title=title,
            site=site,
            uploader=uploader,
            duration_seconds=None,
            is_playlist=True,
            item_count=len(raw_entries) if raw_entries else int(info.get("playlist_count") or 0),
            available_heights=(),
            entries=tuple(entries),
        )

    duration_raw = info.get("duration")
    duration = int(duration_raw) if isinstance(duration_raw, (int, float)) else None
    return MediaPreview(
        url=url,
        title=title,
        site=site,
        uploader=uploader,
        duration_seconds=duration,
        is_playlist=False,
        item_count=1,
        available_heights=_extract_heights(info),
        estimated_sizes=_estimate_quality_sizes(info, duration),
        entries=((url, title),),
    )
