<p align="center">
  <img src="docs/assets/chikoo-banner.svg" alt="Chikoo CLI — Sweetly simple video and playlist downloads" width="820">
</p>

<p align="center">
  <strong>A calm, guided, keyboard-first terminal downloader for videos, playlists, and MP3 audio.</strong>
</p>

<p align="center">
  <img alt="Python 3.10+" src="https://img.shields.io/badge/Python-3.10%2B-6EE7C8?style=flat-square&labelColor=0B1F1E">
  <img alt="License MIT" src="https://img.shields.io/badge/License-MIT-F5EFE0?style=flat-square&labelColor=0B1F1E">
  <img alt="Platforms" src="https://img.shields.io/badge/Platforms-Windows%20%7C%20macOS%20%7C%20Linux-F0B95A?style=flat-square&labelColor=0B1F1E">
  <img alt="Status Alpha" src="https://img.shields.io/badge/Status-v0.1.0%20Alpha-6EE7C8?style=flat-square&labelColor=0B1F1E">
</p>

---

## Why Chikoo?

Command-line downloaders are powerful, but remembering long flags, format selectors, output templates, and external setup steps slows everyone down.

**Chikoo** turns media downloading into a clean, guided terminal experience—paste a link, see real metadata and estimated file sizes, pick your quality and folder with a native picker window, review the plan, and hit Enter.

| Everyday friction | How Chikoo handles it |
|---|---|
| Memorizing cryptic flags & format codes | Numbered menus (`1`–`6`, `i`, `0`) with arrow keys, `Enter`, and `Esc` |
| Typing long destination paths | Built-in **Browse folder (open window)** dialog, plus defaults & custom paths |
| Guessing download size | Displays **estimated size per resolution** when reported by the source |
| Broken or messy playlists | Automatic `001 - Title.ext` numbering, playlist subfolders, and skip-existing |
| Lost progress on interrupt | Safe `Ctrl+C` pause, archive-backed resume, and retry-failed-only |
| Cryptic stack traces | Friendly, actionable errors with opt-in `--debug` & automatic secret scrubbing |

---

## Interactive Menu Preview

```text
  1. Download a video              (single URL + preview + size estimates)
  2. Download a playlist           (numbered & resumable)
  3. Extract audio (MP3)           (128 / 192 / 256 / 320 kbps)
  4. Batch download URLs           (paste or .txt file)
  5. Resume / recent downloads     (retry & inspect)
  6. Settings & dependency check   (defaults & health)
  i. Info & credits                (responsible use, privacy & credits)
  0. Exit

  1-9 Quick Select   ↑↓ Navigate   Enter Confirm   Esc Back   i Info   0 Exit
```

---

## Features at a Glance

- **Single video downloads** — metadata preview with title, source, duration, detected resolutions, and **estimated file sizes** per quality when reported
- **Playlist downloads** — item count preview, `001 - Title.ext` / `01 - Title.ext` / title-only / custom templates, optional subfolder, and skip-existing
- **Audio extraction (MP3)** — clean bitrate presets (`128`, `192`, `256`, `320` kbps) via FFmpeg
- **Batch downloads** — paste URLs or load from a `.txt` file with automatic validation and deduplication
- **Visual folder picker** — opens a native OS folder selection window (`Browse folder`) or falls back smoothly to Default / Current / manual path
- **Honest live progress** — real percent, speed, ETA, and counters when provided by the source (never faked)
- **Local-first persistence** — atomic, versioned JSON settings & history via `platformdirs`; nothing leaves your device
- **Accessible by design** — brief wordmark animation with `--no-animation`, `--no-color`, `NO_COLOR`, non-TTY, and ASCII fallbacks
- **Clean startup** — legal notice and credits live neatly inside the **`i` Info & credits** panel

---

## Installation

### Don't have Python 3.10+ yet?
`pip` requires **Python 3.10 or newer**. If Python isn't installed yet (or you are on 3.8/3.9), install it first and restart your terminal:

- **Windows (PowerShell):** `winget install Python.Python.3.12`
- **macOS:** `brew install python@3.12`
- **Ubuntu / Debian:** `sudo apt update && sudo apt install python3 python3-pip python3-venv`
- Or grab the installer from [python.org/downloads](https://www.python.org/downloads/) *(on Windows, check **Add python.exe to PATH**)*.

### Install Chikoo

```bash
python -m pip install chikoo-cli
chikoo
```

> Prefer an isolated global CLI install? Run `pipx install chikoo-cli`.

### Install from source (for contributors)

```bash
git clone https://github.com/Anand2k29/chikoo-cli.git
cd chikoo-cli
python -m venv .venv
```

Activate the virtual environment:
- **Windows (PowerShell):** `.\.venv\Scripts\Activate.ps1`
- **macOS / Linux:** `source .venv/bin/activate`

Then install in editable mode:
```bash
python -m pip install -e ".[dev]"
chikoo
```

---

## CLI Flags & Keyboard Shortcuts

| Command | Description |
|---|---|
| `chikoo` | Launch interactive CLI with brief wordmark animation |
| `chikoo --no-animation` | Static wordmark and plain progress output |
| `chikoo --no-color` | Disable ANSI colors (also honors `NO_COLOR`) |
| `chikoo --debug` | Show scrubbed technical details when errors occur |
| `chikoo --help` | Display help message and available options |
| `chikoo --version` | Print installed version |
| `python -m chikoo` | Run as a Python module |

**Inside menus:** `1`–`9` quick-select · `↑`/`↓` navigate · `Enter` confirm · `Esc` back · `i` info & credits · `0` exit · `Ctrl+C` safely cancel/pause.

---

## Optional External Tools

Chikoo installs its Python packages automatically and **never modifies your system `PATH` silently**. Open option **`6` (Settings & dependency check)** inside Chikoo to inspect what's detected:

- **FFmpeg & FFprobe** — required for merging high-resolution streams (e.g. 1080p/4K MP4) and MP3 conversion.
  - Windows: `winget install Gyan.FFmpeg`
  - macOS: `brew install ffmpeg`
  - Linux: `sudo apt install ffmpeg` (or `sudo dnf install ffmpeg`)
- **`yt-dlp-ejs` & a JS runtime (Deno / Node / Bun)** — recommended for current YouTube extraction support. See [docs/dependencies.md](docs/dependencies.md).

---

## Documentation

- [docs/dependencies.md](docs/dependencies.md) — FFmpeg, FFprobe, `yt-dlp-ejs`, and JS runtime setup
- [docs/troubleshooting.md](docs/troubleshooting.md) — fixes for common terminal, network, and resume issues
- [CHANGELOG.md](CHANGELOG.md) — release history

---

## Development & Testing

```bash
ruff check src tests
pytest
python -m build
python -m twine check dist/*
```

Default unit tests mock media extraction and make **zero network calls**.

---

## Responsible Use & Credits

Only download content you own, are authorized to save, or where the source/service permits it. Chikoo does **not** bypass DRM, paywalls, or access controls, and never automatically reads browser cookies or credentials.

Chikoo is an independent open-source CLI built with these excellent projects:
- [yt-dlp](https://github.com/yt-dlp/yt-dlp) — underlying media extraction engine
- [Rich](https://github.com/Textualize/rich) — terminal layouts, tables, and progress rendering
- [Questionary](https://github.com/tmbo/questionary) — keyboard-first prompts
- [Platformdirs](https://github.com/platformdirs/platformdirs) — OS-appropriate config & data paths
- [FFmpeg](https://ffmpeg.org/) & FFprobe — external media merging and audio conversion

---

## Support the Project

<p align="center">
  <a href="https://github.com/Anand2k29/chikoo-cli">
    <img src="docs/assets/star-cta.svg" alt="Star Chikoo CLI on GitHub" width="320">
  </a>
</p>

If Chikoo saves you time, a **star on GitHub** helps others discover it!

<sub>Chikoo is an independent community tool and is not affiliated with or endorsed by YouTube, Google, yt-dlp, or FFmpeg.</sub>
