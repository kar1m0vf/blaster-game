"""Render the original Cinders Beyond the Rim score. No online assets.

The game plays a committed Ogg and does not depend on any authoring tools.
To regenerate: numpy, scipy, libfluidsynth.so.3, local TimGM6mb.sf2, ffmpeg.
No music from existing films or games is used.
"""
import argparse
import ctypes as C
import math
from pathlib import Path
import subprocess

import numpy as np
from scipy import signal

RATE = 32000
SOUNDFONT = '/usr/share/sounds/sf2/TimGM6mb.sf2'
PACK = Path(__file__).resolve().parents[1] / 'blaster/art/audio/riven'
TITLE = 'Cinders Beyond the Rim'
TAU = 2*math.pi

class Player:
    """Offline SoundFont renderer. Reverb is mixed separately in the room bus."""
    def __init__(self, path):
        self.dll = C.CDLL('libfluidsynth.so.3')
        def bind(name, argtypes, restype=C.c_int):
            f=getattr(self.dll, name);f.argtypes=argtypes;f.restype=restype;return f
        P=C.c_void_p;I=C.c_int;S=C.c_char_p
        self.config=bind('new_fluid_settings',[],P)()
        setting=bind('fluid_settings_setnum',[P,S,C.c_double])
        setting(self.config,b'synth.sample-rate',RATE);setting(self.config,b'synth.gain',.82)
        enable=bind('fluid_settings_setint',[P,S,I]);enable(self.config,b'synth.reverb.active',0);enable(self.config,b'synth.chorus.active',0)
        self.synth=bind('new_fluid_synth',[P],P)(self.config)
        self.font=bind('fluid_synth_sfload',[P,S,I])(self.synth,str(path).encode(),0)
        if self.font<0:raise RuntimeError(f'Could not read {path}')
        self.program=bind('fluid_synth_program_select',[P,I,I,I,I])
        self.on=bind('fluid_synth_noteon',[P,I,I,I]);self.off=bind('fluid_synth_noteoff',[P,I,I])
        self.cc=bind('fluid_synth_cc',[P,I,I,I])
        self.bend=bind('fluid_synth_pitch_bend',[P,I,I]);self.bendsens=bind('fluid_synth_pitch_wheel_sens',[P,I,I])
        self.float=bind('fluid_synth_write_float',[P,I,P,I,I,P,I,I])
        self.clean_synth=bind('delete_fluid_synth',[P],None);self.clean_config=bind('delete_fluid_settings',[P],None)
    def bounce(self, notes, program, frames, rng, detune=0, section=False):
        self.program(self.synth,0,self.font,0,program)
        self.cc(self.synth,0,120,0)
        self.cc(self.synth,0,7,100)
        self.bendsens(self.synth,0,1)
        events=[]
        for t,n,d,vel,expr in notes:
            start=max(0,int(t*RATE));end=min(frames-1,int((t+d)*RATE))
            if end<=start:continue
            events.extend(((start,3,n,vel),(end,0,n,0)))
            # A shaped bow stroke: separate breath points rather than identical note attacks.
            if not section:
                for a,b in [(0,.72),(.15,.9),(.31,1),(.71,.94),(.88,.88),(.985,.73)]:
                    events.append((int(start+a*(end-start)),1,11,int(expr*b)))
                if program in (40,41,42):
                    phase=rng.uniform(0,TAU)
                    for n_sample in range(start,end,int(RATE*.045)):
                        elapsed=(n_sample-start)/RATE
                        vibrato=min(1,elapsed*4)*(.036 if program==42 else .029)*math.sin(TAU*4.5*elapsed+phase)
                        scratch=.035*math.exp(-elapsed/.18)
                        events.append((n_sample,2,0,np.clip(round(8192+(vibrato+scratch+detune)*8192),0,16383)))
        if section:
            self.cc(self.synth,0,11,93);self.bend(self.synth,0,round(8192+detune*8192))
        audio=np.zeros((frames,2),np.float32);cur=0
        addr=audio.ctypes.data
        for pos,op,key,val in sorted(events):
            if pos>cur:self.float(self.synth,pos-cur,addr,cur*2,2,addr,cur*2+1,2);cur=pos
            if op==0:self.off(self.synth,0,key)
            if op==1:self.cc(self.synth,0,key,val)
            if op==2:self.bend(self.synth,0,int(val))
            if op==3:self.on(self.synth,0,key,val)
        if cur<frames:self.float(self.synth,frames-cur,addr,cur*2,2,addr,cur*2+1,2)
        return audio
    def close(self):
        self.clean_synth(self.synth);self.clean_config(self.config)

# 41 bars, alternating 3/4 and 4/4 in long phrases. Breath/reveal/surge/coda.
METER=([3,3,4,3,3,4,3,3]*5)+[3]
BPM = [67]*9+[71]*9+[73]*6+[75]*6+[70]*4+[65]*5+[60]*2
GRID=np.r_[0,np.cumsum([m*60/b for m,b in zip(METER,BPM)])]
# Voices from low cello support to divided violins, not root-position piano blocks.
CHORDS = [
(50,57,64,65), (50,57,60,64), (51,55,62,65), (46,57,60,65),
(48,55,62,63), (48,55,62,67), (51,58,62,65), (50,57,60,64),
(50,57,62,65), (50,57,64,69), (46,53,60,62), (51,58,62,65),
(48,55,62,63), (48,55,63,67), (51,58,65,67), (50,57,64,65),
(50,56,60,64), (49,56,61,65), (46,53,62,67), (46,57,60,65),
(51,55,62,66), (51,58,65,67), (48,55,62,66), (50,57,64,65),
(50,57,64,69), (46,53,60,65), (51,58,62,67), (48,55,63,70),
(53,60,67,68), (51,58,65,67), (50,56,64,65), (50,57,62,67),
(46,58,62,65), (51,58,63,65), (48,55,62,63), (50,57,60,64),
(50,57,64,65), (51,57,62,64), (50,57,60,64), (50,57,60,64), (50,57,60,64)
]
# New leitmotif: the descent A3→F3, then an exposed E4→Eb4 suspension.
# Each reprise changes register, contour, pause, spacing or harmonic implication.
CELLO={
0:[(.15,57,1.47,70)],1:[(.14,53,1.13,66),(1.45,64,1.46,72)],
2:[(0,63,2.20,70),(2.45,55,1.35,58)],3:[(.12,57,2.58,62)],
4:[(.52,60,1.71,67)],5:[(0,58,1.20,70),(1.41,55,1.64,61)],
6:[(0,62,2.51,69)],7:[(.15,64,1.81,67),(2.06,60,.71,62)],
9:[(.06,57,1.70,73)],10:[(.10,53,.9,65),(1.36,64,2.7,77)],11:[(.25,63,2.50,72)],
13:[(.02,55,1.35,74),(1.54,67,1.23,76)],14:[(.1,65,2.7,78)],
15:[(.30,64,1.47,73),(2.01,60,.85,68)],17:[(.08,61,2.65,76)],
18:[(.04,65,1.75,76),(2.08,67,1.54,80)],19:[(0,69,1.54,80),(1.79,65,1.0,72)],
21:[(.32,70,1.33,81),(1.78,67,1.75,76)],22:[(.04,66,2.61,75)],23:[(.14,64,1.26,74)],
24:[(0,69,1.61,86),(1.74,65,1.12,77)],25:[(0,72,2.6,90)],26:[(.10,74,2.64,88)],
27:[(0,75,1.74,86),(1.92,72,.92,81)],28:[(.09,68,2.53,81)],29:[(0,70,1.4,79),(1.63,67,2.2,81)],
30:[(0,65,2.56,84)],31:[(.05,62,1.89,76)],32:[(.38,65,2.08,70)],
34:[(.10,63,1.43,67),(1.59,55,1.93,62)],35:[(.40,57,2.40,64)],
36:[(0,53,1.56,63)],37:[(.66,64,2.55,67)],38:[(.08,63,2.72,65)],
39:[(.24,57,2.31,57)],40:[(.21,50,1.83,51)],
}
VIOLIN={
2:[(1.10,74,2.46,51)],5:[(1.44,75,2.29,53)],7:[(.14,76,2.56,57)],
9:[(1.12,76,1.58,60)],10:[(.25,77,2.71,58)],12:[(.40,74,2.02,59)],
15:[(.08,77,2.77,64)],16:[(.03,76,2.85,60)],17:[(.08,73,2.77,66)],
18:[(0,74,2.2,70),(2.3,77,1.44,70)],19:[(.10,76,2.68,72)],20:[(.1,78,2.42,72)],
21:[(.13,77,1.64,69),(1.94,79,1.91,74)],22:[(.18,78,1.21,75),(1.5,86,1.4,71)],
23:[(.09,84,1.28,66)],24:[(.16,81,1.56,78),(1.77,77,1.02,70)],
25:[(0,84,2.77,84)],26:[(0,86,2.7,86)],27:[(.11,87,1.44,85),(1.75,84,1.09,81)],
28:[(.11,80,2.63,77)],29:[(0,82,1.65,75),(1.92,79,1.84,76)],
30:[(.08,76,2.7,71)],31:[(.15,74,2.6,66)],33:[(0,77,2.7,55)],
34:[(.1,75,2.92,52)],37:[(.5,74,2.64,49)],38:[(.24,76,2.50,50)]
}
def compose(font):
    rng=np.random.default_rng(984)
    last=float(GRID[-1]);frames=int(RATE*last)
    audio=np.zeros((frames,2),np.float32)
    player=Player(font)
    def note(bar,beat,length,pitch,v,exp):
        tick=60/BPM[bar]
        return (float(GRID[bar]+beat*tick),int(pitch),length*tick,int(v),int(exp))
    def put(rows,program,pan,level,detune=0,section=False):
        raw=player.bounce(rows,program,frames,rng,detune,section)
        mid=(raw[:,0]+raw[:,1])*.5
        side=(raw[:,0]-raw[:,1])*.5
        alpha=(1+pan)*math.pi/4
        audio[:,0]+=(mid*math.cos(alpha)+side*.27)*level
        audio[:,1]+=(mid*math.sin(alpha)-side*.27)*level
    put([note(i,b,d,m,v,107) for i,p in CELLO.items() for b,m,d,v in p],42,-.22,.90)
    put([note(i,b,d,m,v,95) for i,p in VIOLIN.items() for b,m,d,v in p],40,.44,.34,detune=.026)
    # Separate players breathe and change weight over the phrases.
    for j,pos in [(0,.12),(1,-.53),(2,.48),(3,.23)]:
        n=[]
        for i,ch in enumerate(CHORDS):
            if i in (0,8,23,40) or (i<8 and (j==0 or (i!=7 and j==2))) or (i>=34 and j in (0,2)):continue
            p=ch[j]+(12 if j==3 and i>=17 and i<32 else 0)
            energy=(0.6 if i<9 else (.9 if i<23 else (1.12 if i<31 else (.84 if i<35 else .64))))
            n.append(note(i,.05+j*.078,METER[i]-.32-j*.08,p,energy*55+rng.integers(-4,4),84))
        put(n,49,pos,(.63,.57,.58,.41)[j],detune=(j-1.5)*.022)
    bow=[]
    for i in range(8,33):
        if i in (16,23):continue
        root,fifth,_,top=CHORDS[i]
        pitches=[root,root+12,fifth,root+12] if i%2 else [root,fifth,root+12,top]
        # Where the threat rises, the viola begins answering inside the bar.
        spots=(0,.75,1.45,2.26) if i<18 else ((0,.54,1.22,1.77,2.39,3.05) if METER[i]==4 else (0,.51,1.26,1.79,2.43))
        for j,b in enumerate(spots):
            if i in (11,14,20) and j==1:continue
            v=64+(7 if i>=24 else 0)+(8 if j in (0,2) else 0)+rng.integers(-6,6)
            bow.append(note(i,b+rng.uniform(.007,.037),.27 if i>18 else .42,pitches[(j+(i%2))%4],v,85))
    put(bow,45,-.39,.55)
    accents=[]
    for i in (8,10,12,15,17,18,20,21,24,25,26,28,29,30,31,33):
        floor=52 if CHORDS[i][0]>=50 else 50
        v=(54 if i<18 else (68 if i<23 else 77))+rng.integers(-4,4)
        accents.append(note(i,.06,1.54,floor,v,86))
        if i in (24,26,27,29):accents.append(note(i,1.55,.37,floor,62,79))
    put(accents,47,.03,.44,section=True)
    accents=[note(i,b,d,m,v,83) for i,b,d,m,v in [(8,.09,1.8,77,49),(14,2.35,1.29,79,54),(17,.77,1.23,77,54),(20,.46,1.74,81,56),(24,1.72,.8,81,62),(29,1.5,2.15,82,63),(31,1.6,1.0,74,55),(35,1.05,1.1,76,50)]]
    put(accents,73,.14,.31)
    player.close()
    def band(x,lo,hi=None):
        return signal.sosfilt(signal.butter(3,[lo,hi] if hi else lo,btype='bandpass' if hi else 'highpass',fs=RATE,output='sos'),x,axis=0).astype(np.float32)
    # Bow-air and distant cymbal lift: broad, soft, and never a synthetic bass drop.
    for i,beats,dur,gain in ((7,1.5,1.95,.021),(15,1.5,2.04,.022),(22,1.03,1.60,.029),(23,.32,2.26,.047),(27,.9,1.55,.029),(30,.5,2.1,.025)):
        a=int((GRID[i]+beats*60/BPM[i])*RATE);d=int(dur*RATE);x=np.arange(d,dtype=np.float32)/d
        air=band(rng.normal(0,1,d),810,4700)
        air*=gain*(.1*x+.9*x**4)*np.minimum(1,(1-x)/.10)
        audio[a:a+d,0]+=air*.72
        audio[a:a+d,1]+=np.roll(air,93)*.63
    # Gently remove the body-boom range that clashed with the old loud brass.
    audio=band(audio,117)
    dry=audio.copy()
    for ms,g in [(23,.105),(36,.071),(63,.068),(99,.054),(137,.049),(179,.044),(239,.038),(317,.030),(421,.023),(518,.018),(671,.013),(870,.009),(1091,.006)]:
        a=int(RATE*ms/1000);audio[a:]+=dry[:-a,::-1]*g
    # Reverb late tail fades below audibility before the opening bow attack.
    audio[:2240]*=np.linspace(0,1,2240,dtype=np.float32)[:,None]
    tail=int(1.05*RATE);audio[-tail:]*=np.linspace(1,0,tail,dtype=np.float32)[:,None]**1.5
    median=np.median(np.abs(audio))
    maxpeak=np.max(np.abs(audio))
    if median<.00001 or maxpeak<.001:raise RuntimeError('No useful output from SoundFont')
    # Transparent headroom: preserve quiet passages, round only exceptional sample peaks.
    saturation=1.15
    audio=np.tanh(audio/maxpeak*saturation)*(.84/math.tanh(saturation))
    return audio
def save(path,audio,codec,opt):
    subprocess.run(['ffmpeg','-nostdin','-hide_banner','-loglevel','error','-y','-f','f32le','-ar',str(RATE),'-ac','2','-i','pipe:0',
                    '-metadata','title='+TITLE,'-metadata','album=Blaster: Riven Orbit',
                    '-c:a',codec,*opt,str(path)],input=np.asarray(audio,dtype='<f4').tobytes(),check=True)
def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--soundfont',default=SOUNDFONT,type=Path)
    p.add_argument('--mp3',type=Path);p.add_argument('--excerpt',type=Path);a=p.parse_args()
    audio=compose(a.soundfont)
    save(PACK/'cinders_beyond_the_rim.ogg',audio,'libvorbis',['-q:a','4'])
    if a.mp3:save(a.mp3,audio,'libmp3lame',['-q:a','2'])
    if a.excerpt:
        part=audio[round(50.0*RATE):round(76.0*RATE)].copy()
        part[:int(.56*RATE)]*=np.linspace(0,1,int(.56*RATE))[:,None];part[-RATE:]*=np.linspace(1,0,RATE)[:,None]
        save(a.excerpt,part,'libmp3lame',['-q:a','2'])
    print(f'{len(audio)/RATE:.3f}s; sections at {[round(float(GRID[i]),1) for i in (0,8,17,24,32,40)]}; {RATE} Hz stereo')
if __name__=='__main__':main()
