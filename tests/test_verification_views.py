"""Scene-cut coverage without changing affirmative-answer requirements."""
import unittest
from unittest.mock import Mock, patch
from types import SimpleNamespace
import numpy as np
from verification import VisualVerifier,scene_views


class SceneViewTests(unittest.TestCase):
    def test_quality_checks_all_frames_without_oring_partial_views(self):
        frames=np.zeros((8,32,32,3),dtype=np.uint8)
        frames[:4,:,:,0]=255
        checker=VisualVerifier.__new__(VisualVerifier)
        checker.profile='quality'
        checker._check_view=Mock(return_value=(False,'No.',.4))
        result=checker.check_with_evidence(frames,'a person moving')
        self.assertFalse(result['accepted'])
        self.assertIsNone(result['frame_span'])
        self.assertEqual(checker._check_view.call_count,1)
        self.assertEqual(checker._check_view.call_args.args[2],tuple(range(8)))

    def test_quality_keeps_integer_tokens_and_uses_bfloat16_pixels(self):
        import torch,threading
        checker=VisualVerifier.__new__(VisualVerifier)
        checker.profile='quality'
        checker.device='cpu'
        checker.dtype=torch.bfloat16
        checker.answer_ids=([1],[2])
        checker.lock=threading.Lock()
        checker.processor=Mock(return_value={'input_ids':torch.tensor([[1,2]]),
            'pixel_values':torch.ones((1,8,3,32,32),dtype=torch.float32)})
        checker.processor.batch_decode.return_value=['Yes.']
        checker.model=Mock()
        checker.model.generate.return_value=SimpleNamespace(sequences=torch.tensor([[1,2,1]]),scores=(torch.tensor([[0.,3.,0.,0.]]),))
        accepted,_=checker._check_view(np.zeros((8,32,32,3),dtype=np.uint8),'a person moving',tuple(range(8)))
        self.assertTrue(accepted)
        arguments=checker.model.generate.call_args.kwargs
        self.assertEqual(arguments['input_ids'].dtype,torch.int64)
        self.assertEqual(arguments['pixel_values'].dtype,torch.bfloat16)
        self.assertTrue(arguments['use_cache'])

    def test_weak_yes_is_rejected_and_qualified_yes_never_passes(self):
        import torch,threading
        checker=VisualVerifier.__new__(VisualVerifier)
        checker.profile='quality';checker.device='cpu';checker.dtype=torch.bfloat16
        checker.answer_ids=([1],[2]);checker.lock=threading.Lock()
        checker.processor=Mock(return_value={'input_ids':torch.tensor([[1,2]])})
        checker.processor.batch_decode.return_value=['Yes.']
        checker.model=Mock()
        checker.model.generate.return_value=SimpleNamespace(sequences=torch.tensor([[1,2,1]]),scores=(torch.tensor([[0.,.3,0.,0.]]),))
        frames=np.zeros((8,32,32,3),dtype=np.uint8)
        self.assertFalse(checker.check_with_evidence(frames,'moving')['accepted'])
        checker.model.generate.return_value.scores=(torch.tensor([[0.,4.,0.,0.]]),)
        checker.processor.batch_decode.return_value=['Yes, but unclear']
        self.assertFalse(checker.check_with_evidence(frames,'moving')['accepted'])

    def test_unknown_profile_fails_before_loading_a_checkpoint(self):
        with self.assertRaisesRegex(ValueError,'Quality or Fast'):
            VisualVerifier('cpu',profile='unknown')

    def test_successful_retry_retains_the_checked_shot_span(self):
        frames=np.zeros((8,32,32,3),dtype=np.uint8)
        frames[:5,:,:,0]=255
        frames[5:,:,:,2]=255
        checker=VisualVerifier.__new__(VisualVerifier)
        checker._check_view=Mock(side_effect=[(False,'No.'),(False,'No.'),(True,'Yes.')])
        evidence=checker.check_with_evidence(frames,'a person moving')
        self.assertTrue(evidence['accepted'])
        self.assertEqual(evidence['frame_span'],(5,7))

    def test_invalid_or_unavailable_device_fails_before_loading_weights(self):
        with self.assertRaises(ValueError):
            VisualVerifier('unknown')
        with patch('torch.cuda.is_available',return_value=False):
            with self.assertRaisesRegex(ValueError,'CUDA is unavailable'):
                VisualVerifier('cuda')

    def test_input_batches_follow_the_selected_device(self):
        import torch
        tensor=SimpleNamespace(shape=(1,2),to=Mock())
        tensor.to.return_value=tensor
        checker=VisualVerifier.__new__(VisualVerifier)
        checker.device='cuda'
        checker.processor=Mock(return_value={'input_ids':tensor})
        checker.processor.batch_decode.return_value=['Yes.']
        checker.model=Mock()
        checker.model.generate.return_value=torch.tensor([[1,2,3]])
        import threading
        checker.lock=threading.Lock()
        accepted,_=checker._check_view(np.zeros((8,32,32,3),dtype=np.uint8),'a person moving',(0,3,7))
        self.assertTrue(accepted)
        tensor.to.assert_called_once_with('cuda')
        self.assertIs(checker.model.generate.call_args.kwargs['input_ids'],tensor)

    def test_uniform_video_does_not_add_scene_checks(self):
        frames=np.zeros((8,32,32,3),dtype=np.uint8)
        self.assertEqual(scene_views(frames),[])

    def test_views_do_not_mix_two_strong_color_shots(self):
        frames=np.zeros((8,32,32,3),dtype=np.uint8)
        frames[:5,:,:,0]=255
        frames[5:,:,:,2]=255
        self.assertEqual(scene_views(frames),[(0,2,4),(5,6,7)])

    def test_qualified_rejection_can_retry_only_detected_shots(self):
        frames=np.zeros((8,32,32,3),dtype=np.uint8)
        frames[:1,:,:,0]=255
        frames[1:,:,:,2]=255
        checker=VisualVerifier.__new__(VisualVerifier)
        checker._check_view=Mock(side_effect=[(False,'No.'),(True,'Yes.')])
        accepted,answer=checker.check(frames,'a person moving')
        self.assertTrue(accepted)
        self.assertIn('within-scene',answer)
        self.assertEqual(checker._check_view.call_args_list[1].args[2],(1,4,7))

    def test_uniform_negative_does_not_gain_a_positive(self):
        checker=VisualVerifier.__new__(VisualVerifier)
        checker._check_view=Mock(return_value=(False,'No.'))
        self.assertEqual(checker.check(np.zeros((8,32,32,3),dtype=np.uint8),'an absent action'),(False,'No.'))
        self.assertEqual(checker._check_view.call_count,1)
