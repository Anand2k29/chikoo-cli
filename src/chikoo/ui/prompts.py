"""Numbered, keyboard-first prompt helpers with non-TTY fallbacks."""

from __future__ import annotations

from dataclasses import dataclass

from chikoo.platform.os_helpers import is_interactive_terminal
from chikoo.ui.theme import build_questionary_style

BACK = "__BACK__"
NAV_FOOTER = "1-9 Quick Select   ↑↓ Navigate   Enter Confirm   Esc Back   i Info   0 Exit"


@dataclass(frozen=True)
class MenuOption:
    """Represents a numbered selectable option."""

    key: str
    label: str
    value: str
    description: str = ""


def _fallback_select(
    prompt: str,
    options: list[MenuOption],
    *,
    allow_back: bool = True,
) -> str:
    print(f"\n{prompt}")
    for opt in options:
        suffix = f" — {opt.description}" if opt.description else ""
        print(f"  {opt.key}. {opt.label}{suffix}")
    hint = "Enter choice number" + (" (or b to go back)" if allow_back else "") + ": "
    while True:
        try:
            raw = input(hint).strip().lower()
        except (EOFError, KeyboardInterrupt):
            return BACK
        if allow_back and raw in {"b", "back", "esc"}:
            return BACK
        for opt in options:
            if raw == opt.key.lower():
                return opt.value
        print("  Invalid choice. Please type one of the visible numbers.")


def select_numbered(
    prompt: str,
    options: list[MenuOption],
    *,
    use_color: bool = True,
    allow_back: bool = True,
    instruction: str | None = None,
) -> str:
    """Prompt the user to pick from numbered options via arrows, Enter, or number key."""
    if not is_interactive_terminal():
        return _fallback_select(prompt, options, allow_back=allow_back)

    import questionary

    choices = []
    for opt in options:
        display = f"{opt.key}. {opt.label}"
        if opt.description:
            display = f"{display}  ({opt.description})"
        shortcut = opt.key if len(opt.key) == 1 and opt.key.isalnum() else None
        choices.append(
            questionary.Choice(
                title=display,
                value=opt.value,
                shortcut_key=shortcut,
            )
        )

    style = build_questionary_style(use_color=use_color)
    try:
        answer = questionary.select(
            prompt,
            choices=choices,
            style=style,
            use_shortcuts=True,
            use_arrow_keys=True,
            instruction=instruction or ("(↑↓ / 1-9, Enter confirm, Esc back)" if allow_back else "(↑↓ / 1-9, Enter confirm)"),
            qmark="❯",
        ).ask()
    except KeyboardInterrupt:
        return BACK
    if answer is None:
        return BACK
    return str(answer)


def ask_text(
    prompt: str,
    *,
    default: str = "",
    use_color: bool = True,
) -> str | None:
    """Ask for text input; returns None on Esc / Ctrl+C."""
    if not is_interactive_terminal():
        try:
            suffix = f" [{default}]" if default else ""
            raw = input(f"{prompt}{suffix}: ").strip()
            return raw or default
        except (EOFError, KeyboardInterrupt):
            return None

    import questionary

    style = build_questionary_style(use_color=use_color)
    try:
        return questionary.text(
            prompt,
            default=default,
            style=style,
            qmark="❯",
        ).ask()
    except KeyboardInterrupt:
        return None


def ask_confirm(
    prompt: str,
    *,
    default: bool = True,
    use_color: bool = True,
) -> bool:
    """Ask a yes/no consent question before consequential actions."""
    if not is_interactive_terminal():
        try:
            hint = "[Y/n]" if default else "[y/N]"
            raw = input(f"{prompt} {hint}: ").strip().lower()
            if not raw:
                return default
            return raw in {"y", "yes"}
        except (EOFError, KeyboardInterrupt):
            return False

    import questionary

    style = build_questionary_style(use_color=use_color)
    try:
        answer = questionary.confirm(
            prompt,
            default=default,
            style=style,
            qmark="?",
        ).ask()
    except KeyboardInterrupt:
        return False
    return bool(answer)
