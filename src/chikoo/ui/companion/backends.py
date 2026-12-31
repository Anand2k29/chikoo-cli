"""Pure-Python raster terminal encoders (half-block, Kitty, Sixel).

Every backend renders genuine RGBA raster pixels from the pre-rendered
Chikoo Seed Sprite artwork — never ASCII art.
"""

from __future__ import annotations

import base64
from functools import lru_cache

from rich.text import Text

from chikoo.ui.companion.assets import SpriteFrame


def _alpha_composite(
    r: int,
    g: int,
    b: int,
    a: int,
    bg: tuple[int, int, int],
) -> tuple[int, int, int]:
    if a >= 250:
        return r, g, b
    if a <= 8:
        return bg
    inv = 255 - a
    return (
        (r * a + bg[0] * inv) // 255,
        (g * a + bg[1] * inv) // 255,
        (b * a + bg[2] * inv) // 255,
    )


def render_halfblock_rich(
    frame: SpriteFrame,
    *,
    left_pad: int = 0,
    bg_rgb: tuple[int, int, int] = (12, 12, 12),
) -> Text:
    """Render an RGBA raster frame into a Rich `Text` using 24-bit `▀` half-blocks.

    Produces true 2× vertical pixel resolution without relying on terminal
    escape side-channels, making it rock-solid inside Rich `Live`.
    """
    w, h = frame.width, frame.height
    rgba = frame.rgba
    pad = " " * max(0, left_pad)
    out = Text(no_wrap=True)

    for y in range(0, h, 2):
        if y > 0:
            out.append("\n")
        if pad:
            out.append(pad)
        has_bottom = (y + 1) < h
        top_row = y * w * 4
        bot_row = (y + 1) * w * 4

        run_char = ""
        run_style = ""
        for x in range(w):
            ti = top_row + x * 4
            tr, tg, tb, ta = rgba[ti], rgba[ti + 1], rgba[ti + 2], rgba[ti + 3]
            if has_bottom:
                bi = bot_row + x * 4
                br, bg_c, bb, ba = rgba[bi], rgba[bi + 1], rgba[bi + 2], rgba[bi + 3]
            else:
                br, bg_c, bb, ba = 0, 0, 0, 0

            if ta <= 12 and ba <= 12:
                ch = " "
                style = ""
            elif ta <= 12:
                cr, cg, cb = _alpha_composite(br, bg_c, bb, ba, bg_rgb)
                ch = "▄"
                style = f"rgb({cr},{cg},{cb})"
            elif ba <= 12:
                cr, cg, cb = _alpha_composite(tr, tg, tb, ta, bg_rgb)
                ch = "▀"
                style = f"rgb({cr},{cg},{cb})"
            else:
                t_rgb = _alpha_composite(tr, tg, tb, ta, bg_rgb)
                b_rgb = _alpha_composite(br, bg_c, bb, ba, bg_rgb)
                ch = "▀"
                style = f"rgb({t_rgb[0]},{t_rgb[1]},{t_rgb[2]}) on rgb({b_rgb[0]},{b_rgb[1]},{b_rgb[2]})"

            if style == run_style:
                run_char += ch
            else:
                if run_char:
                    out.append(run_char, style=run_style)
                run_char = ch
                run_style = style

        if run_char:
            out.append(run_char, style=run_style)
    return out


def encode_kitty_rgba(frame: SpriteFrame, *, image_id: int = 77) -> str:
    """Encode an RGBA raster frame using the Kitty Graphics Protocol (chunked base64)."""
    payload = base64.b64encode(frame.rgba).decode("ascii")
    chunk_size = 4096
    chunks = [payload[i : i + chunk_size] for i in range(0, len(payload), chunk_size)] or [""]
    parts: list[str] = []
    for idx, chunk in enumerate(chunks):
        more = 1 if idx < len(chunks) - 1 else 0
        if idx == 0:
            header = f"a=T,f=32,s={frame.width},v={frame.height},i={image_id},q=2,m={more}"
        else:
            header = f"m={more}"
        parts.append(f"\x1b_G{header};{chunk}\x1b\\")
    return "".join(parts)


def encode_kitty_delete(*, image_id: int = 77) -> str:
    """Return the Kitty escape sequence that removes the companion graphic cleanly."""
    return f"\x1b_Ga=d,d=I,i={image_id},q=2\x1b\\"


def encode_sixel_rgba(frame: SpriteFrame, *, max_colors: int = 32) -> str:
    """Encode an RGBA raster frame as compact Sixel escape sequences (pure Python)."""
    w, h = frame.width, frame.height
    rgba = frame.rgba

    # Simple fast uniform palette quantization (5-bit RGB bucketing capped at max_colors)
    buckets: dict[tuple[int, int, int], int] = {}
    indexed = [-1] * (w * h)
    for p in range(w * h):
        i = p * 4
        a = rgba[i + 3]
        if a <= 24:
            continue
        key = (rgba[i] & 0xE0, rgba[i + 1] & 0xE0, rgba[i + 2] & 0xE0)
        c_idx = buckets.get(key)
        if c_idx is None:
            if len(buckets) < max_colors:
                c_idx = len(buckets) + 1
                buckets[key] = c_idx
            else:
                # Nearest existing palette color
                best = 1
                best_dist = 10**9
                for pk, pi in buckets.items():
                    dist = (pk[0] - key[0]) ** 2 + (pk[1] - key[1]) ** 2 + (pk[2] - key[2]) ** 2
                    if dist < best_dist:
                        best_dist = dist
                        best = pi
                c_idx = best
        indexed[p] = c_idx

    out: list[str] = ["\x1bPq"]
    for (r, g, b), c_idx in buckets.items():
        rp = round((r / 255) * 100)
        gp = round((g / 255) * 100)
        bp = round((b / 255) * 100)
        out.append(f"#{c_idx};2;{rp};{gp};{bp}")

    for band_y in range(0, h, 6):
        present = {
            indexed[(band_y + dy) * w + x]
            for dy in range(6)
            if (band_y + dy) < h
            for x in range(w)
            if indexed[(band_y + dy) * w + x] > 0
        }
        first_color = True
        for c_idx in sorted(present):
            if not first_color:
                out.append("$")  # carriage return inside current sixel band
            first_color = False
            out.append(f"#{c_idx}")
            for x in range(w):
                bits = 0
                for dy in range(6):
                    yy = band_y + dy
                    if yy < h and indexed[yy * w + x] == c_idx:
                        bits |= 1 << dy
                out.append(chr(bits + 63))
        if band_y + 6 < h:
            out.append("-")  # next sixel band

    out.append("\x1b\\")
    return "".join(out)


@lru_cache(maxsize=64)
def cached_halfblock_lines(
    frame: SpriteFrame,
    bg_rgb: tuple[int, int, int] = (12, 12, 12),
) -> Text:
    """Cache pre-rendered Rich half-block frames (padding applied cheaply at display time)."""
    return render_halfblock_rich(frame, left_pad=0, bg_rgb=bg_rgb)
