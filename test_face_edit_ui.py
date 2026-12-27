from pathlib import Path
import tempfile,unittest
from PIL import Image
from streamlit.testing.v1 import AppTest


class FaceEditUITests(unittest.TestCase):
    def test_label_and_split_controls_persist_without_widget_errors(self):
        with tempfile.TemporaryDirectory() as folder:
            path=Path(folder)/'sample.png';Image.new('RGB',(64,64),'gray').save(path)
            script=f'''
from pathlib import Path
from unittest.mock import patch
import studio
from library import VideoEntry
root=Path({folder!r})
members=[dict(source_id='fixture',source_name='sample.mp4',number=i,start=float(i),end=float(i+1),thumbnail={str(path)!r}) for i in range(2)]
studio.st.session_state.setdefault('studio_assets',{{}})
studio.st.session_state.setdefault('studio_people_groups',dict(groups=[dict(members=members,source_count=1)],warning='Test suggestions',limit_reached=False))
with patch.object(studio,'DATA',root),patch.object(studio,'read_gallery',return_value=dict(appearances=[dict(number=i,start=float(i),end=float(i+1)) for i in range(2)],frames_scanned=2)),patch.object(studio,'load_face_encoder',return_value=None),patch.object(studio,'group_appearances',return_value=studio.st.session_state['studio_people_groups']):
    studio.face_gallery(studio.Asset('fixture','sample.mp4',b'',VideoEntry('fixture','sample.mp4','unused',4)))
'''
            app=AppTest.from_string(script,default_timeout=20).run();self.assertFalse(app.exception)
            app.text_input[0].set_value('Presenter');next(b for b in app.button if b.label=='Save name').click().run();self.assertFalse(app.exception)
            self.assertTrue(any('Presenter' in e.label for e in app.expander))
            app.multiselect[0].set_value([app.multiselect[0].value[0]])
            next(b for b in app.button if b.label=='Update person').click().run();self.assertFalse(app.exception)
            self.assertEqual(len(app.text_input),2)
