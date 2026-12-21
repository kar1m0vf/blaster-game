"""Native Riven Orbit start screen. Draw-only; menu.py owns navigation."""
import math

import pygame

from . import settings
from .orbit_sprites import ship_frame
from .riven_orbit import RivenOrbit
from .riven_type import display_surface
from .ui import ui_microtext


_SIZE=(1280,720)
_CHARCOAL=(12,15,21)
_BONE=(239,225,203)
_COPPER=(202,143,104)
_ASH=(177,167,155)
_HAIRLINE=(99,78,66)
_DARK_LINE=(51,45,46)
_MENU_HELP={
    "Start Game":"Choose an airframe and begin the run.",
    "Options":"Adjust graphics, frame rate and sound.",
    "High Scores":"View local flight records.",
    "Quit":"Close Blaster.",
}


def _ink(surface,text,color,size,width,height):
    custom=display_surface(text,color,size,width=width,height=height)
    return custom if custom is not None else _plain(surface,text,size,color,width)


def _plain(surface,text,size,color,width):
    # SDL's always-present face is adequate for caption-sized copy.
    face=pygame.font.Font(None,size)
    rendered=face.render(text,True,color)
    if rendered.get_width()>width:
        rendered=pygame.transform.smoothscale(rendered,(width,rendered.get_height()))
    return rendered


def _arrow(surface,x,y,c):
    pygame.draw.line(surface,c,(x-13,y),(x,y),1)
    pygame.draw.lines(surface,c,False,[(x-4,y-4),(x,y),(x-4,y+4)],1)


class _TitlePainter:
    def __init__(self):
        self.scene=pygame.Surface(_SIZE)
        self.frame=pygame.Surface(_SIZE)
        self.shade=pygame.Surface(_SIZE,pygame.SRCALPHA)
        self.log={}
        try:
            self.orbit=RivenOrbit(_SIZE)
        except (OSError,pygame.error):
            self.orbit=None
        width,height=_SIZE
        # Asymmetric exposure: leave the orbit on the right and a genuinely quiet
        # reading field on the left. This is a single plane, not a UI backdrop box.
        for x in range(width):
            blend=min(1.,max(0.,(x-318)/527))
            smooth=blend*blend*(3.-2.*blend)
            a=round(233-196*smooth)
            pygame.draw.line(self.shade,(*_CHARCOAL,a),(x,0),(x,height-1))
        bottom=pygame.Surface((width,100),pygame.SRCALPHA)
        for y in range(100):
            pygame.draw.line(bottom,(*_CHARCOAL,round(129*(y/99)**1.8)),(0,y),(width-1,y))
        self.shade.blit(bottom,(0,height-100))
        self.hero=[ship_frame("vanguard",phase,2,(226,253)) for phase in range(3)]
        self.status=pygame.Surface((340,51),pygame.SRCALPHA)
        self.status.fill((52,39,34,86))
        self.rule_left=88
        self.rule_right=1192

    def text(self,text,color,size,width,height=0):
        tag=(text,color,size,width,height)
        if tag not in self.log:
            if len(self.log)>=86:
                self.log.clear()
            self.log[tag]=(_ink(self.frame,text,color,size,width,height)
                           if height else _plain(self.frame,text,size,color,width))
        return self.log[tag]

    def place(self,text,color,size,width,x,y,height=0,right=False):
        image=self.text(text,color,size,width,height)
        self.frame.blit(image,(x-image.get_width() if right else x,y))
        return image

    def _space(self,now):
        if self.orbit is None:
            self.frame.fill(_CHARCOAL)
            for i in range(62):
                x=480+(i*277+13)%800
                y=(i*131+67)%720
                v=23+(i*17)%30
                pygame.draw.rect(self.frame,(v,v,v+5),(x,y,1+(i%9==0),1))
        else:
            # Same authored plates as gameplay, reblocked for the start screen.
            self.orbit.background(self.scene,None,_SIZE[0]//2,now)
            self.frame.blit(pygame.transform.flip(self.scene,True,False),(0,0))
        self.frame.blit(self.shade,(0,0))

    def _airframe(self,now):
        hero=self.hero[(now//152)%3]
        drift=math.sin(now*.0011)
        cx,cy=926+round(4*math.sin(now*.00068)),354+round(6*drift)
        self.frame.blit(hero,hero.get_rect(center=(cx,cy)))
        # One short exhibition caption. A single tick anchors the sculpture to
        # the design without pretending to add another live instrument panel.
        x,y=778,537
        pygame.draw.line(self.frame,_HAIRLINE,(x,y),(x+28,y))
        self.place("02 / VANGUARD",_BONE,20,205,x+38,y-7,height=16)
        self.place("ARMORED AIRFRAME",_ASH,16,230,x+38,y+18)

    def render(self, items, selected, now, run_caption=None):
        self._space(now)
        self._airframe(now)
        x=self.rule_left
        pygame.draw.line(self.frame,_DARK_LINE,(x,62),(self.rule_right,62))
        pygame.draw.line(self.frame,_COPPER,(x,62),(x+39,62))
        self.place("RIVEN ORBIT",_COPPER,22,205,x,79,height=18)
        self.place("BLASTER",_BONE,106,552,x,126,height=82)
        self.place(run_caption or "EIGHT-WAVE ARCADE RUN",_ASH,19,342,x,217)
        rects=[]
        for index,item in enumerate(items):
            box=pygame.Rect(x,282+index*62,340,51)
            rects.append(box)
            active=index==selected
            c=_BONE if active else _ASH
            if index==0:
                pygame.draw.rect(self.frame,_BONE if active else _CHARCOAL,box)
                pygame.draw.rect(self.frame,_BONE if active else _COPPER,box,1)
                fg=_CHARCOAL if active else _BONE
                label=self.text(item.upper(),fg,26,box.width-72,21)
                self.frame.blit(label,(box.x+19,box.centery-label.get_height()//2))
                _arrow(self.frame,box.right-20,box.centery,fg)
            else:
                if active:
                    self.frame.blit(self.status,box)
                    pygame.draw.line(self.frame,_COPPER,box.topleft,box.bottomleft,2)
                pygame.draw.line(self.frame,_HAIRLINE if active else _DARK_LINE,box.bottomleft,box.bottomright)
                label=self.text(item,c,30,box.width-78)
                self.frame.blit(label,(box.x+19,box.centery-label.get_height()//2))
                if active:
                    _arrow(self.frame,box.right-20,box.centery,_COPPER)
                else:
                    self.place(f"{index+1:02d}",_ASH,17,25,box.right-18,box.centery-7,right=True)
        if 0<=selected<len(items):
            note=_MENU_HELP.get(items[selected],"")
            if note:
                self.place(note,_ASH,20,430,x,550)

        pygame.draw.line(self.frame,_DARK_LINE,(x,628),(self.rule_right,628))
        hints=[("W / S", "Navigate"),("ENTER","Select"),("1–4","Quick select")]
        hx=x
        for key,desc in hints:
            ink=self.place(key,_BONE,18,64,hx,647)
            self.place(desc,_ASH,18,94,hx+ink.get_width()+9,647)
            hx+=137
        live=f"{settings.DIFFICULTY.upper()}   /   {settings.VISUAL_QUALITY.upper()}   /   {settings.FPS} FPS CAP"
        self.place(live,_ASH,19,392,self.rule_right,647,right=True)
        self.place(ui_microtext(),(135,130,127),14,450,x,678)
        return rects


_PAINTER=None


def draw_title(screen,items,selected,now,*,run_caption=None):
    """Draw at native logical resolution and return exactly the painted button regions."""
    global _PAINTER
    if _PAINTER is None:
        _PAINTER=_TitlePainter()
    design_rects=_PAINTER.render(items,selected,now,run_caption)
    width,height=screen.get_size()
    if (width,height)==_SIZE:
        screen.blit(_PAINTER.frame,(0,0))
        return design_rects
    screen.blit(pygame.transform.smoothscale(_PAINTER.frame,(width,height)),(0,0))
    sx,sy=width/_SIZE[0],height/_SIZE[1]
    return [pygame.Rect(round(r.x*sx),round(r.y*sy),round(r.w*sx),round(r.h*sy))
            for r in design_rects]
