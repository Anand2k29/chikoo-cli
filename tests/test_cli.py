"""CLI flags, splash fallbacks, and non-TTY smoke tests."""

from __future__ import annotations

import io

import pytest
from rich.console import Console

from chikoo import TAGLINE, __version__
from chikoo.cli import build_parser
from chikoo.ui.splash import show_splash


def test_cli_version_flag(capsys: pytest.CaptureFixture[str]) -> None:
    parser = build_parser()
    with pytest.raises(SystemExit) as exc:
        parser.parse_args(["--version"])
    assert exc.value.code == 0
    captured = capsys.readouterr()
    assert __version__ in captured.out
    assert "chikoo" in captured.out.lower()


def test_cli_help_flag(capsys: pytest.CaptureFixture[str]) -> None:
    parser = build_parser()
    with pytest.raises(SystemExit) as exc:
        parser.parse_args(["--help"])
    assert exc.value.code == 0
    captured = capsys.readouterr()
    assert "--no-animation" in captured.out
    assert "--no-color" in captured.out
    assert "--debug" in captured.out


def test_splash_static_and_ascii_fallback(monkeypatch: pytest.MonkeyPatch) -> None:
    buffer = io.StringIO()
    console = Console(file=buffer, no_color=True, width=90)
    monkeypatch.setattr("chikoo.ui.splash.terminal_supports_unicode", lambda: False)

    show_splash(console, animate=False, use_color=False)
    output = buffer.getvalue()
    assert TAGLINE in output
    assert __version__ in output
    assert "CHIKOO" in output or "___" in output
    assert "powered by yt-dlp" not in output.lower()
    assert "only download media" not in output.lower()
