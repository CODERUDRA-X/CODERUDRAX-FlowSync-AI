"""Optional offline video processing using explicitly trusted local checkpoints.
No automatic downloads, network cameras or physical actions. Raw observations are visible-presence proxies.
"""
import argparse,hashlib,json
from dataclasses import asdict
from pathlib import Path
from .perception import Detection,Tracker,estimate,VEHICLES,EMERGENCY

def verify(path,expected):
    p=Path(path)
    if not p.is_file() or len(expected)!=64 or hashlib.sha256(p.read_bytes()).hexdigest()!=expected.lower():raise ValueError('checkpoint missing or digest mismatch')
    return p

def convert(result,source):
    out=[]
    for box,cls,conf in zip(result.boxes.xyxyn.tolist(),result.boxes.cls.tolist(),result.boxes.conf.tolist()):
        name=str(result.names[int(cls)]).lower().replace(' ','').replace('_','').replace('-','');name={'motorbike':'motorcycle','fireengine':'firetruck','autorickshaw':'auto','bicycle':'bicycle'}.get(name,name)
        if source=='emergency' and name not in EMERGENCY:continue
        if source=='general' and name not in (VEHICLES-EMERGENCY)|{'person'}:continue
        try:out.append(Detection(name,tuple(max(0.,min(1.,x)) for x in box),float(conf),source))
        except ValueError:continue
    return out

def process(video,general,digest,roi_file,out,trust=False,emergency=None,emergency_digest=None,max_frames=1000):
    if not trust:raise ValueError('explicit trust required: .pt checkpoints may deserialize executable content')
    if type(max_frames) is not int or not 1<=max_frames<=100000:raise ValueError('invalid frame bound')
    path=Path(video)
    if not path.is_file():raise ValueError('local video file required')
    gp=verify(general,digest);ep=verify(emergency,emergency_digest or '') if emergency else None
    rois=json.loads(Path(roi_file).read_text());
    if len(rois)!=4 or any(len(poly)<3 or any(len(pt)!=2 or any(not isinstance(v,(int,float)) or not 0<=v<=1 for v in pt) for pt in poly) for poly in rois):raise ValueError('four normalized ROI polygons required')
    import cv2
    from ultralytics import YOLO
    m=YOLO(str(gp));e=YOLO(str(ep)) if ep else None;cap=cv2.VideoCapture(str(path));tracker=Tracker();count=0
    try:
        if not cap.isOpened():raise ValueError('video could not be opened')
        with open(out,'w',encoding='utf-8') as f:
            while count<max_frames:
                ok,frame=cap.read()
                if not ok:break
                ds=convert(m.predict(frame,verbose=False)[0],'general')
                if e:ds+=convert(e.predict(frame,verbose=False)[0],'emergency')
                state,quality=estimate('camera0',count,tracker.update(count,ds),rois)
                f.write(json.dumps({**asdict(state),'quality':quality,'evidence':'offline_vision_visible_presence_proxy'})+'\n');count+=1
        if not count:raise ValueError('no frames decoded')
    finally:cap.release()
    return count
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--video',required=True);p.add_argument('--general',required=True);p.add_argument('--digest',required=True);p.add_argument('--rois',required=True);p.add_argument('--out',required=True);p.add_argument('--trust-checkpoints',action='store_true');p.add_argument('--emergency');p.add_argument('--emergency-digest');p.add_argument('--max-frames',type=int,default=1000);a=p.parse_args();print(process(a.video,a.general,a.digest,a.rois,a.out,a.trust_checkpoints,a.emergency,a.emergency_digest,a.max_frames))
