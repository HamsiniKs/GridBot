"""
Typography loader for GridBot.

Loads bundled Inter static font weights (Regular, Medium, SemiBold) from
assets/fonts/ with a clean system-font fallback if font files are unavailable.
"""

from pathlib import Path
import pygame

_FONTS_DIR = Path(__file__).resolve().parent.parent / "assets" / "fonts"

_FONT_FILES = {
    "regular": _FONTS_DIR / "Inter-Regular.ttf",
    "medium": _FONTS_DIR / "Inter-Medium.ttf",
    "semibold": _FONTS_DIR / "Inter-SemiBold.ttf",
}

_font_cache: dict[tuple[str, int], pygame.font.Font] = {}


def get_font(weight: str, size: int) -> pygame.font.Font:
    """Return a cached Inter font for weight in {'regular', 'medium', 'semibold'}."""
    key = (weight, size)
    if key in _font_cache:
        return _font_cache[key]

    ttf_path = _FONT_FILES.get(weight)
    if ttf_path is not None and ttf_path.exists():
        font = pygame.font.Font(str(ttf_path), size)
    else:
        sys_name = "segoeuisemibold" if weight == "semibold" else "segoeui"
        font = pygame.font.SysFont(sys_name, size, bold=(weight == "semibold"))

    _font_cache[key] = font
    return font
