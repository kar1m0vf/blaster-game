"""Optional two-stage tactical run. Never instantiated by the eight-wave campaign."""
from functools import lru_cache

import pygame

from . import settings
from .entities import BossEnemy, EnemyBullet, FloatingText
from .main import Game
from .riven_type import display_surface

BONE=(239,225,203)
DIM=(172,164,155)
COPPER=(222,143,93)
HOT=(251,182,98)
COOL=(163,211,198)
DARK=(13,16,22)
RIM=(96,75,60)


def _text(surface,text,pos,col=BONE,size=20,*,center=False,width=450,display=False):
    image=display_surface(text,col,size,width=width,height=size,min_size=max(15,size-5)) if display else None
    if image is None:
        image=pygame.font.Font(None,size).render(text,True,col)
        if image.get_width()>width:
            image=pygame.transform.smoothscale(image,(width,image.get_height()))
    surface.blit(image,(pos[0]-image.get_width()//2 if center else pos[0],pos[1]))


class PressurePulse(EnemyBullet):
    """A live swept pulse with exactly the width of its telegraphed lane."""
    def __init__(self,lane_left,y,width):
        super().__init__(lane_left+width//2,y,speed=27.5)
        self.image=pygame.Surface((width,18),pygame.SRCALPHA)
        self.image.fill((158,55,36,215))
        pygame.draw.line(self.image,(254,157,94),(0,8),(width-1,8),4)
        pygame.draw.line(self.image,(255,222,154),(0,10),(width-1,10),2)
        for x in range(3,width-6,19):
            pygame.draw.line(self.image,(233,113,69),(x,2),(x+9,10),2)
        self.rect=self.image.get_rect(topleft=(lane_left,y))
        self.swept=self.rect.copy()
        self.pos_x=float(self.rect.x)
        self.pos_y=float(self.rect.y)
        self.pressure_lane=True

    def update(self,dt=None):
        before=self.rect.copy()
        super().update(dt)
        self.swept=before.union(self.rect)

    def hits_player(self, player):
        return self.swept.colliderect(player.rect)


class TacticalBoss(BossEnemy):
    """The phase-driven carrier, with committed attacks and a short plated-core recovery."""
    def __init__(self):
        super().__init__(wave=4)
        now=pygame.time.get_ticks()
        self.max_health=114
        self.health=self.max_health
        self.next_attack_at=now+3800
        self.open_until=0
        self.lane_left=0
        self.lane_width=0
        self.pulse_until=0
        self.armored_hits=0
        self.armor_hits=0
        self.core_hits=0
        self.executed_lanes=0
        self.last_core_hit=-1000
        self.last_armor_hit=-1000
        self.last_armor_label=-1000
        self.is_tactical_boss=True
        self.events=[]

    @property
    def core_half_width(self):
        return (63,58,53)[min(2,self.phase-1)]

    def core_open(self, now):
        return 0<self.open_until and now<self.open_until

    def shift_time(self,ms):
        if ms<=0: return
        for name in ("next_attack_at","open_until","telegraph_started_at","telegraph_until",
                     "pulse_until","last_armor_hit","last_core_hit","last_armor_label"):
            old=getattr(self,name)
            if old>0: setattr(self,name,old+ms)

    def maybe_attack(self,now,bullets_group,all_sprites,player_x):
        phase=self._phase_from_health()
        changed=None
        if phase>self.phase:
            self.phase=changed=phase
        if self.telegraph_remaining_ms(now)>0:
            return 0,changed
        if self.telegraph_until:
            pulse=PressurePulse(self.lane_left,max(self.rect.bottom-4,94),self.lane_width)
            bullets_group.add(pulse)
            all_sprites.add(pulse)
            self.open_until=now+1520
            self.pulse_until=now+390
            self.telegraph_until=self.telegraph_started_at=self.telegraph_duration=0
            self.telegraph_kind=""
            self.next_attack_at=now+(4680,4450,4200)[self.phase-1]
            self.executed_lanes+=1
            self.attack_index+=1
            self.events.append(dict(event="lane_fired",ms=now,lane_left=self.lane_left,
                                    lane_width=self.lane_width,core_until=self.open_until))
            return 1,changed
        if now<self.next_attack_at or self.rect.top<50:
            return 0,changed
        self.lane_width=(214,226,238)[self.phase-1]
        self.lane_left=max(10,min(settings.WIDTH-self.lane_width-10,
                                   int(player_x-self.lane_width/2)))
        self.telegraph_started_at=now
        self.telegraph_duration=(1180,1040,930)[self.phase-1]
        self.telegraph_until=now+self.telegraph_duration
        self.telegraph_kind="locked_lane"
        self.events.append(dict(event="lane_locked",ms=now,lane_left=self.lane_left,
                                lane_width=self.lane_width,fire_at=self.telegraph_until))
        return 0,changed

    def resolve_impact(self,bullet,damage,now):
        """The open aperture is a lateral hit corridor through the original collision box."""
        if not self.core_open(now) or abs(bullet.rect.centerx-self.rect.centerx)>self.core_half_width:
            self.armor_hits+=1
            self.armored_hits+=1
            self.last_armor_hit=now
            return True
        self.health-=damage
        self.core_hits+=1
        self.last_core_hit=now
        self.events.append(dict(event="core_hit",ms=now,damage=damage,health=max(0,self.health)))
        return False

    def cue_armor(self,now):
        if now-self.last_armor_label<490:
            return False
        self.last_armor_label=now
        return True


@lru_cache(maxsize=48)
def _lane_shade(width,height,level):
    layer=pygame.Surface((width,height),pygame.SRCALPHA)
    layer.fill((205,76,42,21+level*3))
    pygame.draw.line(layer,(255,135,76,96+level*10),(0,0),(0,height-1),2)
    pygame.draw.line(layer,(255,135,76,96+level*10),(width-1,0),(width-1,height-1),2)
    for y in range(26,height,54):
        mid=width//2
        pygame.draw.lines(layer,(245,125,73,88),False,[(mid-7,y-4),(mid,y),(mid+7,y-4)],2)
    return layer


class TacticalGame(Game):
    """Only the alternate entrypoint opts into combat modifiers and the short mission."""
    ship_tactics=None
    trial_title_caption="TWO-STAGE TACTICAL TRIAL"

    def _reset_round(self,start_timers=True):
        self.ship_tactics=None
        super()._reset_round(start_timers=False)
        self.run_final_wave=2
        self.run_sector_names=("Drift Intercept","Command Spire")
        self.tactical_events=[]
        if not start_timers:
            return
        from .tactics_ship import ShipTactics
        self.ship_tactics=ShipTactics(self)
        if self._ship_loadout().get("start_shield_ms"):
            self.player.apply_powerup("shield",duration_ms=self._ship_loadout()["start_shield_ms"])
        pygame.time.set_timer(self.powerup_event,10500)
        self._start_wave(announce=True,start_timers=True)

    def _recompute_wave_params(self):
        super()._recompute_wave_params()
        if getattr(self,"wave",0)==1:
            self.wave_target_kills=26
            self.current_spawn_time=max(850,int(settings.ENEMY_SPAWN_TIME*1.57))
            self.current_max_enemies=min(8,settings.MAX_ENEMIES)

    def _is_boss_wave(self):
        return self.wave==2

    def _shooter_enemy_count_for_wave(self):
        return 2 if self.wave==1 else 0

    def _start_wave(self,announce=True,start_timers=True):
        super()._start_wave(announce,start_timers)
        if start_timers and self.wave==1:
            self._set_spawn_timer(0)
            self._spawn_wave_shooters()
            self.tactical_events.append({"event":"ordinary_started","wave":1,"targets":self.wave_target_kills})

    def _spawn_boss(self):
        if self.boss_spawned_for_wave:
            return
        boss=TacticalBoss()
        self.enemies.add(boss)
        self.all_sprites.add(boss)
        self.boss_active=True
        self.boss_spawned_for_wave=True
        self._start_shake(3,duration_ms=180)
        self.tactical_events.append({"event":"carrier_started","wave":2,"stock_wave":boss.wave})

    def _spawn_boss_reinforcements(self,boss,phase):
        # Keep the classic phase callouts; separate swarm pressure is already
        # taught in the first stage and must not hide the vulnerable boss core.
        return 0

    def _finish_round(self,outcome):
        self.tactical_events.append({"event":"result","outcome":outcome,"wave":self.wave,"score":self.score})
        if self.ship_tactics:
            self.ship_tactics.release_inputs()
        return super()._finish_round(outcome)

    def _draw_orbit_sprite(self,sprite,treatment,dx,dy,now):
        if isinstance(sprite,PressurePulse):
            self.screen.blit(sprite.image,sprite.rect.move(dx,dy))
        elif getattr(sprite,"kind",None) in ("rail","burst","counter") and isinstance(sprite,pygame.sprite.Sprite):
            self.screen.blit(sprite.image,sprite.rect.move(dx,dy))
        else:
            super()._draw_orbit_sprite(sprite,treatment,dx,dy,now)

    def _shift_tactical_pause(self,ms):
        boss=self._boss_from_enemies()
        if isinstance(boss,TacticalBoss):
            boss.shift_time(ms)
        if self.ship_tactics and hasattr(self.ship_tactics,"shift_time"):
            self.ship_tactics.shift_time(ms)

    def _upgrade_selection_screen(self):
        return _module_screen(self)

    def _draw_tactical_backdrop(self,screen,boss,dx,dy,now):
        if not isinstance(boss,TacticalBoss):
            return
        if boss.telegraph_remaining_ms(now)>0:
            y=max(0,boss.rect.bottom+dy-4)
            height=max(1,settings.HEIGHT-y)
            level=round(8*boss.telegraph_progress(now))
            x=boss.lane_left+dx
            screen.blit(_lane_shade(boss.lane_width,height,level),(x,y))
            pygame.draw.line(screen,COPPER,(x,y),(x+boss.lane_width-1,y),2)
            _text(screen,"LOCKED LANE",(x+boss.lane_width//2,y+12),HOT,18,center=True)
        elif now<boss.pulse_until:
            x=boss.lane_left+dx
            y=max(0,boss.rect.bottom+dy-4)
            pygame.draw.line(screen,(111,55,43),(x,y),(x,settings.HEIGHT),1)
            pygame.draw.line(screen,(111,55,43),(x+boss.lane_width-1,y),(x+boss.lane_width-1,settings.HEIGHT),1)

    def _draw_tactical_foreground(self,screen,boss,dx,dy,now):
        if isinstance(boss,TacticalBoss):
            x=boss.rect.centerx+dx
            y=boss.rect.centery+dy
            if boss.core_open(now):
                core=boss.core_half_width
                for sign in (-1,1):
                    edge=x+sign*core
                    pygame.draw.lines(screen,COOL,False,[(edge,y-11),(edge,y+18),(edge-sign*9,y+23)],2)
                pygame.draw.circle(screen,HOT,(x,y),16,2)
                _text(screen,"CORE EXPOSED",(x,boss.rect.bottom+dy+13),COOL,23,
                      center=True,display=True,width=260)
                meter_duration=getattr(boss,"core_window_ms",1520)
                meter=round(132*min(1,max(0,boss.open_until-now)/meter_duration))
                pygame.draw.line(screen,(61,68,62),(x-66,boss.rect.bottom+dy+40),(x+66,boss.rect.bottom+dy+40),2)
                pygame.draw.line(screen,COOL,(x-66,boss.rect.bottom+dy+40),(x-66+meter,boss.rect.bottom+dy+40),2)
            else:
                flash=now-boss.last_armor_hit<105
                plate=(124,87,71) if flash else (72,58,55)
                pygame.draw.polygon(screen,plate,[(x-15,y-7),(x-8,y-12),(x+8,y-12),(x+15,y-7),
                                                 (x+15,y+7),(x+8,y+12),(x-8,y+12),(x-15,y+7)])
                pygame.draw.line(screen,COPPER,(x-10,y),(x+10,y),2 if flash else 1)
                if not boss.telegraph_remaining_ms(now):
                    _text(screen,"PLATES CLOSED",(x,boss.rect.bottom+dy+10),DIM,19,center=True)
        _text(screen,"SHIFT  Dash   /   Q  Ship ability   /   SPACE  Fire",(20,settings.HEIGHT-26),
              DIM,17,width=440)


def _module_screen(game):
    """One choice between a live, ship-specific option and safe universal alternatives."""
    tactical=game.ship_tactics
    choices=[tactical.upgrade_offer,
             {"id":"hull_patch","title":"Hull Patch","desc":"Recover one hull point.","icon":"HULL"},
             {"id":"pass","title":"Keep Loadout","desc":"Enter with your current equipment.","icon":"SKIP"}]
    positions=[pygame.Rect(148+i*330,254,310,182) for i in range(3)]
    selected=0
    while True:
        dt=game.clock.tick(settings.FPS)
        choice=None
        for event in pygame.event.get():
            if event.type==pygame.QUIT:return "quit"
            if event.type in (pygame.VIDEORESIZE,pygame.WINDOWSIZECHANGED):
                game._handle_window_change()
                continue
            if event.type==pygame.KEYDOWN:
                if event.key==pygame.K_ESCAPE: choice=2
                elif event.key in (pygame.K_LEFT,pygame.K_a):selected=(selected-1)%3
                elif event.key in (pygame.K_RIGHT,pygame.K_d):selected=(selected+1)%3
                elif event.key in (pygame.K_RETURN,pygame.K_SPACE):choice=selected
                elif event.key in (pygame.K_1,pygame.K_2,pygame.K_3):choice=event.key-pygame.K_1
                elif event.key==pygame.K_F11:game._toggle_fullscreen()
            elif event.type in (pygame.MOUSEMOTION,pygame.MOUSEBUTTONDOWN):
                for i,rect in enumerate(positions):
                    if rect.collidepoint(event.pos):
                        selected=i
                        if event.type==pygame.MOUSEBUTTONDOWN and event.button==1:choice=i
                        break
            if choice is not None:
                break
        if choice is not None:
            now=pygame.time.get_ticks()
            if choice==0 and tactical.apply_upgrade(now):
                game.upgrade_pick_count+=1
                game._play_sound("pickup")
            elif choice==1:
                game._apply_upgrade_choice(choices[1])
            game.tactical_events.append({"event":"module_chosen","module":choices[choice]["id"],"ms":now})
            return "chosen"
        now=pygame.time.get_ticks()
        game._draw_orbit_backdrop(dt,now,None,settings.WIDTH//2)
        veil=pygame.Surface((settings.WIDTH,settings.HEIGHT),pygame.SRCALPHA);veil.fill((10,12,17,159))
        game.screen.blit(veil,(0,0))
        _text(game.screen,"DRIFT INTERCEPT CLEARED",(640,100),COPPER,24,center=True,display=True)
        _text(game.screen,"FIT ONE MODULE",(640,134),BONE,53,center=True,display=True,width=710)
        hint=getattr(game,"trial_module_hint","Commander carrier ahead. Read the red lane; strike the open core.")
        _text(game.screen,hint,
              (640,203),DIM,23,center=True,width=720)
        for i,(rect,option) in enumerate(zip(positions,choices)):
            active=i==selected
            pygame.draw.rect(game.screen,(38,32,32) if active else (20,22,28),rect)
            pygame.draw.rect(game.screen,COPPER if active else RIM,rect,2 if active else 1)
            _text(game.screen,("SHIP MODULE","HULL SERVICE","NO CHANGE")[i],(rect.x+17,rect.y+17),COPPER,17,width=260)
            _text(game.screen,option["title"].upper(),(rect.x+17,rect.y+61), BONE,28,
                  display=True,width=rect.w-34)
            words=option["desc"].split()
            rows=[];row=[]
            for word in words:
                if row and pygame.font.Font(None,20).size(" ".join(row+[word]))[0]>rect.w-34:
                    rows.append(" ".join(row));row=[]
                row.append(word)
            if row:rows.append(" ".join(row))
            for line,caption in enumerate(rows[:3]):
                _text(game.screen,caption,(rect.x+17,rect.y+111+line*19),DIM,20,width=rect.w-34)
        _text(game.screen,"Left / Right  Choose     Enter  Confirm     Esc  Keep loadout",
              (640,612),DIM,21,center=True,width=700)
        pygame.display.flip()
