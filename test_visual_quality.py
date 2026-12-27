"""Quality searches upgrade coarse samples without changing source identities or scope."""
from pathlib import Path
from types import SimpleNamespace
import tempfile
import unittest
from unittest.mock import Mock,patch
import numpy as np
import studio
from library import VideoEntry,supported_intervals,search_library,export_library_result
from search_engine import Match
from verification import choose_checker_profile

class QualitySamplingTests(unittest.TestCase):
    def test_model_refresh_runs_once_and_preserves_uploaded_session_data(self):
        state={'studio_assets':{'source':object()},'studio_visual_query_saved':'CRYING'}
        marker={'revision':0};clear=Mock()
        fake=SimpleNamespace(session_state=state,cache_resource=SimpleNamespace(clear=clear))
        before=dict(state)
        with patch.object(studio,'st',fake),patch.object(studio,'_model_generation',return_value=marker),patch('torch.cuda.is_initialized',return_value=False):
            studio.refresh_model_runtime();studio.refresh_model_runtime()
        self.assertEqual(clear.call_count,1)
        self.assertEqual(state,before)
        self.assertEqual(marker['revision'],studio.MODEL_RUNTIME_REVISION)

    def test_specialist_routing_preserves_negation_objects_and_side_qualifiers(self):
        for description in ['waving','a person waving their arms','someone waving a hand']:
            # Indefinite-object qualifiers are deliberately kept on the general checker.
            expected='quality' if 'a hand' in description else 'motion'
            self.assertEqual(choose_checker_profile(description),expected)
        for description in ['not waving','waving their left hand','waving both hands','waving while holding a charger','clapping their hands','raising arms','walking']:
            self.assertEqual(choose_checker_profile(description),'quality')
        self.assertEqual(choose_checker_profile(['waving','holding a charger']),'quality')
        self.assertEqual(choose_checker_profile('waving',preference='fast'),'fast')
    def test_export_distinguishes_raw_yes_from_retained_results(self):
        import json
        class Checker:
            profile='quality'
            def check_with_evidence(self,frames,query):
                return dict(accepted=True,answer='Yes.',frame_span=(0,7),support=.8)
        frames=np.zeros((2,8,32,32,3),dtype=np.uint8)
        ranges=np.array([[0.,2.],[3.,5.]])
        cache=SimpleNamespace(load=lambda key:(frames,ranges))
        model=SimpleNamespace(search=lambda *args:[Match(1.,0.,2.,0),Match(1.,3.,5.,1)])
        result=search_library([VideoEntry('source','one.mp4','cache',5.)],cache,model,Checker(),'moving',allow_fallback=False)
        self.assertEqual(result['direct'],[])
        self.assertTrue(all(c['accepted'] and not c['retained_after_temporal_check'] for c in result['checks']))
        payload=json.loads(export_library_result(result))
        self.assertTrue(all(c['rejection_reason']=='insufficient temporal support' for c in payload['checks']))

    def test_related_view_remains_distinct_after_clicking_the_suggestion(self):
        from streamlit.testing.v1 import AppTest
        with tempfile.TemporaryDirectory() as folder:
            source=f'''
from pathlib import Path
import studio
from library import Hit,VideoEntry
from feedback import FeedbackStore
studio.DATA=Path({folder!r})
studio.FEEDBACK=FeedbackStore(studio.DATA/'feedback.db')
studio.st.session_state.setdefault('studio_page','Find')
studio.st.session_state.setdefault('studio_scope_signature',('source',))
studio.st.session_state.setdefault('studio_assets',{{'source':studio.Asset('source','test.mp4',b'test',VideoEntry('source','test.mp4','unused',50.))}})
studio.st.session_state.setdefault('studio_result_Visual',dict(query='slaps',canonical='slapping',direct=[],related=[Hit('source','test.mp4','slaps','hand touching a face','related',1.,42.,44.)],nearest=[],similar=[],checked=True,phrases=['slapping'],checks=[]))
studio.main()
'''
            app=AppTest.from_string(source).run()
            self.assertFalse(app.exception)
            self.assertEqual(next(r for r in app.radio if r.label=='Results').value,'best')
            next(r for r in app.radio if r.label=='Results').set_value('related').run()
            self.assertFalse(app.exception)
            self.assertEqual(next(r for r in app.radio if r.label=='Results').value,'related')
            self.assertTrue(any('do not confirm the exact action' in c.value for c in app.caption))
            self.assertEqual(app.session_state['studio_hit'].kind,'related')

    def test_temporal_support_preserves_strong_brief_hits_and_rejects_weak_isolated_hits(self):
        checker=SimpleNamespace(profile='quality')
        weak=Match(1.,0.,2.,0,.8)
        strong=Match(1.,5.,7.,5,.95)
        self.assertEqual(supported_intervals([weak,strong],checker,8),[strong])
        neighbor=Match(1.,1.,3.,1,.8)
        self.assertEqual(supported_intervals([weak,neighbor,strong],checker,8),[weak,neighbor,strong])
        touching=Match(1.,2.,4.,2,.8)
        self.assertEqual(supported_intervals([weak,touching],checker,8),[])
        self.assertEqual(supported_intervals([weak],checker,1),[weak])
        self.assertEqual(supported_intervals([weak],SimpleNamespace(profile='fast'),8),[weak])

    def test_weaker_overlap_can_support_a_brief_seed_without_propagating_a_chain(self):
        checker=SimpleNamespace(profile='quality')
        seed=Match(1.,0.,2.,0,.88)
        context=Match(1.,1.,3.,1,.67)
        tail=Match(1.,2.,4.,2,.67)
        self.assertEqual(supported_intervals([seed,context,tail],checker,5),[seed,context])
        self.assertEqual(supported_intervals([context,tail],checker,5),[])
        self.assertEqual(supported_intervals([context],checker,1),[])

    def test_only_selected_coarse_sources_are_upgraded(self):
        first=VideoEntry('first','one.mp4','coarse',6.)
        second=VideoEntry('second','two.mp4','fine',4.)
        untouched=VideoEntry('third','three.mp4','coarse-third',6.)
        assets={e.source_id:SimpleNamespace(entry=e,raw=e.source_id.encode(),name=e.name) for e in [first,second,untouched]}
        fine_frames=np.zeros((3,16,288,288,3),dtype=np.uint8)
        fine_ranges=np.array([[0.,2.],[1.,3.],[2.,4.]])
        cache=Mock()
        cache.load.side_effect=lambda key:(fine_frames[:1],np.array([[0.,6.]])) if key=='coarse' else (fine_frames,fine_ranges)
        cache.prepare.return_value=('prepared-fine',(fine_frames,fine_ranges))
        with tempfile.TemporaryDirectory() as folder,patch.object(studio,'st',SimpleNamespace(session_state={'studio_assets':assets})),patch.object(studio,'CACHE',cache),patch.object(studio,'DATA',Path(folder)),patch.object(studio,'prepare_thumbnails'):
            selected=studio.ensure_visual_samples([first,second])
        self.assertEqual([e.source_id for e in selected],['first','second'])
        self.assertEqual(selected[0].cache_key,'prepared-fine')
        self.assertIs(selected[1],second)
        self.assertIs(assets['third'].entry,untouched)
        cache.prepare.assert_called_once_with(b'first','.mp4',2)
