# Dependencies Guide — Chikoo CLI

Chikoo installs its **Python dependencies** automatically via `pip`:
- `yt-dlp` — media extraction and download engine
- `rich` — terminal rendering, tables, panels, and animated progress
- `questionary` — keyboard-first prompts (arrows, Enter, Esc, number shortcuts)
- `platformdirs` — cross-platform config, data, and Downloads paths

## External Executables (Not Installed Automatically)

Chikoo never silently downloads or modifies system PATH.

### FFmpeg & FFprobe
Needed to:
- Merge separate high-resolution video + audio streams (e.g. 1080p/4K MP4)
- Convert audio streams to MP3

Install commands:
- **Windows:** `winget install Gyan.FFmpeg`
- **macOS:** `brew install ffmpeg`
- **Debian / Ubuntu:** `sudo apt install ffmpeg`
- **Fedora:** `sudo dnf install ffmpeg`

Verify:
```bash
ffmpeg -version
ffprobe -version
```

### `yt-dlp-ejs` & Supported JavaScript Runtime
Current `yt-dlp` YouTube support may require `yt-dlp-ejs` and a supported JavaScript runtime (`deno`, `node`, or `bun`):

```bash
python -m pip install --upgrade "yt-dlp[default]"
```

- **Windows:** `winget install DenoLand.Deno` or `winget install OpenJS.NodeJS.LTS`
- **macOS:** `brew install deno` or `brew install node`
- **Linux:** Install Deno or Node.js LTS from your package manager

Open **Settings & dependency check** (option `6`) inside `chikoo` at any time to verify what is detected.
