"""Tests for OS helpers, filename sanitization, and terminal detection flags."""

from __future__ import annotations

import pytest

from chikoo.platform.os_helpers import (
    sanitize_filename,
    should_animate,
    should_use_color,
    validate_output_dir,
)


def test_sanitize_filename_windows_illegal_and_traversal() -> None:
    raw = r'../My:Video*With?Illegal<"Chars">|\\..'
    cleaned = sanitize_filename(raw)
    for bad in '<>:"/\\|?*':
        assert bad not in cleaned
    assert ".." not in cleaned


def test_sanitize_filename_preserves_unicode() -> None:
    cleaned = sanitize_filename("नमस्ते Chikoo — 音楽テスト")
    assert "नमस्ते" in cleaned
    assert "音楽テスト" in cleaned


def test_sanitize_filename_reserved_windows_names() -> None:
    assert sanitize_filename("CON").startswith("_")
    assert sanitize_filename("nul.txt").startswith("_")
    assert sanitize_filename("COM1").startswith("_")


def test_sanitize_filename_truncates_and_fallback() -> None:
    long_title = "a" * 250
    assert len(sanitize_filename(long_title, max_length=80)) <= 80
    assert sanitize_filename("   ...  ", fallback="untitled") == "untitled"


def test_validate_output_dir_rejects_empty_and_null() -> None:
    with pytest.raises(ValueError):
        validate_output_dir("   ")
    with pytest.raises(ValueError):
        validate_output_dir("bad\x00path")


def test_color_and_animation_env_flags(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr("chikoo.platform.os_helpers.is_interactive_terminal", lambda: True)
    monkeypatch.delenv("NO_COLOR", raising=False)
    monkeypatch.delenv("TERM", raising=False)
    monkeypatch.delenv("CHIKOO_NO_ANIMATION", raising=False)

    assert should_use_color() is True
    assert should_use_color(no_color_flag=True) is False
    assert should_use_color(color_setting=False) is False

    monkeypatch.setenv("NO_COLOR", "1")
    assert should_use_color() is False
    monkeypatch.delenv("NO_COLOR", raising=False)

    assert should_animate() is True
    assert should_animate(no_animation_flag=True) is False
    assert should_animate(animation_setting=False) is False

    monkeypatch.setenv("CHIKOO_NO_ANIMATION", "1")
    assert should_animate() is False


def test_non_tty_disables_color_and_animation(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr("chikoo.platform.os_helpers.is_interactive_terminal", lambda: False)
    assert should_use_color() is False
    assert should_animate() is False
