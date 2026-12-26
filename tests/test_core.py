"""Tests for error handling, dependencies, metadata preview, and mocked downloader."""

from __future__ import annotations

from pathlib import Path
from typing import Any

from chikoo.core.dependencies import check_dependencies
from chikoo.core.downloader import CancelToken, ChikooDownloader, ProgressEvent
from chikoo.core.errors import friendly_error_message, scrub_secrets
from chikoo.core.metadata import fetch_preview, format_duration, format_file_size
from chikoo.core.options import DownloadOptions
from chikoo.ui.progress import format_bytes_rate, format_eta


class _FakeYDLPreview:
    def __init__(self, payload: dict[str, Any]) -> None:
        self.payload = payload

    def __enter__(self) -> _FakeYDLPreview:
        return self

    def __exit__(self, *args: Any) -> None:
        return None

    def extract_info(self, url: str, download: bool = False) -> dict[str, Any]:
        assert download is False
        return self.payload


class _FakeYDLDownload:
    def __init__(self, opts: dict[str, Any], *, fail: Exception | None = None) -> None:
        self.opts = opts
        self.fail = fail

    def __enter__(self) -> _FakeYDLDownload:
        return self

    def __exit__(self, *args: Any) -> None:
        return None

    def download(self, urls: list[str]) -> int:
        if self.fail:
            raise self.fail
        hooks = self.opts.get("progress_hooks", [])
        for hook in hooks:
            hook(
                {
                    "status": "downloading",
                    "filename": "clip.mp4",
                    "downloaded_bytes": 500,
                    "total_bytes": 1000,
                    "speed": None,
                    "eta": None,
                    "info_dict": {"title": "Mock Clip", "playlist_index": 1, "n_entries": 1},
                }
            )
            hook(
                {
                    "status": "finished",
                    "filename": "clip.mp4",
                    "info_dict": {"title": "Mock Clip"},
                }
            )
        return 0


def test_scrub_secrets_and_friendly_errors() -> None:
    dirty = "Authorization: Bearer secret123 Cookie: sid=abc https://user:pass@example.com/a"
    clean = scrub_secrets(dirty)
    assert "secret123" not in clean
    assert "sid=abc" not in clean
    assert "pass@" not in clean

    msg = friendly_error_message(RuntimeError("ERROR: Private video"))
    assert "private" in msg.lower()
    fmt_msg = friendly_error_message(RuntimeError("ERROR: Requested format is not available. Use --list-formats"))
    assert "ffmpeg" in fmt_msg.lower()
    assert "restricted in your region" not in fmt_msg.lower()
    debug_msg = friendly_error_message(RuntimeError("HTTP Error 403 token=xyz"), debug=True)
    assert "[debug]" in debug_msg
    assert "xyz" not in debug_msg


def test_check_dependencies_contains_core_components() -> None:
    report = check_dependencies()
    names = {s.name for s in report.statuses}
    assert {"Python", "yt-dlp", "FFmpeg", "FFprobe", "yt-dlp-ejs", "JS Runtime"} <= names


def test_format_helpers() -> None:
    assert format_duration(None) == "Unknown"
    assert format_duration(65) == "1:05"
    assert format_duration(3661) == "1:01:01"
    assert format_bytes_rate(None) == "—"
    assert format_bytes_rate(1024 * 1024) == "1.0 MB/s"
    assert format_eta(None) == "—"
    assert format_eta(90) == "01:30"
    assert format_file_size(None) == ""
    assert format_file_size(500 * 1024) == "~500 KB"
    assert format_file_size(12 * 1024 * 1024) == "~12.0 MB"


def test_fetch_preview_single_and_playlist() -> None:
    single = fetch_preview(
        "https://example.com/watch?v=1",
        ydl_factory=lambda _opts: _FakeYDLPreview(
            {
                "title": "Demo Video",
                "extractor_key": "Example",
                "duration": 120,
                "formats": [
                    {"height": 720, "vcodec": "avc1", "acodec": "none", "ext": "mp4", "filesize": 10_000_000},
                    {"height": 1080, "vcodec": "avc1", "acodec": "none", "ext": "mp4", "filesize": 25_000_000},
                    {"vcodec": "none", "acodec": "mp4a", "abr": 128, "filesize": 2_000_000},
                ],
            }
        ),
    )
    assert single.is_playlist is False
    assert single.available_heights == (720, 1080)
    assert single.estimated_size_for("720p") == 12_000_000
    assert single.estimated_size_for("1080p") == 27_000_000
    assert single.estimated_size_for("best") == 27_000_000

    playlist = fetch_preview(
        "https://example.com/playlist",
        expect_playlist=True,
        ydl_factory=lambda _opts: _FakeYDLPreview(
            {
                "_type": "playlist",
                "title": "My List",
                "extractor_key": "Example",
                "entries": [
                    {"url": "https://example.com/1", "title": "One"},
                    {"url": "https://example.com/2", "title": "Two"},
                ],
            }
        ),
    )
    assert playlist.is_playlist is True
    assert playlist.item_count == 2


def test_downloader_emits_honest_progress_and_handles_cancel(tmp_path: Path) -> None:
    events: list[ProgressEvent] = []
    downloader = ChikooDownloader(ydl_factory=lambda opts: _FakeYDLDownload(opts))
    opts = DownloadOptions(output_dir=tmp_path)
    res = downloader.download_urls(["https://example.com/v"], opts, on_progress=events.append)

    assert res.status == "completed"
    assert res.completed_count == 1
    assert any(e.status == "downloading" and e.percent == 50.0 and e.speed_bps is None and e.eta_seconds is None for e in events)
    assert any(e.status == "finished" for e in events)

    token = CancelToken()
    token.cancel()
    cancelled = downloader.download_urls(["https://example.com/v"], opts, cancel_token=token)
    assert cancelled.status == "cancelled"
    assert cancelled.cancelled is True


def test_downloader_translates_errors(tmp_path: Path) -> None:
    downloader = ChikooDownloader(
        ydl_factory=lambda opts: _FakeYDLDownload(opts, fail=RuntimeError("Video unavailable"))
    )
    res = downloader.download_urls(["https://example.com/v"], DownloadOptions(output_dir=tmp_path))
    assert res.status == "failed"
    assert res.failed_count == 1
    assert "unavailable" in res.errors[0][1].lower()
