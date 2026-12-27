from pathlib import Path
import tempfile
import unittest
from streamlit.testing.v1 import AppTest
from presentation import highlighted_excerpt
from speech import export_subtitles


class SpeechInterfaceTests(unittest.TestCase):
    def test_highlight_escapes_transcript_and_query_markup(self):
        text=highlighted_excerpt('<img src=x> Oh, my GOD!','oh my god')
        self.assertIn('&lt;img src=x&gt;',text)
        self.assertIn('<mark>Oh, my GOD</mark>',text)
        self.assertNotIn('<img',text)
        self.assertEqual(highlighted_excerpt('safe','<script>'),'safe')

    def test_subtitle_millisecond_carry(self):
        output=export_subtitles({'segments':[dict(start=59.9996,end=61.25,text=' Hello. ')]})
        self.assertIn('00:01:00,000 --> 00:01:01,250',output)
        self.assertTrue(output.endswith('Hello.\n'))

    def test_partial_preparation_error_retry_search_and_profile_switch(self):
        with tempfile.TemporaryDirectory() as folder:
            source=f'''
import sys,json
sys.path.insert(0,{str((Path(__file__).resolve().parents[1]/'src'/'cuerove'))!r})
from pathlib import Path
from unittest.mock import patch
import streamlit as st
import studio
from library import VideoEntry
from feedback import FeedbackStore
from speech import VERSION,cache_path
studio.DATA=Path({folder!r})
entries=[VideoEntry('a','one.mp4','a',5.),VideoEntry('b','two.mp4','b',5.)]
st.session_state.setdefault('studio_assets',{{e.source_id:studio.Asset(e.source_id,e.name,b'fixture',e) for e in entries}})
def fake(raw,suffix,identity,duration,root,profile,language):
    calls=st.session_state.setdefault('calls',{{}})
    calls[identity]=calls.get(identity,0)+1
    if identity=='b' and not st.session_state.get('retry'): raise RuntimeError('Unreadable audio fixture')
    data=dict(source_id=identity,version=VERSION,duration=duration,status='ready',language='en',
        words=[dict(text=' hello',start=1.,end=2.)],segments=[dict(text=' hello',start=1.,end=2.)])
    path=cache_path(root,identity,profile,language)
    path.parent.mkdir(exist_ok=True)
    path.write_text(json.dumps(data),encoding='utf-8')
    return data
with patch.object(studio,'transcribe',fake),patch.object(studio,'show_video',return_value=True),patch.object(studio.LOGGER,'exception'),patch.object(studio,'FEEDBACK',FeedbackStore(Path({folder!r})/'feedback.db')):
    studio.speech_search(entries)
'''
            app=AppTest.from_string(source).run()
            next(b for b in app.button if b.label=='Prepare speech').click().run()
            self.assertFalse(app.exception)
            self.assertEqual(len(app.error),1)
            self.assertFalse(next(b for b in app.button if b.label=='Prepare & find speech').disabled)
            app.session_state['retry']=True
            next(t for t in app.text_input if t.label=='Words or phrase').set_value('HELLO')
            next(b for b in app.button if b.label=='Prepare & find speech').click().run()
            self.assertEqual(app.session_state['calls']['a'],1)
            self.assertFalse(app.exception)
            self.assertEqual(len(app.session_state['studio_result_Speech']['direct']),2)
            next(s for s in app.selectbox if s.label=='Recording language').set_value('English').run()
            self.assertFalse(next(b for b in app.button if b.label=='Prepare & find speech').disabled)
            self.assertNotIn('studio_result_Speech',app.session_state)
            self.assertFalse(app.exception)
