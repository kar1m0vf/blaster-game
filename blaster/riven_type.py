"""Optional display type. Missing, invalid or unsupported artwork uses caller fallback."""
from functools import lru_cache
from pathlib import Path
import pygame
from string import ascii_letters, digits

FONT_PATH = Path(__file__).resolve().parents[1] / "assets" / "fonts" / "RivenDisplay-Regular.ttf"
# SDL_ttf metrics can report the .notdef replacement as a real measurement.
# Use the authored cmap's supported repertoire so localized text stays legible.
GLYPHS = frozenset(ascii_letters + digits + " !#%'()+,-./:;=?[\\]_|×–—−")


@lru_cache(maxsize=36)
def _load(path, point_size):
    try:
        return pygame.font.Font(str(path), point_size)
    except (OSError, pygame.error):
        return None


def display_surface(text, color, size, *, width, height, min_size=None, fixed_advance=False):
    """Fit visible ink without letter clipping; return None for a classic text fallback."""
    if not text or not GLYPHS.issuperset(text) or not pygame.font.get_init():
        return None
    min_size = max(1, size-7) if min_size is None else max(1, min_size)
    for attempt in range(size, min_size-1, -1):
        face = _load(FONT_PATH, attempt)
        if face is None:
            return None
        try:
            if any(m is None for m in face.metrics(text)):
                return None
            if face.size(text)[0] > width:
                continue
            surface = face.render(text, True, color)
            bounds = surface.get_bounding_rect(min_alpha=1)
            if fixed_advance:
                # Same origin and glyph cells when the leading/trailing digit changes.
                # Vertically, use an all-digit reference instead of the current score.
                digits = face.render("0123456789", True, color).get_bounding_rect(min_alpha=1)
                bounds = pygame.Rect(0, digits.y, surface.get_width(), digits.height)
            if 0 < bounds.width <= width and 0 < bounds.height <= height:
                return surface.subsurface(bounds).copy()
        except pygame.error:
            _load.cache_clear()
            return None
    return None
