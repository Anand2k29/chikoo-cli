# Contributing to Chikoo CLI

Thank you for helping make **Chikoo CLI** better! We warmly welcome **bug reports, feature ideas, documentation fixes, UI polish, and pull requests**.

---

## 1. Reporting Bugs & Sharing Ideas

Before opening an issue, please search existing [GitHub Issues](https://github.com/Anand2k29/chikoo-cli/issues) to avoid duplicates.

- **Bug report:** include your OS (Windows / macOS / Linux), terminal (Windows Terminal, PowerShell, CMD, macOS Terminal, etc.), Python version, `chikoo --version`, steps to reproduce, and scrubbed output from `chikoo --debug`.
- **Feature idea / suggestion:** describe the user problem, proposed terminal UX (Chikoo is CLI-only and beginner-friendly), and any trade-offs.

> **Security & Privacy Policy:** Never post API tokens, cookies, passwords, `.pypirc` contents, or private URLs in public issues or pull requests. To report a security vulnerability privately, contact the maintainer directly via GitHub rather than opening a public issue.

---

## 2. Repository Map

Keep changes inside the right layer:

| Path | Responsibility | Rules |
|---|---|---|
| `src/chikoo/cli.py` | Interactive controller & CLI entry point | Lazy heavy imports; consent before consequential actions |
| `src/chikoo/core/` | Headless engines (`downloader`, `options`, `audio_merge`, `media_compress`, `metadata`, `jobs`, `dependencies`, `updates`, `errors`) | **UI-free** — no `rich`, `questionary`, or `prompt_toolkit` imports |
| `src/chikoo/ui/` | Theme, hero banner, menus, prompts, progress renderer, monospace mascots | Must honor `--no-animation`, `--no-color`, `NO_COLOR`, and non-TTY fallbacks |
| `src/chikoo/ui/companion/` | Isolated raster companion (`capabilities`, `state`, `assets`, `backends`, `controller`) | Zero blocking sleeps in download callbacks; zero new runtime deps without discussion |
| `src/chikoo/assets/chikoo_sprite/` | Pre-baked raster packs (`frames.bin.gz`, `sixel_hd.json.gz`, `hero_sixel.txt.gz`, `manifest.json`, GIF) | Keep packs compact and verified in `pyproject.toml` `package-data` |
| `src/chikoo/storage/` | Atomic local JSON settings & history (`platformdirs`) | Versioned schemas; never store secrets or cookies |
| `src/chikoo/platform/` | Cross-platform OS helpers & filename sanitization | Prevent path traversal, reserved Windows device names, and unsafe shell strings |
| `tests/` | Offline unit & regression test suite | Mock `yt-dlp`, FFmpeg, and network calls in default tests |

---

## 3. Local Development Setup

Requires **Python 3.10+**.

```bash
git clone https://github.com/Anand2k29/chikoo-cli.git
cd chikoo-cli
python -m venv .venv
```

Activate the virtual environment:
- **Windows (PowerShell):** `.\.venv\Scripts\Activate.ps1`
- **macOS / Linux:** `source .venv/bin/activate`

Install editable with dev tools:
```bash
python -m pip install -e ".[dev]"
```

Run quality checks before committing:
```bash
ruff check src tests
pytest -v
```

---

## 4. Core Rules & Engineering Policies

Every pull request must follow these non-negotiable standards:

1. **CLI-only & keyboard-first** — no desktop GUI, web UI, browser extension, or remote backend. Preserve numbered menus (`1`–`7`, `C`, `i`, `0`), arrow keys, `Enter`, `Space`, and `Esc`.
2. **Honest UX** — never fabricate download percentages, speeds, ETAs, or estimated file sizes. Show `—` or omit unavailable values.
3. **Consent before consequential actions** — always confirm before downloading, overwriting existing files, modifying persistent defaults, clearing history, or changing `PATH` / installing external tools.
4. **Local-first & private** — no telemetry, no remote history storage, no automatic reading of browser cookies or credentials, and scrub secrets from all logs/errors.
5. **Legal & safety boundaries** — no DRM circumvention, paywall bypass, or access-control bypass features.
6. **Subprocess safety** — never construct shell command strings; always pass argument lists to `subprocess` (`shell=False`).
7. **Atomic file handling** — write JSON settings/history and studio media outputs (`audio_merge`, `media_compress`) to temp files first and replace atomically. Clean up temp files on error or `Ctrl+C`.
8. **Low-latency animation** — never sleep inside download hooks/callbacks, never decode GIFs per frame at runtime, never run blocking terminal queries repeatedly, and always restore cursor/color state on exit.
9. **Responsive layouts** — support both narrow/80-column terminals and wide/maximized windows without overflowing borders or breaking ASCII/non-TTY output.
10. **Offline default tests** — default `pytest` runs must never require internet access or live third-party URLs.
11. **Clean commits** — never commit `.env`, `.pypirc`, API tokens, `history.json`, `settings.json`, downloaded media, or unrelated scratch/local-only files.

---

## 5. Branching, Commit Style & Scope

1. **Fork** the repository and branch from `main`:
   - `feat/<short-name>` — new features
   - `fix/<short-name>` — bug fixes
   - `ui/<short-name>` — terminal UI/animation polish
   - `docs/<short-name>` — documentation updates
   - `refactor/<short-name>` — cleanup without behavior changes
2. Keep each PR focused on **one clear change**. Avoid mixing unrelated refactors with feature work.
3. Use clear, imperative commit messages (e.g., `fix: use job_id when deleting a single history entry`).

---

## 6. Pull Request Checklist

Before requesting review, verify every item:

- [ ] Branch is up to date with `main`
- [ ] Focused scope — no unrelated files or unrequested refactors
- [ ] `ruff check src tests` passes with zero errors
- [ ] `pytest` passes (new tests added for new behavior or bug fixes)
- [ ] Core modules in `src/chikoo/core/` remain UI-free
- [ ] Animations respect `--no-animation`, `--no-color`, `NO_COLOR`, and non-TTY output
- [ ] `README.md`, `CHANGELOG.md`, or `docs/` updated if user-facing behavior changed
- [ ] No secrets, tokens, downloaded media, or local-only files included
- [ ] PR description explains **what changed**, **why**, and **exact commands/tests run**

---

## 7. Review, Merge & Release Policy

1. **Automated CI** runs Ruff and pytest on **Ubuntu (Python 3.10–3.13)**, **Windows (Python 3.12)**, and **macOS (Python 3.12)**.
2. **Maintainer review** evaluates correctness, UX clarity, safety guardrails, startup latency impact, and test coverage.
3. **Revisions** — push follow-up commits to the same branch and reply on review comments.
4. **Merge** — once CI is green and review is approved, PRs are merged into `main` via **Squash and Merge** to keep history clean.
5. **Release (maintainers only)** — bump version in both `pyproject.toml` and `src/chikoo/__init__.py` (Semantic Versioning), update `CHANGELOG.md`, run `python -m build` and `python -m twine check dist/*`, verify `chikoo/assets/chikoo_sprite/*` files are inside the built `.whl`, push git tag `vX.Y.Z`, and publish via PyPI. *(PyPI versions are immutable — never reuse a published version number.)*

---

## 8. Code of Conduct

Be kind, constructive, and respectful in issues, reviews, and discussions. We're building a welcoming tool for both beginners and experienced terminal users.

Thank you for contributing to **Chikoo CLI**!
