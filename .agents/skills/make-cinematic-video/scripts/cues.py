"""Map beat-indexed events to an edit's frame and PCM clocks without cumulative rounding."""
from fractions import Fraction as F
from itertools import accumulate
import sys, argparse, json
from timeline import read, write_new, need

def q(x):
    return F(str(x))

def make(edit,score):
    fps,hz=q(edit['fps']),int(edit['rate'])
    origin=q(score.get('origin_frame',0))
    tempo=[(q(m['beat']),q(m['bpm'])) for m in score['tempo']]
    need(tempo and tempo[0][0]==0 and fps>0 and hz>0 and all(b>0 for _,b in tempo),'Start tempo at beat 0 and use positive rates')
    need(all(x[0]<y[0] for x,y in zip(tempo,tempo[1:])),'Use ascending tempo changes')
    offsets=list(accumulate(((y[0]-x[0])*60/x[1] for x,y in zip(tempo,tempo[1:])),initial=origin/fps))
    def time(beat):
        i=max(j for j,(b,_) in enumerate(tempo) if b<=beat)
        return offsets[i]+(beat-tempo[i][0])*60/tempo[i][1]
    events=[]
    for e in score['events']:
        beat,span=q(e['beat']),q(e.get('beats',0))
        need(beat>=0 and span>=0 and e.get('id'),'Each cue needs an id and nonnegative beat/duration')
        t=time(beat)
        end=time(beat+span)
        need(0<=t*fps<edit['frames'] and end*fps<=edit['frames'],'Event outside the cut: '+e['id'])
        i=round(t*fps)
        if i>=edit['frames']: i=edit['frames']-1
        shot=next(s for s in edit['shots'] if s['start']<=i<s['start']+s['frames'])
        events.append(dict(event=e,shot=shot['id'],frame=i,local_frame=i-shot['start']+shot['local'],
                           frame_exact=round(float(t*fps),7),prepare_frame=round(float(t*fps-q(e.get('lead_frames',0))),7),
                           release_frame=round(float(end*fps),7),sample=round(t*hz),end_sample=round(end*hz)))
    return sorted(events,key=lambda e:e['sample'])
if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('manifest')
    p.add_argument('score')
    p.add_argument('output')
    a=p.parse_args()
    try:
        events=make(read(a.manifest),read(a.score))
        write_new(a.output,events)
        print('Mapped',len(events),'events, offsets are absolute except local_frame')
    except (ValueError,KeyError,OSError,ZeroDivisionError,TypeError,StopIteration) as exc:
        sys.exit('Invalid edit, tempo or event: '+str(exc))
