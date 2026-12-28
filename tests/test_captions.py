import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools"))
import description_cards as cards  # noqa: E402


class CaptionTests(unittest.TestCase):
    def test_every_prompt_keeps_to_its_boxes(self):
        from PIL import Image

        for spec in cards.table()["boxes"].values():
            if spec["type"] != "caption":
                continue
            for text, box, _ in spec["pieces"]:
                part = cards._words(text, box, spec["size"])
                self.assertLessEqual(part.width, box[2] - box[0], text)
                self.assertLessEqual(part.height, box[3] - box[1], text)
            image = Image.new("RGBA", (1024, 256))
            cards.paint(image, spec)
            self.assertIsNotNone(image.getbbox(), spec["pieces"])


if __name__ == "__main__":
    unittest.main()
