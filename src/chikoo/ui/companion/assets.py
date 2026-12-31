"""Lazy, cached loader for pre-rendered Chikoo Seed Sprite raster assets.

Zero runtime image generation, zero network requests, zero per-frame GIF decoding.
Frames are read once from the packaged gzip-compressed RGBA sprite pack
(`src/chikoo/assets/chikoo_sprite/frames.bin.gz` + `manifest.json`) using stdlib
`gzip` + `json` only (zero mandatory runtime Pillow dependency).
"""

from __future__ import annotations

import gzip
import json
from dataclasses import dataclass
from importlib import resources
from pathlib import Path

_ASSET_SUBDIR = "assets/chikoo_sprite"
_PACK_CACHE: SpritePack | None = None
_SIXEL_CACHE: SixelPack | None = None


@dataclass(frozen=True)
class SixelFrame:
    """Single pre-encoded HD Sixel raster frame."""

    data: str
    duration_ms: int = 160


@dataclass(frozen=True)
class SixelPack:
    """Pre-baked 128-color RLE Sixel animation sequences (0 ms runtime encoding)."""

    width: int
    height: int
    sequences: dict[str, tuple[SixelFrame, ...]]

    def frames_for(self, state_key: str) -> tuple[SixelFrame, ...]:
        seq = self.sequences.get(state_key)
        if seq:
            return seq
        return self.sequences.get("downloading") or next(iter(self.sequences.values()))


@dataclass(frozen=True)
class SpriteFrame:
    """Single pre-decoded RGBA raster frame."""

    width: int
    height: int
    rgba: bytes  # len == width * height * 4
    duration_ms: int = 160


@dataclass(frozen=True)
class SpritePack:
    """Preloaded raster animation sequences keyed by CompanionState value."""

    width: int
    height: int
    sequences: dict[str, tuple[SpriteFrame, ...]]

    def frames_for(self, state_key: str) -> tuple[SpriteFrame, ...]:
        seq = self.sequences.get(state_key)
        if seq:
            return seq
        return self.sequences.get("downloading") or next(iter(self.sequences.values()))

    @property
    def total_frame_bytes(self) -> int:
        return sum(len(f.rgba) for seq in self.sequences.values() for f in seq)


def _locate_asset_dir() -> Path | None:
    """Locate the packaged `chikoo_sprite` asset directory safely."""
    try:
        ref = resources.files("chikoo").joinpath(_ASSET_SUBDIR)
        path = Path(str(ref))
        if path.is_dir():
            return path
    except Exception:
        pass
    fallback = Path(__file__).resolve().parents[2] / _ASSET_SUBDIR
    return fallback if fallback.is_dir() else None


def clear_asset_cache() -> None:
    """Clear the preloaded sprite pack caches (primarily for tests)."""
    global _PACK_CACHE, _SIXEL_CACHE
    _PACK_CACHE = None
    _SIXEL_CACHE = None


def load_sixel_hd_pack(*, asset_dir: Path | None = None) -> SixelPack | None:
    """Lazily load and cache pre-encoded 144x144 128-color Sixel HD frames once."""
    global _SIXEL_CACHE
    if asset_dir is None and _SIXEL_CACHE is not None:
        return _SIXEL_CACHE

    target_dir = asset_dir or _locate_asset_dir()
    if target_dir is None:
        return None
    gz_path = target_dir / "sixel_hd.json.gz"
    if not gz_path.is_file():
        return None

    try:
        payload = json.loads(gzip.decompress(gz_path.read_bytes()).decode("utf-8"))
        width = int(payload["width"])
        height = int(payload["height"])
        raw_frames: list[str] = [str(s) for s in payload["frames"]]
        sequences: dict[str, tuple[SixelFrame, ...]] = {}
        for state_key, entries in payload["states"].items():
            frames: list[SixelFrame] = []
            for entry in entries:
                idx = int(entry["index"])
                dur = max(40, int(entry.get("duration_ms", 160)))
                if 0 <= idx < len(raw_frames):
                    frames.append(SixelFrame(data=raw_frames[idx], duration_ms=dur))
            if frames:
                sequences[str(state_key)] = tuple(frames)
        if not sequences:
            return None
        pack = SixelPack(width=width, height=height, sequences=sequences)
    except Exception:
        return None

    if asset_dir is None:
        _SIXEL_CACHE = pack
    return pack


def load_sprite_pack(*, asset_dir: Path | None = None) -> SpritePack | None:
    """Lazily load and cache the pre-baked RGBA sprite frames once."""
    global _PACK_CACHE
    if asset_dir is None and _PACK_CACHE is not None:
        return _PACK_CACHE

    target_dir = asset_dir or _locate_asset_dir()
    if target_dir is None:
        return None

    manifest_path = target_dir / "manifest.json"
    pack_path = target_dir / "frames.bin.gz"
    if not manifest_path.is_file() or not pack_path.is_file():
        return None

    try:
        manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
        width = int(manifest["width"])
        height = int(manifest["height"])
        frame_size = width * height * 4
        if width <= 0 or height <= 0 or frame_size <= 0:
            return None

        raw_blob = gzip.decompress(pack_path.read_bytes())
        sequences: dict[str, tuple[SpriteFrame, ...]] = {}
        for state_key, entries in manifest["states"].items():
            frames: list[SpriteFrame] = []
            for entry in entries:
                idx = int(entry["index"])
                duration_ms = max(40, int(entry.get("duration_ms", 160)))
                start = idx * frame_size
                end = start + frame_size
                if end > len(raw_blob):
                    continue
                frames.append(
                    SpriteFrame(
                        width=width,
                        height=height,
                        rgba=raw_blob[start:end],
                        duration_ms=duration_ms,
                    )
                )
            if frames:
                sequences[str(state_key)] = tuple(frames)

        if not sequences:
            return None
        pack = SpritePack(width=width, height=height, sequences=sequences)
    except Exception:
        return None

    if asset_dir is None:
        _PACK_CACHE = pack
    return pack
