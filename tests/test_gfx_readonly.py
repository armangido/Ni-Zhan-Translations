import struct
import sys
import unittest
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'tools'))
import gfx_readonly as gfx


def movie(payload):
    data = b'GFX\x08' + b'\0'*4 + b'\x08\x00' + b'\x00\x18\x01\x00' + payload + b'\x00\x00'
    return data[:4] + struct.pack('<I', len(data)) + data[8:]


class GfxReaderTests(unittest.TestCase):
    def test_nested_sprites_and_bounds(self):
        def tag(code, body):
            return struct.pack('<H', code << 6 | len(body)) + body
        text = b'\x01\x00\x08\x00\x80\x00name\x00hello\x00'
        sprite = struct.pack('<HH', 42, 1) + tag(37, text) + b'\x00\x00'
        tags = list(gfx.nested_tags(movie(tag(39, sprite))))
        self.assertEqual([(path, code) for path, code, _ in tags], [((), 39), ((42,), 37)])
        self.assertEqual(gfx.edit_text(tags[1][2]).initial_text, 'hello')
        for bad in (b'\x01', sprite[:-2], sprite + b'\x00'):
            with self.assertRaises(gfx.FormatError):
                list(gfx.nested_tags(movie(tag(39, bad))))
        with self.assertRaises(gfx.FormatError):
            list(gfx.nested_tags(movie(tag(39, sprite)), max_depth=0))

    def test_edit_text_and_empty_initial_text(self):
        body = b'\x01\x00\x08\x00\x80\x00name\x00hello\x00'
        tag = struct.pack('<H', 37 << 6 | len(body)) + body
        tags = list(gfx.movie_tags(movie(tag)))
        self.assertEqual(tags[0][0], 37)
        self.assertEqual(gfx.edit_text(tags[0][1]), gfx.EditText(1, 'name', 'hello'))
        self.assertEqual(gfx.edit_text(b'\x01\x00\x08\x00\x80\x00x\x00\x00').initial_text, '')
        self.assertIsNone(gfx.edit_text(b'\x01\x00\x08\x00\x00\x00x\x00').initial_text)

    def test_font_class_long_tag_and_invalid_utf8(self):
        body = b'\x03\x00\x08\x00\x80\x80FontClass\x00\x14\x00var\x00Text\x00'
        long_tag = struct.pack('<H', 37 << 6 | 63) + struct.pack('<I', len(body)) + body
        tags = list(gfx.movie_tags(movie(long_tag)))
        self.assertEqual(gfx.edit_text(tags[0][1]), gfx.EditText(3, 'var', 'Text'))
        with self.assertRaises(gfx.FormatError): gfx.edit_text(b'\x01\x00\x08\x00\x00\x00\xff\x00')
        with self.assertRaises(gfx.FormatError): list(gfx.movie_tags(b'CWS' + movie(b'')[3:]))

    def test_optional_fields_and_malformed_input(self):
        # Font ID and height, RGBA, maximum length and layout precede variable/text.
        body = b'\x02\x00\x08\x00\x87\x20' + b'\x01\x00\x14\x00' + b'\x00\x00\x00\xff' + b'\x0a\x00' + bytes(9) + b'v\x00T\x00'
        self.assertEqual(gfx.edit_text(body), gfx.EditText(2, 'v', 'T'))
        for bad in (body[:-1], body[:8], b'\x01\x00\xff'):
            with self.assertRaises(gfx.FormatError): gfx.edit_text(bad)
        with self.assertRaises(gfx.FormatError): list(gfx.movie_tags(movie(b'\x7f\x09\xff\xff\xff\xff')))
        with self.assertRaises(gfx.FormatError): list(gfx.movie_tags(movie(b'')[:-1]))

if __name__ == '__main__': unittest.main()
