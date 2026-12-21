"""Hand-staged pre-carrier encounters. Only the alternate trial uses this director."""
from dataclasses import dataclass
from functools import lru_cache
import math

import pygame

from . import settings
from .entities import Enemy, EnemyBullet
from .riven_type import display_surface


BONE=(239,225,203)
ASH=(177,170,163)
COPPER=(227,155,100)
RED=(244,145,102)
AQUA=(139,207,196)
ORIGIN=(640,360)  # authored routes use a 1280×720 logical canvas


@dataclass(frozen=True)
class Encounter:
    title: str
    description: str
    direction: str
    groups: tuple
    count: int


ENCOUNTERS=(
    Encounter("SPEARHEAD","Tight chevrons from above.","top",((1480,"spear_a"),(6570,"spear_b")),9),
    Encounter("PINCER","Two wings cross the center. Leave a gap.","sides",((1730,"pincer_a"),(6470,"pincer_b")),8),
    Encounter("ESCORT RELAY","Break the four escorts to expose the relay.","escort",((1840,"escort"),(7180,"scouts")),8),
)
ENCOUNTER_TARGETS=sum(item.count for item in ENCOUNTERS)


def _scene_point(point):
    t,x,y=point
    return t,x*settings.WIDTH/(2*ORIGIN[0]),y*settings.HEIGHT/(2*ORIGIN[1])


def _bezier_keyed(waypoints,age):
    """Continuous piecewise eased route with no on-screen repositioning."""
    x0,y0=waypoints[0][1:]
    if age<=0:
        return x0,y0
    for a,b in zip(waypoints,waypoints[1:]):
        if age<=b[0]:
            u=max(0.,min(1.,(age-a[0])/max(1.,b[0]-a[0])))
            u=u*u*(3.-2.*u)
            return a[1]+(b[1]-a[1])*u,a[2]+(b[2]-a[2])*u
    return waypoints[-1][1:]


class EncounterFlight(Enemy):
    """Original enemy art, hitboxes and score bookkeeping; authored flying paths."""
    def __init__(self,kind,route,*,role="flight",health=None,weapon=None,slot=0):
        super().__init__(etype=kind)
        self.encounter_flight=True
        self.role=role
        self.route=tuple(map(_scene_point,route))
        self.intro=self.route
        self.duration=self.route[-1][0]
        self.age=0.
        self.pass_index=0
        self.escaped=False
        self.guard_links=[]
        self.weapon=weapon
        self.is_sniper=weapon is not None  # native Game.maybe_shoot path
        self.shot_at=900+slot*137
        self.slot=slot
        if health is not None:
            self.max_health=self.health=health
        if role=="relay":
            self.score_reward=235
        self._place(self.route[0][1:])

    def _place(self,center):
        self.rect.center=(round(center[0]),round(center[1]))
        self.pos_x=float(self.rect.x)
        self.pos_y=float(self.rect.y)

    def _turn_back(self):
        """Continue along the perimeter, then re-enter visibly on the same body."""
        w,h=settings.WIDTH,settings.HEIGHT
        x,y=self.route[-1][1:]
        side=-90 if x<w*.5 else w+90
        enter=w*(.27 if side<0 else .73)
        inset=(self.slot%3-1)*42*w/1280
        y_off=h+88
        # Every alternative path is outside the visible canvas until the return
        # crosses the left/right edge. Health and object identity are retained.
        self.route=(
            (0,x,y),(280,x,y_off),(730,side,y_off),(1440,side,h*.24),
            (2140,enter+inset,h*.31+(self.slot%2)*36),(3380,w*.5+inset,h*.62),
            (4730,w*.48+inset,h+100),
        )
        if self.role=="relay":
            # The leader stays ahead of the diving escorts, never entering
            # the player contact band that bypasses projectile armor.
            self.route=self.route[:4]+(
                (2250,enter+inset,h*.29),(3290,w*.52,h*.44),(4790,-112,h*.52),
            )
        self.duration=self.route[-1][0]
        self.shot_at=1870+(self.slot%3)*95
        self.pass_index=1

    def update(self,dt=None):
        step=max(0.,min(60.,1000/60 if dt is None else float(dt)))
        self.age+=step
        if self.age>=self.duration:
            self._place(self.route[-1][1:])
            if self.pass_index:
                self.escaped=True
                self.kill()
                return
            self.age-=self.duration
            self._turn_back()
        center=_bezier_keyed(self.route,self.age)
        now=pygame.time.get_ticks()
        self._frame_idx=(now//120+self._anim_offset)%len(self._frames)
        self.image=self._frames[self._frame_idx]
        self._place(center)

    def is_targetable(self):
        # A visible rim can be shot as soon as it arrives. No hidden entry immunity.
        r=self.rect
        return r.right>0 and r.left<settings.WIDTH and r.bottom>0 and r.top<settings.HEIGHT

    def living_guards(self):
        return [actor for actor in self.guard_links if actor.alive()]

    def absorb_player_damage(self,amount,now=None):
        if self.role=="relay" and self.living_guards():
            self._armor_flash_until=(pygame.time.get_ticks() if now is None else now)+118
            return 0,True
        return super().absorb_player_damage(amount,now)

    def maybe_shoot(self,now,bullets_group,all_sprites,player_x):
        if not self.weapon or self.age<self.shot_at or self.rect.top<29 or self.rect.bottom>settings.HEIGHT*.66:
            return False
        if not self.is_targetable() or self.rect.centerx<20 or self.rect.centerx>settings.WIDTH-20:
            return False
        px=self.rect.centerx
        if self.weapon=="straight":
            velocities=(0.,);speed=4.9;cooldown=1920
        elif self.weapon=="cross":
            velocities=(max(-2.65,min(2.65,(player_x-px)/167.)),)
            speed=5.4;cooldown=1730
        else:  # escort relay: two visibly spaced outward projectiles
            velocities=(-1.65,1.65);speed=4.75;cooldown=1640
        for speedx in velocities:
            shot=EnemyBullet(px,self.rect.bottom-2,speed=speed,speedx=speedx,
                             color=(255,129,96),core_color=(255,218,163))
            bullets_group.add(shot)
            all_sprites.add(shot)
        self.shot_at=self.age+cooldown
        return True


def _spear(version):
    center=625 if version=="spear_a" else 802
    slots=(-2,-1,0,1,2) if version=="spear_a" else (-1.5,-.5,.5,1.5)
    group=[]
    for i,slot in enumerate(slots):
        offset=abs(slot)
        group.append(EncounterFlight(
            "spiky" if offset<.6 else "drone",(
                (0,center+slot*39,-43-offset*83),
                (1050,center+slot*68,149-offset*70),
                (2370,center+slot*93,337-offset*73),
                (4130,center+slot*135,574-offset*51),
                (5280,center+slot*140,818),
            ),role="spear",health=2 if offset<.6 else 1,
            weapon="straight" if i%2==0 else None,slot=i))
    return group


def _pincer(version):
    group=[]
    for i,side in enumerate((-1,1)):
        ox=640+side*720
        for j in (0,1):
            launch_y=(184 if version=="pincer_a" else 244)+j*73
            sign_flip=1 if version=="pincer_a" else -1
            group.append(EncounterFlight(
                "drone" if j==0 else "saucer",(
                    (0,ox+side*j*88,launch_y),
                    (980,640+side*(375+j*67),launch_y+j*17),
                    (2220,640+side*(85+j*64),330+j*57),
                    (3660,640-side*(147+j*74)*sign_flip,500+j*17),
                    (5020,640-side*(195+j*78)*sign_flip,814),
                ),role="pincer",health=2,weapon="cross" if j==0 else None,slot=i*2+j))
    return group


def _relay():
    spine=(
        (0,765,-146),(1490,739,146),(3420,625,291),
        (4710,557,455),(6120,-270,479),
    )
    relay=EncounterFlight("saucer",spine,role="relay",health=8,weapon="spread",slot=4)
    guards=[]
    for i,(ox,oy) in enumerate(((-146,84),(-77,49),(77,49),(146,84))):
        route=tuple((t,x+ox,y+oy) for t,x,y in spine)
        sentry=EncounterFlight("spiky" if abs(ox)>100 else "drone",route,
                               role="escort",health=2,weapon="straight" if i in (0,3) else None,slot=i)
        guards.append(sentry)
    relay.guard_links=guards
    return [*guards,relay]


def _scouts():
    group=[]
    for i,x in enumerate((336,435,522)):
        group.append(EncounterFlight("orb",(
            (0,x,-54-i*57),(920,x+28,128-i*19),(1680,x+146,247+i*41),
            (2930,x+205,462+i*58),(4450,x+217,830),
        ),role="support",health=1,weapon=None,slot=i))
    return group


@lru_cache(maxsize=18)
def _ink(text,color,size,width,display):
    pic=display_surface(text,color,size,width=width,height=size,min_size=max(15,size-4)) if display else None
    if pic is None:
        pic=pygame.font.Font(None,size).render(text,True,color)
        if pic.get_width()>width:
            pic=pygame.transform.smoothscale(pic,(width,pic.get_height()))
    return pic


def _label(screen,text,pos,color=ASH,size=18,width=250,display=False,center=False):
    pic=_ink(text,color,size,width,display)
    screen.blit(pic,(pos[0]-pic.get_width()//2 if center else pos[0],pos[1]))


class EncounterWaves:
    """A deterministic contact director for stage 1 only.

    update is called once after combat. When every contact has either fallen or
    retreated after returning, the original game's upgrade/boss path takes over.
    """
    def __init__(self,game):
        self.game=game
        self.index=0
        self.age=0.
        self.next_group=0
        self.actors=[]
        self.events=[]
        self.intercepted=0
        self.retreated=0
        self.collided=0
        self.resolved=0
        self.finished=False
        self.ready=False
        self.gap=0.
        self.finished_at=0
        self._panel=pygame.Surface((294,86),pygame.SRCALPHA)
        self._panel.fill((12,15,21,218))
        pygame.draw.line(self._panel,(102,75,60,177),(0,0),(293,0))
        pygame.draw.line(self._panel,(*COPPER,233),(0,0),(44,0))

    @property
    def plan(self):
        return ENCOUNTERS[self.index]

    @property
    def incoming_ms(self):
        if self.finished or self.next_group>=len(self.plan.groups):
            return None
        return max(0,self.plan.groups[self.next_group][0]-round(self.age))

    def start(self,now=None):
        if self.ready:
            return
        self.ready=True
        self.game.wave_target_kills=ENCOUNTER_TARGETS
        self.events.append(dict(event="encounter_start",pattern=self.plan.title,
                                ms=pygame.time.get_ticks() if now is None else now))

    def _spawn(self,key,now):
        actors=(_spear(key) if key.startswith("spear") else _pincer(key) if key.startswith("pincer")
                else _relay() if key=="escort" else _scouts())
        self.game.enemies.add(*actors)
        self.game.all_sprites.add(*actors)
        self.actors.extend(actors)
        self.events.append(dict(event="formation_entered",pattern=self.plan.title,group=key,
                                units=len(actors),ms=now))

    def update(self,dt,now):
        if not self.ready or self.finished:
            return
        self.age+=max(0.,min(60.,float(dt)))
        while self.next_group<len(self.plan.groups):
            at,key=self.plan.groups[self.next_group]
            if self.age<at:
                break
            self._spawn(key,now)
            self.next_group+=1
        survivors=[]
        for actor in self.actors:
            if actor.alive():
                survivors.append(actor)
                continue
            if actor.escaped:
                self.retreated+=1;reason="retreated"
            elif actor.health<=0:
                self.intercepted+=1;reason="intercepted"
            else:
                self.collided+=1;reason="collision"
            self.resolved+=1
            self.events.append(dict(event="contact_resolved",pattern=self.plan.title,role=actor.role,
                                    reason=reason,returned=bool(actor.pass_index),ms=now))
        self.actors=survivors
        self.game.wave_kills=self.resolved
        if self.next_group<len(self.plan.groups) or self.actors:
            return
        self.gap+=max(0.,min(60.,float(dt)))
        if self.gap<560:
            return
        if self.index+1>=len(ENCOUNTERS):
            self.finished=True
            self.finished_at=now
            self.game.pending_wave_advance=True
            self.events.append(dict(event="sortie_clear",ms=now,intercepted=self.intercepted,
                                    retreated=self.retreated,collided=self.collided))
            return
        self.index+=1
        self.age=0.
        self.gap=0.
        self.next_group=0
        self.events.append(dict(event="encounter_start",pattern=self.plan.title,ms=now))

    def _markers(self,screen,now):
        ms=self.incoming_ms
        if ms is None or ms>1250:
            return
        w,h=screen.get_size()
        fade=.66+.34*math.sin(now*.011)
        ink=tuple(round(c*(.67+.29*fade)) for c in COPPER)
        if self.plan.direction=="sides":
            for sign in (-1,1):
                base=20 if sign==1 else w-20
                x=base+sign*(6+round(8*(1-ms/1250)))
                y=round(h*.31)
                for i in range(3):
                    yy=y+i*43
                    pygame.draw.lines(screen,ink,False,[(x,yy-11),(x+sign*12,yy),(x,yy+11)],2)
                _label(screen,"INBOUND", (base+(23 if sign==1 else -111),y+118),ink,16,91)
        else:
            positions=(.32,.43,.54,.65,.76) if self.plan.direction=="top" else (.48,.60,.72)
            y=69+round(10*(1-ms/1250))
            for ratio in positions:
                x=round(w*ratio)
                pygame.draw.lines(screen,ink,False,[(x-10,y),(x,y+11),(x+10,y)],2)
                if self.plan.direction=="escort" and ratio==.60:
                    pygame.draw.lines(screen,AQUA,True,[(x,y-9),(x+9,y),(x,y+9),(x-9,y)],2)

    def draw_backdrop(self,screen,now,dx=0,dy=0):
        if self.finished:
            return
        self._markers(screen,now)
        for actor in self.actors:
            if actor.role!="relay" or not actor.is_targetable():
                continue
            cx,cy=actor.rect.centerx+dx,actor.rect.centery+dy
            for escort in actor.living_guards():
                if not escort.is_targetable():
                    continue
                gx,gy=escort.rect.centerx+dx,escort.rect.centery+dy
                pygame.draw.line(screen,(75,116,112),(cx,cy),(gx,gy),1)
                quarter=(round((cx+gx)*.5),round((cy+gy)*.5))
                pygame.draw.circle(screen,(159,206,189),quarter,2)

    def draw_foreground(self,screen,now,dx=0,dy=0):
        if self.finished:
            return
        w,h=screen.get_size()
        x,y=w-312,137
        screen.blit(self._panel,(x,y))
        _label(screen,f"ENCOUNTER {self.index+1:02d} / {len(ENCOUNTERS):02d}",(x+12,y+8),COPPER,16,267)
        _label(screen,self.plan.title,(x+11,y+26),BONE,25,268,display=True)
        ms=self.incoming_ms
        if ms is not None and ms<=1250:
            line={"top":"INBOUND FROM ABOVE","sides":"INBOUND BOTH SIDES","escort":"RELAY GROUP INBOUND"}[self.plan.direction]
            _label(screen,line,(x+12,y+59),RED,18,266)
            width=round(260*(1-ms/1250))
            pygame.draw.line(screen,RED,(x+12,y+79),(x+12+width,y+79),1)
        else:
            _label(screen,self.plan.description,(x+12,y+58),ASH,18,269)
        for actor in self.actors:
            if actor.role!="relay" or not actor.is_targetable():
                continue
            cx,cy=actor.rect.centerx+dx,actor.rect.centery+dy
            guard_count=len(actor.living_guards())
            color=AQUA if guard_count else COPPER
            r=actor.rect.move(dx,dy).inflate(17,13)
            for ax,ay,signx,signy in ((r.left,r.top,1,1),(r.right,r.top,-1,1),
                                     (r.left,r.bottom,1,-1),(r.right,r.bottom,-1,-1)):
                pygame.draw.lines(screen,color,False,[(ax+7*signx,ay),(ax,ay),(ax,ay+6*signy)],2)
            tag=f"RELAY / {guard_count} LINKS" if guard_count else "RELAY EXPOSED"
            _label(screen,tag,(cx,cy+r.height//2+7),color,17,170,center=True)
