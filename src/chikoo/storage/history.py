"""Atomic JSON history & job-state persistence using platformdirs."""

from __future__ import annotations

import json
import uuid
from dataclasses import asdict, dataclass, field
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from platformdirs import user_data_dir

from chikoo.storage.settings import atomic_write_json

HISTORY_SCHEMA_VERSION = 1
MAX_HISTORY_JOBS = 100


def _utc_now_iso() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


@dataclass
class JobItem:
    """Outcome record for a single media item inside a download job."""

    url: str
    title: str = ""
    status: str = "pending"  # pending | completed | skipped | failed | cancelled
    output_path: str = ""
    error: str = ""
    index: int | None = None

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> JobItem:
        known = set(cls.__dataclass_fields__)
        return cls(**{k: v for k, v in data.items() if k in known})


@dataclass
class DownloadJob:
    """Persisted record of a single, playlist, audio, or batch download job."""

    job_id: str = field(default_factory=lambda: uuid.uuid4().hex[:12])
    job_type: str = "video"  # video | playlist | audio | batch
    source_url: str = ""
    title: str = ""
    output_dir: str = ""
    quality: str = "1080p"
    container: str = "mp4"
    audio_bitrate: str = "192"
    numbering_style: str = "pad3"
    filename_template: str = "%(title).120s.%(ext)s"
    playlist_subfolder: bool = True
    skip_existing: bool = True
    status: str = "pending"  # pending | running | completed | partial | failed | cancelled
    created_at: str = field(default_factory=_utc_now_iso)
    updated_at: str = field(default_factory=_utc_now_iso)
    completed_count: int = 0
    failed_count: int = 0
    skipped_count: int = 0
    total_count: int = 0
    archive_path: str = ""
    items: list[JobItem] = field(default_factory=list)
    schema_version: int = HISTORY_SCHEMA_VERSION

    def touch(self) -> None:
        self.updated_at = _utc_now_iso()

    def to_dict(self) -> dict[str, Any]:
        data = asdict(self)
        data["schema_version"] = HISTORY_SCHEMA_VERSION
        return data

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> DownloadJob:
        raw_items = data.get("items", [])
        items = [
            JobItem.from_dict(item) for item in raw_items if isinstance(item, dict)
        ]
        known = {f for f in cls.__dataclass_fields__ if f != "items"}
        filtered = {k: v for k, v in data.items() if k in known}
        return cls(**filtered, items=items)


class HistoryStore:
    """Stores recent download jobs locally as atomic versioned JSON."""

    def __init__(self, path: Path | None = None, *, data_dir: Path | None = None) -> None:
        if path is None:
            base = data_dir or Path(user_data_dir("chikoo", appauthor=False))
            path = base / "history.json"
        self.path = path
        self.archives_dir = path.parent / "archives"

    def _read_raw(self) -> list[DownloadJob]:
        if not self.path.exists():
            return []
        try:
            payload = json.loads(self.path.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError, ValueError):
            return []
        if not isinstance(payload, dict):
            return []
        raw_jobs = payload.get("jobs", [])
        if not isinstance(raw_jobs, list):
            return []
        jobs: list[DownloadJob] = []
        for entry in raw_jobs:
            if isinstance(entry, dict):
                try:
                    jobs.append(DownloadJob.from_dict(entry))
                except (TypeError, ValueError):
                    continue
        return jobs

    def _write_raw(self, jobs: list[DownloadJob]) -> None:
        trimmed = jobs[:MAX_HISTORY_JOBS]
        atomic_write_json(
            self.path,
            {
                "schema_version": HISTORY_SCHEMA_VERSION,
                "jobs": [job.to_dict() for job in trimmed],
            },
        )

    def list_jobs(self) -> list[DownloadJob]:
        """Return jobs ordered newest-first."""
        jobs = self._read_raw()
        jobs.sort(key=lambda j: j.updated_at, reverse=True)
        return jobs

    def get_job(self, job_id: str) -> DownloadJob | None:
        """Find a job by its ID."""
        for job in self._read_raw():
            if job.job_id == job_id:
                return job
        return None

    def save_job(self, job: DownloadJob) -> DownloadJob:
        """Insert or update a job atomically."""
        job.touch()
        jobs = [existing for existing in self._read_raw() if existing.job_id != job.job_id]
        jobs.insert(0, job)
        self._write_raw(jobs)
        return job

    def delete_job(self, job_id: str) -> bool:
        """Delete a job from history; returns True if removed."""
        jobs = self._read_raw()
        remaining = [j for j in jobs if j.job_id != job_id]
        if len(remaining) == len(jobs):
            return False
        self._write_raw(remaining)
        return True

    def clear(self) -> None:
        """Remove all saved job history entries."""
        self._write_raw([])

    def archive_path_for(self, job_id: str) -> Path:
        """Return the yt-dlp download-archive file path for a job."""
        self.archives_dir.mkdir(parents=True, exist_ok=True)
        return self.archives_dir / f"{job_id}.archive.txt"
