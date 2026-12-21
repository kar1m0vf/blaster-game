"""Native victory composition; Game owns the result's input and persistence."""
from functools import lru_cache
from pathlib import Path
import math

import pygame

from . import settings
from .orbit_sprites import ship_frame
from .riven_type import display_surface


_SIZE=(1280,720)
_BONE=(242,230,209)
_ASH=(198,186,172)
_COPPER=(223,159,105)
_HAIR=(104,79,63)
_INK=(16,18,22)


@lru_cache(maxsize=1)
def _dawn():
    """A quieter pixel horizon built over the game's own sky texture."""
    art=Path(__file__).with_name("art")
    # Preserve the precise native composition without a per-pixel render on the
    # first win. The original painter below remains an asset-missing fallback.
    try:
        return pygame.image.load(str(art/"orbit_victory_dawn.png"))
    except (OSError,pygame.error):
        pass
    try:
        sky=pygame.transform.scale(pygame.image.load(str(art/"orbit_sky.png")),(640,360))
    except (OSError,pygame.error):
        sky=pygame.Surface((640,360))
        sky.fill((17,23,33))
    field=pygame.Surface((640,360))
    cols=[]
    for x in range(640):
        horizon=147+(x-457)**2*.000245
        exposure=math.exp(-((x-483)/211)**2)
        cols.append((horizon,exposure))
    for y in range(360):
        for x,(horizon,exposure) in enumerate(cols):
            sky_r,sky_g,sky_b,_=sky.get_at((x,y))
            d=y-horizon
            mood=math.exp(-abs(d)/(45 if d<0 else 26))*exposure
            ripples=(.85+.15*math.sin(y*.31+x*.013+math.sin(x*.054)*1.5))
            glow=mood*ripples
            rim=exposure*math.exp(-abs(d)/2.5)
            # Warm vapor above the arc, cool soot on the face beneath it.
            if d<0:
                sun=max(0.,1.-math.hypot((x-491)/16,(y-137)/17))
                dust=math.sin((x*.017-y*.24)+math.sin(x*.061)*.9)
                warm=glow*(.81+.17*dust)+.35*sun
                r=sky_r+96*warm+78*rim;g=sky_g+41*warm+42*rim;b=sky_b+16*warm+20*rim
            else:
                latitude=math.sin(x*.052+y*.23+2*math.sin(x*.025))
                r=15+66*glow+70*rim+3*latitude
                g=19+36*glow+39*rim+2*latitude
                b=26+20*glow+18*rim+2*latitude
            # A readably dark area behind score and action text, not a panel.
            wash=.72+.28*min(1,x/450)
            if y>270:
                wash*=1-.18*(y-270)/90
            field.set_at((x,y),(min(255,int(r*wash)),min(255,int(g*wash)),min(255,int(b*wash))))
    for i in range(149):
        x=(29+i*313)%640
        y=(83+i*107)%142
        horizon,exposure=cols[x]
        if y>horizon-15: continue
        l=round((28+i*13%42)*(1-.28*exposure))
        if i%13==0:
            field.set_at((x,y),(l+7,l+1,l-2))
        else:
            field.set_at((x,y),(l,l+3,l+6))
    # Ground line and worn orbital ring guides echo the game without reusing
    # the start screen's centered ship-and-planet composition.
    try:
        tether=pygame.image.load(str(art/"orbit_tether.png"))
        tether=pygame.transform.flip(tether,True,False)
        tether.set_alpha(76)
        field.blit(tether,(122,-14))
    except (OSError,pygame.error):
        pass
    return pygame.transform.scale(field,_SIZE)


class VictoryScreen:
    def __init__(self, game):
        self.start=pygame.time.get_ticks()
        self.frame=pygame.Surface(_SIZE)
        self.shade=pygame.Surface(_SIZE)
        self.shade.fill((10,12,16))
        self.rows={}
        self.load=game._ship_loadout()
        self.total=max(1,int(game.run_final_wave))
        self.completed=max(0,min(int(game.wave),self.total))
        self.sectors=list(game.run_sector_names)
        self.last_sector=game._run_sector_name(game._run_sector_for_wave())
        self.score=int(game.score)
        self.actions=[pygame.Rect(151,574,200,49),pygame.Rect(367,574,192,49)]
        self.backdrop=_dawn()

    def buttons(self, size):
        sx,sy=size[0]/_SIZE[0],size[1]/_SIZE[1]
        return [pygame.Rect(round(r.left*sx),round(r.top*sy),round(r.right*sx)-round(r.left*sx),
                            round(r.bottom*sy)-round(r.top*sy)) for r in self.actions]

    def text(self,text,col,size,width,height=0, fixed=False):
        key=(text,col,size,width,height,fixed)
        if key not in self.rows:
            image=display_surface(text,col,size,width=width,height=height,
                                  min_size=max(15,size-9),fixed_advance=fixed) if height else None
            if image is None:
                fallback=pygame.font.Font(None,size)
                image=fallback.render(text,True,col)
                if image.get_width()>width:
                    image=pygame.transform.smoothscale(image,(width,image.get_height()))
            self.rows[key]=image
        return self.rows[key]

    def place(self,text,col,size,x,y,width=300,height=0, *, center=False,right=False,fixed=False):
        pic=self.text(text,col,size,width,height,fixed)
        xx=x-pic.get_width()//2 if center else x-pic.get_width() if right else x
        self.frame.blit(pic,(xx,y))
        return pic

    def _checkpoints(self):
        x0,y=152,457
        room=976
        step=room/self.total
        self.place("WAVES CLEARED",_ASH,20,x0,y-37,270)
        self.place(f"{self.completed:02d} / {self.total:02d}",_BONE,26,x0+room,y-40,190,20,right=True)
        for i in range(self.total):
            start=x0+round(i*step)
            width=max(2,round((i+1)*step)-round(i*step)-8)
            col=_COPPER if i<self.completed else (84,73,69)
            pygame.draw.rect(self.frame,col,(start,y,width,3))
            pygame.draw.line(self.frame,_BONE if i+1==self.completed else col,(start,y-5),(start,y+7))
            self.place(f"{i+1:02d}",_BONE if i<self.completed else _ASH,19,
                       start+width//2,y+14,min(58,width),13,center=True)
        for i,label in enumerate(self.sectors):
            a=math.floor(i*self.total/len(self.sectors))
            b=math.floor((i+1)*self.total/len(self.sectors))
            if a==b:continue
            x=x0+round((a+b)*step/2)-4
            self.place(label.upper(),_ASH,16,x,y+39,round((b-a)*step)-16,center=True)

    def render(self,screen,selected,saved,now,fps=None):
        self.frame.blit(self.backdrop,(0,0))
        progress=min(1.,max(0.,(now-self.start)/760))
        if progress<1.:
            self.shade.set_alpha(round(58*(1-progress)**2))
            self.frame.blit(self.shade,(0,0))
        self.place("RIVEN ORBIT  /  FLIGHT RECORD",_COPPER,23,640,66,500,18,center=True)
        self.place("RUN COMPLETE",_BONE,83,640,104,720,64,center=True)
        self.place(self.last_sector.upper()+" CLEARED",_ASH,25,640,185,595,20,center=True)
        pygame.draw.line(self.frame,_HAIR,(468,230),(812,230),1)
        pygame.draw.line(self.frame,_COPPER,(603,230),(677,230),1)
        self.place("FINAL SCORE",_ASH,20,152,299,220)
        self.place(f"{self.score:d}",_BONE,58,149,326,396,44,fixed=True)
        self.place("AIRFRAME",_ASH,20,598,299,250)
        self.place(self.load["name"].upper(),_BONE,42,596,327,325,35)
        self.place(self.load["weapon"],_ASH,25,599,374,290)
        art=ship_frame(self.load["id"],(now//170)%3,3,(137,154))
        hero=art.get_rect(midbottom=(1016,394+round(4*math.sin(now*.0014))))
        self.frame.blit(art,hero)
        self._checkpoints()
        for i,(btn,label) in enumerate(zip(self.actions,("MAIN MENU","SCORE SAVED" if saved else "SAVE SCORE"))):
            focus=i==selected and not(i==1 and saved)
            if focus:
                pygame.draw.rect(self.frame,_BONE,btn)
            else:
                pygame.draw.rect(self.frame,(24,25,28),btn)
                pygame.draw.rect(self.frame,_HAIR,btn,1)
            ink=_INK if focus else (_ASH if i==1 and saved else _BONE)
            img=self.text(label,ink,25,btn.w-32,19)
            self.frame.blit(img,img.get_rect(center=btn.center))
        pygame.draw.line(self.frame,_HAIR,(151,651),(1129,651))
        self.place("Left / Right  Choose     Enter  Confirm     Esc  Main menu",_ASH,19,151,666,638)
        if saved:
            self.place("Saved to High Scores",_COPPER,20,1129,589,235,right=True)
        if settings.SHOW_FPS and fps is not None:
            self.place(f"{fps:.0f} / {settings.FPS} FPS",_ASH,17,1129,666,150,right=True)
        if screen.get_size()==_SIZE:
            screen.blit(self.frame,(0,0))
        else:
            screen.blit(pygame.transform.smoothscale(self.frame,screen.get_size()),(0,0))
