# Changelog

All notable changes to **Chikoo CLI** will be documented in this file.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.1.0/),
and this project adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## [0.3.2] - 2026-12-31

### Fixed
- **Shipped the responsive hero & Sixel stability fixes to PyPI** (the initial `0.3.1` PyPI wheel predated commit `a6b7227`):
  - Raised the wide 2-column hero + Sixel mascot threshold from `112` → `136` columns so `CHIKOO`, tagline, and capability strip never scramble or wrap on narrower PowerShell windows (`80–135` cols).
  - Measured actual rendered hero height via `console.render_lines()` so the `180×180` Seed Sprite never overlaps the tagline.
  - Increased the DA1 Sixel probe timeout (`0.08s → 0.20s`), drained stale launch keystrokes, preserved `ENABLE_PROCESSED_INPUT` (`Ctrl+C`), and guarded raw Sixel writes against resize/pipe `OSError`s.

## [0.3.1] - 2026-12-31

### Added
- **Non-blocking launch update notifier + one-key `Enter` upgrade** (`BackgroundUpdateChecker`, `build_upgrade_command`, `run_self_upgrade` in `core/updates.py`). Checks PyPI quietly during splash with zero startup lag; prompts with an amber panel and upgrades the active Python environment on `Enter` / `y` (opt out with `CHIKOO_NO_UPDATE_CHECK=1`).
- **Clear FFmpeg warning** when selecting Clip Trim without FFmpeg detected.

## [0.3.0] - 2026-12-31

### Added
- **New tagline & capability identity:** *"Download, trim, caption & master media — right from your terminal."* with entrance capability strip & rotating `✦ Tip` discovery line (no FFmpeg/`yt-dlp`/Node clutter on launch).
- **Combined Option B + C `clack`-style vertical rail menu** with live two-column feature preview cards on wide terminals (auto-collapsing cleanly on narrow/non-TTY consoles).
- **6 monospace animated progress mascots** (`Trotting Cat`, `Swimming Fish`, `Flapping Bird`, `Hopping Bunny`, `Cruising Turtle`, `Waddling Duck` + `Random` picker in Menu `7`). Shows honest progress for known size, `Downloading unknown size` bounce while chunks arrive, and resting/sleeping pose when stalled — plus ASCII-only fallbacks.
- **Action Hub + Progressive Disclosure Extras drawer** (`Enter` starts immediately; `2` opens optional checkboxes for `Trim clip`, `Playlist item range`, `Subtitles`, and `Cover art & metadata tags`).
- **Clip / timestamp trim downloader** (`SS`, `MM:SS`, `HH:MM:SS` via `yt-dlp` `download_ranges` + `force_keyframes_at_cuts`).
- **Subtitles / captions toggle** (`en`, `hi`, `auto`, or custom language code).
- **Cover art & metadata tagging** (`FFmpegMetadata` + `EmbedThumbnail`).
- **Playlist item range selector** (e.g. `1-5, 8`).
- **Clipboard URL auto-detect** (lazy `tkinter` check on download entry; zero startup cost).
- **Local disk-space guard** before starting downloads (already in MP3 merge).
- **Manual, consent-based PyPI update checker** (`core/updates.py`) inside Menu `7` — zero hidden network calls on launch.
- **MP3 Merger & Local Compression Studio (Menu `6`):** interactive spacebar track skip/exclude, optional **`loudnorm` volume normalization**, **Compress local MP3** (`128k`/`96k`/`64k mono` with real size estimates), and **Compress local MP4** (`libx264` CRF `23`/`28`/`32`, optional resolution cap that never upscales, honest before/after `% saved` summary, originals kept safe!).
- **New unit tests** (`tests/test_v030_features.py`, `tests/test_media_compress.py`).

### Changed
- **~3.3×–3.9× faster startup latency** via lazy imports in `cli.py` and removing eager `check_dependencies()` from launch (`chikoo --version`: `671 ms → 173 ms`; full launch: `2,697 ms → 807 ms`).

## [0.2.0] - 2026-12-31

### Added
- **Menu `6` — Merge MP3s into one file**: combine multiple MP3 tracks sequentially into a single continuous MP3 (from any local folder, or via optional follow-up prompt after an MP3 playlist download).
- Natural numeric sorting (`001, 2, 10`), alphabetical, oldest/newest modified, reverse, and custom ordering/skip ranges (e.g. `3,1,2,4-10`).
- Quality & size-reduction presets: fast lossless stream copy (when formats match & gap is `0s`), `256 kbps`, `192 kbps`, `128 kbps`, `96 kbps`, and `64 kbps mono` (voice/speech) with honest size estimates.
- Optional silence gap (`0s`, `1s`, `2s`, `3s`, or custom `0–30s`) between tracks and optional timestamped `.tracklist.txt` export.
- Atomic temp-file FFmpeg execution with real `-progress pipe:1` percent/ETA, safe `Ctrl+C` cleanup, and post-merge options for original files (`Keep`, `Move to "Individual Tracks"`, or double-confirmed `Delete`).
- New unit test suite `tests/test_audio_merge.py` (offline, mocked FFmpeg).

### Changed
- Moved **Settings & dependency check** from menu option `6` to `7` (and updated in-app/docs references accordingly).
- Updated menu `3` subtitle from `requires FFmpeg` to `FFmpeg bundled`.

## [0.1.1] - 2026-12-26

### Added
- Automatically install **`yt-dlp[default]`** (including `yt-dlp-ejs`) and **`imageio-ffmpeg`** so FFmpeg merging (1080p+/4K MP4) and MP3 conversion work out of the box with just `pip install chikoo-cli`.
- `detect_ffmpeg()` prefers system `ffmpeg` on `PATH` and seamlessly falls back to `imageio-ffmpeg`'s bundled binary.
- Custom README banner, animated demo GIF, and `CONTRIBUTING.md`.

### Fixed
- Fixed `"Requested format is not available"` being misclassified as *"video unavailable, removed, or restricted in your region"*.
- Removed duplicate menu numbering (`1) 1.`) in Questionary prompts.
- Only ask `"Open destination folder?"` when at least one download completed.

## [0.1.0] - 2026-12-26

### Added
- Rebranded project to **Chikoo CLI** (`chikoo` command, `chikoo-cli` PyPI package name) with tagline *"Sweetly simple video & playlist downloads."*
- Initial `src/chikoo/` package layout with PEP 621 `pyproject.toml`.
- Deep ink/forest, mint/sea-glass, warm ivory, and amber Rich theme with `--no-color`, `NO_COLOR`, and non-TTY fallbacks.
- Brief animated **CHIKOO** wordmark and tagline splash screen with `--no-animation` and non-TTY static fallback.
- Numbered, keyboard-first menus (`1`–`6`, `0` Exit) powered by Questionary with arrow-key navigation, Enter to confirm, Esc to go back, and direct number selection.
- Single video download workflow with URL validation, metadata preview, quality/container selection, safe filename handling, destination choice, confirmation prompt, and real thread-safe progress display.
- Playlist download workflow with item count preview, numbering styles (`001 - Title.ext`, `01 - Title.ext`, title-only, custom template), optional playlist folder, skip-existing, and resumable state.
- Audio extraction (MP3) workflow with bitrate presets and consent-based FFmpeg guidance.
- Batch download workflow supporting pasted URLs and text files with per-item outcome tracking and retry-failed support.
- Local atomic JSON persistence for settings and job history via `platformdirs`.
- Consent-based first-run dependency health check (Python, `yt-dlp`, FFmpeg/FFprobe, `yt-dlp-ejs`, and JS runtime detection).
- Friendly, actionable error translator with opt-in `--debug` details and secret scrubbing.
- Graceful `Ctrl+C` handling preserving resumable job state.
- `process/` engineering documentation folder (step log, ADRs, user/data flows, system architecture, function call graph, testing log).
- `HOW_TO_PUBLISH_CHIKOO.pdf` standalone step-by-step publishing guide.
- Unit test suite (mocked `yt-dlp`, offline by default) and GitHub Actions CI workflow.
