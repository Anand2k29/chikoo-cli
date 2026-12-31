"""Manual, consent-based update checker querying PyPI JSON API (zero background calls)."""

from __future__ import annotations

import json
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
