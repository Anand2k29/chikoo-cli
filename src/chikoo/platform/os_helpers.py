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


def read_clipboard_text() -> str | None:
    """Safely read clipboard text via stdlib Tkinter (returns None when unavailable).

    Called lazily only when entering a download flow — zero startup latency.
    """
    if not is_interactive_terminal():
        return None
    root = None
    try:
        import tkinter as tk

        root = tk.Tk()
        root.withdraw()
        text = root.clipboard_get()
        cleaned = str(text).strip()
        return cleaned if cleaned else None
    except Exception:
        return None
    finally:
        if root is not None:
            with contextlib.suppress(Exception):
                root.destroy()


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


def pick_file(
    initial_dir: Path | None = None,
    *,
    title: str = "Select media file",
    filetypes: list[tuple[str, str]] | None = None,
) -> tuple[Path | None, bool]:
    """Open a native OS file-picker dialog via Tkinter.

    Returns `(selected_path, dialog_available)`.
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
        selected = filedialog.askopenfilename(
            parent=root,
            title=title,
            initialdir=start,
            filetypes=filetypes or [("Media files", "*.mp3 *.mp4 *.mkv *.webm"), ("All files", "*.*")],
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


def find_user_scripts_dir() -> Path | None:
    """Locate the directory containing `chikoo.exe` (or Python's user Scripts dir)."""
    import sysconfig

    candidates: list[Path] = []
    for scheme in ("nt_user", None):
        try:
            raw = sysconfig.get_path("scripts", scheme) if scheme else sysconfig.get_path("scripts")
        except Exception:
            raw = None
        if raw:
            candidates.append(Path(raw))

    exe_name = "chikoo.exe" if is_windows() else "chikoo"
    for cand in candidates:
        if (cand / exe_name).exists():
            return cand
    return candidates[0] if candidates else None


def is_dir_on_path(directory: Path) -> bool:
    """Return True if `directory` is already listed on the current PATH."""
    target = str(directory.resolve(strict=False)).rstrip("\\/").lower()
    for entry in os.environ.get("PATH", "").split(os.pathsep):
        if entry.strip().rstrip("\\/").lower() == target:
            return True
    return False


def add_dir_to_windows_user_path(directory: Path) -> tuple[bool, str]:
    """Safely add a directory to the Windows User PATH (HKCU\\Environment).

    Never modifies System PATH. Returns `(success, message)`.
    """
    if not is_windows():
        return False, f"Automatic PATH setup is Windows-only. Add '{directory}' to your shell profile."

    import ctypes
    import winreg

    target = str(directory.resolve(strict=False))
    try:
        with winreg.OpenKey(winreg.HKEY_CURRENT_USER, "Environment", 0, winreg.KEY_READ | winreg.KEY_WRITE) as key:
            try:
                current_val, reg_type = winreg.QueryValueEx(key, "Path")
            except FileNotFoundError:
                current_val, reg_type = "", winreg.REG_EXPAND_SZ

            parts = [p.strip() for p in str(current_val).split(";") if p.strip()]
            if any(p.rstrip("\\/").lower() == target.rstrip("\\/").lower() for p in parts):
                return True, f"'{target}' is already in your Windows User PATH."

            parts.append(target)
            new_val = ";".join(parts)
            winreg.SetValueEx(key, "Path", 0, reg_type, new_val)

        # Notify open apps/Explorer that environment variables changed
        with contextlib.suppress(Exception):
            ctypes.windll.user32.SendMessageTimeoutW(
                0xFFFF, 0x001A, 0, "Environment", 0x0002, 5000, ctypes.byref(ctypes.c_ulong())
            )
        return True, f"Added '{target}' to your Windows User PATH. Open a new terminal and run: chikoo"
    except OSError as exc:
        return False, f"Could not update User PATH: {exc}"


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
