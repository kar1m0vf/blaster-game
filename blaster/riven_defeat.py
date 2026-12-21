"""After-action view for a lost run; independent of replay, scoring and run control."""
from pathlib import Path

import pygame

from .riven_type import display_surface
from .ui import render_text_fit

BONE = (239, 225, 203)
ROSE = (217, 153, 139)
COPPER = (197, 143, 115)
MUTED = (175, 164, 162)
DIM = (122, 114, 118)
EDGE = (76, 61, 65)
INK = (12, 15, 21)
FADE_MS = 220

ACTIONS = (
    ("retry", "Retry", "Same ship, from wave 1"),
    ("replay", "Replay", "Review the last moments"),
    ("save", "Save score", "Add this flight to local records"),
    ("menu", "Main menu", "Return to the title screen"),
)


class DefeatDisplay:
    def __init__(self, screen, *, score, wave, total, ship, has_replay):
        self.screen = screen
        self.before = screen.copy()
        self.opened_at = pygame.time.get_ticks()
        self.static = pygame.Surface(screen.get_size()).convert()
        self.static.fill(INK)
        w, h = screen.get_size()
        self.font = pygame.font.SysFont(None, 24)
        self.small = pygame.font.SysFont(None, 20)
        self.row_font = pygame.font.SysFont(None, 30)
        self.large = pygame.font.SysFont(None, 64, bold=True)
        self.cached_frame = None
        self.cached_key = None
        self.presented = None
        self.saved = False
        self.has_replay = has_replay

        try:
            path = Path(__file__).with_name("art") / "orbit_sky.png"
            sky = pygame.image.load(str(path)).convert()
            self.static.blit(pygame.transform.smoothscale(sky, (w, h)), (0, 0))
            veil = pygame.Surface((w, h)).convert()
            veil.fill(INK)
            veil.set_alpha(184)
            self.static.blit(veil, (0, 0))
        except (OSError, pygame.error):
            pass

        left = round(w*.066)
        right = w-left
        top = h//2-228
        panel_height = 444
        rail_width = round(w*.276)
        gutter = 26
        summary = pygame.Rect(left, top, right-left-rail_width-gutter, panel_height)
        rail = pygame.Rect(summary.right+gutter, top, rail_width, panel_height)
        self._rule(left, top-25, right, top-25)
        self._text(self.static, self.small, "BLASTER / FLIGHT RECORD", MUTED, (left, top-52))
        self._text(self.static, self.small, "AFTER ACTION", MUTED, (right, top-52), right=True)
        self._panel(summary, (18, 19, 25))
        self._panel(rail, (18, 19, 25))
        pygame.draw.line(self.static, ROSE, summary.topleft, (summary.left+40, top), 2)
        pygame.draw.line(self.static, COPPER, rail.topleft, (rail.left+28, top), 2)

        x = summary.left+36
        y = summary.top
        self._text(self.static, self.small, "01  /  RUN TERMINATED", ROSE, (x, y+30))
        self._title(self.static, "RUN FAILED", x, y+63, min(475, summary.width-72), 51, size=67)
        self._text(self.static, self.font, "The ship was lost. Your flight record is ready.", MUTED, (x,y+131))
        self._rule(x,y+171,summary.right-36,y+171)
        self._text(self.static,self.small,"FINAL SCORE",COPPER,(x,y+195))
        self._title(self.static, f"{score:d}", x, y+226, summary.width-72,62,size=67)
        self._rule(x,y+307,summary.right-36,y+307)

        col2=x+round((summary.width-72)*.48)
        self._text(self.static,self.small,"WAVE REACHED",MUTED,(x,y+339))
        self._title(self.static,f"{wave:02d} / {total:02d}",x,y+364,col2-x-22,27,size=32)
        self._text(self.static,self.small,"SHIP",MUTED,(col2,y+339))
        self._title(self.static,ship.upper(),col2,y+364,summary.right-34-col2,27,size=32)

        self._text(self.static,self.small,"NEXT ACTION",COPPER,(rail.left+23,rail.top+29))
        self.rects = {}
        self.skins = {}
        for i,(key,label,detail) in enumerate(ACTIONS):
            rect = pygame.Rect(rail.left+23, rail.top+64+i*72, rail.width-46, 62)
            self.rects[key] = rect
            if key == "replay" and not self.has_replay:
                self.skins[key] = self._button(rect.size,i,label,"No replay captured",False,True)
            else:
                self.skins[key] = tuple(self._button(rect.size,i,label,detail,state,False) for state in (False,True))
        self.saved_skin = self._button(self.rects["save"].size,2,"Score saved","Stored in local records",False,True)
        self._rule(rail.left+23,rail.top+363,rail.right-23,rail.top+363)
        keys_x = rail.left+23
        footer = rail.top+385
        self._text(self.static, self.small, "W / S  Move", MUTED,(keys_x,footer))
        self._text(self.static, self.small, "ENTER  Select", MUTED,(keys_x+93,footer))
        self._text(self.static, self.small, "ESC  Main menu", MUTED,(keys_x,footer+22))

    @staticmethod
    def _text(surface, font, message, color, position, *, right=False):
        img = font.render(message, True, color)
        x,y = position
        surface.blit(img,(x-img.get_width() if right else x,y))

    def _title(self, surface, message, x, y, width, height, *, size):
        img=display_surface(message,BONE,size,width=width,height=height,min_size=max(16,size-16))
        if img is None:
            font=self.large if size>42 else self.row_font
            img=render_text_fit(font,message,BONE,width)
        surface.blit(img,(x,y))

    def _rule(self, x, y, x1, y1):
        pygame.draw.line(self.static, EDGE, (x,y),(x1,y1))

    def _panel(self, rect, color):
        # Small cut corners rather than rounded UI chrome.
        x,y=rect.topleft
        r,b=rect.right-1,rect.bottom-1
        outline=[(x,y),(r-10,y),(r,y+10),(r,b),(x+10,b),(x,b-10)]
        pygame.draw.polygon(self.static,color,outline)
        pygame.draw.polygon(self.static,EDGE,outline,1)

    def _button(self, dims, i, label, detail, focus, disabled):
        image=pygame.Surface(dims).convert()
        image.fill((54, 39, 43) if focus else (29, 27, 33))
        pygame.draw.rect(image, ROSE if focus else EDGE, image.get_rect(),1)
        if focus:
            pygame.draw.rect(image,ROSE,(0,0,3,dims[1]))
            x=dims[0]-22
            pygame.draw.lines(image,ROSE,False,[(x-4,25),(x+1,30),(x-4,35)],2)
        self._text(image,self.small,f"{i+1:02d}",COPPER if not disabled else DIM,(13,13))
        self._text(image,self.row_font,label,BONE if not disabled else MUTED,(42,10))
        self._text(image,self.small,detail,MUTED if not disabled else DIM,(42,37))
        return image

    def actions(self):
        return [key for key,_,_ in ACTIONS
                if (key!="replay" or self.has_replay) and (key!="save" or not self.saved)]

    def hit(self, pos):
        return next((key for key in self.actions() if self.rects[key].collidepoint(pos)),None)

    def draw(self, focused, *, force=False):
        key=(focused,self.saved)
        if key != self.cached_key:
            self.cached_frame=self.static.copy()
            for item, rect in self.rects.items():
                if item=="save" and self.saved:
                    image=self.saved_skin
                elif item=="replay" and not self.has_replay:
                    image=self.skins[item]
                else:
                    image=self.skins[item][item==focused]
                self.cached_frame.blit(image,rect)
            self.cached_key=key
        now = pygame.time.get_ticks()
        if force:
            # Returning from Replay / Save shouldn't re-open the death fade,
            # even when the action and its dismissal were both immediate.
            self.opened_at = min(self.opened_at, now-FADE_MS)
        progress=min(1.,max(0.,(now-self.opened_at)/FADE_MS))
        frame_key=(key,progress)
        if frame_key==self.presented and not force:
            return
        self.presented=frame_key
        if progress<1.:
            self.screen.blit(self.before,(0,0))
        alpha=round(255*(1-(1-progress)**2))
        self.cached_frame.set_alpha(alpha if progress<1. else None)
        self.screen.blit(self.cached_frame,(0,0))
        pygame.display.flip()
