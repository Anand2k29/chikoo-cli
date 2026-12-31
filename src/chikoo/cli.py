"""Fast-starting CLI entry point and modern rail workflow controller for Chikoo CLI."""

from __future__ import annotations

import argparse
from dataclasses import replace
from pathlib import Path
from typing import TYPE_CHECKING

from chikoo import APP_DISPLAY_NAME, CLI_COMMAND, TAGLINE, __version__

if TYPE_CHECKING:
    from rich.console import Console

    from chikoo.core.dependencies import DependencyReport
    from chikoo.core.downloader import DownloadResult
    from chikoo.core.metadata import MediaPreview
    from chikoo.core.options import DownloadOptions
    from chikoo.storage.history import DownloadJob
    from chikoo.storage.settings import Settings


def build_parser() -> argparse.ArgumentParser:
    """Create the top-level CLI argument parser (zero heavy imports)."""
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


def _build_main_menu_options():
    from chikoo.ui.prompts import MenuOption

    return [
        MenuOption(
            "1",
            "Download a video",
            "video",
            "sizes · clip trim · subtitles",
            preview_title="Download a video",
            preview_lines=(
                "Real estimated size per quality",
                "Trim exact clips (01:20 → 03:45)",
                "Subtitles (en / hi / auto)",
                "Visual folder picker + disk guard",
                "Clipboard link auto-detect",
            ),
            preview_hint="Express: Enter twice · Extras: press 2",
            group="Media",
            flow_steps=(
                ("1. Paste URL", "Auto clipboard"),
                ("2. Quality", "Size bars"),
                ("3. Extras", "Trim · Subs"),
                ("4. Save", "Folder+Guard"),
            ),
        ),
        MenuOption(
            "2",
            "Download a playlist",
            "playlist",
            "ranges · numbered · resume",
            preview_title="Download a playlist",
            preview_lines=(
                "Pick specific items (e.g. 1-5, 8)",
                "001 - Title.ext numbering",
                "Optional playlist subfolder",
                "Clip trim, subtitles & tags",
                "Archive-backed safe resume",
            ),
            preview_hint="Skips already completed videos automatically",
            group="Media",
            flow_steps=(
                ("1. Playlist", "Scan entries"),
                ("2. Range", "e.g. 1-5, 8"),
                ("3. Numbering", "001 - Title"),
                ("4. Resume", "Archive safe"),
            ),
        ),
        MenuOption(
            "3",
            "Extract audio (MP3)",
            "audio",
            "cover art · tags · bitrate",
            preview_title="Extract audio (MP3)",
            preview_lines=(
                "128 / 192 / 256 / 320 kbps MP3",
                "Cover art & ID3 metadata tags",
                "Single video or full playlist",
                "Trim audio clips by timestamp",
                "Option to merge playlist afterwards",
            ),
            preview_hint="FFmpeg is bundled automatically",
            group="Media",
            flow_steps=(
                ("1. Paste URL", "Video/List"),
                ("2. Bitrate", "128–320 kbps"),
                ("3. Cover+ID3", "Smart tags"),
                ("4. Export", "MP3 / Merge"),
            ),
        ),
        MenuOption(
            "4",
            "Batch download URLs",
            "batch",
            "paste or .txt · report",
            preview_title="Batch download URLs",
            preview_lines=(
                "Paste multiple links at once",
                "Load links from any .txt file",
                "Auto-validates & deduplicates",
                "Per-item outcome tracking",
                "Retry failed items from history",
            ),
            preview_hint="Comments starting with # are skipped",
            group="Media",
            flow_steps=(
                ("1. Import", "Paste / .txt"),
                ("2. Validate", "Auto dedupe"),
                ("3. Download", "Queued run"),
                ("4. Report", "Retry failed"),
            ),
        ),
        MenuOption(
            "5",
            "Resume & history",
            "history",
            "retry failed · inspect jobs",
            preview_title="Resume & history",
            preview_lines=(
                "Local versioned job history",
                "Resume interrupted downloads",
                "Retry failed items only",
                "Honest archive & folder checks",
                "Delete history safely (files stay)",
            ),
            preview_hint="100% local on your machine",
            group="Studio & Library",
            flow_steps=(
                ("1. Browse", "Past jobs"),
                ("2. Inspect", "Done / Fail"),
                ("3. Action", "Resume/Retry"),
            ),
        ),
        MenuOption(
            "6",
            "Merge & compress media",
            "merge",
            "MP3 merge · MP3/MP4 compress",
            preview_title="Merge & compress media",
            preview_lines=(
                "Merge any folder of MP3s in order",
                "Skip tracks & normalize volume",
                "Compress local MP3 (128/96/64k)",
                "Compress local MP4 (CRF 23/28/32)",
                "Honest before/after size savings",
            ),
            preview_hint="Originals kept safe by default",
            group="Studio & Library",
            flow_steps=(
                ("1. Pick Tool", "Merge/Shrink"),
                ("2. Select", "Files/Folder"),
                ("3. Preset", "Size / CRF"),
                ("4. Output", "Atomic save"),
            ),
        ),
        MenuOption(
            "7",
            "Settings & updates",
            "settings",
            "defaults · mascots · check",
            preview_title="Settings & updates",
            preview_lines=(
                "Default folder, quality & format",
                "Pick animated mascot (6 animals!)",
                "Animation & color toggles",
                "Dependency health check",
                "Manual PyPI update check",
            ),
            preview_hint="Zero silent network calls on launch",
            group="System",
            flow_steps=(
                ("1. Defaults", "Folder/Qual"),
                ("2. Mascots", "6 choices"),
                ("3. Health", "FFmpeg/EJS"),
                ("4. Updates", "Manual PyPI"),
            ),
        ),
        MenuOption(
            "i",
            "Info & credits",
            "info",
            "legal notice & credits",
            preview_title="Info & credits",
            preview_lines=(
                "Responsible use guidelines",
                "Local-first privacy statement",
                "Open-source library credits",
                "FFmpeg & JS runtime notes",
            ),
            preview_hint="Keeps your launch screen clutter-free",
            group="System",
            flow_steps=(
                ("Notice", "Fair use"),
                ("Privacy", "Local only"),
                ("Credits", "OSS libs"),
            ),
        ),
        MenuOption(
            "0",
            "Exit",
            "exit",
            "",
            preview_title="Exit Chikoo",
            preview_lines=(
                "Close Chikoo CLI cleanly.",
                "All settings, history, and partial",
                "downloads remain saved locally.",
            ),
            preview_hint="See you next time!",
            group="System",
            flow_steps=(),
        ),
    ]


class ChikooApp:
    """Interactive terminal workflow orchestrator with lazy dependency loading."""

    def __init__(
        self,
        *,
        settings_store=None,
        history_store=None,
        downloader=None,
        no_animation: bool = False,
        no_color: bool = False,
        debug: bool = False,
    ) -> None:
        from chikoo.platform.os_helpers import should_animate, should_use_color
        from chikoo.storage.history import HistoryStore
        from chikoo.storage.settings import SettingsStore
        from chikoo.ui.theme import create_console

        self.settings_store = settings_store or SettingsStore()
        self.history_store = history_store or HistoryStore()
        self._downloader = downloader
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
        self._deps: DependencyReport | None = None

    @property
    def downloader(self):
        if self._downloader is None:
            from chikoo.core.downloader import ChikooDownloader

            self._downloader = ChikooDownloader()
        return self._downloader

    def _ensure_deps(self, *, refresh: bool = False) -> DependencyReport:
        if self._deps is None or refresh:
            from chikoo.core.dependencies import check_dependencies

            self._deps = check_dependencies()
        return self._deps

    def _refresh_ui_flags(self) -> None:
        from chikoo.platform.os_helpers import should_animate, should_use_color
        from chikoo.ui.theme import create_console

        self.use_color = should_use_color(
            no_color_flag=self.no_color_flag,
            color_setting=self.settings.color_enabled,
        )
        self.animate = should_animate(
            no_animation_flag=self.no_animation_flag,
            animation_setting=self.settings.animation_enabled,
        )
        self.console = create_console(use_color=self.use_color)

    def _rail_done(self, text: str) -> None:
        from chikoo.platform.os_helpers import terminal_supports_unicode

        glyph = "◇" if terminal_supports_unicode() else "*"
        self.console.print(f"[chikoo.ok]{glyph}[/chikoo.ok]  [chikoo.muted]{text}[/chikoo.muted]")

    def _save_settings_safe(self) -> None:
        try:
            self.settings_store.save(self.settings)
        except OSError as exc:
            self.console.print(
                f"[chikoo.warn]Note: Could not persist settings ({exc.__class__.__name__}). "
                "Continuing with in-memory defaults.[/chikoo.warn]"
            )

    def _flow_quick_clear_history(self) -> None:
        """Delete one saved history entry or clear all history (files stay untouched)."""
        from chikoo.ui.menus import render_history_table
        from chikoo.ui.prompts import BACK, MenuOption, ask_confirm, select_numbered

        jobs = self.history_store.list_jobs()
        if not jobs:
            self.console.print("[chikoo.muted]Your download history is already empty.[/chikoo.muted]")
            return

        render_history_table(self.console, jobs)
        action = select_numbered(
            "Manage saved download history (downloaded files are NEVER deleted)",
            [
                MenuOption("1", "Delete one history entry", "one", "pick a specific job"),
                MenuOption("2", "Clear ALL saved history", "all", f"{len(jobs)} saved entries"),
                MenuOption("0", "Cancel", BACK, "keep everything"),
            ],
            use_color=self.use_color,
        )
        if action == BACK:
            return
        if action == "all":
            if ask_confirm(
                f"Clear all {len(jobs)} saved history entries? (Your downloaded files stay safe.)",
                default=False,
                use_color=self.use_color,
            ):
                self.history_store.clear()
                self.console.print("[chikoo.accent]Download history cleared.[/chikoo.accent]")
            else:
                self.console.print("[chikoo.muted]Cancelled — history kept.[/chikoo.muted]")
            return

        pick_opts = [
            MenuOption(str(idx), (job.title or job.job_type)[:40], job.job_id, f"{job.status} · {job.completed_count}/{job.total_count}")
            for idx, job in enumerate(jobs[:9], start=1)
        ]
        target_id = select_numbered("Which history entry should be deleted?", pick_opts, use_color=self.use_color)
        if target_id == BACK:
            return
        if ask_confirm("Delete this history entry? (Downloaded files stay safe.)", default=False, use_color=self.use_color):
            self.history_store.delete_job(target_id)
            self.console.print("[chikoo.accent]History entry removed.[/chikoo.accent]")

    def _prompt_update_if_available(self, update_result) -> bool:
        """Show a clear amber update panel and upgrade on Enter/Y consent.

        Returns True if an upgrade succeeded and the CLI should exit so the user
        can immediately relaunch the new version.
        """
        from rich.panel import Panel

        from chikoo.core.updates import (
            build_upgrade_command,
            format_upgrade_command,
            run_self_upgrade,
        )
        from chikoo.ui.prompts import ask_confirm

        cmd = build_upgrade_command()
        self.console.print(
            Panel(
                f"[chikoo.title]Chikoo v{update_result.latest_version}[/chikoo.title] is available "
                f"(you're on v{update_result.current_version}).\n"
                f"[chikoo.muted]Command:[/chikoo.muted] [chikoo.accent]{format_upgrade_command(cmd)}[/chikoo.accent]",
                title="Update Available",
                border_style="chikoo.warn",
                padding=(0, 2),
            )
        )
        if not ask_confirm(
            "Update now? (Press Enter to install, or N to skip)",
            default=True,
            use_color=self.use_color,
        ):
            self.console.print("[chikoo.muted]Skipped update — continuing with current version.[/chikoo.muted]")
            return False

        self.console.print("[chikoo.accent]Updating chikoo-cli…[/chikoo.accent]")
        ok, message = run_self_upgrade(cmd=cmd)
        if ok:
            self.console.print(f"[chikoo.title]{message}[/chikoo.title]")
            return True
        self.console.print(f"[chikoo.error]{message}[/chikoo.error]")
        return False

    def run(self) -> int:
        """Show clean Option B+C entrance (no technical banner clutter) and run main loop."""
        from chikoo.core.errors import ChikooError, friendly_error_message
        from chikoo.core.updates import BackgroundUpdateChecker
        from chikoo.platform.os_helpers import is_interactive_terminal
        from chikoo.ui.prompts import BACK, select_menu_with_preview
        from chikoo.ui.splash import LAUNCH_TIPS, show_splash

        interactive = is_interactive_terminal()
        update_checker = BackgroundUpdateChecker() if interactive else None
        if update_checker is not None:
            update_checker.start()
        update_prompted = False

        show_splash(self.console, animate=self.animate, use_color=self.use_color, show_tip=not interactive)
        menu_options = _build_main_menu_options()

        while True:
            if update_checker is not None and not update_prompted:
                upd = update_checker.poll(wait_seconds=0.15)
                if upd is not None:
                    update_prompted = True
                    if upd.status == "update_available" and self._prompt_update_if_available(upd):
                        return 0

            choice = select_menu_with_preview(
                "What would you like to do?",
                menu_options,
                use_color=self.use_color,
                animate=self.animate,
                tips=LAUNCH_TIPS if interactive else (),
                extra_keys={"c": "clear_history"},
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
                elif choice == "clear_history":
                    self._flow_quick_clear_history()
                elif choice == "merge":
                    self._flow_studio_hub()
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

    def _flow_info(self) -> None:
        from rich.panel import Panel

        self.console.print(
            Panel(
                f"[chikoo.title]{APP_DISPLAY_NAME} v{__version__}[/chikoo.title]\n"
                f"{TAGLINE}\n\n"
                "[chikoo.title]Responsible use[/chikoo.title]\n"
                "Only download media you own, are authorized to download, or where the "
                "source permits it. Chikoo does not bypass DRM, paywalls, or access controls, "
                "and never automatically reads browser cookies or credentials.\n\n"
                "[chikoo.title]Privacy[/chikoo.title]\n"
                "Settings, download history, and resume archives stay locally on your device. "
                "Update checks only run when you explicitly select them in Menu 7.\n\n"
                "[chikoo.title]Credits[/chikoo.title]\n"
                "Built with yt-dlp, imageio-ffmpeg (bundled FFmpeg), mutagen, Rich, "
                "Questionary, and Platformdirs.",
                title="Info, Legal & Credits",
                border_style="chikoo.border",
                padding=(1, 2),
            )
        )

    def _ask_url_with_clipboard(self, prompt_label: str) -> str | None:
        from chikoo.core.errors import ValidationError
        from chikoo.core.options import validate_url
        from chikoo.platform.os_helpers import read_clipboard_text
        from chikoo.ui.prompts import ask_confirm, ask_text

        copied = read_clipboard_text()
        if copied:
            try:
                valid_copied = validate_url(copied)
            except ValidationError:
                valid_copied = ""
            if valid_copied and ask_confirm(
                f"Use copied link? ({valid_copied[:68]}{'…' if len(valid_copied) > 68 else ''})",
                default=True,
                use_color=self.use_color,
            ):
                self._rail_done(f"Link: {valid_copied}")
                return valid_copied

        raw = ask_text(prompt_label, use_color=self.use_color)
        if not raw:
            return None
        url = validate_url(raw)
        self._rail_done(f"Link: {url}")
        return url

    def _ask_destination(self) -> Path | None:
        from chikoo.platform.os_helpers import pick_directory, validate_output_dir
        from chikoo.ui.prompts import BACK, MenuOption, ask_text, select_numbered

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
        from chikoo.core.metadata import format_file_size
        from chikoo.ui.prompts import BACK, select_quality_animated

        base_options = [
            ("1", "480p", "480p", "small file"),
            ("2", "720p", "720p", "balanced HD"),
            ("3", "1080p", "1080p", "Full HD"),
            ("4", "1440p", "1440p", "2K if available"),
            ("5", "2160p", "2160p", "4K if available"),
            ("6", "Best available", "best", "source maximum"),
        ]
        sizes = [preview.estimated_size_for(v) if preview else None for _, _, v, _ in base_options]
        max_sz = max((s for s in sizes if s), default=0)
        rows = [
            (key, label, value, format_file_size(est_bytes), est_bytes, desc)
            for (key, label, value, desc), est_bytes in zip(base_options, sizes, strict=True)
        ]

        choice = select_quality_animated(
            f"Choose video quality (default: {self.settings.default_quality})",
            rows,
            max_size=max_sz,
            use_color=self.use_color,
            animate=self.animate,
        )
        return None if choice == BACK else choice

    def _ask_container(self) -> str | None:
        from chikoo.ui.prompts import BACK, MenuOption, select_numbered

        choice = select_numbered(
            "Choose output container",
            [
                MenuOption("1", "MP4", "mp4", "best device compatibility"),
                MenuOption("2", "MKV", "mkv", "flexible stream merging"),
                MenuOption("3", "WebM", "webm", "native web format"),
                MenuOption("4", "Auto / Best", "best", "pick automatically"),
            ],
            use_color=self.use_color,
        )
        return None if choice == BACK else choice

    def _ask_numbering_and_template(self, *, is_playlist: bool) -> tuple[str, str] | None:
        from chikoo.core.errors import ValidationError
        from chikoo.core.options import validate_filename_template
        from chikoo.ui.prompts import BACK, MenuOption, ask_text, select_numbered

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
        from chikoo.core.errors import ChikooError
        from chikoo.core.metadata import fetch_preview, format_duration
        from chikoo.ui.menus import render_preview_panel

        deps = self._ensure_deps()
        if not deps.all_required_ok:
            self.console.print(
                "[chikoo.error]yt-dlp is missing. Install it with: python -m pip install yt-dlp[default][/chikoo.error]"
            )
            return None

        try:
            if self.animate:
                with self.console.status("[chikoo.accent]Fetching preview & real file sizes…[/chikoo.accent]", spinner="dots"):
                    preview = fetch_preview(url, expect_playlist=expect_playlist, debug=self.debug)
            else:
                self.console.print("[chikoo.muted]Fetching metadata preview...[/chikoo.muted]")
                preview = fetch_preview(url, expect_playlist=expect_playlist, debug=self.debug)
        except ChikooError as exc:
            self.console.print(f"[chikoo.error]{exc}[/chikoo.error]")
            return None

        render_preview_panel(self.console, preview)
        summary = (
            f"Playlist: {preview.title} ({preview.item_count} items)"
            if preview.is_playlist
            else f"Found: {preview.title} · {format_duration(preview.duration_seconds)} · {preview.site}"
        )
        self._rail_done(summary)
        return preview

    def _customize_extras(self, options: DownloadOptions) -> DownloadOptions:
        """Progressive disclosure checkbox drawer for optional Wave 1 power features."""
        from chikoo.core.errors import ValidationError
        from chikoo.core.options import (
            validate_clip_range,
            validate_playlist_items,
            validate_subtitle_lang,
        )
        from chikoo.ui.prompts import BACK, MenuOption, ask_multi_select, ask_text, select_numbered

        items = [
            MenuOption("1", "Trim clip (start → end)", "trim", "cuts exact timestamps; slower encode"),
        ]
        if options.is_playlist:
            items.append(MenuOption("2", "Select playlist items", "range", "e.g. 1-5, 8"))
        if not options.audio_only:
            items.append(MenuOption("3", "Download subtitles", "subs", "en / hi / auto"))
        items.append(MenuOption("4", "Embed cover art & metadata tags", "tags", "best on MP3; best-effort on video"))

        prechecked: set[str] = set()
        if options.clip_start and options.clip_end:
            prechecked.add("trim")
        if options.playlist_items:
            prechecked.add("range")
        if options.subtitle_lang:
            prechecked.add("subs")
        if options.embed_thumbnail or options.embed_metadata:
            prechecked.add("tags")

        selected = ask_multi_select(
            "Optional extras (space toggle · enter apply)",
            items,
            checked_values=prechecked,
            use_color=self.use_color,
        )
        if selected is None:
            return options

        sel_set = set(selected)
        clip_start, clip_end = "", ""
        if "trim" in sel_set:
            if not options.ffmpeg_available:
                self.console.print(
                    "[chikoo.warn]Trimming requires FFmpeg. Open Menu 7 (Settings & updates) to check FFmpeg status.[/chikoo.warn]"
                )
            else:
                s_raw = ask_text("Clip start time (MM:SS or HH:MM:SS)", default=options.clip_start or "00:00", use_color=self.use_color)
                e_raw = ask_text("Clip end time (MM:SS or HH:MM:SS)", default=options.clip_end or "01:00", use_color=self.use_color)
                if s_raw and e_raw:
                    try:
                        validate_clip_range(s_raw, e_raw)
                        clip_start, clip_end = s_raw.strip(), e_raw.strip()
                    except ValidationError as exc:
                        self.console.print(f"[chikoo.error]{exc} — trim was skipped.[/chikoo.error]")

        playlist_items = ""
        if "range" in sel_set:
            r_raw = ask_text("Playlist items (e.g. 1-5, 8)", default=options.playlist_items, use_color=self.use_color)
            if r_raw:
                try:
                    playlist_items = validate_playlist_items(r_raw)
                except ValidationError as exc:
                    self.console.print(f"[chikoo.error]{exc}[/chikoo.error]")

        subtitle_lang = ""
        if "subs" in sel_set:
            sub_choice = select_numbered(
                "Choose subtitle language",
                [
                    MenuOption("1", "English (en)", "en"),
                    MenuOption("2", "Hindi (hi)", "hi"),
                    MenuOption("3", "Auto-generated English", "auto"),
                    MenuOption("4", "Custom language code", "custom", "e.g. es, fr, de"),
                ],
                use_color=self.use_color,
            )
            if sub_choice == "custom":
                c_raw = ask_text("Enter language code", default="en", use_color=self.use_color)
                if c_raw:
                    try:
                        subtitle_lang = validate_subtitle_lang(c_raw)
                    except ValidationError as exc:
                        self.console.print(f"[chikoo.error]{exc}[/chikoo.error]")
            elif sub_choice != BACK:
                subtitle_lang = sub_choice

        embed_tags = "tags" in sel_set
        return replace(
            options,
            clip_start=clip_start,
            clip_end=clip_end,
            playlist_items=playlist_items,
            subtitle_lang=subtitle_lang,
            embed_metadata=embed_tags,
            embed_thumbnail=embed_tags,
        )

    def _review_action_hub(
        self,
        *,
        label: str,
        url_or_count: str,
        options: DownloadOptions,
        estimated_bytes: int | None = None,
    ) -> DownloadOptions | None:
        """Compact Action Hub: Enter starts immediately, `2` opens optional Extras."""
        from chikoo.core.audio_merge import check_free_disk_space
        from chikoo.core.metadata import format_file_size
        from chikoo.ui.menus import render_job_confirmation
        from chikoo.ui.prompts import BACK, MenuOption, select_numbered

        current = options
        while True:
            enough_space, free_bytes = check_free_disk_space(current.output_dir, estimated_bytes)
            render_job_confirmation(
                self.console,
                label=label,
                url_or_count=url_or_count,
                options=current,
                estimated_bytes=estimated_bytes,
                free_bytes=free_bytes,
            )
            if not enough_space and free_bytes is not None:
                self.console.print(
                    f"[chikoo.warn]Low disk space: {format_file_size(free_bytes)} free, "
                    f"estimated size is {format_file_size(estimated_bytes)}.[/chikoo.warn]"
                )

            extras_hint = "clip trim, subtitles, cover art & tags"
            if current.is_playlist:
                extras_hint = "playlist range, clip trim, subs & tags"
            action = select_numbered(
                "Ready to go",
                [
                    MenuOption("1", "Start download now", "start", "Enter"),
                    MenuOption("2", "Customize extras…", "extras", extras_hint),
                    MenuOption("3", "Change folder", "folder", str(current.output_dir)),
                    MenuOption("0", "Back", BACK),
                ],
                use_color=self.use_color,
            )
            if action == BACK:
                return None
            if action == "start":
                return current
            if action == "extras":
                current = self._customize_extras(current)
            elif action == "folder":
                new_dest = self._ask_destination()
                if new_dest is not None:
                    current = replace(current, output_dir=new_dest)

    def _execute_job(
        self,
        *,
        job: DownloadJob,
        urls: list[str],
        options: DownloadOptions,
    ) -> DownloadResult:
        from chikoo.core.downloader import CancelToken, DownloadResult
        from chikoo.platform.os_helpers import ensure_directory
        from chikoo.ui.progress import DownloadProgressRenderer

        ensure_directory(options.output_dir)
        job.status = "running"
        self.history_store.save_job(job)

        cancel_token = CancelToken()
        with DownloadProgressRenderer(
            self.console,
            animate=self.animate,
            total_items=len(urls) if len(urls) > 1 else max(1, job.total_count),
            mascot_key=self.settings.mascot,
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
        from rich.panel import Panel

        from chikoo.platform.os_helpers import open_directory, terminal_supports_unicode
        from chikoo.ui.prompts import ask_confirm

        check = "✔" if terminal_supports_unicode() else "OK"
        if result.status == "completed":
            self.console.print(
                f"[chikoo.ok]{check}  Saved {result.completed_count} item(s)  →  {output_dir}[/chikoo.ok]"
            )
        elif result.status == "cancelled":
            self.console.print(
                Panel(
                    "[chikoo.warn]Download paused/cancelled safely.[/chikoo.warn]\n"
                    "Partial files are kept for resuming.\n"
                    f"To resume later: open main menu → 5 (Resume & history) → job {job_id}.",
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
        from chikoo.core.jobs import create_job
        from chikoo.core.options import DownloadOptions

        url = self._ask_url_with_clipboard("Paste video URL")
        if not url:
            return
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

        deps = self._ensure_deps()
        numbering_style, tpl = naming
        options = DownloadOptions(
            output_dir=dest,
            quality=quality,
            container=container,
            numbering_style=numbering_style,
            filename_template=tpl,
            is_playlist=False,
            skip_existing=self.settings.skip_existing,
            ffmpeg_available=deps.ffmpeg_available,
            ffmpeg_location=deps.ffmpeg_location,
            debug=self.debug,
        )
        confirmed = self._review_action_hub(
            label="Single video",
            url_or_count=preview.title,
            options=options,
            estimated_bytes=preview.estimated_size_for(quality),
        )
        if confirmed is None:
            return

        job = create_job(
            job_type="video",
            source_url=url,
            title=preview.title,
            output_dir=confirmed.output_dir,
            quality=confirmed.quality,
            container=confirmed.container,
            audio_bitrate=self.settings.default_audio_bitrate,
            numbering_style=confirmed.numbering_style,
            filename_template=confirmed.filename_template,
            playlist_subfolder=False,
            skip_existing=self.settings.skip_existing,
            history_store=self.history_store,
        )
        confirmed = replace(confirmed, archive_path=Path(job.archive_path))
        self._execute_job(job=job, urls=[url], options=confirmed)

    def _flow_playlist(self) -> None:
        from chikoo.core.jobs import create_job
        from chikoo.core.options import DownloadOptions
        from chikoo.ui.prompts import ask_confirm

        url = self._ask_url_with_clipboard("Paste playlist URL")
        if not url:
            return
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

        deps = self._ensure_deps()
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
            ffmpeg_available=deps.ffmpeg_available,
            ffmpeg_location=deps.ffmpeg_location,
            debug=self.debug,
        )
        confirmed = self._review_action_hub(
            label="Playlist download",
            url_or_count=f"{preview.title} ({preview.item_count} items)",
            options=options,
        )
        if confirmed is None:
            return

        entries = list(preview.entries) if preview.entries else None
        job = create_job(
            job_type="playlist",
            source_url=url,
            title=preview.title,
            output_dir=confirmed.output_dir,
            quality=confirmed.quality,
            container=confirmed.container,
            audio_bitrate=self.settings.default_audio_bitrate,
            numbering_style=confirmed.numbering_style,
            filename_template=confirmed.filename_template,
            playlist_subfolder=confirmed.playlist_subfolder,
            skip_existing=self.settings.skip_existing,
            history_store=self.history_store,
            entries=entries,
        )
        confirmed = replace(confirmed, archive_path=Path(job.archive_path))
        self._execute_job(job=job, urls=[url], options=confirmed)

    def _flow_audio(self) -> None:
        from rich.panel import Panel

        from chikoo.core.dependencies import ffmpeg_install_hint
        from chikoo.core.jobs import create_job
        from chikoo.core.options import DownloadOptions
        from chikoo.ui.prompts import BACK, MenuOption, ask_confirm, select_numbered

        deps = self._ensure_deps(refresh=True)
        if not deps.ffmpeg_available:
            ffmpeg_status = deps.get_status("FFmpeg")
            hint = ffmpeg_status.install_hint if ffmpeg_status else ffmpeg_install_hint()
            self.console.print(
                Panel(
                    "[chikoo.warn]FFmpeg is required for MP3 audio conversion.[/chikoo.warn]\n"
                    "Open Settings & updates (option 7) or install manually:\n"
                    f"  {hint}",
                    title="FFmpeg Not Detected",
                    border_style="chikoo.warn",
                )
            )
            return

        url = self._ask_url_with_clipboard("Paste video or playlist URL for MP3 extraction")
        if not url:
            return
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
            ffmpeg_location=deps.ffmpeg_location,
            debug=self.debug,
        )
        confirmed = self._review_action_hub(
            label="Extract Audio (MP3)",
            url_or_count=url,
            options=options,
        )
        if confirmed is None:
            return

        job = create_job(
            job_type="audio",
            source_url=url,
            title=f"Audio MP3 ({bitrate} kbps)",
            output_dir=confirmed.output_dir,
            quality="best",
            container="best",
            audio_bitrate=bitrate,
            numbering_style=confirmed.numbering_style,
            filename_template=self.settings.filename_template,
            playlist_subfolder=confirmed.playlist_subfolder,
            skip_existing=self.settings.skip_existing,
            history_store=self.history_store,
        )
        confirmed = replace(confirmed, archive_path=Path(job.archive_path))
        result = self._execute_job(job=job, urls=[url], options=confirmed)

        if is_pl and result.status == "completed":
            merge_folder = self._find_downloaded_mp3_folder(confirmed.output_dir)
            if merge_folder is not None and ask_confirm(
                "Merge these downloaded MP3 tracks into a single file?",
                default=False,
                use_color=self.use_color,
            ):
                self._flow_merge_mp3(preset_folder=merge_folder)

    def _find_downloaded_mp3_folder(self, base_dir: Path) -> Path | None:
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
                candidate_dirs.append((max(p.stat().st_mtime for p in mp3s), sub))
        if not candidate_dirs:
            return None
        candidate_dirs.sort(key=lambda pair: pair[0], reverse=True)
        return candidate_dirs[0][1]

    def _ask_merge_folder(self) -> Path | None:
        from chikoo.platform.os_helpers import pick_directory, validate_output_dir
        from chikoo.ui.prompts import BACK, MenuOption, ask_text, select_numbered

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

    def _flow_studio_hub(self) -> None:
        from chikoo.ui.prompts import BACK, MenuOption, select_numbered

        choice = select_numbered(
            "Merge & compress media",
            [
                MenuOption("1", "Merge MP3s into one file", "merge", "combine, skip tracks, gap, normalize"),
                MenuOption("2", "Compress a local MP3 file", "compress_mp3", "128k / 96k / 64k mono"),
                MenuOption("3", "Compress a local MP4 video", "compress_mp4", "H.264 CRF 23 / 28 / 32"),
                MenuOption("0", "Back", BACK),
            ],
            use_color=self.use_color,
        )
        if choice == "merge":
            self._flow_merge_mp3()
        elif choice == "compress_mp3":
            self._flow_compress_local("mp3")
        elif choice == "compress_mp4":
            self._flow_compress_local("mp4")

    def _ask_local_media_file(self, media_kind: str) -> Path | None:
        from chikoo.platform.os_helpers import pick_file
        from chikoo.ui.prompts import BACK, MenuOption, ask_text, select_numbered

        label = "MP3 audio" if media_kind == "mp3" else "MP4 video"
        filetypes = (
            [("MP3 audio files", "*.mp3"), ("All files", "*.*")]
            if media_kind == "mp3"
            else [("Video files", "*.mp4 *.mkv *.webm *.mov"), ("All files", "*.*")]
        )
        default_dir = Path(self.settings.default_output_dir)
        choice = select_numbered(
            f"Choose local {label} file",
            [
                MenuOption("1", "Browse file (open window)", "browse", "pick visually"),
                MenuOption("2", "Enter file path", "manual"),
                MenuOption("0", "Back", BACK),
            ],
            use_color=self.use_color,
        )
        if choice == BACK:
            return None
        if choice == "browse":
            self.console.print("[chikoo.muted]Opening file selector window...[/chikoo.muted]")
            picked, available = pick_file(default_dir, title=f"Select {label} file to compress", filetypes=filetypes)
            if picked is not None:
                return picked
            if not available:
                self.console.print(
                    "[chikoo.warn]File picker window is unavailable in this environment. "
                    "Please enter the file path manually.[/chikoo.warn]"
                )
            else:
                self.console.print("[chikoo.muted]No file selected.[/chikoo.muted]")
            return None
        raw = ask_text(f"Enter path to {label} file", use_color=self.use_color)
        if not raw:
            return None
        return Path(raw.strip().strip('"')).expanduser().resolve(strict=False)

    def _flow_compress_local(self, media_kind: str) -> None:
        from rich.markup import escape as markup_escape
        from rich.panel import Panel

        from chikoo.core.audio_merge import check_free_disk_space, format_timestamp
        from chikoo.core.dependencies import ffmpeg_install_hint
        from chikoo.core.downloader import CancelToken
        from chikoo.core.errors import ValidationError
        from chikoo.core.media_compress import (
            MP3_COMPRESS_PRESETS,
            MP4_COMPRESS_PRESETS,
            build_mp3_compress_cmd,
            build_mp4_compress_cmd,
            compress_media_file,
            default_compressed_output_path,
            estimate_mp3_compressed_bytes,
            get_mp3_preset,
            get_mp4_preset,
            inspect_local_media,
        )
        from chikoo.core.metadata import format_file_size
        from chikoo.platform.os_helpers import open_directory, sanitize_filename
        from chikoo.ui.progress import DownloadProgressRenderer
        from chikoo.ui.prompts import BACK, MenuOption, ask_confirm, ask_text, select_numbered

        deps = self._ensure_deps(refresh=True)
        if not deps.ffmpeg_available or not deps.ffmpeg_location:
            ffmpeg_status = deps.get_status("FFmpeg")
            hint = ffmpeg_status.install_hint if ffmpeg_status else ffmpeg_install_hint()
            self.console.print(
                Panel(
                    "[chikoo.warn]FFmpeg is required to compress local media files.[/chikoo.warn]\n"
                    "Open Settings & updates (option 7) or install manually:\n"
                    f"  {hint}",
                    title="FFmpeg Not Detected",
                    border_style="chikoo.warn",
                )
            )
            return

        source_path = self._ask_local_media_file(media_kind)
        if source_path is None:
            return

        try:
            if self.animate:
                with self.console.status("[chikoo.accent]Inspecting media file…[/chikoo.accent]", spinner="dots"):
                    info = inspect_local_media(source_path, ffmpeg_path=deps.ffmpeg_location)
            else:
                info = inspect_local_media(source_path, ffmpeg_path=deps.ffmpeg_location)
        except ValidationError as exc:
            self.console.print(f"[chikoo.error]{exc}[/chikoo.error]")
            return

        dur_text = format_timestamp(info.duration_seconds) if info.duration_seconds is not None else "Unknown"
        size_text = format_file_size(info.size_bytes).lstrip("~") or "—"
        details = f"Duration: {dur_text}   •   Current size: {size_text}"
        if media_kind == "mp3" and info.bitrate_kbps:
            details += f"   •   Bitrate: {info.bitrate_kbps} kbps"
        elif media_kind == "mp4" and info.width and info.height:
            details += f"   •   Resolution: {info.resolution_label}"
        self.console.print(
            Panel(
                f"[chikoo.title]File:[/chikoo.title] {markup_escape(info.path.name)}\n{details}",
                title=f"Local {media_kind.upper()} Preview",
                border_style="chikoo.border",
                padding=(0, 2),
            )
        )

        est_bytes: int | None = None
        if media_kind == "mp3":
            preset_opts = []
            for idx, p in enumerate(MP3_COMPRESS_PRESETS, start=1):
                est = estimate_mp3_compressed_bytes(info, p)
                est_lbl = format_file_size(est)
                desc = f"{p.description}, {est_lbl}" if est_lbl else p.description
                preset_opts.append(MenuOption(str(idx), p.label, p.key, desc))
            picked = select_numbered("Choose MP3 compression preset", preset_opts, use_color=self.use_color)
            if picked == BACK:
                return
            mp3_preset = get_mp3_preset(picked)
            est_bytes = estimate_mp3_compressed_bytes(info, mp3_preset)
            preset_label = mp3_preset.label
            preset_key = mp3_preset.key
        else:
            preset_opts = [
                MenuOption(str(idx), p.label, p.key, p.description)
                for idx, p in enumerate(MP4_COMPRESS_PRESETS, start=1)
            ]
            picked = select_numbered("Choose MP4 compression preset (CRF size varies by content)", preset_opts, use_color=self.use_color)
            if picked == BACK:
                return
            mp4_preset = get_mp4_preset(picked)
            preset_label = mp4_preset.label
            preset_key = mp4_preset.key

        default_out = default_compressed_output_path(info.path, suffix_tag=preset_key)
        self.console.print(
            "\n[chikoo.muted]  Type a custom name below, or press [chikoo.key]Enter[/chikoo.key] to keep the default.[/chikoo.muted]"
        )
        raw_out = ask_text(
            "Output filename (Enter = keep, Esc = cancel)",
            default=default_out.name,
            use_color=self.use_color,
        )
        if raw_out is None:
            return
        ext = ".mp3" if media_kind == "mp3" else ".mp4"
        stem = raw_out.strip()[:-len(ext)] if raw_out.strip().lower().endswith(ext) else raw_out.strip()
        final_name = f"{sanitize_filename(stem or default_out.stem, max_length=100, fallback='compressed')}{ext}"
        output_path = info.path.parent / final_name

        overwrite = False
        if output_path.resolve(strict=False) == info.path.resolve(strict=False):
            self.console.print("[chikoo.error]Output filename must differ from the original file.[/chikoo.error]")
            return
        if output_path.exists():
            self.console.print(
                f"\n[chikoo.warn]  '{markup_escape(final_name)}' already exists in this folder.[/chikoo.warn]"
            )
            overwrite = ask_confirm("Overwrite existing file?", default=False, use_color=self.use_color)
            if not overwrite:
                self.console.print("[chikoo.muted]Compression cancelled — existing file kept intact.[/chikoo.muted]")
                return

        enough_space, free_bytes = check_free_disk_space(output_path.parent, est_bytes or info.size_bytes)
        if not enough_space and free_bytes is not None:
            self.console.print(
                f"[chikoo.warn]Low disk space warning: {format_file_size(free_bytes)} free.[/chikoo.warn]"
            )

        est_line = format_file_size(est_bytes) if est_bytes else "varies by video complexity (CRF)"
        self.console.print(
            Panel(
                f"[chikoo.title]Input:[/chikoo.title]     {markup_escape(info.path.name)} ({size_text})\n"
                f"[chikoo.title]Preset:[/chikoo.title]    {markup_escape(preset_label)}\n"
                f"[chikoo.title]Est. size:[/chikoo.title] {est_line}\n"
                f"[chikoo.title]Output:[/chikoo.title]    {markup_escape(str(output_path))}\n"
                "[chikoo.title]Original:[/chikoo.title]  Kept safe (never modified or deleted)",
                title="Confirm Compression Plan",
                border_style="chikoo.warn",
                padding=(0, 2),
            )
        )
        if not ask_confirm("Start compression?", default=True, use_color=self.use_color):
            self.console.print("[chikoo.muted]Compression cancelled.[/chikoo.muted]")
            return

        if media_kind == "mp3":
            cmd = build_mp3_compress_cmd(
                ffmpeg_path=deps.ffmpeg_location,
                input_path=info.path,
                temp_output_path=output_path,
                preset=get_mp3_preset(preset_key),
            )
        else:
            cmd = build_mp4_compress_cmd(
                ffmpeg_path=deps.ffmpeg_location,
                input_path=info.path,
                temp_output_path=output_path,
                preset=get_mp4_preset(preset_key),
            )

        cancel_token = CancelToken()
        with DownloadProgressRenderer(
            self.console,
            animate=self.animate,
            total_items=1,
            mascot_key=self.settings.mascot,
        ) as renderer:
            try:
                result = compress_media_file(
                    info=info,
                    output_path=output_path,
                    ffmpeg_path=deps.ffmpeg_location,
                    cmd=cmd,
                    overwrite_existing=overwrite,
                    on_progress=renderer.update,
                    cancel_token=cancel_token,
                )
            except KeyboardInterrupt:
                cancel_token.cancel()
                result = None

        if result is None or result.status == "cancelled":
            self.console.print(
                Panel(
                    "[chikoo.warn]Compression cancelled safely.[/chikoo.warn]\n"
                    "Temporary file removed; original file is untouched.",
                    border_style="chikoo.warn",
                )
            )
            return
        if result.status != "completed" or result.output_path is None:
            self.console.print(Panel(f"[chikoo.error]Compression failed.[/chikoo.error]\n{result.error}", border_style="chikoo.error"))
            return

        new_size_text = format_file_size(result.output_bytes).lstrip("~") or "—"
        saved = result.saved_percent
        if saved is not None and saved >= 0:
            diff_text = f"Saved {saved:.1f}%"
        elif saved is not None:
            diff_text = f"Size changed by {abs(saved):.1f}% (already well-compressed)"
        else:
            diff_text = ""

        self.console.print(
            Panel(
                f"[chikoo.ok]Compression complete![/chikoo.ok]\n"
                f"Before: {size_text}   →   After: {new_size_text}"
                + (f"   •   {diff_text}" if diff_text else "")
                + f"\nSaved to: {result.output_path}",
                border_style="chikoo.ok",
            )
        )
        if (
            output_path.parent.exists()
            and ask_confirm("Open destination folder?", default=False, use_color=self.use_color)
            and not open_directory(output_path.parent)
        ):
            self.console.print("[chikoo.muted]Could not open folder automatically.[/chikoo.muted]")

    def _flow_merge_mp3(self, *, preset_folder: Path | None = None) -> None:
        from rich.markup import escape as markup_escape
        from rich.panel import Panel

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
        from chikoo.core.dependencies import ffmpeg_install_hint
        from chikoo.core.downloader import CancelToken
        from chikoo.core.errors import ValidationError
        from chikoo.core.metadata import format_file_size
        from chikoo.platform.os_helpers import open_directory
        from chikoo.ui.menus import render_merge_confirmation, render_merge_preview_table
        from chikoo.ui.progress import DownloadProgressRenderer
        from chikoo.ui.prompts import (
            BACK,
            MenuOption,
            ask_confirm,
            ask_multi_select,
            ask_text,
            select_numbered,
        )

        deps = self._ensure_deps(refresh=True)
        if not deps.ffmpeg_available or not deps.ffmpeg_location:
            ffmpeg_status = deps.get_status("FFmpeg")
            hint = ffmpeg_status.install_hint if ffmpeg_status else ffmpeg_install_hint()
            self.console.print(
                Panel(
                    "[chikoo.warn]FFmpeg is required to merge MP3 files.[/chikoo.warn]\n"
                    "Open Settings & updates (option 7) or install manually:\n"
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

        if self.animate:
            with self.console.status("[chikoo.accent]Scanning MP3 tracks…[/chikoo.accent]", spinner="dots"):
                tracks = scan_mp3_folder(folder, ffmpeg_path=deps.ffmpeg_location)
        else:
            tracks = scan_mp3_folder(folder, ffmpeg_path=deps.ffmpeg_location)

        if len(tracks) < 2:
            self.console.print(
                f"[chikoo.warn]Found {len(tracks)} MP3 file(s) in '{folder}'. Need at least 2 MP3 files to merge.[/chikoo.warn]"
            )
            return

        readable = [t for t in tracks if not t.unreadable]
        if len(readable) < len(tracks):
            self.console.print(f"[chikoo.warn]Skipping {len(tracks) - len(readable)} unreadable/empty MP3 file(s).[/chikoo.warn]")
            tracks = readable
        if len(tracks) < 2:
            self.console.print("[chikoo.error]Not enough readable MP3 files left to merge.[/chikoo.error]")
            return

        render_merge_preview_table(self.console, tracks)

        order_choice = select_numbered(
            "How should tracks be ordered?",
            [
                MenuOption("1", "Natural number order", "natural", "001, 2, 10 — recommended"),
                MenuOption("2", "Pick / skip tracks interactively", "pick", "spacebar toggle"),
                MenuOption("3", "Alphabetical (A → Z)", "alpha"),
                MenuOption("4", "Date modified (oldest first)", "oldest"),
                MenuOption("5", "Date modified (newest first)", "newest"),
                MenuOption("6", "Reverse current order", "reverse"),
                MenuOption("7", "Custom order / range", "custom", "e.g. 3,1,2,4-10"),
            ],
            use_color=self.use_color,
        )
        if order_choice == BACK:
            return

        order_labels = {
            "natural": "natural number order",
            "pick": "interactive selection",
            "alpha": "alphabetical order",
            "oldest": "oldest modified first",
            "newest": "newest modified first",
            "reverse": "reversed order",
            "custom": "custom order",
        }
        if order_choice == "pick":
            track_choices = [
                MenuOption(
                    str(i),
                    t.display_name,
                    str(i - 1),
                    f"{format_timestamp(t.duration_seconds) if t.duration_seconds is not None else '—'} · {t.bitrate_kbps or '—'}k",
                )
                for i, t in enumerate(tracks, start=1)
            ]
            chosen = ask_multi_select(
                "Select tracks to include (space toggles off/on)",
                track_choices,
                checked_values={str(i) for i in range(len(tracks))},
                use_color=self.use_color,
            )
            if chosen is None:
                return
            tracks = [tracks[int(i)] for i in chosen]
            if len(tracks) < 2:
                self.console.print("[chikoo.error]Select at least 2 tracks to merge.[/chikoo.error]")
                return
        elif order_choice == "custom":
            raw_order = ask_text(
                f"Enter track numbers in desired order (1-{len(tracks)}, e.g. 3,1,2,4-{len(tracks)})",
                use_color=self.use_color,
            )
            if not raw_order:
                return
            try:
                tracks = [tracks[i] for i in parse_custom_order(raw_order, len(tracks))]
            except ValidationError as exc:
                self.console.print(f"[chikoo.error]{exc}[/chikoo.error]")
                return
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

        normalize_volume = ask_confirm(
            "Normalize volume across tracks (loudnorm · ~2× slower encode)?",
            default=False,
            use_color=self.use_color,
        )

        copy_ok, copy_note = can_stream_copy(
            tracks,
            gap_seconds=gap_seconds,
            normalize_volume=normalize_volume,
        )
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

        export_tracklist = ask_confirm("Export a timestamped tracklist (.txt)?", default=True, use_color=self.use_color)
        raw_name = ask_text("Merged filename", default=default_merged_filename(folder), use_color=self.use_color)
        if raw_name is None:
            return
        final_name = sanitize_merged_filename(raw_name, fallback_folder=folder)
        output_path = folder / final_name

        overwrite = False
        if output_path.exists():
            self.console.print(
                f"\n[chikoo.warn]  '{markup_escape(final_name)}' already exists in this folder.[/chikoo.warn]"
            )
            overwrite = ask_confirm("Overwrite existing file?", default=False, use_color=self.use_color)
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
            normalize_volume=normalize_volume,
            overwrite_existing=overwrite,
            ffmpeg_path=deps.ffmpeg_location,
        )
        render_merge_confirmation(
            self.console,
            options=options,
            order_label=order_labels[order_choice],
            estimated_bytes=est_bytes,
            use_stream_copy=(preset_key == "copy" and copy_ok),
        )
        if not ask_confirm(f"Start merging {len(tracks)} MP3 files?", default=True, use_color=self.use_color):
            self.console.print("[chikoo.muted]Merge cancelled.[/chikoo.muted]")
            return

        cancel_token = CancelToken()
        with DownloadProgressRenderer(
            self.console,
            animate=self.animate,
            total_items=1,
            mascot_key=self.settings.mascot,
        ) as renderer:
            try:
                result = merge_mp3_tracks(options, on_progress=renderer.update, cancel_token=cancel_token)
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
            self.console.print(Panel(f"[chikoo.error]Merge failed.[/chikoo.error]\n{result.error}", border_style="chikoo.error"))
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
        from chikoo.core.jobs import create_job
        from chikoo.core.options import DownloadOptions, load_batch_file, parse_batch_urls
        from chikoo.ui.prompts import BACK, MenuOption, ask_text, select_numbered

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
            valid_urls, invalid = parse_batch_urls(raw_text.replace(",", "\n").replace(" ", "\n"))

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

        deps = self._ensure_deps()
        options = DownloadOptions(
            output_dir=dest,
            quality=quality,
            container=container,
            numbering_style="title",
            is_playlist=False,
            skip_existing=self.settings.skip_existing,
            ffmpeg_available=deps.ffmpeg_available,
            ffmpeg_location=deps.ffmpeg_location,
            debug=self.debug,
        )
        confirmed = self._review_action_hub(
            label="Batch URL download",
            url_or_count=f"{len(valid_urls)} valid URLs",
            options=options,
        )
        if confirmed is None:
            return

        job = create_job(
            job_type="batch",
            source_url=valid_urls[0],
            title=f"Batch ({len(valid_urls)} URLs)",
            output_dir=confirmed.output_dir,
            quality=confirmed.quality,
            container=confirmed.container,
            audio_bitrate=self.settings.default_audio_bitrate,
            numbering_style="title",
            filename_template=self.settings.filename_template,
            playlist_subfolder=False,
            skip_existing=self.settings.skip_existing,
            history_store=self.history_store,
            entries=[(u, u) for u in valid_urls],
        )
        confirmed = replace(confirmed, archive_path=Path(job.archive_path))
        self._execute_job(job=job, urls=valid_urls, options=confirmed)

    def _flow_history(self) -> None:
        from rich.panel import Panel

        from chikoo.core.jobs import can_resume_job, get_failed_items, get_pending_items
        from chikoo.core.options import DownloadOptions
        from chikoo.ui.menus import render_history_table
        from chikoo.ui.prompts import BACK, MenuOption, ask_confirm, select_numbered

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

        deps = self._ensure_deps()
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
            ffmpeg_available=deps.ffmpeg_available,
            ffmpeg_location=deps.ffmpeg_location,
            debug=self.debug,
        )
        if ask_confirm(f"Proceed with {action} ({len(urls)} target(s))?", default=True, use_color=self.use_color):
            self._execute_job(job=job, urls=urls, options=options)

    def _flow_settings(self) -> None:
        from rich.panel import Panel

        from chikoo.core.updates import check_for_updates
        from chikoo.platform.os_helpers import default_downloads_dir, validate_output_dir
        from chikoo.ui.mascots import MASCOTS
        from chikoo.ui.menus import render_dependency_table
        from chikoo.ui.prompts import BACK, MenuOption, ask_confirm, ask_text, select_numbered

        while True:
            deps = self._ensure_deps(refresh=True)
            render_dependency_table(self.console, deps)
            choice = select_numbered(
                "Settings & Updates",
                [
                    MenuOption("1", f"Default folder: {self.settings.default_output_dir}", "dir"),
                    MenuOption("2", f"Default quality: {self.settings.default_quality}", "quality"),
                    MenuOption("3", f"Default container: {self.settings.default_container.upper()}", "container"),
                    MenuOption("4", f"Progress mascot: {self.settings.mascot}", "mascot", "6 animals + random"),
                    MenuOption("5", f"Animations: {'On' if self.settings.animation_enabled else 'Off'}", "anim"),
                    MenuOption("6", f"Colors: {'On' if self.settings.color_enabled else 'Off'}", "color"),
                    MenuOption("7", "Check for Chikoo updates", "update", "queries PyPI manually"),
                    MenuOption("8", "Clear download history", "clear_history"),
                    MenuOption("9", "Reset all settings to defaults", "reset"),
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
                        self._save_settings_safe()
            elif choice == "quality":
                val = self._ask_quality()
                if val and ask_confirm(f"Set default quality to {val}?", default=True, use_color=self.use_color):
                    self.settings.default_quality = val
                    self._save_settings_safe()
            elif choice == "container":
                val = self._ask_container()
                if val and ask_confirm(f"Set default container to {val.upper()}?", default=True, use_color=self.use_color):
                    self.settings.default_container = val
                    self._save_settings_safe()
            elif choice == "mascot":
                mascot_opts = [
                    MenuOption(str(i), f"{m.name}  {m.frames[0]}", m.key, m.description)
                    for i, m in enumerate(MASCOTS, start=1)
                ]
                mascot_opts.append(MenuOption(str(len(MASCOTS) + 1), "Random each download", "random", "surprise animal!"))
                picked = select_numbered("Choose your animated progress mascot", mascot_opts, use_color=self.use_color)
                if picked != BACK:
                    self.settings.mascot = picked
                    self._save_settings_safe()
                    self._rail_done(f"Mascot set to: {picked}")
            elif choice == "anim":
                self.settings.animation_enabled = not self.settings.animation_enabled
                self._save_settings_safe()
                self._refresh_ui_flags()
            elif choice == "color":
                self.settings.color_enabled = not self.settings.color_enabled
                self._save_settings_safe()
                self._refresh_ui_flags()
            elif choice == "update":
                if self.animate:
                    with self.console.status("[chikoo.accent]Checking PyPI for newer Chikoo releases…[/chikoo.accent]", spinner="dots"):
                        upd = check_for_updates()
                else:
                    upd = check_for_updates()
                if upd.status == "update_available":
                    self.console.print(
                        Panel(
                            f"[chikoo.ok]{upd.message}[/chikoo.ok]\n"
                            f"Update anytime with:  [chikoo.key]{upd.upgrade_command}[/chikoo.key]",
                            title="Update Available",
                            border_style="chikoo.ok",
                        )
                    )
                elif upd.status == "up_to_date":
                    self.console.print(f"[chikoo.ok]{upd.message}[/chikoo.ok]")
                else:
                    self.console.print(f"[chikoo.warn]{upd.message}[/chikoo.warn]")
            elif choice == "clear_history":
                if ask_confirm("Clear ALL saved download history? (Files stay on disk.)", default=False, use_color=self.use_color):
                    self.history_store.clear()
                    self.console.print("[chikoo.ok]History cleared.[/chikoo.ok]")
            elif choice == "reset":
                self.console.print(
                    Panel(
                        f"Default folder → {default_downloads_dir()}\n"
                        "Quality → 1080p   Container → MP4   Audio → 192 kbps\n"
                        "Mascot → cat   Animations → On   Colors → On",
                        title="Preview Settings Reset",
                        border_style="chikoo.warn",
                    )
                )
                if ask_confirm("Reset all settings to defaults?", default=False, use_color=self.use_color):
                    self.settings = self.settings_store.reset()
                    self._refresh_ui_flags()
                    self.console.print("[chikoo.ok]Settings reset.[/chikoo.ok]")


def main(argv: list[str] | None = None) -> int:
    """Fast console entry point for `chikoo` and `python -m chikoo`."""
    parser = build_parser()
    args = parser.parse_args(argv)
    if args.setup_path:
        from chikoo.platform.os_helpers import (
            add_dir_to_windows_user_path,
            find_user_scripts_dir,
            is_dir_on_path,
        )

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
