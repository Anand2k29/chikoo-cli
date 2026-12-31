"""Unit tests for local MP3 & MP4 compression (offline, mocked FFmpeg)."""

from __future__ import annotations

import io
from pathlib import Path

import pytest

from chikoo.core.downloader import CancelToken, ProgressEvent
from chikoo.core.errors import DependencyError, ValidationError
from chikoo.core.media_compress import (
    CompressResult,
    LocalMediaInfo,
    build_mp3_compress_cmd,
    build_mp4_compress_cmd,
    compress_media_file,
    default_compressed_output_path,
    estimate_mp3_compressed_bytes,
    get_mp3_preset,
    get_mp4_preset,
    inspect_local_media,
)


def test_mp3_and_mp4_preset_helpers_and_estimates(tmp_path: Path) -> None:
    src = tmp_path / "song.mp3"
    src.write_bytes(b"a" * 5000)

    info = LocalMediaInfo(path=src, media_type="mp3", size_bytes=5000, duration_seconds=60.0, bitrate_kbps=320)
    assert estimate_mp3_compressed_bytes(info, get_mp3_preset("compact")) == 960_000
    assert estimate_mp3_compressed_bytes(info, get_mp3_preset("voice")) == 480_000
    assert default_compressed_output_path(src, suffix_tag="voice").name == "song - voice.mp3"

    vid = tmp_path / "clip.mp4"
    vid_info = LocalMediaInfo(path=vid, media_type="mp4", size_bytes=1000, width=1920, height=1080)
    assert vid_info.resolution_label == "1920×1080"
    assert default_compressed_output_path(vid, suffix_tag="compact").name == "clip - compact.mp4"

    with pytest.raises(ValidationError):
        get_mp3_preset("nope")
    with pytest.raises(ValidationError):
        get_mp4_preset("nope")


def test_compress_commands_are_safe_and_never_upscale(tmp_path: Path) -> None:
    inp = tmp_path / "input.mp4"
    out = tmp_path / "out.mp4"

    mp3_cmd = build_mp3_compress_cmd(
        ffmpeg_path="ffmpeg",
        input_path=tmp_path / "in.mp3",
        temp_output_path=tmp_path / "out.mp3",
        preset=get_mp3_preset("voice"),
    )
    assert "libmp3lame" in mp3_cmd
    assert "64k" in mp3_cmd
    assert "22050" in mp3_cmd
    assert "1" in mp3_cmd

    mp4_cmd = build_mp4_compress_cmd(
        ffmpeg_path="ffmpeg",
        input_path=inp,
        temp_output_path=out,
        preset=get_mp4_preset("compact"),
    )
    assert "libx264" in mp4_cmd
    assert "28" in mp4_cmd
    assert "yuv420p" in mp4_cmd
    assert "+faststart" in mp4_cmd
    assert any("min(720,ih)" in part for part in mp4_cmd)


class _FakePopen:
    def __init__(
        self,
        cmd: list[str],
        *,
        returncode: int = 0,
        stdout_text: str = "out_time_us=50000000\n",
        stderr_text: str = "",
        write_bytes: bytes | None = b"small",
    ) -> None:
        self.cmd = cmd
        self.returncode = returncode
        self.stdout = io.StringIO(stdout_text)
        self.stderr = io.StringIO(stderr_text)
        self.terminated = False
        if write_bytes is not None:
            Path(cmd[-1]).write_bytes(write_bytes)

    def terminate(self) -> None:
        self.terminated = True

    def wait(self, timeout: float | None = None) -> int:
        return self.returncode


def test_compress_media_file_success_cancel_failure_and_guards(tmp_path: Path) -> None:
    src = tmp_path / "big.mp3"
    src.write_bytes(b"x" * 1000)
    out = tmp_path / "big - compact.mp3"
    info = LocalMediaInfo(path=src, media_type="mp3", size_bytes=1000, duration_seconds=100.0)
    cmd = build_mp3_compress_cmd(ffmpeg_path="ffmpeg", input_path=src, temp_output_path=out, preset=get_mp3_preset("compact"))

    with pytest.raises(DependencyError):
        compress_media_file(info=info, output_path=out, ffmpeg_path=None, cmd=cmd)

    with pytest.raises(ValidationError):
        compress_media_file(info=info, output_path=src, ffmpeg_path="ffmpeg", cmd=cmd)

    events: list[ProgressEvent] = []
    res = compress_media_file(
        info=info,
        output_path=out,
        ffmpeg_path="ffmpeg",
        cmd=cmd,
        on_progress=events.append,
        popen_factory=lambda c, **_kw: _FakePopen(c, write_bytes=b"y" * 400),
    )
    assert res.status == "completed"
    assert res.output_bytes == 400
    assert res.saved_percent == pytest.approx(60.0)
    assert out.exists()
    assert any(e.percent is not None and e.percent > 0 for e in events)
    assert any(e.status == "finished" for e in events)

    # Refuse overwrite when not consented
    with pytest.raises(ValidationError):
        compress_media_file(info=info, output_path=out, ffmpeg_path="ffmpeg", cmd=cmd, overwrite_existing=False)

    # Failure cleans up temp output
    out2 = tmp_path / "fail.mp3"
    fail = compress_media_file(
        info=info,
        output_path=out2,
        ffmpeg_path="ffmpeg",
        cmd=cmd,
        popen_factory=lambda c, **_kw: _FakePopen(c, returncode=1, stderr_text="err", write_bytes=None),
    )
    assert fail.status == "failed"
    assert "err" in fail.error
    assert not out2.exists()
    assert not list(tmp_path.glob("*.tmp.mp3"))

    # Cancel cleans up temp output
    token = CancelToken()
    token.cancel()
    cancelled = compress_media_file(
        info=info,
        output_path=out2,
        ffmpeg_path="ffmpeg",
        cmd=cmd,
        cancel_token=token,
        popen_factory=lambda c, **_kw: _FakePopen(c),
    )
    assert cancelled.status == "cancelled"
    assert cancelled.cancelled is True
    assert not out2.exists()

    # Empty file rejected
    empty = tmp_path / "empty.mp3"
    empty.write_bytes(b"")
    with pytest.raises(ValidationError):
        inspect_local_media(empty)

    # Saved percent safe with zero
    assert CompressResult(status="failed").saved_percent is None
