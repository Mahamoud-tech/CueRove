"""Protect the user's download, preparation and feedback expectations."""
from pathlib import Path
from types import SimpleNamespace
import tempfile
import unittest
from unittest.mock import Mock,MagicMock,patch
from streamlit.testing.v1 import AppTest
from media_tools import clip_timecode,parse_clip_time
import studio


class ClarityTests(unittest.TestCase):
    def test_editable_times_are_unambiguous_and_stay_inside_the_real_tail(self):
        self.assertEqual(parse_clip_time('00:10.3'),10.3)
        self.assertEqual(parse_clip_time('01:03.25'),63.25)
        self.assertEqual(parse_clip_time('9.5'),9.5)
        for value in [0.,9.5,59.9999,128.958333333]:
            decoded=parse_clip_time(clip_timecode(value))
            self.assertLessEqual(decoded,value+1e-9)
            self.assertLess(value-decoded,.00101)
        for text in ['00:60','-1','NaN','inf','01:02:03','ten']:
            with self.assertRaises(ValueError):parse_clip_time(text)

    def test_mp4_generation_is_deferred_until_download_and_does_not_request_a_rerun(self):
        with tempfile.TemporaryDirectory() as folder:
            output=Path(folder)/'clip.mp4';output.write_bytes(b'encoded clip')
            fake=SimpleNamespace(container=MagicMock(),columns=Mock(return_value=[MagicMock(),MagicMock()]),markdown=Mock(),caption=Mock(),download_button=Mock())
            asset=SimpleNamespace(raw=b'source',name='source.mp4',source_id='identity')
            with patch.object(studio,'st',fake),patch.object(studio,'export_clip',return_value=output) as encode:
                studio.clip_download_bar(asset,1.2,2.7)
                encode.assert_not_called()
                args,kwargs=fake.download_button.call_args
                self.assertEqual(args[0],'Download video clip')
                self.assertEqual(args[3],'video/mp4')
                self.assertEqual(kwargs['on_click'],'ignore')
                self.assertEqual(args[1](),b'encoded clip')
                encode.assert_called_once()

    def test_empty_first_speech_query_does_not_start_transcription(self):
        source='''
from unittest.mock import patch
import studio
from library import VideoEntry
entries=[VideoEntry('fixture','source.mp4','unused',5.)]
studio.st.session_state.setdefault('studio_assets',{})
with patch.object(studio,'speech_transcripts',return_value={}),patch.object(studio,'prepare_speech',side_effect=AssertionError('Unexpected transcription')):
    studio.speech_search(entries)
'''
        app=AppTest.from_string(source).run()
        button=next(b for b in app.button if b.label=='Prepare & find speech')
        self.assertFalse(button.disabled)
        button.click().run()
        self.assertFalse(app.exception)
        self.assertTrue(any('Enter the words' in e.value for e in app.error))

    def test_navigation_renders_once_per_click(self):
        with tempfile.TemporaryDirectory() as folder:
            source=f'''
from pathlib import Path
from unittest.mock import patch
import studio
from feedback import FeedbackStore
studio.st.session_state['fixture_runs']=studio.st.session_state.get('fixture_runs',0)+1
with patch.object(studio,'FEEDBACK',FeedbackStore(Path({folder!r})/'feedback.db')):
    studio.main()
'''
            app=AppTest.from_string(source).run()
            previous=app.session_state['fixture_runs']
            next(b for b in app.button if b.key=='nav-Review').click().run()
            self.assertFalse(app.exception)
            self.assertEqual(app.session_state['fixture_runs'],previous+1)
            self.assertEqual(app.session_state['studio_page'],'Review')

    def test_hidden_face_gallery_is_not_rendered(self):
        with tempfile.TemporaryDirectory() as folder:
            source=f'''
from pathlib import Path
from unittest.mock import patch
import studio
from feedback import FeedbackStore
from library import VideoEntry,Hit
asset=studio.Asset('fixture','source.mp4',b'fixture',VideoEntry('fixture','source.mp4','unused',5.))
studio.st.session_state.setdefault('studio_assets',{{'fixture':asset}})
studio.st.session_state.setdefault('studio_hit',Hit('fixture','source.mp4','walking','walking','unconfirmed',1.,1.,3.))
studio.st.session_state['studio_active_mode']='Visual'
with patch.object(studio,'FEEDBACK',FeedbackStore(Path({folder!r})/'feedback.db')),patch.object(studio,'face_gallery',side_effect=AssertionError('Hidden gallery rendered')):
    studio.review_view(inline=True)
'''
            app=AppTest.from_string(source).run()
            self.assertFalse(app.exception)

    def test_face_play_keeps_the_open_tab_and_applies_its_source_range(self):
        with tempfile.TemporaryDirectory() as folder:
            source=f'''
from pathlib import Path
from unittest.mock import patch
import studio
from feedback import FeedbackStore
from library import VideoEntry
asset=studio.Asset('fixture','source.mp4',b'fixture',VideoEntry('fixture','source.mp4','unused',5.))
studio.st.session_state.setdefault('studio_assets',{{'fixture':asset}})
studio.st.session_state.setdefault('studio_review_source','fixture')
if not studio.st.session_state.get('fixture_setup'):
    studio.st.session_state.update(fixture_setup=True,studio_faces_open=True)
def gallery(asset):
    if studio.st.button('Play face fixture'):
        studio.st.session_state.update(studio_preview_range=('fixture',2.,4.),studio_faces_open=True)
        studio.navigate('Review')
with patch.object(studio,'FEEDBACK',FeedbackStore(Path({folder!r})/'feedback.db')),patch.object(studio,'face_gallery',gallery):
    studio.review_view()
'''
            app=AppTest.from_string(source).run()
            self.assertFalse(app.exception)
            next(b for b in app.button if b.label=='Play face fixture').click().run()
            self.assertFalse(app.exception)
            self.assertEqual(app.session_state['studio_preview_range'],('fixture',2.,4.))
            self.assertEqual(app.session_state['studio-inspector-fixture'],'Faces')
