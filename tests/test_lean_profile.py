import unittest
from unittest.mock import patch
from search_engine import SearchModel
from speech import ACTIVE_PROFILES,transcribe
from verification import VisualVerifier
import studio


class LeanProfileTests(unittest.TestCase):
    def test_retired_retriever_cannot_download_again(self):
        with patch('qwen_backend.QwenEmbeddings') as backend:
            with self.assertRaisesRegex(ValueError,'retired'):SearchModel('cpu',engine='qwen')
            backend.assert_not_called()

    def test_checker_is_disabled_before_model_loading(self):
        with self.assertRaisesRegex(RuntimeError,'retired'):studio.load_verifier('cpu')
        with patch.dict('os.environ',{'CUESEEK_ENABLE_LEGACY_CHECKER':''}):
            with self.assertRaisesRegex(RuntimeError,'retired'):VisualVerifier('cpu')

    def test_duplicate_speech_profile_cannot_launch_a_download(self):
        self.assertEqual(ACTIVE_PROFILES,('Quality · large-v3',))
        with patch('speech.subprocess.run') as worker:
            with self.assertRaisesRegex(ValueError,'retired'):
                transcribe(b'fixture','.mp4','unused',5.,'unused','Fast · turbo')
            worker.assert_not_called()
