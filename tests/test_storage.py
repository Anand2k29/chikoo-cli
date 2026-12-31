"""Tests for atomic settings/history storage and job resume logic."""

from __future__ import annotations

from pathlib import Path

from chikoo.core.jobs import can_resume_job, create_job, get_failed_items, get_pending_items
from chikoo.storage.history import HistoryStore
from chikoo.storage.settings import Settings, SettingsStore


def test_settings_store_roundtrip_and_corrupt_fallback(tmp_path: Path) -> None:
    path = tmp_path / "settings.json"
    store = SettingsStore(path=path)

    loaded = store.load()
    assert loaded.default_quality == "1080p"

    loaded.default_quality = "720p"
    loaded.animation_enabled = False
    store.save(loaded)

    reloaded = store.load()
    assert reloaded.default_quality == "720p"
    assert reloaded.animation_enabled is False

    # Corrupt JSON safely falls back to defaults
    path.write_text("{not valid json", encoding="utf-8")
    assert store.load().default_quality == "1080p"

    # Invalid values clamp back to safe defaults
    bad = Settings(default_quality="9999p", filename_template="../evil.%(ext)s")
    validated = bad.validate()
    assert validated.default_quality == "1080p"
    assert ".." not in validated.filename_template


def test_history_store_crud_and_jobs_resume(tmp_path: Path) -> None:
    store = HistoryStore(path=tmp_path / "history.json")
    job = create_job(
        job_type="playlist",
        source_url="https://example.com/list",
        title="Sample Playlist",
        output_dir=tmp_path / "downloads",
        quality="1080p",
        container="mp4",
        audio_bitrate="192",
        numbering_style="pad3",
        filename_template="%(title).120s.%(ext)s",
        playlist_subfolder=True,
        skip_existing=True,
        history_store=store,
        entries=[
            ("https://example.com/1", "First"),
            ("https://example.com/2", "Second"),
        ],
    )
    assert len(store.list_jobs()) == 1
    assert store.get_job(job.job_id) is not None

    job.items[0].status = "completed"
    job.items[1].status = "failed"
    job.status = "partial"
    store.save_job(job)

    assert len(get_failed_items(job)) == 1
    assert len(get_pending_items(job)) == 1
    ok, reason = can_resume_job(job)
    assert ok is True
    assert reason

    assert store.delete_job(job.job_id) is True
    assert store.list_jobs() == []
    assert store.delete_job("missing") is False

    create_job(
        job_type="video",
        source_url="https://example.com/v",
        title="Temp",
        output_dir=tmp_path,
        quality="720p",
        container="mp4",
        audio_bitrate="192",
        numbering_style="title",
        filename_template="%(title).120s.%(ext)s",
        playlist_subfolder=False,
        skip_existing=True,
        history_store=store,
    )
    store.clear()
    assert store.list_jobs() == []


def test_quick_clear_history_flow_deletes_one_and_all(tmp_path: Path, monkeypatch) -> None:
    import io

    from rich.console import Console

    from chikoo.cli import ChikooApp
    from chikoo.ui.theme import build_rich_theme

    store = HistoryStore(path=tmp_path / "history.json", data_dir=tmp_path / "data")
    j1 = create_job(
        job_type="video",
        source_url="https://example.com/1",
        title="First Video",
        output_dir=tmp_path,
        quality="720p",
        container="mp4",
        audio_bitrate="192",
        numbering_style="title",
        filename_template="%(title).120s.%(ext)s",
        playlist_subfolder=False,
        skip_existing=True,
        history_store=store,
    )
    j2 = create_job(
        job_type="playlist",
        source_url="https://example.com/2",
        title="Second Playlist",
        output_dir=tmp_path,
        quality="1080p",
        container="mp4",
        audio_bitrate="192",
        numbering_style="pad3",
        filename_template="%(title).120s.%(ext)s",
        playlist_subfolder=True,
        skip_existing=True,
        history_store=store,
    )

    app = ChikooApp(history_store=store, no_animation=True, no_color=True)
    app.console = Console(file=io.StringIO(), theme=build_rich_theme(), no_color=True)

    # Delete one specific entry (exercises job.title / job.job_id)
    choices = iter(["one", j1.job_id])
    monkeypatch.setattr("chikoo.ui.prompts.select_numbered", lambda *a, **k: next(choices))
    monkeypatch.setattr("chikoo.ui.prompts.ask_confirm", lambda *a, **k: True)
    app._flow_quick_clear_history()
    remaining = store.list_jobs()
    assert len(remaining) == 1 and remaining[0].job_id == j2.job_id

    # Clear all remaining entries
    monkeypatch.setattr("chikoo.ui.prompts.select_numbered", lambda *a, **k: "all")
    app._flow_quick_clear_history()
    assert store.list_jobs() == []

