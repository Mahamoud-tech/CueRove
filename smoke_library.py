"""Optional real-model test of two video sources and finer interval checks."""
import hashlib
import json
from pathlib import Path
import tempfile
import time

import cv2
import numpy as np

from feedback import FeedbackStore
from library import VideoEntry, export_library_result, refine_hit, search_library
from search_engine import SearchModel, VideoCache
from verification import VisualVerifier
from media_tools import export_clip
from similarity import find_similar


def main():
    started = time.perf_counter()
    with tempfile.TemporaryDirectory() as folder:
        root = Path(folder)
        cache = VideoCache(root/'samples')
        entries, originals = [], {}
        for video_index in range(2):
            path = root/f'fixture-{video_index}.avi'
            writer = cv2.VideoWriter(str(path),cv2.VideoWriter_fourcc(*'MJPG'),10,(320,240))
            if not writer.isOpened():
                raise RuntimeError('Fixture encoder unavailable')
            for i in range(30):
                frame = np.zeros((240,320,3),dtype=np.uint8)
                x,y = (i*6,90) if video_index == 0 else (140,i*5)
                cv2.rectangle(frame,(x,y),(x+24,y+24),(255,255,255),-1)
                writer.write(frame)
            writer.release()
            raw = path.read_bytes()
            source_id = hashlib.sha256(raw).hexdigest()
            key, (_,ranges) = cache.prepare(raw,'.avi',2)
            entries.append(VideoEntry(source_id,path.name,key,float(ranges[-1,1])))
            originals[source_id] = raw
        model, checker = SearchModel('cpu'), VisualVerifier()
        result = search_library(entries,cache,model,checker,'a white square moving across a black background',
                                descriptions=['a white square moving across a black background',
                                              'a white shape moving on a dark background'],allow_fallback=False)
        assert 4 <= len(result['checks']) <= 8
        assert len({row['source_id'] for row in result['checks']}) == 2
        json.loads(export_library_result(result))
        hit = (result['direct'] or result['nearest'])[0]
        entry = next(e for e in entries if e.source_id == hit.source_id)
        similar = find_similar(entries,cache,model,root/'vectors',reference_hit=hit)
        assert all(item.kind == 'similar' for item in similar)
        exported_clip = export_clip(originals[hit.source_id],'.avi',entry.source_id,hit.start,hit.end,root/'exports')
        assert exported_clip.stat().st_size > 0
        refined = refine_hit(originals[hit.source_id],'.avi',entry,hit,checker)
        assert all(0 <= item.start < item.end <= entry.duration for item in refined)
        feedback = FeedbackStore(root/'feedback.sqlite3')
        feedback.save(hit,'Unsure','Synthetic workflow test')
        assert feedback.get(hit.identity)['rating'] == 'Unsure'
        print(f'PASS: equivalent-query retrieval, visual similarity, MP4 export, source refinement and feedback ({time.perf_counter()-started:.1f}s)')
        print('Synthetic footage validates execution, not real-action accuracy.')


if __name__ == '__main__':
    main()
