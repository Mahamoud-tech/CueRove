"""Library isolation, feedback persistence and source-time refinement checks."""
from dataclasses import replace
import hashlib
import json
from pathlib import Path
import tempfile
import unittest

import cv2
import numpy as np

from feedback import FeedbackStore
from library import Hit, VideoEntry, check_interval, export_library_result, refine_hit, search_library
from search_engine import Match


class FakeCache:
    def load(self, key):
        # Marker per video; no model output or actual recognition is asserted.
        return np.full((2,8,2,2,3), int(key), dtype=np.uint8), np.array([[0,2],[2,4]])


class FakeModel:
    def search(self, frames, ranges, query):
        return [Match(float(frames[0,0,0,0,0]), a,b,i) for i,(a,b) in enumerate(ranges)]


class FakeVerifier:
    def __init__(self, accept):
        self.accept = accept
        self.calls = []

    def check(self, frames, query):
        self.calls.append((int(frames[0,0,0,0]), query))
        keep = self.accept(int(frames[0,0,0,0]), query)
        return keep, 'Yes.' if keep else 'No.'


class LibraryTests(unittest.TestCase):
    def test_shot_evidence_is_bracketed_in_source_time_without_claiming_an_exact_cut(self):
        class ShotVerifier:
            def check_with_evidence(self,frames,query):
                return dict(accepted=True,answer='Yes.',frame_span=(5,7))
        original=Match(1.,30.,36.,0)
        keep,_,bounded,span=check_interval(ShotVerifier(),np.zeros((8,2,2,3),dtype=np.uint8),'walking',original)
        self.assertTrue(keep)
        self.assertEqual(span,(5,7))
        self.assertAlmostEqual(bounded.start,30+6*4/7)
        self.assertEqual(bounded.end,36.)
        self.assertEqual(bounded.section,original.section)
        self.assertEqual((original.start,original.end),(30.,36.))

    def setUp(self):
        self.entries = [VideoEntry('first', 'same.mp4','1',4), VideoEntry('second','same.mp4','2',4)]

    def test_same_name_different_sources_stay_separate(self):
        result = search_library(self.entries, FakeCache(), FakeModel(), FakeVerifier(lambda marker,q: True), 'walking')
        self.assertEqual(len(result['direct']), 2)
        self.assertEqual({hit.source_id for hit in result['direct']}, {'first','second'})
        self.assertTrue(all((hit.start,hit.end)==(0,4) for hit in result['direct']))
        exported = json.loads(export_library_result(result))
        self.assertEqual(len(exported['direct']),2)
        self.assertFalse(exported['human_verified'])

    def test_related_does_not_fill_other_videos_when_direct_exists(self):
        verifier = FakeVerifier(lambda marker,q: marker == 2)
        result = search_library(self.entries, FakeCache(), FakeModel(), verifier, 'walking', 'running')
        self.assertEqual([hit.source_id for hit in result['direct']], ['second'])
        self.assertEqual(result['related'], [])
        self.assertFalse(any(query == 'running' for _,query in verifier.calls))

    def test_related_and_no_match_separation(self):
        result = search_library(self.entries, FakeCache(), FakeModel(),
                                FakeVerifier(lambda marker,q: q == 'running'), 'walking', 'running')
        self.assertEqual(result['direct'], [])
        self.assertEqual(len(result['related']), 2)
        self.assertTrue(all(hit.kind == 'related' and hit.query == 'walking' for hit in result['related']))
        absent = search_library(self.entries, FakeCache(), FakeModel(), FakeVerifier(lambda marker,q: False), 'walking')
        self.assertEqual(absent['direct'], [])
        self.assertEqual(absent['related'], [])
        self.assertTrue(absent['nearest'])

    def test_feedback_persists_updates_deletes_and_separates_sources(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder)/'feedback.sqlite3'
            store = FeedbackStore(path)
            hit = Hit('first','same.mp4','walk','walking','direct',1,0,4)
            other = replace(hit, source_id='second')
            store.save(hit,'Correct', "quote ' test", 0.5,3.5,4)
            store.save(other,'Wrong')
            reopened = FeedbackStore(path)
            self.assertEqual(reopened.get(hit.identity)['corrected_start'],0.5)
            reopened.save(hit,'Unsure')
            self.assertIsNone(reopened.get(hit.identity)['corrected_start'])
            self.assertEqual(len(json.loads(reopened.export())),2)
            reopened.remove(hit.identity)
            self.assertIsNone(reopened.get(hit.identity))
            self.assertEqual(reopened.get(other.identity)['rating'],'Wrong')
            for start,end in [(3,2),(-1,2),(0,5),(float('nan'),2)]:
                with self.assertRaises(ValueError):
                    store.save(hit,'Correct',corrected_start=start,corrected_end=end,duration=4)

    def test_concurrent_feedback_writes_do_not_mix_records(self):
        from concurrent.futures import ThreadPoolExecutor
        with tempfile.TemporaryDirectory() as folder:
            store = FeedbackStore(Path(folder)/'feedback.sqlite3')
            hits = [Hit(f'source-{i}','same.mp4','walk','walking','direct',1,0,4) for i in range(12)]
            def save(hit):
                store.save(hit,'Unsure',hit.source_id)
            with ThreadPoolExecutor(max_workers=4) as pool:
                list(pool.map(save,hits))
            rows = json.loads(store.export())
            self.assertEqual(len(rows),12)
            self.assertTrue(all(row['note']==row['hit']['source_id'] for row in rows))

    def test_refinement_decodes_original_with_global_offsets(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder)/'fixture.avi'
            writer = cv2.VideoWriter(str(path),cv2.VideoWriter_fourcc(*'MJPG'),10,(64,48))
            self.assertTrue(writer.isOpened())
            for i in range(100):
                writer.write(np.full((48,64,3), i*2,dtype=np.uint8))
            writer.release()
            raw = path.read_bytes()
            entry = VideoEntry(hashlib.sha256(raw).hexdigest(),'fixture.avi','unused',10)
            hit = Hit(entry.source_id,entry.name,'action','action','direct',1,5,8)
            class Checker:
                def check(self, frames, query):
                    # Original source is bright only in its later seconds.
                    keep = float(frames[3].mean()) >= 120
                    return keep, str(keep)
            result = refine_hit(raw,'.avi',entry,hit,Checker())
            self.assertTrue(result)
            self.assertGreaterEqual(result[0].start,5)
            self.assertLessEqual(result[0].end,10)
            self.assertTrue(result[0].refined)
            with self.assertRaises(ValueError):
                refine_hit(b'wrong source','.avi',entry,hit,Checker())


if __name__ == '__main__':
    unittest.main()
