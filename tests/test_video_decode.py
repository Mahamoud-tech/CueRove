"""Decode actual source frames when a container's frame-number seek fails."""
from pathlib import Path
import subprocess
import tempfile
from types import SimpleNamespace
import unittest
from unittest.mock import patch
import cv2
import numpy as np
from search_engine import decode_frame_at, sample_video


class VideoDecodeTests(unittest.TestCase):
    def test_timestamp_fallback_recovers_the_real_tail_frame(self):
        with tempfile.TemporaryDirectory() as folder:
            path=Path(folder)/'source.avi'
            writer=cv2.VideoWriter(str(path),cv2.VideoWriter_fourcc(*'MJPG'),10,(64,48))
            self.assertTrue(writer.isOpened())
            for i in range(20):
                frame=np.zeros((48,64,3),dtype=np.uint8)
                frame[:]=(20,40,i*10)
                writer.write(frame)
            writer.release()
            # Use a non-AVI suffix so the normal frame-number path is attempted
            # before the simulated failure invokes timestamp recovery.
            renamed=path.with_suffix('.mkv')
            path.rename(renamed)
            path=renamed
            original=cv2.VideoCapture
            class FrameSeekFailure:
                def __init__(self,*args):self.cap=original(*args)
                def __getattr__(self,name):return getattr(self.cap,name)
                def read(self):
                    if self.cap.get(cv2.CAP_PROP_POS_FRAMES)>=19:return False,None
                    return self.cap.read()
                def grab(self):return self.cap.grab()
            with patch('search_engine.cv2.VideoCapture',FrameSeekFailure):
                frames,ranges=sample_video(path,length=2)
            self.assertEqual(frames.shape,(1,16,288,288,3))
            np.testing.assert_array_equal(ranges,[[0.,2.]])
            # Inspect the source picture, excluding the new letterbox padding.
            self.assertGreater(float(frames[0,-1,70:210,:,0].mean()),180)
            self.assertAlmostEqual(float(frames[0,-1,70:210,:,1].mean()),40,delta=6)
            self.assertAlmostEqual(float(frames[0,-1,70:210,:,2].mean()),20,delta=6)

    def test_empty_decoder_output_is_not_replaced_with_an_invented_frame(self):
        with patch('video_decode.subprocess.run',return_value=SimpleNamespace(returncode=0,stdout=b'')):
            with self.assertRaisesRegex(ValueError,'Video decoding failed'):
                decode_frame_at('unreadable.avi',1.)

    def test_decoder_timeout_is_bounded_and_reported(self):
        with patch('video_decode.subprocess.run',side_effect=subprocess.TimeoutExpired('decoder',30)):
            with self.assertRaisesRegex(ValueError,'Could not decode'):
                decode_frame_at('slow.avi',1.)

    def test_overstated_frame_count_recovers_real_endpoint_and_chunk_cache(self):
        import hashlib
        from search_engine import VideoCache
        with tempfile.TemporaryDirectory() as folder:
            root=Path(folder);path=root/'source.mkv'
            avi=root/'source.avi'
            writer=cv2.VideoWriter(str(avi),cv2.VideoWriter_fourcc(*'MJPG'),10,(64,48))
            for i in range(30):writer.write(np.full((48,64,3),i*5,np.uint8))
            writer.release();avi.rename(path)
            original=cv2.VideoCapture
            class Overstated:
                def __init__(self,*args):self.cap=original(*args)
                def __getattr__(self,name):return getattr(self.cap,name)
                def get(self,key):return self.cap.get(key)+(2 if key==cv2.CAP_PROP_FRAME_COUNT else 0)
            cache=VideoCache(root/'samples')
            with patch('search_engine.cv2.VideoCapture',Overstated):
                key,(frames,ranges)=cache.prepare_path(path,hashlib.sha256(path.read_bytes()).hexdigest())
                self.assertEqual(frames.shape[0],len(ranges))
                self.assertAlmostEqual(ranges[-1,1],3.,places=3)
                # A resumed load must retain the measured schedule.
                again,(_,loaded)=cache.prepare_path(path,hashlib.sha256(path.read_bytes()).hexdigest())
                self.assertEqual(key,again);np.testing.assert_array_equal(ranges,loaded)

                avi2=root/'timestamp-first.avi';avi2.write_bytes(path.read_bytes())
                key2,(_,ranges2)=VideoCache(root/'avi-samples').prepare_path(avi2,hashlib.sha256(avi2.read_bytes()).hexdigest())
                self.assertAlmostEqual(ranges2[-1,1],3.,places=3)

    def test_shared_reader_handles_a_time_inside_last_frame(self):
        from video_decode import decode_timestamps
        with tempfile.TemporaryDirectory() as folder:
            path=Path(folder)/'source.avi'
            writer=cv2.VideoWriter(str(path),cv2.VideoWriter_fourcc(*'MJPG'),10,(64,48))
            for i in range(20):writer.write(np.full((48,64,3),i*10,np.uint8))
            writer.release()
            frames=decode_timestamps(path,[0.,1.,1.99],framing='fit',edge=224)
            self.assertEqual(frames.shape,(3,224,224,3))
            self.assertGreater(frames[-1,60:160].mean(),180)
            with self.assertRaises(ValueError):decode_timestamps(path,[4.],framing='fit',edge=224)
