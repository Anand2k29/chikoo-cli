"""Job state creation, resume checks, and retry helpers."""

from __future__ import annotations

from pathlib import Path

from chikoo.storage.history import DownloadJob, HistoryStore, JobItem


def create_job(
    *,
    job_type: str,
    source_url: str,
    title: str,
    output_dir: Path,
    quality: str,
    container: str,
    audio_bitrate: str,
    numbering_style: str,
    filename_template: str,
    playlist_subfolder: bool,
    skip_existing: bool,
    history_store: HistoryStore,
    entries: list[tuple[str, str]] | None = None,
) -> DownloadJob:
    """Create and persist a new download job record with an archive file path."""
    job = DownloadJob(
        job_type=job_type,
        source_url=source_url,
        title=title,
        output_dir=str(output_dir),
        quality=quality,
        container=container,
        audio_bitrate=audio_bitrate,
        numbering_style=numbering_style,
        filename_template=filename_template,
        playlist_subfolder=playlist_subfolder,
        skip_existing=skip_existing,
        status="pending",
    )
    job.archive_path = str(history_store.archive_path_for(job.job_id))
    if entries:
        job.items = [
            JobItem(url=url, title=item_title, status="pending", index=idx)
            for idx, (url, item_title) in enumerate(entries, start=1)
        ]
        job.total_count = len(job.items)
    else:
        job.items = [JobItem(url=source_url, title=title, status="pending", index=1)]
        job.total_count = 1
    return history_store.save_job(job)


def get_failed_items(job: DownloadJob) -> list[JobItem]:
    """Return items marked failed or cancelled that still have a valid URL."""
    return [
        item
        for item in job.items
        if item.status in {"failed", "cancelled"} and item.url.startswith(("http://", "https://"))
    ]


def get_pending_items(job: DownloadJob) -> list[JobItem]:
    """Return items that have not yet completed or been skipped."""
    return [
        item
        for item in job.items
        if item.status in {"pending", "failed", "cancelled"}
        and item.url.startswith(("http://", "https://"))
    ]


def can_resume_job(job: DownloadJob) -> tuple[bool, str]:
    """Honestly evaluate whether a saved job can be resumed or retried."""
    if job.status == "completed" and not get_failed_items(job):
        return False, "All items in this job are already completed."

    has_output_dir = Path(job.output_dir).exists() if job.output_dir else False
    has_archive = Path(job.archive_path).exists() if job.archive_path else False
    pending = get_pending_items(job)

    if job.source_url.startswith(("http://", "https://")) or pending:
        if has_archive:
            return True, "Archive file found — completed items will be skipped on resume."
        if has_output_dir:
            return True, "Can rerun job; existing files will be skipped if skip-existing is enabled."
        return True, "Destination folder missing — resuming will recreate it and re-download items."

    return False, "Saved job does not contain valid source URLs to resume."
