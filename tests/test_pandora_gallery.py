import io
import struct
import sys
import unittest
import zipfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools"))
import pandora_gallery as pg  # noqa: E402


def page(*texts):
    """A tiny PIX0-like buffer: one forward offset per string, then the strings."""
    out = bytearray(struct.pack("<I", 8) + b"PIX0" + bytes(4 * len(texts)))
    for i, text in enumerate(texts):
        raw, at = text.encode(), len(out)
        struct.pack_into("<I", out, 8 + 4 * i, at - (8 + 4 * i))
        out += struct.pack("<I", len(raw)) + raw + bytes(4 - len(raw) % 4)
    return bytes(out)


def read(data, i):
    q = 8 + 4 * i
    at = q + struct.unpack_from("<I", data, q)[0]
    n = struct.unpack_from("<I", data, at)[0]
    return data[at + 4:at + 4 + n].decode()


class PandoraGalleryTest(unittest.TestCase):
    def test_page_shorter_in_place_longer_appended(self):
        data = page("查看技能效果", "关闭", "保留")
        new, done = pg.patch_page(data, {"查看技能效果": "View skills", "关闭": "Close the window"})
        self.assertEqual(done, {"查看技能效果", "关闭"})
        self.assertEqual([read(new, i) for i in range(3)], ["View skills", "Close the window", "保留"])
        self.assertGreater(len(new), len(data))

    def test_script_replaces_whole_strings_only(self):
        data = b"PIX2CBJQ" + pg._packed("碎片不足") + pg._packed("绯镰碎片不足了")
        new, done = pg.patch_script(data, {"碎片不足": "Not enough shards"})
        self.assertEqual(done, {"碎片不足"})
        self.assertEqual(new, b"PIX2CBJQ" + pg._packed("Not enough shards") + pg._packed("绯镰碎片不足了"))

    def test_zip_keeps_other_members(self):
        raw = io.BytesIO()
        with zipfile.ZipFile(raw, "w") as z:
            z.writestr("app/index.html", page("关闭"))
            z.writestr("app/__cp/images/a.png", b"png")
        new, done, _ = pg.patch_zip(raw.getvalue(), {"page": {"关闭": "Close"}, "messages": {}})
        out = zipfile.ZipFile(io.BytesIO(new))
        self.assertEqual(done, {"关闭"})
        self.assertEqual(out.read("app/__cp/images/a.png"), b"png")
        self.assertEqual(read(out.read("app/index.html"), 0), "Close")

    def test_paint_touches_only_pictures_with_words(self):
        try:
            from PIL import Image
        except ImportError:
            self.skipTest("needs Pillow")
        png = io.BytesIO()
        Image.new("RGBA", (300, 220), (0, 0, 0, 0)).save(png, "PNG")
        art = {"heading": "HERO GALLERY", "shard_label": "Shadow shard"}
        self.assertIsNone(pg.paint("app/__cp/images/pop.png", png.getvalue(), art))
        new = Image.open(io.BytesIO(pg.paint("app/__cp/images/mian2.png", png.getvalue(), art)))
        self.assertIsNotNone(new.crop(pg.HEADING_BOX).getbbox())
        self.assertIsNone(new.crop((0, 54, 300, 220)).getbbox())


if __name__ == "__main__":
    unittest.main()
