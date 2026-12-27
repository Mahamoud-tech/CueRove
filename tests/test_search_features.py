import hashlib
from pathlib import Path
from types import SimpleNamespace
import tempfile
import unittest

import cv2
import numpy as np
from PIL import Image

from library import Hit, VideoEntry, broaden_library, search_library
from media_tools import export_clip
from query_language import equivalent_descriptions
from search_engine import Match, fuse_rankings
from similarity import find_similar


class WordingTests(unittest.TestCase):
    def test_preserves_object_side_and_negation(self):
        query = 'a person picking up a red charger with their left hand'
        options = equivalent_descriptions(query)
        self.assertGreater(len(options),1)
        self.assertTrue(all('red charger' in p and 'left hand' in p for p in options))
        self.assertEqual(equivalent_descriptions('not picking up a charger'),['not picking up a charger'])
        self.assertTrue(all('holding' not in p for p in equivalent_descriptions('lifting hands up')))

    def test_rank_fusion_does_not_depend_on_raw_scale(self):
        first = [Match(10000,0,2,0),Match(100,2,4,1)]
        second = [Match(.9,2,4,1),Match(.1,0,2,0)]
        result = fuse_rankings([first,second])
        self.assertAlmostEqual(result[0].score,result[1].score)

    def test_alternate_wording_and_explicit_broadening_stay_separate(self):
        class Cache:
            def load(self,key):
                return np.zeros((1,8,2,2,3),dtype=np.uint8),np.array([[0.,2.]])
        class Model:
            def search(self,frames,ranges,query):
                return [Match(1,0,2,0)]
        class Checker:
            def check(self,frames,query):
                return query!='original','Yes.' if query!='original' else 'No.'
        entries = [VideoEntry('id','sample.mp4','key',2)]
        result = search_library(entries,Cache(),Model(),Checker(),'original',
                                descriptions=['original','equivalent'],allow_fallback=False)
        self.assertEqual(result['direct'][0].description,'equivalent')
        broadened = broaden_library(result,entries,Cache(),Model(),Checker(),['related pose'])
        self.assertEqual(broadened['direct'],result['direct'])
        self.assertEqual(broadened['related'][0].kind,'related')
        self.assertEqual(broadened['query'],'original')


class SimilarityTests(unittest.TestCase):
    def test_visual_search_excludes_reference_and_reuses_index(self):
        class Cache:
            def load(self,key):
                return np.full((2,8,2,2,3),int(key),dtype=np.uint8),np.array([[0.,2.],[2.,4.]])
        class Model:
            model = SimpleNamespace(config=SimpleNamespace(projection_dim=2))
            calls = 0
            def video_vectors(self,frames):
                self.calls += 1
                return np.array([[1.,0.] if frame.mean()==1 else [0.,1.] for frame in frames],dtype=np.float32)
        entries = [VideoEntry('a','a.mp4','1',4),VideoEntry('b','b.mp4','2',4)]
        reference = Hit('a','a.mp4','query','query','direct',1,0,2)
        with tempfile.TemporaryDirectory() as root:
            model = Model()
            hits = find_similar(entries,Cache(),model,root,reference_hit=reference)
            self.assertEqual((hits[0].source_id,hits[0].start),('a',2))
            self.assertFalse(any(h.source_id=='a' and h.start==0 for h in hits))
            self.assertTrue(all(h.kind=='similar' for h in hits))
            calls = model.calls
            find_similar(entries,Cache(),model,root,reference_hit=reference)
            self.assertEqual(model.calls,calls)
            from search_engine import MODEL_REVISION
            np.save(Path(root)/f'1-{MODEL_REVISION}.npy',np.zeros((2,2),dtype=np.float32))
            find_similar(entries,Cache(),model,root,reference_hit=reference)
            self.assertEqual(model.calls,calls+1)
            image = Image.fromarray(np.ones((20,20,3),dtype=np.uint8))
            self.assertTrue(find_similar(entries,Cache(),model,root,reference_image=image))


class ClipTests(unittest.TestCase):
    def test_download_is_a_real_trimmed_video(self):
        with tempfile.TemporaryDirectory() as folder:
            source = Path(folder)/'source.avi'
            writer = cv2.VideoWriter(str(source),cv2.VideoWriter_fourcc(*'MJPG'),10,(64,48))
            self.assertTrue(writer.isOpened())
            for i in range(50):
                writer.write(np.full((48,64,3),i*4,dtype=np.uint8))
            writer.release()
            raw = source.read_bytes()
            identity = hashlib.sha256(raw).hexdigest()
            output = export_clip(raw,'.avi',identity,2,3.2,Path(folder)/'exports')
            cap = cv2.VideoCapture(str(output))
            try:
                self.assertTrue(cap.isOpened())
                duration = cap.get(cv2.CAP_PROP_FRAME_COUNT)/cap.get(cv2.CAP_PROP_FPS)
                self.assertAlmostEqual(duration,1.2,delta=.15)
                ok,frame = cap.read()
                self.assertTrue(ok)
                self.assertAlmostEqual(float(frame.mean()),80,delta=12)
            finally:
                cap.release()
            self.assertEqual(output,export_clip(raw,'.avi',identity,2,3.2,Path(folder)/'exports'))
            output.write_bytes(b'broken cached export')
            repaired = export_clip(raw,'.avi',identity,2,3.2,Path(folder)/'exports')
            check = cv2.VideoCapture(str(repaired))
            try:
                self.assertTrue(check.read()[0])
            finally:
                check.release()
            with self.assertRaises(ValueError):
                export_clip(raw,'.avi',identity,0,100,Path(folder)/'exports')


if __name__=='__main__':
    unittest.main()
