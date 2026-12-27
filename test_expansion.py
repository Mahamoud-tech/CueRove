from pathlib import Path
from types import SimpleNamespace
import json,tempfile,unittest,urllib.request,urllib.error
from unittest.mock import Mock,patch
import cv2,numpy as np
from library import Hit
from library_store import LibraryStore,PreparationQueue
from meaning_search import transcript_windows,combine_rankings
from people_groups import cluster_faces
from scene_browser import find_scenes
from local_api import LocalAPI
from sound_search import prepare_sound,index_path
from search_engine import VideoCache


def recording(folder):
    path=Path(folder)/'source.avi';writer=cv2.VideoWriter(str(path),cv2.VideoWriter_fourcc(*'MJPG'),10,(64,48))
    for i in range(20):writer.write(np.full((48,64,3),i*10,dtype=np.uint8))
    writer.release();return path


class ExpansionTests(unittest.TestCase):
    def test_sound_and_combined_results_keep_the_player_when_tabs_change(self):
        from streamlit.testing.v1 import AppTest
        for mode in ['Sound','Combined']:
            with self.subTest(mode=mode),tempfile.TemporaryDirectory() as folder:
                script=f'''
from pathlib import Path
from unittest.mock import patch
import studio
from library import VideoEntry,Hit
from library_store import LibraryStore
from feedback import FeedbackStore
root=Path({folder!r})
studio.st.session_state.setdefault('studio_assets',{{'fixture':studio.Asset('fixture','source.mp4',b'fixture',VideoEntry('fixture','source.mp4','unused',5.))}})
studio.st.session_state.setdefault('studio_page','Find')
studio.st.session_state.setdefault('studio_mode_saved',{mode!r})
studio.st.session_state.setdefault('studio_scope_signature',('fixture',))
if not studio.st.session_state.get('initialized'):
    studio.st.session_state['initialized']=True
    hit=Hit('fixture','source.mp4','dog','dog','sound',.2,0.,2.)
    studio.set_result({mode!r},dict(query='dog',canonical='dog',direct=[hit],nearest=[hit],related=[],similar=[],checked=False,checks=[],candidate_limit=12),'nearest')
with patch.object(studio,'DATA',root),patch.object(studio,'FEEDBACK',FeedbackStore(root/'feedback.db')),patch.object(studio,'persistent_library',return_value=LibraryStore(root/'library.db')),patch.object(studio,'scene_ranges',return_value=[(0.,2.)]):
    studio.main()
'''
                app=AppTest.from_string(script,default_timeout=15).run()
                self.assertFalse(app.exception)
                app.session_state['studio-inspector-fixture']='Scenes';app.run()
                self.assertFalse(app.exception)
                self.assertEqual(app.session_state['studio_visual_group'],'nearest')
                self.assertTrue(any('Approximate visual scene breaks' in c.value for c in app.caption))

    def test_saved_query_restores_the_target_form_and_matching_mode(self):
        from streamlit.testing.v1 import AppTest
        with tempfile.TemporaryDirectory() as folder:
            script=f'''
from pathlib import Path
from unittest.mock import patch
import studio
from library import VideoEntry
from library_store import LibraryStore
from feedback import FeedbackStore
root=Path({folder!r})
store=LibraryStore(root/'library.sqlite3')
store.save_query('a tiny step and a giant leap','Speech:Meaning (English)')
studio.st.session_state.setdefault('studio_assets',{{'fixture':studio.Asset('fixture','source.mp4',b'fixture',VideoEntry('fixture','source.mp4','unused',5.))}})
studio.st.session_state.setdefault('studio_page','Find')
with patch.object(studio,'DATA',root),patch.object(studio,'FEEDBACK',FeedbackStore(root/'feedback.db')),patch.object(studio,'persistent_library',return_value=store):
    studio.main()
'''
            app=AppTest.from_string(script,default_timeout=15).run()
            self.assertFalse(app.exception)
            next(b for b in app.button if b.label=='a tiny step and a giant leap').click().run()
            self.assertFalse(app.exception)
            self.assertEqual(next(t for t in app.text_input if t.label=='Words or phrase').value,'a tiny step and a giant leap')
            self.assertEqual(app.session_state['studio_speech_match'],'Meaning (English)')
    def test_storage_limit_rejects_a_new_cache_without_losing_the_source(self):
        with tempfile.TemporaryDirectory() as folder:
            path=recording(folder);raw=path.read_bytes();cache=VideoCache(Path(folder)/'samples')
            (Path(folder)/'storage-limit.json').write_text('{"prepared_gb":0.000000001}')
            with self.assertRaisesRegex(ValueError,'cache limit'):cache.prepare(raw,'.avi',2)
            self.assertEqual(list(cache.root.glob('*.npz')),[])
            self.assertEqual(path.read_bytes(),raw)

    def test_low_disk_space_stops_preparation_before_sampling(self):
        with tempfile.TemporaryDirectory() as folder:
            path=recording(folder);cache=VideoCache(Path(folder)/'samples')
            with patch('search_engine.shutil.disk_usage',return_value=SimpleNamespace(free=1)),patch('search_engine.sample_video') as sampler:
                with self.assertRaisesRegex(ValueError,'Free disk space'):cache.prepare(path.read_bytes(),'.avi',2)
                sampler.assert_not_called()

    def test_catalog_references_original_and_rejects_changed_content(self):
        with tempfile.TemporaryDirectory() as folder:
            path=recording(folder);store=LibraryStore(Path(folder)/'data/library.db')
            self.assertEqual(store.import_folder(folder,'Tests')['added'],1)
            row=store.sources()[0];self.assertEqual(store.read_source(row['id']),path.read_bytes())
            self.assertEqual(row['collection'],'Tests')
            self.assertFalse(any(p.suffix=='.avi' for p in (Path(folder)/'data').rglob('*')))
            path.write_bytes(path.read_bytes()+b'changed')
            with self.assertRaisesRegex(ValueError,'changed'):store.read_source(row['id'])

    def test_background_preparation_and_saved_queries_survive_new_store(self):
        with tempfile.TemporaryDirectory() as folder:
            recording(folder);root=Path(folder)/'data';store=LibraryStore(root/'library.db');store.import_folder(folder)
            source=store.sources()[0];queue=PreparationQueue(store,root)
            job=queue.start([source['id']]);queue.futures[job].result(timeout=20)
            self.assertEqual(queue.jobs()[0]['status'],'completed')
            row=LibraryStore(root/'library.db').sources()[0]
            self.assertEqual(row['status'],'ready');self.assertTrue((root/'samples'/(row['cache_key']+'.npz')).exists())
            store.save_query('someone running','Visual');store.save_query('someone running','Visual')
            self.assertEqual(len(LibraryStore(root/'library.db').queries()),1)
            hit=Hit(source['id'],'source.avi','running','running','unconfirmed',.1,0.,1.)
            store.bookmark(hit);self.assertEqual(len(LibraryStore(root/'library.db').bookmarks()),1)
            store.remove_bookmark(hit.identity);self.assertEqual(store.bookmarks(),[])
            queue.executor.shutdown(wait=True)

    def test_meaning_windows_preserve_pauses_and_source_time(self):
        rows=transcript_windows({'segments':[dict(start=1.,end=2.,text='hello'),dict(start=20.,end=21.,text='goodbye')]})
        self.assertEqual(rows,[(1.,2.,'hello'),(20.,21.,'goodbye')])

    def test_combined_fusion_uses_ranks_and_only_overlapping_evidence(self):
        visual=[Hit('a','a.mp4','query','visual','unconfirmed',9999.,1.,3.)]
        speech=[Hit('a','a.mp4','query','spoken text','semantic_speech',.1,2.,4.),Hit('b','b.mp4','query','other','semantic_speech',.9,1.,3.)]
        result=combine_rankings(visual,speech,'query')
        self.assertEqual(result[0].kind,'combined');self.assertEqual((result[0].start,result[0].end),(2.,3.))
        self.assertLess(result[0].score,.1);self.assertEqual(result[1].source_id,'b')

    def test_face_grouping_rejects_transitive_chains_and_simultaneous_faces(self):
        def row(v,source='a',start=0.):return dict(vector=np.array(v),source_id=source,start=start,end=start+1)
        groups=cluster_faces([row([1.,0.]),row([.7,.714],'b'),row([0.,1.],'c')])
        self.assertEqual(sorted(map(len,groups)),[1,2])
        self.assertEqual(len(cluster_faces([row([1.,0.]),row([1.,0.])])),2)

    def test_scene_changes_are_bounded_browsing_intervals(self):
        frames=np.zeros((2,16,32,32,3),np.uint8);frames[0,:,:,:,0]=255;frames[1,:,:,:,2]=255
        scenes=find_scenes(frames,np.array([[0.,2.],[2.,4.]]),4.)
        self.assertEqual(len(scenes),2);self.assertEqual(scenes[0][0],0.);self.assertEqual(scenes[-1][1],4.)
        self.assertAlmostEqual(scenes[0][1],2.,delta=.3)

    def test_silent_source_does_not_encode_invented_sound(self):
        with tempfile.TemporaryDirectory() as folder:
            import hashlib
            path=recording(folder);raw=path.read_bytes();identity=hashlib.sha256(raw).hexdigest();encoder=Mock()
            with self.assertRaisesRegex(ValueError,'audio track'):prepare_sound(raw,'.avi',identity,2.,Path(folder)/'sound',encoder)
            encoder.encode.assert_not_called()
        with self.assertRaises(ValueError):index_path('unused','../escape')

    def test_local_api_requires_token_and_blocks_foreign_origins(self):
        with tempfile.TemporaryDirectory() as folder:
            calls=Mock(return_value={'matches':[]});store=SimpleNamespace(sources=lambda:[],bookmarks=lambda:[])
            api=LocalAPI(folder,store,SimpleNamespace(jobs=lambda:[]),calls,port=0)
            base=f'http://127.0.0.1:{api.port}'
            try:
                with urllib.request.urlopen(base+'/health') as result:self.assertEqual(json.load(result)['app'],'CueRove')
                with self.assertRaises(urllib.error.HTTPError) as error:urllib.request.urlopen(base+'/library')
                self.assertEqual(error.exception.code,401)
                request=urllib.request.Request(base+'/search',data=b'{"query":"hello"}',headers={'Authorization':'Bearer '+api.token,'Origin':'https://unrelated.example','Content-Type':'application/json'})
                with self.assertRaises(urllib.error.HTTPError) as error:urllib.request.urlopen(request)
                self.assertEqual(error.exception.code,403);calls.assert_not_called()
                request=urllib.request.Request(base+'/search',data=b'{"query":"hello"}',headers={'Authorization':'Bearer '+api.token,'Content-Type':'application/json'})
                with urllib.request.urlopen(request) as result:self.assertEqual(json.load(result)['matches'],[])
                calls.assert_called_once()
            finally:api.stop()
