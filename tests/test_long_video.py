from pathlib import Path
import hashlib,tempfile,unittest,urllib.request,urllib.error
from unittest.mock import patch
import cv2,numpy as np
from search_engine import VideoCache
from large_video import prepare_path,PreparationCancelled,ChunkedFrames
from media_stream import MediaStream


def fixture(path,duration=52):
    writer=cv2.VideoWriter(str(path),cv2.VideoWriter_fourcc(*'MJPG'),1,(32,24))
    for index in range(duration):writer.write(np.full((24,32,3),index%255,np.uint8))
    writer.release();return hashlib.sha256(path.read_bytes()).hexdigest()


class LongVideoTests(unittest.TestCase):
    def test_embedding_resume_reuses_finished_parts_after_interruption(self):
        from search_engine import SearchModel
        class Frames:
            shape=(50,1,1,1,3)
            cache_identity='resume-fixture'
            def __len__(self):return 50
            def __getitem__(self,key):return np.zeros(self.shape,np.uint8)[key]
        class Backend:
            embedding_version=1
            def __init__(self):self.calls=0;self.interrupt=True
            def video_vectors(self,frames,**kwargs):
                self.calls+=1
                if self.calls==2 and self.interrupt:raise RuntimeError('interrupted')
                return np.tile([1.,0.],(len(frames),1))
        with tempfile.TemporaryDirectory() as folder:
            model=SearchModel.__new__(SearchModel);model.backend=Backend();model.embedding_dim=2;model.revision='fixture';model.vector_root=Path(folder)
            ranges=np.array([(i,i+1) for i in range(50)],float)
            with self.assertRaises(RuntimeError):model._vectors(Frames(),ranges)
            model.backend.interrupt=False
            result=model._vectors(Frames(),ranges)
            self.assertEqual(model.backend.calls,4)
            self.assertEqual(result.shape,(50,2))
            model._vectors(Frames(),ranges)
            self.assertEqual(model.backend.calls,4)

    def test_saved_preparation_can_resume_after_process_restart(self):
        import json,time
        from library_store import LibraryStore,PreparationQueue
        with tempfile.TemporaryDirectory() as folder:
            root=Path(folder);source=root/'source.avi';identity=fixture(source,3);store=LibraryStore(root/'library.db');store.import_folder(root,'test',False)
            with store.connect() as db:
                db.execute('INSERT INTO jobs(id,status,total,done,error,created,items) VALUES(?,?,?,?,?,?,?)',('old','running',1,0,'',time.time(),json.dumps([identity])))
            queue=PreparationQueue(store,root/'data')
            try:
                self.assertEqual(queue.jobs()[0]['status'],'interrupted')
                job=queue.resume('old');queue.futures[job].result(timeout=30)
                self.assertEqual(next(row for row in queue.jobs() if row['id']==job)['status'],'completed')
                self.assertEqual(store.sources()[0]['status'],'ready')
            finally:queue.executor.shutdown(wait=True)

    def test_interrupted_preparation_resumes_without_redecoding_committed_blocks(self):
        with tempfile.TemporaryDirectory() as folder:
            root=Path(folder);source=root/'source.avi';identity=fixture(source);cache=VideoCache(root/'samples');calls=[]
            import search_engine
            original=search_engine.sample_video
            def sample(*args,**kwargs):calls.append(kwargs.get('start'));return original(*args,**kwargs)
            with patch.object(search_engine,'sample_video',side_effect=sample):
                with self.assertRaises(PreparationCancelled):prepare_path(cache,source,identity,2,cancelled=lambda:len(calls)>=1)
                self.assertEqual(len(calls),1)
                key,(frames,ranges)=prepare_path(cache,source,identity,2)
            self.assertIsInstance(frames,ChunkedFrames);self.assertEqual(calls,[0.,24.,48.])
            self.assertEqual(ranges[-1,1],52.);self.assertEqual(frames[-1].shape,(16,288,288,3))
            loaded,clock=cache.load(key);np.testing.assert_array_equal(clock,ranges)
            self.assertEqual(len(loaded),len(ranges))
            self.assertLessEqual(loaded._frames.nbytes if loaded._frames is not None else 0,24*16*288*288*3)

    def test_damaged_block_is_repaired_during_resume(self):
        with tempfile.TemporaryDirectory() as folder:
            root=Path(folder);path=root/'source.avi';identity=fixture(path,26);cache=VideoCache(root/'samples')
            key,_=prepare_path(cache,path,identity,2)
            (cache.root/key/'block-00000.npz').write_bytes(b'damaged')
            key,(frames,_)=prepare_path(cache,path,identity,2)
            self.assertEqual(frames[0].shape,(16,288,288,3))

    def test_range_playback_is_source_bounded_and_detects_changed_original(self):
        with tempfile.TemporaryDirectory() as folder:
            path=Path(folder)/'source.mp4';path.write_bytes(bytes(range(100)));server=MediaStream()
            try:
                url=server.register(path)
                with urllib.request.urlopen(urllib.request.Request(url,headers={'Range':'bytes=10-19'})) as response:
                    self.assertEqual(response.status,206);self.assertEqual(response.read(),bytes(range(10,20)))
                    self.assertEqual(response.headers['Content-Range'],'bytes 10-19/100')
                with urllib.request.urlopen(urllib.request.Request(url,headers={'Range':'bytes=-5'})) as response:self.assertEqual(response.read(),bytes(range(95,100)))
                with self.assertRaises(urllib.error.HTTPError) as error:urllib.request.urlopen(urllib.request.Request(url,headers={'Range':'bytes=100-200'}))
                self.assertEqual(error.exception.code,416)
                path.write_bytes(b'changed')
                with self.assertRaises(urllib.error.HTTPError) as error:urllib.request.urlopen(url)
                self.assertEqual(error.exception.code,409)
            finally:server.close()
