import unittest
from streamlit.testing.v1 import AppTest
from player_controls import full_recording_controls


class RecordingHighlightTests(unittest.TestCase):
    def test_highlight_rejects_ranges_outside_the_recording(self):
        for start,end,duration in [(-1.,2.,30.),(4.,6.,5.),(4.,4.,30.),(0.,float('nan'),30.)]:
            with self.subTest(start=start,end=end,duration=duration):
                with self.assertRaises(ValueError):full_recording_controls('.player video',start,end,duration)

    def test_full_recording_allows_seeking_outside_selection_and_bounded_views_remain_bounded(self):
        script='''
from unittest.mock import patch
import streamlit as st
import studio
from library import VideoEntry
asset=studio.Asset('fixture','sample.mp4',b'fixture',VideoEntry('fixture','sample.mp4','unused',30.))
full=st.checkbox('Full recording',value=True)
st.button('Seek outside selected moment',on_click=studio.seek_preview,args=('fixture',17.25))
with patch.object(studio,'browser_video',return_value=b'fixture'),patch.object(studio.st,'video') as player:
    studio.show_video(asset,4.,6.,full_recording=full)
    st.session_state['player_options']=dict(player.call_args.kwargs)
'''
        app=AppTest.from_string(script).run();self.assertFalse(app.exception)
        self.assertIsNone(app.session_state['player_options']['end_time'])
        self.assertEqual(app.session_state['player_options']['start_time'],4.)
        app.button[0].click().run();self.assertFalse(app.exception)
        self.assertEqual(app.session_state['player_options']['start_time'],17.25)
        self.assertIsNone(app.session_state['player_options']['end_time'])
        app.checkbox[0].set_value(False).run();self.assertFalse(app.exception)
        self.assertEqual(app.session_state['player_options']['start_time'],4.)
        self.assertEqual(app.session_state['player_options']['end_time'],6)
