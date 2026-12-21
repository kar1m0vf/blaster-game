"""Visual treatment for the original wave-four boss. Read-only observers of game state."""
from pathlib import Path
import math
import pygame
from . import settings
from .riven_type import display_surface


_STEEL = (152, 164, 181)
_BONE = (236, 227, 207)
_ASH = (150, 157, 174)
_RUST = (235, 145, 91)
_SMOKE = (57, 56, 65)
_LEFT_ORIGIN = (12, 9)
_LEFT_WIDTH = 224
_LEFT_HEIGHTS = (134, 160)


def _telemetry_plate(height):
    """One charcoal plate under the left readings, with small Riven-style chamfers."""
    width = _LEFT_WIDTH
    plate = pygame.Surface((width, height), pygame.SRCALPHA)
    edge = [(0,5), (5,0), (width-6,0), (width-1,5),
            (width-1,height-6), (width-6,height-1), (5,height-1), (0,height-6)]
    pygame.draw.polygon(plate, (9, 12, 17, 209), edge)
    pygame.draw.lines(plate, (96, 79, 70, 162), True, edge)
    pygame.draw.line(plate, (188, 134, 99, 214), (5,0), (35,0), 1)
    return plate


class RivenOrbit:
    def __init__(self, size):
        self.size = size
        w, h = size
        self.scale = w / 640
        art_dir = Path(__file__).with_name("art")
        def load(name, scale=True, opaque=False, soft=False):
            image = pygame.image.load(str(art_dir / name))
            image = image.convert() if opaque else image.convert_alpha()
            if not scale:
                return image
            transform = pygame.transform.smoothscale if soft else pygame.transform.scale
            return transform(image, (round(image.get_width()*self.scale), round(image.get_height()*self.scale)))
        self.sky = load("orbit_sky.png", opaque=True)
        def cropped(name):
            image=load(name)
            bounds=image.get_bounding_rect(min_alpha=2)
            return image.subsurface(bounds).copy(), bounds.topleft
        self.moon, self.moon_origin = cropped("orbit_moon.png")
        self.tether, self.tether_origin = cropped("orbit_tether.png")
        self.wreck, self.wreck_origin = cropped("orbit_wreck.png")
        self.wisp = load("orbit_wisp.png", soft=True)
        self.plumes = [self.wisp, pygame.transform.smoothscale(self.wisp, (w, int(h*.37)))]
        self.shadow = pygame.Surface(size)
        self.shadow.fill((8, 5, 10))
        self.wreck_heat = pygame.Surface((round(204*self.scale),round(183*self.scale)),pygame.SRCALPHA)
        for bevel in [
            [(526,359),(575,294),(601,277),(619,245),(639,231)],
            [(620,337),(646,307),(683,286),(706,270)],
            [(579,388),(609,331),(617,323)],
            [(578,282),(585,269),(585,247)],
            [(609,288),(626,276)],
            [(616,279),(627,268)],
        ]:
            pts=[(round((x-510)*self.scale),round((y-214)*self.scale)) for x,y in bevel]
            pygame.draw.lines(self.wreck_heat,(209,86,29,25),False,pts,round(10*self.scale))
            pygame.draw.lines(self.wreck_heat,(235,103,39,47),False,pts,round(5*self.scale))
            pygame.draw.lines(self.wreck_heat,(249,138,65,102),False,pts,round(2.5*self.scale))
            pygame.draw.lines(self.wreck_heat,(250,170,94,193),False,pts,max(1,round(self.scale*.8)))
        self.echo = pygame.Surface((148,100),pygame.SRCALPHA)
        for i in range(22,0,-1):
            pygame.draw.ellipse(self.echo,(202,88,40,52-2*i),(74-i*3,50-i*2,i*6,i*4))
        self.follow = 0.
        self.first_frame = None
        self.signal = 0.0
        self.afterglow = 0.0
        self.last_light_at = None
        self.progress = 0.0
        self.stars = [((i*659+17)%w, (i*227+41)%h, (i*73%19)/20, i%5)
                      for i in range(181)]
        self.font = pygame.font.Font(None, 27)
        self.label = pygame.font.Font(None, 18)
        self.small = pygame.font.Font(None, 16)
        self.number = pygame.font.Font(None, 34)
        self.legend = {}
        self.left_plates = tuple(_telemetry_plate(height) for height in _LEFT_HEIGHTS)

    def background(self, screen, boss, player_x, now):
        if self.first_frame is None:
            self.first_frame = now
        t = max(0, (now-self.first_frame)*.001)
        self.progress = boss.telegraph_progress(now) if boss is not None and boss.telegraph_remaining_ms(now)>0 else 0
        self.signal = math.sin(self.progress * math.pi * .5) ** 1.45
        if self.last_light_at is None:
            self.last_light_at=now
        decay=math.exp(-max(0,now-self.last_light_at)/240.)
        self.afterglow=max(self.signal,self.afterglow*decay)
        self.last_light_at=now
        self.follow += ((player_x-self.size[0]*.5)/self.size[0] - self.follow)*.13
        px = lambda v: round(v*self.scale)
        # Depth planes have distinct trajectories. Only the far objects glow through the mist.
        screen.blit(self.sky, (0, 0))
        w,h=self.size
        for x,y,z,kind in self.stars:
            drift=(.38+.93*z)*t
            level=round(33+19*z+5*math.sin(t*.5+kind))
            pygame.draw.rect(screen,(level,level+3,level+7),(round(x-drift)%w,round(y+.13*drift)%h,1+(kind==0),1))
        moon_x=min(0,px(-4.5-4.1*math.sin(t*.31)-self.follow*8))
        moon_y=px(2.5*math.sin(t*.23)-.8)
        screen.blit(self.moon,(moon_x+self.moon_origin[0],moon_y+self.moon_origin[1]))
        self.plumes[0].set_alpha(round(130+31*math.sin(t*.66)))
        screen.blit(self.plumes[0],(px(-146+110*math.sin(t*.18)),px(135+10*math.sin(t*.20))))
        tx=min(0,px(-10-10*math.sin(t*.4)-self.follow*30)); ty=px(-1+6*math.sin(t*.31))
        screen.blit(self.tether,(tx+self.tether_origin[0],ty+self.tether_origin[1]))
        self.plumes[1].set_alpha(round(164+29*math.sin(t*.57)))
        screen.blit(self.plumes[1],(px(-19+46*math.sin(t*.25)),px(176-15*math.sin(t*.34))))
        # Nearest structural wreck travels visibly farther; still below and behind all play.
        wx=px(-8-21*math.sin(t*.31)-self.follow*126);wy=px(-6+15*math.sin(t*.35))
        screen.blit(self.wreck,(wx+self.wreck_origin[0],wy+self.wreck_origin[1]))
        if self.signal>0:
            self.shadow.set_alpha(round(23*self.signal))
            screen.blit(self.shadow,(0,0))
        # Retain the same amber along several connected bevels a fraction after the discharge.
        # The reflected glow is behind all game elements, without screen flashes or added tells.
        self.wreck_heat.set_alpha(round(19+11*math.sin(t*.81)+139*self.afterglow))
        screen.blit(self.wreck_heat,(wx+px(510),wy+px(214)))
        # Coals span the same warm reaction on the metal and through the broken joints.
        for phase,x,y in [(0.5,234,126),(1.7,357,170),(2.8,412,213),(4.2,466,247),(5.6,514,283),(0.4,565,308),(4.8,607,308),(6,634,289)]:
            near=x>550
            dx,dy=(wx,wy) if near else (tx,ty)
            flicker=.5+.5*math.sin(t*1.82+phase)
            heat=round(29+39*flicker+45*self.signal)
            xv,yv=px(x)+dx,px(y)+dy
            if self.signal>.15 and near:
                self.echo.set_alpha(round(104*self.signal*flicker))
                screen.blit(self.echo,(xv-74,yv-50))
            pygame.draw.line(screen,(heat,round(heat*.60),round(heat*.4)),(xv,yv),(xv+1+(near),yv))
        # Long diffuse fog streaks and squat debris read differently from bright vertical rounds.
        if settings.VISUAL_QUALITY != "Performance":
            for i in range(13):
                edge=i%3
                x=round((i*117+211-t*(7+3*edge))%w)
                y=round((i*209+30+t*(5+edge))%h)
                if w*.30<x<w*.69 and y>h*.27: # avoid the common combat lane
                    continue
                short=i%4==0
                c=(61,54,56) if short else (46,49,57)
                pygame.draw.line(screen,c,(x,y),(x-2-edge,y+int(short)),1)

    def warning(self, screen, boss, dx, dy, now):
        if boss.telegraph_remaining_ms(now)<=0:return
        t=self.progress
        x=boss.rect.centerx+dx; y=boss.rect.centery+dy
        # Two shutters close in on the emitter instead of a huge translucent target circle.
        for sign in (-1,1):
            wing=x+sign*(116-int(18*t))
            points=[(wing+sign*9,y-17),(wing,y-7),(wing,y+7),(wing+sign*9,y+17)]
            pygame.draw.lines(screen,(231,123,73),False,points,2)
            pygame.draw.line(screen,(255,199,131),(wing,y-3),(wing,y+3),2)
        for k in range(5):
            yy=y+56+7*k
            if k<=int(t*5):
                pygame.draw.line(screen,(212-17*k,131-11*k,80-7*k),(x-3,yy),(x+3,yy))
        # Thin aperture echo; part of the surrounding light, not an extra attack hitbox.
        radius=11+round(t*6)
        pygame.draw.arc(screen,(251,175+round(38*t),115+round(40*t)),(x-radius,y-radius,radius*2,radius*2),-.74,.71,1)
        pygame.draw.arc(screen,(246,155+round(34*t),101+round(39*t)),(x-radius,y-radius,radius*2,radius*2),2.45,3.87,1)

    def txt(self, screen, font, text, x, y, col=_ASH, right=False):
        key=(font,text,col)
        if key not in self.legend:
            if len(self.legend)>=160:self.legend.clear()
            self.legend[key]=font.render(str(text), True, col)
        surface=self.legend[key]
        screen.blit(surface,(x-surface.get_width() if right else x,y))

    def display(self, screen, value, x, y, color, size, width, height, *, right=False, fixed_advance=False):
        """Use the display face for key callouts only; microcopy stays in the body font."""
        key=("riven",value,color,size,width,height,fixed_advance)
        if key not in self.legend:
            if len(self.legend)>=160:
                self.legend.clear()
            self.legend[key]=display_surface(value,color,size,width=width,height=height,
                                             min_size=max(17,size-5),fixed_advance=fixed_advance)
        surface=self.legend[key]
        if surface is None:
            self.txt(screen,self.number if size>=30 else self.label,value,x,y,color,right)
        else:
            screen.blit(surface,(x-surface.get_width() if right else x,y))

    def _draw_left_hud(self, game, now):
        screen = game.screen
        combo = game.combo_chain > 1
        screen.blit(self.left_plates[combo], _LEFT_ORIGIN)
        self.txt(screen,self.label,"SCORE",24,17,_STEEL)
        self.display(screen,f"{game.score:d}",24,31,_BONE,33,200,24,fixed_advance=True)
        self.txt(screen,self.label,f"HULL {game.lives}/8",24,61,_BONE)
        for i in range(8):
            x=100+i*8
            pygame.draw.line(screen,_RUST if i<game.lives else _SMOKE,(x,70),(x+4,65),2)
        wave_label,_,_=game._wave_label_and_progress()
        self.txt(screen,self.small,f"WAVE {game.wave:02d}  /  {wave_label}",24,84,_STEEL)
        if combo:
            self.txt(screen,self.label,f"COMBO {game.combo_chain}    ×{game.combo_multiplier:.1f}",24,103,_RUST)
            rem=max(0,1-(now-game.combo_last_kill_at)/max(1,game.combo_timeout_ms))
            pygame.draw.line(screen,_SMOKE,(24,121),(104,121))
            pygame.draw.line(screen,_RUST,(24,121),(24+int(80*min(1,rem)),121))
        y = 107 + 26*combo
        pygame.draw.line(screen,(63,55,54),(24,y-7),(223,y-7))
        load=game._ship_loadout()
        self.txt(screen,self.small,f"{load['short']}  /  {load['weapon']}",24,y,_STEEL)
        self.txt(screen,self.small,f"{settings.DIFFICULTY}   ·   DMG ×{game.player_bullet_damage}   ·   {game.player._base_shoot_cooldown}ms",24,y+14,_STEEL)

    def hud(self, game, boss, now):
        screen=game.screen;w,h=self.size
        self._draw_left_hud(game, now)
        x=w-24;self.txt(screen,self.label,"SYSTEMS",x,17,_STEEL,True)
        entries=[('SHD',game.player.shield,game.player.shield_end),('RPD',bool(game.player.rapid_end),game.player.rapid_end),('DBL',bool(game.player.double_end),game.player.double_end)]
        active=[(k,e) for k,is_on,e in entries if is_on]
        if active:
            for i,(label,e) in enumerate(active):
                self.txt(screen,self.label,f"{label}  {max(0,(e-now)//1000)}s",x,37+18*i,_BONE,True)
        else:self.txt(screen,self.label,"NOMINAL",x,37,_BONE,True)
        if settings.SHOW_FPS:self.txt(screen,self.small,f"FPS {game.clock.get_fps():.0f}/{settings.FPS}",w-24,h-25,_STEEL,True)
        a=w//2-150;b=w//2+150
        if boss is None:
            sector=game._run_sector_for_wave()
            self.display(screen,f"SECTOR {sector:02d}",a,16,_BONE,20,102,16)
            self.txt(screen,self.small,game._run_sector_name(sector).upper(),a+108,18,_ASH)
            self.display(screen,f"WAVE {game.wave:02d}",b,16,_STEEL,19,72,16,right=True)
            pygame.draw.rect(screen,_SMOKE,(a,35,300,3))
            pygame.draw.rect(screen,(176,156,129),(a,35,round(game._run_progress_ratio()*300),3))
            if not game._is_boss_wave():
                label,ratio,_=game._wave_label_and_progress()
                progress=label if game.wave_locked_by_shooters else f"TARGETS   {game.wave_kills}/{game.wave_target_kills}"
                self.txt(screen,self.small, progress,a,46,_ASH)
                pygame.draw.line(screen,_SMOKE,(a+150,49),(b,49))
                pygame.draw.line(screen,(170,161,146),(a+150,49),(a+150+round(150*max(0,min(1,ratio))),49))
            return
        self.display(screen,f"BOSS HP   {boss.health}/{boss.max_health}",a,16,_BONE,20,192,16)
        self.display(screen,f"PHASE {boss.phase:02d}",b,16,_STEEL,19,96,16,right=True)
        pygame.draw.rect(screen,(61,52,62),(a,35,300,3))
        hp=max(0,min(1,boss.health/max(1,boss.max_health)))
        pygame.draw.rect(screen,(207,145,119),(a,35,round(300*hp),3))
        for j in range(1,10):
            pygame.draw.line(screen,(22,22,30),(a+j*30,35),(a+j*30,37))
        left=boss.telegraph_remaining_ms(now)
        if left>0:
            heat=(235,145+round(36*self.signal),91+round(27*self.signal))
            self.txt(screen,self.small,"CHARGING HEAVY ATTACK",a,46,heat)
            prog=boss.telegraph_progress(now)
            pygame.draw.line(screen,_SMOKE,(a+170,50),(b,50))
            pygame.draw.line(screen,heat,(a+170,50),(a+170+int(130*prog),50))
        elif boss.next_attack_at-now<=260:self.txt(screen,self.small,"INCOMING ATTACK",a,46,_RUST)
