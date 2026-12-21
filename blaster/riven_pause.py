"""Frozen-battle pause artwork. Paints only when the menu changes."""
from pathlib import Path

import pygame

from .riven_type import display_surface

BONE = (239, 225, 203)
COPPER = (202, 143, 104)
CHARCOAL = (12, 15, 21)
MUTED = (166, 163, 162)
HAIRLINE = (58, 55, 56)


class PauseDisplay:
    """One frozen logical frame and cached button art, never the live battlefield."""

    def __init__(self, screen, font, items, descriptions):
        self.screen = screen
        width, height = screen.get_size()
        frame = screen.copy()
        self.backdrop = frame.copy()
        self.viewport = None
        if width >= 960:
            # UI-free backdrop: only the inset contains the held scene and its text.
            self.backdrop.fill(CHARCOAL)
            try:
                sky = pygame.image.load(str(Path(__file__).with_name("art") / "orbit_sky.png"))
                self.backdrop.blit(pygame.transform.smoothscale(sky, (width, height)), (0, 0))
            except (OSError, pygame.error):
                pass
        plate = pygame.Surface(screen.get_size(), pygame.SRCALPHA)
        plate.fill((*CHARCOAL, 108 if width >= 960 else 104))

        panel_w = min(434, width - 36)
        panel_h = 439
        margin = max(18, min(61, width // 19))
        left = width - panel_w - margin if width >= 960 else (width - panel_w) // 2
        panel = pygame.Rect(left, max(8, (height - panel_h) // 2), panel_w, panel_h)
        pygame.draw.rect(plate, (7, 8, 12, 116), panel.move(7, 8))
        pygame.draw.rect(plate, (*CHARCOAL, 244), panel)
        pygame.draw.rect(plate, (*HAIRLINE, 255), panel, 1)
        # Two small contrast anchors, not a full neon frame.
        pygame.draw.line(plate, COPPER, panel.topleft, (panel.left + 36, panel.top), 2)
        pygame.draw.line(plate, COPPER, (panel.right - 13, panel.bottom - 1), (panel.right - 1, panel.bottom - 1), 1)
        self.backdrop.blit(plate, (0, 0))

        self.label_font = pygame.font.SysFont(None, 22)
        self.index_font = pygame.font.SysFont(None, 19)
        self.row_font = font
        if width >= 960:
            # Show the whole paused field beside the controls, not underneath them.
            # One rescale per pause, never part of the gameplay render or resize path.
            x0 = max(24, min(52, width // 24))
            avail_w = panel.left - x0 - 34
            scale = min(avail_w / width, (height - 112) / height, 1)
            fw, fh = round(width * scale), round(height * scale)
            self.viewport = pygame.Rect(x0, panel.centery-fh//2, fw, fh)
            self.backdrop.blit(pygame.transform.smoothscale(frame, (fw, fh)), self.viewport)
            rim = self.viewport.inflate(2, 2)
            pygame.draw.rect(self.backdrop, HAIRLINE, rim, 1)
            pygame.draw.line(self.backdrop, COPPER, rim.topleft, (rim.left+34, rim.top), 1)
            self._text(self.backdrop, self.index_font, "BATTLE SNAPSHOT", COPPER, (x0, rim.top-24))
            stamp = self.index_font.render("FRAME HELD", True, MUTED)
            self.backdrop.blit(stamp, (rim.right-stamp.get_width(), rim.top-24))
        x = panel.left + 28
        y = panel.top
        pygame.draw.rect(self.backdrop, COPPER, (x, y + 27, 6, 6))
        self._text(self.backdrop, self.index_font, "RUN ON HOLD", COPPER, (x + 13, y + 24))
        title = display_surface("PAUSED", BONE, 71, width=panel.width-56, height=53, min_size=43)
        if title is None:
            fallback = pygame.font.SysFont(None, 68, bold=True)
            title = fallback.render("PAUSED", True, BONE)
        self.backdrop.blit(title, (x, y + 50))

        rule = (panel.right - 28, y + 115)
        pygame.draw.line(self.backdrop, HAIRLINE, (x, rule[1]), rule)
        self.rects = [pygame.Rect(x, y + 137 + i*72, panel.width - 56, 63)
                      for i in range(len(items))]
        self.button_states = [
            (self._button(rect.size, i, item, descriptions[item], False),
             self._button(rect.size, i, item, descriptions[item], True))
            for i, (rect, item) in enumerate(zip(self.rects, items))
        ]
        pygame.draw.line(self.backdrop, HAIRLINE, (x, y + 365), (rule[0], y + 365))
        self._shortcut("ESC", "Resume", x, y + 384)
        self._shortcut("ENTER", "Select", x + 106, y + 384)
        self._shortcut("W / S", "Move", x + 224, y + 384)

    @staticmethod
    def _text(surface, font, text, color, pos):
        img = font.render(text, True, color)
        surface.blit(img, pos)
        return img.get_width()

    def _shortcut(self, key, action, x, y):
        width = self.index_font.size(key)[0] + 13
        pygame.draw.rect(self.backdrop, (33, 31, 35), (x, y, width, 23))
        pygame.draw.rect(self.backdrop, HAIRLINE, (x, y, width, 23), 1)
        self._text(self.backdrop, self.index_font, key, BONE, (x + 6, y + 5))
        self._text(self.backdrop, self.index_font, action, MUTED, (x + width + 8, y + 5))

    def _button(self, size, i, name, description, active):
        button = pygame.Surface(size)
        button.fill((37, 31, 33) if active else (22, 24, 30))
        pygame.draw.rect(button, (150, 106, 83) if active else (48, 47, 52), button.get_rect(), 1)
        if active:
            pygame.draw.rect(button, COPPER, (0, 0, 3, size[1]))
            arrow_x = size[0] - 26
            pygame.draw.lines(button, COPPER, False, [(arrow_x-5, 26), (arrow_x, 31), (arrow_x-5, 36)], 2)
        self._text(button, self.index_font, f"0{i + 1}", COPPER if active else MUTED, (15, 18))
        self._text(button, self.row_font, name, BONE, (46, 10))
        self._text(button, self.label_font, description, (199, 190, 180) if active else MUTED, (46, 37))
        return button

    def draw(self, selected):
        self.screen.blit(self.backdrop, (0, 0))
        for i, (rect, states) in enumerate(zip(self.rects, self.button_states)):
            self.screen.blit(states[i == selected], rect)
        pygame.display.flip()
