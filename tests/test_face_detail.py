"""Face detail is source-bound, temporally bounded, and unavailable for qualified queries."""
from pathlib import Path
from types import SimpleNamespace
import hashlib
import tempfile
import unittest
from unittest.mock import Mock,patch
import numpy as np
import cv2
import face_detail
from face_detail import FaceView,source_details,track_faces,ensure_face_model
from query_language import plan_query,facial_detail_query
from verification import choose_checker_profile,VisualVerifier
from library import VideoEntry,check_source_interval
from search_engine import Match
from video_decode import decode_timestamps


class FaceDetailTests(unittest.TestCase):
    def test_crying_case_and_grammar_are_normalized_without_dropping_qualifiers(self):
        for text in ['CRYING','crying','someone crying','a person crying']:
            self.assertEqual(plan_query(text).canonical,'a person crying')
            self.assertEqual(choose_checker_profile([plan_query(text).canonical]),'face')
        for text in ['not crying','crying while holding a phone','a woman crying','crying on the left']:
            self.assertFalse(facial_detail_query(text))
            self.assertEqual(plan_query(text).canonical,text)
            self.assertEqual(choose_checker_profile(text),'quality')

    def test_face_tracks_only_include_observed_frames_and_their_source_times(self):
        frames=np.stack([np.full((128,128,3),i*30,dtype=np.uint8) for i in range(4)])
        boxes=[[],[(35,30,75,75)],[(36,30,76,75)],[(37,30,77,75)]]
        result=track_faces(frames,[10.,10.25,10.5,10.75],boxes,.25)
        self.assertEqual(len(result),1)
        self.assertEqual(result[0].frames.shape,(3,384,384,3))
        self.assertEqual((result[0].start,result[0].end),(10.25,11.))
        self.assertGreater(result[0].frames[0,192,192,0],20)

    def test_tracks_do_not_bridge_gaps_or_invent_temporal_evidence_from_repeats(self):
        frames=np.zeros((4,128,128,3),dtype=np.uint8);box=(35,30,75,75)
        self.assertEqual(track_faces(frames,[0.,.25,.5,.75],[[box],[],[box],[box]],.25),[])
        self.assertEqual(track_faces(frames,[0.,0.,0.,0.],[[box]]*4,.25),[])

    def test_detail_decision_keeps_face_bounds_and_does_not_fall_back_after_a_face_rejection(self):
        standard=np.zeros((8,32,32,3),dtype=np.uint8);detail=FaceView(np.zeros((3,32,32,3),dtype=np.uint8),12.2,12.8,(1,2,20,25))
        checker=SimpleNamespace()
        class Checker:
            def check_with_evidence(self,frames,query):
                return dict(accepted=True,answer='Yes.',frame_span=(0,len(frames)-1))
        checker=Checker();entry=VideoEntry('source','one.mp4','cache',20.)
        keep,_,bounded,_,meta=check_source_interval(checker,standard,'a person crying',Match(1.,12.,14.,0),entry,lambda *args:[detail])
        self.assertTrue(keep)
        self.assertEqual((bounded.start,bounded.end),(12.2,12.8))
        self.assertEqual(meta['view'],'face detail')
        class RejectDetail:
            def check_with_evidence(self,frames,query):
                keep=len(frames)==8
                return dict(accepted=keep,answer='Yes.' if keep else 'No.',frame_span=(0,len(frames)-1) if keep else None)
        keep,*_=check_source_interval(RejectDetail(),standard,'a person crying',Match(1.,12.,14.,0),entry,lambda *args:[detail])
        self.assertFalse(keep)

    def test_source_bytes_are_checked_and_temporary_recordings_are_removed(self):
        raw=b'source fixture';identity=hashlib.sha256(raw).hexdigest();entry=VideoEntry(identity,'test.mp4','cache',2.)
        assets={identity:SimpleNamespace(raw=raw,name='test.mp4')};paths=[]
        reader=Mock()
        reader.views.side_effect=lambda path,*args:paths.append(Path(path)) or []
        with patch('face_detail.FaceDetailReader',return_value=reader):
            with source_details([entry],assets,['a person crying'],'unused') as provide:
                provide(entry,0.,2.,'a person crying')
                self.assertTrue(paths[0].exists())
            self.assertFalse(paths[0].exists())
            assets[identity].raw=b'wrong source'
            with source_details([entry],assets,['a person crying'],'unused') as provide:
                with self.assertRaisesRegex(ValueError,'does not match'):
                    provide(entry,0.,2.,'a person crying')

    def test_general_queries_do_not_load_the_face_model_or_copy_originals(self):
        with patch('face_detail.FaceDetailReader') as reader:
            with source_details([],{},['crying while holding a phone'],'unused') as provide:
                self.assertIsNone(provide)
            reader.assert_not_called()

    def test_model_download_is_bounded_and_checks_its_exact_artifact(self):
        data=b'onnx';digest=hashlib.sha256(data).hexdigest();response=Mock();response.read.return_value=data
        opened=Mock();opened.__enter__=Mock(return_value=response);opened.__exit__=Mock(return_value=False)
        with tempfile.TemporaryDirectory() as folder,patch.object(face_detail,'MODEL_SIZE',len(data)),patch.object(face_detail,'MODEL_SHA256',digest),patch('face_detail.urllib.request.urlopen',return_value=opened) as download:
            path=ensure_face_model(folder);self.assertEqual(path.read_bytes(),data)
            response.read.assert_called_once_with(len(data)+1)
            self.assertEqual(ensure_face_model(folder),path)
            self.assertEqual(download.call_count,1)

    def test_high_resolution_reads_keep_the_existing_memory_bound(self):
        with self.assertRaisesRegex(ValueError,'memory budget'):
            decode_timestamps('unused.mp4',[0.]*4800,edge=1024)
        with self.assertRaisesRegex(ValueError,'resolution'):
            decode_timestamps('unused.mp4',[0.],edge=2048)

    def test_native_avi_detail_read_keeps_source_color_and_clock(self):
        with tempfile.TemporaryDirectory() as folder:
            path=Path(folder)/'source.avi'
            writer=cv2.VideoWriter(str(path),cv2.VideoWriter_fourcc(*'MJPG'),10,(64,48));self.assertTrue(writer.isOpened())
            for i in range(20):
                frame=np.zeros((48,64,3),dtype=np.uint8);frame[:]=(20,40,i*10);writer.write(frame)
            writer.release()
            frames,times,step=face_detail.source_samples(path,0.,2.)
            self.assertEqual(frames.shape,(8,1024,1024,3))
            self.assertAlmostEqual(times[-1],1.9)
            self.assertAlmostEqual(step,.1)
            self.assertGreater(int(frames[-1,512,512,0]),180)
            self.assertAlmostEqual(int(frames[-1,512,512,2]),20,delta=6)

    def test_face_checker_uses_an_ordered_triplet_from_variable_length_tracks(self):
        checker=VisualVerifier.__new__(VisualVerifier);checker.profile='face'
        checker._check_view=Mock(return_value=(True,'Yes.',.8))
        result=checker.check_with_evidence(np.zeros((5,32,32,3),dtype=np.uint8),'a person crying')
        self.assertTrue(result['accepted'])
        self.assertEqual(checker._check_view.call_args.args[2],(0,2,4))
        self.assertEqual(result['frame_span'],(0,4))
