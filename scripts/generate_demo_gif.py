"""Generate a smooth, lightweight animated terminal demo GIF for Chikoo CLI."""

from __future__ import annotations

from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

W, H = 860, 500
OUT_PATH = Path(__file__).resolve().parent.parent / "docs" / "assets" / "chikoo-demo.gif"

# Brand palette
BG_OUTER = (5, 16, 15)
BG_WIN = (11, 31, 30)
BG_PANEL = (16, 42, 40)
BORDER = (45, 90, 85)
SEA_GLASS = (110, 231, 200)
MINT = (153, 242, 217)
IVORY = (245, 239, 224)
MUTED = (141, 169, 163)
AMBER = (240, 185, 90)
CORAL = (242, 139, 130)
HIGHLIGHT_BG = (110, 231, 200)
HIGHLIGHT_FG = (11, 31, 30)


def _load_font(size: int, *, bold: bool = False) -> ImageFont.FreeTypeFont | ImageFont.ImageFont:
    candidates = [
        "C:/Windows/Fonts/consolab.ttf" if bold else "C:/Windows/Fonts/consola.ttf",
        "C:/Windows/Fonts/CascadiaMono.ttf",
        "C:/Windows/Fonts/courbd.ttf" if bold else "C:/Windows/Fonts/cour.ttf",
        "/usr/share/fonts/truetype/dejavu/DejaVuSansMono-Bold.ttf"
        if bold
        else "/usr/share/fonts/truetype/dejavu/DejaVuSansMono.ttf",
    ]
    for path in candidates:
        if Path(path).exists():
            try:
                return ImageFont.truetype(path, size)
            except OSError:
                continue
    return ImageFont.load_default()


FONT_TITLE = _load_font(58, bold=True)
FONT_TAG = _load_font(18, bold=True)
FONT_BODY = _load_font(16, bold=False)
FONT_BOLD = _load_font(16, bold=True)
FONT_SMALL = _load_font(13, bold=False)

MENU_ITEMS = [
    ("1", "Download a video", "single URL + size estimates"),
    ("2", "Download a playlist", "numbered & resumable"),
    ("3", "Extract audio (MP3)", "128 / 192 / 256 / 320 kbps"),
    ("4", "Batch download URLs", "paste or .txt file"),
    ("5", "Resume / recent downloads", "retry & inspect"),
    ("6", "Settings & dependency check", "defaults & health"),
    ("i", "Info & credits", "responsible use & credits"),
    ("0", "Exit", ""),
]


def _draw_window() -> tuple[Image.Image, ImageDraw.ImageDraw]:
    img = Image.new("RGB", (W, H), BG_OUTER)
    draw = ImageDraw.Draw(img)
    # Main rounded terminal frame
    draw.rounded_rectangle((14, 14, W - 14, H - 14), radius=16, fill=BG_WIN, outline=BORDER, width=2)
    # Title bar
    draw.rounded_rectangle((14, 14, W - 14, 52), radius=16, fill=(8, 23, 22))
    draw.rectangle((14, 38, W - 14, 52), fill=(8, 23, 22))
    draw.line((14, 52, W - 14, 52), fill=BORDER, width=1)
    # Window dots
    for cx, color in ((38, CORAL), (58, AMBER), (78, SEA_GLASS)):
        draw.ellipse((cx - 6, 27, cx + 6, 39), fill=color)
    draw.text((100, 25), "chikoo  —  terminal media cli", font=FONT_SMALL, fill=MUTED)
    return img, draw


def _draw_wordmark_header(draw: ImageDraw.ImageDraw, *, progress: float, compact: bool = False) -> None:
    if compact:
        draw.text((40, 68), "CHIKOO", font=FONT_BOLD, fill=SEA_GLASS)
        draw.text((118, 69), "•  Sweetly simple video & playlist downloads.", font=FONT_SMALL, fill=MUTED)
        draw.line((40, 94, W - 40, 94), fill=BORDER, width=1)
        return

    # Splash panel
    draw.rounded_rectangle((46, 78, W - 46, 240), radius=12, fill=BG_PANEL, outline=BORDER, width=1)
    word = "CHIKOO"
    revealed = max(1, min(len(word), int(round(progress * len(word)))))
    text_x = 240
    for i, ch in enumerate(word):
        if i < revealed:
            color = SEA_GLASS if i % 2 == 0 else MINT
        else:
            color = (34, 70, 66)
        draw.text((text_x + i * 64, 108), ch, font=FONT_TITLE, fill=color)

    # Underline sweep
    line_w = int(420 * min(1.0, progress))
    if line_w > 4:
        x0 = (W - line_w) // 2
        draw.rectangle((x0, 178, x0 + line_w, 181), fill=SEA_GLASS)

    tag_color = IVORY if progress >= 0.85 else MUTED
    draw.text((W // 2, 198), "Sweetly simple video & playlist downloads.", font=FONT_TAG, fill=tag_color, anchor="mt")
    draw.text((W // 2, 222), "v0.1.0  •  local-first terminal media CLI", font=FONT_SMALL, fill=MUTED, anchor="mt")


def _draw_menu(draw: ImageDraw.ImageDraw, *, active_idx: int, top_y: int = 264) -> None:
    draw.text((46, top_y - 2), "What would you like to do?", font=FONT_BOLD, fill=IVORY)
    y = top_y + 28
    for idx, (key, label, desc) in enumerate(MENU_ITEMS):
        if idx == active_idx:
            draw.rounded_rectangle((46, y - 4, W - 46, y + 21), radius=5, fill=HIGHLIGHT_BG)
            draw.text((58, y), f"❯ {key}. {label}", font=FONT_BOLD, fill=HIGHLIGHT_FG)
            if desc:
                draw.text((465, y), f"({desc})", font=FONT_SMALL, fill=(22, 66, 61))
        else:
            draw.text((58, y), f"  {key}. ", font=FONT_BOLD, fill=AMBER)
            draw.text((104, y), label, font=FONT_BODY, fill=IVORY)
            if desc:
                draw.text((465, y + 1), f"({desc})", font=FONT_SMALL, fill=MUTED)
        y += 24
    # Footer
    draw.text(
        (46, H - 40),
        "1-9 Quick Select   ↑↓ Navigate   Enter Confirm   Esc Back   i Info   0 Exit",
        font=FONT_SMALL,
        fill=MUTED,
    )


def _draw_quality_scene(draw: ImageDraw.ImageDraw, *, active_idx: int) -> None:
    _draw_wordmark_header(draw, progress=1.0, compact=True)
    # Preview card
    draw.rounded_rectangle((46, 110, W - 46, 206), radius=10, fill=BG_PANEL, outline=BORDER, width=1)
    draw.text((64, 120), "MEDIA PREVIEW", font=FONT_SMALL, fill=AMBER)
    draw.text((64, 142), "Title:  Build a Clean Python CLI in 10 Minutes", font=FONT_BOLD, fill=IVORY)
    draw.text((64, 166), "Source: YouTube   •   Duration: 10:24   •   Detected: 480p, 720p, 1080p", font=FONT_SMALL, fill=MUTED)
    draw.text((64, 184), "Folder: Browse folder (open window)  →  D:\\Videos\\Tutorials", font=FONT_SMALL, fill=SEA_GLASS)

    draw.text((46, 224), "Choose video quality (estimated sizes shown when available):", font=FONT_BOLD, fill=IVORY)
    qualities = [
        ("1", "480p", "small file, ~32.4 MB"),
        ("2", "720p", "balanced HD, ~68.1 MB"),
        ("3", "1080p", "Full HD, ~142.8 MB"),
        ("4", "Best available", "source maximum, ~142.8 MB"),
    ]
    y = 258
    for idx, (key, label, desc) in enumerate(qualities):
        if idx == active_idx:
            draw.rounded_rectangle((46, y - 5, W - 46, y + 25), radius=6, fill=HIGHLIGHT_BG)
            draw.text((60, y), f"❯ {key}. {label}", font=FONT_BOLD, fill=HIGHLIGHT_FG)
            draw.text((290, y + 1), f"({desc})", font=FONT_BODY, fill=(22, 66, 61))
        else:
            draw.text((60, y), f"  {key}. {label}", font=FONT_BODY, fill=IVORY)
            draw.text((290, y + 1), f"({desc})", font=FONT_SMALL, fill=MUTED)
        y += 38

    draw.text(
        (46, H - 40),
        "Honest estimates from source metadata   •   Never faked",
        font=FONT_SMALL,
        fill=MUTED,
    )


def _draw_download_scene(draw: ImageDraw.ImageDraw, *, pct: int, done: bool = False) -> None:
    _draw_wordmark_header(draw, progress=1.0, compact=True)
    draw.rounded_rectangle((46, 120, W - 46, 248), radius=10, fill=BG_PANEL, outline=BORDER, width=1)
    draw.text((64, 134), "CONFIRM DOWNLOAD PLAN", font=FONT_SMALL, fill=AMBER)
    draw.text((64, 158), "Task:        Single video   •   1080p / MP4", font=FONT_BODY, fill=IVORY)
    draw.text((64, 184), "Destination: D:\\Videos\\Tutorials", font=FONT_BODY, fill=SEA_GLASS)
    draw.text((64, 210), "Resume:      Enabled (skip existing files)", font=FONT_BODY, fill=MUTED)

    # Progress bar area
    draw.text((46, 280), "Downloading [1/1]  Build a Clean Python CLI in 10 Minutes", font=FONT_BOLD, fill=IVORY)
    bar_x0, bar_y0, bar_x1, bar_y1 = 46, 314, 620, 336
    draw.rounded_rectangle((bar_x0, bar_y0, bar_x1, bar_y1), radius=8, fill=(22, 54, 51), outline=BORDER, width=1)
    fill_w = max(8, int((bar_x1 - bar_x0) * (pct / 100.0)))
    draw.rounded_rectangle((bar_x0, bar_y0, bar_x0 + fill_w, bar_y1), radius=8, fill=SEA_GLASS)
    speed = "8.4 MB/s" if not done else "done"
    eta = f"ETA 00:{max(0, int((100 - pct) * 0.17)):02d}" if not done else "00:00"
    draw.text((638, 316), f"{pct:3d}%   {speed}", font=FONT_BOLD, fill=AMBER)
    draw.text((46, 352), f"{eta}   •   ok:{1 if done else 0}  fail:0", font=FONT_SMALL, fill=MUTED)

    if done:
        draw.rounded_rectangle((46, 392, W - 46, 444), radius=8, fill=(17, 56, 49), outline=SEA_GLASS, width=1)
        draw.text((64, 408), "Download complete!  Saved to D:\\Videos\\Tutorials", font=FONT_BOLD, fill=SEA_GLASS)

    draw.text((46, H - 40), "pip install chikoo-cli   •   chikoo", font=FONT_SMALL, fill=MUTED)


def main() -> None:
    frames: list[Image.Image] = []
    durations: list[int] = []

    # 1. Splash reveal (10 frames)
    for step in range(1, 11):
        img, draw = _draw_window()
        _draw_wordmark_header(draw, progress=step / 10.0)
        draw.text((W // 2, 330), "$ chikoo", font=FONT_TAG, fill=SEA_GLASS, anchor="mt")
        frames.append(img)
        durations.append(95)

    # 2. Menu navigation (move highlight 0 -> 1 -> 2 -> 0)
    for idx, hold in ((0, 750), (1, 450), (2, 450), (0, 700)):
        img, draw = _draw_window()
        _draw_wordmark_header(draw, progress=1.0)
        _draw_menu(draw, active_idx=idx)
        frames.append(img)
        durations.append(hold)

    # 3. Quality selection with real-style size estimates
    for idx, hold in ((1, 550), (2, 850)):
        img, draw = _draw_window()
        _draw_quality_scene(draw, active_idx=idx)
        frames.append(img)
        durations.append(hold)

    # 4. Progress bar animation (0% -> 100%)
    for pct in (12, 28, 46, 63, 79, 93, 100):
        img, draw = _draw_window()
        _draw_download_scene(draw, pct=pct, done=(pct == 100))
        frames.append(img)
        durations.append(160 if pct < 100 else 1500)

    OUT_PATH.parent.mkdir(parents=True, exist_ok=True)
    # Quantize to shared adaptive palette for a crisp, small GIF
    quantized = [f.convert("P", palette=Image.Palette.ADAPTIVE, colors=64) for f in frames]
    quantized[0].save(
        OUT_PATH,
        save_all=True,
        append_images=quantized[1:],
        duration=durations,
        loop=0,
        optimize=True,
        disposal=2,
    )
    print(f"Generated {OUT_PATH} ({OUT_PATH.stat().st_size:,} bytes, {len(frames)} frames)")


if __name__ == "__main__":
    main()
