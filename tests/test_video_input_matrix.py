"""Real codec/container smoke tests, without models or downloaded media."""
from pathlib import Path
import tempfile,subprocess,unittest,hashlib
from unittest.mock import patch
import numpy as np
import imageio_ffmpeg
from search_engine import sample_video,decoded_duration
from media_tools import browser_video

class VideoInputMatrixTests(unittest.TestCase):
 def make(self,path,*options,source='testsrc2=size=160x96:rate=24:duration=2'):
  subprocess.run([imageio_ffmpeg.get_ffmpeg_exe(),'-v','error','-nostdin','-y','-f','lavfi','-i',source,*options,str(path)],check=True,capture_output=True,timeout=30)
 def test_codec_container_matrix(self):
  cases=[('h264.mp4',['-c:v','libx264']),('h264.mov',['-c:v','libx264']),('mpeg4.avi',['-c:v','mpeg4','-bf','2']),('vp9.mkv',['-c:v','libvpx-vp9','-deadline','realtime']),('hevc.mp4',['-c:v','libx265','-x265-params','log-level=error']),('fractional.mp4',['-c:v','libx264','-r','30000/1001']),('variable.mkv',['-vf',"select='not(mod(n,3))'",'-fps_mode','vfr','-c:v','libx264']),('portrait.mov',['-vf','transpose=1','-c:v','libx264'])]
  with tempfile.TemporaryDirectory() as folder:
   for name,options in cases:
    with self.subTest(name=name):
     path=Path(folder)/name;self.make(path,*options)
     digest=hashlib.sha256(path.read_bytes()).hexdigest()
     frames,ranges=sample_video(path,2)
     self.assertTrue(np.isfinite(ranges).all());self.assertGreater(len(frames),0)
     self.assertEqual(frames.shape[1:],(16,288,288,3))
     playable=browser_video(path,path.suffix,digest,float(ranges[-1,1]),Path(folder)/'playback')
     self.assertTrue(Path(playable).is_file());self.assertEqual(hashlib.sha256(path.read_bytes()).hexdigest(),digest)
 def test_nonvideo_empty_and_truncated_inputs_fail_cleanly(self):
  with tempfile.TemporaryDirectory() as folder:
   root=Path(folder)
   good=root/'good.mp4';self.make(good,'-c:v','libx264')
   for name,data in [('empty.mp4',b''),('fake.mov',b'This is not a video'),('broken.mp4',good.read_bytes()[:64])]:
    with self.subTest(name=name):
     path=root/name;path.write_bytes(data)
     with self.assertRaises(ValueError):sample_video(path,2)
 def test_audio_only_input_is_not_accepted_as_video(self):
  with tempfile.TemporaryDirectory() as folder:
   path=Path(folder)/'audio.mp4';self.make(path,'-c:a','aac',source='anullsrc=r=16000:cl=mono:d=1')
   with self.assertRaises(ValueError):sample_video(path,2)
 def test_recovery_timeout_is_actionable(self):
  with patch('subprocess.run',side_effect=subprocess.TimeoutExpired('decoder',240)):
   with self.assertRaisesRegex(ValueError,'Automatic video recovery'):decoded_duration('source.mp4')
 def test_large_endpoint_loss_is_not_silently_hidden(self):
  from search_engine import _sample_video
  with tempfile.TemporaryDirectory() as folder:
   path=Path(folder)/'source.mp4';self.make(path,'-c:v','libx264')
   with self.assertRaisesRegex(ValueError,'substantially earlier'):
    _sample_video(path,2,None,0.,None,None,True,duration_override=.5)
 def test_bad_upload_does_not_stop_other_videos(self):
  from streamlit.testing.v1 import AppTest
  script="""
from unittest.mock import patch
import numpy as np
import studio
studio.st.session_state['studio_assets']={'bad':studio.Asset('bad','broken.mp4',b'bad'),'good':studio.Asset('good','good.mp4',b'good')}
def prepare(raw,*args,**kwargs):
    if raw==b'bad':raise ValueError('The video stream is damaged. Export a new MP4.')
    return 'valid',(np.zeros((1,16,288,288,3),np.uint8),np.array([[0.,2.]]))
with patch.object(studio.CACHE,'prepare',side_effect=prepare),patch.object(studio,'prepare_thumbnails'):
    studio.index_assets(2)
studio.st.write('Prepared',len(studio.indexed_entries()))
"""
  app=AppTest.from_string(script).run()
  self.assertFalse(app.exception)
  assets=app.session_state['studio_assets']
  self.assertIsNone(assets['bad'].entry);self.assertIn('damaged',assets['bad'].error)
  self.assertIsNotNone(assets['good'].entry);self.assertEqual(app.session_state['studio_scope'],['good'])
if __name__=='__main__':unittest.main()
