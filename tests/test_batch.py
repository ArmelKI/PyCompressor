from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from PIL import Image
from pypdf import PdfReader, PdfWriter

from logic.batch import compress_batch


class BatchTest(unittest.TestCase):
    def test_partial_failure_keeps_successful_output_and_accurate_progress(self):
        with TemporaryDirectory() as directory:
            root = Path(directory)
            good = root / 'photo.jpg'
            Image.new('RGB', (250, 130), '#534a28').save(good, quality=100)
            broken = root / 'broken.png'
            broken.write_text('not an image')
            existing = root / 'photo_min.jpg'
            existing.write_bytes(b'earlier output')
            events = []

            result = compress_batch([good, broken], 70, 120, lambda *event: events.append(event))

            output = root / 'photo_min(1).jpg'
            self.assertEqual(result.failures, (broken,))
            self.assertEqual(result.original_bytes, good.stat().st_size)
            self.assertEqual(result.compressed_bytes, output.stat().st_size)
            self.assertEqual(events, [(1, 2), (2, 2)])
            self.assertEqual(existing.read_bytes(), b'earlier output')
            self.assertEqual(sorted(path.name for path in root.iterdir()),
                             ['broken.png', 'photo.jpg', 'photo_min(1).jpg', 'photo_min.jpg'])
            with Image.open(output) as image:
                self.assertEqual(image.width, 120)

    def test_pdf_remains_readable(self):
        with TemporaryDirectory() as directory:
            source = Path(directory) / 'example.pdf'
            writer = PdfWriter()
            writer.add_blank_page(width=320, height=240)
            writer.write(source)
            result = compress_batch([source], 80, 1920, lambda done, total: None)
            self.assertEqual(result.failures, ())
            self.assertEqual(len(PdfReader(Path(directory) / 'example_min.pdf').pages), 1)
