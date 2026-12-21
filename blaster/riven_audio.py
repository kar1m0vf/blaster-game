"""Optional Riven Orbit audio: two length-matched music loops and dedicated cue lanes."""
from pathlib import Path
import json
import math
import os

import pygame

PACK = Path(__file__).resolve().parent / "art" / "audio" / "riven"
BASE_SCORE = "orbit_strings"
BOSS_SCORE = "orbit_boss"
MUSIC_LANES = (14, 15)
SFX_GAIN = .72
BASE_GAIN = .92
BOSS_GAIN = .82
CUES = ("twin_pulse", "plasma", "rail", "enemy_shot", "boss_volley", "charge",
        "impact", "shield", "hull", "explosion", "boss_break", "pickup", "clear", "defeat")
GROUPS = ((0, 1, 2), (3, 4, 5), (6, 7), (8, 9), (10,), (11,), (12,), (13,))
GROUP_BY_NAME = dict(zip(CUES, (0,0,0,1,4,5,2,3,6,3,4,2,7,7)))
SPACING = {"shield": 105, "impact": 43, "explosion": 34, "enemy_shot": 35}
DUCK = {"charge": (.76, 235), "impact": (.91, 85), "shield": (.85, 160), "hull": (.79, 195)}


def _sound(name):
    try:
        return pygame.mixer.Sound(str(PACK / (name+".ogg")))
    except (OSError, pygame.error):
        return None


class RivenAudio:
    def __init__(self, volume=.6, music_enabled=True):
        self.master=max(0.,min(1.,volume))
        self.music_enabled=music_enabled
        self.playing=False
        self.paused=False
        self.bank={}
        self.stems=(None,None)
        self.cursor=[0]*len(GROUPS)
        self.last={}
        self.boss_present=False
        self.boss_level=0.
        self.duck_level=1.
        self.duck_goal=1.
        self.duck_until=0
        self.ticked=None
        self.paused_at=None
        self.gains=(0.,0.)
        self.trace=os.environ.get("BLASTER_AUDIO_TRACE") or None
        if self.trace:
            try:
                with open(self.trace,"w",encoding="utf8"):
                    pass
            except OSError:
                self.trace=None
        mixer=pygame.mixer.get_init()
        if not mixer:
            return
        try:
            pygame.mixer.set_num_channels(max(MUSIC_LANES[-1]+1,pygame.mixer.get_num_channels()))
            self.bank={name:sound for name in CUES if (sound:=_sound(name)) is not None}
            base=_sound(BASE_SCORE)
            extra=_sound(BOSS_SCORE) if base is not None else None
            # get_length is measured in the mixer sample rate (after SDL decoding).
            # Never accept two loop durations that would walk out of sync.
            if extra is not None and round(extra.get_length()*mixer[0])!=round(base.get_length()*mixer[0]):
                extra=None
            self.stems=(base,extra)
        except pygame.error:
            pass

    def _mark(self, op, *, tick=None, **meta):
        if not self.trace:
            return
        try:
            with open(self.trace, "a", encoding="utf8") as f:
                ms=pygame.time.get_ticks() if tick is None else tick
                f.write(json.dumps(dict(ms=ms,op=op,**meta),separators=(",",":"))+"\n")
        except OSError:
            self.trace=None

    @staticmethod
    def _mixer_gain(value):
        # Stable SDL 1/128 gain steps make the trace match the applied audio mix.
        return max(0,min(128,int(128*value)))/128.

    def _apply_score(self, now=None, *, force=False, trace=True):
        scale=self.master*self.duck_level if self.music_enabled and self.playing else 0.
        values=(self._mixer_gain(scale*BASE_GAIN*(1-.09*self.boss_level)) if self.stems[0] is not None else 0.,
                self._mixer_gain(scale*BOSS_GAIN*self.boss_level) if self.stems[1] is not None else 0.)
        if not force and values==self.gains:
            return
        self.gains=values
        if pygame.mixer.get_init():
            try:
                for lane,gain in zip(MUSIC_LANES,values):
                    pygame.mixer.Channel(lane).set_volume(gain)
            except pygame.error:
                return
        if trace:
            self._mark("score_mix", tick=now, gain=values[0], boss_gain=values[1])

    def set_volume(self, volume):
        self.master=max(0.,min(1.,float(volume)))
        if not pygame.mixer.get_init():
            return
        try:
            for sound in self.bank.values():
                sound.set_volume(self.master*SFX_GAIN)
            self._apply_score()
            self._mark("volume", gain=self.master*SFX_GAIN, music_gain=self.gains[0], boss_gain=self.gains[1])
        except pygame.error:
            pass

    def toggle(self):
        self.music_enabled=not self.music_enabled
        self._apply_score()

    def start(self):
        now=pygame.time.get_ticks()
        self.playing=False
        self.paused=False
        self.paused_at=None
        self.boss_present=False
        self.boss_level=0.
        self.duck_level=self.duck_goal=1.
        self.duck_until=0
        self.ticked=now
        self.last.clear()
        self.cursor=[0]*len(GROUPS)
        if not pygame.mixer.get_init():
            return
        try:
            pygame.mixer.stop()
            pygame.mixer.unpause()
            self.set_volume(self.master)
            channels=tuple(pygame.mixer.Channel(n) for n in MUSIC_LANES)
            for sound in self.stems:
                if sound is not None:
                    sound.set_volume(0.)
            # Consecutive starts on the same playback device; no later re-trigger
            # when switching layers. Both PCM lengths are held to the same cycle.
            for channel,sound in zip(channels,self.stems):
                if sound is not None:
                    channel.play(sound,loops=-1)
            self.playing=self.stems[0] is not None
            self._apply_score(now,force=True,trace=False)
        except pygame.error:
            self.playing=False
            for lane in MUSIC_LANES:
                try:
                    pygame.mixer.Channel(lane).stop()
                except pygame.error:
                    pass
        finally:
            for sound in self.stems:
                if sound is not None:
                    try:
                        sound.set_volume(1.)
                    except pygame.error:
                        pass
        self._mark("start", tick=now,
                   base=BASE_SCORE if self.playing else None,
                   boss=BOSS_SCORE if self.playing and self.stems[1] is not None else None,
                   gain=self.gains[0] if self.playing else 0.,
                   boss_gain=self.gains[1] if self.playing else 0.)

    def update(self, now, boss_present):
        if not self.playing or self.paused:
            return
        if boss_present!=self.boss_present:
            self.boss_present=boss_present
            self._mark("boss",tick=now,present=boss_present)
        if self.ticked is None:
            self.ticked=now
        dt=now-self.ticked
        # First simulation step after a blocking pause can carry its old tick.
        if dt<=0:
            return
        self.ticked=now
        goal=float(boss_present and self.stems[1] is not None)
        tc=217 if goal>self.boss_level else 146
        self.boss_level=goal+(self.boss_level-goal)*math.exp(-dt/tc)
        goal=self.duck_goal if now<self.duck_until else 1.
        tc=37 if goal<self.duck_level else 153
        self.duck_level=goal+(self.duck_level-goal)*math.exp(-dt/tc)
        self._apply_score(now)

    def pause(self, value):
        if not pygame.mixer.get_init() or self.paused==value:
            return
        now=pygame.time.get_ticks()
        try:
            (pygame.mixer.pause if value else pygame.mixer.unpause)()
            self.paused=value
            self.ticked=now
            if value:
                self.paused_at=now
            else:
                if self.paused_at is not None and self.duck_until>self.paused_at:
                    self.duck_until+=max(0,now-self.paused_at)
                self.paused_at=None
            self._mark("pause" if value else "resume",tick=now)
        except pygame.error:
            pass

    def stop_score(self):
        now=pygame.time.get_ticks()
        self.playing=False
        self.ticked=None
        self.boss_level=0.
        self.boss_present=False
        self.gains=(0.,0.)
        if pygame.mixer.get_init():
            try:
                # Kill music first so leaving a paused game cannot briefly
                # unpause a latent track. Existing one-shot cue policy stays.
                for lane in MUSIC_LANES:
                    pygame.mixer.Channel(lane).stop()
                if self.paused:
                    pygame.mixer.unpause()
                    self._mark("resume",tick=now)
            except pygame.error:
                pass
        self.paused=False
        self.paused_at=None
        self._mark("stop",tick=now)

    def play(self, name):
        sound=self.bank.get(name)
        if sound is None or not pygame.mixer.get_init() or self.paused or self.master<=0:
            return
        now=pygame.time.get_ticks()
        if now-self.last.get(name,-10**8)<SPACING.get(name,0):
            return
        self.last[name]=now
        group=GROUP_BY_NAME[name]
        lanes=GROUPS[group]
        lane=lanes[self.cursor[group]%len(lanes)]
        self.cursor[group]+=1
        try:
            pygame.mixer.Channel(lane).play(sound)
            self._mark("effect", tick=now, key=name,lane=lane,gain=self.master*SFX_GAIN)
            if self.playing and name in DUCK:
                goal,duration=DUCK[name]
                if now>=self.duck_until:
                    self.duck_goal=1.
                self.duck_until=max(self.duck_until,now+duration)
                self.duck_goal=min(goal,self.duck_goal)
        except pygame.error:
            pass
