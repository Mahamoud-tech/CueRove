from pathlib import Path
from types import SimpleNamespace
import hashlib,tempfile,unittest
from unittest.mock import Mock,patch
import cv2,numpy as np
from video_explore import anchor_description,evidence_range,explain,read_evidence


class ExploreTests(unittest.TestCase):
    def test_temporal_anchor_and_bounded_context(self):
        self.assertEqual(anchor_description('What happens after the taxi arrives?'),('the taxi arrives','after'))
        self.assertEqual(anchor_description('What happens before the door opens?'),('the door opens','before'))
        self.assertEqual(evidence_range(SimpleNamespace(start=42,end=44),50,'after'),(41,50))
        self.assertEqual(evidence_range(SimpleNamespace(start=2,end=4),50,'before'),(0,5))
        with self.assertRaises(ValueError):anchor_description(' ')
        with self.assertRaises(ValueError):evidence_range(SimpleNamespace(start=20,end=25),10)

    def test_source_identity_and_range_checks(self):
        with self.assertRaisesRegex(ValueError,'changed'):read_evidence(b'original','.mp4','wrong',0,2,10)
        identity=hashlib.sha256(b'original').hexdigest()
        for start,end in [(9,8),(-1,1),(0,31),(0,float('nan'))]:
            with self.assertRaises(ValueError):read_evidence(b'original','.mp4',identity,start,end,40)

    def test_blank_excerpt_abstains_and_cache_reuses_source_bound_answer(self):
        raw=b'original';identity=hashlib.sha256(raw).hexdigest();model=Mock()
        with tempfile.TemporaryDirectory() as folder,patch('video_explore.read_evidence',return_value=(np.zeros((8,384,384,3),np.uint8),list(range(8)))):
            answer=explain(raw,'.mp4',identity,0,8,10,'What happens?',model,folder)
            self.assertIn('cannot determine',answer['answer']);self.assertFalse(answer['human_verified']);model.answer.assert_not_called()
            self.assertEqual(explain(raw,'.mp4',identity,0,8,10,'What happens?',model,folder),answer)

    def test_real_decode_preserves_source_order_and_model_output_has_fixed_evidence(self):
        with tempfile.TemporaryDirectory() as folder:
            root=Path(folder);path=root/'fixture.avi';writer=cv2.VideoWriter(str(path),cv2.VideoWriter_fourcc(*'MJPG'),4,(64,48))
            for i in range(32):
                frame=np.zeros((48,64,3),np.uint8);frame[:,:(i+1)*2]=200;writer.write(frame)
            writer.release();raw=path.read_bytes();identity=hashlib.sha256(raw).hexdigest();model=Mock();model.answer.return_value='The bright region expands.'
            result=explain(path,'.avi',identity,2,6,8,'What changes?',model,root/'cache')
            self.assertEqual((result['start'],result['end']),(2,6));self.assertEqual(len(result['sampled_times']),8)
            self.assertEqual(result['sampled_times'],sorted(result['sampled_times']));self.assertEqual(hashlib.sha256(path.read_bytes()).hexdigest(),identity)
            model.answer.assert_called_once()
