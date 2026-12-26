# Publishing Chikoo CLI to PyPI

> A printable PDF version is saved right in the project root: **[HOW_TO_PUBLISH_CHIKOO.pdf](../HOW_TO_PUBLISH_CHIKOO.pdf)**.

## 1. Pre-flight Checks
1. Open [https://pypi.org/project/chikoo-cli/](https://pypi.org/project/chikoo-cli/) in your browser and confirm it returns 404 (not taken). Also check `chikoo` on GitHub and trademarks.
2. Make sure `pyproject.toml`, `README.md`, `LICENSE`, and `CHANGELOG.md` have the right version (`0.1.0`) and your real GitHub `OWNER` URL.
3. Run quality gates:
   ```bash
   python -m pip install -e ".[dev]"
   ruff check src tests
   pytest
   ```

## 2. Build the Package
```bash
python -m pip install --upgrade build twine
rm -rf dist build src/*.egg-info   # PowerShell: Remove-Item -Recurse -Force dist, build, src\*.egg-info -ErrorAction SilentlyContinue
python -m build
python -m twine check dist/*
```
Inspect the wheel contents:
```bash
python -m zipfile -l dist/chikoo_cli-0.1.0-py3-none-any.whl
```

## 3. Clean Virtual Environment Test
```bash
python -m venv .test-venv
# Windows PowerShell: .\.test-venv\Scripts\Activate.ps1
# macOS/Linux: source .test-venv/bin/activate
python -m pip install dist/chikoo_cli-0.1.0-py3-none-any.whl
chikoo --help
chikoo --version
chikoo --no-animation
```

## 4. Rehearse on TestPyPI
1. Create an account at [https://test.pypi.org/account/register/](https://test.pypi.org/account/register/) and enable 2FA.
2. Create a scoped API token in TestPyPI Account Settings. Never commit or paste tokens into source files.
3. Upload:
   ```bash
   python -m twine upload --repository testpypi dist/*
   ```
   Username: `__token__` | Password: `<your TestPyPI token>`
4. Test installing from TestPyPI (resolving dependencies from normal PyPI):
   ```bash
   python -m pip install --index-url https://test.pypi.org/simple/ --extra-index-url https://pypi.org/simple/ chikoo-cli
   chikoo --version
   ```

## 5. Publish to Production PyPI
1. Create an account at [https://pypi.org/account/register/](https://pypi.org/account/register/) and enable 2FA.
2. Prefer **Trusted Publishing** (PyPI → Your account → Publishing → GitHub Actions) so no long-lived API tokens are needed.
3. Or use a scoped API token with:
   ```bash
   python -m twine upload dist/*
   ```
4. Verify live page `https://pypi.org/project/chikoo-cli/` and install in a fresh venv:
   ```bash
   python -m pip install chikoo-cli
   chikoo --version
   ```

## 6. Future Releases
PyPI versions are **immutable**. To release an update:
1. Bump version in `src/chikoo/__init__.py` and `pyproject.toml`.
2. Update `CHANGELOG.md`.
3. Clean old `dist/`, `build/`, `*.egg-info`.
4. Re-run `ruff check src tests`, `pytest`, `python -m build`, `python -m twine check dist/*`.
5. Upload the new version.
