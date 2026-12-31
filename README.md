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

Most media downloaders force you to either memorize dozens of cryptic command flags or install a heavy desktop app. Chikoo keeps everything fast, lightweight, and welcoming inside a single terminal command:

- **Zero flag memorization** — guided, numbered workflows with arrow keys, `Enter`, `Esc`, and quick shortcuts (`1`–`7`, `C`, `i`, `0`).
- **Full-width responsive UI** — stretches cleanly edge-to-edge on maximized terminals while gracefully collapsing on narrow windows and non-TTY pipes.
- **Honest metrics, never faked** — estimated file sizes per quality, download progress, speed, and ETA are shown strictly when reported by the source.
- **Visual OS pickers** — choose **Browse folder / file (open window)** to select destinations or local MP3/MP4 files visually instead of typing long paths.
- **Built-in local media studio** — merge folders of MP3s with volume normalization (`loudnorm`) and compress local MP3/MP4 files right inside the same app.
- **Safe & resumable** — confirms before starting, refuses silent overwrites, pauses cleanly on `Ctrl+C`, skips finished playlist items, and retries failed items only.
- **Private by default** — atomic local JSON settings/history, zero telemetry, zero automatic cookie reading, and zero silent network calls on startup.

### Chikoo at a Glance

| Capability | Raw CLI Flags | One-off Scripts | **Chikoo CLI** |
|---|:---:|:---:|:---:|
| Guided numbered menu & live flowchart | — | — | **Yes** |
| Animated raster companion (`Sixel HD`) | — | — | **Yes** |
| Animated gradient size bars per quality | manual lookup | rarely | **Yes** |
| Native OS folder & file picker window | — | — | **Yes** |
| Clip trim, subtitles & playlist ranges | manual flags | fragile | **Yes** |
| MP3 merge (`loudnorm`) + MP3/MP4 compress | separate commands | — | **Yes** |
| Local history, resume & retry failed | manual flags | — | **Yes** |

---

## What It Can Do

| Key | Tool | Summary |
|---|---|---|
| `1` | **Download a video** | Gradient size bars, **clip trim (`01:20–03:45`)**, **subtitles (`en`/`hi`/`auto`)**, cover art, clipboard auto-detect & disk guard |
| `2` | **Download a playlist** | **Specific item ranges (`1-5, 8`)**, `001 - Title.ext` numbering, optional subfolders & archive-backed resume |
| `3` | **Extract audio (MP3)** | `128` / `192` / `256` / `320` kbps MP3, **cover art & ID3 tags**, clip trim & optional post-playlist merge |
| `4` | **Batch download URLs** | Paste multiple links or load a `.txt` file; validates, deduplicates & tracks every outcome |
| `5` | **Resume & history** | Inspect recent jobs, resume interrupted runs, retry failed items only, or remove entries |
| `6` | **Merge & compress media** | Merge MP3 folders (**skip tracks**, gaps, **`loudnorm`**, `.tracklist.txt`), **compress local MP3** (`128`/`96`/`64k mono`) & **compress local MP4** (H.264 CRF `23`/`28`/`32`, never upscales) |
| `7` | **Settings & updates** | Default folder/quality/format, **6 fallback text mascots** (or random), animation/color toggles, dependency health & **manual PyPI update check** |
| **`C`** | **Clear / delete history** | Highlighted amber shortcut on the home screen — remove one entry or clear all history safely *(downloaded files stay untouched)* |
| `i` | **Info & credits** | Responsible use notice, privacy statement & open-source library credits |
| `0` | **Exit** | Close cleanly with settings, history, and partial downloads preserved |

---

## Feature Highlights

### Full-Width Studio Dashboard & `YOUR WORKSPACE`
On wide terminals (`≥ 112` columns), Chikoo renders a responsive two-column launch banner:
- **Left:** animated **`CHIKOO`** wordmark alongside the **`180×180` Seed Sprite**, tagline, and concise capability strip.
- **Right (`YOUR WORKSPACE`):** live snapshot of your default folder, quality/container/numbering defaults, **real free disk space bar**, saved job count with a highlighted **`[C] Clear`** shortcut, and active companion info.
- **Below:** a rotating **`✦ Tip:`** (updates every 3 seconds), grouped numbered menu (`MEDIA`, `STUDIO & LIBRARY`, `SYSTEM`), and a **live animated Workflow flowchart** that changes as you move across items `1`–`7`, `i`, and `0`.

### Smooth Gradient Quality Bars
When selecting video resolution, Chikoo animates proportional **Mint → Sea-Glass → Amber** gradient bars using cubic ease-out easing, sub-pixel half-step tips (`━` / `╸` / `─`), and a subtle shimmer across the highlighted option. Falls back cleanly to plain bars under `--no-animation`, `--no-color`, or non-TTY output.

### How to Trim a Video Clip
Available inside Menu `1`, `2`, `3`, and `4`:

1. Paste your URL and select **quality**, **container**, **filename**, and **destination folder**.
2. On the **Ready to go** screen, press **`2. Customize extras…`**.
3. Press **`Space`** (not just `Enter`) to toggle **`[x] 1) Trim clip (start → end)`**, then press **`Enter`**.
4. Enter start and end timestamps (for example `00:20` → `01:05`).
5. Confirm `Clip 00:20–01:05` is shown in the summary, then press **`1. Start download now`**.

> Trimming uses FFmpeg (bundled via `imageio-ffmpeg`) and requires a seekable stream. If FFmpeg is unavailable, Chikoo warns you cleanly before starting.

### Local Media Studio (Menu `6`)
1. **Merge MP3s into one file** — natural, date, or custom order; interactive track exclusion (`Space`), optional silence gaps, **`loudnorm`** volume normalization (`-14 LUFS`), `.tracklist.txt` timestamps, disk guard, and atomic output.
2. **Compress a local MP3 file** — `compact` (128k stereo), `saver` (96k stereo), or `voice` (64k mono), with duration-based size estimates and safe overwrite prompts.
3. **Compress a local MP4 video** — `balanced` (CRF 23), `compact` (CRF 28, cap 720p), or `tiny` (CRF 32, cap 480p), H.264 `yuv420p` + AAC + `+faststart`. **Never upscales** smaller videos.

All studio operations keep your original files intact by default and write atomically via temporary files.

### Fallback Text Mascots
On terminals without raster graphics support, pick your preferred monospace companion in **Menu `7` → Progress mascot** (or **Random**):

| Mascot | Moving Frame | Waiting / Stalled |
|---|---|---|
| **Trotting Cat** *(default)* | `ฅ^•ﻌ•^ฅ` → `=^•ﻌ•^=` → `ヾ^•ﻌ•^` | `(=-ω-)z` |
| **Swimming Fish** | `><(((°>` → `><(((*>` → `><(((º>` | `><(((->` |
| **Flapping Bird** | `~(°v°)~` → `-(°^°)-` → `_(°v°)_` | `(•-•)` |
| **Hopping Bunny** | `(\_/)` → `(/_\)` → `(•.•)` | `(-.-)z` |
| **Cruising Turtle** | `~(__)o>` → `~[__]o>` → `~(__)•>` | `~(__)-z` |
| **Waddling Duck** | `>(.)__` → `>(•)__` → `>(o)__` | `>(-)zz` |

---

## Install & Upgrade

Requires **Python 3.10+** (on Windows, check **"Add python.exe to PATH"** during installation).

> **Need Python 3.10+ first?**
> - **Windows (PowerShell):** `winget install Python.Python.3.12`
> - **macOS:** `brew install python@3.12`
> - **Ubuntu / Debian:** `sudo apt update && sudo apt install python3 python3-pip python3-venv`

### Install from PyPI

```bash
pip install chikoo-cli
chikoo
```

> **Windows PATH tip:** if `pip` warns that `Scripts` is *"not on PATH"* (so `chikoo` is "not recognized"), run:
> ```powershell
> py -m chikoo --setup-path
> ```
> It asks for confirmation, adds Python's `Scripts` folder to your **User PATH**, and works in every new terminal. (`pipx install chikoo-cli` also handles `PATH` automatically.)

### Upgrade to `v0.3.1`

| Method | Command |
|---|---|
| Standard (`pip`) | `pip install --upgrade chikoo-cli` |
| Windows (if `pip` / `chikoo` isn't on `PATH`) | `py -m pip install --upgrade chikoo-cli` |
| Installed with `pipx` | `pipx upgrade chikoo-cli` |

Verify your version:
```bash
chikoo --version
```

<details>
<summary><b>Install from source (for contributors)</b></summary>

<br>

```bash
git clone https://github.com/Anand2k29/chikoo-cli.git
cd chikoo-cli
python -m venv .venv
```

Activate your environment:
- **Windows (PowerShell):** `.\.venv\Scripts\Activate.ps1`
- **macOS / Linux:** `source .venv/bin/activate`

Install editable with dev tools:
```bash
python -m pip install -e ".[dev]"
chikoo
```

</details>

---

## Command Cheat Sheet

| Command | Description |
|---|---|
| `chikoo` | Launch the full-width interactive dashboard |
| `chikoo --no-animation` | Static banner, static bars, and plain progress output |
| `chikoo --no-color` | Disable terminal colors (also honors `NO_COLOR`) |
| `chikoo --debug` | Show scrubbed technical details when errors occur |
| `chikoo --help` | Show CLI flags and usage help |
| `chikoo --version` | Print installed version |
| `py -m chikoo --setup-path` | Add Python's `Scripts` folder to Windows User `PATH` (asks first) |
| `python -m chikoo` | Run as a Python module |

**Keyboard shortcuts:** `1`–`7` jump · `↑ / ↓` move · `Enter` confirm · `Space` toggle extras / skip tracks · **`C` clear or delete history** · `Esc` back · `i` info & credits · `0` exit · `Ctrl+C` safely pause/cancel.

**Optional backend override:** set `CHIKOO_COMPANION_BACKEND=sixel|halfblock|kitty|none` to force a specific companion renderer.

---

## Safety, Privacy & Bundled Tools

| Area | How Chikoo handles it |
|---|---|
| **Confirmations & overwrites** | Summarizes every download/merge/compression plan and asks before overwriting existing files |
| **Safe cancellation** | `Ctrl+C` stops cleanly, keeps `.part` files & archive state for resume, and restores cursor/colors |
| **Filename & path safety** | Sanitizes Windows-illegal characters, reserved names (`CON`, `NUL`, ...), `..`, and long titles |
| **Local-first privacy** | Never auto-reads browser cookies, never collects telemetry, never stores secrets/tokens in logs |
| **Legal boundaries** | Intended for media you own or are authorized to download; no DRM or paywall bypass |
| **System boundaries** | Never installs global tools or modifies system `PATH` without explicit consent |

Chikoo declares **`yt-dlp[default]`** (including `yt-dlp-ejs`) and **`imageio-ffmpeg`** as package dependencies, so FFmpeg is bundled out of the box. Open **Menu `7` (Settings & updates)** anytime to inspect detected FFmpeg, Python, `yt-dlp`, and optional JS runtime (`deno` / `node` / `bun`). See [docs/dependencies.md](docs/dependencies.md).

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
Update <code>yt-dlp</code> (<code>python -m pip install --upgrade "yt-dlp[default]"</code>), make sure a JS runtime (<code>deno</code>, <code>node</code>, or <code>bun</code>) is available, or run <code>chikoo --debug</code> for scrubbed details. See <a href="docs/troubleshooting.md">docs/troubleshooting.md</a>.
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
- [Rich](https://github.com/Textualize/rich) — terminal panels, tables, and live layout engine
- [Questionary](https://github.com/tmbo/questionary) & [prompt_toolkit](https://github.com/prompt-toolkit/python-prompt-toolkit) — keyboard-first prompts & live menus
- [Platformdirs](https://github.com/platformdirs/platformdirs) — cross-platform config & data directories
- [FFmpeg](https://ffmpeg.org/) (bundled via `imageio-ffmpeg`) — merging, trimming, normalization & compression

<sub>Chikoo is not affiliated with or endorsed by YouTube, Google, yt-dlp, or FFmpeg.</sub>

---

## Contributing

Bug reports, feature ideas, docs improvements, and pull requests are warmly welcome!

- **[Open an issue or share an idea](https://github.com/Anand2k29/chikoo-cli/issues/new)**
- **Read [CONTRIBUTING.md](https://github.com/Anand2k29/chikoo-cli/blob/main/CONTRIBUTING.md)** for architecture boundaries, rules, PR checklist, review/merge policies, and release workflow
- **Release notes:** see [CHANGELOG.md](CHANGELOG.md)

```bash
ruff check src tests
pytest
```

Default unit tests mock `yt-dlp` and FFmpeg and make **zero network calls**.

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
