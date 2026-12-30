"""Unit tests for sequential MP3 merging (offline, mocked FFmpeg)."""

from __future__ import annotations

import io
from pathlib import Path
from typing import Any

import pytest

from chikoo.core.audio_merge import (
    AudioTrack,
    MergeOptions,
    build_concat_manifest,
    build_ffmpeg_merge_cmd,
    build_tracklist_text,
    can_stream_copy,
    check_free_disk_space,
    default_merged_filename,
    delete_original_tracks,
    escape_concat_path,
    estimate_output_bytes,
    format_timestamp,
    get_merge_preset,
    merge_mp3_tracks,
    move_originals_to_subfolder,
    natural_sort_key,
    parse_custom_order,
    sanitize_merged_filename,
    scan_mp3_folder,
    sort_tracks,
    total_duration_seconds,
)
from chikoo.core.downloader import CancelToken, ProgressEvent
from chikoo.core.errors import DependencyError, ValidationError


def _make_track(
    tmp_path: Path,
    name: str,
    *,
    duration: float | None = 120.0,
    bitrate: int | None = 192,
    sample_rate: int | None = 44100,
    channels: int | None = 2,
    size_bytes: int = 1024,
    mtime: float = 100.0,
) -> AudioTrack:
    file_path = tmp_path / name
    file_path.write_bytes(b"x" * size_bytes)
    return AudioTrack(
        path=file_path,
        size_bytes=size_bytes,
        duration_seconds=duration,
        bitrate_kbps=bitrate,
        sample_rate=sample_rate,
        channels=channels,
        modified_time=mtime,
    )


def test_natural_sort_and_sort_modes(tmp_path: Path) -> None:
    names = ["10 - Ten.mp3", "2 - Two.mp3", "1 - One.mp3"]
    assert sorted(names, key=natural_sort_key) == ["1 - One.mp3", "2 - Two.mp3", "10 - Ten.mp3"]

    t1 = _make_track(tmp_path, "10 - Ten.mp3", mtime=300.0)
    t2 = _make_track(tmp_path, "2 - Two.mp3", mtime=100.0)
    t3 = _make_track(tmp_path, "1 - One.mp3", mtime=200.0)

    assert [t.display_name for t in sort_tracks([t1, t2, t3], "natural")] == [
        "1 - One.mp3",
        "2 - Two.mp3",
        "10 - Ten.mp3",
    ]
    assert [t.display_name for t in sort_tracks([t1, t2, t3], "oldest")] == [
        "2 - Two.mp3",
        "1 - One.mp3",
        "10 - Ten.mp3",
    ]
    assert [t.display_name for t in sort_tracks([t1, t2, t3], "newest")] == [
        "10 - Ten.mp3",
        "1 - One.mp3",
        "2 - Two.mp3",
    ]
    assert [t.display_name for t in sort_tracks([t1, t2, t3], "reverse")] == [
        "1 - One.mp3",
        "2 - Two.mp3",
        "10 - Ten.mp3",
    ]


def test_parse_custom_order_and_validation() -> None:
    assert parse_custom_order("3, 1, 2, 4-6", 6) == [2, 0, 1, 3, 4, 5]
    assert parse_custom_order("5-3, 1", 5) == [4, 3, 2, 0]
    assert parse_custom_order("1, 1, 2", 3) == [0, 1]

    for bad in ("", "1", "0,1", "1,9", "abc", "1-"):
        with pytest.raises(ValidationError):
            parse_custom_order(bad, 5)


def test_concat_escaping_unicode_and_apostrophes(tmp_path: Path) -> None:
    weird = tmp_path / "O'Brien's नमस्ते song.mp3"
    weird.write_bytes(b"mp3")
    escaped = escape_concat_path(weird)
    assert "/" in escaped
    assert "\\" not in escaped.replace(r"'\''", "")
    assert r"'\''" in escaped
    assert "नमस्ते" in escaped

    silence = tmp_path / "silence.mp3"
    silence.write_bytes(b"s")
    manifest = build_concat_manifest([weird, tmp_path / "two.mp3"], silence_path=silence)
    lines = manifest.strip().splitlines()
    assert len(lines) == 3
    assert "silence.mp3" in lines[1]


def test_stream_copy_compatibility_and_size_estimates(tmp_path: Path) -> None:
    t1 = _make_track(tmp_path, "a.mp3", duration=180.0, bitrate=192, size_bytes=4_320_000)
    t2 = _make_track(tmp_path, "b.mp3", duration=120.0, bitrate=192, size_bytes=2_880_000)
    t3 = _make_track(tmp_path, "c.mp3", duration=120.0, bitrate=320, size_bytes=4_800_000)

    ok, _ = can_stream_copy([t1, t2], gap_seconds=0.0)
    assert ok is True
    gap_ok, reason = can_stream_copy([t1, t2], gap_seconds=2.0)
    assert gap_ok is False
    assert "gap" in reason.lower()
    mixed_ok, mixed_reason = can_stream_copy([t1, t3], gap_seconds=0.0)
    assert mixed_ok is False
    assert "bitrate" in mixed_reason.lower()

    assert total_duration_seconds([t1, t2], gap_seconds=2.0) == 302.0
    assert estimate_output_bytes([t1, t2], get_merge_preset("copy")) == 7_200_000
    assert estimate_output_bytes([t1, t2], get_merge_preset("compact"), gap_seconds=0.0) == int(
        (128 * 1000 / 8) * 300
    )


def test_tracklist_and_filename_sanitization(tmp_path: Path) -> None:
    assert format_timestamp(65) == "01:05"
    assert format_timestamp(3661) == "1:01:01"

    t1 = _make_track(tmp_path, "001 - First.mp3", duration=125.0)
    t2 = _make_track(tmp_path, "002 - Second.mp3", duration=200.0)
    text = build_tracklist_text(
        [t1, t2],
        output_name="Mix.mp3",
        preset=get_merge_preset("balanced"),
        gap_seconds=5.0,
    )
    assert "00:00  01. 001 - First" in text
    assert "02:10  02. 002 - Second" in text
    assert "5s" in text

    assert default_merged_filename(tmp_path).endswith(" - Merged.mp3")
    assert sanitize_merged_filename("My:Mix*2026", fallback_folder=tmp_path) == "My Mix 2026.mp3"
    assert sanitize_merged_filename("already.mp3", fallback_folder=tmp_path) == "already.mp3"


def test_scan_mp3_folder_ignores_temp_and_non_mp3(tmp_path: Path) -> None:
    (tmp_path / "2 - B.mp3").write_bytes(b"b")
    (tmp_path / "10 - C.mp3").write_bytes(b"c")
    (tmp_path / "1 - A.mp3").write_bytes(b"a")
    (tmp_path / ".hidden.tmp.mp3").write_bytes(b"tmp")
    (tmp_path / "notes.txt").write_text("hi", encoding="utf-8")

    found = scan_mp3_folder(tmp_path)
    assert [t.display_name for t in found] == ["1 - A.mp3", "2 - B.mp3", "10 - C.mp3"]


def test_build_ffmpeg_merge_cmd_copy_and_reencode(tmp_path: Path) -> None:
    manifest = tmp_path / "list.txt"
    out = tmp_path / "out.mp3"
    copy_cmd = build_ffmpeg_merge_cmd(
        ffmpeg_path="ffmpeg",
        manifest_path=manifest,
        temp_output_path=out,
        preset=get_merge_preset("copy"),
        use_stream_copy=True,
    )
    assert "copy" in copy_cmd
    assert "libmp3lame" not in copy_cmd

    re_cmd = build_ffmpeg_merge_cmd(
        ffmpeg_path="ffmpeg",
        manifest_path=manifest,
        temp_output_path=out,
        preset=get_merge_preset("voice"),
        use_stream_copy=False,
    )
    assert "libmp3lame" in re_cmd
    assert "64k" in re_cmd
    assert "22050" in re_cmd
    assert "1" in re_cmd


class _FakePopen:
    def __init__(
        self,
        cmd: list[str],
        *,
        returncode: int = 0,
        stdout_text: str = "out_time_us=100000000\nout_time_us=200000000\n",
        stderr_text: str = "",
        write_output: bool = True,
    ) -> None:
        self.cmd = cmd
        self.returncode = returncode
        self.stdout = io.StringIO(stdout_text)
        self.stderr = io.StringIO(stderr_text)
        self.terminated = False
        if write_output:
            Path(cmd[-1]).write_bytes(b"merged-audio-bytes")

    def terminate(self) -> None:
        self.terminated = True

    def wait(self, timeout: float | None = None) -> int:
        return self.returncode


def test_merge_mp3_tracks_success_progress_and_tracklist(tmp_path: Path) -> None:
    t1 = _make_track(tmp_path, "001 - One.mp3", duration=100.0)
    t2 = _make_track(tmp_path, "002 - Two.mp3", duration=100.0)
    out = tmp_path / "Combined.mp3"
    events: list[ProgressEvent] = []
    silence_called = False

    def fake_silence(**kwargs: Any) -> None:
        nonlocal silence_called
        silence_called = True
        Path(kwargs["output_path"]).write_bytes(b"silence")

    opts = MergeOptions(
        tracks=(t1, t2),
        output_path=out,
        preset_key="compact",
        gap_seconds=2.0,
        export_tracklist=True,
        ffmpeg_path="ffmpeg",
    )
    result = merge_mp3_tracks(
        opts,
        on_progress=events.append,
        popen_factory=lambda cmd, **_kw: _FakePopen(cmd),
        silence_generator=fake_silence,
    )

    assert result.status == "completed"
    assert silence_called is True
    assert out.exists() and out.read_bytes() == b"merged-audio-bytes"
    assert result.tracklist_path is not None and result.tracklist_path.exists()
    assert any(e.percent is not None and e.percent > 0 for e in events)
    assert any(e.status == "finished" for e in events)


def test_merge_mp3_tracks_failure_cancel_and_missing_ffmpeg(tmp_path: Path) -> None:
    t1 = _make_track(tmp_path, "a.mp3", duration=10.0)
    t2 = _make_track(tmp_path, "b.mp3", duration=10.0)
    out = tmp_path / "Out.mp3"

    with pytest.raises(DependencyError):
        merge_mp3_tracks(MergeOptions(tracks=(t1, t2), output_path=out, ffmpeg_path=None))

    fail_res = merge_mp3_tracks(
        MergeOptions(tracks=(t1, t2), output_path=out, ffmpeg_path="ffmpeg"),
        popen_factory=lambda cmd, **_kw: _FakePopen(cmd, returncode=1, stderr_text="boom", write_output=False),
    )
    assert fail_res.status == "failed"
    assert "boom" in fail_res.error
    assert not out.exists()
    assert not list(tmp_path.glob("*.tmp.mp3"))

    token = CancelToken()
    token.cancel()
    cancel_res = merge_mp3_tracks(
        MergeOptions(tracks=(t1, t2), output_path=out, ffmpeg_path="ffmpeg"),
        cancel_token=token,
        popen_factory=lambda cmd, **_kw: _FakePopen(cmd, write_output=True),
    )
    assert cancel_res.status == "cancelled"
    assert cancel_res.cancelled is True
    assert not out.exists()
    assert not list(tmp_path.glob("*.tmp.mp3"))


def test_move_and_delete_originals_and_disk_check(tmp_path: Path) -> None:
    t1 = _make_track(tmp_path, "one.mp3")
    t2 = _make_track(tmp_path, "two.mp3")

    ok, free = check_free_disk_space(tmp_path, 1024)
    assert ok is True and (free is None or free >= 0)

    moved, errs = move_originals_to_subfolder([t1, t2])
    assert moved == 2 and errs == []
    sub_t1 = AudioTrack(path=tmp_path / "Individual Tracks" / "one.mp3", size_bytes=1024)
    assert sub_t1.path.exists()

    deleted, del_errs = delete_original_tracks([sub_t1])
    assert deleted == 1 and del_errs == []
    assert not sub_t1.path.exists()
