<div align="center">

<p align="center">
  <img src="https://raw.githubusercontent.com/Anand2k29/chikoo-cli/main/docs/assets/chikoo-readme-banner.png"
       alt="Chikoo CLI - Video and Playlist Downloader"
       width="100%">
</p>

# Chikoo CLI — Sweetly Simple Video & Playlist Downloads

**Save videos, numbered playlists, and MP3 audio right from your terminal.**
Pick quality with **estimated file sizes**, choose where to save using a **native folder picker window**,
and resume interrupted downloads — all through a calm, numbered menu. No flags to memorize.

[![PyPI](https://img.shields.io/pypi/v/chikoo-cli?color=1faf9a&label=PyPI)](https://pypi.org/project/chikoo-cli/)
[![Python](https://img.shields.io/pypi/pyversions/chikoo-cli?color=1faf9a)](https://pypi.org/project/chikoo-cli/)
[![Downloads](https://img.shields.io/pypi/dm/chikoo-cli?color=1faf9a&label=downloads)](https://pypi.org/project/chikoo-cli/)
[![Tests](https://github.com/Anand2k29/chikoo-cli/actions/workflows/ci.yml/badge.svg)](https://github.com/Anand2k29/chikoo-cli/actions)
[![License: MIT](https://img.shields.io/badge/license-MIT-1faf9a.svg)](https://github.com/Anand2k29/chikoo-cli/blob/main/LICENSE)
[![Stars](https://img.shields.io/github/stars/Anand2k29/chikoo-cli?color=1faf9a)](https://github.com/Anand2k29/chikoo-cli/stargazers)
![Platforms](https://img.shields.io/badge/platform-Windows%20%7C%20macOS%20%7C%20Linux-1faf9a)
![Local-first](https://img.shields.io/badge/privacy-local--first-1faf9a)

<a href="#-install">Install</a> &nbsp;·&nbsp;
<a href="#-see-it-in-action">Demo</a> &nbsp;·&nbsp;
<a href="#-what-it-can-do">Features</a> &nbsp;·&nbsp;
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

> Official PyPI package: **[https://pypi.org/project/chikoo-cli/](https://pypi.org/project/chikoo-cli/)** (latest release in repo: `v0.2.0`)

That's it. A numbered menu opens — type a number (or use arrow keys), preview the video & estimated size, pick your folder, and confirm. No cryptic flags to learn.

---

## Why Chikoo?

<table>
<tr>
<td valign="top" width="33%">

### Guided & human-friendly
A numbered menu — press `1`–`7`, `i`, or `0`, or navigate with `↑ / ↓`, `Enter`, and `Esc`. Zero flag memorization required.

</td>
<td valign="top" width="33%">

### Visual folder picker
No typing long paths. Choose **Browse folder (open window)** to pick where your downloads go with your OS file dialog.

</td>
<td valign="top" width="33%">

### Honest size estimates
Before downloading, Chikoo shows **estimated file sizes per quality** (when reported by the source) and real progress, speed & ETA — never faked.

</td>
</tr>
<tr>
<td valign="top">

### Playlist-ready & resumable
Automatic `001 - Title.ext` numbering, optional playlist subfolders, skip-existing archives, and **retry failed items only**.

</td>
<td valign="top">

### Local-first & private
Settings, history, and resume archives stay on your computer as atomic JSON. No accounts, no tracking, no cookie scraping.

</td>
<td valign="top">

### Cross-platform & accessible
Works on Windows, macOS, and Linux with Python 3.10+, plus `--no-animation`, `--no-color`, `NO_COLOR`, non-TTY, and ASCII fallbacks.

</td>
</tr>
</table>

---

## See It in Action

<div align="center">

<img src="https://raw.githubusercontent.com/Anand2k29/chikoo-cli/main/docs/assets/chikoo-demo.gif" alt="Animated demo of Chikoo CLI: wordmark splash, numbered menu, quality selection with estimated sizes, and download progress" width="800">

<br>
<sub>Illustrative demo of the Chikoo CLI experience — splash, numbered menu, estimated sizes, and live progress.</sub>

</div>

<table>
<tr>
<td align="center" width="33%">
<strong>1. Paste a link</strong><br>
<sub>Single video, playlist, audio, or batch URLs</sub>
</td>
<td align="center" width="33%">
<strong>2. Preview &amp; pick</strong><br>
<sub>See resolutions, estimated sizes &amp; open a folder picker window</sub>
</td>
<td align="center" width="33%">
<strong>3. Download calmly</strong><br>
<sub>Real progress, safe Ctrl+C &amp; one-step resume</sub>
</td>
</tr>
</table>

<sub>Need to check responsible use or credits? Press <b><code>i</code></b> anytime from the main menu — keeping your startup screen clean and uncluttered.</sub>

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
> It asks for your confirmation and adds Python's `Scripts` folder to your **User PATH** so `chikoo` works in every new terminal. (Or just run `py -m chikoo` anytime — and `pipx install chikoo-cli` handles `PATH` automatically too.)

### Updating / Upgrading Chikoo

Already have Chikoo installed? Upgrade to the latest release from PyPI with one command:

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

Verify your updated version:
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

Activate the environment:
- **Windows (PowerShell):** `.\.venv\Scripts\Activate.ps1`
- **macOS / Linux:** `source .venv/bin/activate`

Then install in editable mode:
```bash
python -m pip install -e ".[dev]"
chikoo
```

</details>

---

## What It Can Do

| Menu | Tool | What it does |
|---|---|---|
| `1` | **Single video** | Previews title, source, duration & detected resolutions with estimated file sizes per quality |
| `2` | **Playlist** | Shows item count, adds `001 - Title.ext` / `01 - Title.ext` numbering, supports subfolders & resume |
| `3` | **Extract audio (MP3)** | Converts video/playlist audio to MP3 at `128`, `192`, `256`, or `320` kbps (FFmpeg bundled automatically) |
| `4` | **Batch URLs** | Paste multiple links or load a `.txt` file; validates, deduplicates & tracks every outcome |
| `5` | **Resume / history** | Inspect recent jobs, resume interrupted downloads, retry failed items only, or delete entries |
| `6` | **Merge MP3s into one file** | Combines songs sequentially from any folder (or after MP3 playlist download) with quality/size presets, gaps, `.tracklist.txt` & safe originals handling |
| `7` | **Settings & health** | Set default folder, quality, container, animation & colors; check optional dependencies |
| `i` | **Info & credits** | View responsible use notice, privacy statement & open-source credits |

---

## Command Cheat Sheet

| Command | Description |
|---|---|
| `chikoo` | Launch the interactive CLI with the brief wordmark animation |
| `chikoo --no-animation` | Static banner and plain progress output |
| `chikoo --no-color` | Disable terminal colors (also honors `NO_COLOR`) |
| `chikoo --debug` | Show scrubbed technical details when errors occur |
| `chikoo --help` | Show CLI flags and usage help |
| `chikoo --version` | Print installed version |
| `py -m chikoo --setup-path` | Add Python's `Scripts` folder to Windows User `PATH` (asks first) |
| `python -m chikoo` | Run as a Python module |

**Keyboard shortcuts:** `1`–`9` quick-select · `↑ / ↓` navigate · `Enter` confirm · `Esc` back · `i` info & credits · `0` exit · `Ctrl+C` safely cancel/pause.

---

## How Chikoo Keeps Things Safe

| Concern | How Chikoo handles it |
|---|---|
| Accidental downloads or overwrites | Shows a full confirmation summary before starting and skips existing files by default |
| Interrupted downloads | `Ctrl+C` stops safely, keeps partial `.part` files & archive state so you can resume from menu `5` |
| Tricky filenames & path traversal | Sanitizes Windows-illegal characters, reserved device names (`CON`, `NUL`, ...), `..`, and long titles |
| Privacy & credentials | Never reads browser cookies automatically, never stores passwords/tokens, scrubs secrets from logs |
| Legal boundaries | Does not bypass DRM, paywalls, or access controls |
| System modifications | Never installs external tools or modifies `PATH` without your consent |

### Chikoo vs. the alternatives

| | Raw CLI flags | One-off scripts | **Chikoo** |
|---|:---:|:---:|:---:|
| Numbered interactive menus | — | — | Yes |
| Native folder picker window | — | — | Yes |
| Estimated size per quality | manual lookup | usually not | Yes |
| Playlist numbering & resume | manual flags | easy to break | Yes |
| Honest progress, speed & ETA | varies | varies | Yes |
| Local-first history & retry | — | — | Yes |

---

## Optional External Tools

Chikoo automatically installs its Python dependencies — including **`yt-dlp[default]`** (with `yt-dlp-ejs`) and a **bundled FFmpeg binary** via `imageio-ffmpeg` — so merging 1080p+/4K MP4 and MP3 conversion work **out of the box** with just `pip install chikoo-cli`!

Open menu **`7` (Settings & dependency check)** anytime to see what's detected:
- **FFmpeg** — auto-detected from your system `PATH` first, or falls back to the wheel-bundled `imageio-ffmpeg` binary automatically.
- **JS runtime (Deno / Node.js / Bun)** — optional; recommended on some systems for current YouTube extraction support. See [docs/dependencies.md](docs/dependencies.md).

---

## FAQ

<details>
<summary><b>Does Chikoo work without typing folder paths?</b></summary>

<br>

Yes! When choosing a destination, select **`1. Browse folder (open window)`** to pick a folder visually using your OS file dialog. If you're on a headless terminal without a display, Chikoo gracefully falls back to Default / Current / manual path.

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
<summary><b>Is it free and legal to use?</b></summary>

<br>

Chikoo is free, open-source software under the [MIT License](https://github.com/Anand2k29/chikoo-cli/blob/main/LICENSE). Only download content you own, are authorized to download, or where the source/service permits it. Chikoo does not bypass DRM or access controls.

</details>

<details>
<summary><b>Does it work on macOS and Linux too?</b></summary>

<br>

Yes — Windows, macOS, and Linux with Python 3.10 or newer.

</details>

---

## Troubleshooting

<details>
<summary><b><code>chikoo</code> is "not recognized"</b></summary>

<br>

- On Windows, run `py -m chikoo` or ensure Python's `Scripts` folder is on your `PATH`.
- Close and reopen your terminal after installing so `PATH` refreshes.

</details>

<details>
<summary><b>MP3 extraction says FFmpeg is not detected</b></summary>

<br>

Install FFmpeg (see [docs/dependencies.md](docs/dependencies.md)) and restart your terminal.

</details>

<details>
<summary><b>Download fails with HTTP 403 or extractor errors</b></summary>

<br>

Update `yt-dlp` (`python -m pip install --upgrade "yt-dlp[default]"`), ensure a JS runtime (`deno`, `node`, or `bun`) is available, or run `chikoo --debug` to inspect scrubbed error details. See [docs/troubleshooting.md](docs/troubleshooting.md).

</details>

<details>
<summary><b>Colors or animations look strange in an old console</b></summary>

<br>

Run `chikoo --no-animation --no-color`, or set `NO_COLOR=1` and `CHIKOO_NO_ANIMATION=1`.

</details>

<details>
<summary><b>Update or uninstall</b></summary>

<br>

- **Update:** `pip install --upgrade chikoo-cli`
- **Uninstall:** `pip uninstall chikoo-cli`

</details>

---

## Credits

Chikoo is an independent open-source project built on top of great community libraries:

- [yt-dlp](https://github.com/yt-dlp/yt-dlp) — underlying media extraction engine
- [Rich](https://github.com/Textualize/rich) — terminal panels, tables, and live progress UI
- [Questionary](https://github.com/tmbo/questionary) — keyboard-first interactive prompts
- [Platformdirs](https://github.com/platformdirs/platformdirs) — cross-platform config & data directories
- [FFmpeg](https://ffmpeg.org/) & FFprobe — external media merging and audio conversion

<sub>Chikoo is not affiliated with or endorsed by YouTube, Google, yt-dlp, or FFmpeg.</sub>

---

## Contributing, Ideas & Suggestions

We are **open to suggestions, ideas, bug reports, and pull requests**!
Found a bug or have a great idea to make Chikoo even better?

- **[Report a bug or share an idea](https://github.com/Anand2k29/chikoo-cli/issues/new)**
- **Read [CONTRIBUTING.md](https://github.com/Anand2k29/chikoo-cli/blob/main/CONTRIBUTING.md)** for our rules, local setup, PR checklist, and review/merge process

```bash
git clone https://github.com/Anand2k29/chikoo-cli.git
cd chikoo-cli
pip install -e ".[dev]"
ruff check src tests
pytest
```

Default unit tests mock media extraction and make **zero network calls**. See [CHANGELOG.md](CHANGELOG.md) for release notes.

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
