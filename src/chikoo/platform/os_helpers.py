"""OS-specific helpers: paths, safe filenames, color/TTY detection, folder open."""

from __future__ import annotations

import contextlib
import os
import re
import subprocess
import sys
import unicodedata
from pathlib import Path

from platformdirs import user_downloads_dir

_WINDOWS_RESERVED_NAMES = frozenset(
    {
        "CON",
        "PRN",
        "AUX",
        "NUL",
        *(f"COM{i}" for i in range(1, 10)),
        *(f"LPT{i}" for i in range(1, 10)),
    }
)
_INVALID_FILENAME_CHARS = re.compile(r'[<>:"/\\|?*\x00-\x1f\x7f]')
_MULTI_SPACE = re.compile(r"\s+")


def is_windows() -> bool:
    """Return True when running on Windows."""
    return sys.platform.startswith("win")


def is_macos() -> bool:
    """Return True when running on macOS."""
    return sys.platform == "darwin"


def default_downloads_dir() -> Path:
    """Return the default destination folder (`<Downloads>/Chikoo`)."""
    try:
        base = Path(user_downloads_dir())
    except Exception:
        base = Path.home() / "Downloads"
    return base / "Chikoo"


def is_interactive_terminal(stream: object | None = None) -> bool:
    """Return True when stdout/provided stream is attached to an interactive TTY."""
    target = stream if stream is not None else sys.stdout
    isatty = getattr(target, "isatty", None)
    if callable(isatty):
        try:
            return bool(isatty())
        except Exception:
            return False
    return False


def should_use_color(*, no_color_flag: bool = False, color_setting: bool = True) -> bool:
    """Determine whether ANSI color output should be enabled."""
    if no_color_flag or not color_setting:
        return False
    if os.environ.get("NO_COLOR"):
        return False
    if os.environ.get("TERM", "").lower() == "dumb":
        return False
    return is_interactive_terminal()


def should_animate(
    *,
    no_animation_flag: bool = False,
    animation_setting: bool = True,
) -> bool:
    """Determine whether terminal animations should run."""
    if no_animation_flag or not animation_setting:
        return False
    if os.environ.get("CHIKOO_NO_ANIMATION"):
        return False
    return is_interactive_terminal()


def terminal_supports_unicode() -> bool:
    """Check whether stdout encoding can safely display Unicode box/block glyphs."""
    encoding = (getattr(sys.stdout, "encoding", None) or "").lower()
    if "utf" in encoding:
        return True
    try:
        "╭─╮█▓▒░•".encode(encoding or "ascii")
        return True
    except (UnicodeEncodeError, LookupError):
        return False


def sanitize_filename(name: str, *, max_length: int = 120, fallback: str = "media") -> str:
    """Sanitize a media title or playlist folder name safely across OSes.

    - Preserves Unicode letters/symbols that are valid on modern filesystems.
    - Strips Windows-illegal characters, control characters, and traversal separators.
    - Guards against Windows reserved device names (`CON`, `NUL`, `COM1`, ...).
    - Trims trailing dots/spaces and caps length cleanly.
    """
    if not name or not name.strip():
        return fallback

    cleaned = unicodedata.normalize("NFC", name)
    cleaned = cleaned.replace("..", " ")
    cleaned = _INVALID_FILENAME_CHARS.sub(" ", cleaned)
    cleaned = _MULTI_SPACE.sub(" ", cleaned).strip(" .")

    if not cleaned:
        return fallback

    stem = cleaned.split(".")[0].upper()
    if stem in _WINDOWS_RESERVED_NAMES:
        cleaned = f"_{cleaned}"

    if len(cleaned) > max_length:
        cleaned = cleaned[:max_length].rstrip(" .")

    return cleaned or fallback


def validate_output_dir(raw_path: str | Path) -> Path:
    """Validate and resolve a destination directory path safely."""
    text = str(raw_path).strip()
    if not text:
        raise ValueError("Destination folder cannot be empty.")
    if "\x00" in text:
        raise ValueError("Destination folder contains invalid null character.")
    expanded = Path(text).expanduser()
    return expanded.resolve(strict=False)


def ensure_directory(path: Path) -> Path:
    """Create destination directory if it does not exist."""
    path.mkdir(parents=True, exist_ok=True)
    return path


def pick_directory(
    initial_dir: Path | None = None,
    *,
    title: str = "Select download folder",
) -> tuple[Path | None, bool]:
    """Open a native OS folder-picker dialog via Tkinter.

    Returns `(selected_path, dialog_available)`.
    - `(Path, True)` when the user chooses a folder.
    - `(None, True)` when the user cancels the dialog.
    - `(None, False)` when Tkinter / GUI display is unavailable.
    """
    try:
        import tkinter as tk
        from tkinter import filedialog
    except Exception:
        return None, False

    root = None
    try:
        root = tk.Tk()
        root.withdraw()
        with contextlib.suppress(Exception):
            root.attributes("-topmost", True)
        start = str(initial_dir) if initial_dir and initial_dir.exists() else str(Path.home())
        selected = filedialog.askdirectory(
            parent=root,
            title=title,
            initialdir=start,
            mustexist=False,
        )
        if not selected:
            return None, True
        return Path(selected).resolve(strict=False), True
    except Exception:
        return None, False
    finally:
        if root is not None:
            with contextlib.suppress(Exception):
                root.destroy()


def open_directory(path: Path) -> bool:
    """Open a directory in the OS file manager without using a shell string.

    Returns True if the launch command was dispatched successfully.
    """
    resolved = path.resolve(strict=False)
    if not resolved.exists():
        return False
    try:
        if is_windows():
            os.startfile(str(resolved))  # type: ignore[attr-defined]
        elif is_macos():
            subprocess.Popen(["open", str(resolved)], close_fds=True)
        else:
            subprocess.Popen(["xdg-open", str(resolved)], close_fds=True)
        return True
    except Exception:
        return False
