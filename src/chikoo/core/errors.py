"""Custom exceptions, secret scrubbing, and friendly error translation."""

from __future__ import annotations

import re

_SECRET_PATTERNS = [
    re.compile(r"(?i)(authorization\s*[:=]\s*)(bearer\s+)?[^\s,;]+"),
    re.compile(r"(?i)(cookie\s*[:=]\s*)[^\r\n]+"),
    re.compile(r"(?i)(set-cookie\s*[:=]\s*)[^\r\n]+"),
    re.compile(r"(?i)(password|passwd|token|api[_-]?key|secret)\s*[:=]\s*[^\s&;,]+"),
    re.compile(r"(?i)(https?://)([^:@/\s]+):([^@/\s]+)@"),
]


class ChikooError(Exception):
    """Base exception for Chikoo user-facing errors."""


class ValidationError(ChikooError):
    """Raised when user input (URL, path, template) is invalid."""


class DependencyError(ChikooError):
    """Raised when a required tool such as yt-dlp or FFmpeg is missing."""


class MetadataError(ChikooError):
    """Raised when previewing media metadata fails."""


class DownloadError(ChikooError):
    """Raised when a download fails unexpectedly."""


class JobCancelledError(ChikooError):
    """Raised when the user safely cancels or pauses an active download."""


def scrub_secrets(text: str) -> str:
    """Remove potential credentials, tokens, cookies, or auth headers from logs."""
    result = text
    for pattern in _SECRET_PATTERNS:
        if pattern.groups >= 3:
            result = pattern.sub(r"\1***:***@", result)
        else:
            result = pattern.sub(r"\1[REDACTED]", result)
    return result


def friendly_error_message(exc: BaseException, *, debug: bool = False) -> str:
    """Convert exceptions into clear, actionable guidance for beginners."""
    if isinstance(exc, ChikooError):
        return scrub_secrets(str(exc))

    raw = scrub_secrets(str(exc) or exc.__class__.__name__)
    lower = raw.lower()

    if isinstance(exc, PermissionError) or "permission denied" in lower:
        advice = (
            "Permission denied while writing to the destination folder. "
            "Try choosing another folder (for example, your Downloads folder)."
        )
    elif "no space left" in lower or "disk full" in lower:
        advice = "Not enough disk space available. Free up space or pick another drive."
    elif "ffmpeg" in lower and ("not installed" in lower or "not found" in lower):
        advice = (
            "FFmpeg is needed for merging high-quality streams or converting to MP3. "
            "Open Settings & Dependency Check (option 7) for setup instructions."
        )
    elif "private video" in lower:
        advice = "This video is private and cannot be downloaded without authorization."
    elif "members-only" in lower or "sign in" in lower or ("age" in lower and "confirm" in lower):
        advice = (
            "This content requires sign-in or special authorization. "
            "Chikoo does not automatically read browser cookies or bypass access controls."
        )
    elif "drm" in lower or "encrypted" in lower:
        advice = "This media appears DRM-protected. Chikoo cannot bypass DRM."
    elif "requested format is not available" in lower or "format is not available" in lower:
        advice = (
            "The selected quality/format is not available as a single pre-merged stream. "
            "Install FFmpeg (option 7) to merge streams, or try 'Best available'."
        )
    elif "video unavailable" in lower or "this video is not available" in lower:
        advice = "This video is unavailable, removed, or restricted in your region."
    elif "unsupported url" in lower:
        advice = "This URL is not supported by the current yt-dlp extractors."
    elif "429" in lower or "too many requests" in lower:
        advice = "The site rate-limited requests (HTTP 429). Wait a few minutes and retry."
    elif "timed out" in lower or "temporary failure" in lower or "getaddrinfo" in lower:
        advice = "Network connection failed or timed out. Check your internet and try again."
    elif "http error 403" in lower:
        advice = (
            "The server denied the download (HTTP 403). Updating yt-dlp or ensuring a "
            "supported JS runtime / yt-dlp-ejs is installed may help."
        )
    elif "http error 404" in lower:
        advice = "The requested video or playlist could not be found (HTTP 404)."
    else:
        advice = "Something went wrong while contacting the media source."

    if debug:
        return f"{advice}\n[debug] {exc.__class__.__name__}: {raw}"
    return advice
