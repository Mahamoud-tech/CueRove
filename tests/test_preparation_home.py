from pathlib import Path
import tempfile
import unittest
import cv2
import numpy as np
from streamlit.testing.v1 import AppTest
from video_decode import decode_timestamps


class PreparationHomeTests(unittest.TestCase):
    def test_tail_rounding_and_times_within_final_frame_but_not_past_endpoint(self):
        with tempfile.TemporaryDirectory() as folder:
            path=Path(folder)/'tail.avi'
            writer=cv2.VideoWriter(str(path),cv2.VideoWriter_fourcc(*'MJPG'),10,(64,48))
            self.assertTrue(writer.isOpened())
            for i in range(20):writer.write(np.full((48,64,3),(20,40,i*10),np.uint8))
            writer.release()
            frames=decode_timestamps(path,[0.,1.,1.90004])
            self.assertEqual(frames.shape,(3,224,224,3))
            self.assertGreater(float(frames[-1,:,:,0].mean()),180)
            # The final frame spans 1.9 through 2.0 seconds at 10 fps.
            within=decode_timestamps(path,[0.,1.92])
            self.assertGreater(float(within[-1,:,:,0].mean()),180)
            with self.assertRaises(ValueError):decode_timestamps(path,[0.,2.02])

    def test_retry_prepares_only_failed_video_and_clears_its_error(self):
        with tempfile.TemporaryDirectory() as folder:
            script=f'''
from pathlib import Path
from unittest.mock import patch
import numpy as np
import studio
from library import VideoEntry
root=Path({folder!r})
studio.st.session_state.setdefault('studio_assets',{{'ready':studio.Asset('ready','ready.mp4',b'ready',VideoEntry('ready','ready.mp4','ready',4.)),'failed':studio.Asset('failed','failed.mp4',b'failed',error='A requested source timestamp could not be decoded.')}})
studio.st.session_state.setdefault('studio_scope_saved',['ready'])
class Cache:
    def prepare(self,raw,suffix,length,progress=None):
        studio.st.session_state.setdefault('preparation_calls',[]).append(raw)
        if progress:progress(.5)
        return 'repaired',(np.zeros((2,16,288,288,3),np.uint8),np.array([[0.,2.],[2.,4.]]))
with patch.object(studio,'DATA',root),patch.object(studio,'CACHE',Cache()),patch.object(studio,'prepare_thumbnails'),patch.object(studio,'thumbnail',return_value=None),patch.object(studio,'folder_library_view'):
    studio.library_view()
'''
            app=AppTest.from_string(script).run();self.assertFalse(app.exception)
            self.assertTrue(app.error)
            next(b for b in app.button if b.label=='Retry preparation').click().run()
            self.assertFalse(app.exception);self.assertFalse(app.error)
            self.assertEqual(app.session_state['preparation_calls'],[b'failed'])
            self.assertEqual(app.session_state['studio_assets']['failed'].entry.cache_key,'repaired')
            self.assertEqual(app.session_state['studio_scope_saved'],['ready','failed'])
            self.assertEqual(app.session_state['studio_assets']['ready'].entry.cache_key,'ready')

    def test_brand_returns_to_library_without_clearing_imported_video(self):
        script='''
from unittest.mock import patch
import studio
studio.st.session_state.setdefault('studio_page','Review')
studio.st.session_state.setdefault('studio_assets',{'kept':studio.Asset('kept','kept.mp4',b'kept')})
with patch.object(studio,'workspace_data'),patch.object(studio,'library_view',side_effect=lambda:studio.st.caption('Library content')),patch.object(studio,'review_view',side_effect=lambda:studio.st.caption('Review content')):
    studio.main()
'''
        app=AppTest.from_string(script).run();self.assertFalse(app.exception)
        next(b for b in app.button if b.key=='brand-home').click().run()
        self.assertFalse(app.exception)
        self.assertEqual(app.session_state['studio_page'],'Library')
        self.assertEqual(app.session_state['studio_assets']['kept'].raw,b'kept')
        self.assertTrue(any(c.value=='Library content' for c in app.caption))
