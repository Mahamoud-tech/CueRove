"""Local face appearances with source timestamps, without identity recognition."""
from pathlib import Path
import json
import math
import os
import tempfile
import cv2
import numpy as np
from face_detail import FaceDetailReader, box_iou, fit_frame
from video_decode import decode_timestamps,decoded_duration

VERSION = 2
SCAN_STEP = .5


def link_detections(tracks, boxes, frame, timestamp, previous_time, duration):
    """Match spatially overlapping detections only across adjacent sampled frames."""
    used = set()
    for box in sorted(boxes, key=lambda b: -(b[2]-b[0])*(b[3]-b[1])):
        choices = [(box_iou(box, track['box']), index) for index,track in enumerate(tracks)
                   if index not in used and track['last'] == previous_time]
        overlap, index = max(choices, default=(0., -1))
        if overlap < .3:
            if len(tracks) >= 2000:
                continue
            index = len(tracks)
            tracks.append(dict(start=timestamp, last=timestamp, end=timestamp, box=box, observations=0, best_area=0))
        used.add(index)
        track = tracks[index]
        track.update(last=timestamp, end=min(duration, timestamp+SCAN_STEP), box=box)
        track['observations'] += 1
        x1,y1,x2,y2 = box
        area = (x2-x1)*(y2-y1)
        if area > track['best_area']:
            padding = round(max(x2-x1,y2-y1)*.2)
            crop = frame[max(0,y1-padding):min(frame.shape[0],y2+padding),
                         max(0,x1-padding):min(frame.shape[1],x2+padding)]
            track.update(best_area=area, thumbnail=fit_frame(crop,160), preview_time=timestamp)


def gallery_path(root, identity):
    if len(identity)!=64 or any(c not in '0123456789abcdef' for c in identity):
        raise ValueError('Invalid recording identity.')
    return Path(root) / f'{identity}-v{VERSION}'


def read_gallery(root, identity):
    try:
        folder = gallery_path(root,identity)
        record = json.loads((folder/'appearances.json').read_text(encoding='utf-8'))
        if record['source_id']!=identity or record['version']!=VERSION:
            return None
        if not math.isfinite(record['duration']) or not 0<record['duration']<=3600 or len(record['appearances'])>2000:
            return None
        for face in record['appearances']:
            if not 0<=face['start']<=face['preview_time']<face['end']<=record['duration']:
                return None
            if face['thumbnail'] != f"face-{face['number']:04d}.jpg" or not (folder/face['thumbnail']).is_file():
                return None
        return record
    except (OSError,ValueError,KeyError,TypeError):
        return None


def clear_gallery(root, identity):
    folder = gallery_path(root, identity)
    if folder.exists():
        for file in folder.iterdir():
            if file.is_file() and (file.name=='appearances.json' or file.name.startswith('face-') and file.suffix=='.jpg'):
                file.unlink()


def scan_faces(raw, suffix, identity, root, model_root, progress=None):
    from media_source import source_digest,source_file
    if source_digest(raw)!=identity:
        raise ValueError('The face scan does not match this recording.')
    if suffix.lower() not in {'.mp4','.mov','.avi','.mkv'}:
        raise ValueError('Unsupported recording format.')
    cached = read_gallery(root,identity)
    if cached is not None:
        return cached
    reader = FaceDetailReader(model_root)
    tracks = []
    with source_file(raw,suffix) as source:
        cap = cv2.VideoCapture(str(source))
        try:
            fps,count = cap.get(cv2.CAP_PROP_FPS),cap.get(cv2.CAP_PROP_FRAME_COUNT)
            if not cap.isOpened() or not math.isfinite(fps) or fps<=0 or not math.isfinite(count) or count<1:
                raise ValueError('This recording could not be read for faces.')
            reported=count/fps
            duration=decoded_duration(source)
            if reported-duration>.25:raise ValueError('This recording ends earlier than its header reports. Export a complete MP4 from the original.')
            count=min(count,max(1,round(duration*fps)))
            if not 0<duration<=3600:
                raise ValueError('Use a recording up to sixty minutes long.')
            indices = sorted(set([int(t*fps) for t in np.arange(0,duration,SCAN_STEP)]+[int(count)-1]))
            previous = None
            previous_histogram = None
            for number,index in enumerate(indices):
                if round(cap.get(cv2.CAP_PROP_POS_FRAMES))!=index:
                    cap.set(cv2.CAP_PROP_POS_FRAMES,index)
                ok,original = cap.read()
                timestamp = index/fps
                frame = (fit_frame(cv2.cvtColor(original,cv2.COLOR_BGR2RGB),640) if ok
                         else decode_timestamps(source,[timestamp],framing='fit',edge=640)[0])
                histogram = cv2.calcHist([frame],[0,1,2],None,[8,8,8],[0,256,0,256,0,256])
                cv2.normalize(histogram,histogram)
                if previous_histogram is not None and cv2.compareHist(previous_histogram,histogram,cv2.HISTCMP_BHATTACHARYYA)>.65:
                    previous = None
                previous_histogram = histogram
                found = reader.detector.detect(cv2.cvtColor(frame,cv2.COLOR_RGB2BGR))[1]
                boxes = []
                for detection in ([] if found is None else found):
                    if not np.isfinite(detection).all() or detection[-1]<.8:
                        continue
                    x,y,w,h = detection[:4]
                    box = (max(0,int(x)),max(0,int(y)),min(640,int(x+w)),min(640,int(y+h)))
                    if box[2]>box[0] and box[3]>box[1]:
                        boxes.append(box)
                link_detections(tracks,boxes,frame,timestamp,previous,duration)
                previous = timestamp
                if progress:
                    progress((number+1)/len(indices))
        finally:
            cap.release()
    folder = gallery_path(root,identity)
    folder.mkdir(parents=True,exist_ok=True)
    appearances = []
    for number,track in enumerate(sorted(tracks,key=lambda t:(t['start'],t['box'][0])),1):
        name = f'face-{number:04d}.jpg'
        encoded = cv2.imencode('.jpg',cv2.cvtColor(track['thumbnail'],cv2.COLOR_RGB2BGR))[1]
        (folder/name).write_bytes(encoded.tobytes())
        appearances.append(dict(number=number,start=track['start'],end=track['end'],
                                preview_time=track['preview_time'],observations=track['observations'],thumbnail=name))
    record = dict(source_id=identity,version=VERSION,duration=duration,sample_step=SCAN_STEP,
                  frames_scanned=len(indices),appearances=appearances,limit_reached=len(tracks)>=2000)
    fd,name = tempfile.mkstemp(dir=folder,suffix='.json');os.close(fd)
    try:
        Path(name).write_text(json.dumps(record,indent=2),encoding='utf-8')
        os.replace(name,folder/'appearances.json')
    finally:
        Path(name).unlink(missing_ok=True)
    return record
