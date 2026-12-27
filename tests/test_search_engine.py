"""Regression checks; generated silent fixtures test plumbing, not AI accuracy."""
import json
from pathlib import Path
import tempfile
import unittest
import cv2
import numpy as np
from search_engine import Match, VideoCache, export_results, select_matches, windows, group_intervals


class SearchTests(unittest.TestCase):
    def test_group_occurrences_without_bridging_gaps(self):
        result = group_intervals([Match(2,0,6,0), Match(1,3,9,1), Match(3,12,18,2)])
        self.assertEqual([(x.start,x.end) for x in result], [(12,18),(0,9)])
        self.assertEqual(group_intervals([]), [])

    def test_windows_cover_tail_and_short_video(self):
        self.assertEqual(list(windows(1, 6, 3)), [(0, 1)])
        self.assertEqual(list(windows(10, 6, 3)), [(0, 6), (3, 9), (6, 10)])
        for args in [(0, 6, 3), (10, 0, 1), (10, 2, 3), (float('nan'), 2, 1)]:
            with self.assertRaises(ValueError):
                list(windows(*args))

    def test_group_representative_keeps_the_strongest_sections_evidence(self):
        grouped=group_intervals([Match(1.,0.,2.,0),Match(3.,1.,3.,1),Match(2.,2.,4.,2)])
        self.assertEqual(len(grouped),1)
        self.assertEqual(grouped[0].section,1)
        self.assertEqual((grouped[0].start,grouped[0].end),(0.,4.))

    def test_rank_and_suppress_overlaps(self):
        matches = [Match(1, 0, 6, 0), Match(3, 3, 9, 1), Match(2, 12, 18, 2)]
        self.assertEqual([m.section for m in select_matches(matches)], [1, 2])
        self.assertEqual(select_matches(matches, 0), [])

    def test_cache_round_trip_and_corruption_recovery(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / 'sample.avi'
            writer = cv2.VideoWriter(str(path), cv2.VideoWriter_fourcc(*'MJPG'), 10, (64, 48))
            self.assertTrue(writer.isOpened())
            for i in range(20):
                writer.write(np.full((48,64,3), i*10, dtype=np.uint8))
            writer.release()
            cache = VideoCache(Path(folder) / 'cache')
            raw = path.read_bytes()
            key, (frames, ranges) = cache.prepare(raw, '.avi', 2)
            self.assertEqual(frames.shape, (1,16,288,288,3))
            self.assertGreater(float(frames[0,-1].mean()), float(frames[0,0].mean()))
            np.testing.assert_array_equal(ranges, [[0,2]])
            for damaged in (b'broken',b''):
                (cache.root / f'{key}.npz').write_bytes(damaged)
                _, recovered = cache.prepare(raw, '.avi', 2)
                np.testing.assert_array_equal(recovered[0], frames)
            with self.assertRaises(ValueError):
                cache.load('../escape')
            cache.clear()
            self.assertEqual(list(cache.root.glob('*.npz')), [])

    def test_invalid_video(self):
        with tempfile.TemporaryDirectory() as folder:
            cache = VideoCache(folder)
            for raw in (b'', b'not video'):
                with self.assertRaises(ValueError):
                    cache.prepare(raw, '.mp4', 6)

    def test_export_contains_provenance(self):
        result = json.loads(export_results('pick up', [Match(2.3,0,6,0)], 'test.mp4'))
        self.assertFalse(result['verified'])
        self.assertEqual(result['matches'][0]['end'], 6)
        self.assertEqual(len(result['revision']), 40)


if __name__ == '__main__':
    unittest.main()
