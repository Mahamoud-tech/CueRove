from pathlib import Path
import tempfile,unittest
from unittest.mock import patch
import numpy as np
from people_groups import cluster_faces,group_appearances
from streamlit.testing.v1 import AppTest


class FaceTimelinePolishTests(unittest.TestCase):
    def test_balanced_grouping_retains_simultaneous_and_chain_guards(self):
        def row(v,source='a',start=0.):
            vector=np.array(v,dtype=float);vector/=np.linalg.norm(vector)
            return dict(vector=vector,source_id=source,start=start,end=start+1)
        self.assertEqual(len(cluster_faces([row([1,0]),row([1,0])],.42,'balanced')),2)
        chain=[row([1,0]),row([.7,.714],'b'),row([0,1],'c')]
        self.assertEqual(sorted(map(len,cluster_faces(chain,.42,'balanced'))),[1,2])

    def test_balanced_grouping_can_accept_an_angle_with_weak_pair_but_strong_group_support(self):
        def row(degrees,start):
            angle=np.deg2rad(degrees)
            return dict(vector=np.array([np.cos(angle),np.sin(angle)]),source_id='a',start=start,end=start+1)
        rows=[row(0,0),row(50,2),row(75,4)]
        self.assertEqual(len(cluster_faces(rows,.5)),2)
        self.assertEqual(len(cluster_faces(rows,.42,'balanced')),1)

    def test_uncodable_appearance_stays_available_for_manual_grouping(self):
        from types import SimpleNamespace
        from PIL import Image
        identity='a'*64
        with tempfile.TemporaryDirectory() as folder:
            root=Path(folder);gallery=root/(identity+'-v2');gallery.mkdir();Image.new('RGB',(32,32),'gray').save(gallery/'face-0001.jpg')
            record=dict(appearances=[dict(number=1,start=0.,end=1.,thumbnail='face-0001.jpg')])
            with patch('people_groups.read_gallery',return_value=record):
                result=group_appearances([SimpleNamespace(source_id=identity,name='sample')],root,SimpleNamespace(encode=lambda _:None),root/'vectors')
            self.assertEqual(len(result['groups']),1);self.assertTrue(result['groups'][0]['unmatched'])

    def test_hidden_previews_do_not_decode_or_duplicate_playback_controls(self):
        script='''
from unittest.mock import patch
import studio
from library import VideoEntry
asset=studio.Asset('sample','sample.mp4',b'fixture',VideoEntry('sample','sample.mp4','unused',10.))
with patch('preview_strip.preview_frames',side_effect=AssertionError('Hidden previews should not decode')):
    studio.preview_strip_view(asset,2.,8.)
'''
        app=AppTest.from_string(script).run();self.assertFalse(app.exception)
        self.assertEqual(len(app.slider),0);self.assertEqual(len(app.button),0)

    def test_unavailable_grouping_keeps_appearances_playable(self):
        with tempfile.TemporaryDirectory() as folder:
            from PIL import Image
            image=Path(folder)/'face.jpg';Image.new('RGB',(32,32),'gray').save(image)
            script=f'''
from pathlib import Path
from unittest.mock import patch
import studio
from library import VideoEntry
studio.DATA=Path({folder!r})
record=dict(frames_scanned=1,appearances=[dict(number=1,start=1.,end=2.,thumbnail='face.jpg')])
with patch.object(studio,'read_gallery',return_value=record),patch.object(studio,'gallery_path',return_value=Path({folder!r})),patch.object(studio,'load_face_encoder',side_effect=RuntimeError('Offline fixture')):
    studio.face_gallery(studio.Asset('fixture','sample',None,VideoEntry('fixture','sample','unused',4.)))
'''
            app=AppTest.from_string(script).run();self.assertFalse(app.exception)
            self.assertIn('Automatic face matching is unavailable',app.warning[0].value)
            next(b for b in app.button if b.label=='Play').click().run();self.assertFalse(app.exception)
            self.assertEqual(app.session_state['studio_preview_range'],('fixture',.75,2.5))
