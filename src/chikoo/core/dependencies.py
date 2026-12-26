"""Dependency health checks and consent-based setup guidance."""

from __future__ import annotations

import importlib.metadata
import shutil
import sys
from dataclasses import dataclass, field

from chikoo.platform.os_helpers import is_macos, is_windows


@dataclass(frozen=True)
class DependencyStatus:
    """Health result for a single runtime dependency."""

    name: str
    required: bool
    installed: bool
    version: str = ""
    location: str = ""
    purpose: str = ""
    install_hint: str = ""


@dataclass(frozen=True)
class DependencyReport:
    """Aggregated dependency report for startup & settings screens."""

    statuses: list[DependencyStatus] = field(default_factory=list)

    @property
    def all_required_ok(self) -> bool:
        return all(item.installed for item in self.statuses if item.required)

    @property
    def ffmpeg_available(self) -> bool:
        return any(item.name == "FFmpeg" and item.installed for item in self.statuses)

    @property
    def ffmpeg_location(self) -> str | None:
        for item in self.statuses:
            if item.name == "FFmpeg" and item.installed and item.location:
                return item.location
        return None

    @property
    def js_runtime_available(self) -> bool:
        return any(item.name == "JS Runtime" and item.installed for item in self.statuses)

    @property
    def missing_items(self) -> list[DependencyStatus]:
        return [item for item in self.statuses if not item.installed]

    def get_status(self, name: str) -> DependencyStatus | None:
        """Look up a dependency status entry by component name."""
        for item in self.statuses:
            if item.name == name:
                return item
        return None


def _pkg_version(dist_name: str) -> str:
    try:
        return importlib.metadata.version(dist_name)
    except importlib.metadata.PackageNotFoundError:
        return ""


def ffmpeg_install_hint() -> str:
    """Return platform-specific, safe instructions to install FFmpeg."""
    if is_windows():
        return "winget install Gyan.FFmpeg  (or download from ffmpeg.org/download.html)"
    if is_macos():
        return "brew install ffmpeg"
    return "sudo apt install ffmpeg  (Debian/Ubuntu)  |  sudo dnf install ffmpeg  (Fedora)"


def js_runtime_install_hint() -> str:
    """Return platform-specific instructions for a yt-dlp supported JS runtime."""
    if is_windows():
        return "winget install DenoLand.Deno  (or OpenJS.NodeJS.LTS)"
    if is_macos():
        return "brew install deno  (or brew install node)"
    return "Install Deno (deno.land) or Node.js LTS from your OS package manager"


def detect_ffmpeg() -> tuple[str | None, str]:
    """Return `(ffmpeg_executable_path, source_label)`.

    Prefers a system `ffmpeg` on PATH; falls back seamlessly to the wheel-bundled
    binary provided by `imageio-ffmpeg` so users need zero manual setup.
    """
    system_ffmpeg = shutil.which("ffmpeg")
    if system_ffmpeg:
        return system_ffmpeg, "system"
    try:
        import imageio_ffmpeg

        bundled = imageio_ffmpeg.get_ffmpeg_exe()
        if bundled:
            return bundled, "bundled (imageio-ffmpeg)"
    except Exception:
        pass
    return None, ""


def detect_js_runtime() -> tuple[str | None, str | None]:
    """Detect the first available JS runtime supported by yt-dlp."""
    for candidate in ("deno", "node", "bun"):
        found = shutil.which(candidate)
        if found:
            return candidate, found
    return None, None


def check_dependencies() -> DependencyReport:
    """Inspect Python, yt-dlp, FFmpeg/FFprobe, yt-dlp-ejs, and JS runtime."""
    statuses: list[DependencyStatus] = []

    py_ok = sys.version_info >= (3, 10)
    statuses.append(
        DependencyStatus(
            name="Python",
            required=True,
            installed=py_ok,
            version=f"{sys.version_info.major}.{sys.version_info.minor}.{sys.version_info.micro}",
            location=sys.executable,
            purpose="Runs Chikoo CLI (requires Python 3.10+).",
            install_hint="Install Python 3.10 or newer from python.org.",
        )
    )

    ytdlp_ver = _pkg_version("yt-dlp")
    statuses.append(
        DependencyStatus(
            name="yt-dlp",
            required=True,
            installed=bool(ytdlp_ver),
            version=ytdlp_ver,
            purpose="Core media extraction & download engine.",
            install_hint="python -m pip install --upgrade yt-dlp",
        )
    )

    ffmpeg_path, ffmpeg_source = detect_ffmpeg()
    statuses.append(
        DependencyStatus(
            name="FFmpeg",
            required=False,
            installed=bool(ffmpeg_path),
            version=ffmpeg_source,
            location=ffmpeg_path or "",
            purpose="Merges high-resolution streams & converts audio to MP3.",
            install_hint=ffmpeg_install_hint(),
        )
    )

    ffprobe_path = shutil.which("ffprobe")
    statuses.append(
        DependencyStatus(
            name="FFprobe",
            required=False,
            installed=bool(ffprobe_path),
            location=ffprobe_path or "",
            purpose="Inspects downloaded media streams alongside FFmpeg.",
            install_hint="Usually installed together with FFmpeg.",
        )
    )

    ejs_ver = _pkg_version("yt-dlp-ejs")
    statuses.append(
        DependencyStatus(
            name="yt-dlp-ejs",
            required=False,
            installed=bool(ejs_ver),
            version=ejs_ver,
            purpose="Optional helper for current YouTube extraction challenges.",
            install_hint='python -m pip install --upgrade "yt-dlp[default]"',
        )
    )

    js_name, js_path = detect_js_runtime()
    statuses.append(
        DependencyStatus(
            name="JS Runtime",
            required=False,
            installed=bool(js_path),
            version=js_name or "",
            location=js_path or "",
            purpose="Optional runtime (Deno/Node/Bun) recommended by yt-dlp for YouTube.",
            install_hint=js_runtime_install_hint(),
        )
    )

    return DependencyReport(statuses=statuses)
