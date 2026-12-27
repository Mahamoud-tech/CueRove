"""Source-resolution face views for unqualified visible crying queries."""
from contextlib import contextmanager
from dataclasses import dataclass
from pathlib import Path
import hashlib
import math
import os
import tempfile
import urllib.request
import cv2
import numpy as np
from query_language import facial_detail_query
from video_decode import decode_timestamps

MODEL_NAME='face_detection_yunet_2026may.onnx'
MODEL_SIZE=229738
MODEL_SHA256='ebafce4e3c118d6554634be5c27ab333b4c047a9a8c3faf1d7cf93101c22f0f0'
MODEL_URL='https://media.githubusercontent.com/media/opencv/opencv_zoo/main/models/face_detection_yunet/'+MODEL_NAME


@dataclass(frozen=True)
class FaceView:
    frames: np.ndarray
    start: float
    end: float
    box: tuple[int,int,int,int]
    frame_size: int = 1024


def ensure_face_model(root):
    root=Path(root);root.mkdir(parents=True,exist_ok=True)
    target=root/MODEL_NAME
    if target.exists() and target.stat().st_size==MODEL_SIZE and hashlib.sha256(target.read_bytes()).hexdigest()==MODEL_SHA256:
        return target
    request=urllib.request.Request(MODEL_URL,headers={'User-Agent':'CueRove-face-model'})
    with urllib.request.urlopen(request,timeout=30) as response:
        data=response.read(MODEL_SIZE+1)
    if len(data)!=MODEL_SIZE or hashlib.sha256(data).hexdigest()!=MODEL_SHA256:
        raise ValueError('The face-detail model failed its source checksum check.')
    handle,name=tempfile.mkstemp(suffix='.onnx',dir=root);os.close(handle)
    temporary=Path(name)
    try:
        temporary.write_bytes(data);temporary.replace(target)
    finally:
        temporary.unlink(missing_ok=True)
    return target


def fit_frame(frame,edge):
    h,w=frame.shape[:2];scale=edge/max(h,w)
    resized=cv2.resize(frame,(max(1,round(w*scale)),max(1,round(h*scale))))
    canvas=np.zeros((edge,edge,3),dtype=np.uint8)
    y=(edge-resized.shape[0])//2;x=(edge-resized.shape[1])//2
    canvas[y:y+resized.shape[0],x:x+resized.shape[1]]=resized
    return canvas


def source_samples(path,start,end):
    cap=cv2.VideoCapture(str(path))
    try:
        fps=cap.get(cv2.CAP_PROP_FPS);count=cap.get(cv2.CAP_PROP_FRAME_COUNT)
        if not cap.isOpened() or not math.isfinite(fps) or fps<=0 or not math.isfinite(count) or count<1:
            raise ValueError('This source cannot be read for face details.')
        end=min(float(end),count/fps)
        if not math.isfinite(start) or not math.isfinite(end) or not 0<=start<end<=600:
            raise ValueError('Invalid source interval for face details.')
        indices=np.maximum(0,np.linspace(start*fps,min(count-1,end*fps-1),8)).astype(int)
        times=[float(i/fps) for i in indices]
        if Path(path).suffix.lower()=='.avi':
            return decode_timestamps(path,times,framing='fit',edge=1024),times,1/fps
        frames=[];last_index=None;last_frame=None
        for index in indices:
            if int(index)==last_index:
                frames.append(last_frame);continue
            if round(cap.get(cv2.CAP_PROP_POS_FRAMES))!=int(index):cap.set(cv2.CAP_PROP_POS_FRAMES,int(index))
            ok,frame=cap.read()
            if not ok:
                return decode_timestamps(path,times,framing='fit',edge=1024),times,1/fps
            last_frame=fit_frame(cv2.cvtColor(frame,cv2.COLOR_BGR2RGB),1024);last_index=int(index);frames.append(last_frame)
        return np.stack(frames),times,1/fps
    finally:
        cap.release()


def box_iou(a,b):
    x=max(a[0],b[0]);y=max(a[1],b[1]);right=min(a[2],b[2]);bottom=min(a[3],b[3])
    intersection=max(0,right-x)*max(0,bottom-y)
    return intersection/max(1,(a[2]-a[0])*(a[3]-a[1])+(b[2]-b[0])*(b[3]-b[1])-intersection)


def track_faces(frames,times,detections,frame_step):
    tracks=[]
    for index,boxes in enumerate(detections):
        used=set()
        for box in sorted(boxes,key=lambda b:-(b[2]-b[0])*(b[3]-b[1]))[:5]:
            choices=[(box_iou(box,t['boxes'][-1]),j) for j,t in enumerate(tracks) if j not in used and t['indices'][-1]==index-1]
            overlap,which=max(choices,default=(0.,-1))
            if overlap>=.3:
                track=tracks[which];track['boxes'].append(box);track['indices'].append(index);used.add(which)
            else:
                tracks.append(dict(boxes=[box],indices=[index]));used.add(len(tracks)-1)
    result=[]
    for track in sorted(tracks,key=lambda t:(-len(t['indices']),-sum((b[2]-b[0])*(b[3]-b[1]) for b in t['boxes']))):
        selected=[];seen=set()
        for index in track['indices']:
            if times[index] not in seen:selected.append(index);seen.add(times[index])
        if len(selected)<3:continue
        boxes=track['boxes'];x1=min(b[0] for b in boxes);y1=min(b[1] for b in boxes);x2=max(b[2] for b in boxes);y2=max(b[3] for b in boxes)
        pad=round(max(x2-x1,y2-y1)*.35)
        x1=max(0,x1-pad);y1=max(0,y1-pad);x2=min(frames.shape[2],x2+pad);y2=min(frames.shape[1],y2+pad)
        if x2<=x1 or y2<=y1:continue
        crops=np.stack([fit_frame(frames[index,y1:y2,x1:x2],384) for index in selected])
        result.append(FaceView(crops,times[selected[0]],times[selected[-1]]+frame_step,(x1,y1,x2,y2),frames.shape[1]))
        if len(result)==3:break
    return result


class FaceDetailReader:
    def __init__(self,model_root):
        model=ensure_face_model(model_root)
        self.detector=cv2.FaceDetectorYN.create(str(model),'',(640,640),.8,.3,5000)

    def views(self,path,start,end):
        frames,times,frame_step=source_samples(path,start,end);detections=[]
        for frame in frames:
            found=self.detector.detect(cv2.cvtColor(cv2.resize(frame,(640,640)),cv2.COLOR_RGB2BGR))[1]
            boxes=[]
            for face in ([] if found is None else found):
                if not np.isfinite(face).all() or face[-1]<.8:continue
                x,y,w,h=face[:4];scale=frame.shape[0]/640
                box=(max(0,int(x*scale)),max(0,int(y*scale)),min(frame.shape[1],int((x+w)*scale)),min(frame.shape[0],int((y+h)*scale)))
                if box[2]>box[0] and box[3]>box[1]:boxes.append(box)
            detections.append(boxes)
        return track_faces(frames,times,detections,frame_step)


@contextmanager
def source_details(entries,assets,descriptions,model_root,enabled=True):
    phrases=list(descriptions)
    if not enabled or not phrases or not all(facial_detail_query(text) for text in phrases):
        yield None
        return
    allowed={entry.source_id for entry in entries};reader=FaceDetailReader(model_root);paths={}
    with tempfile.TemporaryDirectory(prefix='cuerove-face-source-') as directory:
        def provide(entry,start,end,query):
            if entry.source_id not in allowed or not facial_detail_query(query):
                raise ValueError('This detail request is outside the selected source or description.')
            if entry.source_id not in paths:
                asset=assets[entry.source_id]
                if hashlib.sha256(asset.raw).hexdigest()!=entry.source_id:
                    raise ValueError('The detail source does not match this recording.')
                suffix=Path(asset.name).suffix.lower()
                if suffix not in {'.mp4','.mov','.mkv','.avi'}:raise ValueError('Unsupported detail source format.')
                path=Path(directory)/(str(len(paths))+suffix);path.write_bytes(asset.raw);paths[entry.source_id]=path
            return reader.views(paths[entry.source_id],start,end)
        yield provide
