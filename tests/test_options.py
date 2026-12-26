"""Tests for URL validation, batch parsing, templates, and ydl_opts mapping."""

from __future__ import annotations

from pathlib import Path

import pytest

from chikoo.core.errors import ValidationError
from chikoo.core.options import (
    DownloadOptions,
    build_format_selector,
    build_outtmpl,
    build_ydl_opts,
    load_batch_file,
    parse_batch_urls,
    validate_filename_template,
    validate_url,
)


def test_validate_url_accepts_http_and_https() -> None:
    assert validate_url("https://example.com/watch?v=123") == "https://example.com/watch?v=123"
    assert validate_url("  http://example.org/video  ") == "http://example.org/video"


@pytest.mark.parametrize(
    "bad_url",
    [
        "",
        "   ",
        "not a url",
        "ftp://example.com/file.mp4",
        "javascript:alert(1)",
        "file:///etc/passwd",
        "https://nodomain",
        "https://example.com/has space",
    ],
)
def test_validate_url_rejects_invalid(bad_url: str) -> None:
    with pytest.raises(ValidationError):
        validate_url(bad_url)


def test_parse_batch_urls_dedupes_and_skips_comments() -> None:
    raw = """
    # Comment line
    https://example.com/1
    https://example.com/2
    https://example.com/1
    bad-line

    https://example.com/3
    """
    valid, invalid = parse_batch_urls(raw)
    assert valid == [
        "https://example.com/1",
        "https://example.com/2",
        "https://example.com/3",
    ]
    assert len(invalid) == 1
    assert invalid[0][0] == 6


def test_load_batch_file(tmp_path: Path) -> None:
    batch = tmp_path / "urls.txt"
    batch.write_text("https://example.com/a\n# ignore\nhttps://example.com/b\n", encoding="utf-8")
    valid, invalid = load_batch_file(batch)
    assert valid == ["https://example.com/a", "https://example.com/b"]
    assert invalid == []


def test_validate_filename_template_blocks_traversal() -> None:
    assert validate_filename_template("%(title)s.%(ext)s") == "%(title)s.%(ext)s"
    for bad in ["../%(title)s.%(ext)s", "/abs/%(title)s.%(ext)s", "C:%(title)s.%(ext)s", "%(title)s"]:
        with pytest.raises(ValidationError):
            validate_filename_template(bad)


def test_build_outtmpl_playlist_numbering(tmp_path: Path) -> None:
    opts_pad3 = DownloadOptions(
        output_dir=tmp_path,
        is_playlist=True,
        playlist_title="My:Playlist*",
        numbering_style="pad3",
        playlist_subfolder=True,
    )
    rendered = build_outtmpl(opts_pad3)
    assert "03d - %(title).120s.%(ext)s" in rendered
    assert "My Playlist" in rendered

    opts_pad2 = DownloadOptions(
        output_dir=tmp_path,
        is_playlist=True,
        numbering_style="pad2",
        playlist_subfolder=False,
    )
    assert "02d - %(title).120s.%(ext)s" in build_outtmpl(opts_pad2)


def test_build_format_selector_with_and_without_ffmpeg() -> None:
    assert build_format_selector(quality="720p", container="mp4", audio_only=True, ffmpeg_available=True) == "bestaudio/best"
    with_ff = build_format_selector(quality="1080p", container="mp4", audio_only=False, ffmpeg_available=True)
    assert "bestvideo" in with_ff and "height<=1080" in with_ff
    without_ff = build_format_selector(quality="720p", container="mp4", audio_only=False, ffmpeg_available=False)
    assert "bestvideo" not in without_ff and "height<=720" in without_ff


def test_build_ydl_opts_safety_and_audio_postprocessor(tmp_path: Path) -> None:
    archive = tmp_path / "job.archive.txt"
    opts = DownloadOptions(
        output_dir=tmp_path,
        audio_only=True,
        audio_bitrate="256",
        archive_path=archive,
        ffmpeg_available=True,
    )
    ydl = build_ydl_opts(opts)
    assert ydl["continuedl"] is True
    assert ydl["nooverwrites"] is True
    assert ydl["download_archive"] == str(archive)
    assert "cookiesfrombrowser" not in ydl
    assert ydl["postprocessors"][0]["preferredcodec"] == "mp3"
    assert ydl["postprocessors"][0]["preferredquality"] == "256"
