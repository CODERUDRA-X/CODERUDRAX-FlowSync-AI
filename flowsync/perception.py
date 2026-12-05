"""Offline detection-record replay; no automatic checkpoint deserialization."""
from dataclasses import dataclass
from math import isfinite
from .engine import State
from .network import PCU

VEHICLES=set(PCU)|{'firetruck','police','auto'}
EMERGENCY={'ambulance','firetruck','police'}
@dataclass(frozen=True)
class Detection:
    kind:str; box:tuple; confidence:float; source:str='general'
    def __post_init__(self):
        if len(self.box)!=4 or not all(type(x) in (int,float) and isfinite(x) for x in self.box) or not (0<=self.box[0]<self.box[2]<=1 and 0<=self.box[1]<self.box[3]<=1) or not 0<=self.confidence<=1:raise ValueError('invalid normalized detection')

def iou(a,b):
    x=max(0,min(a[2],b[2])-max(a[0],b[0]));y=max(0,min(a[3],b[3])-max(a[1],b[1]));i=x*y
    return i/((a[2]-a[0])*(a[3]-a[1])+(b[2]-b[0])*(b[3]-b[1])-i)

def fuse(detections,threshold=.5):
    valid=[d for d in detections if d.kind in VEHICLES|{'person'} and d.confidence>=(.85 if d.kind in EMERGENCY else .4) and (d.source=='emergency' if d.kind in EMERGENCY else d.source=='general')]
    valid.sort(key=lambda d:(d.kind in EMERGENCY,d.confidence),reverse=True);out=[]
    for d in valid:
        if not any((d.kind==e.kind or (d.kind in VEHICLES and e.kind in VEHICLES and (d.kind in EMERGENCY or e.kind in EMERGENCY))) and iou(d.box,e.box)>=threshold for e in out):out.append(d)
    return out

def inside(point,poly):
    x,y=point; hit=False
    for (a,b),(c,d) in zip(poly,poly[1:]+poly[:1]):
        if (b>y)!=(d>y) and x<(c-a)*(y-b)/(d-b)+a:hit=not hit
    return hit

class Tracker:
    """Greedy IoU association; not ByteTrack. Expiring IDs, offline replay only."""
    def __init__(self,ttl=3):self.ttl=ttl;self.ids=0;self.tracks={};self.last=-1
    def update(self,tick,detections):
        if type(tick) is not int or tick<=self.last:raise ValueError('nonmonotonic frame')
        self.last=tick;self.tracks={i:(t,d) for i,(t,d) in self.tracks.items() if tick-t<=self.ttl};used=set();out=[]
        for d in fuse(detections):
            options=[(iou(d.box,old.box),i) for i,(_,old) in self.tracks.items() if i not in used and (old.kind==d.kind or old.kind in VEHICLES and d.kind in VEHICLES)]
            score,i=max(options,default=(0,None))
            if score<.3:self.ids+=1;i=self.ids
            self.tracks[i]=(tick,d);used.add(i);out.append((i,d))
        return out

def estimate(node,tick,tracked,rois,source='REPLAY'):
    if len(rois)!=4 or any(len(p)<3 for p in rois):raise ValueError('four explicit ROI polygons required')
    q=[0]*4;pcu=[0.]*4;em=[False]*4;unknown=0;pedestrians=0;seen=set()
    for ident,d in tracked:
        if ident in seen:continue
        seen.add(ident)
        if d.kind=='person':pedestrians+=1;continue
        x1,y1,x2,y2=d.box; matches=[i for i,p in enumerate(rois) if inside(((x1+x2)/2,y2),p)]
        if len(matches)!=1:unknown+=1;continue
        i=matches[0];q[i]+=1;pcu[i]+=PCU.get(d.kind,1.);em[i]|=d.kind in EMERGENCY
    # Visible presence proxy, not calibrated physical queue length; never drive physical signals.
    return State(node,tick,tuple(q),pcu=tuple(pcu),emergency=tuple(em),confidence=1-unknown/max(1,len(seen)),source=source),{'unassigned':unknown,'pedestrians':pedestrians,'metric':'visible_presence_proxy','physical_occupancy':None}
