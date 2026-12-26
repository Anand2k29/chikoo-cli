# Chikoo CLI

**Sweetly simple video & playlist downloads.**  
A friendly, animated, keyboard-first terminal downloader powered by [yt-dlp](https://github.com/yt-dlp/yt-dlp).

> **Status:** Alpha / pre-release (`0.1.0`). Verify the package name directly on PyPI before publishing. See [HOW_TO_PUBLISH_CHIKOO.pdf](HOW_TO_PUBLISH_CHIKOO.pdf) for the step-by-step release guide.

```text
 ██████╗██╗  ██╗██╗██╗  ██╗ ██████╗  ██████╗
██╔════╝██║  ██║██║██║ ██╔╝██╔═══██╗██╔═══██╗
██║     ███████║██║█████╔╝ ██║   ██║██║   ██║
██║     ██╔══██║██║██╔═██╗ ██║   ██║██║   ██║
╚██████╗██║  ██║██║██║  ██╗╚██████╔╝╚██████╔╝
 ╚═════╝╚═╝  ╚═╝╚═╝╚═╝  ╚═╝ ╚═════╝  ╚═════╝
       Sweetly simple video & playlist downloads.
        v0.1.0  •  local-first terminal media CLI

  1. Download a video              (single URL)
  2. Download a playlist           (numbered & resumable)
  3. Extract audio (MP3)           (requires FFmpeg)
  4. Batch download URLs           (paste or text file)
  5. Resume / recent downloads     (retry & inspect)
  6. Settings & dependency check   (defaults & health)
  i. Info & credits                (legal notice & credits)
  0. Exit

  1-9 Quick Select   ↑↓ Navigate   Enter Confirm   Esc Back   i Info   0 Exit
```

## The Problem

Powerful download tools often require memorizing flags, format selectors, output templates, and external media tool setup. That can feel intimidating when you simply want to save a video or playlist you are authorized to download.

## The Solution

**Chikoo** wraps the proven `yt-dlp` Python API in a calm, numbered, keyboard-first terminal experience. Paste a URL, pick quality and format, choose a folder, review the plan, and approve the download—no flag memorization required.

## Why Chikoo?

- **Keyboard-first & numbered:** press `1`–`9` directly or navigate with `↑ / ↓`, `Enter`, and `Esc`
- **Distinctive terminal UX:** deep ink/forest, mint/sea-glass, warm ivory, and amber palette with a brief animated **CHIKOO** wordmark (`--no-animation`, `--no-color`, `NO_COLOR`, and non-TTY fallbacks built in)
- **Playlist-friendly:** `001 - Title.ext` / `01 - Title.ext` numbering, optional playlist subfolder, skip-existing, and archive-backed resume
- **Honest progress:** displays real `yt-dlp` percent, speed, ETA, and counters when available—never faked
- **Local-first & consent-based:** settings and history stay on your machine as atomic JSON via `platformdirs`; Chikoo asks before downloading, overwriting, deleting history, or resetting settings
- **Actionable errors:** friendly explanations with opt-in `--debug` output and automatic secret scrubbing

## Features

- Single supported video downloads with metadata preview (title, source, duration, detected resolutions, and **estimated file sizes per quality** when reported by the source)
- Resolution selection (`480p`, `720p`, `1080p`, `1440p`, `2160p`, `best available`)
- **Native folder picker window** when choosing where to save (plus Default folder, Current folder, or manual path)
- Built-in **`i` Info & credits** panel on the main menu (keeps the startup animation clean)
- Container selection (`MP4`, `MKV`, `WebM`, `Auto`) with clear FFmpeg merge notes
- Audio extraction to MP3 (`128`, `192`, `256`, `320` kbps) via FFmpeg
- Playlist downloads with index padding and custom validated templates
- Batch downloads from pasted URLs or a `.txt` file
- Resume interrupted jobs, skip completed items via download archives, and retry failed items
- Local download history & customizable defaults
- First-run dependency health check (`Python`, `yt-dlp`, `FFmpeg`, `FFprobe`, `yt-dlp-ejs`, and JS runtime)
- Graceful `Ctrl+C` handling preserving resumable state

## Installation

### Don't have Python 3.10+ yet?
`pip` requires **Python 3.10 or newer**. If Python isn't installed (or you have an older version like 3.8/3.9), install it first with one command, then restart your terminal:

- **Windows (PowerShell):**
  ```powershell
  winget install Python.Python.3.12
  ```
- **macOS:**
  ```bash
  brew install python@3.12
  ```
- **Ubuntu / Debian:**
  ```bash
  sudo apt update && sudo apt install python3 python3-pip python3-venv
  ```
- Or download directly from [python.org/downloads](https://www.python.org/downloads/) (on Windows, check **"Add python.exe to PATH"**).

### From PyPI *(planned — after first public release)*

```bash
python -m pip install chikoo-cli
chikoo
```

> Prefer an isolated global CLI install? You can also use `pipx install chikoo-cli`.

### From source (development)

```bash
git clone https://github.com/OWNER/chikoo-cli.git
cd chikoo-cli
python -m venv .venv
```

Activate the virtual environment:

- **Windows (PowerShell):** `.\.venv\Scripts\Activate.ps1`
- **macOS / Linux:** `source .venv/bin/activate`

Then install in editable mode with dev tools:

```bash
python -m pip install -e ".[dev]"
chikoo
```

## Usage & Flags

```bash
chikoo                  # Launch interactive CLI with brief animation
chikoo --no-animation   # Launch with static wordmark & progress output
chikoo --no-color       # Disable ANSI colors (also honors NO_COLOR)
chikoo --debug          # Show scrubbed technical details on errors
chikoo --help           # Show help message
chikoo --version        # Show installed version
python -m chikoo        # Run as a Python module
```

### Keyboard Controls
- `1`–`9` — Jump straight to a numbered option
- `↑ / ↓` — Move selection
- `Enter` — Confirm
- `Esc` — Go back
- `0` — Exit (from main menu) or go back (in submenus)
- `Ctrl+C` — Safely cancel/pause and return cleanly

## Project Structure

```text
chikoo-cli/
├── src/chikoo/
│   ├── __init__.py          # Version, name, tagline constants
│   ├── __main__.py          # Enables `python -m chikoo`
│   ├── cli.py               # Entry point & interactive workflow controller
│   ├── core/
│   │   ├── dependencies.py  # Python, yt-dlp, FFmpeg, EJS & JS runtime checks
│   │   ├── downloader.py    # Thread-safe yt-dlp wrapper & ProgressEvent
│   │   ├── errors.py        # Friendly errors & secret scrubbing
│   │   ├── jobs.py          # Job creation, resume checks, retry filters
│   │   ├── metadata.py      # Lightweight preview via yt-dlp
│   │   └── options.py       # URL validation, templates, ydl_opts builder
│   ├── platform/
│   │   └── os_helpers.py    # Paths, safe filenames, color/TTY, folder open
│   ├── storage/
│   │   ├── history.py       # Atomic versioned JSON job history & archives
│   │   └── settings.py      # Atomic versioned JSON user settings
│   └── ui/
│       ├── menus.py         # Rich preview, confirmation, history & dep tables
│       ├── progress.py      # Rich live progress & static fallback
│       ├── prompts.py       # Numbered Questionary prompts & non-TTY fallback
│       ├── splash.py        # Animated CHIKOO wordmark & tagline
│       └── theme.py         # Deep ink/forest, sea-glass, ivory, amber theme
├── tests/                   # Unit tests (mocked yt-dlp, offline by default)
├── process/                 # Step log, ADRs, flows, architecture, call graph
├── docs/                    # Dependencies, troubleshooting & release guide
├── .github/workflows/ci.yml # Lint & test matrix
├── HOW_TO_PUBLISH_CHIKOO.pdf
├── pyproject.toml
├── LICENSE
├── CHANGELOG.md
└── README.md
```

## Dependencies & Credits

Chikoo is a friendly interface and workflow layer—it does not replace or redistribute these projects:

- **[yt-dlp](https://github.com/yt-dlp/yt-dlp)** — core media extraction and download engine
- **[FFmpeg](https://ffmpeg.org/) & FFprobe** — external executables used for merging high-resolution streams and MP3 conversion
- **[Rich](https://github.com/Textualize/rich)** — terminal panels, tables, progress bars, and animations
- **[Questionary](https://github.com/tmbo/questionary)** — keyboard-first interactive prompts
- **[Platformdirs](https://github.com/platformdirs/platformdirs)** — OS-appropriate config, data, and Downloads directories

> **Note:** Current `yt-dlp` YouTube support may also require `yt-dlp-ejs` and a supported JavaScript runtime (Deno, Node.js, or Bun). Run option `6` (**Settings & dependency check**) inside Chikoo to inspect your setup.

## Legal & Responsible Use

Only download content you own, are authorized to download, or where the source/service permits it. You are responsible for respecting copyright, platform terms, and applicable law. Chikoo does **not** bypass DRM, paywalls, or access controls, and does **not** automatically access browser cookies or credentials.

## Documentation

- [HOW_TO_PUBLISH_CHIKOO.pdf](HOW_TO_PUBLISH_CHIKOO.pdf) — standalone step-by-step PyPI publishing guide
- [docs/pypi-release.md](docs/pypi-release.md) — Markdown version of the release checklist
- [docs/dependencies.md](docs/dependencies.md) — FFmpeg, `yt-dlp-ejs`, and JS runtime setup
- [docs/troubleshooting.md](docs/troubleshooting.md) — common errors and fixes
- [process/00-overview-and-step-log.md](process/00-overview-and-step-log.md) — engineering log, decisions, flows, architecture, and call graph

## Development & Testing

```bash
pytest              # Offline unit tests (mocked yt-dlp)
ruff check src tests
python -m build
python -m twine check dist/*
```

## Support the Project

If Chikoo saves you time, please **star the repository**—it helps others discover it!

## Disclaimer

Chikoo is an independent open-source tool and is not affiliated with or endorsed by YouTube, Google, yt-dlp, or FFmpeg.
