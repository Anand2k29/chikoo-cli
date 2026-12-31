"""Isolated animated Chikoo Seed Sprite companion package.

Public exports are lazy-lightweight so importing `chikoo` adds effectively
zero startup latency or memory overhead until a download actually begins.
"""

from chikoo.ui.companion.capabilities import GraphicsBackend, detect_graphics_backend
from chikoo.ui.companion.controller import ChikooCompanion
from chikoo.ui.companion.state import CompanionState

__all__ = [
    "ChikooCompanion",
    "CompanionState",
    "GraphicsBackend",
    "detect_graphics_backend",
]
