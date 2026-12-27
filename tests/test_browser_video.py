"""Browser previews must stay on the original source clock."""
import hashlib
from pathlib import Path
import subprocess
import tempfile
import unittest
from unittest.mock import patch
import cv2
import imageio_ffmpeg
import numpy as np
from media_tools import browser_video, export_clip
from video_decode import decode_frame_at, decode_timestamps


def offset_source(root):
    source=Path(root)/'offset.avi'
    frames=np.zeros((20,48,64,3),dtype=np.uint8)
    for i in range(20):frames[i,:,:]=(i*10,40,20)
    command=[imageio_ffmpeg.get_ffmpeg_exe(),'-y','-loglevel','error','-f','rawvideo',
        '-pixel_format','rgb24','-video_size','64x48','-framerate','10','-i','pipe:0',
        '-an','-vf','setpts=PTS+0.2/TB','-fps_mode','passthrough','-c:v','mpeg4','-bf','2',str(source)]
    subprocess.run(command,input=frames.tobytes(),check=True,capture_output=True,timeout=30)
    cap=cv2.VideoCapture(str(source))
    duration=cap.get(cv2.CAP_PROP_FRAME_COUNT)/cap.get(cv2.CAP_PROP_FPS)
    cap.release()
    raw=source.read_bytes()
    return source,raw,hashlib.sha256(raw).hexdigest(),duration


class BrowserVideoTests(unittest.TestCase):
    def test_avi_cut_starts_at_the_requested_source_time(self):
        with tempfile.TemporaryDirectory() as folder:
            _,raw,identity,_=offset_source(folder)
            clip=export_clip(raw,'.avi',identity,1.,1.8,Path(folder)/'clips')
            first=decode_frame_at(clip,0.)
            self.assertAlmostEqual(float(first[:,:,0].mean()),80,delta=6)

    def test_preview_preserves_source_clock_and_original_file(self):
        with tempfile.TemporaryDirectory() as folder:
            source,raw,identity,duration=offset_source(folder)
            preview=browser_video(raw,'.avi',identity,duration,Path(folder)/'playback')
            # Red increases 10/frame. The source starts 0.2s late: at 1.0s
            # its real frame has red about 80, not the 100 of a shifted preview.
            for time,red in [(1.,80),(1.8,160)]:
                original=decode_frame_at(source,time)
                shown=decode_frame_at(preview,time)
                self.assertAlmostEqual(float(original[:,:,0].mean()),red,delta=6)
                self.assertLess(float(np.abs(original.astype(float)-shown.astype(float)).mean()),6)
            self.assertEqual(hashlib.sha256(source.read_bytes()).hexdigest(),identity)

    def test_preview_reuses_cache_and_rejects_mismatched_source(self):
        with tempfile.TemporaryDirectory() as folder:
            _,raw,identity,duration=offset_source(folder)
            root=Path(folder)/'playback'
            preview=browser_video(raw,'.avi',identity,duration,root)
            modified=preview.stat().st_mtime_ns
            self.assertEqual(browser_video(raw,'.avi',identity,duration,root),preview)
            self.assertEqual(preview.stat().st_mtime_ns,modified)
            with self.assertRaises(ValueError):browser_video(raw,'.avi','wrong',duration,root)

    def test_mp4_sources_keep_direct_playback(self):
        with tempfile.TemporaryDirectory() as folder:
            _,original,identity,duration=offset_source(folder)
            valid=export_clip(original,'.avi',identity,0,duration,Path(folder)/'clips');raw=valid.read_bytes();identity=hashlib.sha256(raw).hexdigest()
            with patch('media_tools.export_clip',side_effect=AssertionError('Unexpected conversion')):
                self.assertIs(browser_video(raw,'.MP4',identity,duration,'unused'),raw)

    def test_unsupported_mp4_codec_gets_browser_playback_without_changing_source(self):
        with tempfile.TemporaryDirectory() as folder:
            path=Path(folder)/'source.mp4';writer=cv2.VideoWriter(str(path),cv2.VideoWriter_fourcc(*'mp4v'),10,(64,48))
            for i in range(20):writer.write(np.full((48,64,3),i*10,np.uint8))
            writer.release();raw=path.read_bytes();identity=hashlib.sha256(raw).hexdigest()
            preview=browser_video(path,'.mp4',identity,2,Path(folder)/'playback')
            self.assertNotEqual(preview,path);self.assertEqual(hashlib.sha256(path.read_bytes()).hexdigest(),identity)
            result=subprocess.run([imageio_ffmpeg.get_ffmpeg_exe(),'-i',str(preview)],capture_output=True)
            self.assertIn(b'Video: h264',result.stderr)

    def test_long_selector_is_parsed_and_missing_timestamps_are_not_padded(self):
        with tempfile.TemporaryDirectory() as folder:
            source,_,_,_=offset_source(folder)
            with self.assertRaisesRegex(ValueError,'requested source timestamp'):
                decode_timestamps(source,[i/8 for i in range(4800)])
