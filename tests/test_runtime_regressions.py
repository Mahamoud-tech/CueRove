from io import BytesIO
from types import SimpleNamespace
import unittest
from unittest.mock import patch
import numpy as np
from PIL import Image
from presentation import load_reference_image
from search_engine import SearchModel
from qwen_backend import last_token_pool


class RuntimeRegressions(unittest.TestCase):
    def test_reference_tiff_decoder_is_never_called(self):
        from PIL import TiffImagePlugin
        output = BytesIO()
        Image.new('I', (4, 4), 1).save(output, format='TIFF')
        Image.init()
        with patch.dict(Image.OPEN, {'TIFF': (lambda *a, **k: self.fail('TIFF decoder invoked'), TiffImagePlugin._accept)}):
            with self.assertRaisesRegex(ValueError, 'PNG or JPEG'):
                load_reference_image(output.getvalue())

    def test_reference_parser_is_restricted_before_decoding(self):
        output = BytesIO()
        Image.new('RGB', (4, 4)).save(output, format='PNG')
        with patch.object(Image, 'open', wraps=Image.open) as opened:
            self.assertEqual(load_reference_image(output.getvalue()).mode, 'RGB')
            self.assertEqual(opened.call_args.kwargs['formats'], ('PNG', 'JPEG'))

    def test_qwen_pooling_uses_last_nonpadding_token_and_normalizes(self):
        import torch
        hidden=torch.tensor([[[1.,0.,0.],[3.,0.,4.],[99.,99.,99.]],[[0.,9.,0.],[9.,9.,9.],[9.,9.,9.]]])
        mask=torch.tensor([[1,1,0],[1,0,0]])
        np.testing.assert_allclose(last_token_pool(hidden,mask),[[.6,0.,.8],[0.,1.,0.]],atol=1e-6)

    def test_nonfinite_retrieval_scores_are_rejected(self):
        search=SearchModel.__new__(SearchModel)
        search.backend=SimpleNamespace(text_vectors=lambda queries:np.ones((1,2)),video_vectors=lambda *a,**k:np.array([[np.nan,1.]]))
        with self.assertRaises(RuntimeError): search.search(np.zeros((1,8,2,2,3),dtype=np.uint8),np.array([[0.,2.]]),'walking')

    def test_reference_images_reject_other_formats_and_keep_rgb(self):
        for format in ('PNG','JPEG','TIFF'):
            output=BytesIO();Image.new('RGB',(4,4),(20,40,60)).save(output,format=format)
            if format=='TIFF':
                with self.assertRaises(ValueError):load_reference_image(output.getvalue())
            else:
                image=load_reference_image(output.getvalue())
                self.assertEqual(image.mode,'RGB');self.assertEqual(image.size,(4,4))

