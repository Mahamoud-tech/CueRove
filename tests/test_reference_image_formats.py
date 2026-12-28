"""Reference images accept only their real PNG/JPEG format."""
from io import BytesIO
import unittest
from PIL import Image
from presentation import load_reference_image


class ReferenceImageFormatsTests(unittest.TestCase):
    def test_png_and_jpeg_are_converted_to_rgb(self):
        for format in ('PNG','JPEG'):
            with self.subTest(format=format):
                data=BytesIO()
                Image.new('RGB',(16,16),'blue').save(data,format=format)
                image=load_reference_image(data.getvalue())
                self.assertEqual(image.mode,'RGB')
                self.assertEqual(image.size,(16,16))

    def test_tiff_bytes_are_rejected_even_with_no_filename(self):
        data=BytesIO()
        Image.new('I',(16,16),1).save(data,format='TIFF')
        with self.assertRaisesRegex(ValueError,'real PNG or JPEG'):
            load_reference_image(data.getvalue())
