"""Thread-safe yt-dlp downloader wrapper with honest progress snapshots."""

from __future__ import annotations

import threading
from collections.abc import Callable
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

from chikoo.core.errors import (
    DependencyError,
    JobCancelledError,
    friendly_error_message,
    scrub_secrets,
)
from chikoo.core.options import DownloadOptions, build_ydl_opts


@dataclass(frozen=True)
class ProgressEvent:
    """Immutable progress snapshot emitted to the UI renderer.

    Numeric fields are `None` whenever the backend does not provide a real value.
    """

    status: str  # downloading | postprocessing | finished | skipped | error | cancelled
    title: str = ""
    filename: str = ""
    item_index: int | None = None
    total_items: int | None = None
    percent: float | None = None
    speed_bps: float | None = None
    eta_seconds: int | None = None
    downloaded_bytes: int | None = None
    total_bytes: int | None = None
    completed_count: int = 0
    failed_count: int = 0
    skipped_count: int = 0
    error: str = ""


@dataclass
class DownloadResult:
    """Summary returned when a download run finishes, fails, or is cancelled."""

    status: str  # completed | partial | failed | cancelled
    completed_count: int = 0
    failed_count: int = 0
    skipped_count: int = 0
    output_files: list[str] = field(default_factory=list)
    errors: list[tuple[str, str]] = field(default_factory=list)  # (url_or_item, friendly_error)
    cancelled: bool = False


class CancelToken:
    """Thread-safe cancellation signal checked inside yt-dlp hooks."""

    def __init__(self) -> None:
        self._event = threading.Event()

    def cancel(self) -> None:
        self._event.set()

    @property
    def is_cancelled(self) -> bool:
        return self._event.is_set()


class _ScrubbingLogger:
    """Minimal yt-dlp logger that scrubs secrets and avoids raw console spam."""

    def __init__(self, *, debug: bool = False) -> None:
        self.debug_enabled = debug
        self.messages: list[str] = []

    def debug(self, msg: str) -> None:
        if self.debug_enabled:
            self.messages.append(scrub_secrets(str(msg)))

    def warning(self, msg: str) -> None:
        if self.debug_enabled:
            self.messages.append(f"WARN: {scrub_secrets(str(msg))}")

    def error(self, msg: str) -> None:
        self.messages.append(f"ERROR: {scrub_secrets(str(msg))}")


def _default_ydl_factory(opts: dict[str, Any]) -> Any:
    try:
        import yt_dlp
    except ImportError as exc:
        raise DependencyError(
            "yt-dlp is not installed. Run: python -m pip install yt-dlp"
        ) from exc
    return yt_dlp.YoutubeDL(opts)


def _compute_percent(downloaded: int | None, total: int | None) -> float | None:
    if downloaded is None or total is None or total <= 0:
        return None
    pct = (downloaded / total) * 100.0
    return max(0.0, min(100.0, pct))


def _int_or_none(value: Any) -> int | None:
    if isinstance(value, (int, float)) and value >= 0:
        return int(value)
    return None


def _float_or_none(value: Any) -> float | None:
    if isinstance(value, (int, float)) and value >= 0:
        return float(value)
    return None


class ChikooDownloader:
    """Coordinates yt-dlp downloads with thread-safe progress emission."""

    def __init__(
        self,
        *,
        ydl_factory: Callable[[dict[str, Any]], Any] | None = None,
    ) -> None:
        self._ydl_factory = ydl_factory or _default_ydl_factory
        self._lock = threading.Lock()

    def download_urls(
        self,
        urls: list[str],
        options: DownloadOptions,
        *,
        on_progress: Callable[[ProgressEvent], None] | None = None,
        cancel_token: CancelToken | None = None,
        total_items_hint: int | None = None,
    ) -> DownloadResult:
        """Download one or more URLs using the provided validated options."""
        result = DownloadResult(status="completed")
        token = cancel_token or CancelToken()
        logger = _ScrubbingLogger(debug=options.debug)
        total_items = total_items_hint if total_items_hint is not None else len(urls)
        current_index = 1

        def emit(event: ProgressEvent) -> None:
            if on_progress is None:
                return
            with self._lock:
                on_progress(event)

        def progress_hook(data: dict[str, Any]) -> None:
            if token.is_cancelled:
                raise JobCancelledError("Download cancelled by user.")

            status = str(data.get("status") or "")
            info = data.get("info_dict") if isinstance(data.get("info_dict"), dict) else {}
            title = str(info.get("title") or Path(str(data.get("filename") or "")).name)
            filename = str(data.get("filename") or "")
            pl_index = info.get("playlist_index")
            item_idx = int(pl_index) if isinstance(pl_index, int) else current_index
            n_entries = info.get("n_entries")
            total = int(n_entries) if isinstance(n_entries, int) else total_items

            if status == "downloading":
                downloaded = _int_or_none(data.get("downloaded_bytes"))
                total_bytes = _int_or_none(data.get("total_bytes")) or _int_or_none(
                    data.get("total_bytes_estimate")
                )
                emit(
                    ProgressEvent(
                        status="downloading",
                        title=title,
                        filename=filename,
                        item_index=item_idx,
                        total_items=total,
                        percent=_compute_percent(downloaded, total_bytes),
                        speed_bps=_float_or_none(data.get("speed")),
                        eta_seconds=_int_or_none(data.get("eta")),
                        downloaded_bytes=downloaded,
                        total_bytes=total_bytes,
                        completed_count=result.completed_count,
                        failed_count=result.failed_count,
                        skipped_count=result.skipped_count,
                    )
                )
            elif status == "finished":
                if filename and filename not in result.output_files:
                    result.output_files.append(filename)
                emit(
                    ProgressEvent(
                        status="finished",
                        title=title,
                        filename=filename,
                        item_index=item_idx,
                        total_items=total,
                        percent=100.0,
                        completed_count=result.completed_count,
                        failed_count=result.failed_count,
                        skipped_count=result.skipped_count,
                    )
                )
            elif status == "error":
                emit(
                    ProgressEvent(
                        status="error",
                        title=title,
                        filename=filename,
                        item_index=item_idx,
                        total_items=total,
                        completed_count=result.completed_count,
                        failed_count=result.failed_count,
                        skipped_count=result.skipped_count,
                        error="Download error reported by backend.",
                    )
                )

        def postprocessor_hook(data: dict[str, Any]) -> None:
            if token.is_cancelled:
                raise JobCancelledError("Download cancelled by user.")
            if data.get("status") == "started":
                info = data.get("info_dict") if isinstance(data.get("info_dict"), dict) else {}
                title = str(info.get("title") or "Processing media")
                emit(
                    ProgressEvent(
                        status="postprocessing",
                        title=title,
                        item_index=current_index,
                        total_items=total_items,
                        completed_count=result.completed_count,
                        failed_count=result.failed_count,
                        skipped_count=result.skipped_count,
                    )
                )

        ydl_opts = build_ydl_opts(
            options,
            progress_hooks=[progress_hook],
            postprocessor_hooks=[postprocessor_hook],
            logger=logger,
        )

        options.output_dir.mkdir(parents=True, exist_ok=True)

        try:
            with self._ydl_factory(ydl_opts) as ydl:
                for idx, url in enumerate(urls, start=1):
                    if token.is_cancelled:
                        result.cancelled = True
                        break
                    current_index = idx
                    try:
                        code = ydl.download([url])
                        if code == 0 or code is None:
                            result.completed_count += 1
                        else:
                            result.failed_count += 1
                            result.errors.append(
                                (url, f"Backend returned non-zero exit code ({code}).")
                            )
                    except (KeyboardInterrupt, JobCancelledError):
                        result.cancelled = True
                        emit(
                            ProgressEvent(
                                status="cancelled",
                                title=url,
                                item_index=idx,
                                total_items=total_items,
                                completed_count=result.completed_count,
                                failed_count=result.failed_count,
                                skipped_count=result.skipped_count,
                            )
                        )
                        break
                    except DependencyError:
                        raise
                    except Exception as exc:
                        friendly = friendly_error_message(exc, debug=options.debug)
                        result.failed_count += 1
                        result.errors.append((url, friendly))
                        emit(
                            ProgressEvent(
                                status="error",
                                title=url,
                                item_index=idx,
                                total_items=total_items,
                                completed_count=result.completed_count,
                                failed_count=result.failed_count,
                                skipped_count=result.skipped_count,
                                error=friendly,
                            )
                        )
        except (KeyboardInterrupt, JobCancelledError):
            result.cancelled = True

        if result.cancelled:
            result.status = "cancelled"
        elif result.failed_count > 0 and result.completed_count > 0:
            result.status = "partial"
        elif result.failed_count > 0:
            result.status = "failed"
        else:
            result.status = "completed"
        return result
