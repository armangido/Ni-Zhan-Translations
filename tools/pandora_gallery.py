"""English text for the Hero Gallery, a Tencent Pandora page kept as a zip in the game's Pandora cache.

app/index.html is a FlatBuffers file (identifier PIX0): strings are length-prefixed UTF-8 and are reached by
forward offsets, so a longer string is appended and its references moved to it.  app/*.js are compiled QuickJS
scripts (PIX2CBJQ): a string is a LEB128 (length << 1 | wide) followed by its characters, read in order.

Not wired into update.bat: it is not yet known whether the game keeps an edited zip.
"""
import argparse
import io
import json
import struct
import sys
import zipfile
from pathlib import Path

OVERRIDES = Path(__file__).resolve().parents[1] / "overrides" / "hero-gallery.json"
FONT = Path(__file__).resolve().parent / "fonts" / "SairaSemiCondensed-Bold.ttf"
HEADING_BOX = (18, 0, 220, 54)          # the Chinese title and its small caption; the rule under them starts at 54
HEADING_COLOUR = (154, 208, 255)
LABEL_BOX = (30, 162, 181, 202)         # the fragment name under the reward picture (pop_img.png)


def patch_page(data, table):
    """-> (new data, set of Chinese texts replaced)."""
    if data[4:8] != b"PIX0":
        raise ValueError("not a PIX0 page")
    out, done, size = bytearray(data), set(), len(data)
    words = {k.encode(): (k, v.encode()) for k, v in table.items()}
    for pos in range(8, size - 4, 4):
        n = struct.unpack_from("<I", data, pos)[0]
        end = pos + 4 + n
        if n == 0 or end >= size or data[end] != 0 or data[pos + 4:end] not in words:
            continue
        source, new = words[data[pos + 4:end]]
        refs = [q for q in range(0, pos, 4) if q + struct.unpack_from("<I", data, q)[0] == pos]
        if not refs:
            continue
        room = ((n + 1 + 3) & ~3) - 1          # the string's own bytes plus its padding
        if len(new) <= room:
            out[pos:pos + 4 + room + 1] = struct.pack("<I", len(new)) + new + bytes(room + 1 - len(new))
        else:
            out += bytes(-len(out) % 4)
            at = len(out)
            out += struct.pack("<I", len(new)) + new + bytes(4 - len(new) % 4)
            for q in refs:
                struct.pack_into("<I", out, q, at - q)
        done.add(source)
    return bytes(out), done


def _leb(value):
    out = bytearray()
    while True:
        byte, value = value & 127, value >> 7
        out.append(byte | (128 if value else 0))
        if not value:
            return bytes(out)


def _packed(text):
    if all(ord(c) < 256 for c in text):
        return _leb(len(text) << 1) + text.encode("latin-1")
    return _leb(len(text) << 1 | 1) + text.encode("utf-16-le")


def patch_script(data, table):
    """Replace whole string constants only (the length in front must match). -> (new data, replaced)."""
    if data[:8] != b"PIX2CBJQ":
        raise ValueError("not a compiled Pandora script")
    done = set()
    for source, english in table.items():
        old = _packed(source)
        if old in data:
            data = data.replace(old, _packed(english))
            done.add(source)
    return data, done


def _lettering(image, text, box, colour, size, anchor):
    """Draw text inside box, made smaller until it fits."""
    from PIL import ImageDraw, ImageFont
    draw = ImageDraw.Draw(image)
    while True:
        font = ImageFont.truetype(str(FONT), size)
        if font.getlength(text) <= box[2] - box[0] or size <= 8:
            break
        size -= 1
    x = box[0] if anchor[0] == "l" else (box[0] + box[2]) // 2
    draw.text((x, (box[1] + box[3]) // 2), text, font=font, fill=colour, anchor=anchor)


def paint(name, data, art):
    """New PNG bytes for a picture with Chinese lettering, or None for every other picture."""
    base = name.rsplit("/", 1)[-1]
    heading = base.startswith("mian") and base.endswith(".png")
    if not heading and base != "pop_img.png":
        return None
    from PIL import Image
    image = Image.open(io.BytesIO(data)).convert("RGBA")
    if heading:
        image.paste((0, 0, 0, 0), HEADING_BOX)          # the header is see-through around the words
        _lettering(image, art["heading"], (22, 6, 218, 48), HEADING_COLOUR + (255,), 34, "lm")
    else:
        box = LABEL_BOX
        words = image.crop(box)
        colour = max(words.getdata(), key=lambda p: p[0] + p[1] + p[2])
        backdrop = image.crop((10, box[1], 11, box[3])).resize(words.size)   # the backdrop shades top to bottom
        image.paste(backdrop, box[:2])
        _lettering(image, art["shard_label"], box, colour, 24, "mm")
    result = io.BytesIO()
    image.save(result, "PNG")
    return result.getvalue()


def patch_zip(raw, words):
    """-> (new zip bytes, replaced page texts, replaced messages).  Other members are copied unchanged."""
    source = zipfile.ZipFile(io.BytesIO(raw))
    result, page, messages = io.BytesIO(), set(), set()
    with zipfile.ZipFile(result, "w") as target:
        for info in source.infolist():
            data = source.read(info)
            if info.filename == "app/index.html":
                data, done = patch_page(data, words["page"])
                page |= done
            elif info.filename.startswith("app/") and info.filename.endswith(".js") and data[:8] == b"PIX2CBJQ":
                data, done = patch_script(data, words["messages"])
                messages |= done
            elif "art" in words:
                data = paint(info.filename, data, words["art"]) or data
            target.writestr(info, data)
    return result.getvalue(), page, messages


def main(argv=None):
    parser = argparse.ArgumentParser(description="Write an English copy of the Hero Gallery zip")
    parser.add_argument("source", type=Path)
    parser.add_argument("output", type=Path)
    args = parser.parse_args(argv)
    if args.output.resolve() == args.source.resolve():
        parser.error("write to a new file; keep the original")
    words = json.loads(OVERRIDES.read_text(encoding="utf-8"))
    new, page, messages = patch_zip(args.source.read_bytes(), words)
    args.output.write_bytes(new)
    print("page texts %d of %d, messages %d of %d" % (len(page), len(words["page"]), len(messages), len(words["messages"])))


if __name__ == "__main__":
    sys.exit(main())
