# Contributing to Chikoo CLI

Thank you for your interest in improving **Chikoo CLI**! We warmly welcome **bug reports, feature ideas, suggestions, documentation fixes, and pull requests**.

---

## 1. Reporting Bugs & Sharing Ideas

We are always open to suggestions! Before opening a new issue, please quickly search existing [GitHub Issues](https://github.com/Anand2k29/chikoo-cli/issues) to avoid duplicates.

- **Bug report:** include your OS (Windows / macOS / Linux), terminal (PowerShell, CMD, Terminal, etc.), Python version, `chikoo --version`, steps to reproduce, and scrubbed error output (`chikoo --debug`). **Never paste cookies, passwords, tokens, or private URLs.**
- **Feature idea / suggestion:** describe the user problem, your proposed experience (remember Chikoo is CLI-only and beginner-friendly), and any trade-offs.

---

## 2. Setting Up Locally

Requires **Python 3.10+**.

```bash
git clone https://github.com/Anand2k29/chikoo-cli.git
cd chikoo-cli
python -m venv .venv
```

Activate your virtual environment:
- **Windows (PowerShell):** `.\.venv\Scripts\Activate.ps1`
- **macOS / Linux:** `source .venv/bin/activate`

Install in editable mode with development tools:
```bash
python -m pip install -e ".[dev]"
```

Run the checks before and after your changes:
```bash
ruff check src tests
pytest
```

---

## 3. Project Rules & Principles

Every contribution must respect Chikoo's core guardrails:

1. **CLI-only & keyboard-first** — no desktop GUI, web frontend, browser extension, or hosted backend. Keep menus numbered (`1`–`9`, `0`, `i`) with arrow keys, `Enter`, and `Esc`.
2. **Honest UX** — never fake progress percentages, download speeds, ETAs, or estimated file sizes. Display `—` or omit the value when the source does not provide it.
3. **Consent before consequential actions** — always ask before starting downloads, overwriting files, changing persistent defaults, deleting history, or installing/configuring external tools.
4. **Local-first & private** — no telemetry, no remote storage, no automatic reading of browser cookies or credentials, and scrub secrets from any logs or debug errors.
5. **Respect legal boundaries** — do not add DRM circumvention, paywall bypass, or access-control bypass features.
6. **Clean architecture** — keep `src/chikoo/core/` UI-free (no `rich` or `questionary` imports inside `core/`). Keep terminal animations optional (`--no-animation`, `--no-color`, `NO_COLOR`, and non-TTY fallbacks).
7. **Offline default tests** — mock `yt-dlp` in unit tests. Do not make live network calls in the default test suite.
8. **No secrets or generated media in commits** — never commit `.env`, `.pypirc`, API tokens, `history.json`, `settings.json`, or downloaded video/audio files.

---

## 4. Branching & Commit Style

1. **Fork** the repository and create a focused branch from `main`:
   - `feat/<short-name>` for new features
   - `fix/<short-name>` for bug fixes
   - `docs/<short-name>` for documentation updates
   - `refactor/<short-name>` for cleanup without behavior changes
2. Keep each PR focused on **one clear change**. Avoid mixing unrelated refactors with feature work.
3. Write clear, imperative commit messages (e.g., `Add playlist resume warning when archive is missing`).

---

## 5. How to Submit a Pull Request (PR)

Before opening your PR, confirm every item below:

- [ ] Your branch is up to date with `main`
- [ ] `ruff check src tests` passes with zero errors
- [ ] `pytest` passes (and you added tests for new behavior or bug fixes)
- [ ] Documentation (`README.md`, `docs/`, or `CHANGELOG.md`) is updated if user-facing behavior changed
- [ ] No secrets, tokens, downloaded media, or unrelated files are included
- [ ] Your PR description clearly explains **what changed**, **why**, and **how you tested it**

---

## 6. How PRs Are Reviewed & Merged

1. **Automated CI** runs Ruff linting and pytest across **Windows, macOS, and Linux** (Python 3.10–3.13).
2. **Maintainer review** checks UX consistency, safety guardrails, code clarity, and test coverage.
3. **Feedback loop** — you may be asked for small adjustments; push follow-up commits to the same branch and reply on the review thread.
4. **Merge** — once CI is green and review is approved, the maintainer merges the PR using **Squash and Merge** into `main` to keep commit history clean.
5. **Release** — approved changes ship in the next version bump on PyPI (PyPI versions are immutable, so maintainers bump the version following Semantic Versioning).

---

## 7. Code of Conduct

Be kind, constructive, and respectful in issues, reviews, and discussions. We're building a welcoming tool for both beginners and experienced terminal users.

Thank you for helping make **Chikoo CLI** better!
