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

**Upgrade to `v0.3.1`:**
```bash
pip install --upgrade chikoo-cli
```

**Windows (if `chikoo` is "not recognized" after install):**
```powershell
py -m chikoo --setup-path
```

- **PyPI (latest):** https://pypi.org/project/chikoo-cli/
- **Release `v0.3.1`:** https://pypi.org/project/chikoo-cli/0.3.1/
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
<sub><b>Chikoo Seed Sprite</b> · <code>v0.3.1</code></sub>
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

**The problem:** Saving a video, grabbing just a 30-second clip, downloading part of a playlist, or combining a folder of MP3s usually means memorizing cryptic terminal flags — or installing bloated desktop apps full of popups and extras you never asked for.

**The solution:** Chikoo gives you one clean, lightweight command (`chikoo`) that guides you step by step with numbered menus, real size estimates, visual OS pickers, safe confirmations, and local-first privacy — with zero flag memorization and zero clutter.

---

## Features

- **🎬 Single Video Downloads** – Paste a link (or accept clipboard auto-detect), pick quality with **animated Mint → Sea-Glass → Amber size bars**, and save cleanly.
- **✂️ Clip Trimming (`start → end`)** – Download only the exact timestamps you need (for example `00:20` → `01:05`) right from **Customize extras**.
- **💬 Subtitles & Captions** – Grab `en`, `hi`, `auto`, or custom language subtitles alongside or embedded inside your video.
- **📚 Playlists & Item Ranges** – Pick specific items (`1-5, 8`), automatic `001 - Title.ext` numbering, optional subfolders, and archive-backed resume.
- **🎵 MP3 Audio Extraction** – Extract `128` / `192` / `256` / `320` kbps MP3s with smart **cover art & ID3 metadata tags** (FFmpeg bundled automatically).
- **📋 Batch URL Downloads** – Paste multiple links or load a `.txt` file with automatic validation, deduplication, and per-item tracking.
- **🎚️ Local Media Studio (Menu `6`)** – Merge any folder of MP3s (skip tracks, silence gaps, **`loudnorm`**, `.tracklist.txt`), **compress local MP3s** (`128`/`96`/`64k mono`), and **compress local MP4s** (H.264 CRF `23`/`28`/`32`, never upscales).
- **🖼️ Visual Folder & File Pickers** – Choose **Browse folder / file (open window)** instead of typing long paths, with automatic CLI fallback on headless systems.
- **🛡️ Safe, Resumable & Private** – Confirms before every action, asks before overwriting, resumes cleanly after `Ctrl+C`, and keeps history local as atomic JSON.
- **🔄 Auto Update Prompt** – Quietly checks PyPI on launch with zero startup delay; press **`Enter`** when a newer release is available to upgrade right inside your terminal.
- **✨ Full-Width Live Dashboard** – Edge-to-edge hero banner with the **`180×180` Seed Sprite**, live **`YOUR WORKSPACE`** snapshot (free disk bar + highlighted **`[C] Clear`** history button), 3-second rotating tips, and an animated **Workflow flowchart**.

### At a Glance

| Menu Key | Tool | What It Does |
|---|---|---|
| `1` | **Download a video** | Gradient size bars, clip trim, subtitles, cover art & disk guard |
| `2` | **Download a playlist** | Specific ranges (`1-5, 8`), `001 - Title.ext` numbering & safe resume |
| `3` | **Extract audio (MP3)** | `128–320` kbps MP3, cover art, ID3 tags & post-playlist merge offer |
| `4` | **Batch download URLs** | Paste links or load `.txt`; validates, dedupes & tracks every result |
| `5` | **Resume & history** | Inspect past jobs, resume interrupted runs & retry failed items only |
| `6` | **Merge & compress media** | Merge MP3 folders (`loudnorm`) & shrink local MP3/MP4 files safely |
| `7` | **Settings & updates** | Defaults, 6 fallback mascots, animation/color toggles & dependency health |
| **`C`** | **Clear / delete history** | Highlighted amber shortcut — delete one entry or all *(files stay safe)* |
| `i` | **Info & credits** | Responsible use notice, privacy statement & open-source credits |
| `0` | **Exit** | Close cleanly with settings, history & partial files preserved |

---

## Usage

### How to Trim a Video Clip
Available inside Menu `1`, `2`, `3`, and `4`:

1. Paste your URL and pick **quality**, **container**, **filename**, and **destination folder**.
2. On the **Ready to go** screen, press **`2. Customize extras…`**.
3. Press **`Space`** (not just `Enter`) to toggle **`[x] 1) Trim clip (start → end)`**, then press **`Enter`**.
4. Enter start and end timestamps (e.g. `00:20` → `01:05`).
5. Confirm `Clip 00:20–01:05` appears in the summary, then press **`1. Start download now`**.

> Trimming uses FFmpeg (bundled via `imageio-ffmpeg`) and requires a seekable stream. If FFmpeg is unavailable, Chikoo warns you cleanly before starting.

### Keyboard Shortcuts

`1`–`7` jump &nbsp;·&nbsp; `↑ / ↓` navigate &nbsp;·&nbsp; `Enter` confirm &nbsp;·&nbsp; `Space` toggle extras / skip tracks &nbsp;·&nbsp; **`C` clear or delete history** &nbsp;·&nbsp; `Esc` back &nbsp;·&nbsp; `i` info & credits &nbsp;·&nbsp; `0` exit &nbsp;·&nbsp; `Ctrl+C` safely cancel/pause

### Command Cheat Sheet

| Command | Description |
|---|---|
| `chikoo` | Launch the full-width interactive dashboard |
| `chikoo --no-animation` | Static banner, static bars & plain progress output |
| `chikoo --no-color` | Disable terminal colors (also honors `NO_COLOR`) |
| `chikoo --debug` | Show scrubbed technical details when errors occur |
| `chikoo --help` | Show CLI flags and usage help |
| `chikoo --version` | Print installed version |
| `py -m chikoo --setup-path` | Add Python's `Scripts` folder to Windows User `PATH` (asks first) |
| `python -m chikoo` | Run as a Python module |

**Environment overrides:** `CHIKOO_COMPANION_BACKEND=sixel|halfblock|kitty|none` · `CHIKOO_NO_UPDATE_CHECK=1` · `NO_COLOR=1` · `CHIKOO_NO_ANIMATION=1`

### Fallback Text Mascots
On terminals without raster graphics support, pick a monospace companion in **Menu `7` → Progress mascot** (or **Random**):

| Mascot | Moving Frame | Waiting / Stalled |
|---|---|---|
| **Trotting Cat** *(default)* | `ฅ^•ﻌ•^ฅ` → `=^•ﻌ•^=` → `ヾ^•ﻌ•^` | `(=-ω-)z` |
| **Swimming Fish** | `><(((°>` → `><(((*>` → `><(((º>` | `><(((->` |
| **Flapping Bird** | `~(°v°)~` → `-(°^°)-` → `_(°v°)_` | `(•-•)` |
| **Hopping Bunny** | `(\_/)` → `(/_\)` → `(•.•)` | `(-.-)z` |
| **Cruising Turtle** | `~(__)o>` → `~[__]o>` → `~(__)•>` | `~(__)-z` |
| **Waddling Duck** | `>(.)__` → `>(•)__` → `>(o)__` | `>(-)zz` |

---

## Installation

Requires **Python 3.10+** (on Windows, tick **"Add python.exe to PATH"** during setup).

> **Need Python 3.10+ first?**
> - **Windows (PowerShell):** `winget install Python.Python.3.12`
> - **macOS:** `brew install python@3.12`
> - **Ubuntu / Debian:** `sudo apt update && sudo apt install python3 python3-pip python3-venv`

### Install via `pip` (Recommended)

```bash
pip install chikoo-cli
```

### Upgrade to `v0.3.1`

```bash
pip install --upgrade chikoo-cli
```

- **Windows (if `chikoo` or `pip` isn't on `PATH`):** `py -m pip install --upgrade chikoo-cli` followed by `py -m chikoo --setup-path`
- **Installed with `pipx`:** `pipx upgrade chikoo-cli`
- **Verify:** `chikoo --version`

### Install from Source (Development)

```bash
git clone https://github.com/Anand2k29/chikoo-cli.git
cd chikoo-cli
python -m venv .venv
```

Activate:
- **Windows (PowerShell):** `.\.venv\Scripts\Activate.ps1`
- **macOS / Linux:** `source .venv/bin/activate`

```bash
python -m pip install -e ".[dev]"
chikoo
```

---

## Safety & Privacy

- **Confirmations & overwrite guards** – Every download, merge, and compression summarizes its plan first and asks before overwriting files.
- **Safe cancellation** – `Ctrl+C` stops cleanly, keeps `.part` files and resume archives, and restores cursor/colors.
- **Filename & path safety** – Sanitizes Windows-illegal characters, reserved names (`CON`, `NUL`, ...), `..`, and long titles.
- **Local-first & private** – Zero telemetry, zero automatic cookie reading, zero credentials/tokens stored in logs.
- **Responsible use** – Built for media you own or are authorized to save; does not bypass DRM, paywalls, or access controls.
- **Bundled dependencies** – `yt-dlp[default]` (including `yt-dlp-ejs`) and `imageio-ffmpeg` install automatically; optional JS runtime (`deno` / `node` / `bun`) notes live in [docs/dependencies.md](docs/dependencies.md).

---

## Running Tests

```bash
ruff check src tests
pytest -v
```

Default unit tests mock `yt-dlp`, FFmpeg, and PyPI and make **zero network calls**.

---

## FAQ

<details>
<summary><b>Do I need to type long folder or file paths?</b></summary>
<br>
No. Choose <b>Browse folder / file (open window)</b> to pick visually using your OS dialog. On headless terminals without a display, Chikoo falls back cleanly to typed paths.
</details>

<details>
<summary><b>Why isn't the Sixel HD Seed Sprite showing in my terminal?</b></summary>
<br>
Native smooth pixel rendering requires a Sixel-capable terminal (Windows Terminal 1.22+, WezTerm, foot, xterm, mlterm, konsole). Older consoles automatically fall back to 24-bit half-blocks or classic monospace mascots. You can test Sixel explicitly with <code>CHIKOO_COMPANION_BACKEND=sixel</code>.
</details>

<details>
<summary><b>Why don't all videos show an estimated file size?</b></summary>
<br>
Chikoo only displays estimates when the source reports file sizes or bitrates/duration. It never guesses or fabricates numbers.
</details>

<details>
<summary><b>Does deleting history with <code>C</code> delete my downloaded files?</b></summary>
<br>
Never. Deleting one entry or clearing all history removes only the local job record — your media files remain safe on disk.
</details>

<details>
<summary><b>Does Chikoo work on macOS and Linux?</b></summary>
<br>
Yes — Windows, macOS, and Linux with Python 3.10+.
</details>

---

## Troubleshooting

<details>
<summary><b><code>chikoo</code> is "not recognized" on Windows</b></summary>
<br>
Run <code>py -m chikoo --setup-path</code>, confirm with <code>y</code>, and open a new terminal so <code>PATH</code> refreshes.
</details>

<details>
<summary><b>Download fails with HTTP 403 or extractor errors</b></summary>
<br>
Update <code>yt-dlp</code> (<code>python -m pip install --upgrade "yt-dlp[default]"</code>), ensure a JS runtime (<code>deno</code>, <code>node</code>, or <code>bun</code>) is available, or run <code>chikoo --debug</code> for scrubbed details. See <a href="docs/troubleshooting.md">docs/troubleshooting.md</a>.
</details>

<details>
<summary><b>Colors or animations look strange in an older console</b></summary>
<br>
Run <code>chikoo --no-animation --no-color</code>, or set <code>NO_COLOR=1</code> and <code>CHIKOO_NO_ANIMATION=1</code>.
</details>

---

## Credits

Chikoo is an independent open-source project built on top of great community libraries:

- [yt-dlp](https://github.com/yt-dlp/yt-dlp) — media extraction engine
- [Rich](https://github.com/Textualize/rich) — terminal panels, tables & live layout engine
- [Questionary](https://github.com/tmbo/questionary) & [prompt_toolkit](https://github.com/prompt-toolkit/python-prompt-toolkit) — keyboard-first prompts & live menus
- [Platformdirs](https://github.com/platformdirs/platformdirs) — cross-platform config & data directories
- [FFmpeg](https://ffmpeg.org/) (bundled via `imageio-ffmpeg`) — merging, trimming, normalization & compression

<sub>Chikoo is not affiliated with or endorsed by YouTube, Google, yt-dlp, or FFmpeg.</sub>

---

## Contributing

We warmly welcome bug reports, ideas, docs fixes, and pull requests!

- **[Open an issue or share an idea](https://github.com/Anand2k29/chikoo-cli/issues/new)**
- **Read [CONTRIBUTING.md](https://github.com/Anand2k29/chikoo-cli/blob/main/CONTRIBUTING.md)** for repository map, rules, PR checklist, review/merge policies, and release workflow
- **Release notes:** [CHANGELOG.md](CHANGELOG.md)

---

## Support the Project

<div align="center">

<a href="https://github.com/Anand2k29/chikoo-cli">
  <img src="https://raw.githubusercontent.com/Anand2k29/chikoo-cli/main/docs/assets/star-cta.svg" alt="Star Chikoo CLI on GitHub" width="320">
</a>

</div>

If Chikoo made downloading and mastering media easier, consider **[giving it a star on GitHub](https://github.com/Anand2k29/chikoo-cli)** — it helps others discover the project. Thank you!

---

## License

[MIT](https://github.com/Anand2k29/chikoo-cli/blob/main/LICENSE) — free to use, modify, and share.

<div align="center">

Made with ❤️ by [@Anand2k29](https://github.com/Anand2k29)

</div>
