"""Generate HOW_TO_PUBLISH_CHIKOO.pdf using pure Python (zero external deps)."""

from __future__ import annotations

from pathlib import Path

PAGE_W = 595.28  # A4 width (pt)
PAGE_H = 841.89  # A4 height (pt)
MARGIN_X = 48.0
CONTENT_W = PAGE_W - 2 * MARGIN_X

# Brand palette (RGB 0..1)
INK_BG = (0.043, 0.122, 0.118)      # #0B1F1E
SEA_GLASS = (0.431, 0.906, 0.784)   # #6EE7C8
FOREST_TEXT = (0.09, 0.19, 0.18)    # dark readable body heading
BODY_TEXT = (0.16, 0.19, 0.19)      # charcoal body
MUTED_TEXT = (0.40, 0.46, 0.45)     # muted slate
CODE_BG = (0.94, 0.96, 0.96)        # light cool tint
BORDER = (0.78, 0.85, 0.84)         # subtle line
AMBER_BG = (0.99, 0.96, 0.88)       # soft amber note
AMBER_LINE = (0.85, 0.62, 0.18)     # amber accent


def _pdf_escape(text: str) -> str:
    safe = (
        text.replace("\u2014", "-")
        .replace("\u2013", "-")
        .replace("\u2018", "'")
        .replace("\u2019", "'")
        .replace("\u201c", '"')
        .replace("\u201d", '"')
        .replace("\u2022", "*")
        .replace("\u2192", "->")
        .replace("\u2191", "Up")
        .replace("\u2193", "Down")
    )
    return (
        safe.encode("latin-1", "replace")
        .decode("latin-1")
        .replace("\\", "\\\\")
        .replace("(", "\\(")
        .replace(")", "\\)")
    )


def _wrap_text(text: str, font_size: float, max_width: float, *, mono: bool = False) -> list[str]:
    avg_char = font_size * (0.60 if mono else 0.50)
    max_chars = max(12, int(max_width / avg_char))
    words = text.split(" ")
    lines: list[str] = []
    current = ""
    for word in words:
        candidate = word if not current else f"{current} {word}"
        if len(candidate) <= max_chars:
            current = candidate
        else:
            if current:
                lines.append(current)
            while len(word) > max_chars:
                lines.append(word[:max_chars])
                word = word[max_chars:]
            current = word
    if current:
        lines.append(current)
    return lines or [""]


class SimplePDFBuilder:
    def __init__(self) -> None:
        self.pages: list[list[str]] = []
        self._ops: list[str] = []
        self.y = PAGE_H - 56.0
        self._new_page(first=True)

    def _new_page(self, *, first: bool = False) -> None:
        if self._ops:
            self.pages.append(self._ops)
        self._ops = []
        if first:
            self._rect(0, PAGE_H - 118, PAGE_W, 118, fill=INK_BG)
            self._rect(0, PAGE_H - 122, PAGE_W, 4, fill=SEA_GLASS)
            self._text(MARGIN_X, PAGE_H - 46, "CHIKOO CLI", size=24, font="F2", color=SEA_GLASS)
            self._text(
                MARGIN_X,
                PAGE_H - 72,
                "Complete Step-by-Step PyPI Publishing Guide",
                size=14,
                font="F2",
                color=(0.96, 0.94, 0.88),
            )
            self._text(
                MARGIN_X,
                PAGE_H - 96,
                "Sweetly simple video & playlist downloads.   |   Package: chikoo-cli   |   Command: chikoo   |   v0.1.0",
                size=9.5,
                font="F1",
                color=(0.68, 0.82, 0.80),
            )
            self.y = PAGE_H - 148
        else:
            self._rect(0, PAGE_H - 36, PAGE_W, 36, fill=INK_BG)
            self._rect(0, PAGE_H - 38, PAGE_W, 2, fill=SEA_GLASS)
            self._text(MARGIN_X, PAGE_H - 23, "CHIKOO CLI  -  PyPI Publishing Guide", size=9, font="F2", color=SEA_GLASS)
            self.y = PAGE_H - 60

    def _ensure_space(self, needed: float) -> None:
        if self.y - needed < 54:
            self._new_page(first=False)

    def _rect(
        self,
        x: float,
        y: float,
        w: float,
        h: float,
        *,
        fill: tuple[float, float, float] | None = None,
        stroke: tuple[float, float, float] | None = None,
        line_w: float = 0.75,
    ) -> None:
        if fill:
            self._ops.append(f"{fill[0]:.3f} {fill[1]:.3f} {fill[2]:.3f} rg")
        if stroke:
            self._ops.append(f"{line_w:.2f} w {stroke[0]:.3f} {stroke[1]:.3f} {stroke[2]:.3f} RG")
        self._ops.append(f"{x:.2f} {y:.2f} {w:.2f} {h:.2f} re")
        if fill and stroke:
            self._ops.append("B")
        elif fill:
            self._ops.append("f")
        elif stroke:
            self._ops.append("S")

    def _text(
        self,
        x: float,
        y: float,
        text: str,
        *,
        size: float = 10,
        font: str = "F1",
        color: tuple[float, float, float] = BODY_TEXT,
    ) -> None:
        self._ops.append(
            f"BT /{font} {size:.1f} Tf {color[0]:.3f} {color[1]:.3f} {color[2]:.3f} rg "
            f"1 0 0 1 {x:.2f} {y:.2f} Tm ({_pdf_escape(text)}) Tj ET"
        )

    def heading(self, text: str) -> None:
        self._ensure_space(36)
        self.y -= 8
        self._rect(MARGIN_X, self.y - 3, 4, 15, fill=SEA_GLASS)
        self._text(MARGIN_X + 10, self.y, text, size=13, font="F2", color=FOREST_TEXT)
        self.y -= 10
        self._rect(MARGIN_X, self.y, CONTENT_W, 0.7, fill=BORDER)
        self.y -= 14

    def paragraph(self, text: str, *, size: float = 9.8, color: tuple[float, float, float] = BODY_TEXT) -> None:
        lines = _wrap_text(text, size, CONTENT_W)
        self._ensure_space(len(lines) * (size + 4) + 6)
        for line in lines:
            self._text(MARGIN_X, self.y, line, size=size, font="F1", color=color)
            self.y -= size + 4.2
        self.y -= 3

    def bullet(self, text: str, *, size: float = 9.6) -> None:
        lines = _wrap_text(text, size, CONTENT_W - 18)
        self._ensure_space(len(lines) * (size + 4) + 4)
        self._text(MARGIN_X + 4, self.y, "*", size=size, font="F2", color=(0.14, 0.56, 0.48))
        for line in lines:
            self._text(MARGIN_X + 16, self.y, line, size=size, font="F1", color=BODY_TEXT)
            self.y -= size + 3.8
        self.y -= 1.5

    def code_block(self, code_lines: list[str]) -> None:
        pad = 9.0
        line_h = 12.2
        box_h = len(code_lines) * line_h + 2 * pad
        self._ensure_space(box_h + 10)
        top = self.y + 4
        self._rect(MARGIN_X, top - box_h, CONTENT_W, box_h, fill=CODE_BG, stroke=BORDER, line_w=0.6)
        self._rect(MARGIN_X, top - box_h, 3, box_h, fill=(0.20, 0.62, 0.54))
        cursor_y = top - pad - 8.5
        for line in code_lines:
            self._text(MARGIN_X + 10, cursor_y, line, size=8.6, font="F3", color=(0.08, 0.17, 0.16))
            cursor_y -= line_h
        self.y = top - box_h - 10

    def callout(self, title: str, text: str) -> None:
        lines = _wrap_text(text, 9.2, CONTENT_W - 22)
        box_h = 22 + len(lines) * 12.8
        self._ensure_space(box_h + 10)
        top = self.y + 4
        self._rect(MARGIN_X, top - box_h, CONTENT_W, box_h, fill=AMBER_BG, stroke=AMBER_LINE, line_w=0.6)
        self._rect(MARGIN_X, top - box_h, 4, box_h, fill=AMBER_LINE)
        self._text(MARGIN_X + 12, top - 14, title, size=9.5, font="F2", color=(0.45, 0.28, 0.04))
        cursor_y = top - 28
        for line in lines:
            self._text(MARGIN_X + 12, cursor_y, line, size=9.2, font="F1", color=(0.25, 0.20, 0.10))
            cursor_y -= 12.8
        self.y = top - box_h - 10

    def build_bytes(self) -> bytes:
        if self._ops:
            self.pages.append(self._ops)
            self._ops = []

        total_pages = len(self.pages)
        # Add footers with page numbers
        for idx, ops in enumerate(self.pages, start=1):
            ops.append(f"{BORDER[0]:.3f} {BORDER[1]:.3f} {BORDER[2]:.3f} rg {MARGIN_X:.2f} 34.00 {CONTENT_W:.2f} 0.60 re f")
            footer_left = "Chikoo CLI - Standalone Publishing Handbook (Keep tokens private!)"
            footer_right = f"Page {idx} of {total_pages}"
            ops.append(
                f"BT /F1 8.2 Tf {MUTED_TEXT[0]:.3f} {MUTED_TEXT[1]:.3f} {MUTED_TEXT[2]:.3f} rg "
                f"1 0 0 1 {MARGIN_X:.2f} 22.00 Tm ({_pdf_escape(footer_left)}) Tj ET"
            )
            ops.append(
                f"BT /F1 8.2 Tf {MUTED_TEXT[0]:.3f} {MUTED_TEXT[1]:.3f} {MUTED_TEXT[2]:.3f} rg "
                f"1 0 0 1 {PAGE_W - MARGIN_X - 55:.2f} 22.00 Tm ({_pdf_escape(footer_right)}) Tj ET"
            )

        objects: list[bytes] = []

        def add_obj(body: str | bytes) -> int:
            raw = body.encode("latin-1") if isinstance(body, str) else body
            objects.append(raw)
            return len(objects)

        catalog_id = add_obj("")  # placeholder 1
        pages_id = add_obj("")    # placeholder 2
        font_f1 = add_obj("<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica >>")
        font_f2 = add_obj("<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica-Bold >>")
        font_f3 = add_obj("<< /Type /Font /Subtype /Type1 /BaseFont /Courier >>")

        page_ids: list[int] = []
        for ops in self.pages:
            stream_data = "\n".join(ops).encode("latin-1")
            content_obj = (
                f"<< /Length {len(stream_data)} >>\nstream\n".encode("latin-1")
                + stream_data
                + b"\nendstream"
            )
            content_id = add_obj(content_obj)
            page_id = add_obj(
                f"<< /Type /Page /Parent {pages_id} 0 R "
                f"/MediaBox [0 0 {PAGE_W:.2f} {PAGE_H:.2f}] "
                f"/Resources << /Font << /F1 {font_f1} 0 R /F2 {font_f2} 0 R /F3 {font_f3} 0 R >> >> "
                f"/Contents {content_id} 0 R >>"
            )
            page_ids.append(page_id)

        kids = " ".join(f"{pid} 0 R" for pid in page_ids)
        objects[catalog_id - 1] = f"<< /Type /Catalog /Pages {pages_id} 0 R >>".encode("latin-1")
        objects[pages_id - 1] = f"<< /Type /Pages /Kids [{kids}] /Count {len(page_ids)} >>".encode("latin-1")

        out = bytearray(b"%PDF-1.4\n%\xe2\xe3\xcf\xd3\n")
        offsets: list[int] = [0]
        for idx, obj in enumerate(objects, start=1):
            offsets.append(len(out))
            out.extend(f"{idx} 0 obj\n".encode("latin-1"))
            out.extend(obj)
            out.extend(b"\nendobj\n")

        xref_pos = len(out)
        out.extend(f"xref\n0 {len(objects) + 1}\n".encode("latin-1"))
        out.extend(b"0000000000 65535 f \n")
        for off in offsets[1:]:
            out.extend(f"{off:010d} 00000 n \n".encode("latin-1"))

        out.extend(
            (
                f"trailer\n<< /Size {len(objects) + 1} /Root {catalog_id} 0 R >>\n"
                f"startxref\n{xref_pos}\n%%EOF\n"
            ).encode("latin-1")
        )
        return bytes(out)


def generate_pdf(output_path: Path) -> None:
    pdf = SimplePDFBuilder()

    pdf.paragraph(
        "This self-contained handbook explains how to verify, test, build, and publish Chikoo CLI "
        "to TestPyPI and Production PyPI completely on your own - even without AI assistant credits."
    )

    pdf.heading("1. Before You Publish: Pre-Flight Checklist")
    pdf.bullet("Verify package name directly on PyPI: open https://pypi.org/project/chikoo-cli/ (should return 404).")
    pdf.bullet("Verify repository name on GitHub, domain availability, and trademarks if launching publicly.")
    pdf.bullet("Replace OWNER in pyproject.toml and README.md with your actual GitHub username.")
    pdf.bullet("Confirm version matches in BOTH src/chikoo/__init__.py and pyproject.toml (currently 0.1.0).")
    pdf.bullet("Confirm README.md, LICENSE (MIT), CHANGELOG.md, and tests are up to date.")

    pdf.heading("2. Run Local Quality Gates")
    pdf.paragraph("From the project root folder (d:\\yt-downloader), create/activate your virtual environment and run:")
    pdf.code_block([
        "python -m venv .venv",
        "# Windows PowerShell:",
        ".\\.venv\\Scripts\\Activate.ps1",
        "# macOS / Linux:",
        "source .venv/bin/activate",
        "",
        "python -m pip install -e \".[dev]\"",
        "ruff check src tests",
        "pytest",
    ])
    pdf.paragraph("Do not continue to publishing if Ruff or pytest reports errors.")

    pdf.heading("3. Build & Check Distribution Artifacts")
    pdf.paragraph("Remove any stale build files, generate fresh wheel (.whl) and source (.tar.gz) packages, and validate them:")
    pdf.code_block([
        "python -m pip install --upgrade build twine",
        "",
        "# Clean old artifacts (PowerShell):",
        "Remove-Item -Recurse -Force dist, build, src\\*.egg-info -ErrorAction SilentlyContinue",
        "# Clean old artifacts (macOS/Linux):",
        "rm -rf dist build src/*.egg-info",
        "",
        "python -m build",
        "python -m twine check dist/*",
        "python -m zipfile -l dist/chikoo_cli-0.1.0-py3-none-any.whl",
    ])
    pdf.paragraph("Confirm twine check prints PASSED for both the .whl and .tar.gz files and that no secrets, .env, or history files appear inside the wheel.")

    pdf.heading("4. Test Installation in a Clean Environment")
    pdf.paragraph("Always test installing the built wheel outside your source checkout:")
    pdf.code_block([
        "python -m venv .test-venv",
        ".\\.test-venv\\Scripts\\Activate.ps1    # Windows PowerShell",
        "# source .test-venv/bin/activate       # macOS / Linux",
        "",
        "python -m pip install dist\\chikoo_cli-0.1.0-py3-none-any.whl",
        "chikoo --help",
        "chikoo --version",
        "chikoo --no-animation",
    ])
    pdf.paragraph("Deactivate and delete .test-venv when finished.")

    pdf.heading("5. Rehearse on TestPyPI (Recommended First)")
    pdf.bullet("1. Create a free account at https://test.pypi.org/account/register/ and enable 2FA.")
    pdf.bullet("2. Go to Account Settings -> API tokens -> Add API token (choose 'Entire account' for first upload, then restrict to chikoo-cli afterwards).")
    pdf.bullet("3. Upload your artifacts:")
    pdf.code_block([
        "python -m twine upload --repository testpypi dist/*",
        "# Username: __token__",
        "# Password: <paste your TestPyPI token starting with pypi-...>",
    ])
    pdf.bullet("4. Test installing from TestPyPI (using normal PyPI for runtime dependencies like yt-dlp/rich):")
    pdf.code_block([
        "python -m pip install --index-url https://test.pypi.org/simple/ \\",
        "  --extra-index-url https://pypi.org/simple/ chikoo-cli",
        "chikoo --version",
    ])

    pdf.callout(
        "SECURITY REMINDER: NEVER COMMIT OR SHARE API TOKENS",
        "Do not paste PyPI tokens into Python code, README.md, git commits, screenshots, or chat messages. "
        "Store tokens only in a password manager, environment variable (TWINE_PASSWORD), or GitHub Trusted Publishing."
    )

    pdf.heading("6. Publish to Production PyPI")
    pdf.bullet("1. Create your account at https://pypi.org/account/register/ and enable 2FA.")
    pdf.bullet("2. Option A (Recommended): Set up PyPI Trusted Publishing with GitHub Actions so no long-lived token is stored anywhere.")
    pdf.bullet("3. Option B (Local Upload): Create a PyPI API token in Account Settings -> API tokens, then run:")
    pdf.code_block([
        "python -m twine upload dist/*",
        "# Username: __token__",
        "# Password: <paste your Production PyPI token starting with pypi-...>",
    ])
    pdf.bullet("4. Verify your live project page at https://pypi.org/project/chikoo-cli/.")
    pdf.bullet("5. Test a real user install in a fresh virtual environment:")
    pdf.code_block([
        "python -m pip install chikoo-cli",
        "chikoo --version",
        "chikoo",
    ])

    pdf.heading("7. Optional: GitHub Actions Trusted Publishing Workflow")
    pdf.paragraph("In PyPI -> Publishing -> Add a new pending publisher, enter your GitHub owner, repo (chikoo-cli), workflow filename (publish.yml), and environment (pypi). Then add .github/workflows/publish.yml:")
    pdf.code_block([
        "name: Publish to PyPI",
        "on:",
        "  release:",
        "    types: [published]",
        "jobs:",
        "  publish:",
        "    runs-on: ubuntu-latest",
        "    environment: pypi",
        "    permissions:",
        "      id-token: write",
        "    steps:",
        "      - uses: actions/checkout@v4",
        "      - uses: actions/setup-python@v5",
        "        with: { python-version: '3.12' }",
        "      - run: python -m pip install --upgrade build",
        "      - run: python -m build",
        "      - uses: pypa/gh-action-pypi-publish@release/v1",
    ])

    pdf.heading("8. Releasing Future Updates (SemVer)")
    pdf.callout(
        "IMPORTANT: PYPI VERSIONS ARE IMMUTABLE",
        "You can NEVER overwrite or re-upload the same version number (for example 0.1.0 twice). "
        "Even for a tiny typo fix in README.md, bump the version number (0.1.0 -> 0.1.1) before building."
    )
    pdf.bullet("Bug fix / docs tweak: bump PATCH (0.1.0 -> 0.1.1).")
    pdf.bullet("New backward-compatible feature: bump MINOR (0.1.0 -> 0.2.0).")
    pdf.bullet("Breaking CLI/config change: bump MAJOR (0.1.0 -> 1.0.0).")
    pdf.bullet("Update version in src/chikoo/__init__.py, pyproject.toml, and CHANGELOG.md.")
    pdf.bullet("Re-run: ruff check src tests -> pytest -> clean dist/ -> python -m build -> twine check dist/* -> upload.")

    pdf.heading("9. Quick Troubleshooting")
    pdf.bullet("403 Invalid/non-existent auth: Make sure username is literally __token__ (with double underscores) and the token matches the right site (TestPyPI vs PyPI).")
    pdf.bullet("400 File already exists: You already uploaded that version. Bump the version, clean dist/, rebuild, and upload again.")
    pdf.bullet("Name already taken: Choose a new unique name in pyproject.toml (e.g. chikoo-dl) while keeping the CLI command chikoo.")
    pdf.bullet("Missing README formatting: Check README.md locally and re-run python -m twine check dist/*.")
    pdf.bullet("Users say 'chikoo' not found: Remind them to activate their venv or run python -m chikoo.")
    pdf.bullet("Users say MP3 fails: FFmpeg is an external binary; users should install FFmpeg (winget/brew/apt) and restart their terminal.")

    pdf.heading("10. Useful Official Links")
    pdf.bullet("PyPI Packaging Guide: https://packaging.python.org/en/latest/tutorials/packaging-projects/")
    pdf.bullet("PyPI Trusted Publishers: https://docs.pypi.org/trusted-publishers/")
    pdf.bullet("TestPyPI: https://test.pypi.org/")
    pdf.bullet("Production PyPI: https://pypi.org/")
    pdf.bullet("yt-dlp Docs: https://github.com/yt-dlp/yt-dlp")

    output_path.parent.mkdir(parents=True, exist_ok=True)
    output_path.write_bytes(pdf.build_bytes())


if __name__ == "__main__":
    target = Path(__file__).resolve().parent.parent / "HOW_TO_PUBLISH_CHIKOO.pdf"
    generate_pdf(target)
    print(f"Generated {target} ({target.stat().st_size} bytes)")
