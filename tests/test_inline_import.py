"""Inline uploads keep the current selection and prepare only new recordings."""
from pathlib import Path
from types import SimpleNamespace
import tempfile
import unittest
from unittest.mock import ANY,Mock,patch
import numpy as np
import studio
from library import VideoEntry


class InlineImportTests(unittest.TestCase):
    def test_subset_preparation_preserves_excluded_sources(self):
        first=VideoEntry('first','one.mp4','old',2.);excluded=VideoEntry('excluded','excluded.mp4','excluded',2.)
        assets={'first':studio.Asset('first','one.mp4',b'first',first),'excluded':studio.Asset('excluded','excluded.mp4',b'excluded',excluded),'new':studio.Asset('new','new.mp4',b'new')}
        state={'studio_assets':assets,'studio_scope_saved':['first']}
        cache=Mock();cache.prepare.return_value=('new-cache',(np.zeros((1,8,224,224,3),dtype=np.uint8),np.array([[0.,2.]])))
        with tempfile.TemporaryDirectory() as folder,patch.object(studio,'st',SimpleNamespace(session_state=state,progress=Mock(return_value=Mock()))),patch.object(studio,'CACHE',cache),patch.object(studio,'DATA',Path(folder)),patch.object(studio,'prepare_thumbnails'):
            studio.index_assets(2,source_ids=['new'])
        self.assertEqual(state['studio_scope_saved'],['first','new'])
        self.assertEqual(state['studio_index_signature'],('first','excluded','new'))
        self.assertIs(assets['first'].entry,first)
        cache.prepare.assert_called_once_with(b'new','.mp4',2,progress=ANY)
        self.assertTrue(callable(cache.prepare.call_args.kwargs['progress']))

    def test_inline_upload_updates_selection_before_widget_creation(self):
        from streamlit.testing.v1 import AppTest
        with tempfile.TemporaryDirectory() as folder:
            source=f'''
from pathlib import Path
from unittest.mock import patch
import hashlib,numpy as np
import studio
from feedback import FeedbackStore
from library import VideoEntry
first=hashlib.sha256(b'first').hexdigest();excluded=hashlib.sha256(b'excluded').hexdigest()
studio.st.session_state.setdefault('studio_page','Find')
studio.st.session_state.setdefault('studio_assets',{{first:studio.Asset(first,'one.mp4',b'first',VideoEntry(first,'one.mp4','first',2.)),excluded:studio.Asset(excluded,'excluded.mp4',b'excluded',VideoEntry(excluded,'excluded.mp4','excluded',2.))}})
studio.st.session_state.setdefault('studio_scope_saved',[first])
studio.st.session_state.setdefault('studio_scope_signature',(first,))
studio.st.session_state.setdefault('studio_index_signature',(first,excluded))
if studio.st.button('Stage inline fixture'):studio.st.session_state['fixture_upload']=True
class Upload:
    name='new.mp4';size=3;file_id='new-inline'
    def getvalue(self):return b'new'
class Cache:
    def load(self,key):return np.zeros((1,8,224,224,3),dtype=np.uint8),np.array([[0.,2.]])
    def prepare(self,raw,suffix,length,progress=None):
        studio.st.session_state['fixture_prepared']=studio.st.session_state.get('fixture_prepared',0)+1
        return 'new-cache',self.load('new-cache')
def uploads(label,**kwargs):
    return [Upload()] if label=='Add videos to library' and studio.st.session_state.get('fixture_upload') else None
with patch.object(studio.st,'file_uploader',side_effect=uploads),patch.object(studio,'CACHE',Cache()),patch.object(studio,'DATA',Path({folder!r})),patch.object(studio,'FEEDBACK',FeedbackStore(Path({folder!r})/'feedback.db')),patch.object(studio,'prepare_thumbnails'):
    studio.main()
'''
            app=AppTest.from_string(source,default_timeout=10).run()
            self.assertFalse(app.exception)
            next(b for b in app.button if b.label=='Stage inline fixture').click().run()
            self.assertFalse(app.exception)
            self.assertEqual(len(app.session_state['studio_assets']),3)
            self.assertEqual(len(app.session_state['studio_scope_saved']),2)
            self.assertEqual(app.session_state['fixture_prepared'],1)
            self.assertEqual(next(m for m in app.multiselect if m.label=='Videos to search').value,app.session_state['studio_scope_saved'])
