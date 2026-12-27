"""Application tests for the library/search/review workflow."""
from pathlib import Path
import tempfile
import unittest
from streamlit.testing.v1 import AppTest
from feedback import FeedbackStore
from library import Hit


class WorkspaceTests(unittest.TestCase):
    def test_index_search_and_review_two_same_named_sources(self):
        with tempfile.TemporaryDirectory() as folder:
            source=f'''
import sys
sys.path.insert(0,{str((Path(__file__).resolve().parents[1]/'src'/'cuerove'))!r})
from pathlib import Path
from unittest.mock import patch
import numpy as np
import studio
from feedback import FeedbackStore
from search_engine import Match
class Upload:
    name='same.mp4'
    size=7
    def __init__(self,value): self.value=value
    def getvalue(self): return self.value.encode()
class Cache:
    def prepare(self,raw,suffix,length,progress=None):
        return raw.decode(),self.load(raw.decode())
    def load(self,key):
        return np.zeros((2,8,224,224,3),dtype=np.uint8),np.array([[0.,2.],[2.,4.]])
class Model:
    def search(self,frames,ranges,query):
        return [Match(1.,0.,2.,0),Match(1.,2.,4.,1)]
class Checker:
    def check(self,frames,query): return (False,'No.') if query=='absent' else (True,'Yes.')
def get_checker(device,**kwargs):
    raise AssertionError('The retired checker must never be loaded')
def get_model(device,**kwargs):
    studio.st.session_state['tested_model_device']=device
    return Model()
def uploads(label,**kwargs): return [Upload('first'),Upload('second')] if label=='Add videos' else None
with patch.object(studio.st,'file_uploader',side_effect=uploads),patch.object(studio,'CACHE',Cache()),patch.object(studio,'DATA',Path({folder!r})),patch.object(studio,'FEEDBACK',FeedbackStore(Path({folder!r})/'feedback.db')),patch.object(studio,'load_model',get_model),patch.object(studio,'load_verifier',get_checker),patch.object(studio,'find_similar',lambda *args,**kwargs:[]):
    studio.main()
'''
            app=AppTest.from_string(source,default_timeout=15).run()
            self.assertFalse(app.exception)
            next(b for b in app.button if b.label=='Prepare videos').click().run()
            self.assertFalse(app.exception)
            self.assertEqual(len(app.session_state['studio_assets']),2)
            next(b for b in app.button if b.label=='Search the whole library').click().run()
            self.assertFalse(any(c.label=='Optional clip review' for c in app.checkbox))
            next(t for t in app.text_input if t.label=='Describe the moment').set_value('walking')
            next(b for b in app.button if b.label=='Find moments' and b.key!='nav-Find').click().run()
            self.assertFalse(app.exception)
            self.assertEqual(len(app.session_state['studio_result_Visual']['direct']),4)
            self.assertEqual(app.session_state['tested_model_device'],next(s for s in app.selectbox if s.label=='Processing device').value)
            next(s for s in app.selectbox if s.label=='Processing device').set_value('cuda').run()
            next(t for t in app.text_input if t.label=='Describe the moment').set_value('running')
            next(b for b in app.button if b.label=='Find moments' and b.key!='nav-Find').click().run()
            self.assertEqual(app.session_state['studio_result_Visual']['query'],'running')
            self.assertEqual(app.session_state['tested_model_device'],'cuda')
            self.assertEqual(next(t for t in app.text_input if t.label=='Describe the moment').value,'running')
            next(b for b in app.button if b.label=='Review moment').click().run()
            self.assertFalse(app.exception)
            self.assertEqual(app.session_state['studio_page'],'Find')
            next(b for b in app.button if b.label=='More like this').click().run()
            self.assertFalse(app.exception)
            self.assertEqual(app.session_state['studio_result_group'],'similar')
            next(r for r in app.radio if r.label=='Results').set_value('best').run()
            self.assertFalse(app.exception)
            next(b for b in app.button if b.key=='nav-Review').click().run()
            next(b for b in app.button if b.label=='Back to results').click().run()
            self.assertEqual(next(t for t in app.text_input if t.label=='Describe the moment').value,'running')
            self.assertEqual(len(app.session_state['studio_result_Visual']['direct']),4)
            self.assertEqual(len(app.session_state['studio_scope_saved']),2)
            self.assertFalse(app.exception)
            next(t for t in app.text_input if t.label=='Describe the moment').set_value('absent')
            next(b for b in app.button if b.label=='Find moments' and b.key!='nav-Find').click().run()
            self.assertEqual(app.session_state['studio_visual_group'],'best')
            self.assertTrue(all(h.kind=='unconfirmed' for h in app.session_state['studio_result_Visual']['direct']))
            self.assertTrue(app.session_state['studio_result_Visual']['nearest'])
            self.assertFalse(any('No matching action was detected' in w.value for w in app.warning))
            self.assertTrue(any(b.label=='Review moment' for b in app.button))
            next(r for r in app.radio if r.label=='Results').set_value('more').run()
            self.assertTrue(any('Other ranked possibilities' in c.value for c in app.caption))
            self.assertFalse(app.exception)
            next(b for b in app.button if b.key=='nav-Library').click().run()
            next(b for b in app.button if b.label=='Remove from library').click().run()
            self.assertEqual(len(app.session_state['studio_assets']),1)
            app.run()
            self.assertEqual(len(app.session_state['studio_assets']),1)
            self.assertFalse(app.exception)

    def test_feedback_correction_validation_and_removal(self):
        with tempfile.TemporaryDirectory() as folder:
            database=Path(folder)/'feedback.db'
            source=f'''
import sys
sys.path.insert(0,{str((Path(__file__).resolve().parents[1]/'src'/'cuerove'))!r})
import studio
from feedback import FeedbackStore
from library import Hit,VideoEntry
studio.FEEDBACK=FeedbackStore({str(database)!r})
hit=Hit('source','test.mp4','walking','walking','direct',1,1,4)
asset=studio.Asset('source','test.mp4',b'fixture',VideoEntry('source','test.mp4','key',5))
saved=studio.FEEDBACK.get(hit.identity)
bounds=studio.st.session_state.get('studio_clip_ranges',{{}}).get(hit.identity) or (1.,4.)
studio.clip_range_editor(asset,hit,*bounds)
studio.feedback_editor(asset,hit,*bounds,saved)
'''
            app=AppTest.from_string(source,default_timeout=15).run()
            app.radio[0].set_value('Correct')
            next(t for t in app.text_input if t.label=='Clip starts at').set_value('00:04.5')
            next(t for t in app.text_input if t.label=='Clip ends at').set_value('00:03.5')
            next(b for b in app.button if b.label=='Apply clip times').click().run()
            self.assertEqual(len(app.error),1)
            next(t for t in app.text_input if t.label=='Clip starts at').set_value('00:01.5')
            next(b for b in app.button if b.label=='Apply clip times').click().run()
            self.assertFalse(app.exception)
            next(r for r in app.radio if r.label=='Is this a match?').set_value('Correct')
            next(b for b in app.button if b.label=='Save feedback').click().run()
            hit=Hit('source','test.mp4','walking','walking','direct',1,1,4)
            saved=FeedbackStore(database).get(hit.identity)
            self.assertEqual(saved['rating'],'Correct')
            self.assertEqual(saved['corrected_start'],1.5)
            next(b for b in app.button if b.label=='Reset to suggested times').click().run()
            self.assertEqual(next(t for t in app.text_input if t.label=='Clip starts at').value,'00:01.0')
            next(b for b in app.button if b.label=='Save feedback').click().run()
            self.assertIsNone(FeedbackStore(database).get(hit.identity)['corrected_start'])
            next(b for b in app.button if b.label=='Remove feedback').click().run()
            self.assertIsNone(FeedbackStore(database).get(hit.identity))
            self.assertFalse(app.exception)
