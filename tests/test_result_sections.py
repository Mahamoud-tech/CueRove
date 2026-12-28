import tempfile
import unittest
from streamlit.testing.v1 import AppTest
from library import Hit
from result_sections import visual_sections


def hit(index,score=None,kind='unconfirmed'):
    return Hit('fixture','sample.mp4','soda','soda',kind,1-index/20 if score is None else score,index*2.,index*2.+1.)


class ResultSectionsTests(unittest.TestCase):
    def test_shortlist_and_remaining_candidates_are_disjoint_and_complete(self):
        rows=[hit(i) for i in range(8)]
        result=visual_sections(dict(nearest=rows+rows,direct=rows,candidate_limit=12))
        self.assertEqual(result['best'],rows[:3])
        self.assertEqual(result['more'],rows[3:])
        self.assertFalse(result['related'] or result['similar'])

    def test_wrong_results_leave_shortlist_and_confirmation_is_personal_feedback(self):
        rows=[hit(i) for i in range(6)]
        related=hit(10,score=50.,kind='related')
        result=visual_sections(dict(nearest=rows,related=[related]),{rows[0].identity:'Wrong',rows[-1].identity:'Correct',related.identity:'Correct'})
        self.assertEqual(result['best'][0],rows[-1])
        self.assertEqual(result['wrong'],[rows[0]])
        self.assertNotIn(related,result['best'])
        self.assertEqual(result['related'],[related])

    def test_failed_legacy_checks_cannot_promote_candidates_to_best(self):
        rows=[hit(i) for i in range(4)]
        result=visual_sections(dict(checked=True,direct=[],nearest=rows))
        self.assertFalse(result['best'])
        self.assertEqual(result['more'],rows)

    def test_broader_and_similar_searches_never_fill_empty_original_results(self):
        related=hit(8,kind='related');similar=hit(9,kind='similar')
        result=visual_sections(dict(related=[related],similar=[similar]))
        self.assertFalse(result['best'])
        self.assertEqual(result['related'],[related]);self.assertEqual(result['similar'],[similar])

    def test_reference_image_has_its_own_shortlist_without_duplicate_similar_view(self):
        rows=[hit(i,kind='similar') for i in range(5)]
        result=visual_sections(dict(query='Reference image',similar=rows))
        self.assertEqual(result['best'],rows[:3]);self.assertEqual(result['more'],rows[3:])
        self.assertFalse(result['similar'])

    def test_invalid_scores_cannot_appear_as_best_matches(self):
        result=visual_sections(dict(nearest=[hit(0,float('nan')),hit(1,float('inf'))]))
        self.assertFalse(any(result.values()))

    def test_result_views_do_not_mix_cards_and_preserve_selection_and_reset(self):
        with tempfile.TemporaryDirectory() as folder:
            script=f'''
from pathlib import Path
from unittest.mock import patch
import streamlit as st
import studio
from feedback import FeedbackStore
from library import VideoEntry,Hit
root=Path({folder!r})
entry=VideoEntry('fixture','sample.mp4','unused',30.)
rows=[Hit('fixture','sample.mp4','soda','soda','unconfirmed',1-i/20,i*2.,i*2.+1.) for i in range(7)]
broad=Hit('fixture','sample.mp4','soda','a drink','related',2.,20.,21.)
similar=Hit('fixture','sample.mp4','soda','visual resemblance','similar',3.,22.,23.)
st.session_state.setdefault('studio_assets',{{}})
if not st.session_state.get('initialized'):
    st.session_state['initialized']=True
    studio.set_result('Visual',dict(query='soda',nearest=rows,direct=rows,related=[broad],similar=[similar],text_matches=[Hit('fixture','sample.mp4','silent','SILENT','screen_text',.99,24.,25.)],candidate_limit=12),'nearest')
if st.button('Run a fresh search'):
    studio.set_result('Visual',dict(query='soda again',nearest=rows,direct=rows,related=[],similar=[],candidate_limit=12),'nearest')
def preview(**kwargs):st.caption('Selected clip: '+str(st.session_state['studio_hit'].start))
with patch.object(studio,'DATA',root),patch.object(studio,'FEEDBACK',FeedbackStore(root/'feedback.db')),patch.object(studio,'thumbnail',return_value=None),patch.object(studio,'review_view',side_effect=preview),patch.object(studio,'show_video',return_value=True):
    studio.result_grid('Visual',[entry])
'''
            app=AppTest.from_string(script).run();self.assertFalse(app.exception)
            self.assertEqual(app.session_state['studio_visual_group'],'best')
            self.assertEqual(len([b for b in app.button if b.label=='Review moment']),3)
            self.assertTrue(any('Search: soda' in m.value for m in app.markdown))
            self.assertTrue(any('Needs review' in m.value for m in app.markdown))
            self.assertFalse(any('Confirmed by you' in m.value for m in app.markdown))
            next(r for r in app.radio if r.label=='Results').set_value('more').run();self.assertFalse(app.exception)
            self.assertEqual(len([b for b in app.button if b.label=='Review moment']),4)
            self.assertEqual(app.session_state['studio_hit'].start,6.)
            next(b for b in app.button if b.label=='Review moment').click().run();self.assertFalse(app.exception)
            self.assertEqual(app.session_state['studio_visual_group'],'more')
            next(r for r in app.radio if r.label=='Results').set_value('text').run();self.assertFalse(app.exception)
            self.assertEqual(len([b for b in app.button if b.label=='Review moment']),1)
            self.assertTrue(any('Recognized text - review lettering' in m.value for m in app.markdown))
            self.assertTrue(any('SILENT' in m.value for m in app.markdown))
            next(b for b in app.button if b.label=='Review moment').click().run();self.assertFalse(app.exception)
            self.assertEqual(app.session_state['studio_hit'].start,24.)
            app.run();self.assertFalse(app.exception)
            next(r for r in app.radio if r.label=='Results').set_value('related').run();self.assertFalse(app.exception)
            self.assertEqual(len([b for b in app.button if b.label=='Review moment']),1)
            self.assertEqual(app.session_state['studio_hit'].description,'a drink')
            next(b for b in app.button if b.label=='Run a fresh search').click().run();self.assertFalse(app.exception)
            self.assertEqual(app.session_state['studio_visual_group'],'best')
            self.assertEqual(len([b for b in app.button if b.label=='Review moment']),3)

    def test_changing_search_modes_does_not_reuse_an_invalid_result_view(self):
        with tempfile.TemporaryDirectory() as folder:
            script=f'''
from pathlib import Path
from unittest.mock import patch
import streamlit as st
import studio
from feedback import FeedbackStore
from library import VideoEntry,Hit
root=Path({folder!r})
entry=VideoEntry('fixture','sample.mp4','unused',5.)
hit=Hit('fixture','sample.mp4','soda','soda','unconfirmed',.8,0.,2.)
mode=st.radio('Test mode',['Visual','Sound','Combined'])
for name in ['Visual','Sound','Combined']:
    st.session_state.setdefault('studio_result_'+name,dict(query='soda',nearest=[hit],direct=[hit],related=[],similar=[],candidate_limit=12))
st.session_state.setdefault('studio_assets',{{}})
with patch.object(studio,'DATA',root),patch.object(studio,'FEEDBACK',FeedbackStore(root/'feedback.db')),patch.object(studio,'thumbnail',return_value=None),patch.object(studio,'review_view'),patch.object(studio,'show_video',return_value=True):
    studio.result_grid(mode,[entry])
'''
            app=AppTest.from_string(script).run();self.assertFalse(app.exception)
            for mode in ['Sound','Combined','Visual']:
                next(r for r in app.radio if r.label=='Test mode').set_value(mode).run()
                self.assertFalse(app.exception)
                self.assertEqual(app.session_state['studio_visual_group'],'best' if mode=='Visual' else 'nearest')
