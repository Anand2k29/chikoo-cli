<div align="center">

<p align="center">
  <img src="https://raw.githubusercontent.com/Anand2k29/chikoo-cli/main/docs/assets/chikoo-readme-banner.png"
       alt="Chikoo CLI - Download, trim, caption and master media"
       width="100%">
</p>

# Chikoo CLI

**Download, trim, caption & master media — right from your terminal.**

A modern, keyboard-first terminal media studio featuring a **full-width live dashboard**, the animated **Chikoo Seed Sprite** companion (**native Sixel HD** on Windows Terminal 1.22+ & modern terminals), an **animated workflow flowchart**, **gradient size bars**, **visual file/folder pickers**, and **local MP3/MP4 studio tools** — zero flag memorization required.

[![PyPI](https://img.shields.io/pypi/v/chikoo-cli?color=1faf9a&label=PyPI)](https://pypi.org/project/chikoo-cli/)
[![Python](https://img.shields.io/pypi/pyversions/chikoo-cli?color=1faf9a)](https://pypi.org/project/chikoo-cli/)
[![Downloads](https://img.shields.io/pypi/dm/chikoo-cli?color=1faf9a&label=downloads)](https://pypi.org/project/chikoo-cli/)
[![Tests](https://github.com/Anand2k29/chikoo-cli/actions/workflows/ci.yml/badge.svg)](https://github.com/Anand2k29/chikoo-cli/actions)
[![License: MIT](https://img.shields.io/badge/license-MIT-1faf9a.svg)](https://github.com/Anand2k29/chikoo-cli/blob/main/LICENSE)
[![Stars](https://github.com/Anand2k29/chikoo-cli/stargazers)](https://github.com/Anand2k29/chikoo-cli/stargazers)
![Platforms](https://img.shields.io/badge/platform-Windows%20%7C%20macOS%20%7C%20Linux-1faf9a)
![Local-first](https://img.shields.io/badge/privacy-local--first-1faf9a)

<a href="#install--run">Install</a> &nbsp;·&nbsp;
<a href="#meet-the-chikoo-seed-sprite">Mascot</a> &nbsp;·&nbsp;
<a href="#why-chikoo">Why Chikoo</a> &nbsp;·&nbsp;
<a href="#what-it-can-do">Features</a> &nbsp;·&nbsp;
<a href="#how-to-trim-a-video-clip">Clip Trim</a> &nbsp;·&nbsp;
<a href="#command-cheat-sheet">Commands</a> &nbsp;·&nbsp;
<a href="#faq">FAQ</a> &nbsp;·&nbsp;
<a href="#contributing">Contribute</a>

</div>

---

## Install & Run

> **Fastest way to install or upgrade Chikoo CLI** *(requires Python 3.10+ — FFmpeg is bundled automatically)*:

**Install (first time):**
```bash
pip install chikoo-cli
```

**Launch:**
```bash
chikoo
```

**Upgrade to `v0.3.2`:**
```bash
pip install --upgrade chikoo-cli
```

**Windows (if `chikoo` is "not recognized" after install):**
```powershell
py -m chikoo --setup-path
```

- **PyPI (latest):** https://pypi.org/project/chikoo-cli/
- **Release `v0.3.2`:** https://pypi.org/project/chikoo-cli/0.3.2/
- **Source & Issues:** https://github.com/Anand2k29/chikoo-cli

<sub>Type a number (`1`–`7`, `C`, `i`, `0`) or navigate with `↑` / `↓`, `Enter`, and `Esc`.</sub>

---

## Meet the Chikoo Seed Sprite

<table>
<tr>
<td align="center" width="240">
<img src="https://raw.githubusercontent.com/Anand2k29/chikoo-cli/main/docs/assets/chikoo-seed-sprite.gif"
     alt="Animated Chikoo Seed Sprite companion"
     width="180">
<br>
<sub><b>Chikoo Seed Sprite</b> · <code>v0.3.2</code></sub>
</td>
<td valign="middle">

Chikoo's original mascot lives directly inside your terminal — greeting you beside the **`CHIKOO`** wordmark at **`180×180` Sixel HD** and animating smoothly through every download, merge, and compression at **`144×144` Sixel HD** using flicker-free synchronized frame swaps.

| State | What the Seed Sprite does |
|---|---|
| **Initializing** | Pops cheerfully out of a cracked chikoo shell |
| **Downloading** | Gentle cozy breathing and idle sway |
| **Progressing** | Hops playfully alongside your live progress bar |
| **Almost complete** | Peeks excitedly near the finish line |
| **Complete** | Joyful mid-air celebration jump with glowing mint leaves |
| **Paused / error** | Calm resting nap *(never obscures error details)* |

<sub>Zero new runtime dependencies · Automatically falls back to 24-bit half-blocks, 6 classic monospace mascots, or plain text when raster graphics are unavailable.</sub>

</td>
</tr>
</table>

<details>
<summary><b>Preview all 6 Chikoo Seed Sprite poses (sprite sheet)</b></summary>
<br>
<p align="center">
  <img src="https://raw.githubusercontent.com/Anand2k29/chikoo-cli/main/docs/assets/chikoo-seed-sprite-sheet.png"
       alt="Chikoo Seed Sprite 6-pose sprite sheet"
       width="680">
</p>
</details>

---

## Why Chikoo?

> Raw download flags are hard to remember. Desktop GUI apps are bloated and slow. **Chikoo** gives you a single, fast, keyboard-first terminal studio — with honest sizes, visual pickers, safe resumes, and built-in MP3/MP4 tools.

```text
╭─  CHIKOO v0.3.2  ────────────────────────────────────────────────────────────────────────────────╮
│   [Seed Sprite]   CHIKOO                          │ YOUR WORKSPACE                               │
│                   Download, trim, caption &       │   Save to    ~/Downloads/Chikoo              │
│                   master media — your terminal.   │   Defaults   1080p · MP4 · 001-              │
│  ──────────────────────────────────────────────── │   Storage    ━━━━━━────  41.2 GB free        │
│  Clips · Subtitles · Cover Art · Ranges · Studio  │   Activity   2 saved jobs  [C] Clear         │
╰──────────────────────────────────────────────────────────────────────────────────────────────────╯
  ✦ Tip: Paste a 2-hour video link and trim just 01:20–03:45 in one step.

◆  What would you like to do?
│  ❯ 1) Download a video            ╭── Download a video · Workflow ───────────────────────────────╮
│    2) Download a playlist         │  ┌────────────┐   ┌────────────┐   ┌────────────┐   ┌──────┐ │
│    3) Extract audio (MP3)         │  │1. Paste URL│──▸│ 2. Quality │──▸│ 3. Extras  │──▸│4.Save│ │
│    4) Batch download URLs         │  └────────────┘   └────────────┘   └────────────┘   └──────┘ │
│    5) Resume & history            │  ▸ Real estimated size bars    ▸ Trim 01:20 → 03:45          │
│    6) Merge & compress media      │  ▸ Subtitles (en / hi / auto)  ▸ Visual folder picker        │
│    7) Settings & updates          ╰──────────────────────────────────────────────────────────────╯
```

---

## Highlights

- **Guided, zero-flag workflows** — Press `1`–`7`, `C`, `i`, `0`, or navigate with `↑`/`↓`, `Enter`, and `Esc`.
- **Native Sixel HD mascot** — Original **Chikoo Seed Sprite** (`180×180` hero + `144×144` progress animations) with automatic half-block & monospace fallbacks.
- **Animated gradient size bars** — Smooth Mint → Sea-Glass → Amber bars showing honest estimated sizes before you download.
- **Clip trimming & captions** — Cut exact timestamps (`00:20` → `01:05`), download `en`/`hi`/`auto` subtitles, and embed cover art + ID3 tags.
- **Smart playlists & batch queues** — Pick ranges (`1-5, 8`), `001 - Title.ext` numbering, `.txt` batch files, skip-existing archives, and retry-failed resume.
- **Built-in MP3/MP4 studio** — Merge MP3 folders (`loudnorm`, skip tracks, `.tracklist.txt`) and shrink local MP3/MP4 files without ever upscaling.
- **Visual OS pickers** — Browse folders and local files with your native system window (CLI fallback on headless terminals).
- **One-key updates** — Quietly checks PyPI on launch; press **`Enter`** when a new release is available to upgrade in place.
- **Local-first & safe** — Confirms every plan, guards against overwrites, resumes cleanly after `Ctrl+C`, never auto-reads browser cookies, and sends zero telemetry.

---

## Usage

### 1. Download, Trim, Caption & Tag

1. Run `chikoo` and press **`1`** (video), **`2`** (playlist), **`3`** (MP3), or **`4`** (batch).
2. Paste your link (or accept **clipboard auto-detect**), pick quality, container, filename, and destination folder.
3. On the **Ready to go** screen:
   - Press **`Enter`** (`1. Start download now`) for express download.
   - Or press **`2. Customize extras…`** to enable **Clip trim**, **Playlist range**, **Subtitles**, or **Cover art & tags** *(press **`Space`** to toggle checkboxes, then **`Enter`**)*.

### 2. Local Media Studio (`6`)

- **Merge MP3s** — Combine any folder of MP3 files sequentially (natural, date, or custom sort; skip tracks with `Space`; optional silence gaps; **`loudnorm`** normalization; `.tracklist.txt`).
- **Compress local MP3** — `128k` stereo, `96k` stereo, or `64k` mono with duration-based size estimates.
- **Compress local MP4** — H.264 CRF `23` (balanced), `28` (cap 720p), or `32` (cap 480p) with `+faststart`. **Never upscales** smaller videos.

### 3. Keyboard & CLI Reference

| Input / Flag | Action |
|---|---|
| `1`–`7` / `↑↓` / `Enter` / `Esc` | Quick jump, navigate, confirm, or go back |
| `Space` | Toggle optional extras or skip MP3 merge tracks |
| `C` | Highlighted shortcut — delete one history entry or clear all *(files stay safe)* |
| `i` / `0` / `Ctrl+C` | Info & credits / exit / safely cancel or pause |
| `chikoo --no-animation` | Static banner, bars, and progress output |
| `chikoo --no-color` | Monochrome output (also honors `NO_COLOR`) |
| `chikoo --debug` | Show scrubbed diagnostic details on errors |
| `chikoo --version` / `--help` | Print version or CLI help |
| `py -m chikoo --setup-path` | Add Python's `Scripts` folder to Windows User `PATH` *(asks first)* |

---

## Installation

Requires **Python 3.10+**. `yt-dlp[default]` (including `yt-dlp-ejs`) and a bundled **FFmpeg** binary (`imageio-ffmpeg`) install automatically.

```bash
# Install
pip install chikoo-cli

# Upgrade
pip install --upgrade chikoo-cli

# Launch
chikoo
```

```bash
# Isolated install via pipx (handles PATH automatically)
pipx install chikoo-cli
pipx upgrade chikoo-cli
```

<details>
<summary><b>Don't have Python 3.10+ or need to install from source?</b></summary>

<br>

Install Python 3.12:
- **Windows:** `winget install Python.Python.3.12`
- **macOS:** `brew install python@3.12`
- **Ubuntu / Debian:** `sudo apt update && sudo apt install python3 python3-pip python3-venv`

Windows PATH helper (if `chikoo` is "not recognized"):
```powershell
py -m chikoo --setup-path
```

From source:
```bash
git clone https://github.com/Anand2k29/chikoo-cli.git
cd chikoo-cli
python -m venv .venv
# Windows: .\.venv\Scripts\Activate.ps1  |  macOS/Linux: source .venv/bin/activate
python -m pip install -e ".[dev]"
ruff check src tests
pytest
```

</details>

---

## Configuration

Preferences and job history are stored locally via `platformdirs` as atomic JSON (`settings.json` and `history.json`).

| Environment Variable | Values | Purpose |
|---|---|---|
| `CHIKOO_COMPANION_BACKEND` | `sixel` \| `halfblock` \| `kitty` \| `none` | Override automatic companion graphics detection |
| `CHIKOO_NO_UPDATE_CHECK` | `1` | Disable launch-time PyPI version check |
| `CHIKOO_NO_ANIMATION` | `1` | Disable splash, bar, and progress animations |
| `NO_COLOR` | `1` | Disable all terminal ANSI colors |

---

## Safety & Privacy

- **Confirmations first** — Always shows a summary plan before downloading, merging, compressing, or overwriting.
- **No silent system changes** — Never modifies `PATH` or installs external runtimes without consent.
- **Filename & path guards** — Sanitizes Windows-illegal characters, reserved device names (`CON`, `NUL`, …), `..`, and long titles.
- **Zero snooping** — Never reads browser cookies automatically, never stores tokens/secrets, zero telemetry.
- **Authorized use only** — Does not bypass DRM, paywalls, or access controls.

---

## More Details

<details>
<summary><b>Fallback monospace mascots (for non-Sixel terminals)</b></summary>

<br>

Selectable in **Menu `7` → Progress mascot** (or **Random**):

| Mascot | Moving | Stalled |
|---|---|---|
| **Trotting Cat** *(default)* | `ฅ^•ﻌ•^ฅ` → `=^•ﻌ•^=` → `ヾ^•ﻌ•^` | `(=-ω-)z` |
| **Swimming Fish** | `><(((°>` → `><(((*>` → `><(((º>` | `><(((->` |
| **Flapping Bird** | `~(°v°)~` → `-(°^°)-` → `_(°v°)_` | `(•-•)` |
| **Hopping Bunny** | `(\_/)` → `(/_\)` → `(•.•)` | `(-.-)z` |
| **Cruising Turtle** | `~(__)o>` → `~[__]o>` → `~(__)•>` | `~(__)-z` |
| **Waddling Duck** | `>(.)__` → `>(•)__` → `>(o)__` | `>(-)zz` |

</details>

<details>
<summary><b>FAQ</b></summary>

<br>

- **Why isn't the smooth Sixel HD mascot showing?** Native pixels require a Sixel-capable terminal (Windows Terminal 1.22+, WezTerm, foot, xterm, mlterm, konsole). Older consoles fall back cleanly to 24-bit half-blocks or monospace mascots.
- **Why don't all videos show estimated file sizes?** Estimates appear only when the source provides real sizes or bitrates/duration — Chikoo never fabricates numbers.
- **Does pressing `C` delete my downloaded videos?** Never. Only the local history record is removed.
- **Does it run on macOS and Linux?** Yes — Windows, macOS, and Linux with Python 3.10+.

</details>

<details>
<summary><b>Troubleshooting</b></summary>

<br>

- **`chikoo` is "not recognized" on Windows:** run `py -m chikoo --setup-path` and reopen your terminal.
- **HTTP 403 / extractor errors:** run `python -m pip install --upgrade "yt-dlp[default]"`, verify a JS runtime (`deno` / `node` / `bun`), or check [docs/troubleshooting.md](docs/troubleshooting.md) and [docs/dependencies.md](docs/dependencies.md).
- **Garbled colors/animation in an old console:** run `chikoo --no-animation --no-color`.

</details>

---

## Credits & Docs

Built on top of [yt-dlp](https://github.com/yt-dlp/yt-dlp), [Rich](https://github.com/Textualize/rich), [Questionary](https://github.com/tmbo/questionary), [prompt_toolkit](https://github.com/prompt-toolkit/python-prompt-toolkit), [Platformdirs](https://github.com/platformdirs/platformdirs), and [FFmpeg](https://ffmpeg.org/) (bundled via `imageio-ffmpeg`).

<sub>Chikoo is an independent open-source project and is not affiliated with or endorsed by YouTube, Google, yt-dlp, or FFmpeg.</sub>

- **Changelog:** [CHANGELOG.md](CHANGELOG.md)
- **Dependencies guide:** [docs/dependencies.md](docs/dependencies.md)
- **Troubleshooting:** [docs/troubleshooting.md](docs/troubleshooting.md)

---

## Contributing

Bug reports, feature ideas, and pull requests are welcome!

- **[Open an issue or suggestion](https://github.com/Anand2k29/chikoo-cli/issues/new)**
- **Read [CONTRIBUTING.md](https://github.com/Anand2k29/chikoo-cli/blob/main/CONTRIBUTING.md)** for architecture rules, PR checklist, CI matrix, and release policies.

---

## Support

<div align="center">

<a href="https://github.com/Anand2k29/chikoo-cli">
  <img src="https://raw.githubusercontent.com/Anand2k29/chikoo-cli/main/docs/assets/star-cta.svg" alt="Star Chikoo CLI on GitHub" width="320">
</a>

<br>

If Chikoo saved you time, a **[star on GitHub](https://github.com/Anand2k29/chikoo-cli)** helps others discover it. Thank you!

</div>

---

## License

[MIT](https://github.com/Anand2k29/chikoo-cli/blob/main/LICENSE) · Made with ❤️ by [@Anand2k29](https://github.com/Anand2k29)
