"""Approximate scene-break browsing from existing samples; no extra model."""
from pathlib import Path
import json
import cv2,numpy as np


def find_scenes(frames,ranges,duration,threshold=.65):
    ordered=[]
    for video,(a,b) in zip(frames,ranges):
        for t,frame in zip(np.linspace(a,b,len(video)),video):
            small=cv2.resize(frame,(64,64));hist=cv2.calcHist([small],[0,1,2],None,[8,8,8],[0,256]*3);cv2.normalize(hist,hist)
            ordered.append((float(t),hist))
    cuts=[0.];previous=None;last=-1.
    for timestamp,hist in sorted(ordered,key=lambda x:x[0]):
        if timestamp<=last+1e-6:continue
        if previous is not None and timestamp-cuts[-1]>=.5 and cv2.compareHist(previous,hist,cv2.HISTCMP_BHATTACHARYYA)>threshold:
            cuts.append(min(timestamp,duration))
        previous=hist;last=timestamp
    if duration-cuts[-1]<.25 and len(cuts)>1:cuts.pop()
    cuts.append(duration)
    return [(float(a),float(b)) for a,b in zip(cuts,cuts[1:]) if b>a]


def scene_ranges(entry,cache,root):
    root=Path(root);root.mkdir(parents=True,exist_ok=True);path=root/(entry.cache_key+'-scenes-v1.json')
    if path.exists():
        try:
            rows=json.loads(path.read_text())
            if rows and all(0<=a<b<=entry.duration+.001 for a,b in rows):return rows
        except (ValueError,OSError,TypeError):pass
    frames,ranges=cache.load(entry.cache_key);rows=find_scenes(frames,ranges,entry.duration)
    path.write_text(json.dumps(rows));return rows
