"""Render a 38-second RETRO CRT / vintage-poster marketing video for Chikoo CLI.

Matches the Chikoo README banner palette (deep forest teal, bright sea-glass,
warm golden amber, cream ivory, punchy coral) with:
- Rotating retro sunburst rays behind hero reveals
- Thick offset drop-shadow vintage poster cards
- Subtle CRT scanlines, rounded TV bezel, and camcorder HUD (`REC ●`, timecode)
- RGB chromatic-split glitch impact during the Problem Hook
- Bold bottom Hinglish captions matching the exact ElevenLabs voiceover script
"""

from __future__ import annotations

import math
import random
import shutil
import subprocess
import sys
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

W, H = 1920, 1080
FPS = 30
DURATION_SEC = 38
TOTAL_FRAMES = FPS * DURATION_SEC
OUT_PATH = Path(__file__).resolve().parent.parent / "promo" / "chikoo-promo-silent.mp4"

# Retro Chikoo Banner Palette
BG_DEEP = (6, 30, 30)          # #061E1E
BG_TEAL = (13, 59, 56)         # #0D3B38
BG_MID = (19, 42, 62)          # #132A3E
CREAM = (255, 249, 236)        # #FFF9EC
SEA_GLASS = (94, 234, 212)     # #5EEAD4
MINT = (167, 243, 208)         # #A7F3D0
AMBER = (252, 211, 77)         # #FCD34D
ORANGE = (245, 158, 11)        # #F59E0B
CORAL = (251, 113, 133)        # #FB7185
INK = (4, 16, 16)              # crisp retro shadow ink
GREEN = (52, 211, 153)         # #34D399


def _load_font(size: int, *, mono: bool = False, bold: bool = False):
    if mono:
        paths = [
            "C:/Windows/Fonts/consolab.ttf" if bold else "C:/Windows/Fonts/consola.ttf",
            "C:/Windows/Fonts/courbd.ttf" if bold else "C:/Windows/Fonts/cour.ttf",
            "/usr/share/fonts/truetype/dejavu/DejaVuSansMono-Bold.ttf",
        ]
    else:
        paths = [
            "C:/Windows/Fonts/impact.ttf" if bold and size >= 58 else "C:/Windows/Fonts/segoeuib.ttf",
            "C:/Windows/Fonts/arialbd.ttf" if bold else "C:/Windows/Fonts/arial.ttf",
            "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
        ]
    for p in paths:
        if Path(p).exists():
            try:
                return ImageFont.truetype(p, size)
            except OSError:
                continue
    return ImageFont.load_default()


F_HERO = _load_font(188, bold=True)
F_H1 = _load_font(86, bold=True)
F_H2 = _load_font(50, bold=True)
F_H3 = _load_font(36, bold=True)
F_CAP = _load_font(35, bold=True)
F_MONO_LG = _load_font(36, mono=True, bold=True)
F_MONO = _load_font(28, mono=True, bold=True)
F_HUD = _load_font(22, mono=True, bold=True)


def clamp(x: float, lo: float = 0.0, hi: float = 1.0) -> float:
    return max(lo, min(hi, x))


def ease_out_cubic(x: float) -> float:
    x = clamp(x)
    return 1.0 - (1.0 - x) ** 3


def ease_in_out_cubic(x: float) -> float:
    x = clamp(x)
    return 4 * x * x * x if x < 0.5 else 1 - ((-2 * x + 2) ** 3) / 2


def ease_out_back(x: float) -> float:
    x = clamp(x)
    c1 = 1.70158
    return 1.0 + (c1 + 1.0) * (x - 1.0) ** 3 + c1 * (x - 1.0) ** 2


def lerp(a: float, b: float, t: float) -> float:
    return a + (b - a) * t


def _build_scanline_overlay() -> Image.Image:
    """Pre-compute subtle CRT scanlines + soft vignette."""
    ov = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(ov)
    for y in range(0, H, 4):
        d.line((0, y, W, y), fill=(0, 0, 0, 34), width=1)
    # Retro rounded TV inner border shadow
    d.rounded_rectangle((18, 18, W - 18, H - 18), radius=34, outline=(0, 0, 0, 120), width=26)
    d.rounded_rectangle((28, 28, W - 28, H - 28), radius=26, outline=(94, 234, 212, 70), width=2)
    return ov


SCANLINES = _build_scanline_overlay()

# Pre-build rich emerald-teal retro backdrop
def _build_bg() -> Image.Image:
    img = Image.new("RGB", (W, H), BG_DEEP)
    d = ImageDraw.Draw(img)
    for y in range(H):
        t = y / H
        r = int(lerp(6, 16, t))
        g = int(lerp(42, 34, t))
        b = int(lerp(40, 52, t))
        d.line((0, y, W, y), fill=(r, g, b))
    return img


BASE_BG = _build_bg()

# Exact Hinglish voiceover captions synced to timestamps
CAPTIONS: list[tuple[float, float, str]] = [
    (0.0, 2.8, "Ruko! Ek simple video download karne ke liye..."),
    (2.8, 6.0, "kya aap bhi lambe commands aur red errors se pareshaan ho?"),
    (6.0, 8.8, "Ab tension khatam! Milao CHIKOO CLI se —"),
    (8.8, 12.0, "sweetly simple video aur playlist downloads, bina stress ke!"),
    (12.0, 15.0, "Bas link paste karo! Download se pehle hi"),
    (15.0, 19.0, "quality aur real estimated file size dekho — zero guesswork!"),
    (19.0, 22.0, "Lambe folder paths type karna band!"),
    (22.0, 25.0, "Seedha window kholo, click karo, aur apni jagah pe save karo!"),
    (25.0, 28.5, "Poori playlist number-wise save karo, crystal-clear MP3 nikaalo,"),
    (28.5, 32.0, "aur ruk jaaye? Wahi se resume karo!"),
    (32.0, 35.0, "Aaj hi install karo — pip install chikoo-cli!"),
    (35.0, 38.0, "Pasand aaye toh GitHub pe star dena mat bhoolna!"),
]

HORROR_CMD = (
    'yt-dlp -f "bestvideo[ext=mp4]+bestaudio" '
    '--merge-output-format mp4 -o "%(playlist_index)03d-%(title)s.%(ext)s" '
    '--ffmpeg-location "C:\\tools\\bin" --ignore-errors '
    'https://youtube.com/playlist?list=PL...'
)


def _draw_sunburst(draw: ImageDraw.ImageDraw, cx: int, cy: int, t: float, col_a, col_b) -> None:
    """Classic rotating retro sunburst rays."""
    num_rays = 18
    angle_step = (2 * math.pi) / num_rays
    rot = t * 0.22
    radius = 1280
    for i in range(num_rays):
        if i % 2 != 0:
            continue
        a1 = rot + i * angle_step
        a2 = a1 + angle_step * 0.52
        pts = [
            (cx, cy),
            (cx + math.cos(a1) * radius, cy + math.sin(a1) * radius),
            (cx + math.cos(a2) * radius, cy + math.sin(a2) * radius),
        ]
        draw.polygon(pts, fill=col_a if i % 4 == 0 else col_b)


def _draw_retro_card(
    draw: ImageDraw.ImageDraw,
    x0: int,
    y0: int,
    x1: int,
    y1: int,
    *,
    fill=BG_TEAL,
    border=CREAM,
    shadow=INK,
    off: int = 12,
) -> None:
    """Vintage poster card with crisp hard offset shadow & thick cream border."""
    draw.rounded_rectangle((x0 + off, y0 + off, x1 + off, y1 + off), radius=18, fill=shadow)
    draw.rounded_rectangle((x0, y0, x1, y1), radius=18, fill=fill, outline=border, width=5)


def _draw_retro_badge(draw: ImageDraw.ImageDraw, text: str, cx: int, cy: int, bg=AMBER, fg=INK) -> None:
    tw = int(draw.textlength(text, font=F_HUD))
    w = tw + 44
    draw.rounded_rectangle((cx - w // 2 + 5, cy - 22 + 5, cx + w // 2 + 5, cy + 22 + 5), radius=10, fill=INK)
    draw.rounded_rectangle((cx - w // 2, cy - 22, cx + w // 2, cy + 22), radius=10, fill=bg, outline=CREAM, width=3)
    draw.text((cx, cy), text, font=F_HUD, fill=fg, anchor="mm")


def _draw_cursor(draw: ImageDraw.ImageDraw, x: int, y: int, *, click_t: float | None = None) -> None:
    if click_t is not None and 0.0 <= click_t <= 0.5:
        r = int(lerp(8, 76, ease_out_cubic(click_t / 0.5)))
        draw.ellipse((x - r, y - r, x + r, y + r), outline=AMBER, width=5)
    pts = [(x, y), (x, y + 40), (x + 11, y + 30), (x + 21, y + 47), (x + 28, y + 43), (x + 18, y + 26), (x + 32, y + 26)]
    draw.polygon(pts, fill=CREAM, outline=INK)


def _draw_hud(draw: ImageDraw.ImageDraw, t: float) -> None:
    """Camcorder / retro TV HUD in corners."""
    # Blinking REC dot
    if int(t * 2) % 2 == 0:
        draw.ellipse((54, 48, 74, 68), fill=CORAL)
    draw.text((84, 45), "REC  •  CH-01  SP", font=F_HUD, fill=CREAM)
    secs = int(t)
    ms = int((t - secs) * 30)
    draw.text((W - 54, 45), f"TC 00:00:{secs:02d}:{ms:02d}", font=F_HUD, fill=AMBER, anchor="ra")


def _draw_caption(draw: ImageDraw.ImageDraw, t: float) -> None:
    """Bold bottom Hinglish subtitle strip synced to voiceover."""
    text = ""
    for start, end, line in CAPTIONS:
        if start <= t < end:
            text = line
            break
    if not text:
        return
    tw = int(draw.textlength(text, font=F_CAP))
    pad_x = 38
    bx0 = max(60, W // 2 - tw // 2 - pad_x)
    bx1 = min(W - 60, W // 2 + tw // 2 + pad_x)
    by0, by1 = H - 122, H - 52
    draw.rounded_rectangle((bx0 + 6, by0 + 6, bx1 + 6, by1 + 6), radius=14, fill=INK)
    draw.rounded_rectangle((bx0, by0, bx1, by1), radius=14, fill=(6, 26, 26), outline=AMBER, width=3)
    draw.text((W // 2, (by0 + by1) // 2), text, font=F_CAP, fill=CREAM, anchor="mm")


def _draw_grain(draw: ImageDraw.ImageDraw, frame_idx: int) -> None:
    rng = random.Random(frame_idx * 31 + 7)
    for _ in range(95):
        gx = rng.randint(36, W - 36)
        gy = rng.randint(36, H - 36)
        col = CREAM if rng.random() > 0.5 else SEA_GLASS
        draw.point((gx, gy), fill=col)


def render_frame(frame_idx: int) -> Image.Image:
    t = frame_idx / FPS
    img = BASE_BG.copy()
    draw = ImageDraw.Draw(img)

    # ── SCENE 1: RETRO PROBLEM HOOK (0.0 – 6.0s) ───────────────────────────
    if t < 6.0:
        sx = int(math.sin(t * 90) * 14) if (2.5 <= t <= 3.1 or 4.0 <= t <= 4.5) else 0
        sy = int(math.cos(t * 75) * 8) if sx else 0
        _draw_sunburst(draw, W // 2, H // 2 - 40, t * 0.8, (22, 46, 46), (12, 34, 34))

        _draw_retro_badge(draw, "★ THE OLD WAY ★", W // 2 + sx, 128 + sy, bg=CORAL, fg=INK)
        _draw_retro_card(draw, 180 + sx, 178 + sy, W - 180 + sx, 815 + sy, fill=(14, 30, 32), border=CORAL if t >= 2.5 else AMBER)

        chars = int(min(len(HORROR_CMD), t * 92))
        shown = HORROR_CMD[:chars]
        lines = [shown[i : i + 64] for i in range(0, len(shown), 64)]
        cy = 248 + sy
        for ln in lines[:5]:
            draw.text((230 + sx, cy), ln, font=F_MONO, fill=AMBER if t < 2.5 else CORAL)
            cy += 44

        # Chromatic glitch flash error cards
        if t >= 2.5:
            # RGB ghost offset
            draw.text((W // 2 + sx - 5, 515 + sy), "ERROR: INVALID SYNTAX!", font=F_H1, fill=SEA_GLASS, anchor="mm")
            draw.text((W // 2 + sx + 5, 515 + sy), "ERROR: INVALID SYNTAX!", font=F_H1, fill=CORAL, anchor="mm")
            draw.text((W // 2 + sx, 515 + sy), "ERROR: INVALID SYNTAX!", font=F_H1, fill=CREAM, anchor="mm")
        if t >= 3.6:
            _draw_retro_badge(draw, "FILE KAHA SAVE HUA?!  NO RESUME?!", W // 2 + sx, 668 + sy, bg=AMBER, fg=INK)

        # Retro iris wipe out
        if t >= 5.2:
            rp = ease_in_out_cubic((t - 5.2) / 0.8)
            rad = int(rp * 1300)
            draw.ellipse((W // 2 - rad, H // 2 - rad, W // 2 + rad, H // 2 + rad), fill=BG_DEEP, outline=AMBER, width=10)

    # ── SCENE 2: RETRO SUNBURST PRODUCT REVEAL (6.0 – 12.0s) ───────────────
    elif t < 12.0:
        local = t - 6.0
        _draw_sunburst(draw, W // 2, 420, local, (16, 68, 63), (10, 46, 44))

        p = ease_out_back(local / 0.7)
        y_mid = int(lerp(-160, 390, p))
        # Retro stacked 3D extruded shadow wordmark
        draw.text((W // 2 + 12, y_mid + 12), "CHIKOO", font=F_HERO, fill=INK, anchor="mm")
        draw.text((W // 2 + 6, y_mid + 6), "CHIKOO", font=F_HERO, fill=ORANGE, anchor="mm")
        draw.text((W // 2, y_mid), "CHIKOO", font=F_HERO, fill=SEA_GLASS, anchor="mm")

        if local >= 0.9:
            _draw_retro_badge(draw, "SWEETLY SIMPLE VIDEO & PLAYLIST DOWNLOADS", W // 2, 540, bg=AMBER, fg=INK)

        if local >= 1.8:
            _draw_retro_card(draw, W // 2 - 400, 610, W // 2 + 400, 725, fill=BG_DEEP, border=SEA_GLASS, off=10)
            cmd = "$ pip install chikoo-cli"
            shown = cmd[: int(min(len(cmd), (local - 1.8) * 18))]
            cur = "_" if int(t * 3.5) % 2 == 0 else " "
            draw.text((W // 2, 667), shown + cur, font=F_MONO_LG, fill=AMBER, anchor="mm")

        if local >= 3.2:
            _draw_retro_badge(draw, "★ LIVE ON PYPI • ZERO STRESS ★", W // 2, 810, bg=SEA_GLASS, fg=INK)

    # ── SCENE 3: PASTE LINK & SIZE BAR RACE (12.0 – 19.0s) ─────────────────
    elif t < 19.0:
        local = t - 12.0
        _draw_sunburst(draw, W // 2, 460, local * 0.5, (14, 58, 55), (9, 40, 39))
        _draw_retro_badge(draw, "FEATURE #1  •  REAL SIZE ESTIMATES", W // 2, 120, bg=AMBER, fg=INK)

        _draw_retro_card(draw, 180, 175, W - 180, 265, fill=BG_DEEP, border=SEA_GLASS, off=8)
        url = "https://youtube.com/watch?v=clean-python-cli"
        draw.text((225, 220), f"❯ {url[:int(min(len(url), local * 38))]}", font=F_MONO_LG, fill=MINT, anchor="lm")

        cp = ease_out_back((local - 0.8) / 0.6)
        cy0 = int(lerp(H, 305, cp))
        _draw_retro_card(draw, 180, cy0, W - 180, cy0 + 520, fill=BG_TEAL, border=CREAM, off=12)
        draw.text((230, cy0 + 50), "Build a Clean Python CLI  •  10:24", font=F_H2, fill=CREAM)

        bars = [
            ("1. 480p", "~32.4 MB", 0.25, SEA_GLASS),
            ("2. 720p", "~68.1 MB", 0.52, MINT),
            ("3. 1080p", "~142.8 MB", 0.90, AMBER),
        ]
        by = cy0 + 150
        pick = 2 if local >= 3.4 else 1
        for i, (lbl, sz, frac, col) in enumerate(bars):
            if i == pick and local >= 2.2:
                draw.rounded_rectangle((220, by - 16, W - 220, by + 68), radius=12, fill=(22, 74, 68), outline=AMBER, width=4)
            draw.text((255, by + 26), lbl, font=F_MONO_LG, fill=CREAM, anchor="lm")
            bw = int(900 * frac * ease_out_cubic((local - (1.4 + i * 0.2)) / 1.0))
            draw.rounded_rectangle((540, by + 6, 1440, by + 46), radius=12, fill=BG_DEEP, outline=CREAM, width=2)
            if bw > 14:
                draw.rounded_rectangle((542, by + 8, 540 + bw, by + 44), radius=10, fill=col)
            draw.text((1660, by + 26), sz, font=F_MONO_LG, fill=col, anchor="rm")
            by += 112

    # ── SCENE 4: RETRO OS FOLDER PICKER + CURSOR (19.0 – 25.0s) ────────────
    elif t < 25.0:
        local = t - 19.0
        _draw_sunburst(draw, W // 2, 480, local * 0.4, (14, 58, 55), (9, 40, 39))
        _draw_retro_badge(draw, "FEATURE #2  •  VISUAL FOLDER PICKER", W // 2, 120, bg=SEA_GLASS, fg=INK)

        wp = ease_out_back(local / 0.55)
        dw, dh = 1120, 560
        dx0 = (W - dw) // 2
        dy0 = int(lerp(H, 195, wp))
        _draw_retro_card(draw, dx0, dy0, dx0 + dw, dy0 + dh, fill=BG_TEAL, border=CREAM, off=14)
        draw.text((dx0 + 44, dy0 + 36), "SELECT DOWNLOAD FOLDER", font=F_H3, fill=AMBER)
        draw.line((dx0 + 40, dy0 + 88, dx0 + dw - 40, dy0 + 88), fill=CREAM, width=3)

        folders = ["Desktop", "Documents", "Downloads", "Videos", "Chikoo"]
        sel = 4 if local >= 2.1 else 2
        fy = dy0 + 124
        for i, name in enumerate(folders):
            if i == sel:
                draw.rounded_rectangle((dx0 + 42, fy - 8, dx0 + 360, fy + 48), radius=10, fill=AMBER, outline=INK, width=3)
                draw.text((dx0 + 68, fy + 2), f"▸ {name}", font=F_MONO_LG, fill=INK)
            else:
                draw.text((dx0 + 68, fy + 2), f"  {name}", font=F_MONO_LG, fill=CREAM)
            fy += 74

        _draw_retro_card(draw, dx0 + 400, dy0 + 124, dx0 + dw - 46, dy0 + 370, fill=BG_DEEP, border=SEA_GLASS, off=6)
        draw.text((dx0 + 440, dy0 + 175), "D:\\Videos\\Chikoo\\", font=F_MONO_LG, fill=AMBER)
        draw.text((dx0 + 440, dy0 + 250), "Ready to save here!", font=F_H3, fill=MINT)

        active_btn = local >= 3.5
        bx0, by0 = dx0 + dw - 350, dy0 + dh - 102
        draw.rounded_rectangle((bx0 + 6, by0 + 6, bx0 + 306, by0 + 70), radius=12, fill=INK)
        draw.rounded_rectangle((bx0, by0, bx0 + 300, by0 + 64), radius=12, fill=GREEN if active_btn else SEA_GLASS, outline=CREAM, width=3)
        draw.text((bx0 + 150, by0 + 32), "✓ SELECTED!" if active_btn else "SELECT FOLDER", font=F_H3, fill=INK, anchor="mm")

        if local < 2.2:
            mp = ease_in_out_cubic(local / 1.9)
            cx = int(lerp(W - 140, dx0 + 190, mp))
            cy = int(lerp(H - 160, dy0 + 440, mp))
            click_t = None
        elif local < 3.4:
            mp = ease_in_out_cubic((local - 2.2) / 1.0)
            cx = int(lerp(dx0 + 190, bx0 + 150, mp))
            cy = int(lerp(dy0 + 440, by0 + 32, mp))
            click_t = local - 2.05 if local < 2.6 else None
        else:
            cx, cy = bx0 + 150, by0 + 32
            click_t = local - 3.45
        _draw_cursor(draw, cx, cy, click_t=click_t)

    # ── SCENE 5: PLAYLISTS, MP3 & RESUME (25.0 – 32.0s) ────────────────────
    elif t < 32.0:
        local = t - 25.0
        _draw_sunburst(draw, W // 2, 460, local * 0.6, (14, 58, 55), (9, 40, 39))
        _draw_retro_badge(draw, "FEATURE #3  •  PLAYLISTS, MP3 & RESUME", W // 2, 120, bg=AMBER, fg=INK)

        tracks = [
            "001 - Intro.mp4",
            "002 - Rich UI.mp4",
            "003 - Ship PyPI.mp4",
        ]
        for i, name in enumerate(tracks):
            tp = ease_out_back((local - i * 0.2) / 0.5)
            tx0 = int(lerp(-900, 140, tp))
            ty0 = 190 + i * 108
            _draw_retro_card(draw, tx0, ty0, tx0 + 920, ty0 + 82, fill=BG_TEAL, border=CREAM, off=8)
            draw.text((tx0 + 32, ty0 + 41), name, font=F_MONO_LG, fill=CREAM, anchor="lm")
            pct = max(0, min(100, int((local - (0.3 + i * 0.5)) * 75)))
            draw.text((tx0 + 885, ty0 + 41), "DONE!" if pct >= 100 else f"{pct:3d}%", font=F_MONO_LG, fill=GREEN if pct >= 100 else AMBER, anchor="rm")

        # MP3 Equalizer poster card
        ex0 = int(lerp(W + 100, 1130, ease_out_back((local - 0.35) / 0.55)))
        _draw_retro_card(draw, ex0, 190, ex0 + 650, 496, fill=BG_DEEP, border=AMBER, off=10)
        draw.text((ex0 + 36, 224), "MP3 • 320 KBPS", font=F_H2, fill=AMBER)
        for b in range(15):
            amp = 0.22 + 0.78 * abs(math.sin(t * 7.8 + b * 0.6))
            bh = int(150 * amp)
            bx = ex0 + 42 + b * 38
            col = SEA_GLASS if b % 2 == 0 else AMBER
            draw.rounded_rectangle((bx, 460 - bh, bx + 24, 460), radius=4, fill=col, outline=INK, width=2)

        # Pause -> Resume progress bar
        paused = 2.6 <= local < 3.6
        if local < 2.6:
            prog = 0.08 + 0.40 * (local / 2.6)
        elif paused:
            prog = 0.48
        else:
            prog = 0.48 + 0.52 * ease_out_cubic((local - 3.6) / 2.1)

        _draw_retro_card(draw, 140, 565, W - 140, 642, fill=BG_DEEP, border=AMBER if paused else CREAM, off=8)
        fw = max(24, int((W - 300) * prog))
        draw.rounded_rectangle((150, 575, 150 + fw, 632), radius=10, fill=AMBER if paused else (GREEN if prog >= 0.99 else SEA_GLASS))
        label = "PAUSED SAFELY (Ctrl+C)" if paused else ("RESUMED -> 100% DONE!" if prog >= 0.99 else f"DOWNLOADING  {int(prog * 100)}%")
        _draw_retro_badge(draw, label, W // 2, 718, bg=AMBER if paused else SEA_GLASS, fg=INK)

    # ── SCENE 6: RETRO POSTER OUTRO CTA (32.0 – 38.0s) ─────────────────────
    else:
        local = t - 32.0
        _draw_sunburst(draw, W // 2, 390, local * 0.7, (17, 72, 66), (10, 48, 46))

        p = ease_out_back(local / 0.55)
        y_off = int(lerp(50, 0, p))
        draw.text((W // 2 + 12, 232 + y_off), "CHIKOO", font=F_HERO, fill=INK, anchor="mm")
        draw.text((W // 2 + 6, 226 + y_off), "CHIKOO", font=F_HERO, fill=ORANGE, anchor="mm")
        draw.text((W // 2, 220 + y_off), "CHIKOO", font=F_HERO, fill=SEA_GLASS, anchor="mm")

        _draw_retro_card(draw, W // 2 - 430, 360 + y_off, W // 2 + 430, 476 + y_off, fill=BG_DEEP, border=AMBER, off=12)
        draw.text((W // 2, 418 + y_off), "pip install chikoo-cli", font=F_H2, fill=AMBER, anchor="mm")

        _draw_retro_badge(draw, "PYTHON 3.10+", 620, 560 + y_off, bg=MINT, fg=INK)
        _draw_retro_badge(draw, "MIT LICENSE", 960, 560 + y_off, bg=SEA_GLASS, fg=INK)
        _draw_retro_badge(draw, "WIN | MAC | LINUX", 1310, 560 + y_off, bg=AMBER, fg=INK)

        star_col = AMBER if int(local * 3) % 2 == 0 else CREAM
        draw.text((W // 2, 695 + y_off), "★  Star on GitHub: Anand2k29/chikoo-cli", font=F_H2, fill=star_col, anchor="mm")
        draw.text((W // 2, 775 + y_off), "pypi.org/project/chikoo-cli", font=F_MONO_LG, fill=MINT, anchor="mm")

    _draw_grain(draw, frame_idx)
    _draw_hud(draw, t)
    _draw_caption(draw, t)

    # Composite CRT scanlines & retro TV bezel
    return Image.alpha_composite(img.convert("RGBA"), SCANLINES).convert("RGB")


def main() -> None:
    ffmpeg = shutil.which("ffmpeg")
    if not ffmpeg:
        raise RuntimeError("FFmpeg not found on PATH.")
    OUT_PATH.parent.mkdir(parents=True, exist_ok=True)
    cmd = [
        ffmpeg,
        "-y",
        "-f",
        "rawvideo",
        "-vcodec",
        "rawvideo",
        "-pix_fmt",
        "rgb24",
        "-s",
        f"{W}x{H}",
        "-r",
        str(FPS),
        "-i",
        "-",
        "-c:v",
        "libx264",
        "-pix_fmt",
        "yuv420p",
        "-crf",
        "20",
        "-preset",
        "medium",
        "-movflags",
        "+faststart",
        str(OUT_PATH),
    ]
    proc = subprocess.Popen(cmd, stdin=subprocess.PIPE)
    assert proc.stdin is not None
    try:
        for i in range(TOTAL_FRAMES):
            proc.stdin.write(render_frame(i).tobytes())
            if (i + 1) % 190 == 0:
                print(f"Rendered {i + 1}/{TOTAL_FRAMES} frames...")
    finally:
        proc.stdin.close()
        ret = proc.wait()
    if ret != 0:
        sys.exit(ret)
    print(f"Done! Saved {OUT_PATH} ({OUT_PATH.stat().st_size:,} bytes, {DURATION_SEC}s @ {FPS}fps)")


if __name__ == "__main__":
    main()
