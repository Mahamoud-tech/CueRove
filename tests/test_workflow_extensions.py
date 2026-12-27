from pathlib import Path
from dataclasses import replace
import hashlib,io,json,tempfile,unittest,zipfile
import cv2,numpy as np
from library import Hit
from library_store import LibraryStore
from moment_bundle import export_moment_bundle,validate_moments


def recording(path,colour=60):
    writer=cv2.VideoWriter(str(path),cv2.VideoWriter_fourcc(*'MJPG'),10,(64,48))
    for i in range(20):writer.write(np.full((48,64,3),colour+i,np.uint8))
    writer.release()
    return path.read_bytes()


class WorkflowExtensionsTests(unittest.TestCase):
    def test_clip_bundle_form_keeps_selections_and_invalidates_edited_notes(self):
        from streamlit.testing.v1 import AppTest
        with tempfile.TemporaryDirectory() as folder:
            script=f'''
from pathlib import Path
from unittest.mock import patch
from dataclasses import replace
import studio
from library import Hit
from library_store import LibraryStore
root=Path({folder!r});store=LibraryStore(root/'library.db')
first=Hit('a'*64,'source.mp4','query','query','unconfirmed',.1,0.,1.)
if not studio.st.session_state.get('fixtures'):
    store.bookmark(first,'Original note');store.bookmark(replace(first,start=1.,end=2.),'Second note')
    studio.st.session_state['fixtures']=True
studio.st.session_state.setdefault('studio_assets',{{}})
with patch.object(studio,'DATA',root),patch.object(studio,'export_moment_bundle',return_value=b'zip fixture'):
    studio.bookmark_bundle_view(store.bookmarks(),store)
'''
            app=AppTest.from_string(script,default_timeout=15).run();self.assertFalse(app.exception)
            for checkbox in app.checkbox:checkbox.check()
            next(b for b in app.button if b.label=='Prepare selected clips').click().run()
            self.assertFalse(app.exception);self.assertEqual(len(app.session_state['bookmark-bundle-download']['selected']),2)
            app.run();self.assertEqual(app.session_state['bookmark-bundle-download']['content'],b'zip fixture')
            store=LibraryStore(Path(folder)/'library.db');row=store.bookmarks()[0]
            with store.connect() as db:db.execute('UPDATE bookmarks SET note=? WHERE id=?',('Changed note',row['id']))
            app.run();self.assertFalse(app.exception)
            with self.assertRaises(KeyError):app.session_state['bookmark-bundle-download']

    def test_unavailable_folder_reference_cannot_keep_old_search_results(self):
        from streamlit.testing.v1 import AppTest
        with tempfile.TemporaryDirectory() as folder:
            script=f'''
from pathlib import Path
from unittest.mock import patch
import studio
from library import VideoEntry
from library_store import LibraryStore
from test_workflow_extensions import recording
root=Path({folder!r});recording(root/'source.avi');store=LibraryStore(root/'library.db');store.import_folder(root)
row=store.sources()[0];store.mark(row['id'],None,'Original changed')
studio.st.session_state.setdefault('studio_assets',{{row['id']:studio.Asset(row['id'],'source.avi',None,VideoEntry(row['id'],'source.avi','old',2.),source_path=row['path'])}})
studio.st.session_state['studio_result_Visual']={{'query':'old result'}}
with patch.object(studio,'DATA',root),patch.object(studio,'persistent_library',return_value=store):studio.folder_library_view()
studio.st.write('valid_sources',len(studio.indexed_entries()))
'''
            app=AppTest.from_string(script,default_timeout=15).run();self.assertFalse(app.exception)
            self.assertTrue(all(asset.entry is None for asset in app.session_state['studio_assets'].values()))
            with self.assertRaises(KeyError):app.session_state['studio_result_Visual']

    def test_refresh_remembers_folder_preserves_ready_cache_and_discovers_new_file(self):
        with tempfile.TemporaryDirectory() as folder:
            root=Path(folder);recording(root/'first.avi');store=LibraryStore(root/'data/library.db')
            store.import_folder(root,'Tests');row=store.sources()[0];store.mark(row['id'],'prepared')
            recording(root/'second.avi',100)
            result=store.refresh_folder(store.folders()[0]['id'])
            self.assertEqual((result['added'],result['unchanged']),(1,1))
            original=next(r for r in store.sources() if r['id']==row['id'])
            self.assertEqual((original['cache_key'],original['status']),('prepared','ready'))
            self.assertEqual(len(LibraryStore(store.path).folders()),1)

    def test_refresh_marks_changed_and_missing_originals_unavailable(self):
        with tempfile.TemporaryDirectory() as folder:
            root=Path(folder);path=root/'source.avi';recording(path);store=LibraryStore(root/'data/library.db');store.import_folder(root)
            old=store.sources()[0];store.mark(old['id'],'prepared');recording(path,100)
            store.refresh_folder(store.folders()[0]['id'])
            rows=store.sources();self.assertEqual(len(rows),2)
            self.assertEqual(next(r for r in rows if r['id']==old['id'])['status'],'error')
            new=next(r for r in rows if r['id']!=old['id']);self.assertEqual(new['status'],'pending')
            self.assertNotEqual(new['id'],old['id'])
            path.unlink();store.refresh_folder(store.folders()[0]['id'])
            self.assertTrue(all(r['status']=='error' for r in store.sources()))

    def test_bundle_contains_playable_source_bound_clips_and_no_local_paths(self):
        with tempfile.TemporaryDirectory() as folder:
            root=Path(folder);raw=recording(root/'original.avi');identity=hashlib.sha256(raw).hexdigest()
            hit=Hit(identity,'../original.avi','moving','moving','unconfirmed',.2,.2,.8)
            content=export_moment_bundle([(hit,'check this'),(replace(hit,start=1.,end=1.5),'second')],lambda _: (raw,'.avi'),root/'exports')
            with zipfile.ZipFile(io.BytesIO(content)) as archive:
                self.assertEqual(len(archive.namelist()),3)
                for name in archive.namelist():self.assertNotIn('/',name)
                manifest=json.loads(archive.read('moments.json'))
                self.assertEqual(len(manifest['clips']),2);self.assertFalse(manifest['clips'][0]['human_verified'])
                self.assertNotIn(str(root),archive.read('moments.json').decode())
                clip=root/'download.mp4';clip.write_bytes(archive.read(manifest['clips'][0]['file']))
                cap=cv2.VideoCapture(str(clip))
                try:
                    self.assertTrue(cap.read()[0]);self.assertAlmostEqual(cap.get(cv2.CAP_PROP_FRAME_COUNT)/cap.get(cv2.CAP_PROP_FPS),.6,delta=.2)
                finally:cap.release()
            with self.assertRaisesRegex(ValueError,'does not match'):
                export_moment_bundle([(hit,'')],lambda _: (raw+b'wrong','.avi'),root/'exports')
            self.assertEqual((root/'original.avi').read_bytes(),raw)

    def test_bundle_bounds_are_checked_before_reading_originals(self):
        hit=Hit('a'*64,'source.mp4','query','query','unconfirmed',.1,0.,121.)
        with self.assertRaisesRegex(ValueError,'two minutes'):validate_moments([(hit,'')])
        with self.assertRaisesRegex(ValueError,'one to ten'):validate_moments([])
        with self.assertRaisesRegex(ValueError,'invalid time'):validate_moments([(replace(hit,end=float('nan')),'')])

    def test_bookmark_controls_render_without_preparing_models(self):
        from streamlit.testing.v1 import AppTest
        with tempfile.TemporaryDirectory() as folder:
            script=f'''
from pathlib import Path
from unittest.mock import patch
import studio
from library import Hit
from library_store import LibraryStore
root=Path({folder!r});store=LibraryStore(root/'library.db')
store.bookmark(Hit('a'*64,'source.mp4','query','query','unconfirmed',.1,0.,1.),'A note') if not store.bookmarks() else None
studio.st.session_state.setdefault('studio_assets',{{}})
with patch.object(studio,'DATA',root),patch.object(studio,'persistent_library',return_value=store):studio.folder_library_view()
'''
            app=AppTest.from_string(script,default_timeout=15).run();self.assertFalse(app.exception)
            self.assertTrue(any(t.label=='Moment note' and t.value=='A note' for t in app.text_area))
            self.assertTrue(any(b.label=='Remove bookmark' for b in app.button))
