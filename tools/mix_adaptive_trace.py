"""Rebuild the two continuously synchronized layers and real cues from SDL game-clock trace.

Usage: python tools/mix_adaptive_trace.py trace.jsonl output.wav --start-ms 1000 --duration 12
This is offline QA tooling (NumPy + FFmpeg), not imported by the game.
"""
from pathlib import Path
import argparse
import json
import math
import subprocess
import wave

import numpy as np

RATE=44100
PACK=Path(__file__).resolve().parents[1]/"blaster/art/audio/riven"


def decode(key, channels):
    path=PACK/(key+".ogg")
    proc=subprocess.run(["ffmpeg","-nostdin","-v","error","-i",str(path),"-f","f32le",
                         "-ar",str(RATE),"-ac",str(channels),"-"],capture_output=True,check=True)
    return np.frombuffer(proc.stdout,dtype="<f4").reshape(-1,channels)


def mix(events,start_ms,duration,include_score=True):
    begin=round(start_ms*RATE/1000)
    length=round(duration*RATE)
    finish=begin+length
    out=np.zeros((length,2),np.float32)
    pointer=min([begin]+[round(e["ms"]*RATE/1000) for e in events])
    cursor=0
    stems=(None,None)
    gains=(0.,0.)
    paused=False
    data={}
    lanes={}
    def get(key,ch):
        if key is None:
            return None
        if (key,ch) not in data:
            data[key,ch]=decode(key,ch)
        return data[key,ch]
    def advance(end):
        nonlocal pointer,cursor
        if end<=pointer:
            return
        step=end-pointer
        left,right=max(begin,pointer),min(finish,end)
        if not paused:
            if right>left:
                j=left-pointer
                n=right-left
                dest=out[left-begin:right-begin]
                for wavebank,gain in zip(stems,gains):
                    if wavebank is not None and gain>0:
                        idx=(np.arange(n)+cursor+j)%len(wavebank)
                        dest+=wavebank[idx]*gain
                for key,offset,gain in lanes.values():
                    clip=get(key,1)
                    head=offset+j
                    used=min(n,len(clip)-head)
                    if used>0:
                        dest[:used]+=clip[head:head+used]*gain
            if stems[0] is not None:
                cursor+=step
            for lane,(key,offset,gain) in list(lanes.items()):
                if offset+step>=len(get(key,1)):
                    del lanes[lane]
                else:
                    lanes[lane]=(key,offset+step,gain)
        pointer=end
    for event in sorted(events,key=lambda e:e["ms"]):
        t=round(event["ms"]*RATE/1000)
        if t>=finish:
            break
        advance(t)
        kind=event["op"]
        if kind=="start":
            stems=tuple(get(event.get(k),2) if include_score else None for k in ("base","boss"))
            if stems[1] is not None and len(stems[0])!=len(stems[1]):
                raise ValueError("Decoded score stems have unequal sample counts")
            gains=(event["gain"],event.get("boss_gain",0.))
            cursor=0
            paused=False
            lanes.clear()
        elif kind=="score_mix":
            gains=(event["gain"],event.get("boss_gain",0.))
        elif kind=="volume":
            gains=(event.get("music_gain",gains[0]),event.get("boss_gain",gains[1]))
            lanes={lane:(key,offset,event["gain"]) for lane,(key,offset,_) in lanes.items()}
        elif kind=="pause":
            paused=True
        elif kind=="resume":
            paused=False
        elif kind=="stop":
            stems=(None,None)
        elif kind=="effect":
            lanes[event["lane"]]=(event["key"],0,event["gain"])
    advance(finish)
    return out


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("trace",type=Path);p.add_argument("out",type=Path)
    p.add_argument("--start-ms",type=float,required=True);p.add_argument("--duration",type=float,required=True)
    p.add_argument("--no-score",action="store_true")
    args=p.parse_args()
    events=[json.loads(line) for line in args.trace.read_text().splitlines() if line.strip()]
    out=mix(events,args.start_ms,args.duration,not args.no_score)
    peak=max(1e-9,float(np.max(np.abs(out))))
    if peak>1:
        out*=.97/peak
    with wave.open(str(args.out),"wb") as wav:
        wav.setnchannels(2);wav.setsampwidth(2);wav.setframerate(RATE)
        wav.writeframes(np.int16(out*32767).tobytes())
    print(f"{len(events)} events; {len(out)/RATE:.3f}s stereo; pre-limiter {20*math.log10(peak):.1f} dBFS")


if __name__=="__main__":
    main()
