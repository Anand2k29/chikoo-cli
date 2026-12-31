"""Non-blocking animation state machine for the Chikoo Seed Sprite."""

from __future__ import annotations

import time
from dataclasses import dataclass
from enum import Enum


class CompanionState(str, Enum):
    """High-level emotional/animation states driven purely by read-only progress."""

    INITIALIZING = "initializing"
    DOWNLOADING = "downloading"
    PROGRESSING = "progressing"
    ALMOST_COMPLETE = "almost_complete"
    COMPLETE = "complete"
    ERROR = "error"
    CANCELLED = "cancelled"


@dataclass
class StateSnapshot:
    """Immutable view of the companion's current state and smooth horizontal position."""

    state: CompanionState
    position: float  # Smooth normalized 0.0..1.0 track position
    elapsed_in_state: float
    progress_percent: float | None
    stalled: bool


class CompanionStateMachine:
    """Translates download ProgressEvent fields into smooth, non-jumpy animation states."""

    def __init__(
        self,
        *,
        init_duration: float = 1.0,
        celebration_duration: float = 1.4,
        stall_threshold: float = 2.5,
        clock=time.monotonic,
    ) -> None:
        self._clock = clock
        self._init_duration = init_duration
        self._celebration_duration = celebration_duration
        self._stall_threshold = stall_threshold

        now = self._clock()
        self.state = CompanionState.INITIALIZING
        self._state_entered_at = now
        self._started_at = now
        self._last_byte_change = now
        self._last_downloaded: int | None = None
        self._last_percent: float | None = None
        self._smooth_pos: float = 0.0
        self._target_pos: float = 0.0
        self._last_tick = now
        self._stalled = False

    def _set_state(self, new_state: CompanionState, now: float) -> None:
        if new_state != self.state:
            self.state = new_state
            self._state_entered_at = now

    def observe(
        self,
        *,
        status: str | None,
        percent: float | None,
        downloaded_bytes: int | None,
    ) -> None:
        """Observe a read-only progress update without blocking or sleeping."""
        now = self._clock()

        if status == "error":
            self._stalled = False
            self._set_state(CompanionState.ERROR, now)
            return
        if status == "cancelled":
            self._stalled = False
            self._set_state(CompanionState.CANCELLED, now)
            return
        if status == "finished":
            self._stalled = False
            self._target_pos = 1.0
            self._last_percent = 100.0
            self._set_state(CompanionState.COMPLETE, now)
            return

        if downloaded_bytes is not None and downloaded_bytes != self._last_downloaded:
            self._last_downloaded = downloaded_bytes
            self._last_byte_change = now
            self._stalled = False
        elif percent is not None and percent != self._last_percent:
            self._last_byte_change = now
            self._stalled = False

        if percent is not None:
            clamped = max(0.0, min(100.0, float(percent)))
            self._last_percent = clamped
            self._target_pos = clamped / 100.0

        # Transition smoothly from INITIALIZING once enough time passes OR bytes flow strongly
        if status == "postprocessing":
            self._stalled = False
            self._target_pos = max(self._target_pos, 0.96)
            self._set_state(CompanionState.ALMOST_COMPLETE, now)
            return

        if status == "downloading":
            if self._last_percent is not None and self._last_percent >= 88.0:
                self._set_state(CompanionState.ALMOST_COMPLETE, now)
            elif (now - self._started_at) < self._init_duration and (
                self._last_percent is None or self._last_percent < 12.0
            ):
                self._set_state(CompanionState.INITIALIZING, now)
            elif self._last_percent is not None and self._last_percent >= 5.0:
                self._set_state(CompanionState.PROGRESSING, now)
            else:
                self._set_state(CompanionState.DOWNLOADING, now)

    def snapshot(self) -> StateSnapshot:
        """Advance smooth easing and return the current immutable state snapshot."""
        now = self._clock()
        dt = max(0.0, min(0.5, now - self._last_tick))
        self._last_tick = now

        if self.state in {CompanionState.DOWNLOADING, CompanionState.PROGRESSING}:
            self._stalled = (now - self._last_byte_change) > self._stall_threshold
            if self.state == CompanionState.INITIALIZING and (now - self._started_at) >= self._init_duration:
                self._set_state(CompanionState.DOWNLOADING, now)
        elif self.state == CompanionState.INITIALIZING and (now - self._started_at) >= self._init_duration:
            self._set_state(CompanionState.DOWNLOADING, now)
        else:
            self._stalled = False

        # Smooth exponential damping — never teleports abruptly across percentages
        alpha = min(1.0, dt * 6.0)
        self._smooth_pos += (self._target_pos - self._smooth_pos) * alpha

        return StateSnapshot(
            state=self.state,
            position=max(0.0, min(1.0, self._smooth_pos)),
            elapsed_in_state=max(0.0, now - self._state_entered_at),
            progress_percent=self._last_percent,
            stalled=self._stalled,
        )

    @property
    def celebration_duration(self) -> float:
        return self._celebration_duration
