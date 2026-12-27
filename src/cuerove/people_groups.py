"""Recurring-face suggestions from existing local appearance galleries."""
from pathlib import Path
import hashlib,threading
import cv2,numpy as np
from face_browser import read_gallery,gallery_path
from face_detail import ensure_face_model

MODEL_NAME='face_recognition_sface_2021dec.onnx'
MODEL_SHA256='0ba9fbfa01b5270c96627c4ef784da859931e02f04419c829e83484087c34e79'
MODEL_SIZE=38696353


class FaceEncoder:
    def __init__(self,root):
        root=Path(root);path=root/MODEL_NAME
        if not path.is_file():
            import urllib.request
            url='https://huggingface.co/opencv/opencv_zoo/resolve/d4938dfc9d4ec5d098bfa33e98b3f3345a236586/models/face_recognition_sface/'+MODEL_NAME
            with urllib.request.urlopen(url,timeout=90) as response:data=response.read(MODEL_SIZE+1)
            if len(data)!=MODEL_SIZE or hashlib.sha256(data).hexdigest()!=MODEL_SHA256:raise ValueError('Face-group model checksum failed.')
            root.mkdir(parents=True,exist_ok=True);path.write_bytes(data)
        if path.stat().st_size!=MODEL_SIZE:raise ValueError('Incomplete face-group model.')
        with path.open('rb') as source:
            if hashlib.file_digest(source,'sha256').hexdigest()!=MODEL_SHA256:raise ValueError('Face-group model checksum failed.')
        self.model=cv2.FaceRecognizerSF.create(str(path),'')
        self.detector=cv2.FaceDetectorYN.create(str(ensure_face_model(root)),'',(160,160),.8,.3,5000)
        self.lock=threading.RLock()

    def encode(self,path):
        picture=cv2.imread(str(path))
        if picture is None:return None
        with self.lock:
            self.detector.setInputSize((picture.shape[1],picture.shape[0]))
            faces=self.detector.detect(picture)[1]
            if faces is None:return None
            face=max(faces,key=lambda f:f[2]*f[3])
            if not np.isfinite(face).all() or face[-1]<.8 or min(face[2:4])<24:return None
            crop=self.model.alignCrop(picture,face)
            vector=self.model.feature(crop).flatten().astype(np.float32)
        norm=np.linalg.norm(vector)
        return vector/norm if np.isfinite(vector).all() and norm>0 else None


def cluster_faces(rows,threshold=.5,mode='strict'):
    """Group compatible views with optional centroid support; reject co-appearances."""
    groups=[]
    for row in rows:
        choices=[]
        for index,group in enumerate(groups):
            simultaneous=any(row['source_id']==other['source_id'] and min(row['end'],other['end'])-max(row['start'],other['start'])>.1 for other in group)
            if simultaneous:continue
            scores=[float(row['vector']@other['vector']) for other in group]
            similarity=min(scores)
            if mode=='balanced' and len(group)>1:
                centroid=np.mean([other['vector'] for other in group],axis=0);centroid/=max(1e-8,np.linalg.norm(centroid))
                center=float(row['vector']@centroid)
                # A weak view need not match every angle strongly. Require an
                # anchor and broad agreement; never join unrelated endpoints.
                if min(scores)>=.2 and max(scores)>=.55 and center>=threshold and np.mean(sorted(scores,reverse=True)[:2])>=threshold:
                    similarity=center
            if similarity>=threshold:choices.append((similarity,index))
        if choices:groups[max(choices)[1]].append(row)
        else:groups.append([row])
    return groups


def group_appearances(entries,gallery_root,encoder,vector_root,max_faces=1000,progress=None,matching='balanced'):
    vector_root=Path(vector_root);vector_root.mkdir(parents=True,exist_ok=True);rows=[];unmatched=[];skipped=0;limited=False
    for entry in entries:
        record=read_gallery(gallery_root,entry.source_id)
        if record is None:continue
        for face in record['appearances']:
            if len(rows)+skipped>=max_faces:limited=True;break
            path=gallery_path(gallery_root,entry.source_id)/face['thumbnail']
            key=hashlib.sha256(path.read_bytes()+MODEL_SHA256.encode()).hexdigest();cached=vector_root/(key+'.npy');vector=None
            if cached.exists():
                try:
                    value=np.load(cached,allow_pickle=False)
                    if value.shape==(128,) and np.isfinite(value).all() and abs(np.linalg.norm(value)-1)<1e-3:vector=value
                except (OSError,ValueError,EOFError):pass
            if vector is None:
                vector=encoder.encode(path)
                if vector is not None:np.save(cached,vector,allow_pickle=False)
            if vector is None:
                skipped+=1;unmatched.append(dict(source_id=entry.source_id,source_name=entry.name,number=face['number'],start=face['start'],end=face['end'],thumbnail=str(path)));continue
            rows.append(dict(source_id=entry.source_id,source_name=entry.name,number=face['number'],start=face['start'],end=face['end'],thumbnail=str(path),vector=vector))
        if progress:progress(min(1.,(len(rows)+skipped)/max_faces))
    groups=cluster_faces(rows,threshold=.42 if matching=='balanced' else .5,mode=matching)
    result=[]
    for group in sorted(groups,key=lambda g:(-len(g),g[0]['source_id'],g[0]['start'])):
        members=[{k:v for k,v in row.items() if k!='vector'} for row in group]
        result.append(dict(members=members,source_count=len({row['source_id'] for row in group})))
    result.extend(dict(members=[row],source_count=1,unmatched=True) for row in unmatched)
    return dict(groups=result,skipped=skipped,limit_reached=limited,matching=matching,
                warning='Possible recurring faces, not identified people. Similar-looking people can be grouped incorrectly.')
