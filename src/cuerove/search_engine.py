"""Video sampling and Qwen retrieval, independent of the interface."""
from dataclasses import dataclass
from pathlib import Path
import hashlib
import json
import math
import os
import tempfile
import zipfile
import shutil

import cv2
import numpy as np
from video_decode import decode_frame_at as decode_frame_at, decode_timestamps, decoded_duration

from videoprism_backend import MODEL_ID, MODEL_REVISION
SAMPLER_VERSION = 4
SAMPLE_FRAMES = 16
SAMPLE_EDGE = 288
MAX_BYTES = 200 * 1024 * 1024


@dataclass(frozen=True)
class Match:
    score: float
    start: float
    end: float
    section: int
    support: float | None = None


def windows(duration, length, stride):
    if not all(math.isfinite(x) and x > 0 for x in (duration, length, stride)):
        raise ValueError("Duration, section length and stride must be positive finite numbers.")
    if stride > length:
        raise ValueError("Stride cannot leave gaps between sections.")
    start = 0.0
    while start < duration:
        end = min(duration, start + length)
        yield start, end
        if end >= duration:
            return
        start += stride


class _FrameSeekFailed(Exception):
    pass


def sample_video(path, length=6, progress=None, start=0.0, end=None, stride=None):
    try:
        try:
            return _sample_video(path,length,progress,start,end,stride,
                timestamp_decode=Path(path).suffix.lower()=='.avi')
        except _FrameSeekFailed:
            # Restart on one timestamp clock; never mix frame-index and PTS reads.
            return _sample_video(path,length,progress,start,end,stride,timestamp_decode=True)
    except ValueError as exc:
        if 'requested source timestamp' not in str(exc):raise
        # Applies to every supported container, including timestamp-first AVI.
        duration=decoded_duration(path)
        return _sample_video(path,length,progress,start,end,stride,
            timestamp_decode=True,duration_override=duration)




def _sample_video(path, length, progress, start, end, stride, timestamp_decode=False, duration_override=None):
    cap = cv2.VideoCapture(str(path))
    try:
        fps = cap.get(cv2.CAP_PROP_FPS)
        count = cap.get(cv2.CAP_PROP_FRAME_COUNT)
        if not cap.isOpened() or not math.isfinite(fps) or fps <= 0 or not math.isfinite(count) or count < 1:
            raise ValueError("This file could not be decoded as a video. Try a standard MP4.")
        duration = count / fps
        if duration_override is not None:
            if not math.isfinite(duration_override) or not 0<=duration-duration_override<=.25:
                raise ValueError('This video ends substantially earlier than its header reports. Export a complete MP4 from the original; partial footage was not indexed.')
            duration=min(duration,duration_override);count=min(count,duration*fps)
        if duration > 3600:
            raise ValueError("Use a recording up to sixty minutes long.")
        end = duration if end is None else min(float(end), duration)
        if not math.isfinite(start) or start < 0 or not math.isfinite(end) or end <= start:
            raise ValueError("Requested sampling interval is outside this video.")
        relative = windows(end - start, length, stride if stride is not None else max(1, length / 2))
        ranges = [(start + a, start + b) for a, b in relative]
        if timestamp_decode:
            times=[float(index/fps) for a,b in ranges for index in
                np.maximum(0,np.linspace(a*fps,min(count-1,b*fps-1),SAMPLE_FRAMES)).astype(int)]
            flat=np.empty((len(times),SAMPLE_EDGE,SAMPLE_EDGE,3),dtype=np.uint8)
            batch=4800*224*224//(SAMPLE_EDGE*SAMPLE_EDGE)
            for offset in range(0,len(times),batch):
                flat[offset:offset+batch]=decode_timestamps(path,times[offset:offset+batch],framing='fit',edge=SAMPLE_EDGE,_recover_tail=False)
            frames=flat.reshape(len(ranges),SAMPLE_FRAMES,SAMPLE_EDGE,SAMPLE_EDGE,3)
            if progress:
                progress(1.)
            return frames,np.asarray(ranges,dtype=np.float64)
        # Decode shared overlap samples once, in time order. Repeated backwards
        # H.264 seeks otherwise decode the same keyframe groups thousands of times.
        indices=np.maximum(0,np.asarray([np.linspace(a*fps,min(count-1,b*fps-1),SAMPLE_FRAMES)
                                        for a,b in ranges])).astype(int)
        unique,inverse=np.unique(indices,return_inverse=True)
        pictures=np.empty((len(unique),SAMPLE_EDGE,SAMPLE_EDGE,3),dtype=np.uint8)
        for position,index in enumerate(unique):
            current=round(cap.get(cv2.CAP_PROP_POS_FRAMES))
            if index<current or index-current>300:
                cap.set(cv2.CAP_PROP_POS_FRAMES,int(index))
            else:
                for _ in range(int(index)-current):
                    if not cap.grab():raise _FrameSeekFailed()
            ok,frame=cap.read()
            if not ok:raise _FrameSeekFailed()
            from face_detail import fit_frame
            pictures[position]=fit_frame(cv2.cvtColor(frame,cv2.COLOR_BGR2RGB),SAMPLE_EDGE)
            if progress:progress((position+1)/len(unique))
        return pictures[inverse].reshape(len(ranges),SAMPLE_FRAMES,SAMPLE_EDGE,SAMPLE_EDGE,3),np.asarray(ranges,dtype=np.float64)
    finally:
        cap.release()


class VideoCache:
    def __init__(self, root):
        self.root = Path(root)
        self.root.mkdir(parents=True, exist_ok=True)

    def prepare(self, raw, suffix, length, progress=None):
        if isinstance(raw,(str,Path)):
            from media_source import source_digest
            return self.prepare_path(raw,source_digest(raw),length,progress)
        if not raw or len(raw) > MAX_BYTES:
            raise ValueError("Choose a nonempty video smaller than 200 MB.")
        identity = hashlib.sha256(raw).hexdigest()
        key = f"{identity}-{length}-v{SAMPLER_VERSION}"
        target = self.root / f"{key}.npz"
        if target.exists():
            try:
                return key, self.load(key)
            except (ValueError, OSError, KeyError, EOFError, zipfile.BadZipFile):
                target.unlink(missing_ok=True)
        with tempfile.TemporaryDirectory() as directory:
            source = Path(directory) / ("source" + suffix)
            source.write_bytes(raw)
            capture=cv2.VideoCapture(str(source))
            try:
                fps=capture.get(cv2.CAP_PROP_FPS);duration=capture.get(cv2.CAP_PROP_FRAME_COUNT)/fps if fps>0 else 0
            finally:capture.release()
            if duration>600:raise ValueError('For videos over ten minutes, add a saved folder instead of uploading.')
            if duration>24:
                return self.prepare_path(source,identity,length,progress)
            if shutil.disk_usage(self.root).free<1_000_000_000:
                raise ValueError('Less than 1 GB is free. Free disk space before preparing more videos.')
            frames, ranges = sample_video(source, length, progress)
        # Atomic replace prevents incomplete cache files after errors or interruption.
        handle, name = tempfile.mkstemp(suffix=".npz", dir=self.root)
        os.close(handle)
        try:
            np.savez_compressed(name, frames=frames, ranges=ranges)
            limit_path=self.root.parent/'storage-limit.json'
            try:limit=float(json.loads(limit_path.read_text())['prepared_gb'])*1_000_000_000
            except (OSError,ValueError,KeyError,TypeError):limit=3_000_000_000
            existing=sum(path.stat().st_size for path in self.root.glob('*.npz') if path.name!=Path(name).name)
            if existing+Path(name).stat().st_size>limit:
                raise ValueError('The prepared-video cache limit was reached. Change its limit under Workspace → Storage or remove unused prepared data.')
            os.replace(name, target)
        finally:
            Path(name).unlink(missing_ok=True)
        return key, (frames, ranges)

    def prepare_path(self,path,identity,length=2,progress=None,cancelled=None):
        path=Path(path)
        if path.stat().st_size<=16_000_000:
            capture=cv2.VideoCapture(str(path))
            try:
                fps=capture.get(cv2.CAP_PROP_FPS);duration=capture.get(cv2.CAP_PROP_FRAME_COUNT)/fps if fps>0 else 0
            finally:capture.release()
            if 0<duration<=24:
                raw=path.read_bytes()
                if hashlib.sha256(raw).hexdigest()!=identity:raise ValueError('The original recording changed.')
                return self.prepare(raw,path.suffix,length,progress)
        from large_video import prepare_path
        return prepare_path(self,path,identity,length,progress,cancelled)

    def load(self, key):
        if Path(key).name != key or not key:
            raise ValueError("Invalid cache key.")
        if key.endswith('-blocks'):
            from large_video import load_chunked
            return load_chunked(self.root,key)
        with np.load(self.root / f"{key}.npz", allow_pickle=False) as archive:
            frames, ranges = archive["frames"], archive["ranges"]
        if frames.dtype != np.uint8 or frames.ndim != 5 or frames.shape[1:] not in {(8,224,224,3),(SAMPLE_FRAMES,SAMPLE_EDGE,SAMPLE_EDGE,3)}:
            raise ValueError("Invalid sampled video cache.")
        if (not len(frames) or ranges.shape != (len(frames), 2) or
                not np.isfinite(ranges).all() or np.any(ranges[:,0] < 0) or
                np.any(ranges[:,1] <= ranges[:,0]) or np.any(ranges[:,1] > 600) or
                ranges[0,0] != 0 or np.any(np.diff(ranges[:,0]) < 0) or
                np.any(ranges[1:,0] > ranges[:-1,1])):
            raise ValueError("Invalid cached intervals.")
        return frames, ranges

    def clear(self):
        for path in self.root.glob("*.npz"):
            path.unlink(missing_ok=True)


class SearchModel:
    def __init__(self, device="cpu", engine="videoprism"):
        if engine=='videoprism':
            from videoprism_backend import VideoPrismEmbeddings,MODEL_ID as model_id,MODEL_REVISION as revision
            self.backend=VideoPrismEmbeddings(device)
        elif engine=='qwen':
            raise ValueError('The Qwen alternative was retired from the lean setup. Use VideoPrism.')
        else:
            raise ValueError('Choose VideoPrism or Qwen retrieval.')
        self.engine=engine
        self.model_id=getattr(self.backend,'model_id',model_id)
        self.revision=getattr(self.backend,'revision',revision)
        self.device = device
        self.embedding_dim = self.backend.dimension
        self.vector_root = Path(__file__).parent/'data/retrieval-vectors'

    @staticmethod
    def _queries(queries):
        queries = list(dict.fromkeys(q.strip() for q in queries if q.strip()))
        if not queries or len(queries) > 3:
            raise ValueError('Choose between one and three search descriptions.')
        if any(len(query) > 500 for query in queries):
            raise ValueError('A description is too long; shorten it before searching.')
        return queries

    def search(self, frames, ranges, query, progress=None):
        return sorted(self.rank_queries(frames, ranges, [query], progress)[0],
                      key=lambda match: (-match.score, match.start))

    def rank_queries(self, frames, ranges, queries, progress=None):
        queries = self._queries(queries)
        text = self.backend.text_vectors(queries)
        videos = self._vectors(frames,ranges,progress)
        scores = videos @ text.T
        if not np.isfinite(scores).all():
            raise RuntimeError('The model returned an invalid score.')
        return [[Match(float(scores[i,j]), float(start), float(end), i)
                 for i,(start,end) in enumerate(ranges)] for j in range(len(queries))]

    def search_many(self, frames, ranges, queries):
        return fuse_rankings(self.rank_queries(frames, ranges, queries))

    def video_vectors(self, frames, ranges=None):
        return self._vectors(frames,ranges)

    def _vectors(self,frames,ranges=None,progress=None):
        if not hasattr(self,'vector_root'):
            return self.backend.video_vectors(frames,ranges=ranges,progress=progress)
        values=frames if hasattr(frames,'cache_identity') else np.ascontiguousarray(frames,dtype=np.uint8)
        revision=getattr(self,'revision',MODEL_REVISION)
        version=getattr(self.backend,'embedding_version',1)
        identity=hashlib.sha256(f'{revision}:{version}:{values.shape}'.encode())
        if hasattr(values,'cache_identity'):identity.update(values.cache_identity.encode())
        else:identity.update(memoryview(values))
        if ranges is not None:identity.update(np.asarray(ranges,dtype=np.float64).tobytes())
        self.vector_root.mkdir(parents=True,exist_ok=True)
        path=self.vector_root/(identity.hexdigest()+'.npy')
        if path.exists():
            try:
                vectors=np.load(path,allow_pickle=False)
                if vectors.shape!=(len(values),self.embedding_dim) or not np.isfinite(vectors).all() or not np.allclose(np.linalg.norm(vectors,axis=1),1,atol=1e-3):
                    raise ValueError('Invalid video embeddings.')
                if progress:progress(1.)
                return vectors
            except (OSError,ValueError,EOFError):
                path.unlink(missing_ok=True)
        if hasattr(values,'cache_identity'):
            pieces=[];parts=self.vector_root/(identity.hexdigest()+'-parts');parts.mkdir(exist_ok=True)
            for offset in range(0,len(values),24):
                count=min(24,len(values)-offset);part=parts/f'{offset:06d}.npy';block=None
                if part.exists():
                    try:
                        block=np.load(part,allow_pickle=False)
                        if block.shape!=(count,self.embedding_dim) or not np.isfinite(block).all() or not np.allclose(np.linalg.norm(block,axis=1),1,atol=1e-3):block=None
                    except (OSError,ValueError,EOFError):pass
                if block is None:
                    batch=values[offset:offset+count]
                    block=self.backend.video_vectors(batch,ranges=ranges[offset:offset+count] if ranges is not None else None)
                    fd,name=tempfile.mkstemp(dir=parts,suffix='.npy');os.close(fd)
                    try:np.save(name,block,allow_pickle=False);os.replace(name,part)
                    finally:Path(name).unlink(missing_ok=True)
                pieces.append(block)
                if progress:progress((offset+count)/len(values))
            vectors=np.concatenate(pieces,axis=0)
        else:vectors=self.backend.video_vectors(values,ranges=ranges,progress=progress)
        fd,name=tempfile.mkstemp(dir=self.vector_root,suffix='.npy');os.close(fd)
        try:
            np.save(name,vectors,allow_pickle=False)
            os.replace(name,path)
        finally:
            Path(name).unlink(missing_ok=True)
        return vectors


def fuse_rankings(rankings):
    """Reciprocal rank fusion avoids adding incompatible raw query scores."""
    totals, intervals = {}, {}
    for ranking in rankings:
        for rank, match in enumerate(sorted(ranking,key=lambda x:-x.score),1):
            totals[match.section] = totals.get(match.section,0.0) + 1/(60+rank)
            intervals[match.section] = match
    return sorted([Match(score, intervals[i].start, intervals[i].end, i)
                   for i,score in totals.items()],key=lambda x:(-x.score,x.start))


def select_matches(matches, limit=5):
    if limit < 1:
        return []
    selected = []
    for match in sorted(matches, key=lambda item: (-item.score, item.start)):
        duplicate = False
        for previous in selected:
            intersection = max(0, min(match.end, previous.end) - max(match.start, previous.start))
            union = max(match.end, previous.end) - min(match.start, previous.start)
            if union > 0 and intersection / union >= 0.3:
                duplicate = True
                break
        if not duplicate:
            selected.append(match)
        if len(selected) == limit:
            break
    return selected


def export_results(query, matches, source_name, checker=None):
    return json.dumps({
        "source": source_name, "query": query, "model": MODEL_ID,
        "revision": MODEL_REVISION, "verified": False,
        "visual_checker": checker,
        "matches": [vars(match) for match in matches],
    }, indent=2)


def group_intervals(matches):
    """Combine touching accepted windows into one occurrence, not many hits."""
    grouped = []
    for match in sorted(matches, key=lambda item: item.start):
        if grouped and match.start <= grouped[-1].end:
            previous = grouped[-1]
            strongest = match if match.score > previous.score else previous
            grouped[-1] = Match(strongest.score, previous.start,
                                max(previous.end, match.end), strongest.section, strongest.support)
        else:
            grouped.append(match)
    return sorted(grouped, key=lambda item: (-item.score, item.start))
