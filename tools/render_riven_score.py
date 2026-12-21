"""Authoring source for Riven Orbit: original scores and sound design, no external audio.
Requires only numpy, scipy and an ffmpeg with libvorbis. The game needs none of these.
Composition: Twelve bars of 7/8 (3+2+2), The Broken Meridian, for virtual strings,
low horns, chamber voices, prepared metal, and a slow orbiting orchestra drum.
"""
from pathlib import Path
import argparse
import subprocess, numpy as np
from scipy import signal

S=32000; PI=np.pi; tau=2*PI; R=np.random.default_rng(45017)
parser=argparse.ArgumentParser(description='Render the original v3 combat SFX. The retired score is not exported.')
parser.add_argument('--out',required=True,type=Path,help='Separate output directory for re-rendered effects')
ROOT=parser.parse_args().out
ROOT.mkdir(parents=True,exist_ok=True)
def axis(n):return np.arange(int(S*n))/S
def hz(m):return 440*2**((m-69)/12)
def osc(t,f,p=0):return np.sin(tau*f*t+p)
def curve(t,attack,release):
    return np.minimum(t/max(attack,.00001),1)**.8*np.minimum((len(t)/S-t)/max(release,.00001),1)**1.4
def filt(x,a,b=None):
    return signal.sosfilt(signal.butter(3,[a,b] if b else a,btype='bandpass' if b else 'lowpass',fs=S,output='sos'),x)
def air(t,a,b):
    x=filt(R.normal(0,1,len(t)),a,b);return x/(np.std(x)+1e-10)
def flake(t,nu):return np.sin(tau*np.cumsum(nu)/S)
def encode(name,x,q):
    subprocess.run(['ffmpeg','-nostdin','-hide_banner','-loglevel','error','-y','-f','f32le','-ar',str(S),'-ac',str(x.shape[1] if x.ndim>1 else 1),'-i','pipe:0','-map_metadata','-1','-c:a','libvorbis','-q:a',str(q),str(ROOT/(name+'.ogg'))],input=x.astype('<f4').tobytes(),check=True)
def voicing(m,l,inst):
    t=axis(l); f=hz(m); tilt=R.random()*tau
    if inst=='strings':
        x=np.zeros_like(t)
        for cents in [-7,-2.7,3.8,8.5]:
            ph=tau*f*t*(2**(cents/1200))+.095*osc(t,4.25+R.random(),tilt)+R.random()*tau
            for h in range(1,13): x+=np.sin(ph*h)/(h**1.25)*np.exp(-h*f/2200)
        return (.27*x+.017*air(t,540,2800))*(.83+.17*osc(t,.32,tilt))*curve(t,min(.65,l/3),min(.68,l/2.4))
    if inst=='horn':
        ph=tau*f*t+.19*np.exp(-t/.13)*osc(t,2.8)+.023*osc(t,4.6);env=curve(t,.34,min(.55,l*.4))*(.73+.27*np.sin(PI*t/l))
        x=sum(np.sin(h*ph)*((.26+env*.68)**((h-1)*.5))/h**.90 for h in range(1,10))
        return (x+.015*air(t,300,1500))*env
    if inst=='voice':
        x=np.zeros_like(t)
        for df in [-.003,.002,.005]:
            ph=tau*f*(1+df)*t+.075*osc(t,4.08+R.random(),tilt)+R.random()*tau
            for h in range(1,15):
                g=.31*np.exp(-((h*f-390)/135)**2)+.22*np.exp(-((h*f-840)/165)**2)+.045*np.exp(-((h*f-2150)/350)**2)
                x+=g*np.sin(h*ph)
        return .64*x*curve(t,.85,min(.9,l/2))
    if inst=='bow':
        ph=tau*f*t+.15*osc(t,5,tilt)
        harmonic=sum(np.sin(h*ph)*np.exp(-h*t*1.1)/h**1.05 for h in range(1,9))
        return (harmonic+.065*air(t,570,2400)*np.exp(-t*12))*curve(t,.026,min(.16,l/2))*np.exp(-t*4)
    if inst=='drum':
        ph=tau*(f*t+(.28*(1-np.exp(-t/.025))))
        return (np.sin(ph)*np.exp(-t*4.1)+.24*air(t,96,420)*np.exp(-t*8)+.04*air(t,1000,3600)*np.exp(-t*39))*curve(t,.006,.14)
    if inst=='metal':
        return sum(np.sin(tau*f*k*t)*a*np.exp(-t*(1.6+k*.6)) for k,a in [(1,1),(2.26,.32),(3.94,.2),(5.29,.1)])*curve(t,.004,.19)
cell=.475; bar=7*cell; total=12*bar; length=round(S*total)
music=np.zeros((length,2),float)
def add(start,x,pan,g):
    o=round(start*S)%length; y=x[:,None]*np.array([np.cos((pan+1)*PI/4),np.sin((pan+1)*PI/4)])*g
    n=min(len(y),length-o); music[o:o+n]+=y[:n]
    if n<len(y):music[:len(y)-n]+=y[n:]
chords=[(38,45,53,57),(38,46,53,55),(39,46,53,58),(38,45,52,57),(34,41,48,53),(34,41,51,57),(39,46,50,58),(33,40,49,55),(38,45,53,60),(44,51,55,58),(39,46,51,57),(33,40,52,58)]
# Long phrases are authored independently of block chords, leaving space for combat.
motifs={0:[(0,50,3.7),(4,46,1.8)],1:[(1,45,4.4)],3:[(2,51,2.1),(4.5,50,2.8)],4:[(1,46,5.8)],6:[(0,51,3.0),(4,53,1.8)],7:[(1,49,4.1)],8:[(.5,57,2.1),(3,56,1.5),(5,53,1.8)],9:[(1,51,3.8)],10:[(0,51,3),(4,46,2.1)],11:[(.3,45,3.9)]}
for i,ch in enumerate(chords):
    at=i*bar
    for j,m in enumerate(ch):
        if j==0:add(at-.15,voicing(m-12,bar+.37,'strings'),-.18,.29)
        add(at + j*.039-.13,voicing(m,bar+.36,'strings'),[-.65,.22,-.05,.66][j],[.18,.14,.11,.08][j])
    if i not in (1,4,11):
        add(at+.67,voicing(ch[-1]+(0 if i!=8 else 12),bar-.15,'voice'),.36,.095)
    for b,m,d in motifs.get(i,[]):add(at+b*cell,voicing(m,d*cell,'horn'),-.23,.31)
    pat=[(0,ch[0],1),(1.95,ch[1],.51),(3,ch[0]+12,.76),(5,ch[1],.83)] if i%3!=2 else [(0,ch[0],1),(2.03,ch[1],.63),(3,ch[0]+12,.71),(5.15,ch[0],.85),(6,ch[1],.45)]
    for b,m,g in pat:add(at+b*cell,voicing(m,.53,'bow'),-.39 if b<3 else .19,.24*g)
    if i not in (3,7,11):
        add(at+.01,voicing(ch[0]-12,.97,'drum'),.04,.37)
        if i>3:add(at+5.05*cell,voicing(ch[0]-5,.7,'drum'),.2,.16)
    if i in (2,5,8,10):add(at+4.16*cell,voicing(ch[-1]+12,2.35,'metal'),.72,.08)
# Circular room returns: no cut reverb at the repeat point.
dry=music.copy()
for delay,g in [(.043,.11),(.077,.087),(.139,.068),(.209,.051),(.317,.038),(.497,.029),(.751,.022),(.97,.014)]:
    music+=np.roll(dry[:,::-1],int(delay*S),axis=0)*g
# Keep the old score's seeded random calls above so the effects remain reproducible.
# This build does not export that superseded score.
def make(name,d,fn,level):
    t=axis(d);x=fn(t);x=filt(x,10500);x*=curve(t,.0015,min(d/5,.045));x=np.tanh(x*1.05);x*=level/max(.0001,np.max(np.abs(x)));encode(name,x,4)
def exp(t,h):return np.exp(-t/h)
def bend(t,start,end,k):return np.sin(tau*(end*t+(start-end)*k*(1-np.exp(-t/k))))
def pulse(t):return (.80*bend(t,880,195,.027)+.23*bend(t,430,95,.022))*exp(t,.031)+.15*air(t,1200,5200)*exp(t,.008)
make('twin_pulse',.168,lambda t:pulse(t)+.46*np.pad(pulse(t)[:-1040],(1040,0)),.46)
make('plasma',.32,lambda t:(.55*bend(t,340,61,.085)+.43*flake(t,350*exp(t,.076)+120+54*osc(t,21))+.28*air(t,520,1300))*exp(t,.074),.47)
make('rail',.38,lambda t:.53*air(t,1700,7100)*exp(t,.014)+.55*bend(t,420,37,.021)*exp(t,.112)+.28*(osc(t,801)+.25*osc(t,1234))*exp(t,.085),.53)
make('enemy_shot',.24,lambda t:(.62*bend(t,377,192,.035)+.30*bend(t,635,325,.025)+.15*air(t,800,1700))*exp(t,.060),.33)
make('boss_volley',.42,lambda t:(.65*bend(t,216,47,.049)+.19*bend(t,612,102,.051)+.42*air(t,320,1500))*exp(t,.106),.55)
make('charge',.365,lambda t:(.53*flake(t,170+450*(t/.365)**1.6)+.20*flake(t,352+480*(t/.365)**1.75)+.1*air(t,900,2100))*(.12+.88*np.minimum(t/.19,1))*(.75+.25*osc(t,16)),.43)
make('impact',.12,lambda t:.45*air(t,740,4100)*exp(t,.018)+.62*bend(t,480,145,.012)*exp(t,.024),.34)
make('shield',.28,lambda t:sum(osc(t,n)*exp(t,e)*a for n,e,a in [(709,.078,.55),(1133,.061,.34),(1324,.043,.17)])+.12*air(t,800,2800)*exp(t,.014),.45)
make('hull',.37,lambda t:.70*bend(t,142,43,.024)*exp(t,.083)+.64*air(t,340,2500)*exp(t,.072)+.20*osc(t,306)*exp(t,.095),.65)
def blast(t):return (.76*air(t,40,760)*exp(t,.17)+.3*air(t,1020,5200)*exp(t,.065)+.72*bend(t,126,36,.049)*exp(t,.16))
make('explosion',.56,blast,.53)
make('boss_break',1.24,lambda t:blast(t)+.50*np.pad(blast(t)[:-4380],(4380,0))+.35*air(t,54,380)*exp(t,.41),.65)
make('pickup',.33,lambda t:.62*osc(t,371)*exp(t,.052)+np.where(t>.061,.45*osc(t-.061,556)*np.exp(-np.maximum(t-.061,0)/.08),0),.40)
make('clear',1.18,lambda t:sum(np.where(t>a,osc(t-a,hz(m))*np.exp(-np.maximum(t-a,0)/.23),0)*g for a,m,g in [(0,50,.7),(.1,57,.5),(.26,62,.45)]),.48)
make('defeat',1.15,lambda t:blast(t)*.40+sum(osc(t,hz(m))*g for m,g in [(38,.45),(41,.19),(45,.14)])*exp(t,.4),.62)
print(f'Rendered {len(list(ROOT.glob("*.ogg")))} original combat effects')
