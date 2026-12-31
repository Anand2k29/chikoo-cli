"""Non-blocking controller for the Chikoo Seed Sprite companion.

Design guarantees:
- Zero blocking sleeps inside download callbacks.
- Zero background threads spawned — frames advance lazily on render ticks.
- Skips frames when rendering falls behind instead of building a backlog.
- Preloads raster frames lazily ONCE on first enabled download.
"""

from __future__ import annotations

import time
from dataclasses import dataclass

from rich.text import Text

from chikoo.ui.companion.assets import (
    SixelFrame,
    SixelPack,
    SpriteFrame,
    SpritePack,
    load_sixel_hd_pack,
    load_sprite_pack,
)
from chikoo.ui.companion.backends import (
    cached_halfblock_lines,
    encode_kitty_delete,
    encode_kitty_rgba,
    encode_sixel_rgba,
)
from chikoo.ui.companion.capabilities import GraphicsBackend, detect_graphics_backend
from chikoo.ui.companion.state import CompanionState, CompanionStateMachine


@dataclass(frozen=True)
class RenderStats:
    """Lightweight instrumentation for performance & regression reporting."""

    frames_rendered: int = 0
    frames_skipped: int = 0
    avg_render_ms: float = 0.0
    max_render_ms: float = 0.0


class ChikooCompanion:
    """Manages state, frame selection, rate-limiting, and raster output."""

    def __init__(
        self,
        *,
        animate: bool = True,
        use_color: bool = True,
        is_tty: bool | None = None,
        color_system: str | None = None,
        max_fps: float = 10.0,
        track_width: int = 36,
        backend: GraphicsBackend | None = None,
        sprite_pack: SpritePack | None = None,
        clock=time.monotonic,
    ) -> None:
        self._clock = clock
        self._min_frame_interval = 1.0 / max(1.0, min(20.0, max_fps))
        self._track_width = max(12, track_width)
        self.backend = (
            backend
            if backend is not None
            else detect_graphics_backend(
                is_tty=is_tty,
                use_color=use_color,
                animate=animate,
                color_system=color_system,
            )
        )
        self._pack: SpritePack | None = None
        self._sixel_pack: SixelPack | None = None
        if self.backend == GraphicsBackend.SIXEL:
            self._sixel_pack = load_sixel_hd_pack()
            if self._sixel_pack is None:
                self.backend = GraphicsBackend.HALFBLOCK
        if self.backend != GraphicsBackend.NONE and self._sixel_pack is None:
            self._pack = sprite_pack if sprite_pack is not None else load_sprite_pack()
            if self._pack is None:
                self.backend = GraphicsBackend.NONE

        self._machine = CompanionStateMachine(clock=self._clock)
        self._last_render_at: float = 0.0
        self._anim_epoch: float = self._clock()
        self._cached_text: Text | None = None
        self._frames_rendered = 0
        self._frames_skipped = 0
        self._total_render_ms = 0.0
        self._max_render_ms = 0.0
        self._kitty_dirty = False

    @property
    def enabled(self) -> bool:
        return self.backend != GraphicsBackend.NONE and (
            self._pack is not None or self._sixel_pack is not None
        )

    @property
    def state(self) -> CompanionState:
        return self._machine.state

    @property
    def stats(self) -> RenderStats:
        avg = self._total_render_ms / self._frames_rendered if self._frames_rendered else 0.0
        return RenderStats(
            frames_rendered=self._frames_rendered,
            frames_skipped=self._frames_skipped,
            avg_render_ms=round(avg, 3),
            max_render_ms=round(self._max_render_ms, 3),
        )

    def observe(
        self,
        *,
        status: str | None,
        percent: float | None,
        downloaded_bytes: int | None,
    ) -> None:
        """Record progress metadata instantaneously (never sleeps or renders)."""
        if not self.enabled:
            return
        self._machine.observe(
            status=status,
            percent=percent,
            downloaded_bytes=downloaded_bytes,
        )

    def _select_frame(self, state: CompanionState, stalled: bool, now: float) -> SpriteFrame:
        assert self._pack is not None
        seq_key = CompanionState.ERROR.value if stalled else state.value
        seq = self._pack.frames_for(seq_key)
        if len(seq) == 1:
            return seq[0]
        total_ms = sum(f.duration_ms for f in seq)
        if total_ms <= 0:
            return seq[0]
        elapsed_ms = int((now - self._anim_epoch) * 1000.0) % total_ms
        acc = 0
        for frame in seq:
            acc += frame.duration_ms
            if elapsed_ms < acc:
                return frame
        return seq[-1]

    def _select_sixel_frame(self, state: CompanionState, stalled: bool, now: float) -> SixelFrame:
        assert self._sixel_pack is not None
        seq_key = CompanionState.ERROR.value if stalled else state.value
        seq = self._sixel_pack.frames_for(seq_key)
        if len(seq) == 1:
            return seq[0]
        total_ms = sum(f.duration_ms for f in seq)
        if total_ms <= 0:
            return seq[0]
        elapsed_ms = int((now - self._anim_epoch) * 1000.0) % total_ms
        acc = 0
        for frame in seq:
            acc += frame.duration_ms
            if elapsed_ms < acc:
                return frame
        return seq[-1]

    def render_sixel_frame(self, *, force: bool = False) -> tuple[str, int] | None:
        """Return pre-baked `(sixel_escape, left_pad_cols)` with ~0 ms CPU overhead."""
        if not self.enabled or self.backend != GraphicsBackend.SIXEL or self._sixel_pack is None:
            return None
        now = self._clock()
        if not force and (now - self._last_render_at) < self._min_frame_interval:
            self._frames_skipped += 1
            return None
        t0 = time.perf_counter()
        snap = self._machine.snapshot()
        frame = self._select_sixel_frame(snap.state, snap.stalled, now)
        pad = self._left_padding_for(snap.position, 16)
        dt_ms = (time.perf_counter() - t0) * 1000.0
        self._last_render_at = now
        self._frames_rendered += 1
        self._total_render_ms += dt_ms
        if dt_ms > self._max_render_ms:
            self._max_render_ms = dt_ms
        return frame.data, pad

    def _left_padding_for(self, position: float, frame_width: int) -> int:
        usable = max(0, self._track_width - frame_width)
        return int(round(max(0.0, min(1.0, position)) * usable))

    def render_rich(self, *, force: bool = False, rail_prefix: str = "") -> Text | None:
        """Return a rate-limited Rich `Text` raster renderable (or None if disabled)."""
        if not self.enabled or self._pack is None:
            return None

        now = self._clock()
        if not force and self._cached_text is not None and (now - self._last_render_at) < self._min_frame_interval:
            self._frames_skipped += 1
            return self._cached_text

        t0 = time.perf_counter()
        snap = self._machine.snapshot()
        frame = self._select_frame(snap.state, snap.stalled, now)
        pad = self._left_padding_for(snap.position, frame.width)

        base = cached_halfblock_lines(frame)
        composed = Text(no_wrap=True)
        pad_str = " " * pad
        for idx, line in enumerate(base.split("\n")):
            if idx > 0:
                composed.append("\n")
            if rail_prefix:
                composed.append(rail_prefix, style="chikoo.border")
            if pad_str:
                composed.append(pad_str)
            composed.append_text(line)

        dt_ms = (time.perf_counter() - t0) * 1000.0
        self._last_render_at = now
        self._cached_text = composed
        self._frames_rendered += 1
        self._total_render_ms += dt_ms
        if dt_ms > self._max_render_ms:
            self._max_render_ms = dt_ms
        return composed

    def encode_protocol_frame(self) -> str:
        """Encode the active frame for raw Kitty or Sixel streaming terminals."""
        if not self.enabled:
            return ""
        now = self._clock()
        snap = self._machine.snapshot()
        frame = self._select_frame(snap.state, snap.stalled, now)
        if self.backend == GraphicsBackend.KITTY:
            self._kitty_dirty = True
            return encode_kitty_rgba(frame)
        if self.backend == GraphicsBackend.SIXEL:
            return encode_sixel_rgba(frame)
        return ""

    def cleanup_sequence(self) -> str:
        """Return any escape needed to erase out-of-band graphics cleanly on exit."""
        if self._kitty_dirty:
            self._kitty_dirty = False
            return encode_kitty_delete()
        return ""
