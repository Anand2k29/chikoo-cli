"""Fixed-width monospace animal mascots for Chikoo's honest progress track.

Pure monospace characters (no color emojis) avoid column-width jitter across
Windows PowerShell, CMD, macOS Terminal, and Linux terminals.
"""

from __future__ import annotations

import random
from dataclasses import dataclass


@dataclass(frozen=True)
class Mascot:
    """Monospace animal sprite with moving, resting, and ASCII-safe frames."""

    key: str
    name: str
    description: str
    frames: tuple[str, ...]
    stall_frame: str
    ascii_frames: tuple[str, ...]
    ascii_stall: str


MASCOTS: tuple[Mascot, ...] = (
    Mascot(
        key="cat",
        name="Trotting Cat",
        description="cozy classic runner",
        frames=("ฅ^•ﻌ•^ฅ", "=^•ﻌ•^=", "ヾ^•ﻌ•^"),
        stall_frame="(=-ω-)z",
        ascii_frames=("=^._.^=", "=^o.o^=", "=^u.u^="),
        ascii_stall="(=-.-z)",
    ),
    Mascot(
        key="fish",
        name="Swimming Fish",
        description="smooth stream cruiser",
        frames=("><(((°>", "><(((*>", "><(((º>"),
        stall_frame="><(((->",
        ascii_frames=("><((('>", "><(((o>", "><(((*>"),
        ascii_stall="><(((->",
    ),
    Mascot(
        key="bird",
        name="Flapping Bird",
        description="light & breezy flyer",
        frames=("~(°v°)~", "-(°^°)-", "_(°v°)_"),
        stall_frame=" (•-•) ",
        ascii_frames=("\\o^o/  ", "-o^o-  ", "/o^o\\  "),
        ascii_stall=" (o-o) ",
    ),
    Mascot(
        key="bunny",
        name="Hopping Bunny",
        description="playful compact hopper",
        frames=("(\\_/)  ", "(/_\\)  ", "(•.•)  "),
        stall_frame="(-.-)z ",
        ascii_frames=("(\\_/)  ", "(o.o)  ", "(-.-)  "),
        ascii_stall="(-.-)z ",
    ),
    Mascot(
        key="turtle",
        name="Cruising Turtle",
        description="steady & reliable",
        frames=("~(__)o>", "~[__]o>", "~(__)•>"),
        stall_frame="~(__)-z",
        ascii_frames=("~(__)o>", "~[__]o>", "~(__)O>"),
        ascii_stall="~(__)-z",
    ),
    Mascot(
        key="duck",
        name="Waddling Duck",
        description="charming internet classic",
        frames=(">(.)__ ", ">(•)__ ", ">(o)__ "),
        stall_frame=">(-)zz ",
        ascii_frames=(">(.)__ ", ">(o)__ ", ">(=)__ "),
        ascii_stall=">(-)zz ",
    ),
)

_MASCOTS_BY_KEY: dict[str, Mascot] = {m.key: m for m in MASCOTS}


def resolve_mascot(key: str | None) -> Mascot:
    """Resolve a mascot key (or `'random'`) to a concrete `Mascot`."""
    if key == "random":
        return random.choice(MASCOTS)
    return _MASCOTS_BY_KEY.get(key or "cat", MASCOTS[0])


def render_mascot_track(
    *,
    mascot: Mascot,
    percent: float | None,
    step: int,
    stalled: bool = False,
    unicode_ok: bool = True,
    width: int = 34,
) -> str:
    """Render an honest progress track with the animal moving along it.

    - Known percent (`0..100`): fills bar left-to-right up to mascot position.
    - Unknown size (`None`): bounces mascot back & forth ONLY while `step` advances.
    - Stalled: shows the mascot's resting/sleeping pose so motion is never faked.
    """
    frames = mascot.frames if unicode_ok else mascot.ascii_frames
    sprite = (
        (mascot.stall_frame if unicode_ok else mascot.ascii_stall)
        if stalled
        else frames[step % len(frames)]
    )
    sprite_w = len(sprite)
    usable = max(8, width - sprite_w - 2)

    fill_char = "━" if unicode_ok else "="
    empty_char = "─" if unicode_ok else "-"
    unknown_char = "·" if unicode_ok else "."

    if percent is not None:
        clamped = max(0.0, min(100.0, percent))
        left_len = int(round((clamped / 100.0) * usable))
        right_len = max(0, usable - left_len)
        return f"{fill_char * left_len} {sprite} {empty_char * right_len}"

    # Unknown size: bounce smoothly across the track ONLY as real chunks arrive
    cycle = usable * 2
    pos = step % cycle if cycle > 0 else 0
    if pos > usable:
        pos = cycle - pos
    right_len = max(0, usable - pos)
    return f"{unknown_char * pos} {sprite} {unknown_char * right_len}"
