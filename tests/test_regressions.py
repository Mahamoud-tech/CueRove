"""Adversarial and boundary cases found during the deeper visual review."""
from pathlib import Path
import tempfile
import unittest
import numpy as np

from library import VideoEntry, search_library
from media_tools import timecode
from search_engine import Match, VideoCache
from query_language import equivalent_descriptions
from verification import affirmative_answer
from presentation import thumbnail


class ReviewRegressions(unittest.TestCase):
    def test_corrupt_thumbnail_metadata_does_not_break_viewer(self):
        with tempfile.TemporaryDirectory() as folder:
            entry = VideoEntry('source','source.mp4','key',6)
            manifest = Path(folder)/'key.json'
            for content in ('broken','[]','[[0,0]]','[["bad",6]]'):
                manifest.write_text(content,encoding='utf-8')
                self.assertIsNone(thumbnail(entry,folder))

    def test_single_frame_video_can_be_prepared(self):
        import cv2
        with tempfile.TemporaryDirectory() as folder:
            source = Path(folder)/'short.avi'
            writer = cv2.VideoWriter(str(source),cv2.VideoWriter_fourcc(*'MJPG'),10,(64,48))
            self.assertTrue(writer.isOpened())
            writer.write(np.zeros((48,64,3),dtype=np.uint8))
            writer.release()
            cache = VideoCache(Path(folder)/'cache')
            _,(frames,ranges) = cache.prepare(source.read_bytes(),'.avi',6)
            self.assertEqual(frames.shape,(1,16,288,288,3))
            self.assertAlmostEqual(ranges[0,1],.1)

    def test_only_unqualified_yes_is_positive(self):
        for answer in ('Yes.', ' YES! ', 'yes'):
            self.assertTrue(affirmative_answer(answer))
        for answer in ('Yesterday', 'Yes, but unclear', 'No.', '', 'Possibly'):
            self.assertFalse(affirmative_answer(answer))

    def test_both_arms_constraint_is_not_discarded(self):
        phrases = equivalent_descriptions('lifting both hands up')
        self.assertTrue(all('both' in phrase for phrase in phrases))

    def test_equivalent_query_ranking_compares_sources_globally(self):
        class Cache:
            def load(self,key):
                return np.full((1,8,2,2,3),int(key),dtype=np.uint8),np.array([[0.,2.]])
        class Model:
            def search(self,frames,ranges,query):
                return [Match(float(frames[0,0,0,0,0]),0.,2.,0)]
        class Checker:
            def check(self,frames,query):
                return True,'Yes.'
        entries = [VideoEntry('lower','same.mp4','1',2),VideoEntry('higher','same.mp4','2',2)]
        result = search_library(entries,Cache(),Model(),Checker(),'action',descriptions=['action','equivalent'])
        self.assertEqual(result['direct'][0].source_id,'higher')

    def test_empty_or_invalid_interval_cache_is_rejected(self):
        with tempfile.TemporaryDirectory() as root:
            cache = VideoCache(root)
            frames = np.zeros((1,8,224,224,3),dtype=np.uint8)
            for ranges in (np.array([[2.,1.]]),np.array([[-1.,2.]]),np.array([[0.,601.]])):
                np.savez_compressed(Path(root)/'bad.npz',frames=frames,ranges=ranges)
                with self.assertRaises(ValueError):
                    cache.load('bad')
            np.savez_compressed(Path(root)/'empty.npz',frames=frames[:0],ranges=np.empty((0,2)))
            with self.assertRaises(ValueError):
                cache.load('empty')

    def test_timecode_carries_rounded_seconds(self):
        self.assertEqual(timecode(59.99),'01:00.0')
        self.assertEqual(timecode(3599.99),'60:00.0')


if __name__=='__main__':
    unittest.main()
