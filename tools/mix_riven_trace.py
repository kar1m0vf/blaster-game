"""Render a real Blaster SDL game-clock audio trace to a WAV for a frame capture.
BLASTER_AUDIO_TRACE=... enables the trace during the run. Do NOT make up events.
Depends on numpy, ffmpeg; no game runtime dependencies or external assets.
"""
import argparse, json, math, subprocess, wave
from pathlib import Path
import numpy as np

SR=32000
PACK=Path(__file__).resolve().parents[1]/'blaster/art/audio/riven'
def read(name, channels):
    p=subprocess.run(['ffmpeg','-nostdin','-v','error','-i',str(PACK/(name+'.ogg')),'-f','f32le','-ar',str(SR),'-ac',str(channels),'-'],capture_output=True,check=True)
    return np.frombuffer(p.stdout,dtype='<f4').reshape(-1,channels)
def mix(events,start,duration,include_score=True):
    n=round(duration*SR); start=round(start*SR/1000); finish=start+n
    out=np.zeros((n,2),np.float32)
    pointer=min([start]+[round(e['ms']*SR/1000) for e in events]); song=read('cinders_beyond_the_rim',2) if include_score else None
    cursor=0; playing=False; paused=False; g=0; sounds={}; lanes={}; master=.6
    def advance(end):
        nonlocal pointer,cursor
        if end<=pointer:return
        d=end-pointer; a=max(start,pointer); b=min(end,finish)
        if not paused:
            if b>a:
                offs=a-pointer; k=b-a; dest=out[a-start:b-start]
                if playing and include_score:
                    u=(np.arange(k)+cursor+offs)%len(song); dest+=song[u]*g
                for key,o,loud in lanes.values():
                    f=sounds[key]; j=o+offs; usable=min(len(f)-j,k)
                    if usable>0:dest[:usable]+=f[j:j+usable]*loud
            if playing:cursor+=d
            for lane,(key,o,loud) in list(lanes.items()):
                if o+d>=len(sounds[key]):del lanes[lane]
                else:lanes[lane]=(key,o+d,loud)
        pointer=end
    for e in sorted(events,key=lambda e:e['ms']):
        time=round(e['ms']*SR/1000)
        if time>=finish:break
        advance(time)
        op=e['op']
        if op=='start': playing=True;paused=False;cursor=0;g=e['gain'];lanes.clear()
        elif op=='volume':
            g=e['music_gain']; master=e['gain']; lanes={lane:(key,o,master) for lane,(key,o,_) in lanes.items()}
        elif op=='pause':paused=True
        elif op=='resume':paused=False
        elif op=='stop': playing=False
        elif op=='effect':
            key=e['key']
            if key not in sounds:sounds[key]=read(key,1) # mono Sound maps identically into both SDL outputs
            lanes[e['lane']]=[key,0,e['gain']]
    advance(finish)
    return out
def main():
    ap=argparse.ArgumentParser(description=__doc__);ap.add_argument('trace',type=Path);ap.add_argument('out',type=Path)
    ap.add_argument('--start-ms',type=float,required=True);ap.add_argument('--duration',type=float,required=True)
    ap.add_argument('--no-score',action='store_true',help='Export exactly the recorded effects only, e.g. to edit a continuous score across a multi-take montage.')
    a=ap.parse_args(); events=[json.loads(x) for x in a.trace.read_text().splitlines() if x.strip()]
    result=mix(events,a.start_ms,a.duration,not a.no_score);peak=np.max(np.abs(result))
    if peak>1: print('WARNING: hard clipping would occur, scaling this exported clip once.');result*=.97/peak
    with wave.open(str(a.out),'wb') as w:
        w.setnchannels(2);w.setsampwidth(2);w.setframerate(SR)
        w.writeframes((np.clip(result,-1,1)*32767).astype('<i2').tobytes())
    print(f'{len(events)} trace events; {len(result)/SR:g}s stereo; peak={20*math.log10(max(1e-10,peak)):.1f} dBFS')
if __name__=='__main__':main()
