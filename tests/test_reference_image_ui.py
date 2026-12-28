"""A successful image search opens its returned similarity results."""
import unittest
from streamlit.testing.v1 import AppTest


class ReferenceImageUITests(unittest.TestCase):
    def test_reference_image_search_selects_image_results_without_error(self):
        script='''
from io import BytesIO
from types import SimpleNamespace
from unittest.mock import patch
from PIL import Image
import studio
from library import Hit,VideoEntry
raw=BytesIO()
Image.new('RGB',(64,64),'blue').save(raw,format='PNG')
reference=SimpleNamespace(getvalue=lambda:raw.getvalue())
hit=Hit('source','sample.mp4','Reference image','Reference image','similar',.9,1.,2.)
scope=[VideoEntry('source','sample.mp4','cache',4.)]
model=SimpleNamespace(model_id='fixture',revision='test')
with patch.object(studio.st,'file_uploader',return_value=reference),patch.object(studio,'selected_model',return_value=model),patch.object(studio,'ensure_visual_samples',side_effect=lambda entries:entries),patch.object(studio,'find_similar',return_value=[hit]),patch.object(studio,'result_grid'):
    studio.visual_search(scope)
'''
        app=AppTest.from_string(script).run()
        next(b for b in app.button if b.label=='Find similar footage').click().run()
        self.assertFalse(app.exception)
        self.assertFalse(app.error)
        self.assertEqual(app.session_state['studio_visual_group'],'best')
        self.assertEqual(app.session_state['studio_result_group'],'best')
        self.assertEqual(len(app.session_state['studio_result_Visual']['similar']),1)
