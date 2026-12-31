<div align="center">

<p align="center">
  <img src="https://raw.githubusercontent.com/Anand2k29/chikoo-cli/main/docs/assets/chikoo-readme-banner.png"
       alt="Chikoo CLI - Download, trim, caption and master media"
       width="100%">
</p>

# Chikoo CLI — Download, Trim, Caption & Master Media

**Download, trim, caption & master media — right from your terminal.**

Featuring a **full-width responsive studio dashboard**, the animated **Chikoo Seed Sprite** companion (native **Sixel HD** pixel graphics on Windows Terminal 1.22+ & modern terminals), a **live animated workflow flowchart**, **gradient size bars**, a **native folder/file picker**, and **local MP3/MP4 studio tools** — zero flag memorization required.

[![PyPI](https://img.shields.io/pypi/v/chikoo-cli?color=1faf9a&label=PyPI)](https://pypi.org/project/chikoo-cli/)
[![Python](https://img.shields.io/pypi/pyversions/chikoo-cli?color=1faf9a)](https://pypi.org/project/chikoo-cli/)
[![Downloads](https://img.shields.io/pypi/dm/chikoo-cli?color=1faf9a&label=downloads)](https://pypi.org/project/chikoo-cli/)
[![Tests](https://github.com/Anand2k29/chikoo-cli/actions/workflows/ci.yml/badge.svg)](https://github.com/Anand2k29/chikoo-cli/actions)
[![License: MIT](https://img.shields.io/badge/license-MIT-1faf9a.svg)](https://github.com/Anand2k29/chikoo-cli/blob/main/LICENSE)
[![Stars](https://github.com/Anand2k29/chikoo-cli/stargazers)](https://github.com/Anand2k29/chikoo-cli/stargazers)
![Platforms](https://img.shields.io/badge/platform-Windows%20%7C%20macOS%20%7C%20Linux-1faf9a)
![Local-first](https://img.shields.io/badge/privacy-local--first-1faf9a)

<a href="#-install">Install</a> &nbsp;·&nbsp;
<a href="#-meet-the-chikoo-seed-sprite">Mascot</a> &nbsp;·&nbsp;
<a href="#-what-it-can-do">Features</a> &nbsp;·&nbsp;
<a href="#-how-to-trim-a-video-clip">Clip Trim</a> &nbsp;·&nbsp;
<a href="#-command-cheat-sheet">Commands</a> &nbsp;·&nbsp;
<a href="#-how-chikoo-keeps-things-safe">Safety</a> &nbsp;·&nbsp;
<a href="#-faq">FAQ</a> &nbsp;·&nbsp;
<a href="#-troubleshooting">Troubleshooting</a> &nbsp;·&nbsp;
<a href="#-contributing">Contribute</a>

</div>

```text
pip install chikoo-cli
chikoo
```

> Official PyPI package: **[https://pypi.org/project/chikoo-cli/](https://pypi.org/project/chikoo-cli/)** (current release: `v0.3.0`)

---

## Meet the Chikoo Seed Sprite

<table>
<tr>
<td align="center" width="32%">
<img src="https://raw.githubusercontent.com/Anand2k29/chikoo-cli/main/docs/assets/chikoo-seed-sprite.gif"
     alt="Animated Chikoo Seed Sprite companion"
     width="180">
<br>
<sub><b>Chikoo Seed Sprite</b> — animated companion</sub>
</td>
<td valign="middle">

Chikoo's original mascot lives right inside your terminal — greeting you beside the **`CHIKOO`** hero wordmark on startup (`180×180` Sixel HD) and animating smoothly through every download, merge, and compression (`144×144` Sixel HD with flicker-free DEC synchronized output):

- **Initializing** — pops cheerfully out of a cracked chikoo shell
- **Downloading** — gentle breathing & cozy idle pose
- **Progressing** — hops alongside your real progress bar
- **Almost complete** — peeks excitedly near the finish line
- **Complete** — joyful mid-air celebration jump with glowing mint leaves
- **Paused / error** — peaceful resting nap *(never hides error text)*

<br>
<sub>Runs cleanly with <b>zero new runtime dependencies</b>. Automatically falls back to 24-bit half-blocks, 6 classic monospace mascots (Cat, Fish, Bird, Bunny, Turtle, Duck), or plain text on unsupported/non-TTY terminals.</sub>

</td>
</tr>
</table>

<details>
<summary><b>View all 6 Chikoo Seed Sprite poses (sprite sheet)</b></summary>
<br>
<p align="center">
  <img src="https://raw.githubusercontent.com/Anand2k29/chikoo-cli/main/docs/assets/chikoo-seed-sprite-sheet.png"
       alt="Chikoo Seed Sprite 6-pose sprite sheet"
       width="680">
</p>
</details>

---

## Why Chikoo?

<table>
<tr>
<td valign="top" width="33%">

### Full-width studio dashboard
Expands edge-to-edge on maximized terminals with a centered **`CHIKOO`** wordmark, live **`YOUR WORKSPACE`** snapshot (save path, defaults, real free disk space, **`[C] Clear`** history button), 3-second rotating tips, and a **live animated Workflow flowchart**.

</td>
<td valign="top" width="33%">

### Smooth gradient size bars
Before downloading, the quality picker animates proportional **Mint → Sea-Glass → Amber** size bars with honest estimated file sizes per resolution (when reported by the source) and real progress, speed & ETA — never faked.

</td>
<td valign="top" width="33%">

### Visual pickers & zero flags
No typing long paths. Choose **Browse folder / file (open window)** to pick destinations or local MP3/MP4 files using your OS file dialog, or press `1`–`7`, `C`, `i`, `0` directly.

</td>
</tr>
<tr>
<td valign="top">

### Playlist-ready & resumable
Pick specific ranges (`1-5, 8`), automatic `001 - Title.ext` numbering, optional playlist subfolders, archive-backed skip-existing, and **retry failed items only**.

</td>
<td valign="top">

### Local-first & private
Settings, history, and resume archives stay on your computer as atomic JSON. No accounts, no tracking, no cookie scraping, zero silent network calls on launch.

</td>
<td valign="top">

### Cross-platform & accessible
Works on Windows, macOS, and Linux with Python 3.10+, plus `--no-animation`, `--no-color`, `NO_COLOR`, non-TTY, and ASCII fallbacks.

</td>
</tr>
</table>

---

## What It Can Do

| Menu | Tool | What it does |
|---|---|---|
| `1` | **Download a video** | Animated gradient size bars, **clip trim (`01:20–03:45`)**, **subtitles (`en`/`hi`/`auto`)**, cover art, clipboard auto-detect & disk guard |
| `2` | **Download a playlist** | **Pick specific items (`1-5, 8`)**, `001 - Title.ext` numbering, trim/subs/tags, subfolders & archive resume |
| `3` | **Extract audio (MP3)** | `128`/`192`/`256`/`320` kbps MP3, **cover art & ID3 tags**, clip trim, FFmpeg bundled & post-playlist merge offer |
| `4` | **Batch download URLs** | Paste multiple links or load a `.txt` file; validates, deduplicates & tracks every outcome |
| `5` | **Resume & history** | Inspect recent jobs, resume interrupted downloads, retry failed items only, or delete entries |
| `6` | **Merge & compress media** | Merge any folder of MP3s (**skip tracks**, gaps, **`loudnorm`**, `.tracklist.txt`), **compress local MP3** (`128`/`96`/`64k mono`) & **compress local MP4** (H.264 CRF `23`/`28`/`32`, never upscales) |
| `7` | **Settings & updates** | Default folder/quality/format, **6 fallback text mascots** (or random), animation/color toggles, dependency health & **manual PyPI update check** |
| `C` | **Clear / delete history** | Highlighted amber shortcut on the home screen — delete one saved entry or clear all history safely *(downloaded files stay untouched)* |
| `i` | **Info & credits** | Responsible use notice, privacy statement & open-source credits |

---

## How to Trim a Video Clip

Clip trimming is available inside Menu `1`, `2`, `3`, and `4`:

1. Paste your video URL and choose quality, container, filename, and destination folder.
2. On the **Ready to go** screen, press **`2. Customize extras…`**.
3. Press **`Space`** (not just `Enter`) to toggle **`[x] 1) Trim clip (start → end)`**, then press **`Enter`**.
4. Enter start and end timestamps (e.g. `00:20` → `01:05`).
5. Confirm `Clip 00:20–01:05` appears in the summary, then press **`1. Start download now`**.

<sub>Requires FFmpeg (bundled automatically via <code>imageio-ffmpeg</code>) and a seekable stream.</sub>

---

## Fallback Text Mascots

On terminals without raster graphics support, pick your favorite fixed-width monospace companion in **Menu `7` → Progress mascot** (or **Random**):

| Mascot | Moving Frame | Waiting / Stalled |
|---|---|---|
| **Trotting Cat** *(default)* | `ฅ^•ﻌ•^ฅ` → `=^•ﻌ•^=` → `ヾ^•ﻌ•^` | `(=-ω-)z` |
| **Swimming Fish** | `><(((°>` → `><(((*>` → `><(((º>` | `><(((->` |
| **Flapping Bird** | `~(°v°)~` → `-(°^°)-` → `_(°v°)_` | `(•-•)` |
| **Hopping Bunny** | `(\_/)` → `(/_\)` → `(•.•)` | `(-.-)z` |
| **Cruising Turtle** | `~(__)o>` → `~[__]o>` → `~(__)•>` | `~(__)-z` |
| **Waddling Duck** | `>(.)__` → `>(•)__` → `>(o)__` | `>(-)zz` |

---

## Install

You need [Python 3.10+](https://www.python.org/downloads/) (on Windows, tick **"Add python.exe to PATH"** during setup).

> **Don't have Python 3.10+ yet?** Install it in one line, then restart your terminal:
> - **Windows (PowerShell):** `winget install Python.Python.3.12`
> - **macOS:** `brew install python@3.12`
> - **Ubuntu / Debian:** `sudo apt update && sudo apt install python3 python3-pip python3-venv`

### Option 1 — pip (recommended)

```bash
pip install chikoo-cli
chikoo
```

> **Windows tip:** if `pip` warns that `Scripts` is *"not on PATH"* (so `chikoo` is "not recognized"), run:
> ```powershell
> py -m chikoo --setup-path
> ```
> It asks for your confirmation and adds Python's `Scripts` folder to your **User PATH** so `chikoo` works in every new terminal. (Or use `pipx install chikoo-cli`, which manages `PATH` automatically.)

### Upgrading to `v0.3.0`

- **Standard (`pip`):**
  ```bash
  pip install --upgrade chikoo-cli
  ```
- **Windows (if `pip` or `chikoo` isn't on `PATH`):**
  ```powershell
  py -m pip install --upgrade chikoo-cli
  py -m chikoo --setup-path
  ```
- **If installed with `pipx`:**
  ```bash
  pipx upgrade chikoo-cli
  ```

Verify your version:
```bash
chikoo --version
```

<details>
<summary><b>Option 2 — Install from source (for contributors)</b></summary>

<br>

```bash
git clone https://github.com/Anand2k29/chikoo-cli.git
cd chikoo-cli
python -m venv .venv
```

Activate:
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

**Keyboard shortcuts:** `1`–`7` quick jump · `↑ / ↓` navigate · `Enter` confirm · `Space` toggle extras/tracks · **`C` clear/delete history** · `Esc` back · `i` info & credits · `0` exit · `Ctrl+C` safely cancel/pause.

**Companion backend override (optional):** set `CHIKOO_COMPANION_BACKEND=sixel|halfblock|kitty|none` if you want to test or force a specific renderer.

---

## How Chikoo Keeps Things Safe

| Concern | How Chikoo handles it |
|---|---|
| Accidental downloads or overwrites | Shows a full confirmation summary before starting and asks before overwriting existing files |
| Interrupted downloads | `Ctrl+C` stops safely, keeps partial `.part` files & archive state so you can resume from menu `5` |
| Tricky filenames & path traversal | Sanitizes Windows-illegal characters, reserved device names (`CON`, `NUL`, ...), `..`, and long titles |
| Privacy & credentials | Never reads browser cookies automatically, never stores passwords/tokens, scrubs secrets from logs |
| Legal boundaries | Does not bypass DRM, paywalls, or access controls |
| System modifications | Never installs external tools or modifies `PATH` without your consent |

---

## Optional External Tools

Chikoo automatically installs its Python dependencies — including **`yt-dlp[default]`** (with `yt-dlp-ejs`) and a **bundled FFmpeg binary** via `imageio-ffmpeg` — so merging 1080p+/4K MP4, trimming clips, MP3 conversion, MP3 merging, and local MP3/MP4 compression work **out of the box** with just `pip install chikoo-cli`.

Open menu **`7` (Settings & updates)** anytime to check:
- **FFmpeg** — auto-detected from your system `PATH` first, or falls back to the wheel-bundled `imageio-ffmpeg` binary automatically.
- **JS runtime (Deno / Node.js / Bun)** — optional; recommended on some systems for current YouTube extraction support. See [docs/dependencies.md](docs/dependencies.md).

---

## FAQ

<details>
<summary><b>Does Chikoo work without typing folder paths?</b></summary>
<br>
Yes! When choosing a destination or local MP3/MP4 file, pick <b>Browse folder / file (open window)</b> to select visually using your OS file dialog. On headless terminals without a display, Chikoo gracefully falls back to typed paths.
</details>

<details>
<summary><b>Why doesn't the Chikoo Seed Sprite show in my terminal?</b></summary>
<br>
Native smooth pixels require a Sixel-capable terminal (Windows Terminal 1.22+, WezTerm, foot, xterm, mlterm, konsole). Older consoles automatically fall back to 24-bit half-blocks or classic monospace mascots. You can also test forcing Sixel with <code>CHIKOO_COMPANION_BACKEND=sixel</code>.
</details>

<details>
<summary><b>Why doesn't every video show an estimated file size?</b></summary>
<br>
Chikoo only shows estimated sizes when the source actually reports file sizes or bitrates/duration. It never invents or guesses fake numbers.
</details>

<details>
<summary><b>Will Chikoo read my browser cookies or upload my history?</b></summary>
<br>
No. Chikoo never reads browser cookies automatically and sends no telemetry or history anywhere. All settings, history, and resume archives stay locally on your device.
</details>

<details>
<summary><b>Does deleting history delete my downloaded files?</b></summary>
<br>
Never. Pressing <b><code>C</code></b> (or deleting entries in Menu <code>5</code>) removes only the local job record — your downloaded media files stay untouched.
</details>

---

## Troubleshooting

<details>
<summary><b><code>chikoo</code> is "not recognized"</b></summary>
<br>
On Windows, run <code>py -m chikoo --setup-path</code> and reopen your terminal so <code>PATH</code> refreshes.
</details>

<details>
<summary><b>Download fails with HTTP 403 or extractor errors</b></summary>
<br>
Update <code>yt-dlp</code> (<code>python -m pip install --upgrade "yt-dlp[default]"</code>), ensure a JS runtime (<code>deno</code>, <code>node</code>, or <code>bun</code>) is available, or run <code>chikoo --debug</code> to inspect scrubbed error details. See <a href="docs/troubleshooting.md">docs/troubleshooting.md</a>.
</details>

<details>
<summary><b>Colors or animations look strange in an old console</b></summary>
<br>
Run <code>chikoo --no-animation --no-color</code>, or set <code>NO_COLOR=1</code> and <code>CHIKOO_NO_ANIMATION=1</code>.
</details>

---

## Credits

Chikoo is an independent open-source project built on top of great community libraries:

- [yt-dlp](https://github.com/yt-dlp/yt-dlp) — underlying media extraction engine
- [Rich](https://github.com/Textualize/rich) — terminal panels, tables, and live layout engine
- [Questionary](https://github.com/tmbo/questionary) & [prompt_toolkit](https://github.com/prompt-toolkit/python-prompt-toolkit) — keyboard-first prompts & live menus
- [Platformdirs](https://github.com/platformdirs/platformdirs) — cross-platform config & data directories
- [FFmpeg](https://ffmpeg.org/) (bundled via `imageio-ffmpeg`) — media merging, trimming, normalization & compression

<sub>Chikoo is not affiliated with or endorsed by YouTube, Google, yt-dlp, or FFmpeg.</sub>

---

## Contributing, Ideas & Suggestions

We are **open to suggestions, ideas, bug reports, and pull requests**!

- **[Report a bug or share an idea](https://github.com/Anand2k29/chikoo-cli/issues/new)**
- **Read [CONTRIBUTING.md](https://github.com/Anand2k29/chikoo-cli/blob/main/CONTRIBUTING.md)** for setup, rules, PR checklist, and review/merge process

```bash
git clone https://github.com/Anand2k29/chikoo-cli.git
cd chikoo-cli
pip install -e ".[dev]"
ruff check src tests
pytest
```

Default unit tests make **zero network calls**. See [CHANGELOG.md](CHANGELOG.md) for release notes.

## Support the Project

<div align="center">

<a href="https://github.com/Anand2k29/chikoo-cli">
  <img src="https://raw.githubusercontent.com/Anand2k29/chikoo-cli/main/docs/assets/star-cta.svg" alt="Star Chikoo CLI on GitHub" width="320">
</a>

</div>

If Chikoo made your downloads a little sweeter and easier, would you consider **[giving it a star on GitHub](https://github.com/Anand2k29/chikoo-cli)**? It truly means a lot and helps other people discover the project. Thank you!

## License

[MIT](https://github.com/Anand2k29/chikoo-cli/blob/main/LICENSE) — free to use, modify, and share.

<div align="center">

Made with ❤️ by [@Anand2k29](https://github.com/Anand2k29)

</div>
