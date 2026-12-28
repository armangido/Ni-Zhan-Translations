import json
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def captions(node):
    if isinstance(node, dict):
        yield node
        for value in node.values():
            yield from captions(value)
    elif isinstance(node, list):
        for value in node:
            yield from captions(value)


class KeepOriginalTests(unittest.TestCase):
    """The user asked to keep the voucher and NZ points labels and the top-left logo as they are."""

    def test_no_translation_for_a_kept_picture(self):
        kept = json.loads((ROOT / "overrides" / "keep-original.json").read_text("utf-8"))["pictures"]
        self.assertTrue(kept)
        for path in (ROOT / "overrides").glob("*captions*.json"):
            for caption in captions(json.loads(path.read_text("utf-8"))):
                self.assertNotIn(caption.get("mip_sha256"), kept, path.name)
                self.assertNotIn(caption.get("source"), ("月券", "NZ点"), path.name)


if __name__ == "__main__":
    unittest.main()
