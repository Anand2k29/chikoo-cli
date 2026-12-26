<div align="center">

<img src="docs/assets/chikoo-banner.svg" alt="Chikoo CLI — Sweetly simple video and playlist downloads" width="100%">

# Chikoo CLI — Sweetly Simple Video & Playlist Downloads

**Save videos, numbered playlists, and MP3 audio right from your terminal.**
Pick quality with **estimated file sizes**, choose where to save using a **native folder picker window**,
and resume interrupted downloads — all through a calm, numbered menu. No flags to memorize.

[![PyPI](https://img.shields.io/badge/PyPI-chikoo--cli-1faf9a?label=PyPI)](https://pypi.org/project/chikoo-cli/)
[![Python](https://img.shields.io/badge/Python-3.10%2B-1faf9a)](https://www.python.org/downloads/)
[![Tests](https://github.com/Anand2k29/chikoo-cli/actions/workflows/ci.yml/badge.svg)](https://github.com/Anand2k29/chikoo-cli/actions)
[![License: MIT](https://img.shields.io/badge/license-MIT-1faf9a.svg)](https://github.com/Anand2k29/chikoo-cli/blob/main/LICENSE)
[![Stars](https://img.shields.io/github/stars/Anand2k29/chikoo-cli?color=1faf9a)](https://github.com/Anand2k29/chikoo-cli/stargazers)
![Platforms](https://img.shields.io/badge/platform-Windows%20%7C%20macOS%20%7C%20Linux-1faf9a)
![Local-first](https://img.shields.io/badge/privacy-local--first-1faf9a)

<a href="#-install">Install</a> &nbsp;·&nbsp;
<a href="#-see-the-menu">Menu</a> &nbsp;·&nbsp;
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

That's it. A numbered menu opens — type a number (or use arrow keys), preview the video & estimated size, pick your folder, and confirm. No cryptic flags to learn.

---

## Why Chikoo?

<table>
<tr>
<td valign="top" width="33%">

### Guided & human-friendly
A numbered menu — press `1`–`6`, `i`, or `0`, or navigate with `↑ / ↓`, `Enter`, and `Esc`. Zero flag memorization required.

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

## See the Menu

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

Need to check responsible use or credits? Just press **`i`** from the main menu — keeping your startup screen clean and uncluttered.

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

> **Windows tip:** if `pip` or `chikoo` is "not recognized", run:
> ```powershell
> py -m pip install chikoo-cli
> py -m chikoo
> ```
> Like isolated installs? `pipx install chikoo-cli` works too.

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
| `3` | **Extract audio (MP3)** | Converts video/playlist audio to MP3 at `128`, `192`, `256`, or `320` kbps (requires FFmpeg) |
| `4` | **Batch URLs** | Paste multiple links or load a `.txt` file; validates, deduplicates & tracks every outcome |
| `5` | **Resume / history** | Inspect recent jobs, resume interrupted downloads, retry failed items only, or delete entries |
| `6` | **Settings & health** | Set default folder, quality, container, animation & colors; check optional dependencies |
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

Chikoo installs all Python dependencies automatically. Open menu **`6` (Settings & dependency check)** to see what is already installed on your machine:

- **FFmpeg & FFprobe** — needed for merging high-resolution streams (e.g. 1080p/4K MP4) and MP3 conversion:
  - **Windows:** `winget install Gyan.FFmpeg`
  - **macOS:** `brew install ffmpeg`
  - **Linux:** `sudo apt install ffmpeg` *(Debian/Ubuntu)* or `sudo dnf install ffmpeg` *(Fedora)*
- **`yt-dlp-ejs` & a JS runtime (Deno / Node.js / Bun)** — recommended for current YouTube extraction support. See [docs/dependencies.md](docs/dependencies.md).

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

## Contributing

Bug reports, ideas, and pull requests are welcome!
**[Report a bug or suggest a feature](https://github.com/Anand2k29/chikoo-cli/issues/new)**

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
  <img src="docs/assets/star-cta.svg" alt="Star Chikoo CLI on GitHub" width="320">
</a>

</div>

If Chikoo saved you time, **[give it a star on GitHub](https://github.com/Anand2k29/chikoo-cli)** — it's the easiest way to help others discover it!

## License

[MIT](https://github.com/Anand2k29/chikoo-cli/blob/main/LICENSE) — free to use, modify, and share.

<div align="center">

Made with ❤️ by [@Anand2k29](https://github.com/Anand2k29)

</div>
