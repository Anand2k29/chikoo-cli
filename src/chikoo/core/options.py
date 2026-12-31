"""Validated download options, URL validation, and safe yt-dlp option mapping."""

from __future__ import annotations

import re
from collections.abc import Callable
from dataclasses import dataclass
from pathlib import Path
from typing import Any
from urllib.parse import urlparse

from chikoo.core.errors import ValidationError
from chikoo.platform.os_helpers import sanitize_filename, validate_output_dir

_QUALITY_HEIGHT_MAP: dict[str, int | None] = {
    "480p": 480,
    "720p": 720,
    "1080p": 1080,
    "1440p": 1440,
    "2160p": 2160,
    "best": None,
}
_SAFE_TEMPLATE_RE = re.compile(r"^[a-zA-Z0-9_\-\.\(\)%\s\[\]/]+$")
_PLAYLIST_ITEMS_RE = re.compile(r"^\d+(?:\s*-\s*\d+)?(?:\s*,\s*\d+(?:\s*-\s*\d+)?)*$")
_SUBTITLE_LANG_RE = re.compile(r"^(?:auto|[a-zA-Z]{2,3}(?:-[a-zA-Z0-9]{2,4})?)$")


def parse_timestamp_seconds(raw: str) -> int:
    """Parse `SS`, `MM:SS`, or `HH:MM:SS` into non-negative seconds."""
    text = (raw or "").strip()
    if not text:
        raise ValidationError("Timestamp cannot be empty.")
    parts = text.split(":")
    if len(parts) > 3 or not all(p.isdigit() for p in parts):
        raise ValidationError(f"Invalid timestamp '{text}'. Use SS, MM:SS, or HH:MM:SS.")
    nums = [int(p) for p in parts]
    if len(nums) == 1:
        return nums[0]
    if len(nums) == 2:
        if nums[1] >= 60:
            raise ValidationError(f"Invalid seconds in '{text}'.")
        return nums[0] * 60 + nums[1]
    if nums[1] >= 60 or nums[2] >= 60:
        raise ValidationError(f"Invalid minutes/seconds in '{text}'.")
    return nums[0] * 3600 + nums[1] * 60 + nums[2]


def validate_clip_range(start_raw: str, end_raw: str) -> tuple[int, int]:
    """Validate a `(start_seconds, end_seconds)` clip trim range."""
    start_s = parse_timestamp_seconds(start_raw)
    end_s = parse_timestamp_seconds(end_raw)
    if end_s <= start_s:
        raise ValidationError("Clip end time must be after the start time.")
    return start_s, end_s


def validate_playlist_items(raw: str) -> str:
    """Validate a playlist item selection string such as `1-5, 8`."""
    text = (raw or "").strip()
    if not text:
        return ""
    if not _PLAYLIST_ITEMS_RE.match(text):
        raise ValidationError("Use numbers or ranges like '1-5' or '1-3, 7, 10'.")
    return re.sub(r"\s+", "", text)


def validate_subtitle_lang(raw: str) -> str:
    """Validate a subtitle selector (`''`, `'auto'`, `'en'`, `'hi'`, `'en-US'`, etc.)."""
    text = (raw or "").strip().lower()
    if not text or text == "off":
        return ""
    if not _SUBTITLE_LANG_RE.match(text):
        raise ValidationError("Use a short language code like 'en', 'hi', or 'auto'.")
    return text


@dataclass(frozen=True)
class DownloadOptions:
    """Validated options for a single, playlist, audio, or batch job."""

    output_dir: Path
    quality: str = "1080p"
    container: str = "mp4"
    audio_only: bool = False
    audio_bitrate: str = "192"
    numbering_style: str = "pad3"  # pad3 | pad2 | title | custom
    filename_template: str = "%(title).120s.%(ext)s"
    playlist_subfolder: bool = True
    playlist_title: str = ""
    skip_existing: bool = True
    overwrite_existing: bool = False
    is_playlist: bool = False
    archive_path: Path | None = None
    ffmpeg_available: bool = True
    ffmpeg_location: str | None = None
    debug: bool = False
    # Optional Wave 1 extras (all off by default to preserve Express flow)
    clip_start: str = ""
    clip_end: str = ""
    subtitle_lang: str = ""
    embed_subtitles: bool = True
    embed_metadata: bool = False
    embed_thumbnail: bool = False
    playlist_items: str = ""

    def __post_init__(self) -> None:
        if self.quality not in _QUALITY_HEIGHT_MAP:
            raise ValidationError(f"Unsupported quality choice: {self.quality}")
        if self.container not in {"mp4", "mkv", "webm", "best"}:
            raise ValidationError(f"Unsupported container choice: {self.container}")
        if self.audio_bitrate not in {"128", "192", "256", "320"}:
            raise ValidationError(f"Unsupported audio bitrate: {self.audio_bitrate}")
        if self.numbering_style not in {"pad3", "pad2", "title", "custom"}:
            raise ValidationError(f"Unsupported numbering style: {self.numbering_style}")
        validate_filename_template(self.filename_template)
        if self.clip_start or self.clip_end:
            validate_clip_range(self.clip_start, self.clip_end)
        if self.subtitle_lang:
            validate_subtitle_lang(self.subtitle_lang)
        if self.playlist_items:
            validate_playlist_items(self.playlist_items)

    @property
    def active_extras_summary(self) -> list[str]:
        """Short human-readable tags for enabled optional extras."""
        tags: list[str] = []
        if self.clip_start and self.clip_end:
            tags.append(f"Clip {self.clip_start}–{self.clip_end}")
        if self.playlist_items:
            tags.append(f"Items {validate_playlist_items(self.playlist_items)}")
        if self.subtitle_lang:
            tags.append("Subs (auto)" if self.subtitle_lang == "auto" else f"Subs ({self.subtitle_lang})")
        if self.embed_thumbnail or self.embed_metadata:
            parts = []
            if self.embed_thumbnail:
                parts.append("art")
            if self.embed_metadata:
                parts.append("tags")
            tags.append(" + ".join(parts).capitalize())
        return tags


def validate_url(raw_url: str) -> str:
    """Validate that a string is a safe HTTP/HTTPS media URL."""
    url = (raw_url or "").strip()
    if not url:
        raise ValidationError("Please enter a URL.")
    if any(ch.isspace() for ch in url):
        raise ValidationError("URL cannot contain spaces.")

    parsed = urlparse(url)
    if parsed.scheme.lower() not in {"http", "https"}:
        raise ValidationError("Only http:// and https:// URLs are supported.")
    if not parsed.netloc or ("." not in parsed.netloc and parsed.hostname != "localhost"):
        raise ValidationError("Please enter a valid web URL with a domain name.")
    return url


def parse_batch_urls(raw_text: str) -> tuple[list[str], list[tuple[int, str, str]]]:
    """Parse pasted text containing one URL per line.

    Returns `(valid_urls, invalid_entries)` where each invalid entry is
    `(line_number, raw_line, reason)`. Preserves order and deduplicates.
    """
    valid: list[str] = []
    seen: set[str] = set()
    invalid: list[tuple[int, str, str]] = []

    for lineno, raw_line in enumerate(raw_text.splitlines(), start=1):
        stripped = raw_line.strip()
        if not stripped or stripped.startswith("#"):
            continue
        try:
            url = validate_url(stripped)
        except ValidationError as exc:
            invalid.append((lineno, stripped, str(exc)))
            continue
        if url not in seen:
            seen.add(url)
            valid.append(url)
    return valid, invalid


def load_batch_file(file_path: str | Path) -> tuple[list[str], list[tuple[int, str, str]]]:
    """Read and validate URLs from a local UTF-8 text file."""
    path = Path(file_path).expanduser()
    if not path.exists() or not path.is_file():
        raise ValidationError(f"Batch file not found: {path}")
    try:
        content = path.read_text(encoding="utf-8")
    except OSError as exc:
        raise ValidationError(f"Could not read batch file: {exc}") from exc
    return parse_batch_urls(content)


def validate_filename_template(template: str) -> str:
    """Ensure a custom output filename template cannot escape the output folder."""
    text = (template or "").strip()
    if not text:
        raise ValidationError("Filename template cannot be empty.")
    if text.startswith(("/", "\\")) or ".." in text or ":" in text:
        raise ValidationError(
            "Filename template must stay inside the destination folder (no absolute paths or '..')."
        )
    if "%(ext)s" not in text:
        raise ValidationError("Filename template must include '%(ext)s'.")
    if not _SAFE_TEMPLATE_RE.match(text):
        raise ValidationError(
            "Filename template contains unsupported characters. "
            "Use letters, numbers, spaces, '-', '_', '.', '()', '[]', or yt-dlp placeholders."
        )
    return text


def build_outtmpl(options: DownloadOptions) -> str:
    """Build a safe yt-dlp output path template."""
    base_dir = validate_output_dir(options.output_dir)

    if options.is_playlist and options.playlist_subfolder:
        folder_name = (
            sanitize_filename(options.playlist_title, max_length=80)
            if options.playlist_title
            else "%(playlist_title|Playlist).80s"
        )
        target_dir = base_dir / folder_name
    else:
        target_dir = base_dir

    if options.numbering_style == "custom":
        name_tpl = validate_filename_template(options.filename_template)
    elif options.is_playlist and options.numbering_style == "pad3":
        name_tpl = "%(playlist_index|000)03d - %(title).120s.%(ext)s"
    elif options.is_playlist and options.numbering_style == "pad2":
        name_tpl = "%(playlist_index|00)02d - %(title).120s.%(ext)s"
    else:
        name_tpl = "%(title).120s.%(ext)s"

    return str(target_dir / name_tpl)


def format_selector_note(options: DownloadOptions) -> str:
    """Explain merge or codec behavior for the chosen format."""
    if options.audio_only:
        if options.ffmpeg_available:
            return f"Audio extracted to MP3 ({options.audio_bitrate} kbps) using FFmpeg."
        return "FFmpeg is not available. MP3 conversion requires FFmpeg."
    if not options.ffmpeg_available:
        return (
            "FFmpeg not detected: falling back to pre-merged single-file streams. "
            "Higher resolutions may require FFmpeg for merging."
        )
    if options.container == "mp4":
        return "Prefers MP4/H.264/AAC where available; merges separate streams via FFmpeg if needed."
    if options.container == "mkv":
        return "Merges best matching streams into MKV via FFmpeg (broadest codec compatibility)."
    if options.container == "webm":
        return "Prefers native WebM streams where available."
    return "Selects the best compatible video and audio streams automatically."


def build_format_selector(
    *,
    quality: str,
    container: str,
    audio_only: bool,
    ffmpeg_available: bool,
) -> str:
    """Build a reliable yt-dlp format selector string."""
    if audio_only:
        return "bestaudio/best"

    max_height = _QUALITY_HEIGHT_MAP.get(quality)
    height_filter = f"[height<={max_height}]" if max_height else ""

    if not ffmpeg_available:
        if container == "mp4":
            return f"best[ext=mp4]{height_filter}/best{height_filter}/best"
        if container == "webm":
            return f"best[ext=webm]{height_filter}/best{height_filter}/best"
        return f"best{height_filter}/best"

    if container == "mp4":
        return (
            f"bestvideo[ext=mp4]{height_filter}+bestaudio[ext=m4a]/"
            f"bestvideo{height_filter}+bestaudio/"
            f"best[ext=mp4]{height_filter}/best{height_filter}/best"
        )
    if container == "webm":
        return (
            f"bestvideo[ext=webm]{height_filter}+bestaudio[ext=webm]/"
            f"bestvideo{height_filter}+bestaudio/"
            f"best[ext=webm]{height_filter}/best{height_filter}/best"
        )
    return f"bestvideo{height_filter}+bestaudio/best{height_filter}/best"


def build_ydl_opts(
    options: DownloadOptions,
    *,
    progress_hooks: list[Callable[[dict[str, Any]], None]] | None = None,
    postprocessor_hooks: list[Callable[[dict[str, Any]], None]] | None = None,
    logger: Any | None = None,
) -> dict[str, Any]:
    """Construct the yt-dlp `YoutubeDL` configuration dictionary.

    Safety guarantees:
    - Never reads browser cookies automatically.
    - Never constructs shell strings.
    - Enables resumable partial downloads (`continuedl=True`).
    - Respects `nooverwrites` unless user explicitly confirmed overwriting.
    """
    fmt = build_format_selector(
        quality=options.quality,
        container=options.container,
        audio_only=options.audio_only,
        ffmpeg_available=options.ffmpeg_available,
    )

    ydl_opts: dict[str, Any] = {
        "format": fmt,
        "outtmpl": build_outtmpl(options),
        "continuedl": True,
        "nooverwrites": not options.overwrite_existing,
        "restrictfilenames": False,
        "windowsfilenames": True,
        "noplaylist": not options.is_playlist,
        "ignoreerrors": options.is_playlist,
        "retries": 3,
        "fragment_retries": 3,
        "quiet": True,
        "no_warnings": not options.debug,
        "noprogress": True,
        "color": "no_color",
    }

    if options.archive_path and options.skip_existing:
        options.archive_path.parent.mkdir(parents=True, exist_ok=True)
        ydl_opts["download_archive"] = str(options.archive_path)

    if options.ffmpeg_location:
        ydl_opts["ffmpeg_location"] = options.ffmpeg_location

    postprocessors: list[dict[str, Any]] = []
    if options.audio_only:
        postprocessors.append(
            {
                "key": "FFmpegExtractAudio",
                "preferredcodec": "mp3",
                "preferredquality": options.audio_bitrate,
            }
        )
    elif options.ffmpeg_available and options.container in {"mp4", "mkv", "webm"}:
        ydl_opts["merge_output_format"] = options.container

    if options.playlist_items:
        ydl_opts["playlist_items"] = validate_playlist_items(options.playlist_items)

    if options.clip_start and options.clip_end:
        start_s, end_s = validate_clip_range(options.clip_start, options.clip_end)
        # Lazy import avoids pulling yt-dlp on startup
        from yt_dlp.utils import download_range_func

        ydl_opts["download_ranges"] = download_range_func(None, [(start_s, end_s)])
        ydl_opts["force_keyframes_at_cuts"] = True

    if options.subtitle_lang:
        lang = validate_subtitle_lang(options.subtitle_lang)
        ydl_opts["writesubtitles"] = True
        if lang == "auto":
            ydl_opts["writeautomaticsub"] = True
            ydl_opts["subtitleslangs"] = ["en", "en.*"]
        else:
            ydl_opts["writeautomaticsub"] = True
            ydl_opts["subtitleslangs"] = [lang]
        if options.embed_subtitles and options.ffmpeg_available and not options.audio_only:
            ydl_opts["embedsubtitles"] = True

    if options.embed_metadata and options.ffmpeg_available:
        postprocessors.append({"key": "FFmpegMetadata", "add_metadata": True})

    if options.embed_thumbnail and options.ffmpeg_available:
        ydl_opts["writethumbnail"] = True
        postprocessors.append({"key": "EmbedThumbnail"})

    if postprocessors:
        ydl_opts["postprocessors"] = postprocessors

    if progress_hooks:
        ydl_opts["progress_hooks"] = progress_hooks
    if postprocessor_hooks:
        ydl_opts["postprocessor_hooks"] = postprocessor_hooks
    if logger is not None:
        ydl_opts["logger"] = logger

    return ydl_opts
