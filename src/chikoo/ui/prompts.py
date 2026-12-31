"""Modern clack-style rail prompts, multi-select checkboxes, and live 2-column menu."""

from __future__ import annotations

import shutil
import time
from dataclasses import dataclass

from chikoo.platform.os_helpers import is_interactive_terminal, terminal_supports_unicode
from chikoo.ui.theme import PALETTE, build_questionary_style

BACK = "__BACK__"
NAV_FOOTER = "↑↓ move · 1-9 jump · enter select · c delete history · esc back · i info · 0 exit"


@dataclass(frozen=True)
class MenuOption:
    """Represents a numbered selectable option with optional live flowchart preview."""

    key: str
    label: str
    value: str
    description: str = ""
    preview_title: str = ""
    preview_lines: tuple[str, ...] = ()
    preview_hint: str = ""
    group: str = ""
    flow_steps: tuple[tuple[str, str], ...] = ()


def _rail_glyphs() -> tuple[str, str, str]:
    if terminal_supports_unicode():
        return "│", "◇", "◆"
    return "|", "*", ">"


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
        display = opt.label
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
    rail, _done, active = _rail_glyphs()
    try:
        answer = questionary.select(
            prompt,
            choices=choices,
            style=style,
            use_shortcuts=True,
            use_arrow_keys=True,
            instruction=instruction
            or (
                "(↑↓ / 1-9 · enter confirm · esc back)"
                if allow_back
                else "(↑↓ / 1-9 · enter confirm)"
            ),
            qmark=active,
            pointer=f"{rail} ❯",
        ).ask()
    except KeyboardInterrupt:
        return BACK
    if answer is None:
        return BACK
    return str(answer)


def select_menu_with_preview(
    prompt: str,
    options: list[MenuOption],
    *,
    use_color: bool = True,
    animate: bool = True,
    tips: tuple[str, ...] = (),
    extra_keys: dict[str, str] | None = None,
) -> str:
    """Full-width responsive two-column menu with rotating tip & spacious live flowchart.

    Falls back automatically to single-column `select_numbered` when terminal
    width < 95 columns or output is non-interactive.
    """
    term_width = shutil.get_terminal_size((80, 24)).columns
    if not is_interactive_terminal() or term_width < 95:
        return select_numbered(prompt, options, use_color=use_color, allow_back=False)

    from prompt_toolkit.application import Application
    from prompt_toolkit.key_binding import KeyBindings
    from prompt_toolkit.layout import FormattedTextControl, HSplit, Layout, VSplit, Window
    from prompt_toolkit.styles import Style as PTStyle

    unicode_ok = terminal_supports_unicode()
    rail = "│" if unicode_ok else "|"
    diamond = "◆" if unicode_ok else ">"
    corner_end = "└" if unicode_ok else "+"
    bullet = "▸" if unicode_ok else ">"
    star = "✦" if unicode_ok else "*"
    tl, tr, bl, br, hz, vt = ("╭", "╮", "╰", "╯", "─", "│") if unicode_ok else ("+", "+", "+", "+", "-", "|")
    btl, btr, bbl, bbr = ("┌", "┐", "└", "┘") if unicode_ok else ("+", "+", "+", "+")
    # Note: remove unused arrow_idle/arrow_lit local shadow check via direct use above

    now0 = time.monotonic()
    state = {"idx": 0, "result": None, "epoch": now0, "tip_epoch": now0}
    kb = KeyBindings()

    @kb.add("up")
    @kb.add("k")
    def _up(_event) -> None:
        state["idx"] = (state["idx"] - 1) % len(options)
        state["epoch"] = time.monotonic()

    @kb.add("down")
    @kb.add("j")
    def _down(_event) -> None:
        state["idx"] = (state["idx"] + 1) % len(options)
        state["epoch"] = time.monotonic()

    @kb.add("enter")
    def _confirm(event) -> None:
        state["result"] = options[state["idx"]].value
        event.app.exit()

    @kb.add("escape")
    @kb.add("c-c")
    def _cancel(event) -> None:
        state["result"] = BACK
        event.app.exit()

    for opt_idx, opt in enumerate(options):
        if len(opt.key) == 1 and opt.key.isalnum():
            key_lower = opt.key.lower()

            def _make_handler(target_idx: int):
                def _handler(event) -> None:
                    state["idx"] = target_idx
                    state["result"] = options[target_idx].value
                    event.app.exit()

                return _handler

            kb.add(key_lower)(_make_handler(opt_idx))
            if key_lower.isalpha():
                kb.add(key_lower.upper())(_make_handler(opt_idx))

    if extra_keys:
        for ek, eval_str in extra_keys.items():
            if len(ek) == 1 and ek.isalnum():

                def _make_extra(val: str):
                    def _handler(event) -> None:
                        state["result"] = val
                        event.app.exit()

                    return _handler

                kb.add(ek.lower())(_make_extra(eval_str))
                if ek.isalpha():
                    kb.add(ek.upper())(_make_extra(eval_str))

    has_groups = any(o.group for o in options)

    def _tip_fragments():
        if not tips:
            return []
        idx = int((time.monotonic() - state["tip_epoch"]) / 3.0) % len(tips) if animate else 0
        return [
            ("class:key", f"  {star} Tip: "),
            ("class:hint", tips[idx]),
        ]

    def _left_fragments():
        frags: list[tuple[str, str]] = [
            ("class:rail", f"{rail}\n"),
            ("class:active", f"{diamond}  "),
            ("class:prompt", f"{prompt}\n"),
        ]
        last_group = None
        for idx, opt in enumerate(options):
            if has_groups and opt.group and opt.group != last_group:
                last_group = opt.group
                frags.append(("class:rail", f"{rail}  "))
                frags.append(("class:group", f"{opt.group.upper()}\n"))
            is_sel = idx == state["idx"]
            if is_sel:
                line = f" ❯ {opt.key}) {opt.label:<26}"
                frags.append(("class:rail", f"{rail} "))
                frags.append(("class:selected", f"{line}\n"))
            else:
                frags.append(("class:rail", f"{rail}   "))
                frags.append(("class:key", f"{opt.key}) "))
                frags.append(("class:item", f"{opt.label:<26}\n"))
        return frags

    left_w = 34
    gutter_w = 4 if term_width >= 120 else 2
    card_w = max(48, term_width - left_w - gutter_w - 2)
    inner_w = card_w - 4
    total_left_rows = len(options) + len({o.group for o in options if o.group}) + 2
    card_inner_rows = max(10, total_left_rows - 4)
    gutter = " " * gutter_w

    def _fit(text: str, w: int) -> str:
        t = text[:w]
        return t + (" " * max(0, w - len(t)))

    def _row(frags: list[tuple[str, str]], content_frags: list[tuple[str, str]], used_len: int) -> None:
        frags.append(("class:border", f"{gutter}{vt} "))
        frags.extend(content_frags)
        rem = max(0, inner_w - used_len)
        if rem:
            frags.append(("class:cardtext", " " * rem))
        frags.append(("class:border", f" {vt}\n"))

    def _right_fragments():
        opt = options[state["idx"]]
        title = opt.preview_title or opt.label
        steps = list(opt.flow_steps)
        top_label = f" {title} · Workflow " if steps else f" {title} "
        fill_top = max(1, card_w - 4 - len(top_label))
        frags: list[tuple[str, str]] = [
            ("class:rail", "\n\n"),
            ("class:border", f"{gutter}{tl}{hz}{hz}"),
            ("class:cardtitle", top_label),
            ("class:border", f"{hz * fill_top}{tr}\n"),
        ]

        rows_emitted = 0
        active_step = (
            int((time.monotonic() - state["epoch"]) / 0.55) % len(steps)
            if (steps and animate)
            else 0
        )

        # Spacious centered horizontal rounded-box flowchart (never overflows right border)
        gap_w = 5 if inner_w >= 86 else 3
        n = min(4, len(steps)) if steps else 0
        box_w = (inner_w - gap_w * (n - 1)) // n if n else 0
        if steps and box_w >= 14:
            steps_show = steps[:n]
            box_w = min(28, box_w)
            box_inner = box_w - 2
            arrow_idle_cur = ("──▸" if unicode_ok else "-->") if gap_w == 5 else ("▸" if unicode_ok else ">")
            arrow_lit_cur = ("━━▸" if unicode_ok else "==>") if gap_w == 5 else ("▸" if unicode_ok else ">")
            total_flow_w = n * box_w + (n - 1) * gap_w
            pad_l = max(0, (inner_w - total_flow_w) // 2)

            _row(frags, [], 0)
            rows_emitted += 1

            # Top borders of flow boxes
            top_f: list[tuple[str, str]] = [("class:cardtext", " " * pad_l)]
            for i in range(n):
                cls = "class:nodeactive" if i == active_step else "class:nodeborder"
                top_f.append((cls, f"{btl}{hz * box_inner}{btr}"))
                if i < n - 1:
                    top_f.append(("class:cardtext", " " * gap_w))
            _row(frags, top_f, pad_l + total_flow_w)
            rows_emitted += 1

            # Step titles + animated connector arrows
            mid1_f: list[tuple[str, str]] = [("class:cardtext", " " * pad_l)]
            for i, (stitle, _ssub) in enumerate(steps_show):
                is_act = i == active_step
                bcls = "class:nodeactive" if is_act else "class:nodeborder"
                tcls = "class:nodetitle_act" if is_act else "class:nodetitle"
                mid1_f.append((bcls, vt))
                mid1_f.append((tcls, _fit(stitle, box_inner).center(box_inner)))
                mid1_f.append((bcls, vt))
                if i < n - 1:
                    acls = "class:arrowlit" if i == active_step else "class:border"
                    arrow = arrow_lit_cur if i == active_step else arrow_idle_cur
                    mid1_f.append((acls, f" {arrow} "))
            _row(frags, mid1_f, pad_l + total_flow_w)
            rows_emitted += 1

            # Step subtitles
            mid2_f: list[tuple[str, str]] = [("class:cardtext", " " * pad_l)]
            for i, (_stitle, ssub) in enumerate(steps_show):
                bcls = "class:nodeactive" if i == active_step else "class:nodeborder"
                mid2_f.append((bcls, vt))
                mid2_f.append(("class:hint", _fit(ssub, box_inner).center(box_inner)))
                mid2_f.append((bcls, vt))
                if i < n - 1:
                    mid2_f.append(("class:cardtext", " " * gap_w))
            _row(frags, mid2_f, pad_l + total_flow_w)
            rows_emitted += 1

            # Bottom borders of flow boxes
            bot_f: list[tuple[str, str]] = [("class:cardtext", " " * pad_l)]
            for i in range(n):
                cls = "class:nodeactive" if i == active_step else "class:nodeborder"
                bot_f.append((cls, f"{bbl}{hz * box_inner}{bbr}"))
                if i < n - 1:
                    bot_f.append(("class:cardtext", " " * gap_w))
            _row(frags, bot_f, pad_l + total_flow_w)
            rows_emitted += 1

            _row(frags, [], 0)
            rows_emitted += 1

            # Feature highlights in two airy columns centered under the flowchart
            lines = list(opt.preview_lines)
            col_w = (inner_w - 6) // 2
            for row_i in range(0, min(len(lines), 6), 2):
                if rows_emitted >= card_inner_rows - 1:
                    break
                left_txt = _fit(f"{bullet} {lines[row_i]}", col_w)
                right_txt = (
                    _fit(f"{bullet} {lines[row_i + 1]}", col_w) if row_i + 1 < len(lines) else ""
                )
                row_str = f"  {left_txt}  {right_txt}"
                _row(frags, [("class:cardtext", row_str)], len(row_str))
                rows_emitted += 1
        else:
            # Compact vertical flowchart for medium terminals
            for i, (stitle, ssub) in enumerate(steps[:4]):
                if rows_emitted >= card_inner_rows - 1:
                    break
                is_act = i == active_step
                tcls = "class:nodetitle_act" if is_act else "class:cardtext"
                mark = "▸" if unicode_ok else ">"
                line_str = f"{mark} {stitle} — {ssub}"
                clipped = line_str[:inner_w]
                _row(frags, [(tcls, clipped)], len(clipped))
                rows_emitted += 1
                if i < min(4, len(steps)) - 1 and rows_emitted < card_inner_rows - 1:
                    _row(frags, [("class:border", f"  {vt}")], 3)
                    rows_emitted += 1

            if not steps:
                for ln in list(opt.preview_lines)[: max(1, card_inner_rows - 2)]:
                    clipped = f"{bullet} {ln}"[:inner_w]
                    _row(frags, [("class:cardtext", clipped)], len(clipped))
                    rows_emitted += 1

        while rows_emitted < card_inner_rows - 1:
            _row(frags, [], 0)
            rows_emitted += 1

        if opt.preview_hint:
            hint_str = f"  {opt.preview_hint}"[:inner_w]
            _row(frags, [("class:hint", hint_str)], len(hint_str))
        else:
            _row(frags, [], 0)

        frags.append(("class:border", f"{gutter}{bl}{hz * (card_w - 2)}{br}\n"))
        return frags

    def _footer_fragments():
        return [
            ("class:rail", f"{rail}\n"),
            ("class:rail", f"{corner_end}  "),
            ("class:hint", "↑↓ move · 1-9 jump · enter select · "),
            ("class:key", "C clear history"),
            ("class:hint", " · esc back · i info · 0 exit"),
        ]

    pt_style = (
        PTStyle.from_dict({})
        if not use_color
        else PTStyle.from_dict(
            {
                "rail": PALETTE["dim_border"],
                "active": f"bold {PALETTE['sea_glass']}",
                "prompt": f"bold {PALETTE['ivory']}",
                "group": f"bold {PALETTE['muted_sage']}",
                "key": f"bold {PALETTE['amber']}",
                "item": PALETTE["ivory"],
                "selected": f"bold {PALETTE['ink_bg']} bg:{PALETTE['sea_glass']}",
                "border": PALETTE["dim_border"],
                "cardtitle": f"bold {PALETTE['sea_glass']}",
                "cardtext": PALETTE["ivory"],
                "hint": PALETTE["muted_sage"],
                "nodeborder": PALETTE["dim_border"],
                "nodeactive": f"bold {PALETTE['mint']}",
                "nodetitle": f"bold {PALETTE['ivory']}",
                "nodetitle_act": f"bold {PALETTE['mint']}",
                "arrowlit": f"bold {PALETTE['amber']}",
            }
        )
    )

    body = VSplit(
        [
            Window(FormattedTextControl(_left_fragments), width=left_w, dont_extend_width=True),
            Window(FormattedTextControl(_right_fragments), dont_extend_width=False),
        ]
    )
    sections = []
    if tips:
        sections.append(Window(FormattedTextControl(_tip_fragments), height=1))
    sections.append(body)
    sections.append(Window(FormattedTextControl(_footer_fragments), height=2))
    root = HSplit(sections)
    app = Application(
        layout=Layout(root),
        key_bindings=kb,
        style=pt_style,
        full_screen=False,
        refresh_interval=0.55 if animate else None,
    )
    try:
        app.run()
    except (KeyboardInterrupt, EOFError):
        return BACK
    return str(state["result"] or BACK)


def _lerp_hex(c1: str, c2: str, t: float) -> str:
    """Linearly interpolate two `#RRGGBB` hex colors."""
    u = max(0.0, min(1.0, t))
    r1, g1, b1 = int(c1[1:3], 16), int(c1[3:5], 16), int(c1[5:7], 16)
    r2, g2, b2 = int(c2[1:3], 16), int(c2[3:5], 16), int(c2[5:7], 16)
    r = int(round(r1 + (r2 - r1) * u))
    g = int(round(g1 + (g2 - g1) * u))
    b = int(round(b1 + (b2 - b1) * u))
    return f"#{r:02x}{g:02x}{b:02x}"


def _quality_bar_fragments(
    ratio: float,
    *,
    width: int,
    selected: bool,
    shimmer_pos: float,
    unicode_ok: bool,
    use_color: bool,
) -> list[tuple[str, str]]:
    """Build Charmbracelet-style smooth gradient bar fragments with half-step tip & shimmer."""
    full_ch = "━" if unicode_ok else "="
    half_ch = "╸" if unicode_ok else "-"
    empty_ch = "─" if unicode_ok else "-"

    total_halves = max(1, int(round(max(0.0, min(1.0, ratio)) * width * 2))) if ratio > 0 else 0
    full_cells = total_halves // 2
    has_half = (total_halves % 2) == 1

    # Chikoo palette gradient: Mint -> Sea-Glass -> Restrained Amber
    c_start = PALETTE["mint"]
    c_mid = PALETTE["sea_glass"]
    c_end = PALETTE["amber"]

    frags: list[tuple[str, str]] = []
    for i in range(width):
        if i < full_cells:
            ch = full_ch
            is_filled = True
        elif i == full_cells and has_half:
            ch = half_ch
            is_filled = True
        else:
            ch = empty_ch
            is_filled = False

        if not use_color:
            frags.append(("", ch))
            continue

        if is_filled:
            t = i / max(1, width - 1)
            base = _lerp_hex(c_start, c_mid, t * 2.0) if t < 0.5 else _lerp_hex(c_mid, c_end, (t - 0.5) * 2.0)
            if selected:
                dist = abs(i - shimmer_pos)
                if dist < 1.8:
                    glow = 1.0 - (dist / 1.8)
                    color = _lerp_hex(base, "#ffffff", glow * 0.65)
                    frags.append((f"bold {color}", ch))
                else:
                    frags.append((f"bold {base}", ch))
            else:
                frags.append((base, ch))
        else:
            frags.append((PALETTE["dim_border"], ch))
    return frags


def select_quality_animated(
    prompt: str,
    rows: list[tuple[str, str, str, str, int | None, str]],
    *,
    max_size: int,
    use_color: bool = True,
    animate: bool = True,
) -> str:
    """Interactive quality selector with smooth ease-out gradient size bars & shimmer.

    Each tuple in `rows`: `(key, label, value, size_text, est_bytes, note)`.
    Falls back cleanly to `select_numbered` on non-TTY, `--no-animation`, or `--no-color`.
    """
    unicode_ok = terminal_supports_unicode()
    if not is_interactive_terminal() or not animate or not use_color:
        fallback_opts: list[MenuOption] = []
        for key, label, value, size_text, est_bytes, note in rows:
            ratio = (est_bytes / max_size) if (est_bytes and max_size > 0) else 0.0
            bar_w = 14
            if est_bytes and max_size > 0:
                filled = max(1, min(bar_w, int(round(ratio * bar_w))))
                bar = ("━" if unicode_ok else "#") * filled + ("─" if unicode_ok else "-") * (bar_w - filled)
                desc = f"{bar}  {size_text}  ·  {note}" if size_text else f"{bar}  {note}"
            else:
                desc = f"{size_text}  ·  {note}" if size_text else note
            fallback_opts.append(MenuOption(key, f"{label:<14}", value, desc))
        return select_numbered(prompt, fallback_opts, use_color=use_color, allow_back=True)

    from prompt_toolkit.application import Application
    from prompt_toolkit.key_binding import KeyBindings
    from prompt_toolkit.layout import FormattedTextControl, Layout, Window
    from prompt_toolkit.styles import Style as PTStyle

    rail, _done, active = _rail_glyphs()
    bar_w = 14
    ease_duration = 0.45
    t0 = time.monotonic()
    state = {"idx": 0, "result": None}
    kb = KeyBindings()

    @kb.add("up")
    @kb.add("k")
    def _up(_event) -> None:
        state["idx"] = (state["idx"] - 1) % len(rows)

    @kb.add("down")
    @kb.add("j")
    def _down(_event) -> None:
        state["idx"] = (state["idx"] + 1) % len(rows)

    @kb.add("enter")
    def _confirm(event) -> None:
        state["result"] = rows[state["idx"]][2]
        event.app.exit()

    @kb.add("escape")
    @kb.add("c-c")
    def _cancel(event) -> None:
        state["result"] = BACK
        event.app.exit()

    for r_idx, (key, *_rest) in enumerate(rows):
        if len(key) == 1 and key.isalnum():
            k_low = key.lower()

            def _make_handler(target_idx: int):
                def _handler(event) -> None:
                    state["idx"] = target_idx
                    state["result"] = rows[target_idx][2]
                    event.app.exit()

                return _handler

            kb.add(k_low)(_make_handler(r_idx))

    has_any_size = max_size > 0 and any(r[4] for r in rows)

    def _fragments():
        elapsed = max(0.0, time.monotonic() - t0)
        raw_t = min(1.0, elapsed / ease_duration)
        # Cubic ease-out curve (inspired by Charmbracelet Harmonica settle feel)
        ease = 1.0 - (1.0 - raw_t) ** 3
        shimmer_pos = ((elapsed * 9.0) % (bar_w + 6)) - 2.0

        frags: list[tuple[str, str]] = [
            ("class:active", f"{active} "),
            ("class:prompt", f"{prompt} "),
            ("class:hint", "(↑↓ / 1-6 · enter confirm · esc back)\n"),
        ]
        for idx, (key, label, _value, size_text, est_bytes, note) in enumerate(rows):
            is_sel = idx == state["idx"]
            if is_sel:
                frags.append(("class:rail", f"{rail} "))
                frags.append(("class:pointer", f"❯ {key}) "))
                frags.append(("class:sellabel", f"{label:<14} "))
            else:
                frags.append(("class:rail", f"{rail}   "))
                frags.append(("class:key", f"{key}) "))
                frags.append(("class:label", f"{label:<14} "))

            if has_any_size and est_bytes:
                target_ratio = est_bytes / max_size
                frags.extend(
                    _quality_bar_fragments(
                        target_ratio * ease,
                        width=bar_w,
                        selected=is_sel,
                        shimmer_pos=shimmer_pos,
                        unicode_ok=unicode_ok,
                        use_color=use_color,
                    )
                )
                sz_pad = f"{size_text:>9}" if size_text else " " * 9
                frags.append(("class:size_sel" if is_sel else "class:size", f"  {sz_pad}"))
            elif has_any_size:
                frags.append(("class:hint", " " * (bar_w + 11)))

            frags.append(("class:hint", f"  ·  {note}\n"))
        return frags

    pt_style = PTStyle.from_dict(
        {
            "rail": PALETTE["dim_border"],
            "active": f"bold {PALETTE['sea_glass']}",
            "prompt": f"bold {PALETTE['ivory']}",
            "pointer": f"bold {PALETTE['mint']}",
            "sellabel": f"bold {PALETTE['mint']}",
            "key": f"bold {PALETTE['amber']}",
            "label": PALETTE["ivory"],
            "size_sel": f"bold {PALETTE['ivory']}",
            "size": PALETTE["ivory"],
            "hint": PALETTE["muted_sage"],
        }
    )

    app = Application(
        layout=Layout(Window(FormattedTextControl(_fragments))),
        key_bindings=kb,
        style=pt_style,
        full_screen=False,
        refresh_interval=0.06,
    )
    try:
        app.run()
    except (KeyboardInterrupt, EOFError):
        return BACK
    return str(state["result"] or BACK)


def ask_multi_select(
    prompt: str,
    options: list[MenuOption],
    *,
    checked_values: set[str] | None = None,
    use_color: bool = True,
) -> list[str] | None:
    """Checkbox selector (Space toggles, Enter confirms, Esc cancels -> None)."""
    defaults = checked_values or set()
    if not is_interactive_terminal():
        print(f"\n{prompt}")
        for idx, opt in enumerate(options, start=1):
            mark = "x" if opt.value in defaults else " "
            desc = f" — {opt.description}" if opt.description else ""
            print(f"  [{mark}] {idx}. {opt.label}{desc}")
        try:
            raw = input("Enter comma-separated numbers (blank = keep defaults, 'none' = clear): ").strip().lower()
        except (EOFError, KeyboardInterrupt):
            return None
        if not raw:
            return [o.value for o in options if o.value in defaults]
        if raw == "none":
            return []
        picked: list[str] = []
        for token in raw.split(","):
            t = token.strip()
            if t.isdigit():
                i = int(t) - 1
                if 0 <= i < len(options):
                    picked.append(options[i].value)
        return picked

    import questionary

    choices = []
    for opt in options:
        title = f"{opt.label}  ({opt.description})" if opt.description else opt.label
        choices.append(
            questionary.Choice(
                title=title,
                value=opt.value,
                checked=opt.value in defaults,
            )
        )
    style = build_questionary_style(use_color=use_color)
    rail, _done, active = _rail_glyphs()
    try:
        result = questionary.checkbox(
            prompt,
            choices=choices,
            style=style,
            instruction="(↑↓ move · space toggle · enter apply · esc cancel)",
            qmark=active,
            pointer=f"{rail} ❯",
        ).ask()
    except KeyboardInterrupt:
        return None
    if result is None:
        return None
    return [str(v) for v in result]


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
    _rail, _done, active = _rail_glyphs()
    try:
        return questionary.text(
            prompt,
            default=default,
            style=style,
            qmark=active,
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
