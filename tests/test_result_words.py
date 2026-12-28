import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools"))
import description_cards as cards  # noqa: E402


class ResultWordTests(unittest.TestCase):
    def test_frames_of_one_word_add_up_to_the_whole(self):
        from PIL import Image, ImageChops

        spec = {"type": "word", "text": "MISSION FAILED", "box": [312, 90, 714, 150]}
        whole = cards._lettering(spec, (1024, 256))
        joined = Image.new("L", (1024, 256))
        for part in ((0, 3), (3, 8), (8, 11), (11, 14)):
            joined = ImageChops.lighter(joined, cards._lettering(dict(spec, part=list(part)), (1024, 256)))
        self.assertIsNone(ImageChops.difference(whole, joined).getbbox())
        self.assertEqual(whole.getbbox()[0] // 4, 312 // 4)

    def test_every_result_word_fits_its_picture(self):
        from PIL import Image

        table = cards.table()
        for spec in table["boxes"].values():
            if spec["type"] == "word":
                image = Image.new("RGBA", (1024, 512))
                cards.paint(image, spec)
                self.assertIsNotNone(image.getbbox())


if __name__ == "__main__":
    unittest.main()
