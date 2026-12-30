"""Command-line entry point and interactive application controller for Chikoo CLI."""

from __future__ import annotations

import argparse
from dataclasses import replace
from pathlib import Path

from rich.console import Console
from rich.panel import Panel

from chikoo import APP_DISPLAY_NAME, CLI_COMMAND, TAGLINE, __version__
from chikoo.core.audio_merge import (
    MERGE_PRESETS,
    MergeOptions,
    can_stream_copy,
    check_free_disk_space,
    default_merged_filename,
    delete_original_tracks,
    estimate_output_bytes,
    format_timestamp,
    merge_mp3_tracks,
    move_originals_to_subfolder,
    parse_custom_order,
    sanitize_merged_filename,
    scan_mp3_folder,
    sort_tracks,
)
from chikoo.core.dependencies import DependencyReport, check_dependencies, ffmpeg_install_hint
from chikoo.core.downloader import CancelToken, ChikooDownloader, DownloadResult
from chikoo.core.errors import ChikooError, ValidationError, friendly_error_message
from chikoo.core.jobs import can_resume_job, create_job, get_failed_items, get_pending_items
from chikoo.core.metadata import MediaPreview, fetch_preview, format_file_size
from chikoo.core.options import (
    DownloadOptions,
    load_batch_file,
    parse_batch_urls,
    validate_filename_template,
    validate_url,
)
from chikoo.platform.os_helpers import (
    add_dir_to_windows_user_path,
    default_downloads_dir,
    ensure_directory,
    find_user_scripts_dir,
    is_dir_on_path,
    open_directory,
    pick_directory,
    should_animate,
    should_use_color,
    validate_output_dir,
)
from chikoo.storage.history import DownloadJob, HistoryStore
from chikoo.storage.settings import Settings, SettingsStore
from chikoo.ui.menus import (
    render_dependency_table,
    render_footer,
    render_history_table,
    render_job_confirmation,
    render_merge_confirmation,
    render_merge_preview_table,
    render_preview_panel,
)
from chikoo.ui.progress import DownloadProgressRenderer
from chikoo.ui.prompts import BACK, MenuOption, ask_confirm, ask_text, select_numbered
from chikoo.ui.splash import show_splash
from chikoo.ui.theme import create_console


def build_parser() -> argparse.ArgumentParser:
    """Create the top-level CLI argument parser."""
    parser = argparse.ArgumentParser(
        prog=CLI_COMMAND,
        description=f"{APP_DISPLAY_NAME} — {TAGLINE}",
        epilog="Only download content you own, are authorized to save, or where the source permits it.",
    )
    parser.add_argument(
        "--version",
        action="version",
        version=f"{CLI_COMMAND} {__version__}",
    )
    parser.add_argument(
        "--no-animation",
        action="store_true",
        help="Disable splash and progress animations (static output).",
    )
    parser.add_argument(
        "--no-color",
        action="store_true",
        help="Disable terminal colors (also honors NO_COLOR env var).",
    )
    parser.add_argument(
        "--debug",
        action="store_true",
        help="Show scrubbed technical details when errors occur.",
    )
    parser.add_argument(
        "--setup-path",
        action="store_true",
        help="Help add Python's Scripts folder to your Windows User PATH (asks first).",
    )
    return parser


class ChikooApp:
    """Interactive terminal workflow orchestrator."""

    def __init__(
        self,
        *,
        settings_store: SettingsStore | None = None,
        history_store: HistoryStore | None = None,
        downloader: ChikooDownloader | None = None,
        no_animation: bool = False,
        no_color: bool = False,
        debug: bool = False,
    ) -> None:
        self.settings_store = settings_store or SettingsStore()
        self.history_store = history_store or HistoryStore()
        self.downloader = downloader or ChikooDownloader()
        self.settings: Settings = self.settings_store.load()
        self.no_animation_flag = no_animation
        self.no_color_flag = no_color
        self.debug = debug or self.settings.debug_mode

        self.use_color = should_use_color(
            no_color_flag=self.no_color_flag,
            color_setting=self.settings.color_enabled,
        )
        self.animate = should_animate(
            no_animation_flag=self.no_animation_flag,
            animation_setting=self.settings.animation_enabled,
        )
        self.console: Console = create_console(use_color=self.use_color)
        self.deps: DependencyReport = check_dependencies()

    def _refresh_ui_flags(self) -> None:
        self.use_color = should_use_color(
            no_color_flag=self.no_color_flag,
            color_setting=self.settings.color_enabled,
        )
        self.animate = should_animate(
            no_animation_flag=self.no_animation_flag,
            animation_setting=self.settings.animation_enabled,
        )
        self.console = create_console(use_color=self.use_color)

    def run(self) -> int:
        """Run splash, optional first-run check, and main menu loop."""
        show_splash(self.console, animate=self.animate, use_color=self.use_color)

        if not self.settings.first_run_completed:
            self._first_run_check()

        while True:
            render_footer(self.console)
            choice = select_numbered(
                "What would you like to do?",
                [
                    MenuOption("1", "Download a video", "video", "single URL"),
                    MenuOption("2", "Download a playlist", "playlist", "numbered & resumable"),
                    MenuOption("3", "Extract audio (MP3)", "audio", "FFmpeg bundled"),
                    MenuOption("4", "Batch download URLs", "batch", "paste or text file"),
                    MenuOption("5", "Resume / recent downloads", "history", "retry & inspect"),
                    MenuOption("6", "Merge MP3s into one file", "merge", "combine songs sequentially"),
                    MenuOption("7", "Settings & dependency check", "settings", "defaults & health"),
                    MenuOption("i", "Info & credits", "info", "legal notice & credits"),
                    MenuOption("0", "Exit", "exit"),
                ],
                use_color=self.use_color,
                allow_back=False,
            )

            if choice in {"exit", BACK}:
                self.console.print("[chikoo.title]Goodbye from Chikoo![/chikoo.title]")
                return 0

            try:
                if choice == "video":
                    self._flow_single_video()
                elif choice == "playlist":
                    self._flow_playlist()
                elif choice == "audio":
                    self._flow_audio()
                elif choice == "batch":
                    self._flow_batch()
                elif choice == "history":
                    self._flow_history()
                elif choice == "merge":
                    self._flow_merge_mp3()
                elif choice == "settings":
                    self._flow_settings()
                elif choice == "info":
                    self._flow_info()
            except KeyboardInterrupt:
                self.console.print("\n[chikoo.warn]Action cancelled. Returning to main menu.[/chikoo.warn]")
            except ChikooError as exc:
                self.console.print(f"[chikoo.error]{exc}[/chikoo.error]")
            except Exception as exc:
                msg = friendly_error_message(exc, debug=self.debug)
                self.console.print(f"[chikoo.error]{msg}[/chikoo.error]")

    def _first_run_check(self) -> None:
        self.console.print(
            Panel(
                "Welcome to [chikoo.title]Chikoo[/chikoo.title]! Let's quickly check your local setup.\n"
                "No external tools are installed or changed without your permission.",
                title="First-Run Setup Check",
                border_style="chikoo.border",
            )
        )
        self.deps = check_dependencies()
        render_dependency_table(self.console, self.deps)
        if not self.deps.all_required_ok:
            self.console.print(
                "[chikoo.error]One or more required Python dependencies are missing.[/chikoo.error]"
            )
        elif not self.deps.ffmpeg_available:
            self.console.print(
                "[chikoo.warn]Tip: Install FFmpeg to merge 1080p+ video streams and extract MP3 audio.[/chikoo.warn]"
            )
        self.settings.first_run_completed = True
        try:
            self.settings_store.save(self.settings)
        except OSError as exc:
            self.console.print(
                f"[chikoo.warn]Note: Could not persist settings ({exc.__class__.__name__}). "
                "Continuing with in-memory defaults.[/chikoo.warn]"
            )

    def _flow_info(self) -> None:
        self.console.print(
            Panel(
                f"[chikoo.title]{APP_DISPLAY_NAME} v{__version__}[/chikoo.title]\n"
                f"{TAGLINE}\n\n"
                "[chikoo.title]Responsible use[/chikoo.title]\n"
                "Only download media you own, are authorized to download, or where the "
                "source permits it. Chikoo does not bypass DRM, paywalls, or access controls, "
                "and never automatically reads browser cookies or credentials.\n\n"
                "[chikoo.title]Privacy[/chikoo.title]\n"
                "Settings, download history, and resume archives stay locally on your device.\n\n"
                "[chikoo.title]Credits[/chikoo.title]\n"
                "Built with yt-dlp, Rich, Questionary, Platformdirs, and optional FFmpeg/FFprobe.",
                title="Info, Legal & Credits",
                border_style="chikoo.border",
                padding=(1, 2),
            )
        )

    def _ask_destination(self) -> Path | None:
        default_dir = Path(self.settings.default_output_dir)
        cwd = Path.cwd()
        choice = select_numbered(
            "Where should files be saved?",
            [
                MenuOption("1", "Browse folder (open window)", "browse", "pick visually"),
                MenuOption("2", f"Default folder ({default_dir})", "default"),
                MenuOption("3", f"Current folder ({cwd})", "cwd"),
                MenuOption("4", "Enter a custom folder path", "custom"),
            ],
            use_color=self.use_color,
        )
        if choice == BACK:
            return None
        if choice == "browse":
            self.console.print("[chikoo.muted]Opening folder selector window...[/chikoo.muted]")
            picked, available = pick_directory(default_dir, title="Choose where Chikoo should save downloads")
            if picked is not None:
                return picked
            if not available:
                self.console.print(
                    "[chikoo.warn]Folder picker window is unavailable in this environment. "
                    "Please enter the path manually or pick Default/Current folder.[/chikoo.warn]"
                )
            else:
                self.console.print("[chikoo.muted]No folder selected.[/chikoo.muted]")
            return None
        if choice == "default":
            return default_dir
        if choice == "cwd":
            return cwd
        raw = ask_text("Enter destination folder path", default=str(default_dir), use_color=self.use_color)
        if raw is None:
            return None
        try:
            return validate_output_dir(raw)
        except ValueError as exc:
            self.console.print(f"[chikoo.error]{exc}[/chikoo.error]")
            return None

    def _ask_quality(self, preview: MediaPreview | None = None) -> str | None:
        base_options = [
            ("1", "480p", "480p", "small file"),
            ("2", "720p", "720p", "balanced HD"),
            ("3", "1080p", "1080p", "Full HD"),
            ("4", "1440p", "1440p", "2K if available"),
            ("5", "2160p", "2160p", "4K if available"),
            ("6", "Best available", "best", "source maximum"),
        ]
        options: list[MenuOption] = []
        for key, label, value, desc in base_options:
            est_bytes = preview.estimated_size_for(value) if preview else None
            size_text = format_file_size(est_bytes)
            full_desc = f"{desc}, {size_text}" if size_text else desc
            options.append(MenuOption(key, label, value, full_desc))
        choice = select_numbered(
            f"Choose video quality (default setting: {self.settings.default_quality})",
            options,
            use_color=self.use_color,
        )
        return None if choice == BACK else choice

    def _ask_container(self) -> str | None:
        choice = select_numbered(
            "Choose output container",
            [
                MenuOption("1", "MP4", "mp4", "best device compatibility"),
                MenuOption("2", "MKV", "mkv", "flexible stream merging"),
                MenuOption("3", "WebM", "webm", "native web format"),
                MenuOption("4", "Auto / Best", "best", "let yt-dlp choose"),
            ],
            use_color=self.use_color,
        )
        return None if choice == BACK else choice

    def _ask_numbering_and_template(self, *, is_playlist: bool) -> tuple[str, str] | None:
        if not is_playlist:
            choice = select_numbered(
                "Choose filename style",
                [
                    MenuOption("1", "Title only", "title", "Title.ext"),
                    MenuOption("2", "Custom yt-dlp template", "custom", self.settings.filename_template),
                ],
                use_color=self.use_color,
            )
            if choice == BACK:
                return None
            if choice == "title":
                return "title", "%(title).120s.%(ext)s"
        else:
            choice = select_numbered(
                "Choose playlist filename numbering",
                [
                    MenuOption("1", "001 - Title.ext", "pad3", "3-digit padding"),
                    MenuOption("2", "01 - Title.ext", "pad2", "2-digit padding"),
                    MenuOption("3", "Title only", "title", "no index prefix"),
                    MenuOption("4", "Custom template", "custom", self.settings.filename_template),
                ],
                use_color=self.use_color,
            )
            if choice == BACK:
                return None
            if choice != "custom":
                return choice, self.settings.filename_template

        raw = ask_text(
            "Enter safe filename template (must include %(ext)s)",
            default=self.settings.filename_template,
            use_color=self.use_color,
        )
        if raw is None:
            return None
        try:
            validated = validate_filename_template(raw)
        except ValidationError as exc:
            self.console.print(f"[chikoo.error]{exc}[/chikoo.error]")
            return None
        return "custom", validated

    def _preview_url(self, url: str, *, expect_playlist: bool) -> MediaPreview | None:
        if not self.deps.all_required_ok:
            self.console.print(
                "[chikoo.error]yt-dlp is missing. Install it with: python -m pip install yt-dlp[/chikoo.error]"
            )
            return None
        self.console.print("[chikoo.muted]Fetching metadata preview...[/chikoo.muted]")
        try:
            preview = fetch_preview(url, expect_playlist=expect_playlist, debug=self.debug)
        except ChikooError as exc:
            self.console.print(f"[chikoo.error]{exc}[/chikoo.error]")
            return None
        render_preview_panel(self.console, preview)
        return preview

    def _execute_job(
        self,
        *,
        job: DownloadJob,
        urls: list[str],
        options: DownloadOptions,
    ) -> DownloadResult:
        ensure_directory(options.output_dir)
        job.status = "running"
        self.history_store.save_job(job)

        cancel_token = CancelToken()
        with DownloadProgressRenderer(
            self.console,
            animate=self.animate,
            total_items=len(urls) if len(urls) > 1 else max(1, job.total_count),
        ) as renderer:
            try:
                result = self.downloader.download_urls(
                    urls,
                    options,
                    on_progress=renderer.update,
                    cancel_token=cancel_token,
                    total_items_hint=job.total_count or len(urls),
                )
            except KeyboardInterrupt:
                cancel_token.cancel()
                result = DownloadResult(status="cancelled", cancelled=True)

        job.status = result.status
        job.completed_count = result.completed_count
        job.failed_count = result.failed_count
        job.skipped_count = result.skipped_count
        if result.errors:
            err_map = dict(result.errors)
            for item in job.items:
                if item.url in err_map:
                    item.status = "failed"
                    item.error = err_map[item.url]
        elif result.status == "completed":
            attempted = set(urls)
            for item in job.items:
                if item.url in attempted or item.status == "pending":
                    item.status = "completed"
                    item.error = ""
        elif result.cancelled:
            for item in job.items:
                if item.status == "pending":
                    item.status = "cancelled"
        self.history_store.save_job(job)

        self._render_completion(result, options.output_dir, job.job_id)
        return result

    def _render_completion(self, result: DownloadResult, output_dir: Path, job_id: str) -> None:
        if result.status == "completed":
            self.console.print(
                Panel(
                    f"[chikoo.ok]Download complete![/chikoo.ok]\n"
                    f"Completed: {result.completed_count}   Failed: {result.failed_count}\n"
                    f"Saved to: {output_dir}",
                    border_style="chikoo.ok",
                )
            )
        elif result.status == "cancelled":
            self.console.print(
                Panel(
                    f"[chikoo.warn]Download paused/cancelled safely.[/chikoo.warn]\n"
                    f"Partial files are kept for resuming.\n"
                    f"To resume later: open main menu → 5 (Resume / recent downloads) → job {job_id}.",
                    border_style="chikoo.warn",
                )
            )
        else:
            lines = [
                f"[chikoo.warn]Finished with status: {result.status}[/chikoo.warn]",
                f"Completed: {result.completed_count}   Failed: {result.failed_count}",
                f"Destination: {output_dir}",
            ]
            for target, message in result.errors[:5]:
                lines.append(f"• {target}: {message}")
            if len(result.errors) > 5:
                lines.append(f"… and {len(result.errors) - 5} more error(s). Check history option 5.")
            self.console.print(Panel("\n".join(lines), border_style="chikoo.warn"))

        if (
            result.completed_count > 0
            and output_dir.exists()
            and ask_confirm("Open destination folder?", default=False, use_color=self.use_color)
            and not open_directory(output_dir)
        ):
            self.console.print("[chikoo.muted]Could not open folder automatically.[/chikoo.muted]")

    def _flow_single_video(self) -> None:
        raw_url = ask_text("Paste video URL", use_color=self.use_color)
        if not raw_url:
            return
        url = validate_url(raw_url)
        preview = self._preview_url(url, expect_playlist=False)
        if preview is None:
            return

        quality = self._ask_quality(preview)
        if quality is None:
            return
        container = self._ask_container()
        if container is None:
            return
        naming = self._ask_numbering_and_template(is_playlist=False)
        if naming is None:
            return
        dest = self._ask_destination()
        if dest is None:
            return

        numbering_style, tpl = naming
        options = DownloadOptions(
            output_dir=dest,
            quality=quality,
            container=container,
            numbering_style=numbering_style,
            filename_template=tpl,
            is_playlist=False,
            skip_existing=self.settings.skip_existing,
            ffmpeg_available=self.deps.ffmpeg_available,
            ffmpeg_location=self.deps.ffmpeg_location,
            debug=self.debug,
        )
        render_job_confirmation(self.console, label="Single video", url_or_count=preview.title, options=options)
        if not ask_confirm("Start download now?", default=True, use_color=self.use_color):
            self.console.print("[chikoo.muted]Download skipped.[/chikoo.muted]")
            return

        job = create_job(
            job_type="video",
            source_url=url,
            title=preview.title,
            output_dir=dest,
            quality=quality,
            container=container,
            audio_bitrate=self.settings.default_audio_bitrate,
            numbering_style=numbering_style,
            filename_template=tpl,
            playlist_subfolder=False,
            skip_existing=self.settings.skip_existing,
            history_store=self.history_store,
        )
        options = replace(options, archive_path=Path(job.archive_path))
        self._execute_job(job=job, urls=[url], options=options)

    def _flow_playlist(self) -> None:
        raw_url = ask_text("Paste playlist URL", use_color=self.use_color)
        if not raw_url:
            return
        url = validate_url(raw_url)
        preview = self._preview_url(url, expect_playlist=True)
        if preview is None:
            return

        quality = self._ask_quality(preview)
        if quality is None:
            return
        container = self._ask_container()
        if container is None:
            return
        naming = self._ask_numbering_and_template(is_playlist=True)
        if naming is None:
            return
        subfolder = ask_confirm(
            "Save inside a playlist-specific subfolder?",
            default=self.settings.playlist_subfolder,
            use_color=self.use_color,
        )
        dest = self._ask_destination()
        if dest is None:
            return

        numbering_style, tpl = naming
        options = DownloadOptions(
            output_dir=dest,
            quality=quality,
            container=container,
            numbering_style=numbering_style,
            filename_template=tpl,
            playlist_subfolder=subfolder,
            playlist_title=preview.title,
            is_playlist=True,
            skip_existing=self.settings.skip_existing,
            ffmpeg_available=self.deps.ffmpeg_available,
            ffmpeg_location=self.deps.ffmpeg_location,
            debug=self.debug,
        )
        render_job_confirmation(
            self.console,
            label="Playlist download",
            url_or_count=f"{preview.title} ({preview.item_count} items)",
            options=options,
        )
        if not ask_confirm("Start playlist download?", default=True, use_color=self.use_color):
            return

        entries = list(preview.entries) if preview.entries else None
        job = create_job(
            job_type="playlist",
            source_url=url,
            title=preview.title,
            output_dir=dest,
            quality=quality,
            container=container,
            audio_bitrate=self.settings.default_audio_bitrate,
            numbering_style=numbering_style,
            filename_template=tpl,
            playlist_subfolder=subfolder,
            skip_existing=self.settings.skip_existing,
            history_store=self.history_store,
            entries=entries,
        )
        options = replace(options, archive_path=Path(job.archive_path))
        self._execute_job(job=job, urls=[url], options=options)

    def _flow_audio(self) -> None:
        self.deps = check_dependencies()
        if not self.deps.ffmpeg_available:
            ffmpeg_status = self.deps.get_status("FFmpeg")
            hint = ffmpeg_status.install_hint if ffmpeg_status else ffmpeg_install_hint()
            self.console.print(
                Panel(
                    "[chikoo.warn]FFmpeg is required for MP3 audio conversion.[/chikoo.warn]\n"
                    "Chikoo will not install system software silently.\n\n"
                    "To install FFmpeg manually, run:\n"
                    f"  {hint}",
                    title="FFmpeg Not Detected",
                    border_style="chikoo.warn",
                )
            )
            return

        raw_url = ask_text("Paste video or playlist URL for MP3 extraction", use_color=self.use_color)
        if not raw_url:
            return
        url = validate_url(raw_url)
        bitrate = select_numbered(
            "Choose MP3 audio quality",
            [
                MenuOption("1", "128 kbps", "128", "compact"),
                MenuOption("2", "192 kbps", "192", "balanced"),
                MenuOption("3", "256 kbps", "256", "high quality"),
                MenuOption("4", "320 kbps", "320", "maximum MP3"),
            ],
            use_color=self.use_color,
        )
        if bitrate == BACK:
            return
        dest = self._ask_destination()
        if dest is None:
            return

        is_pl = ask_confirm("Is this a playlist URL?", default=False, use_color=self.use_color)
        options = DownloadOptions(
            output_dir=dest,
            audio_only=True,
            audio_bitrate=bitrate,
            is_playlist=is_pl,
            numbering_style="pad3" if is_pl else "title",
            playlist_subfolder=is_pl,
            skip_existing=self.settings.skip_existing,
            ffmpeg_available=True,
            ffmpeg_location=self.deps.ffmpeg_location,
            debug=self.debug,
        )
        render_job_confirmation(self.console, label="Extract Audio (MP3)", url_or_count=url, options=options)
        if not ask_confirm("Start MP3 extraction?", default=True, use_color=self.use_color):
            return

        job = create_job(
            job_type="audio",
            source_url=url,
            title=f"Audio MP3 ({bitrate} kbps)",
            output_dir=dest,
            quality="best",
            container="best",
            audio_bitrate=bitrate,
            numbering_style="pad3" if is_pl else "title",
            filename_template=self.settings.filename_template,
            playlist_subfolder=is_pl,
            skip_existing=self.settings.skip_existing,
            history_store=self.history_store,
        )
        options = replace(options, archive_path=Path(job.archive_path))
        result = self._execute_job(job=job, urls=[url], options=options)

        if is_pl and result.status == "completed":
            merge_folder = self._find_downloaded_mp3_folder(dest)
            if merge_folder is not None and ask_confirm(
                "Merge these downloaded MP3 tracks into a single file?",
                default=False,
                use_color=self.use_color,
            ):
                self._flow_merge_mp3(preset_folder=merge_folder)

    def _find_downloaded_mp3_folder(self, base_dir: Path) -> Path | None:
        """Return `base_dir` or its newest subfolder that contains at least 2 MP3 files."""
        if not base_dir.exists():
            return None
        direct_mp3s = [p for p in base_dir.iterdir() if p.is_file() and p.suffix.lower() == ".mp3"]
        if len(direct_mp3s) >= 2:
            return base_dir
        candidate_dirs: list[tuple[float, Path]] = []
        for sub in base_dir.iterdir():
            if not sub.is_dir():
                continue
            mp3s = [p for p in sub.iterdir() if p.is_file() and p.suffix.lower() == ".mp3"]
            if len(mp3s) >= 2:
                newest = max(p.stat().st_mtime for p in mp3s)
                candidate_dirs.append((newest, sub))
        if not candidate_dirs:
            return None
        candidate_dirs.sort(key=lambda pair: pair[0], reverse=True)
        return candidate_dirs[0][1]

    def _ask_merge_folder(self) -> Path | None:
        default_dir = Path(self.settings.default_output_dir)
        cwd = Path.cwd()
        choice = select_numbered(
            "Which folder contains your MP3 files?",
            [
                MenuOption("1", "Browse folder (open window)", "browse", "pick visually"),
                MenuOption("2", f"Default folder ({default_dir})", "default"),
                MenuOption("3", f"Current folder ({cwd})", "cwd"),
                MenuOption("4", "Enter a custom folder path", "custom"),
            ],
            use_color=self.use_color,
        )
        if choice == BACK:
            return None
        if choice == "browse":
            self.console.print("[chikoo.muted]Opening folder selector window...[/chikoo.muted]")
            picked, available = pick_directory(default_dir, title="Select folder containing MP3 files")
            if picked is not None:
                return picked
            if not available:
                self.console.print(
                    "[chikoo.warn]Folder picker window is unavailable in this environment. "
                    "Please enter the path manually or pick Default/Current folder.[/chikoo.warn]"
                )
            else:
                self.console.print("[chikoo.muted]No folder selected.[/chikoo.muted]")
            return None
        if choice == "default":
            return default_dir
        if choice == "cwd":
            return cwd
        raw = ask_text("Enter folder path containing MP3 files", default=str(default_dir), use_color=self.use_color)
        if raw is None:
            return None
        try:
            return validate_output_dir(raw)
        except ValueError as exc:
            self.console.print(f"[chikoo.error]{exc}[/chikoo.error]")
            return None

    def _flow_merge_mp3(self, *, preset_folder: Path | None = None) -> None:
        self.deps = check_dependencies()
        if not self.deps.ffmpeg_available or not self.deps.ffmpeg_location:
            ffmpeg_status = self.deps.get_status("FFmpeg")
            hint = ffmpeg_status.install_hint if ffmpeg_status else ffmpeg_install_hint()
            self.console.print(
                Panel(
                    "[chikoo.warn]FFmpeg is required to merge MP3 files.[/chikoo.warn]\n"
                    "Open Settings & dependency check (option 7) or install manually:\n"
                    f"  {hint}",
                    title="FFmpeg Not Detected",
                    border_style="chikoo.warn",
                )
            )
            return

        folder = preset_folder if preset_folder is not None else self._ask_merge_folder()
        if folder is None:
            return
        if not folder.exists() or not folder.is_dir():
            self.console.print(f"[chikoo.error]Folder not found: {folder}[/chikoo.error]")
            return

        tracks = scan_mp3_folder(folder, ffmpeg_path=self.deps.ffmpeg_location)
        if len(tracks) < 2:
            self.console.print(
                f"[chikoo.warn]Found {len(tracks)} MP3 file(s) in '{folder}'. "
                "Need at least 2 MP3 files to merge.[/chikoo.warn]"
            )
            return

        readable_tracks = [t for t in tracks if not t.unreadable]
        unreadable_count = len(tracks) - len(readable_tracks)
        if unreadable_count:
            self.console.print(
                f"[chikoo.warn]Skipping {unreadable_count} unreadable/empty MP3 file(s).[/chikoo.warn]"
            )
            tracks = readable_tracks
        if len(tracks) < 2:
            self.console.print("[chikoo.error]Not enough readable MP3 files left to merge.[/chikoo.error]")
            return

        render_merge_preview_table(self.console, tracks)

        order_choice = select_numbered(
            "How should tracks be ordered?",
            [
                MenuOption("1", "Natural number order", "natural", "001, 2, 10 — recommended"),
                MenuOption("2", "Alphabetical (A → Z)", "alpha"),
                MenuOption("3", "Date modified (oldest first)", "oldest"),
                MenuOption("4", "Date modified (newest first)", "newest"),
                MenuOption("5", "Reverse current order", "reverse"),
                MenuOption("6", "Custom order / skip tracks", "custom", "e.g. 3,1,2,4-10"),
            ],
            use_color=self.use_color,
        )
        if order_choice == BACK:
            return

        order_labels = {
            "natural": "natural number order",
            "alpha": "alphabetical order",
            "oldest": "oldest modified first",
            "newest": "newest modified first",
            "reverse": "reversed order",
            "custom": "custom order",
        }
        if order_choice == "custom":
            raw_order = ask_text(
                f"Enter track numbers in desired order (1-{len(tracks)}, e.g. 3,1,2,4-{len(tracks)})",
                use_color=self.use_color,
            )
            if not raw_order:
                return
            try:
                indices = parse_custom_order(raw_order, len(tracks))
            except ValidationError as exc:
                self.console.print(f"[chikoo.error]{exc}[/chikoo.error]")
                return
            tracks = [tracks[i] for i in indices]
        else:
            tracks = sort_tracks(tracks, order_choice)

        gap_choice = select_numbered(
            "Add a silence gap between songs?",
            [
                MenuOption("1", "Gapless (0 seconds)", "0"),
                MenuOption("2", "Short pause (1 second)", "1"),
                MenuOption("3", "Standard pause (2 seconds)", "2"),
                MenuOption("4", "Longer pause (3 seconds)", "3"),
                MenuOption("5", "Custom seconds", "custom"),
            ],
            use_color=self.use_color,
        )
        if gap_choice == BACK:
            return
        if gap_choice == "custom":
            raw_gap = ask_text("Enter gap length in seconds (0 to 30)", default="2", use_color=self.use_color)
            if raw_gap is None:
                return
            try:
                gap_seconds = float(raw_gap.strip())
            except ValueError:
                self.console.print("[chikoo.error]Please enter a valid number of seconds.[/chikoo.error]")
                return
            if gap_seconds < 0 or gap_seconds > 30:
                self.console.print("[chikoo.error]Silence gap must be between 0 and 30 seconds.[/chikoo.error]")
                return
        else:
            gap_seconds = float(gap_choice)

        copy_ok, copy_note = can_stream_copy(tracks, gap_seconds=gap_seconds)
        quality_options: list[MenuOption] = []
        for idx, preset in enumerate(MERGE_PRESETS, start=1):
            est_bytes = estimate_output_bytes(tracks, preset, gap_seconds=gap_seconds)
            est_text = format_file_size(est_bytes)
            if preset.key == "copy" and not copy_ok:
                desc = f"unavailable — {copy_note}"
            else:
                desc = f"{preset.description}, {est_text}" if est_text else preset.description
            quality_options.append(MenuOption(str(idx), preset.label, preset.key, desc))

        preset_key = select_numbered(
            "Choose output quality / size",
            quality_options,
            use_color=self.use_color,
        )
        if preset_key == BACK:
            return
        if preset_key == "copy" and not copy_ok:
            self.console.print(
                f"[chikoo.warn]Fast copy unavailable ({copy_note}). Switching to Balanced (192 kbps).[/chikoo.warn]"
            )
            preset_key = "balanced"

        export_tracklist = ask_confirm(
            "Export a timestamped tracklist (.txt)?",
            default=True,
            use_color=self.use_color,
        )

        default_name = default_merged_filename(folder)
        raw_name = ask_text("Merged filename", default=default_name, use_color=self.use_color)
        if raw_name is None:
            return
        final_name = sanitize_merged_filename(raw_name, fallback_folder=folder)
        output_path = folder / final_name

        overwrite = False
        if output_path.exists():
            overwrite = ask_confirm(
                f"'{final_name}' already exists. Overwrite it?",
                default=False,
                use_color=self.use_color,
            )
            if not overwrite:
                self.console.print("[chikoo.muted]Merge cancelled — existing file kept intact.[/chikoo.muted]")
                return

        selected_preset = next(p for p in MERGE_PRESETS if p.key == preset_key)
        est_bytes = estimate_output_bytes(tracks, selected_preset, gap_seconds=gap_seconds)
        enough_space, free_bytes = check_free_disk_space(folder, est_bytes)
        if not enough_space and free_bytes is not None:
            self.console.print(
                f"[chikoo.warn]Low disk space warning: {format_file_size(free_bytes)} free, "
                f"estimated output is {format_file_size(est_bytes)}.[/chikoo.warn]"
            )

        options = MergeOptions(
            tracks=tuple(tracks),
            output_path=output_path,
            preset_key=preset_key,
            gap_seconds=gap_seconds,
            export_tracklist=export_tracklist,
            overwrite_existing=overwrite,
            ffmpeg_path=self.deps.ffmpeg_location,
        )
        use_copy = preset_key == "copy" and copy_ok
        render_merge_confirmation(
            self.console,
            options=options,
            order_label=order_labels[order_choice],
            estimated_bytes=est_bytes,
            use_stream_copy=use_copy,
        )
        if not ask_confirm(f"Start merging {len(tracks)} MP3 files?", default=True, use_color=self.use_color):
            self.console.print("[chikoo.muted]Merge cancelled.[/chikoo.muted]")
            return

        cancel_token = CancelToken()
        with DownloadProgressRenderer(self.console, animate=self.animate, total_items=1) as renderer:
            try:
                result = merge_mp3_tracks(
                    options,
                    on_progress=renderer.update,
                    cancel_token=cancel_token,
                )
            except KeyboardInterrupt:
                cancel_token.cancel()
                result = None

        if result is None or result.status == "cancelled":
            self.console.print(
                Panel(
                    "[chikoo.warn]Merge cancelled safely.[/chikoo.warn]\n"
                    "Any temporary output file was removed and your original MP3s are untouched.",
                    border_style="chikoo.warn",
                )
            )
            return

        if result.status != "completed" or result.output_path is None:
            self.console.print(
                Panel(
                    f"[chikoo.error]Merge failed.[/chikoo.error]\n{result.error}",
                    border_style="chikoo.error",
                )
            )
            return

        dur_text = format_timestamp(result.total_duration_seconds) if result.total_duration_seconds is not None else "Unknown"
        size_text = format_file_size(result.output_size_bytes).lstrip("~") or "—"
        summary_lines = [
            "[chikoo.ok]Merge complete![/chikoo.ok]",
            f"Tracks merged: {result.merged_count}   •   Duration: {dur_text}   •   Final size: {size_text}",
            f"Saved to:      {result.output_path}",
        ]
        if result.tracklist_path is not None:
            summary_lines.append(f"Tracklist:     {result.tracklist_path}")
        for note in result.warnings:
            summary_lines.append(f"[chikoo.warn]Note: {note}[/chikoo.warn]")
        self.console.print(Panel("\n".join(summary_lines), border_style="chikoo.ok"))

        post_action = select_numbered(
            f"What would you like to do with the {len(tracks)} original MP3 files?",
            [
                MenuOption("1", "Keep them as they are", "keep", "recommended"),
                MenuOption("2", 'Move originals into an "Individual Tracks" subfolder', "move"),
                MenuOption("3", "Delete original MP3s", "delete", "asks once more to confirm"),
            ],
            use_color=self.use_color,
            allow_back=False,
        )
        if post_action == "move":
            moved, errs = move_originals_to_subfolder(tracks)
            self.console.print(f"[chikoo.ok]Moved {moved} file(s) to 'Individual Tracks'.[/chikoo.ok]")
            for err in errs:
                self.console.print(f"[chikoo.warn]{err}[/chikoo.warn]")
        elif post_action == "delete" and ask_confirm(
            f"Permanently delete {len(tracks)} original MP3 files? (Cannot be undone.)",
            default=False,
            use_color=self.use_color,
        ):
            deleted, errs = delete_original_tracks(tracks)
            self.console.print(f"[chikoo.ok]Deleted {deleted} original file(s).[/chikoo.ok]")
            for err in errs:
                self.console.print(f"[chikoo.warn]{err}[/chikoo.warn]")

        if (
            folder.exists()
            and ask_confirm("Open destination folder?", default=False, use_color=self.use_color)
            and not open_directory(folder)
        ):
            self.console.print("[chikoo.muted]Could not open folder automatically.[/chikoo.muted]")

    def _flow_batch(self) -> None:
        source_mode = select_numbered(
            "How would you like to provide batch URLs?",
            [
                MenuOption("1", "Load URLs from a text file", "file", "one URL per line"),
                MenuOption("2", "Paste comma- or space-separated URLs", "paste"),
            ],
            use_color=self.use_color,
        )
        if source_mode == BACK:
            return

        if source_mode == "file":
            raw_path = ask_text("Enter path to .txt file", use_color=self.use_color)
            if not raw_path:
                return
            valid_urls, invalid = load_batch_file(raw_path)
        else:
            raw_text = ask_text("Paste URLs separated by spaces or commas", use_color=self.use_color)
            if not raw_text:
                return
            normalized = raw_text.replace(",", "\n").replace(" ", "\n")
            valid_urls, invalid = parse_batch_urls(normalized)

        if invalid:
            self.console.print(f"[chikoo.warn]Skipped {len(invalid)} invalid line(s).[/chikoo.warn]")
        if not valid_urls:
            self.console.print("[chikoo.error]No valid URLs found.[/chikoo.error]")
            return

        quality = self._ask_quality()
        if quality is None:
            return
        container = self._ask_container()
        if container is None:
            return
        dest = self._ask_destination()
        if dest is None:
            return

        options = DownloadOptions(
            output_dir=dest,
            quality=quality,
            container=container,
            numbering_style="title",
            is_playlist=False,
            skip_existing=self.settings.skip_existing,
            ffmpeg_available=self.deps.ffmpeg_available,
            ffmpeg_location=self.deps.ffmpeg_location,
            debug=self.debug,
        )
        render_job_confirmation(
            self.console,
            label="Batch URL download",
            url_or_count=f"{len(valid_urls)} valid URLs",
            options=options,
        )
        if not ask_confirm(f"Start downloading {len(valid_urls)} URL(s)?", default=True, use_color=self.use_color):
            return

        job = create_job(
            job_type="batch",
            source_url=valid_urls[0],
            title=f"Batch ({len(valid_urls)} URLs)",
            output_dir=dest,
            quality=quality,
            container=container,
            audio_bitrate=self.settings.default_audio_bitrate,
            numbering_style="title",
            filename_template=self.settings.filename_template,
            playlist_subfolder=False,
            skip_existing=self.settings.skip_existing,
            history_store=self.history_store,
            entries=[(u, u) for u in valid_urls],
        )
        options = replace(options, archive_path=Path(job.archive_path))
        self._execute_job(job=job, urls=valid_urls, options=options)

    def _flow_history(self) -> None:
        jobs = self.history_store.list_jobs()
        if not jobs:
            self.console.print("[chikoo.muted]No download history yet.[/chikoo.muted]")
            return

        render_history_table(self.console, jobs[:15])
        choices = [
            MenuOption(str(i), f"{(j.title or j.source_url)[:36]} ({j.status})", j.job_id)
            for i, j in enumerate(jobs[:9], start=1)
        ]
        choices.append(MenuOption("0", "Back", BACK))
        selected_id = select_numbered("Select a job to inspect or resume", choices, use_color=self.use_color)
        if selected_id == BACK:
            return

        job = self.history_store.get_job(selected_id)
        if job is None:
            return

        resumable, reason = can_resume_job(job)
        self.console.print(
            Panel(
                f"Title: {job.title}\n"
                f"Type: {job.job_type}   Status: {job.status}\n"
                f"Destination: {job.output_dir}\n"
                f"Completed: {job.completed_count}   Failed: {job.failed_count}\n"
                f"Resume check: {reason}",
                title=f"Job {job.job_id}",
                border_style="chikoo.border",
            )
        )
        action = select_numbered(
            "Choose an action",
            [
                MenuOption("1", "Resume / rerun job", "resume", "skips completed if archive exists"),
                MenuOption("2", "Retry failed items only", "retry"),
                MenuOption("3", "Remove from history", "delete"),
                MenuOption("0", "Back", BACK),
            ],
            use_color=self.use_color,
        )
        if action == BACK:
            return
        if action == "delete":
            if ask_confirm("Delete this history entry? (Downloaded files stay intact.)", default=False, use_color=self.use_color):
                self.history_store.delete_job(job.job_id)
                self.console.print("[chikoo.ok]History entry removed.[/chikoo.ok]")
            return
        if action == "resume" and not resumable:
            self.console.print(f"[chikoo.warn]{reason}[/chikoo.warn]")
            return

        if action == "resume" and job.job_type == "playlist" and job.source_url:
            urls = [job.source_url]
        else:
            target_items = get_failed_items(job) if action == "retry" else get_pending_items(job)
            urls = [item.url for item in target_items] if target_items else [job.source_url]
        if not urls or not urls[0]:
            self.console.print("[chikoo.warn]No URLs available to retry.[/chikoo.warn]")
            return

        options = DownloadOptions(
            output_dir=Path(job.output_dir),
            quality=job.quality,
            container=job.container,
            audio_only=job.job_type == "audio",
            audio_bitrate=job.audio_bitrate,
            numbering_style=job.numbering_style,
            filename_template=job.filename_template,
            playlist_subfolder=job.playlist_subfolder,
            playlist_title=job.title if job.job_type == "playlist" else "",
            is_playlist=job.job_type == "playlist",
            skip_existing=job.skip_existing,
            archive_path=Path(job.archive_path) if job.archive_path else None,
            ffmpeg_available=self.deps.ffmpeg_available,
            ffmpeg_location=self.deps.ffmpeg_location,
            debug=self.debug,
        )
        if ask_confirm(f"Proceed with {action} ({len(urls)} target(s))?", default=True, use_color=self.use_color):
            self._execute_job(job=job, urls=urls, options=options)

    def _flow_settings(self) -> None:
        while True:
            self.deps = check_dependencies()
            render_dependency_table(self.console, self.deps)
            choice = select_numbered(
                "Settings & Maintenance",
                [
                    MenuOption("1", f"Default folder: {self.settings.default_output_dir}", "dir"),
                    MenuOption("2", f"Default quality: {self.settings.default_quality}", "quality"),
                    MenuOption("3", f"Default container: {self.settings.default_container.upper()}", "container"),
                    MenuOption("4", f"Animations: {'On' if self.settings.animation_enabled else 'Off'}", "anim"),
                    MenuOption("5", f"Colors: {'On' if self.settings.color_enabled else 'Off'}", "color"),
                    MenuOption("6", "Clear download history", "clear_history"),
                    MenuOption("7", "Reset all settings to defaults", "reset"),
                    MenuOption("0", "Back to main menu", BACK),
                ],
                use_color=self.use_color,
            )
            if choice == BACK:
                return
            if choice == "dir":
                raw = ask_text("New default output folder", default=self.settings.default_output_dir, use_color=self.use_color)
                if raw:
                    try:
                        resolved_dir = validate_output_dir(raw)
                    except ValueError as exc:
                        self.console.print(f"[chikoo.error]{exc}[/chikoo.error]")
                        continue
                    if ask_confirm(f"Save default folder as {resolved_dir}?", default=True, use_color=self.use_color):
                        self.settings.default_output_dir = str(resolved_dir)
                        self.settings_store.save(self.settings)
            elif choice == "quality":
                val = self._ask_quality()
                if val and ask_confirm(f"Set default quality to {val}?", default=True, use_color=self.use_color):
                    self.settings.default_quality = val
                    self.settings_store.save(self.settings)
            elif choice == "container":
                val = self._ask_container()
                if val and ask_confirm(f"Set default container to {val.upper()}?", default=True, use_color=self.use_color):
                    self.settings.default_container = val
                    self.settings_store.save(self.settings)
            elif choice == "anim":
                self.settings.animation_enabled = not self.settings.animation_enabled
                self.settings_store.save(self.settings)
                self._refresh_ui_flags()
            elif choice == "color":
                self.settings.color_enabled = not self.settings.color_enabled
                self.settings_store.save(self.settings)
                self._refresh_ui_flags()
            elif choice == "clear_history":
                if ask_confirm("Clear ALL saved download history? (Files stay on disk.)", default=False, use_color=self.use_color):
                    self.history_store.clear()
                    self.console.print("[chikoo.ok]History cleared.[/chikoo.ok]")
            elif choice == "reset":
                self.console.print(
                    Panel(
                        f"Default folder → {default_downloads_dir()}\n"
                        "Quality → 1080p   Container → MP4   Audio → 192 kbps\n"
                        "Animations → On   Colors → On",
                        title="Preview Settings Reset",
                        border_style="chikoo.warn",
                    )
                )
                if ask_confirm("Reset all settings to defaults?", default=False, use_color=self.use_color):
                    self.settings = self.settings_store.reset()
                    self._refresh_ui_flags()
                    self.console.print("[chikoo.ok]Settings reset.[/chikoo.ok]")


def main(argv: list[str] | None = None) -> int:
    """Console entry point for `chikoo` and `python -m chikoo`."""
    parser = build_parser()
    args = parser.parse_args(argv)
    if args.setup_path:
        scripts_dir = find_user_scripts_dir()
        if scripts_dir is None:
            print("Could not locate Python's Scripts directory.")
            return 1
        if is_dir_on_path(scripts_dir):
            print(f"'{scripts_dir}' is already on your PATH. You can run: chikoo")
            return 0
        print(f"Chikoo scripts folder: {scripts_dir}")
        try:
            answer = input("Add this folder to your Windows User PATH? [y/N]: ").strip().lower()
        except (EOFError, KeyboardInterrupt):
            print("\nCancelled.")
            return 1
        if answer not in {"y", "yes"}:
            print("Cancelled. You can always run: py -m chikoo")
            return 0
        ok, message = add_dir_to_windows_user_path(scripts_dir)
        print(message)
        return 0 if ok else 1

    app = ChikooApp(
        no_animation=args.no_animation,
        no_color=args.no_color,
        debug=args.debug,
    )
    try:
        return app.run()
    except KeyboardInterrupt:
        app.console.print("\n[chikoo.warn]Exited safely by user.[/chikoo.warn]")
        return 130
