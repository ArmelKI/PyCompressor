from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from PIL import Image

from logic.compressor_img import compress_image


class CompressImageTest(unittest.TestCase):
    def test_one_pixel_banner_remains_valid_when_resized(self):
        with TemporaryDirectory() as temp:
            source = Path(temp, 'source.png')
            target = Path(temp, 'target.png')
            Image.new('RGB', (1600, 1), '#834422').save(source)

            self.assertTrue(compress_image(str(source), str(target), max_width=100))
            with Image.open(target) as result:
                self.assertEqual(result.size, (100, 1))

    def test_grayscale_with_alpha_can_be_saved_as_jpeg(self):
        with TemporaryDirectory() as temp:
            source = Path(temp, 'source.png')
            target = Path(temp, 'target.jpg')
            Image.new('LA', (80, 60), (140, 180)).save(source)

            self.assertTrue(compress_image(str(source), str(target)))
            with Image.open(target) as result:
                self.assertEqual(result.format, 'JPEG')

    def test_resize_preserves_the_shape_of_a_normal_image(self):
        with TemporaryDirectory() as temp:
            source = Path(temp, 'source.png')
            target = Path(temp, 'target.jpg')
            Image.new('RGB', (1200, 600), '#384411').save(source)
            self.assertTrue(compress_image(str(source), str(target), max_width=300))
            with Image.open(target) as result:
                self.assertEqual(result.size, (300, 150))
