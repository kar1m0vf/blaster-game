"""Render the two synchronized Riven Orbit score stems from original notation.

Offline authoring only: Python, NumPy, SciPy and FFmpeg/libvorbis.
Pass a directory containing the recorded VSCO 2 Community Edition samples,
with the upstream Strings/ and Percussion/ paths unchanged. Nothing is fetched.

The same exposed F–E–A–B-flat–A cello idea and same section recordings from the
approved shorter audition are used. This full loop has two complementary
stems. Both must start at the same sample, with the boss stem initially silent.
"""
import argparse
from pathlib import Path
import re
import subprocess
import warnings

import numpy as np
from scipy import signal
from scipy.io import wavfile

RATE = 44_100
DURATION = 118.400
FRAMES = round(RATE * DURATION)
DEST = Path(__file__).resolve().parents[1] / 'blaster/art/audio/riven'
FOLDERS = {
    'cello': 'Strings/Cello Section/susvib',
    'trem': 'Strings/Cello Section/trem',
    'viola': 'Strings/Viola Section/susvib',
    'bass': 'Strings/Solo Contrabass/SusNV',
}
PANS = {'cello': -.19, 'trem': .13, 'viola': .24, 'bass': -.07}
SHIFT = {'cello': 12, 'trem': 12, 'viola': 12, 'bass': 12}
# The source region labels in this pack use the audition's verified octave
# convention; 'A2' etc. correspond to the next MIDI octave in this sample map.
NOTES = 'C C# D D# E F F# G G# A A# B'.split()
# Freeze the audition's chosen takes even when the full upstream library is present.
TAKES = {
    'cello': r'susvib_(A2|B1|C1|D2|E1|F2)_v[13]_1',
    'trem': r'trem_(A2|D2|F2)_v[12]_1|trem_(B1|E1)_v1_1',
    'viola': r'ViolaEns_susvib_(A3|C4|D3|E4|F3)_v[12]_1',
    'bass': r'BKCtbss_SusNV_(A1|C#2|D1|E1)_v1_rr1',
}


def midi(s):
    name, octave = re.fullmatch(r'([A-G]#?)(\d)', s).groups()
    return 12 * (1 + int(octave)) + NOTES.index(name)

class Orchestra:
    def __init__(self, root):
        self.source = root
        self.cache = {}
        self.catalog = {}
        for part, name in FOLDERS.items():
            entries = []
            for p in sorted((root / name).glob('*.wav')):
                if not re.fullmatch(TAKES[part],p.stem):
                    continue
                m = re.search(r'_([A-G]#?\d)_v(\d)', p.name)
                if m:
                    entries.append((p, midi(m[1]) + SHIFT[part], int(m[2])))
            if not entries:
                raise FileNotFoundError(f'Missing recorded samples: {root / name}')
            self.catalog[part] = entries

    def load(self, p, transpose, kind):
        key = (p, transpose)
        if key in self.cache:
            return self.cache[key]
        with warnings.catch_warnings():
            warnings.filterwarnings('ignore', message='Chunk.*')
            fs, x = wavfile.read(p)
        if np.issubdtype(x.dtype, np.integer):
            scale = -float(np.iinfo(x.dtype).min)
            x = x.astype(np.float32) / scale
        else:
            x = np.array(x, dtype=np.float32)
        if x.ndim == 1:
            x = np.column_stack((x, x))
        x = signal.resample(x, int(len(x) * RATE / fs * 2 ** (-transpose / 12)), axis=0)
        cut = 64 if kind in ('bass', 'perc') else (102 if kind == 'trem' else 98)
        hipass = signal.butter(2, cut, 'highpass', fs=RATE, output='sos')
        lopass = signal.butter(2, 4700 if kind != 'perc' else 3300, 'lowpass', fs=RATE, output='sos')
        x = signal.sosfilt(lopass, signal.sosfilt(hipass, x, axis=0), axis=0).astype(np.float32)
        frame = RATE // 40
        chunks = min(len(x), 3 * RATE) // frame
        rms = np.sqrt(np.mean(x[:chunks * frame].reshape(-1, frame, 2) ** 2, axis=(1, 2)))
        ref = np.percentile(rms, 80)
        x /= max(ref, .003)
        self.cache[key] = x
        return x

    def note(self, bus, part, n, t, d, db, hard=False, attack=.2, release=.7, pan=None):
        n = midi(n)
        path, root, velocity = min(self.catalog[part], key=lambda row: (abs(row[1]-n), (row[2]>1)!=hard, row[0]))
        self.place(bus, self.load(path, n-root, part), t, d, db, PANS[part] if pan is None else pan, attack, release, .34)

    @staticmethod
    def place(bus, x, t, d, db, pan, attack, release, arc):
        start = round(t * RATE) % FRAMES
        length = min(round(d * RATE), len(x))
        if length <= 1:
            return
        u = np.arange(length, dtype=np.float32) / RATE
        env = np.sin(np.pi/2*np.clip(u/attack, 0, 1)) ** 2
        env *= np.sin(np.pi/2*np.clip(((length-1)/RATE-u)/release, 0, 1)) ** 2
        env *= 1-arc + arc*np.sin(np.pi*np.arange(length)/length) ** 1.2
        y = x[:length] * env[:,None] * np.sqrt([1-pan, 1+pan]) * 10**(db/20)
        first = min(length, FRAMES-start)
        bus[start:start+first] += y[:first]
        if first < length:
            bus[:length-first] += y[first:]

    def drum(self, bus, n, hit, rr, time, volume, transpose, length=3.9):
        p = self.source / 'Percussion/Timpani' / f'Timpani{n}_Hit_v{hit}_rr{rr}_Sum.wav'
        self.place(bus, self.load(p, transpose, 'perc'), time, length, volume, .07, .007, 1.07, 0)

    def roll(self, bus, n, time, volume, length, transpose):
        p = self.source / 'Percussion/Timpani/Rolls' / f'Timpani{n}_Roll_v3_rr1_Sum.wav'
        self.place(bus, self.load(p, transpose, 'perc'), time, length, volume, -.03, .7, .85, .42)

def arrange(orch):
    base = np.zeros((FRAMES, 2), dtype=np.float32)
    upper = np.zeros_like(base); drums = np.zeros_like(base)
    # I. Descent and intercept: the original audition's opening phrase verbatim.
    bass_lines = [
        ('D2',0.00,6.5,-26),('D2',7.7,6.4,-28),
        ('D2',15.97,5.5,-23),('D2',21.34,4.6,-26),('C#2',26.5,4.6,-25),('D2',31.4,6.5,-25),
        ('D2',39.1,5.8,-27),('A2',45.3,4.6,-31),('D2',50.8,5.7,-27),('C#2',57.3,3.4,-29),
        ('D2',61.4,6.1,-26),('G2',68.4,5.2,-31),('A2',73.9,3.8,-30),
        ('D2',78.9,6.4,-26),('F2',86.05,5.05,-27),('C#2',91.7,4.3,-27),('D2',96.4,5.9,-26),
        ('D2',104.4,6.5,-29),('A2',111.7,3.4,-33),('D2',116.55,3.9,-31),
    ]
    main_cello = [
        ('F3',.65,2.9,-23),('E3',3.25,2.8,-24),('A3',5.8,2.0,-26),('A#3',8.65,2.8,-24),('A3',11.0,2.5,-24),
        # II. Original encounter, with the louder section carried by the overlay.
        ('D3',15.95,3.7,-21),('F3',18.98,2.9,-23),('E3',21.55,2.45,-25),('A3',24.0,3.35,-22),
        ('G#3',27.0,2.1,-24),('F3',29.0,3.4,-23),('E3',32.3,2.9,-26),('D3',34.9,3.6,-25),
        # III. Motif divided between registers; falling answer over a light pedal.
        ('C4',39.24,3.34,-25),('A#3',42.20,2.68,-25),('G3',45.57,2.31,-26),('F3',47.62,2.9,-24),
        ('E3',51.18,2.97,-25),('C4',54.66,2.15,-25),('A3',56.42,2.05,-27),('G#3',58.39,2.7,-26),
        ('D3',61.9,3.05,-25),('F3',64.39,3.36,-24),('G3',67.43,2.83,-24),('A3',69.85,3.1,-25),
        ('A#3',72.58,3.09,-24),('A3',75.37,2.77,-24),
        # IV. Widest regular-wave register, still preserving space for SFX.
        ('F3',79.34,2.86,-23),('E3',81.78,2.06,-25),('D4',83.83,3.84,-24),
        ('C4',87.10,2.74,-25),('A#3',89.44,2.51,-24),('A3',91.85,2.84,-25),('G#3',94.37,2.8,-24),
        ('F3',97.3,3.45,-23),('E3',100.23,2.97,-26),
        # V. A slightly altered reprise with an interlocking bowed tail.
        ('F3',104.28,3.24,-24),('E3',107.21,2.74,-26),('A3',109.63,2.03,-27),
        ('G3',111.43,1.92,-26),('F3',113.19,2.1,-28),('E3',115.47,1.86,-31),
        ('A3',117.15,2.0,-34),
    ]
    inner = [
        ('A4',2.55,4.0,-33),('E4',7.0,3.6,-32),('F4',10.2,4.0,-30),
        ('A4',16.0,4.6,-33),('D4',22.1,3.4,-32),('E4',27.72,4.1,-33),('A4',33.5,4.15,-33),
        ('D4',39.45,4.4,-34),('F4',44.27,3.65,-32),('C4',49.1,2.82,-33),('F4',52.13,3.34,-32),
        ('E4',56.65,3.73,-32),('F4',61.90,5.2,-33),('D4',67.2,3.22,-34),('E4',73.32,4.45,-32),
        ('A4',79.33,4.0,-31),('E4',84.18,3.75,-33),('F4',88.51,2.93,-34),('E4',92.21,3.7,-34),
        ('A4',96.82,4.3,-31),('F4',102.36,4.13,-34),('E4',107.7,4.6,-35),
        ('D4',112.95,4.21,-33),('A3',116.58,3.24,-36),
    ]
    for n,t,d,v in bass_lines:
        orch.note(base,'bass',n,t,d,v,attack=.79, release=1.22)
    for n,t,d,v in main_cello:
        orch.note(base,'cello',n,t,d,v,hard=15.5<t<35,attack=.25, release=.78)
    for n,t,d,v in inner:
        orch.note(base,'viola',n,t,d,v,attack=.65, release=1.0)
    # Additive boss orchestration: softer entries cue a shadow, not a second song.
    # Stable common-tone fifths & suspensions align with whichever act is playing.
    trem = [
        ('A3',-.52,3.8,-27),('E3',3.19,3.4,-29),('F3',6.1,3.6,-27),('A#3',9.29,3.78,-28),('A3',12.62,4.18,-27),
        ('A3',16.4,4.4,-22),('F3',20.5,3.8,-25),('A#3',24.7,3.8,-23),('E3',28.0,4.4,-24),('F3',32.3,3.3,-26),
        ('D3',35.4,4.2,-27),('A3',39.4,3.62,-24),('D3',42.69,3.45,-28),('A3',45.84,3.67,-26),
        ('F3',49.01,3.94,-27),('D3',52.43,3.88,-26),('E3',56.8,4.4,-25),('A3',60.96,5.1,-24),
        ('D3',65.65,4.82,-26),('A#3',69.94,3.7,-26),('E3',73.26,5.28,-24),
        ('A3',77.9,5.46,-23),('F3',83.14,4.38,-24),('D3',87.04,5.5,-25),
        ('E3',92.22,4.42,-24),('A3',96.27,4.72,-21),('E3',100.7,4.12,-26),
        ('D3',104.55,4.75,-26),('A3',108.72,3.65,-28),('G3',111.93,4.29,-28),
        ('D3',115.71,4.04,-28),
    ]
    exposed_viola = [
        ('D4',-.72,4.8,-28),('F4',3.67,3.66,-27),('E4',7.31,3.58,-27),('A4',10.82,5.28,-28),
        ('E4',16.28,3.65,-23),('F4',19.45,3.15,-22),('A4',22.45,4.25,-23),
        ('G#4',26.5,2.9,-24),('F4',29.1,3.7,-24),('D4',33,5.3,-24),
        ('E4',38.15,4.16,-27),('D4',42.3,3.3,-26),('A4',45.48,3.8,-27),('E4',49.2,3.2,-28),
        ('G4',52.31,3.72,-26),('F4',55.72,3.97,-27),('E4',59.0,3.1,-29),
        ('A4',62.1,5.27,-24),('C5',66.8,3.01,-26),('F4',69.63,3.23,-25),('A4',72.54,4.7,-25),
        ('D5',77.1,5.38,-24),('A4',81.81,4.52,-24),('F4',85.97,4.7,-24),('E4',90.32,4.15,-24),
        ('G#4',94.13,3.61,-25),('A4',97.53,3.39,-24),('D4',100.31,4.12,-26),
        ('A4',104.0,4.75,-27),('G4',108.53,3.11,-28),('F4',111.48,3.47,-29),('E4',114.83,4.3,-30),
    ]
    for n,t,d,v in trem:
        orch.note(upper,'trem',n,t,d,v,hard=True,attack=.48,release=.98)
    for n,t,d,v in exposed_viola:
        orch.note(upper,'viola',n,t,d,v,hard=True,attack=.29,release=.92,pan=.34)
    accents = [
        (2,1,2,5.8,-27,2.4),(1,1,1,11.1,-27,-3.5),
        (1,3,1,16.0,-19,-3.5),(2,1,2,18.1,-28,2.4),(1,1,2,20.6,-29,-3.5),
        (1,3,2,23.1,-24,-3.5),(2,1,1,25.6,-27,2.4),(1,1,1,27.45,-28,-3.5),
        (1,3,1,30.7,-23,-3.5),(1,1,2,33.1,-29,-3.5),
        (2,1,1,38.1,-27,2.4),(1,1,2,43.8,-26,-3.5),(1,3,2,48.2,-25,-3.5),
        (2,1,2,54.5,-27,2.4),(1,1,1,59.05,-26,-3.5),(1,3,1,62.9,-22,-3.5),
        (2,1,1,68.35,-25,2.4),(2,1,2,73.2,-27,2.4),(1,3,2,77.1,-21,-3.5),
        (1,1,1,82.5,-25,-3.5),(1,3,1,86.7,-23,-3.5),(2,1,1,90.6,-28,2.4),
        (1,1,2,94.44,-26,-3.5),(1,3,2,97.95,-22,-3.5),(2,1,2,102.6,-28,2.4),
        (1,1,1,108.5,-30,-3.5),(1,1,2,114.4,-30,-3.5),
    ]
    for job in accents:
        orch.drum(drums,*job)
    for n,t,db,d,sh in [(1,14.5,-34,2.15,-3.5),(2,60.55,-35,2.02,2.4),(1,75.15,-34,2.47,-3.5),(1,95.85,-35,2.47,-3.5)]:
        orch.roll(drums,n,t,db,d,sh)

    # Circular early reflections with true wrap at the loop point; no silence reset.
    def room(x):
        dry=x.copy()
        for secs,gain in [(0.043,.072),(.097,.052),(.161,.031),(.277,.019)]:
            x+=np.roll(dry[:,::-1],round(secs*RATE),axis=0)*gain
        return x
    # Headroom per mix: boss drums soft, lower peaks than trigger-pulled shots.
    # These factors retain the original short audition's relative tone and space.
    room(base)
    room(upper)
    room(drums)
    base*=.79
    boss=upper*.67 + drums*.26
    # Soft knee catches the strongest rare accents only, not the bowed texture.
    def knee(x, k, peak):
        mag=np.abs(x)
        return np.sign(x)*np.where(mag<=k, mag, k+(peak-k)*np.tanh((mag-k)/(peak-k)))
    return knee(base,.28,.43).astype(np.float32),knee(boss,.19,.31).astype(np.float32)

def encode(path, out, quality):
    title='Orbital Descent' if path.stem.endswith('strings') else 'Orbital Descent – Boss orchestration'
    subprocess.run([
        'ffmpeg','-v','error','-nostdin','-y','-f','f32le','-ar',str(RATE),'-ac','2','-i','pipe:0',
        '-c:a','libvorbis','-q:a',str(quality),'-metadata','title='+title,str(path)
    ],input=out.astype('<f4',copy=False).tobytes(),check=True)

def main():
    ap=argparse.ArgumentParser(description=__doc__);ap.add_argument('--samples',required=True,type=Path)
    ap.add_argument('--out',type=Path,default=DEST);ap.add_argument('--quality',type=float,default=2.8)
    args=ap.parse_args();args.out.mkdir(parents=True,exist_ok=True)
    b,h=arrange(Orchestra(args.samples))
    encode(args.out/'orbit_strings.ogg',b,args.quality)
    encode(args.out/'orbit_boss.ogg',h,args.quality)
    print(f'{FRAMES} frames per stem ({DURATION:.3f}s at {RATE} Hz); peaks {abs(b).max():.3f}/{abs(h).max():.3f}; full mix {abs(b+h).max():.3f}')
    print('Total encoded bytes:',sum((args.out/f).stat().st_size for f in ['orbit_strings.ogg','orbit_boss.ogg']))

if __name__=='__main__':
    main()
