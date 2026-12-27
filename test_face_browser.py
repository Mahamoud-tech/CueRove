"""Appearance browsing preserves source identity and avoids identity claims."""
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch
import hashlib
import json
import tempfile
import unittest
import cv2
import numpy as np
from face_browser import link_detections,scan_faces,read_gallery,clear_gallery,gallery_path,VERSION


class FaceBrowsingTests(unittest.TestCase):
    def test_tracks_adjacent_faces_separately_and_breaks_when_a_face_disappears(self):
        tracks=[];frame=np.full((640,640,3),100,dtype=np.uint8)
        boxes=[(20,20,100,100),(300,30,390,120)]
        link_detections(tracks,boxes,frame,0.,None,3.)
        link_detections(tracks,boxes,frame,.5,0.,3.)
        self.assertEqual(len(tracks),2)
        self.assertTrue(all(t['observations']==2 for t in tracks))
        link_detections(tracks,[],frame,1.,.5,3.)
        link_detections(tracks,boxes[:1],frame,1.5,1.,3.)
        self.assertEqual(len(tracks),3)
        self.assertEqual(tracks[-1]['start'],1.5)

    def test_gallery_rejects_foreign_source_and_path_traversal(self):
        with tempfile.TemporaryDirectory() as folder:
            identity='a'*64;root=gallery_path(folder,identity);root.mkdir()
            for value in ['../face.jpg','face-0001.jpg']:
                payload=dict(source_id=identity,version=VERSION,duration=2.,appearances=[dict(number=1,start=0.,end=1.,preview_time=.5,thumbnail=value)])
                (root/'appearances.json').write_text(json.dumps(payload))
                self.assertIsNone(read_gallery(folder,identity))
            with self.assertRaises(ValueError):gallery_path(folder,'../escape')
            with self.assertRaises(ValueError):scan_faces(b'video','.mp4',identity,folder,folder)

    def test_real_silent_container_scan_cache_reuse_and_clear_leave_source_untouched(self):
        with tempfile.TemporaryDirectory() as directory:
            root=Path(directory);source=root/'source.avi'
            writer=cv2.VideoWriter(str(source),cv2.VideoWriter_fourcc(*'MJPG'),10,(64,48))
            self.assertTrue(writer.isOpened())
            for _ in range(20):writer.write(np.full((48,64,3),120,dtype=np.uint8))
            writer.release();raw=source.read_bytes();identity=hashlib.sha256(raw).hexdigest()
            detector=SimpleNamespace(detect=lambda frame:(None,np.array([[100,100,100,100,0,0,0,0,0,0,0,0,0,0,.99]],dtype=np.float32)))
            with patch('face_browser.FaceDetailReader',return_value=SimpleNamespace(detector=detector)) as loader:
                record=scan_faces(raw,'.avi',identity,root/'faces',root/'models')
                self.assertEqual(len(record['appearances']),1)
                self.assertEqual(record['frames_scanned'],5)
                self.assertEqual(record['appearances'][0]['start'],0.)
                self.assertEqual(record['appearances'][0]['end'],2.)
                self.assertEqual(scan_faces(raw,'.avi',identity,root/'faces',root/'models'),record)
                self.assertEqual(loader.call_count,1)
            self.assertEqual(source.read_bytes(),raw)
            outside=root/'keep.jpg';outside.write_bytes(b'keep')
            clear_gallery(root/'faces',identity)
            self.assertIsNone(read_gallery(root/'faces',identity))
            self.assertTrue(outside.exists())

    def test_play_appearance_preserves_source_and_sets_timestamp(self):
        from streamlit.testing.v1 import AppTest
        with tempfile.TemporaryDirectory() as directory:
            identity=hashlib.sha256(b'fixture').hexdigest();root=Path(directory)
            gallery=gallery_path(root/'face-previews',identity);gallery.mkdir(parents=True)
            cv2.imwrite(str(gallery/'face-0001.jpg'),np.full((160,160,3),120,dtype=np.uint8))
            record=dict(source_id=identity,version=VERSION,duration=10.,frames_scanned=20,appearances=[dict(number=1,start=4.,end=6.,preview_time=5.,thumbnail='face-0001.jpg')])
            (gallery/'appearances.json').write_text(json.dumps(record))
            script=f'''
from pathlib import Path
import studio
from library import VideoEntry
from unittest.mock import patch
from types import SimpleNamespace
studio.DATA=Path({directory!r})
asset=studio.Asset({identity!r},'fixture.mp4',b'fixture',VideoEntry({identity!r},'fixture.mp4','unused',10.))
with patch.object(studio,'load_face_encoder',return_value=SimpleNamespace(encode=lambda _:None)):
    studio.face_gallery(asset)
'''
            app=AppTest.from_string(script).run()
            self.assertFalse(app.exception)
            next(b for b in app.button if b.label=='Play').click().run()
            self.assertFalse(app.exception)
            self.assertEqual(app.session_state['studio_preview_range'],(identity,3.75,6.5))
            self.assertEqual(app.session_state['studio_review_source'],identity)
            next(b for b in app.button if b.label=='Remove face previews').click().run()
            self.assertFalse(app.exception)
            self.assertIsNone(read_gallery(root/'face-previews',identity))


if __name__=='__main__':unittest.main()
