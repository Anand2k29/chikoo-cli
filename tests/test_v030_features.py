"""Unit tests for v0.3.0 features: mascots, unknown-size progress, trim, subs, ranges, loudnorm, updates."""

from __future__ import annotations

import io
import json
from pathlib import Path

import pytest
from rich.console import Console

from chikoo import CAPABILITY_STRIP, TAGLINE
from chikoo.core.audio_merge import (
    AudioTrack,
    build_ffmpeg_merge_cmd,
    can_stream_copy,
    get_merge_preset,
)
from chikoo.core.downloader import ProgressEvent
from chikoo.core.errors import ValidationError
from chikoo.core.options import (
    DownloadOptions,
    build_ydl_opts,
    parse_timestamp_seconds,
    validate_clip_range,
    validate_playlist_items,
    validate_subtitle_lang,
)
from chikoo.core.updates import check_for_updates, is_newer_version
from chikoo.storage.settings import Settings
from chikoo.ui.mascots import MASCOTS, render_mascot_track, resolve_mascot
from chikoo.ui.menus import build_mini_bar
from chikoo.ui.progress import DownloadProgressRenderer, format_size_pair
from chikoo.ui.splash import show_splash


def test_all_six_mascots_render_moving_unknown_and_stalled() -> None:
    keys = {m.key for m in MASCOTS}
    assert {"cat", "fish", "bird", "bunny", "turtle", "duck"} == keys

    for mascot in MASCOTS:
        known = render_mascot_track(mascot=mascot, percent=50.0, step=1, unicode_ok=True)
        assert mascot.frames[1] in known
        unknown = render_mascot_track(mascot=mascot, percent=None, step=3, unicode_ok=True)
        assert "·" in unknown
        stalled = render_mascot_track(mascot=mascot, percent=None, step=3, stalled=True, unicode_ok=True)
        assert mascot.stall_frame in stalled
        ascii_safe = render_mascot_track(mascot=mascot, percent=30.0, step=0, unicode_ok=False)
        assert mascot.ascii_frames[0] in ascii_safe

    assert resolve_mascot("random") in MASCOTS
    assert resolve_mascot("unknown-key").key == "cat"


def test_progress_renderer_honest_unknown_size_and_static_fallback() -> None:
    assert format_size_pair(None, None) == "size unknown"
    assert format_size_pair(5 * 1024 * 1024, None) == "5.0 MB received"
    assert format_size_pair(5 * 1024 * 1024, 10 * 1024 * 1024) == "5.0 / 10.0 MB"

    buf = io.StringIO()
    console = Console(file=buf, no_color=True, width=100)
    renderer = DownloadProgressRenderer(console, animate=False, mascot_key="fish")
    evt = ProgressEvent(
        status="downloading",
        title="Live Stream",
        downloaded_bytes=12 * 1024 * 1024,
        total_bytes=None,
        percent=None,
        speed_bps=2 * 1024 * 1024,
    )
    renderer.update(evt)
    out = buf.getvalue()
    assert "unknown size" in out.lower()
    assert "12.0 MB received" in out

    # Live renderable check includes explicit "Downloading unknown size" & mascot
    live_txt = renderer._build_renderable(evt).plain
    assert "Downloading unknown size" in live_txt
    assert renderer.mascot.frames[0] in live_txt or renderer.mascot.frames[1] in live_txt


def test_entrance_splash_has_capability_strip_and_no_tech_clutter() -> None:
    buf = io.StringIO()
    console = Console(file=buf, no_color=True, width=110)
    show_splash(console, animate=False, use_color=False, tip="Trim clips easily.")
    out = buf.getvalue()
    assert "CHIKOO" in out
    assert TAGLINE in out
    assert CAPABILITY_STRIP in out
    assert "Trim clips easily." in out
    for banned in ("ffmpeg", "yt-dlp", "node detected", "powered by"):
        assert banned not in out.lower()


def test_clip_range_playlist_items_and_subtitles_validation(tmp_path: Path) -> None:
    assert parse_timestamp_seconds("45") == 45
    assert parse_timestamp_seconds("02:30") == 150
    assert parse_timestamp_seconds("1:01:05") == 3665
    assert validate_clip_range("01:20", "03:45") == (80, 225)
    with pytest.raises(ValidationError):
        validate_clip_range("03:00", "01:00")
    with pytest.raises(ValidationError):
        parse_timestamp_seconds("01:99")

    assert validate_playlist_items("1-5, 8") == "1-5,8"
    with pytest.raises(ValidationError):
        validate_playlist_items("abc")

    assert validate_subtitle_lang("en") == "en"
    assert validate_subtitle_lang("auto") == "auto"
    assert validate_subtitle_lang("off") == ""
    with pytest.raises(ValidationError):
        validate_subtitle_lang("english!!!")

    opts = DownloadOptions(
        output_dir=tmp_path,
        is_playlist=True,
        playlist_items="1-3, 5",
        clip_start="00:10",
        clip_end="00:40",
        subtitle_lang="hi",
        embed_metadata=True,
        embed_thumbnail=True,
        ffmpeg_available=True,
    )
    tags = opts.active_extras_summary
    assert any("Clip 00:10–00:40" in t for t in tags)
    assert any("Items 1-3,5" in t for t in tags)
    assert any("Subs (hi)" in t for t in tags)
    assert any("Art + tags" in t for t in tags)

    ydl = build_ydl_opts(opts)
    assert ydl["playlist_items"] == "1-3,5"
    assert ydl["writesubtitles"] is True
    assert ydl["subtitleslangs"] == ["hi"]
    assert ydl["writethumbnail"] is True
    assert ydl["force_keyframes_at_cuts"] is True
    pp_keys = [pp["key"] for pp in ydl["postprocessors"]]
    assert "FFmpegMetadata" in pp_keys
    assert "EmbedThumbnail" in pp_keys


def test_loudnorm_forces_reencode_and_adds_ffmpeg_filter(tmp_path: Path) -> None:
    t1 = AudioTrack(path=tmp_path / "1.mp3", size_bytes=100, duration_seconds=60.0, bitrate_kbps=192, sample_rate=44100, channels=2)
    t2 = AudioTrack(path=tmp_path / "2.mp3", size_bytes=100, duration_seconds=60.0, bitrate_kbps=192, sample_rate=44100, channels=2)
    ok, reason = can_stream_copy([t1, t2], normalize_volume=True)
    assert ok is False
    assert "normaliz" in reason.lower()

    cmd = build_ffmpeg_merge_cmd(
        ffmpeg_path="ffmpeg",
        manifest_path=tmp_path / "list.txt",
        temp_output_path=tmp_path / "out.mp3",
        preset=get_merge_preset("balanced"),
        use_stream_copy=False,
        normalize_volume=True,
    )
    assert "-af" in cmd
    assert any("loudnorm=" in part for part in cmd)


def test_manual_update_checker_and_settings_mascot() -> None:
    assert is_newer_version("0.3.1", "0.3.0") is True
    assert is_newer_version("0.3.0", "0.3.0") is False
    assert is_newer_version("0.2.9", "0.3.0") is False

    class _FakeResp:
        def __init__(self, version: str) -> None:
            self._data = json.dumps({"info": {"version": version}}).encode("utf-8")

        def read(self) -> bytes:
            return self._data

        def __enter__(self):
            return self

        def __exit__(self, *args) -> None:
            return None

    avail = check_for_updates(current_version="0.3.0", opener=lambda _req, timeout=4.0: _FakeResp("0.4.0"))
    assert avail.status == "update_available"
    assert avail.latest_version == "0.4.0"

    same = check_for_updates(current_version="0.3.0", opener=lambda _req, timeout=4.0: _FakeResp("0.3.0"))
    assert same.status == "up_to_date"

    def _boom(_req, timeout=4.0):
        raise OSError("offline")

    err = check_for_updates(current_version="0.3.0", opener=_boom)
    assert err.status == "error"

    s = Settings(mascot="invalid").validate()
    assert s.mascot == "cat"
    assert Settings(mascot="duck").validate().mascot == "duck"
    assert Settings(mascot="random").validate().mascot == "random"


def test_mini_size_bar() -> None:
    assert build_mini_bar(None, 100) == ""
    assert build_mini_bar(50, 100, width=10, unicode_ok=False) == "#####-----"


def test_background_update_checker_and_self_upgrade(monkeypatch: pytest.MonkeyPatch) -> None:
    from types import SimpleNamespace

    from chikoo.core.updates import (
        BackgroundUpdateChecker,
        build_upgrade_command,
        run_self_upgrade,
    )

    cmd = build_upgrade_command("python-test")
    assert cmd == [
        "python-test",
        "-m",
        "pip",
        "install",
        "--upgrade",
        "--no-cache-dir",
        "chikoo-cli",
    ]

    ok, msg = run_self_upgrade(cmd=cmd, runner=lambda c, check=False: SimpleNamespace(returncode=0))
    assert ok is True and "chikoo" in msg.lower()

    fail, fmsg = run_self_upgrade(cmd=cmd, runner=lambda c, check=False: SimpleNamespace(returncode=2))
    assert fail is False and "2" in fmsg

    class _FakeResp:
        def read(self) -> bytes:
            return json.dumps({"info": {"version": "9.9.9"}}).encode("utf-8")

        def __enter__(self):
            return self

        def __exit__(self, *args) -> None:
            return None

    checker = BackgroundUpdateChecker(
        current_version="0.3.0",
        opener=lambda _req, timeout=2.5: _FakeResp(),
    )
    checker.start()
    res = checker.poll(wait_seconds=1.0)
    assert res is not None and res.status == "update_available" and res.latest_version == "9.9.9"

    # Opt-out env skips network thread completely
    monkeypatch.setenv("CHIKOO_NO_UPDATE_CHECK", "1")
    skipped = BackgroundUpdateChecker(current_version="0.3.0")
    skipped.start()
    assert skipped.poll(wait_seconds=0.1) is None

