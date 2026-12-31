"""One-time cached terminal graphics capability detection.

Follows detection lessons from `term-image`, `timg`, and `imgterm`:
- Never sends blocking terminal query escapes (XTVERSION/DA1) during startup or frames.
- Checks environment variables & TTY state once and caches the chosen backend.
- Respects `NO_COLOR`, non-TTY streams, and explicit disable flags cleanly.
"""

from __future__ import annotations

import os
import re
import sys
import time
from enum import Enum


class GraphicsBackend(str, Enum):
    """Supported raster terminal graphics backends ordered by preference."""

    KITTY = "kitty"
    SIXEL = "sixel"
    HALFBLOCK = "halfblock"
    NONE = "none"


_CACHED_BACKEND: GraphicsBackend | None = None
_CACHED_KEY: tuple[bool, bool, bool] | None = None
_SIXEL_PROBED: bool | None = None
_DA1_SIXEL_RE = re.compile(r"\x1b\[\?[0-9;]*\b4\b[0-9;]*c")


def clear_backend_cache() -> None:
    """Clear the cached backend selection (primarily for tests)."""
    global _CACHED_BACKEND, _CACHED_KEY, _SIXEL_PROBED
    _CACHED_BACKEND = None
    _CACHED_KEY = None
    _SIXEL_PROBED = None


def probe_sixel_support(*, timeout: float = 0.20) -> bool:
    """Fast, one-time DA1 (`\\x1b[c`) probe for native Sixel pixel support (attribute 4)."""
    global _SIXEL_PROBED
    if _SIXEL_PROBED is not None:
        return _SIXEL_PROBED
    if not sys.stdin.isatty() or not sys.stdout.isatty():
        _SIXEL_PROBED = False
        return False

    supported = False
    try:
        if os.name == "nt":
            import ctypes
            import msvcrt

            kernel32 = ctypes.windll.kernel32
            h_in = kernel32.GetStdHandle(-10)  # STD_INPUT_HANDLE
            orig_mode = ctypes.c_uint32()
            if kernel32.GetConsoleMode(h_in, ctypes.byref(orig_mode)):
                # Enable VT input temporarily while keeping ENABLE_PROCESSED_INPUT (0x0001)
                # so Ctrl+C remains responsive; restore original mode in finally.
                new_mode = (orig_mode.value | 0x0200 | 0x0001) & ~(0x0002 | 0x0004)
                kernel32.SetConsoleMode(h_in, new_mode)
                try:
                    # Drain stale keystrokes (e.g. Enter bounce on launch) before querying DA1
                    while msvcrt.kbhit():
                        msvcrt.getwch()
                    sys.stdout.write("\x1b[c")
                    sys.stdout.flush()
                    deadline = time.monotonic() + timeout
                    buf = ""
                    while time.monotonic() < deadline:
                        if msvcrt.kbhit():
                            ch = msvcrt.getwch()
                            buf += ch
                            if ch == "c" and "\x1b[?" in buf:
                                break
                        else:
                            time.sleep(0.005)
                    supported = bool(_DA1_SIXEL_RE.search(buf))
                except (OSError, KeyboardInterrupt):
                    supported = False
                finally:
                    kernel32.SetConsoleMode(h_in, orig_mode.value)
        else:
            import select
            import termios
            import tty

            fd = sys.stdin.fileno()
            old = termios.tcgetattr(fd)
            try:
                tty.setraw(fd)
                sys.stdout.write("\x1b[c")
                sys.stdout.flush()
                deadline = time.monotonic() + timeout
                buf_b = b""
                while time.monotonic() < deadline:
                    rem = max(0.0, deadline - time.monotonic())
                    ready, _, _ = select.select([fd], [], [], rem)
                    if not ready:
                        break
                    chunk = os.read(fd, 64)
                    if not chunk:
                        break
                    buf_b += chunk
                    if b"c" in chunk and b"\x1b[?" in buf_b:
                        break
                supported = bool(_DA1_SIXEL_RE.search(buf_b.decode("latin1", errors="ignore")))
            finally:
                termios.tcsetattr(fd, termios.TCSADRAIN, old)
    except Exception:
        supported = False

    _SIXEL_PROBED = supported
    return supported


def _is_truecolor_supported(env: dict[str, str]) -> bool:
    colorterm = env.get("COLORTERM", "").lower()
    if "truecolor" in colorterm or "24bit" in colorterm:
        return True
    term_program = env.get("TERM_PROGRAM", "").lower()
    if term_program in {
        "iterm.app",
        "wezterm",
        "vscode",
        "ghostty",
        "kitty",
        "hyper",
        "warp",
        "tabby",
        "alacritty",
        "windows_terminal",
    }:
        return True
    if env.get("WT_SESSION") or env.get("KITTY_WINDOW_ID") or env.get("WEZTERM_EXECUTABLE"):
        return True
    term = env.get("TERM", "").lower()
    return any(tok in term for tok in ("direct", "truecolor", "24bit", "256color"))


def _detect_from_env(
    *,
    is_tty: bool,
    use_color: bool,
    animate: bool,
    env: dict[str, str] | None = None,
    color_system: str | None = None,
    prefer_inline_raster: bool = True,
) -> GraphicsBackend:
    """Pure detection function suitable for deterministic unit testing."""
    e = env if env is not None else dict(os.environ)
    if not animate or not use_color or not is_tty:
        return GraphicsBackend.NONE
    if "NO_COLOR" in e or e.get("CHIKOO_NO_ANIMATION", "").strip().lower() in {"1", "true", "yes"}:
        return GraphicsBackend.NONE

    term = e.get("TERM", "").lower()
    if term in {"dumb", "unknown"}:
        return GraphicsBackend.NONE

    override = e.get("CHIKOO_COMPANION_BACKEND", "").strip().lower()
    if override in {b.value for b in GraphicsBackend}:
        return GraphicsBackend(override)

    term_program = e.get("TERM_PROGRAM", "").lower()

    # Inline-safe note: inside Rich `Live`, out-of-band Kitty/Sixel pixel escapes
    # can fight text redraws unless running in explicit raw-protocol mode.
    # Default auto-mode selects truecolor half-block for rock-solid Rich Live
    # embedding on Windows Terminal, macOS Terminal, VS Code, Kitty, and Linux;
    # Kitty/Sixel are immediately available whenever requested or raw-safe.
    if not prefer_inline_raster:
        if e.get("KITTY_WINDOW_ID") or term_program in {"kitty", "ghostty"} or "kitty" in term:
            return GraphicsBackend.KITTY
        if (
            e.get("WT_SESSION")
            or term_program in {"wezterm", "iterm.app"}
            or any(tok in term for tok in ("foot", "mlterm", "sixel"))
        ):
            return GraphicsBackend.SIXEL

    # Check native Sixel HD first when running on a real Sixel-capable terminal
    # (Windows Terminal 1.22+, WezTerm, foot, xterm, mlterm, konsole).
    sixel_candidate = (
        bool(e.get("WT_SESSION"))
        or term_program in {"wezterm", "iterm.app", "ghostty", "windows_terminal"}
        or any(tok in term for tok in ("foot", "mlterm", "sixel", "xterm"))
    )
    if prefer_inline_raster and sixel_candidate and color_system is not None and probe_sixel_support():
        return GraphicsBackend.SIXEL

    # Rich detects Windows Terminal / ConPTY truecolor directly via Win32 API even when TERM is unset.
    if color_system in {"truecolor", "256"} or _is_truecolor_supported(e):
        return GraphicsBackend.HALFBLOCK

    return GraphicsBackend.NONE


def detect_graphics_backend(
    *,
    is_tty: bool | None = None,
    use_color: bool = True,
    animate: bool = True,
    color_system: str | None = None,
    prefer_inline_raster: bool = True,
) -> GraphicsBackend:
    """Detect and cache the best raster backend once per runtime configuration."""
    global _CACHED_BACKEND, _CACHED_KEY
    tty_flag = sys.stdout.isatty() if is_tty is None else bool(is_tty)
    cache_key = (tty_flag, bool(use_color), bool(animate))
    if (
        _CACHED_BACKEND is not None
        and cache_key == _CACHED_KEY
        and color_system is None
        and prefer_inline_raster
    ):
        return _CACHED_BACKEND

    result = _detect_from_env(
        is_tty=tty_flag,
        use_color=use_color,
        animate=animate,
        color_system=color_system,
        prefer_inline_raster=prefer_inline_raster,
    )
    if prefer_inline_raster and color_system is None:
        _CACHED_BACKEND = result
        _CACHED_KEY = cache_key
    return result
