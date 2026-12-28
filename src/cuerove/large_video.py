"""Resumable, bounded-memory frame preparation. Each block is independently committed."""
from pathlib import Path
import hashlib,json,os,tempfile,shutil,threading,zipfile
import cv2,numpy as np
from media_source import source_digest,MAX_REFERENCE_BYTES,MAX_REFERENCE_SECONDS

BLOCK_WINDOWS=24
_prepare_lock=threading.Lock()


class PreparationCancelled(RuntimeError):pass


def atomic_json(path,value):
    fd,name=tempfile.mkstemp(dir=path.parent,suffix='.json');os.close(fd)
    try:Path(name).write_text(json.dumps(value),encoding='utf-8');os.replace(name,path)
    finally:Path(name).unlink(missing_ok=True)


class ChunkedFrames:
    def __init__(self,root,record):
        self.root=Path(root);self.record=record;self.blocks=record['blocks'];self._index=-1;self._frames=None
        self.shape=(record['count'],16,288,288,3)
        self.cache_identity=hashlib.sha256(json.dumps(record,sort_keys=True).encode()).hexdigest()
        self.starts=np.cumsum([0]+[block['count'] for block in self.blocks])

    def __len__(self):return self.shape[0]

    def __getitem__(self,index):
        if isinstance(index,slice):return np.stack([self[i] for i in range(*index.indices(len(self)))])
        if not isinstance(index,(int,np.integer)):return np.stack([self[int(i)] for i in index])
        if index<0:index+=len(self)
        if not 0<=index<len(self):raise IndexError(index)
        block=int(np.searchsorted(self.starts,index,side='right')-1)
        if block!=self._index:
            info=self.blocks[block];path=self.root/info['file']
            if source_digest(path)!=info['sha256']:raise ValueError('A prepared block is damaged. Resume preparation to repair it.')
            with np.load(path,allow_pickle=False) as data:frames=data['frames']
            if frames.dtype!=np.uint8 or frames.shape!=(info['count'],16,288,288,3):raise ValueError('Invalid prepared block.')
            self._frames=frames;self._index=block
        return self._frames[index-self.starts[block]]


def load_chunked(root,key):
    folder=Path(root)/key;record=json.loads((folder/'complete.json').read_text())
    if record.get('version')!=1 or not 0<record['duration']<=MAX_REFERENCE_SECONDS:raise ValueError('Invalid long-video cache.')
    ranges=np.asarray(record['ranges'],np.float64)
    if not len(ranges) or ranges.shape!=(record['count'],2) or not np.isfinite(ranges).all() or ranges[0,0]!=0 or np.any(ranges[:,1]<=ranges[:,0]) or np.any(ranges[:,1]>record['duration']+.001) or np.any(np.diff(ranges[:,0])<=0) or np.any(ranges[1:,0]>ranges[:-1,1]):raise ValueError('Invalid long-video intervals.')
    count=0
    for index,block in enumerate(record['blocks']):
        if block['file']!=f'block-{index:05d}.npz' or not 0<block['count']<=BLOCK_WINDOWS or not (folder/block['file']).is_file():raise ValueError('Incomplete prepared blocks.')
        count+=block['count']
    if count!=len(ranges):raise ValueError('Invalid prepared window count.')
    return ChunkedFrames(folder,record),ranges


def prepare_path(cache,path,identity,length=2,progress=None,cancelled=None):
    from search_engine import sample_video,windows,SAMPLER_VERSION
    path=Path(path).resolve()
    if not path.is_file() or not 0<path.stat().st_size<=MAX_REFERENCE_BYTES:raise ValueError('Choose a local recording up to 2 GB.')
    if source_digest(path)!=identity:raise ValueError('The original recording changed. Refresh its folder.')
    capture=cv2.VideoCapture(str(path))
    try:
        fps=capture.get(cv2.CAP_PROP_FPS);count=capture.get(cv2.CAP_PROP_FRAME_COUNT)
        duration=count/fps if fps>0 else 0
    finally:capture.release()
    if not np.isfinite(duration) or not 0<duration<=MAX_REFERENCE_SECONDS:raise ValueError('Folder recordings support up to sixty minutes.')
    key=f'{identity}-{length}-v{SAMPLER_VERSION}-blocks';folder=cache.root/key;folder.mkdir(parents=True,exist_ok=True)
    try:
        completed=json.loads((folder/'complete.json').read_text())
        if completed.get('source_id')==identity and 0<=duration-completed['duration']<=.25:duration=completed['duration']
    except (OSError,ValueError,KeyError,TypeError):pass
    ranges=list(windows(duration,length,max(1,length/2)));blocks=[]
    with _prepare_lock:
        for offset in range(0,len(ranges),BLOCK_WINDOWS):
            if cancelled and cancelled():raise PreparationCancelled('Preparation paused; completed blocks are kept. Resume when ready.')
            index=offset//BLOCK_WINDOWS;expected=np.asarray(ranges[offset:offset+BLOCK_WINDOWS],np.float64)
            target=folder/f'block-{index:05d}.npz';valid=False
            if target.exists():
                try:
                    with np.load(target,allow_pickle=False) as data:
                        frames=data['frames'];saved=data['ranges']
                    valid=frames.dtype==np.uint8 and frames.shape==(len(expected),16,288,288,3) and np.array_equal(saved,expected)
                except (OSError,ValueError,KeyError,EOFError,zipfile.BadZipFile):pass
            if not valid:
                if shutil.disk_usage(cache.root).free<1_000_000_000:raise ValueError('Free disk space before continuing; completed blocks are kept.')
                frames,saved=sample_video(path,length,start=float(expected[0,0]),end=float(expected[-1,1]),stride=max(1,length/2))
                if not np.allclose(saved,expected,atol=1e-6):
                    # Only accept a small, measured endpoint correction in the final block.
                    tail=float(saved[-1,1])
                    corrected=expected.copy();corrected[:,1]=np.minimum(corrected[:,1],tail)
                    if offset+len(expected)!=len(ranges) or not 0<duration-tail<=.25 or not np.allclose(saved,corrected,atol=1e-6):
                        raise ValueError('Prepared timestamps did not match the source schedule.')
                    duration=tail;expected=saved
                    ranges[offset:offset+len(saved)]=[tuple(row) for row in saved]

                fd,name=tempfile.mkstemp(dir=folder,suffix='.npz');os.close(fd)
                try:
                    np.savez_compressed(name,frames=frames,ranges=expected)
                    try:limit=float(json.loads((cache.root.parent/'storage-limit.json').read_text())['prepared_gb'])*1e9
                    except (OSError,ValueError,TypeError,KeyError):limit=3e9
                    used=sum(p.stat().st_size for p in cache.root.rglob('*.npz') if p!=Path(name))
                    if used+Path(name).stat().st_size>limit:raise ValueError('Prepared-video cache limit reached. Completed blocks are kept; increase the limit under Workspace → Storage to resume.')
                    os.replace(name,target)
                finally:Path(name).unlink(missing_ok=True)
            blocks.append(dict(file=target.name,count=len(expected),sha256=source_digest(target)))
            del frames
            atomic_json(folder/'progress.json',dict(completed_windows=offset+len(expected),total_windows=len(ranges),source_id=identity))
            if progress:progress((offset+len(expected))/len(ranges))
        atomic_json(folder/'complete.json',dict(version=1,source_id=identity,duration=duration,count=len(ranges),ranges=ranges,blocks=blocks))
    return key,load_chunked(cache.root,key)
