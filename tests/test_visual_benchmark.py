"""Keep benchmark failures from being reported as recognition evidence."""
import json
import hashlib
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch
from benchmark_visual import binary_summary, run


class BenchmarkTests(unittest.TestCase):
    def test_report_records_each_routed_checker_instead_of_mislabeling_the_model(self):
        import numpy as np
        class Checker:
            def __init__(self,device,profile):
                self.model_id='model-'+profile;self.revision='revision-'+profile
            def check(self,frames,query):return query=='waving','Yes.' if query=='waving' else 'No.'
        with tempfile.TemporaryDirectory() as folder:
            root=Path(folder);raw=b'checksum fixture';(root/'clip.mp4').write_bytes(raw)
            (root/'cases.json').write_text(json.dumps([dict(id='fixture',file='clip.mp4',split='held-out',action='fixture',sha256=hashlib.sha256(raw).hexdigest(),source_frames=[[1,8]],fps=8,queries=[dict(text='waving',expected=True,type='present'),dict(text='not waving',expected=False,type='absent')])]))
            frames=np.zeros((1,8,32,32,3),dtype=np.uint8)
            with patch('benchmark_visual.VisualVerifier',Checker),patch('benchmark_visual.sample_video',return_value=(frames,np.array([[0.,1.]]))):
                result=run(root/'cases.json',root,root/'report.json')
            self.assertEqual(set(result['models']),{'motion','quality'})
            self.assertEqual([r['checker_profile'] for r in result['cases']],['motion','quality'])
            self.assertEqual(result['model'],'automatic-quality')

    def test_checksum_error_stops_before_model_loading_or_results(self):
        with tempfile.TemporaryDirectory() as folder:
            root=Path(folder)
            (root/'clip.avi').write_bytes(b'not the labeled source')
            (root/'cases.json').write_text(json.dumps([dict(id='fixture',file='clip.avi',split='held-out',sha256='0'*64)]))
            with patch('benchmark_visual.VisualVerifier') as model:
                with self.assertRaisesRegex(ValueError,'checksum mismatch'):
                    run(root/'cases.json',root,root/'results.json')
                model.assert_not_called()
            self.assertFalse((root/'results.json').exists())

    def test_false_matches_and_misses_are_distinct(self):
        rows=[dict(expected=True,accepted=True),dict(expected=True,accepted=False),
              dict(expected=False,accepted=True),dict(expected=False,accepted=False),
              dict(expected=False,accepted=False)]
        self.assertEqual(binary_summary(rows),dict(checks=5,true_positive=1,false_negative=1,false_positive=1,true_negative=2))
