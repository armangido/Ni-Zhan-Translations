import os
import struct
import sys
import unittest
import zlib

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "tools"))
import lzo1x  # noqa: E402
import ue3_texture as T  # noqa: E402


class LzoTests(unittest.TestCase):
    def test_literals_only(self):
        self.assertEqual(lzo1x.decompress(bytes([20]) + b"abc" + bytes([0x11, 0, 0]), 3), b"abc")

    def test_overlapping_match(self):
        stream = bytes([20]) + b"abc" + bytes([168, 0]) + bytes([0x11, 0, 0])
        self.assertEqual(lzo1x.decompress(stream, 9), b"abcabcabc")

    def test_length_mismatch_and_overrun(self):
        with self.assertRaises(lzo1x.LzoError):
            lzo1x.decompress(bytes([20]) + b"abc" + bytes([0x11, 0, 0]), 4)
        with self.assertRaises(lzo1x.LzoError):
            lzo1x.decompress(bytes([20]) + b"ab")


class TextureTests(unittest.TestCase):
    def test_dxt5_solid_block(self):
        # alpha 255 everywhere (a0=255,a1=0, index 0), colour 0xF800 (red), index 0
        block = bytes([255, 0]) + bytes(6) + struct.pack("<HHI", 0xF800, 0, 0)
        px = T.decode_dxt(block, 4, 4, "PF_DXT5")
        self.assertEqual(bytes(px[:4]), bytes([255, 0, 0, 255]))
        self.assertEqual(len(px), 64)

    def test_dxt5_transparent_and_partial_size(self):
        block = bytes([0, 255]) + bytes(6) + struct.pack("<HHI", 0xFFFF, 0, 0)
        px = T.decode_dxt(block, 2, 2, "PF_DXT5")
        self.assertEqual(len(px), 16)
        self.assertEqual(px[3], 0)

    def test_unchunk(self):
        lz = bytes([20]) + b"abc" + bytes([0x11, 0, 0])
        blob = struct.pack("<IIII", T.BULK_COMPRESSED_TAG, 0x20000, len(lz), 3) + struct.pack("<II", len(lz), 3) + lz
        self.assertEqual(T.unchunk(blob, 0, len(blob)), b"abc")
        with self.assertRaises(ValueError):
            T.unchunk(b"\0" * 32, 0, 32)

    def test_png_roundtrip_header(self):
        png = T.png_bytes(2, 1, bytes([1, 2, 3, 4, 5, 6, 7, 8]))
        self.assertEqual(png[:8], b"\x89PNG\r\n\x1a\n")
        i = png.index(b"IDAT")
        n = struct.unpack(">I", png[i - 4:i])[0]
        self.assertEqual(zlib.decompress(png[i + 4:i + 4 + n]), b"\0" + bytes([1, 2, 3, 4, 5, 6, 7, 8]))


if __name__ == "__main__":
    unittest.main()
