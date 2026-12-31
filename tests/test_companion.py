"""Unit & performance tests for the isolated Chikoo Seed Sprite companion."""

from __future__ import annotations

import io

from rich.console import Console

from chikoo.core.downloader import ProgressEvent
from chikoo.ui.companion.assets import clear_asset_cache, load_sprite_pack
from chikoo.ui.companion.backends import (
    encode_kitty_delete,
    encode_kitty_rgba,
    encode_sixel_rgba,
    render_halfblock_rich,
)
from chikoo.ui.companion.capabilities import (
    GraphicsBackend,
    _detect_from_env,
    clear_backend_cache,
    detect_graphics_backend,
)
from chikoo.ui.companion.controller import ChikooCompanion
from chikoo.ui.companion.state import CompanionState, CompanionStateMachine
from chikoo.ui.progress import DownloadProgressRenderer
from chikoo.ui.theme import build_rich_theme


def test_capability_detection_and_caching() -> None:
    clear_backend_cache()
    # Non-TTY, NO_COLOR, dumb terminal, and --no-animation all disable safely
    assert _detect_from_env(is_tty=False, use_color=True, animate=True, env={"COLORTERM": "truecolor"}) == GraphicsBackend.NONE
    assert _detect_from_env(is_tty=True, use_color=False, animate=True, env={"COLORTERM": "truecolor"}) == GraphicsBackend.NONE
    assert _detect_from_env(is_tty=True, use_color=True, animate=False, env={"COLORTERM": "truecolor"}) == GraphicsBackend.NONE
    assert _detect_from_env(is_tty=True, use_color=True, animate=True, env={"NO_COLOR": "1", "COLORTERM": "truecolor"}) == GraphicsBackend.NONE
    assert _detect_from_env(is_tty=True, use_color=True, animate=True, env={"TERM": "dumb"}) == GraphicsBackend.NONE
    assert _detect_from_env(is_tty=True, use_color=True, animate=True, env={"TERM": "xterm-256color"}) == GraphicsBackend.HALFBLOCK
    # Windows Terminal / PowerShell often leaves TERM unset while setting WT_SESSION or truecolor
    assert _detect_from_env(is_tty=True, use_color=True, animate=True, env={"WT_SESSION": "wt-123"}) == GraphicsBackend.HALFBLOCK
    assert _detect_from_env(is_tty=True, use_color=True, animate=True, env={}, color_system="truecolor") == GraphicsBackend.HALFBLOCK
    assert _detect_from_env(is_tty=True, use_color=True, animate=True, env={}) == GraphicsBackend.NONE

    # Raw protocol mode selects Kitty / Sixel accurately
    assert (
        _detect_from_env(
            is_tty=True,
            use_color=True,
            animate=True,
            env={"TERM": "xterm-kitty", "KITTY_WINDOW_ID": "1"},
            prefer_inline_raster=False,
        )
        == GraphicsBackend.KITTY
    )
    assert (
        _detect_from_env(
            is_tty=True,
            use_color=True,
            animate=True,
            env={"TERM": "xterm-256color", "WT_SESSION": "abc"},
            prefer_inline_raster=False,
        )
        == GraphicsBackend.SIXEL
    )

    # Cached call returns identical backend
    b1 = detect_graphics_backend(is_tty=False, use_color=True, animate=True)
    b2 = detect_graphics_backend(is_tty=False, use_color=True, animate=True)
    assert b1 == b2 == GraphicsBackend.NONE


def test_sprite_pack_loads_cached_and_contains_all_states() -> None:
    clear_asset_cache()
    pack = load_sprite_pack()
    assert pack is not None
    assert pack.width >= 20 and pack.height >= 16
    assert pack.total_frame_bytes > 0
    for state in CompanionState:
        seq = pack.frames_for(state.value)
        assert len(seq) >= 1
        assert len(seq[0].rgba) == pack.width * pack.height * 4
    # Cached reuse returns the exact same object
    assert load_sprite_pack() is pack


def test_state_machine_transitions_and_smooth_position() -> None:
    now = [0.0]
    sm = CompanionStateMachine(init_duration=1.0, stall_threshold=2.0, clock=lambda: now[0])
    assert sm.state == CompanionState.INITIALIZING

    sm.observe(status="downloading", percent=2.0, downloaded_bytes=100)
    assert sm.state == CompanionState.INITIALIZING

    now[0] = 1.5
    sm.observe(status="downloading", percent=45.0, downloaded_bytes=4500)
    assert sm.state == CompanionState.PROGRESSING
    snap = sm.snapshot()
    # Smooth damping never teleports immediately to 0.45 on a tiny tick
    assert 0.0 <= snap.position <= 0.45

    sm.observe(status="downloading", percent=92.0, downloaded_bytes=9200)
    assert sm.state == CompanionState.ALMOST_COMPLETE

    sm.observe(status="finished", percent=100.0, downloaded_bytes=10000)
    assert sm.state == CompanionState.COMPLETE

    sm.observe(status="error", percent=None, downloaded_bytes=None)
    assert sm.state == CompanionState.ERROR

    sm.observe(status="cancelled", percent=None, downloaded_bytes=None)
    assert sm.state == CompanionState.CANCELLED


def test_backends_encode_raster_pixels_and_cleanup() -> None:
    pack = load_sprite_pack()
    assert pack is not None
    frame = pack.frames_for("complete")[0]

    hb = render_halfblock_rich(frame, left_pad=2)
    assert "▀" in hb.plain or "▄" in hb.plain

    kitty = encode_kitty_rgba(frame, image_id=99)
    assert kitty.startswith("\x1b_Ga=T,f=32,")
    assert encode_kitty_delete(image_id=99) == "\x1b_Ga=d,d=I,i=99,q=2\x1b\\"

    sixel = encode_sixel_rgba(frame)
    assert sixel.startswith("\x1bPq") and sixel.endswith("\x1b\\")


def test_companion_skips_frames_and_is_non_blocking() -> None:
    now = [10.0]
    comp = ChikooCompanion(
        backend=GraphicsBackend.HALFBLOCK,
        max_fps=5.0,
        clock=lambda: now[0],
    )
    assert comp.enabled is True
    first = comp.render_rich(force=True)
    assert first is not None
    # Rapid call inside 200ms frame budget skips redraw & reuses cached Text
    now[0] = 10.02
    second = comp.render_rich()
    assert second is first
    assert comp.stats.frames_skipped == 1
    assert comp.stats.frames_rendered == 1

    # After interval passes, renders next frame
    now[0] = 10.30
    third = comp.render_rich()
    assert third is not None and third is not first
    assert comp.stats.frames_rendered == 2


def test_progress_renderer_preserves_metrics_and_handles_disabled_fallback() -> None:
    # Disabled (non-TTY / no_color) stays strictly plain text with zero sprite
    buf_off = io.StringIO()
    c_off = Console(file=buf_off, no_color=True, width=100)
    r_off = DownloadProgressRenderer(c_off, animate=False)
    assert r_off._companion is None
    r_off.update(
        ProgressEvent(
            status="downloading",
            title="video.mp4",
            downloaded_bytes=5 * 1024 * 1024,
            total_bytes=10 * 1024 * 1024,
            percent=50.0,
            speed_bps=2 * 1024 * 1024,
            eta_seconds=3,
        )
    )
    out = buf_off.getvalue()
    assert "50.0%" in out and "5.0 / 10.0 MB" in out and "2.0 MB/s" in out

    # Enabled interactive truecolor renderer embeds the raster companion & preserves metrics
    buf_on = io.StringIO()
    c_on = Console(
        file=buf_on,
        theme=build_rich_theme(),
        width=100,
        force_terminal=True,
        color_system="truecolor",
        legacy_windows=False,
    )
    r_on = DownloadProgressRenderer(c_on, animate=True)
    r_on._companion = ChikooCompanion(backend=GraphicsBackend.HALFBLOCK)
    evt = ProgressEvent(
        status="downloading",
        title="clip.mp4",
        downloaded_bytes=4 * 1024 * 1024,
        total_bytes=8 * 1024 * 1024,
        percent=50.0,
        speed_bps=4 * 1024 * 1024,
        eta_seconds=1,
    )
    r_on.update(evt)
    rendered = r_on._build_renderable(evt)
    c_on.print(rendered)
    out_on = buf_on.getvalue()
    assert "50.0%" in out_on
    assert "4.0 / 8.0 MB" in out_on
    assert "4.0 MB/s" in out_on
    assert "▀" in out_on or "▄" in out_on
    # No duplicate text cat mascot when raster companion is active
    assert r_on.mascot.frames[0] not in out_on


def test_sixel_hd_pack_and_renderer_cleanup() -> None:
    from chikoo.ui.companion.assets import load_sixel_hd_pack

    pack = load_sixel_hd_pack()
    assert pack is not None
    assert pack.width == 144 and pack.height == 144
    for state in CompanionState:
        seq = pack.frames_for(state.value)
        assert len(seq) >= 1
        assert seq[0].data.startswith("\x1bP0;1;0q")
        assert seq[0].data.endswith("\x1b\\")

    buf = io.StringIO()
    c = Console(file=buf, width=100, force_terminal=True, color_system="truecolor")
    r = DownloadProgressRenderer(c, animate=True)
    r._companion = ChikooCompanion(backend=GraphicsBackend.SIXEL)
    r._sixel_mode = True
    r.__enter__()
    r.update(
        ProgressEvent(
            status="downloading",
            title="hd.mp4",
            downloaded_bytes=5 * 1024 * 1024,
            total_bytes=10 * 1024 * 1024,
            percent=50.0,
            speed_bps=2 * 1024 * 1024,
            eta_seconds=2,
        )
    )
    r.__exit__(None, None, None)
    out = buf.getvalue()
    assert "\x1bP0;1;0q" in out
    assert "\x1b[?2026h" in out and "\x1b[?2026l" in out
    assert "50.0%" in out and "5.0 / 10.0 MB" in out
    assert "\x1b[?25h" in out and "\x1b[0m" in out

