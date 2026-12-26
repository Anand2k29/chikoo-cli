# Troubleshooting — Chikoo CLI

## `chikoo` command is not recognized
- Confirm your virtual environment is activated, or run `python -m chikoo`.
- On Windows, ensure Python's `Scripts` folder is on your `PATH`.

## MP3 option says FFmpeg is not detected
- Install FFmpeg (see [dependencies.md](dependencies.md)), then restart your terminal so `PATH` refreshes.

## Download fails with HTTP 403 or extractor errors
- Update `yt-dlp`: `python -m pip install --upgrade "yt-dlp[default]"`
- Ensure a JS runtime (`deno`, `node`, or `bun`) is installed and visible on `PATH`.
- Run `chikoo --debug` to view scrubbed technical error details.

## Terminal characters look garbled on Windows CMD
- Switch to Windows Terminal / PowerShell with UTF-8 encoding (`chcp 65001`), or pass `--no-animation`.
- Chikoo automatically falls back to ASCII wordmark art when the terminal encoding does not support Unicode box glyphs.

## Colors or animations interfere with scripts / accessibility
- Pass `--no-animation` and/or `--no-color`.
- Set environment variables `NO_COLOR=1` and/or `CHIKOO_NO_ANIMATION=1`.

## Interrupted downloads / resuming
- Partial `.part` files remain in your destination folder.
- Launch `chikoo` → option `5` (**Resume / recent downloads**) → select the job → choose **Resume / rerun job** or **Retry failed items only**.
