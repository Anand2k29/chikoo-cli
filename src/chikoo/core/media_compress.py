"""Headless local MP3 & MP4 compression powered by FFmpeg (no UI imports)."""

from __future__ import annotations

import contextlib
import os
import re
import subprocess
import time
from collections.abc import Callable
from dataclasses import dataclass
from pathlib import Path

from chikoo.core.downloader import CancelToken, ProgressEvent
from chikoo.core.errors import DependencyError, JobCancelledError, ValidationError
from chikoo.platform.os_helpers import sanitize_filename

_FFMPEG_DURATION_RE = re.compile(r"Duration:\s*(\d+):(\d+):(\d+(?:\.\d+)?)")
_FFMPEG_VIDEO_RES_RE = re.compile(r"Video:.*?,\s*(\d{2,5})x(\d{2,5})")
_FFMPEG_BITRATE_RE = re.compile(r"bitrate:\s*(\d+)\s*kb/s")


@dataclass(frozen=True)
class MP3CompressPreset:
    """Target bitrate & channel profile for shrinking a local MP3."""

    key: str
    label: str
    description: str
    bitrate_kbps: int
    sample_rate: int
    channels: int


@dataclass(frozen=True)
class MP4CompressPreset:
    """H.264 CRF compression profile for shrinking a local MP4."""

    key: str
    label: str
    description: str
    crf: int
    preset_speed: str
    audio_bitrate_kbps: int
    default_max_height: int | None = None


MP3_COMPRESS_PRESETS: tuple[MP3CompressPreset, ...] = (
    MP3CompressPreset(
        key="compact",
        label="Compact — 128 kbps stereo",
        description="balanced music size reduction",
        bitrate_kbps=128,
        sample_rate=44100,
        channels=2,
    ),
    MP3CompressPreset(
        key="saver",
        label="Space Saver — 96 kbps stereo",
        description="noticeably smaller for long mixes",
        bitrate_kbps=96,
        sample_rate=44100,
        channels=2,
    ),
    MP3CompressPreset(
        key="voice",
        label="Voice / Speech — 64 kbps mono",
        description="smallest size for podcasts & lectures",
        bitrate_kbps=64,
        sample_rate=22050,
        channels=1,
    ),
)

MP4_COMPRESS_PRESETS: tuple[MP4CompressPreset, ...] = (
    MP4CompressPreset(
        key="balanced",
        label="Balanced — CRF 23",
        description="near-original look, smaller file",
        crf=23,
        preset_speed="medium",
        audio_bitrate_kbps=128,
        default_max_height=None,
    ),
    MP4CompressPreset(
        key="compact",
        label="Compact — CRF 28 (cap 720p)",
        description="great shrinkage for sharing",
        crf=28,
        preset_speed="medium",
        audio_bitrate_kbps=96,
        default_max_height=720,
    ),
    MP4CompressPreset(
        key="tiny",
        label="Tiny — CRF 32 (cap 480p)",
        description="smallest size for chat/WhatsApp",
        crf=32,
        preset_speed="medium",
        audio_bitrate_kbps=64,
        default_max_height=480,
    ),
)

_MP3_BY_KEY = {p.key: p for p in MP3_COMPRESS_PRESETS}
_MP4_BY_KEY = {p.key: p for p in MP4_COMPRESS_PRESETS}


def get_mp3_preset(key: str) -> MP3CompressPreset:
    preset = _MP3_BY_KEY.get(key)
    if preset is None:
        raise ValidationError(f"Unsupported MP3 compression preset: {key}")
    return preset


def get_mp4_preset(key: str) -> MP4CompressPreset:
    preset = _MP4_BY_KEY.get(key)
    if preset is None:
        raise ValidationError(f"Unsupported MP4 compression preset: {key}")
    return preset


@dataclass(frozen=True)
class LocalMediaInfo:
    """Basic metadata inspected from a local MP3 or MP4 file without ffprobe."""

    path: Path
    media_type: str  # "mp3" | "mp4"
    size_bytes: int
    duration_seconds: float | None = None
    bitrate_kbps: int | None = None
    width: int | None = None
    height: int | None = None

    @property
    def resolution_label(self) -> str:
        if self.width and self.height:
            return f"{self.width}×{self.height}"
        return "Unknown"


@dataclass(frozen=True)
class CompressResult:
    """Outcome summary returned after local compression finishes, fails, or cancels."""

    status: str  # completed | failed | cancelled
    output_path: Path | None = None
    original_bytes: int = 0
    output_bytes: int = 0
    duration_seconds: float | None = None
    error: str = ""
    cancelled: bool = False

    @property
    def saved_percent(self) -> float | None:
        if self.original_bytes <= 0 or self.output_bytes <= 0:
            return None
        return ((self.original_bytes - self.output_bytes) / self.original_bytes) * 100.0


def inspect_local_media(path: Path, *, ffmpeg_path: str | None = None) -> LocalMediaInfo:
    """Inspect a local MP3 or video file using `mutagen` (for MP3) and `ffmpeg -i`."""
    resolved = path.expanduser().resolve(strict=False)
    if not resolved.exists() or not resolved.is_file():
        raise ValidationError(f"File not found: {resolved}")
    size_bytes = int(resolved.stat().st_size)
    if size_bytes <= 0:
        raise ValidationError("Selected file is empty (0 bytes).")

    ext = resolved.suffix.lower()
    media_type = "mp3" if ext == ".mp3" else "mp4"
    duration: float | None = None
    bitrate: int | None = None
    width: int | None = None
    height: int | None = None

    if media_type == "mp3":
        with contextlib.suppress(Exception):
            from mutagen.mp3 import MP3

            audio = MP3(str(resolved))
            if audio.info:
                if audio.info.length and audio.info.length > 0:
                    duration = float(audio.info.length)
                if getattr(audio.info, "bitrate", None):
                    bitrate = int(round(audio.info.bitrate / 1000))

    if ffmpeg_path and (duration is None or media_type == "mp4"):
        with contextlib.suppress(Exception):
            proc = subprocess.run(
                [ffmpeg_path, "-hide_banner", "-i", str(resolved)],
                capture_output=True,
                text=True,
                encoding="utf-8",
                errors="replace",
                timeout=15,
                check=False,
            )
            stderr = proc.stderr or ""
            dur_match = _FFMPEG_DURATION_RE.search(stderr)
            if dur_match and duration is None:
                h, m, s = dur_match.groups()
                duration = int(h) * 3600 + int(m) * 60 + float(s)
            br_match = _FFMPEG_BITRATE_RE.search(stderr)
            if br_match and bitrate is None:
                bitrate = int(br_match.group(1))
            res_match = _FFMPEG_VIDEO_RES_RE.search(stderr)
            if res_match:
                width = int(res_match.group(1))
                height = int(res_match.group(2))

    return LocalMediaInfo(
        path=resolved,
        media_type=media_type,
        size_bytes=size_bytes,
        duration_seconds=duration,
        bitrate_kbps=bitrate,
        width=width,
        height=height,
    )


def estimate_mp3_compressed_bytes(info: LocalMediaInfo, preset: MP3CompressPreset) -> int | None:
    """Estimate output MP3 size honestly from real duration × target bitrate."""
    if info.duration_seconds is None or info.duration_seconds <= 0:
        return None
    return int((preset.bitrate_kbps * 1000.0 / 8.0) * info.duration_seconds)


def default_compressed_output_path(source: Path, *, suffix_tag: str = "compressed") -> Path:
    """Generate a safe default compressed filename beside the original file."""
    ext = source.suffix.lower() if source.suffix.lower() in {".mp3", ".mp4"} else ".mp4"
    stem = sanitize_filename(f"{source.stem} - {suffix_tag}", max_length=100, fallback="compressed")
    return source.parent / f"{stem}{ext}"


def build_mp3_compress_cmd(
    *,
    ffmpeg_path: str,
    input_path: Path,
    temp_output_path: Path,
    preset: MP3CompressPreset,
) -> list[str]:
    """Build safe FFmpeg argument list for local MP3 compression."""
    return [
        ffmpeg_path,
        "-y",
        "-hide_banner",
        "-loglevel",
        "error",
        "-i",
        str(input_path),
        "-vn",
        "-c:a",
        "libmp3lame",
        "-b:a",
        f"{preset.bitrate_kbps}k",
        "-ar",
        str(preset.sample_rate),
        "-ac",
        str(preset.channels),
        "-map_metadata",
        "0",
        "-progress",
        "pipe:1",
        "-nostats",
        str(temp_output_path),
    ]


def build_mp4_compress_cmd(
    *,
    ffmpeg_path: str,
    input_path: Path,
    temp_output_path: Path,
    preset: MP4CompressPreset,
    max_height: int | None = None,
) -> list[str]:
    """Build safe FFmpeg argument list for H.264/AAC MP4 compression (never upscales)."""
    cmd = [
        ffmpeg_path,
        "-y",
        "-hide_banner",
        "-loglevel",
        "error",
        "-i",
        str(input_path),
    ]
    cap_h = max_height if max_height is not None else preset.default_max_height
    if cap_h and cap_h > 0:
        # Scale down only if input height > cap_h; keep even dimensions for yuv420p
        cmd.extend(["-vf", f"scale=-2:'min({cap_h},ih)'"])
    cmd.extend(
        [
            "-c:v",
            "libx264",
            "-crf",
            str(preset.crf),
            "-preset",
            preset.preset_speed,
            "-pix_fmt",
            "yuv420p",
            "-c:a",
            "aac",
            "-b:a",
            f"{preset.audio_bitrate_kbps}k",
            "-movflags",
            "+faststart",
            "-progress",
            "pipe:1",
            "-nostats",
            str(temp_output_path),
        ]
    )
    return cmd


def compress_media_file(
    *,
    info: LocalMediaInfo,
    output_path: Path,
    ffmpeg_path: str | None,
    cmd: list[str],
    overwrite_existing: bool = False,
    on_progress: Callable[[ProgressEvent], None] | None = None,
    cancel_token: CancelToken | None = None,
    popen_factory: Callable[..., subprocess.Popen[str]] | None = None,
) -> CompressResult:
    """Execute an FFmpeg compression command atomically with honest progress."""
    if not ffmpeg_path:
        raise DependencyError(
            "FFmpeg is not available. Open Settings & updates (option 7) for setup details."
        )
    resolved_out = output_path.resolve(strict=False)
    if resolved_out == info.path.resolve(strict=False):
        raise ValidationError("Output file must have a different name than the original.")
    if resolved_out.exists() and not overwrite_existing:
        raise ValidationError(f"Output file already exists: {resolved_out.name}")

    resolved_out.parent.mkdir(parents=True, exist_ok=True)
    # Replace final path slot in `cmd` with an atomic temp file path
    temp_out = resolved_out.parent / f".{resolved_out.stem}.{os.getpid()}.tmp{resolved_out.suffix}"
    run_cmd = [*cmd[:-1], str(temp_out)]
    token = cancel_token or CancelToken()
    start_time = time.monotonic()
    duration = info.duration_seconds

    def emit(event: ProgressEvent) -> None:
        if on_progress is not None:
            on_progress(event)

    try:
        factory = popen_factory or subprocess.Popen
        proc = factory(
            run_cmd,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            text=True,
            encoding="utf-8",
            errors="replace",
        )
        emit(
            ProgressEvent(
                status="downloading",
                title=f"Compressing → {resolved_out.name}",
                filename=resolved_out.name,
                item_index=1,
                total_items=1,
                percent=0.0 if duration else None,
            )
        )
        assert proc.stdout is not None
        try:
            for raw_line in proc.stdout:
                if token.is_cancelled:
                    proc.terminate()
                    with contextlib.suppress(Exception):
                        proc.wait(timeout=5)
                    raise JobCancelledError("Compression cancelled by user.")
                line = raw_line.strip()
                if line.startswith(("out_time_us=", "out_time_ms=")):
                    value_str = line.split("=", 1)[1].strip()
                    if value_str.isdigit() and duration and duration > 0:
                        elapsed_media = int(value_str) / 1_000_000.0
                        pct = max(0.0, min(99.9, (elapsed_media / duration) * 100.0))
                        wall = max(0.1, time.monotonic() - start_time)
                        eta: int | None = None
                        if pct > 1.0:
                            rate = elapsed_media / wall
                            if rate > 0:
                                eta = max(0, int((duration - elapsed_media) / rate))
                        emit(
                            ProgressEvent(
                                status="downloading",
                                title=f"Compressing → {resolved_out.name}",
                                filename=resolved_out.name,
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
            raise JobCancelledError("Compression cancelled by user.") from None

        if returncode != 0 or not temp_out.exists() or temp_out.stat().st_size == 0:
            detail = (stderr_out or "").strip() or f"FFmpeg exited with code {returncode}."
            with contextlib.suppress(OSError):
                temp_out.unlink()
            return CompressResult(status="failed", original_bytes=info.size_bytes, error=detail)

        os.replace(temp_out, resolved_out)
        final_bytes = resolved_out.stat().st_size
        emit(
            ProgressEvent(
                status="finished",
                title=resolved_out.name,
                filename=resolved_out.name,
                item_index=1,
                total_items=1,
                percent=100.0,
                completed_count=1,
            )
        )
        return CompressResult(
            status="completed",
            output_path=resolved_out,
            original_bytes=info.size_bytes,
            output_bytes=final_bytes,
            duration_seconds=duration,
        )
    except JobCancelledError:
        with contextlib.suppress(OSError):
            temp_out.unlink()
        emit(ProgressEvent(status="cancelled", title="Compression cancelled safely"))
        return CompressResult(status="cancelled", original_bytes=info.size_bytes, cancelled=True)
    except Exception as exc:
        with contextlib.suppress(OSError):
            temp_out.unlink()
        return CompressResult(status="failed", original_bytes=info.size_bytes, error=str(exc))
