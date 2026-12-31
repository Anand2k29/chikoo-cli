"""Headless sequential MP3 merging with quality presets, gaps, and tracklists.

This module intentionally stays UI-free (no `rich` or `questionary` imports).
It uses system `ffmpeg` or the wheel-bundled binary from `imageio-ffmpeg`
without constructing shell strings.
"""

from __future__ import annotations

import contextlib
import os
import re
import shutil
import subprocess
import tempfile
import time
from collections.abc import Callable
from dataclasses import dataclass, field
from pathlib import Path

from chikoo.core.downloader import CancelToken, ProgressEvent
from chikoo.core.errors import DependencyError, JobCancelledError, ValidationError
from chikoo.platform.os_helpers import sanitize_filename

_NATURAL_CHUNK_RE = re.compile(r"(\d+)")
_FFMPEG_DURATION_RE = re.compile(r"Duration:\s*(\d+):(\d+):(\d+(?:\.\d+)?)")
_FFMPEG_AUDIO_SPEC_RE = re.compile(r"Audio:.*?(\d+)\s*Hz,\s*([^,]+).*?(?:(\d+)\s*kb/s)?")
_CUSTOM_ORDER_TOKEN_RE = re.compile(r"^(\d+)(?:\s*-\s*(\d+))?$")


@dataclass(frozen=True)
class MergePreset:
    """Quality and size-reduction profile for merged MP3 output."""

    key: str
    label: str
    description: str
    bitrate_kbps: int | None  # None = stream copy (no re-encode)
    sample_rate: int | None = 44100
    channels: int | None = 2


MERGE_PRESETS: tuple[MergePreset, ...] = (
    MergePreset(
        key="copy",
        label="Fast copy (no re-encode)",
        description="instant, zero quality loss",
        bitrate_kbps=None,
        sample_rate=None,
        channels=None,
    ),
    MergePreset(
        key="balanced",
        label="Balanced — 192 kbps stereo",
        description="recommended",
        bitrate_kbps=192,
        sample_rate=44100,
        channels=2,
    ),
    MergePreset(
        key="high",
        label="High Quality — 256 kbps stereo",
        description="rich audio",
        bitrate_kbps=256,
        sample_rate=44100,
        channels=2,
    ),
    MergePreset(
        key="compact",
        label="Compact — 128 kbps stereo",
        description="smaller file",
        bitrate_kbps=128,
        sample_rate=44100,
        channels=2,
    ),
    MergePreset(
        key="saver",
        label="Space Saver — 96 kbps stereo",
        description="long mixes",
        bitrate_kbps=96,
        sample_rate=44100,
        channels=2,
    ),
    MergePreset(
        key="voice",
        label="Voice / Speech — 64 kbps mono",
        description="smallest size",
        bitrate_kbps=64,
        sample_rate=22050,
        channels=1,
    ),
)

_PRESETS_BY_KEY: dict[str, MergePreset] = {p.key: p for p in MERGE_PRESETS}


def get_merge_preset(key: str) -> MergePreset:
    """Look up a merge preset by key."""
    preset = _PRESETS_BY_KEY.get(key)
    if preset is None:
        raise ValidationError(f"Unsupported merge quality preset: {key}")
    return preset


@dataclass(frozen=True)
class AudioTrack:
    """Metadata snapshot for a single local MP3 file."""

    path: Path
    size_bytes: int
    duration_seconds: float | None = None
    bitrate_kbps: int | None = None
    sample_rate: int | None = None
    channels: int | None = None
    modified_time: float = 0.0
    unreadable: bool = False
    error: str = ""

    @property
    def display_name(self) -> str:
        return self.path.name

    @property
    def title_stem(self) -> str:
        return self.path.stem


@dataclass(frozen=True)
class MergeOptions:
    """Validated parameters for a sequential MP3 merge operation."""

    tracks: tuple[AudioTrack, ...]
    output_path: Path
    preset_key: str = "balanced"
    gap_seconds: float = 0.0
    export_tracklist: bool = True
    normalize_volume: bool = False
    overwrite_existing: bool = False
    ffmpeg_path: str | None = None

    def __post_init__(self) -> None:
        if len(self.tracks) < 2:
            raise ValidationError("Select at least 2 MP3 files to merge.")
        if self.gap_seconds < 0 or self.gap_seconds > 30:
            raise ValidationError("Silence gap must be between 0 and 30 seconds.")
        get_merge_preset(self.preset_key)

    @property
    def preset(self) -> MergePreset:
        return get_merge_preset(self.preset_key)


@dataclass
class MergeResult:
    """Outcome summary returned after merging finishes, fails, or is cancelled."""

    status: str  # completed | failed | cancelled
    output_path: Path | None = None
    tracklist_path: Path | None = None
    merged_count: int = 0
    total_duration_seconds: float | None = None
    output_size_bytes: int = 0
    error: str = ""
    cancelled: bool = False
    used_stream_copy: bool = False
    warnings: list[str] = field(default_factory=list)


def natural_sort_key(text: str) -> list[int | str]:
    """Sort key placing `2` before `10` (case-insensitive)."""
    parts = _NATURAL_CHUNK_RE.split(text.lower())
    return [int(part) if part.isdigit() else part for part in parts]


def _probe_with_mutagen(path: Path) -> tuple[float | None, int | None, int | None, int | None]:
    from mutagen.mp3 import MP3

    audio = MP3(str(path))
    info = audio.info
    duration = float(info.length) if info and info.length and info.length > 0 else None
    bitrate_raw = getattr(info, "bitrate", None)
    bitrate = int(round(bitrate_raw / 1000)) if bitrate_raw else None
    sample_rate = int(info.sample_rate) if getattr(info, "sample_rate", None) else None
    channels = int(info.channels) if getattr(info, "channels", None) else None
    return duration, bitrate, sample_rate, channels


def _probe_with_ffmpeg(
    path: Path,
    ffmpeg_path: str,
) -> tuple[float | None, int | None, int | None, int | None]:
    proc = subprocess.run(
        [ffmpeg_path, "-hide_banner", "-i", str(path)],
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
        timeout=15,
        check=False,
    )
    stderr = proc.stderr or ""
    duration: float | None = None
    dur_match = _FFMPEG_DURATION_RE.search(stderr)
    if dur_match:
        hours, minutes, secs = dur_match.groups()
        duration = int(hours) * 3600 + int(minutes) * 60 + float(secs)

    sample_rate: int | None = None
    channels: int | None = None
    bitrate: int | None = None
    spec_match = _FFMPEG_AUDIO_SPEC_RE.search(stderr)
    if spec_match:
        sr_str, ch_str, br_str = spec_match.groups()
        sample_rate = int(sr_str)
        channels = 1 if "mono" in ch_str.lower() else 2
        if br_str:
            bitrate = int(br_str)
    return duration, bitrate, sample_rate, channels


def inspect_mp3_file(path: Path, *, ffmpeg_path: str | None = None) -> AudioTrack:
    """Inspect a single MP3 file without requiring `ffprobe`."""
    try:
        stat = path.stat()
        size_bytes = int(stat.st_size)
        modified_time = float(stat.st_mtime)
    except OSError as exc:
        return AudioTrack(
            path=path,
            size_bytes=0,
            unreadable=True,
            error=f"Cannot read file: {exc}",
        )

    if size_bytes <= 0:
        return AudioTrack(
            path=path,
            size_bytes=0,
            modified_time=modified_time,
            unreadable=True,
            error="File is empty (0 bytes).",
        )

    try:
        duration, bitrate, sample_rate, channels = _probe_with_mutagen(path)
        return AudioTrack(
            path=path,
            size_bytes=size_bytes,
            duration_seconds=duration,
            bitrate_kbps=bitrate,
            sample_rate=sample_rate,
            channels=channels,
            modified_time=modified_time,
        )
    except Exception as mutagen_exc:
        if ffmpeg_path:
            try:
                duration, bitrate, sample_rate, channels = _probe_with_ffmpeg(path, ffmpeg_path)
                if duration is not None:
                    return AudioTrack(
                        path=path,
                        size_bytes=size_bytes,
                        duration_seconds=duration,
                        bitrate_kbps=bitrate,
                        sample_rate=sample_rate,
                        channels=channels,
                        modified_time=modified_time,
                    )
            except Exception:
                pass
        return AudioTrack(
            path=path,
            size_bytes=size_bytes,
            modified_time=modified_time,
            unreadable=True,
            error=f"Could not read MP3 metadata ({mutagen_exc.__class__.__name__}).",
        )


def scan_mp3_folder(
    folder: Path,
    *,
    recursive: bool = False,
    exclude_paths: set[Path] | None = None,
    ffmpeg_path: str | None = None,
) -> list[AudioTrack]:
    """Scan a folder for `.mp3` files and return them in natural numeric order."""
    if not folder.exists() or not folder.is_dir():
        raise ValidationError(f"Folder not found: {folder}")

    excluded = {p.resolve(strict=False) for p in (exclude_paths or set())}
    iterator = folder.rglob("*") if recursive else folder.iterdir()
    mp3_files = [
        item
        for item in iterator
        if item.is_file()
        and item.suffix.lower() == ".mp3"
        and item.resolve(strict=False) not in excluded
        and not item.name.startswith(".")
        and not item.name.endswith(".tmp.mp3")
    ]
    mp3_files.sort(key=lambda p: natural_sort_key(str(p.relative_to(folder))))
    return [inspect_mp3_file(path, ffmpeg_path=ffmpeg_path) for path in mp3_files]


def sort_tracks(tracks: list[AudioTrack], mode: str) -> list[AudioTrack]:
    """Sort tracks using `natural`, `alpha`, `oldest`, `newest`, or `reverse`."""
    if mode == "natural":
        return sorted(tracks, key=lambda t: natural_sort_key(t.display_name))
    if mode == "alpha":
        return sorted(tracks, key=lambda t: t.display_name.lower())
    if mode == "oldest":
        return sorted(tracks, key=lambda t: (t.modified_time, natural_sort_key(t.display_name)))
    if mode == "newest":
        return sorted(tracks, key=lambda t: (-t.modified_time, natural_sort_key(t.display_name)))
    if mode == "reverse":
        return list(reversed(tracks))
    raise ValidationError(f"Unsupported sort mode: {mode}")


def parse_custom_order(spec: str, count: int) -> list[int]:
    """Parse a 1-based custom selection/order string such as `3,1,2,4-10`.

    Returns 0-based indices preserving the user's requested order (no duplicates).
    """
    text = (spec or "").strip()
    if not text:
        raise ValidationError("Please enter at least two track numbers (e.g. 1,3,2 or 1-5).")

    indices: list[int] = []
    seen: set[int] = set()
    for raw_token in text.split(","):
        token = raw_token.strip()
        if not token:
            continue
        match = _CUSTOM_ORDER_TOKEN_RE.match(token)
        if not match:
            raise ValidationError(f"Invalid track range '{token}'. Use numbers or ranges like 1-5.")
        start = int(match.group(1))
        end = int(match.group(2)) if match.group(2) else start
        if start < 1 or end < 1 or start > count or end > count:
            raise ValidationError(f"Track numbers must be between 1 and {count}.")
        step = 1 if start <= end else -1
        for num in range(start, end + step, step):
            idx = num - 1
            if idx not in seen:
                seen.add(idx)
                indices.append(idx)

    if len(indices) < 2:
        raise ValidationError("Please select at least 2 tracks to merge.")
    return indices


def can_stream_copy(
    tracks: list[AudioTrack] | tuple[AudioTrack, ...],
    *,
    gap_seconds: float = 0.0,
    normalize_volume: bool = False,
) -> tuple[bool, str]:
    """Check whether fast lossless stream-copy concatenation is safe."""
    if normalize_volume:
        return False, "volume normalization requires re-encoding"
    if gap_seconds > 0:
        return False, "silence gap requires re-encoding"
    if not tracks:
        return False, "no tracks selected"

    sample_rates = {t.sample_rate for t in tracks if t.sample_rate is not None}
    channel_counts = {t.channels for t in tracks if t.channels is not None}
    bitrates = {t.bitrate_kbps for t in tracks if t.bitrate_kbps is not None}
    if any(t.sample_rate is None or t.channels is None for t in tracks):
        return False, "incomplete audio metadata"
    if len(sample_rates) > 1 or len(channel_counts) > 1:
        return False, "mixed sample rates or channels detected"
    if len(bitrates) > 1:
        return False, "mixed bitrates detected"
    return True, "compatible formats — instant lossless copy"


def total_duration_seconds(
    tracks: list[AudioTrack] | tuple[AudioTrack, ...],
    *,
    gap_seconds: float = 0.0,
) -> float | None:
    """Return total merged duration in seconds, or None if any track duration is unknown."""
    if not tracks:
        return 0.0
    total = 0.0
    for track in tracks:
        if track.duration_seconds is None:
            return None
        total += track.duration_seconds
    if gap_seconds > 0 and len(tracks) > 1:
        total += gap_seconds * (len(tracks) - 1)
    return total


def estimate_output_bytes(
    tracks: list[AudioTrack] | tuple[AudioTrack, ...],
    preset: MergePreset,
    *,
    gap_seconds: float = 0.0,
) -> int | None:
    """Estimate merged MP3 size from real track sizes or duration × bitrate."""
    if preset.bitrate_kbps is None:
        return sum(t.size_bytes for t in tracks) or None
    duration = total_duration_seconds(tracks, gap_seconds=gap_seconds)
    if duration is None or duration <= 0:
        return None
    return int((preset.bitrate_kbps * 1000.0 / 8.0) * duration)


def escape_concat_path(path: Path) -> str:
    """Escape a file path safely for FFmpeg's concat demuxer list file."""
    posix = path.resolve(strict=False).as_posix()
    return posix.replace("'", r"'\''")


def build_concat_manifest(
    track_paths: list[Path],
    *,
    silence_path: Path | None = None,
) -> str:
    """Build UTF-8 content for FFmpeg's concat demuxer file."""
    lines: list[str] = []
    for idx, path in enumerate(track_paths):
        lines.append(f"file '{escape_concat_path(path)}'")
        if silence_path is not None and idx < len(track_paths) - 1:
            lines.append(f"file '{escape_concat_path(silence_path)}'")
    return "\n".join(lines) + "\n"


def format_timestamp(seconds: float) -> str:
    """Format timestamp seconds as `MM:SS` or `H:MM:SS` for tracklists."""
    total = max(0, int(round(seconds)))
    hours, remainder = divmod(total, 3600)
    minutes, secs = divmod(remainder, 60)
    if hours > 0:
        return f"{hours}:{minutes:02d}:{secs:02d}"
    return f"{minutes:02d}:{secs:02d}"


def build_tracklist_text(
    tracks: list[AudioTrack] | tuple[AudioTrack, ...],
    *,
    output_name: str,
    preset: MergePreset,
    gap_seconds: float = 0.0,
) -> str:
    """Generate a clean timestamped `.tracklist.txt` for the merged MP3."""
    tot_dur = total_duration_seconds(tracks, gap_seconds=gap_seconds)
    dur_label = format_timestamp(tot_dur) if tot_dur is not None else "Unknown"
    gap_label = f"{gap_seconds:g}s" if gap_seconds > 0 else "0s (gapless)"

    lines = [
        "Chikoo CLI — Merged MP3 Tracklist",
        f"Output: {output_name}",
        f"Tracks: {len(tracks)} | Total duration: {dur_label} | Gap: {gap_label} | Quality: {preset.label}",
        "",
    ]

    cursor = 0.0
    all_known = True
    for idx, track in enumerate(tracks, start=1):
        stamp = format_timestamp(cursor) if all_known else "--:--"
        lines.append(f"{stamp}  {idx:02d}. {track.title_stem}")
        if track.duration_seconds is None:
            all_known = False
        else:
            cursor += track.duration_seconds
            if idx < len(tracks):
                cursor += gap_seconds
    return "\n".join(lines) + "\n"


def default_merged_filename(folder: Path) -> str:
    """Generate a safe default merged filename for a folder."""
    stem = sanitize_filename(folder.name, max_length=80, fallback="merged")
    return f"{stem} - Merged.mp3"


def sanitize_merged_filename(raw_name: str, *, fallback_folder: Path) -> str:
    """Sanitize a user-provided merged MP3 filename and ensure `.mp3` suffix."""
    text = (raw_name or "").strip()
    if not text:
        return default_merged_filename(fallback_folder)
    if text.lower().endswith(".mp3"):
        text = text[:-4]
    cleaned = sanitize_filename(text, max_length=110, fallback="merged")
    return f"{cleaned}.mp3"


def build_ffmpeg_merge_cmd(
    *,
    ffmpeg_path: str,
    manifest_path: Path,
    temp_output_path: Path,
    preset: MergePreset,
    use_stream_copy: bool,
    normalize_volume: bool = False,
) -> list[str]:
    """Construct a safe FFmpeg argument list (never uses shell=True)."""
    cmd = [
        ffmpeg_path,
        "-y",
        "-hide_banner",
        "-loglevel",
        "error",
        "-f",
        "concat",
        "-safe",
        "0",
        "-i",
        str(manifest_path),
        "-vn",
    ]
    if use_stream_copy:
        cmd.extend(["-c:a", "copy", "-map_metadata", "-1"])
    else:
        bitrate = f"{preset.bitrate_kbps or 192}k"
        sample_rate = str(preset.sample_rate or 44100)
        channels = str(preset.channels or 2)
        if normalize_volume:
            cmd.extend(["-af", "loudnorm=I=-14:TP=-1.5:LRA=11"])
        cmd.extend(
            [
                "-c:a",
                "libmp3lame",
                "-b:a",
                bitrate,
                "-ar",
                sample_rate,
                "-ac",
                channels,
            ]
        )
    cmd.extend(["-progress", "pipe:1", "-nostats", str(temp_output_path)])
    return cmd


def _generate_silence_mp3(
    *,
    ffmpeg_path: str,
    output_path: Path,
    duration_seconds: float,
    sample_rate: int,
    channels: int,
    bitrate_kbps: int,
) -> None:
    layout = "mono" if channels == 1 else "stereo"
    cmd = [
        ffmpeg_path,
        "-y",
        "-hide_banner",
        "-loglevel",
        "error",
        "-f",
        "lavfi",
        "-i",
        f"anullsrc=channel_layout={layout}:sample_rate={sample_rate}",
        "-t",
        f"{duration_seconds:.3f}",
        "-c:a",
        "libmp3lame",
        "-b:a",
        f"{bitrate_kbps}k",
        str(output_path),
    ]
    proc = subprocess.run(cmd, capture_output=True, text=True, check=False, timeout=30)
    if proc.returncode != 0 or not output_path.exists():
        detail = (proc.stderr or "").strip() or "unknown FFmpeg error"
        raise RuntimeError(f"Could not generate silence gap: {detail}")


def check_free_disk_space(output_dir: Path, required_bytes: int | None) -> tuple[bool, int | None]:
    """Return `(has_enough_space, free_bytes)` with a small safety buffer."""
    try:
        free_bytes = shutil.disk_usage(output_dir).free
    except OSError:
        return True, None
    if required_bytes is None or required_bytes <= 0:
        return True, free_bytes
    buffer = max(5 * 1024 * 1024, int(required_bytes * 0.15))
    return free_bytes >= (required_bytes + buffer), free_bytes


def merge_mp3_tracks(
    options: MergeOptions,
    *,
    on_progress: Callable[[ProgressEvent], None] | None = None,
    cancel_token: CancelToken | None = None,
    popen_factory: Callable[..., subprocess.Popen[str]] | None = None,
    silence_generator: Callable[..., None] | None = None,
) -> MergeResult:
    """Merge `options.tracks` sequentially into `options.output_path` atomically."""
    if not options.ffmpeg_path:
        raise DependencyError(
            "FFmpeg is not available. Open Settings & Dependency Check (option 7) for setup details."
        )

    token = cancel_token or CancelToken()
    preset = options.preset
    copy_ok, _ = can_stream_copy(
        options.tracks,
        gap_seconds=options.gap_seconds,
        normalize_volume=options.normalize_volume,
    )
    use_stream_copy = preset.key == "copy" and copy_ok
    warnings: list[str] = []
    if preset.key == "copy" and not copy_ok:
        preset = get_merge_preset("balanced")
        reason = "volume normalization" if options.normalize_volume else "compatibility"
        warnings.append(f"Switched to Balanced (192 kbps) re-encoding for {reason}.")

    output_path = options.output_path.resolve(strict=False)
    output_path.parent.mkdir(parents=True, exist_ok=True)
    if output_path.exists() and not options.overwrite_existing:
        raise ValidationError(f"Output file already exists: {output_path.name}")

    tot_duration = total_duration_seconds(options.tracks, gap_seconds=options.gap_seconds)
    temp_out = output_path.parent / f".{output_path.stem}.{os.getpid()}.tmp.mp3"
    start_time = time.monotonic()

    def emit(event: ProgressEvent) -> None:
        if on_progress is not None:
            on_progress(event)

    try:
        with tempfile.TemporaryDirectory(prefix="chikoo_merge_") as tmp_dir:
            tmp_root = Path(tmp_dir)
            silence_path: Path | None = None
            if options.gap_seconds > 0:
                silence_path = tmp_root / "silence.mp3"
                gen = silence_generator or _generate_silence_mp3
                gen(
                    ffmpeg_path=options.ffmpeg_path,
                    output_path=silence_path,
                    duration_seconds=options.gap_seconds,
                    sample_rate=preset.sample_rate or 44100,
                    channels=preset.channels or 2,
                    bitrate_kbps=preset.bitrate_kbps or 192,
                )

            manifest_path = tmp_root / "concat_list.txt"
            manifest_content = build_concat_manifest(
                [t.path for t in options.tracks],
                silence_path=silence_path,
            )
            manifest_path.write_text(manifest_content, encoding="utf-8")

            cmd = build_ffmpeg_merge_cmd(
                ffmpeg_path=options.ffmpeg_path,
                manifest_path=manifest_path,
                temp_output_path=temp_out,
                preset=preset,
                use_stream_copy=use_stream_copy,
                normalize_volume=options.normalize_volume,
            )
            factory = popen_factory or subprocess.Popen
            proc = factory(
                cmd,
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
                text=True,
                encoding="utf-8",
                errors="replace",
            )

            emit(
                ProgressEvent(
                    status="downloading",
                    title=f"Merging {len(options.tracks)} MP3s → {output_path.name}",
                    filename=output_path.name,
                    item_index=1,
                    total_items=1,
                    percent=0.0 if tot_duration else None,
                )
            )

            assert proc.stdout is not None
            try:
                for raw_line in proc.stdout:
                    if token.is_cancelled:
                        proc.terminate()
                        with contextlib.suppress(Exception):
                            proc.wait(timeout=5)
                        raise JobCancelledError("Merge cancelled by user.")
                    line = raw_line.strip()
                    if line.startswith(("out_time_us=", "out_time_ms=")):
                        value_str = line.split("=", 1)[1].strip()
                        if value_str.isdigit() and tot_duration and tot_duration > 0:
                            elapsed_media = int(value_str) / 1_000_000.0
                            pct = max(0.0, min(99.9, (elapsed_media / tot_duration) * 100.0))
                            wall = max(0.1, time.monotonic() - start_time)
                            eta: int | None = None
                            if pct > 1.0:
                                rate = elapsed_media / wall
                                if rate > 0:
                                    eta = max(0, int((tot_duration - elapsed_media) / rate))
                            emit(
                                ProgressEvent(
                                    status="downloading",
                                    title=f"Merging {len(options.tracks)} MP3s → {output_path.name}",
                                    filename=output_path.name,
                                    item_index=1,
                                    total_items=1,
                                    percent=pct,
                                    eta_seconds=eta,
                                )
                            )
                stderr_out = proc.stderr.read() if proc.stderr is not None else ""
                returncode = proc.wait()
            except KeyboardInterrupt:
                proc.terminate()
                with contextlib.suppress(Exception):
                    proc.wait(timeout=5)
                raise JobCancelledError("Merge cancelled by user.") from None

            if returncode != 0 or not temp_out.exists() or temp_out.stat().st_size == 0:
                detail = (stderr_out or "").strip() or f"FFmpeg exited with code {returncode}."
                with contextlib.suppress(OSError):
                    temp_out.unlink()
                return MergeResult(
                    status="failed",
                    error=detail,
                    warnings=warnings,
                    used_stream_copy=use_stream_copy,
                )

            os.replace(temp_out, output_path)
            final_size = output_path.stat().st_size

            tracklist_path: Path | None = None
            if options.export_tracklist:
                tracklist_path = output_path.with_suffix(".tracklist.txt")
                tracklist_content = build_tracklist_text(
                    options.tracks,
                    output_name=output_path.name,
                    preset=preset,
                    gap_seconds=options.gap_seconds,
                )
                tracklist_path.write_text(tracklist_content, encoding="utf-8")

            emit(
                ProgressEvent(
                    status="finished",
                    title=output_path.name,
                    filename=output_path.name,
                    item_index=1,
                    total_items=1,
                    percent=100.0,
                    completed_count=1,
                )
            )
            return MergeResult(
                status="completed",
                output_path=output_path,
                tracklist_path=tracklist_path,
                merged_count=len(options.tracks),
                total_duration_seconds=tot_duration,
                output_size_bytes=final_size,
                used_stream_copy=use_stream_copy,
                warnings=warnings,
            )
    except JobCancelledError:
        with contextlib.suppress(OSError):
            temp_out.unlink()
        emit(ProgressEvent(status="cancelled", title="Merge cancelled safely"))
        return MergeResult(status="cancelled", cancelled=True, warnings=warnings)
    except DependencyError:
        with contextlib.suppress(OSError):
            temp_out.unlink()
        raise
    except Exception as exc:
        with contextlib.suppress(OSError):
            temp_out.unlink()
        return MergeResult(status="failed", error=str(exc), warnings=warnings)


def move_originals_to_subfolder(
    tracks: list[AudioTrack] | tuple[AudioTrack, ...],
    subfolder_name: str = "Individual Tracks",
) -> tuple[int, list[str]]:
    """Move original MP3 files safely into a subfolder inside their parent directory."""
    moved = 0
    errors: list[str] = []
    for track in tracks:
        src = track.path
        if not src.exists():
            continue
        dest_dir = src.parent / sanitize_filename(subfolder_name, max_length=60, fallback="Individual Tracks")
        dest_dir.mkdir(parents=True, exist_ok=True)
        dest = dest_dir / src.name
        if dest.exists():
            errors.append(f"Skipped '{src.name}' (already exists in '{dest_dir.name}').")
            continue
        try:
            shutil.move(str(src), str(dest))
            moved += 1
        except OSError as exc:
            errors.append(f"Could not move '{src.name}': {exc}")
    return moved, errors


def delete_original_tracks(tracks: list[AudioTrack] | tuple[AudioTrack, ...]) -> tuple[int, list[str]]:
    """Delete original MP3 files (call ONLY after explicit double confirmation)."""
    deleted = 0
    errors: list[str] = []
    for track in tracks:
        try:
            if track.path.exists():
                track.path.unlink()
                deleted += 1
        except OSError as exc:
            errors.append(f"Could not delete '{track.path.name}': {exc}")
    return deleted, errors
