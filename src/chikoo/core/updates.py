"""Manual, consent-based update checker querying PyPI JSON API (zero background calls)."""

from __future__ import annotations

import json
import os
import subprocess
import sys
import threading
import urllib.error
import urllib.request
from dataclasses import dataclass

from chikoo import PACKAGE_NAME, __version__

PYPI_JSON_URL = f"https://pypi.org/pypi/{PACKAGE_NAME}/json"


@dataclass(frozen=True)
class UpdateCheckResult:
    """Result of a manual PyPI version check."""

    status: str  # up_to_date | update_available | error
    current_version: str
    latest_version: str = ""
    upgrade_command: str = "pip install --upgrade chikoo-cli"
    message: str = ""


def _parse_version_tuple(version: str) -> tuple[int, ...]:
    parts: list[int] = []
    for raw in (version or "").strip().split("."):
        digits = "".join(ch for ch in raw if ch.isdigit())
        if not digits:
            break
        parts.append(int(digits))
    return tuple(parts)


def is_newer_version(latest: str, current: str) -> bool:
    """Return True if `latest` represents a newer numeric version than `current`."""
    l_tup = _parse_version_tuple(latest)
    c_tup = _parse_version_tuple(current)
    if not l_tup or not c_tup:
        return False
    max_len = max(len(l_tup), len(c_tup))
    l_pad = l_tup + (0,) * (max_len - len(l_tup))
    c_pad = c_tup + (0,) * (max_len - len(c_tup))
    return l_pad > c_pad


def check_for_updates(
    *,
    current_version: str = __version__,
    timeout: float = 4.0,
    opener=None,
) -> UpdateCheckResult:
    """Query PyPI for the latest `chikoo-cli` release (ONLY call on explicit user action)."""
    req = urllib.request.Request(
        PYPI_JSON_URL,
        headers={"User-Agent": f"{PACKAGE_NAME}/{current_version}"},
    )
    open_fn = opener or urllib.request.urlopen
    try:
        with open_fn(req, timeout=timeout) as resp:
            payload = json.loads(resp.read().decode("utf-8"))
        latest = str(payload.get("info", {}).get("version") or "").strip()
    except (urllib.error.URLError, TimeoutError, OSError, ValueError, json.JSONDecodeError) as exc:
        return UpdateCheckResult(
            status="error",
            current_version=current_version,
            message=f"Could not check PyPI right now ({exc.__class__.__name__}).",
        )

    if not latest:
        return UpdateCheckResult(
            status="error",
            current_version=current_version,
            message="PyPI returned an unexpected response.",
        )
    if is_newer_version(latest, current_version):
        return UpdateCheckResult(
            status="update_available",
            current_version=current_version,
            latest_version=latest,
            message=f"New version available: v{latest} (you have v{current_version}).",
        )
    return UpdateCheckResult(
        status="up_to_date",
        current_version=current_version,
        latest_version=latest,
        message=f"You're on the latest version (v{current_version}).",
    )


def update_check_disabled() -> bool:
    """Return True if the user opted out of launch update notifications."""
    return os.environ.get("CHIKOO_NO_UPDATE_CHECK", "").strip().lower() in {"1", "true", "yes"}


def build_upgrade_command(python_executable: str | None = None) -> list[str]:
    """Build a safe subprocess argument list to upgrade the active Python environment."""
    return [
        python_executable or sys.executable,
        "-m",
        "pip",
        "install",
        "--upgrade",
        "--no-cache-dir",
        PACKAGE_NAME,
    ]


def format_upgrade_command(cmd: list[str] | None = None) -> str:
    """Return a friendly readable string representation of the upgrade command."""
    _ = cmd
    return f"python -m pip install --upgrade --no-cache-dir {PACKAGE_NAME}"


def run_self_upgrade(
    *,
    cmd: list[str] | None = None,
    runner=None,
) -> tuple[bool, str]:
    """Run pip upgrade for the active environment safely without a shell string."""
    exec_cmd = cmd or build_upgrade_command()
    run_fn = runner or subprocess.run
    try:
        proc = run_fn(exec_cmd, check=False)
    except OSError as exc:
        return False, f"Could not launch pip ({exc.__class__.__name__}). Run manually: {format_upgrade_command(exec_cmd)}"
    if proc.returncode == 0:
        return True, "Upgrade finished! Run `chikoo` again to start the new version."
    return False, f"pip exited with code {proc.returncode}. Run manually: {format_upgrade_command(exec_cmd)}"


class BackgroundUpdateChecker:
    """Runs one non-blocking daemon check against PyPI during interactive launch."""

    def __init__(
        self,
        *,
        current_version: str = __version__,
        timeout: float = 2.5,
        opener=None,
    ) -> None:
        self._current_version = current_version
        self._timeout = timeout
        self._opener = opener
        self._done = threading.Event()
        self._result: UpdateCheckResult | None = None
        self._thread: threading.Thread | None = None

    def start(self) -> None:
        if update_check_disabled() or self._thread is not None:
            self._done.set()
            return

        def _worker() -> None:
            try:
                self._result = check_for_updates(
                    current_version=self._current_version,
                    timeout=self._timeout,
                    opener=self._opener,
                )
            finally:
                self._done.set()

        self._thread = threading.Thread(target=_worker, name="chikoo-update-check", daemon=True)
        self._thread.start()

    def poll(self, *, wait_seconds: float = 0.0) -> UpdateCheckResult | None:
        """Return the result if ready (optionally waiting briefly), otherwise None."""
        if not self._done.is_set() and wait_seconds > 0:
            self._done.wait(timeout=wait_seconds)
        return self._result if self._done.is_set() else None
