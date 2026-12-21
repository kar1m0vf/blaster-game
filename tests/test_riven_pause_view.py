import pygame

from blaster.menu import _PAUSE_DESCRIPTIONS
from blaster.riven_pause import PauseDisplay


def test_pause_preview_preserves_both_edges_and_never_sits_under_controls(monkeypatch):
    pygame.font.init()
    frame = pygame.Surface((1280, 720))
    frame.fill((40, 43, 46))
    left, right = (20, 180, 75), (201, 52, 63)
    pygame.draw.rect(frame, left, (0, 315, 100, 90))
    pygame.draw.rect(frame, right, (1180, 315, 100, 90))
    before = pygame.image.tobytes(frame, "RGB")
    obj = PauseDisplay(frame, pygame.font.Font(None, 32), list(_PAUSE_DESCRIPTIONS), _PAUSE_DESCRIPTIONS)
    assert before == pygame.image.tobytes(frame, "RGB")
    view = obj.viewport
    assert view and abs(view.width / view.height - 1280 / 720) < 0.005
    assert all(view.right < button.left for button in obj.rects)
    for src, color in ((50, left), (1230, right)):
        point = view.left+round(src*view.width/1280), view.centery
        measured = obj.backdrop.get_at(point)[:3]
        assert all(abs(a-b)<=2 for a,b in zip(measured, color))
    monkeypatch.setattr(pygame.display, "flip", lambda: None)
    obj.draw(0)
    first = pygame.image.tobytes(frame.subsurface(view), "RGB")
    obj.draw(2)
    assert pygame.image.tobytes(frame.subsurface(view), "RGB") == first
