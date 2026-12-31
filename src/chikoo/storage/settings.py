"""Atomic JSON settings persistence using platformdirs."""

from __future__ import annotations

import contextlib
import json
import os
import tempfile
from dataclasses import asdict, dataclass, field
from pathlib import Path
from typing import Any

from platformdirs import user_config_dir

from chikoo.platform.os_helpers import default_downloads_dir

SETTINGS_SCHEMA_VERSION = 1

VALID_QUALITIES = frozenset({"480p", "720p", "1080p", "1440p", "2160p", "best"})
VALID_CONTAINERS = frozenset({"mp4", "mkv", "webm", "best"})
VALID_AUDIO_BITRATES = frozenset({"128", "192", "256", "320"})
VALID_NUMBERING_STYLES = frozenset({"pad3", "pad2", "title", "custom"})
VALID_MASCOTS = frozenset({"cat", "fish", "bird", "bunny", "turtle", "duck", "random"})


def _default_output_dir_str() -> str:
    return str(default_downloads_dir())


def atomic_write_json(path: Path, payload: dict[str, Any]) -> None:
    """Write JSON atomically via a temporary file in the same directory."""
    path.parent.mkdir(parents=True, exist_ok=True)
    serialized = json.dumps(payload, indent=2, ensure_ascii=False)
    fd, tmp_name = tempfile.mkstemp(
        prefix=f".{path.stem}_",
        suffix=".tmp",
        dir=str(path.parent),
    )
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as handle:
            handle.write(serialized)
            handle.flush()
            os.fsync(handle.fileno())
        os.replace(tmp_name, path)
    except Exception:
        with contextlib.suppress(OSError):
            os.unlink(tmp_name)
        raise


@dataclass
class Settings:
    """User-configurable preferences stored locally."""

    schema_version: int = SETTINGS_SCHEMA_VERSION
    default_output_dir: str = field(default_factory=_default_output_dir_str)
    default_quality: str = "1080p"
    default_container: str = "mp4"
    default_audio_bitrate: str = "192"
    numbering_style: str = "pad3"
    filename_template: str = "%(title).120s.%(ext)s"
    playlist_subfolder: bool = True
    animation_enabled: bool = True
    color_enabled: bool = True
    mascot: str = "cat"
    skip_existing: bool = True
    first_run_completed: bool = False
    debug_mode: bool = False

    def validate(self) -> Settings:
        """Clamp invalid values safely back to defaults."""
        if self.default_quality not in VALID_QUALITIES:
            self.default_quality = "1080p"
        if self.default_container not in VALID_CONTAINERS:
            self.default_container = "mp4"
        if self.default_audio_bitrate not in VALID_AUDIO_BITRATES:
            self.default_audio_bitrate = "192"
        if self.numbering_style not in VALID_NUMBERING_STYLES:
            self.numbering_style = "pad3"
        if self.mascot not in VALID_MASCOTS:
            self.mascot = "cat"
        if not self.default_output_dir or not isinstance(self.default_output_dir, str):
            self.default_output_dir = _default_output_dir_str()
        if not self.filename_template or ".." in self.filename_template:
            self.filename_template = "%(title).120s.%(ext)s"
        self.schema_version = SETTINGS_SCHEMA_VERSION
        return self

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> Settings:
        known_fields = set(cls.__dataclass_fields__)
        filtered = {k: v for k, v in data.items() if k in known_fields}
        instance = cls(**filtered)
        return instance.validate()


class SettingsStore:
    """Loads and saves `Settings` atomically in the OS config directory."""

    def __init__(self, path: Path | None = None) -> None:
        if path is None:
            config_dir = Path(user_config_dir("chikoo", appauthor=False))
            path = config_dir / "settings.json"
        self.path = path

    def load(self) -> Settings:
        """Load settings from disk, falling back gracefully on missing/corrupt files."""
        if not self.path.exists():
            return Settings()
        try:
            raw = json.loads(self.path.read_text(encoding="utf-8"))
            if not isinstance(raw, dict):
                return Settings()
            return Settings.from_dict(raw)
        except (OSError, json.JSONDecodeError, TypeError, ValueError):
            return Settings()

    def save(self, settings: Settings) -> Settings:
        """Validate and atomically persist settings to disk."""
        validated = settings.validate()
        atomic_write_json(self.path, validated.to_dict())
        return validated

    def reset(self) -> Settings:
        """Reset settings back to defaults and save immediately."""
        defaults = Settings()
        return self.save(defaults)
