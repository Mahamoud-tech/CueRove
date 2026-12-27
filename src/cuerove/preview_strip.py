"""Small source-clock preview strips, cached independently of inference."""
from pathlib import Path
import hashlib,json
import cv2,numpy as np
from media_source import source_file,source_digest
from video_decode import decode_timestamps


def preview_frames(raw,suffix,source_id,start,end,duration,root):
    if not 0<=start<end<=duration:raise ValueError('Invalid preview interval.')
    key=hashlib.sha256(f'{source_id}:{start:.6f}:{end:.6f}:strip1'.encode()).hexdigest();folder=Path(root)/key;manifest=folder/'frames.json'
    if manifest.exists():
        try:
            rows=json.loads(manifest.read_text())
            if len(rows)==5 and all((folder/r['file']).is_file() for r in rows):return [(r['time'],folder/r['file']) for r in rows]
        except (OSError,ValueError,KeyError):pass
    if source_digest(raw)!=source_id:raise ValueError('The original source changed.')
    times=np.linspace(start,max(start,end-min(.1,(end-start)/20)),5)
    with source_file(raw,suffix) as path:frames=decode_timestamps(path,times,framing='fit',edge=224)
    folder.mkdir(parents=True,exist_ok=True);rows=[]
    for i,(timestamp,frame) in enumerate(zip(times,frames)):
        name=f'{i}.jpg';ok,encoded=cv2.imencode('.jpg',cv2.cvtColor(frame,cv2.COLOR_RGB2BGR),[cv2.IMWRITE_JPEG_QUALITY,75])
        if not ok:raise RuntimeError('Could not create a preview frame.')
        (folder/name).write_bytes(encoded.tobytes());rows.append(dict(time=float(timestamp),file=name))
    manifest.write_text(json.dumps(rows));return [(r['time'],folder/r['file']) for r in rows]
