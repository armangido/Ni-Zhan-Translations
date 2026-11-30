"""Bounded, read-only parser for uncompressed SWF and Scaleform GFX movies.

Input must already be an independently identified movie; this does not parse
UPK files, decrypt packages, write assets, or establish visual editability.
"""
from dataclasses import dataclass
import struct


class FormatError(ValueError):
    pass


def _rect_end(data, start, limit):
    if start >= limit:
        raise FormatError('missing RECT')
    bits = data[start] >> 3
    end = start + (5 + 4 * bits + 7) // 8
    if end > limit:
        raise FormatError('truncated RECT')
    return end


def _cstring(data, start, limit):
    end = data.find(b'\0', start, limit)
    if end < 0:
        raise FormatError('unterminated string')
    try:
        return data[start:end].decode('utf-8'), end + 1
    except UnicodeDecodeError as exc:
        raise FormatError('invalid UTF-8') from exc


@dataclass(frozen=True)
class EditText:
    character_id: int
    variable_name: str
    initial_text: str | None


def edit_text(payload):
    """Read one SWF DefineEditText body; reject malformed optional fields."""
    end = len(payload)
    if end < 3:
        raise FormatError('truncated DefineEditText')
    character_id = int.from_bytes(payload[:2], 'little')
    at = _rect_end(payload, 2, end)
    if at + 2 > end:
        raise FormatError('missing DefineEditText flags')
    flags = int.from_bytes(payload[at:at+2], 'big')
    at += 2
    def skip(n):
        nonlocal at
        at += n
        if at > end:
            raise FormatError('truncated DefineEditText field')
    if flags & 0x0100:  # HasFont
        skip(2)
    if flags & 0x0080:  # HasFontClass
        _, at = _cstring(payload, at, end)
    if flags & 0x0180:
        skip(2)  # FontHeight
    if flags & 0x0400:
        skip(4)  # RGBA
    if flags & 0x0200:
        skip(2)  # MaxLength
    if flags & 0x0020:
        skip(9)  # alignment, margins, indent, leading
    variable, at = _cstring(payload, at, end)
    initial = None
    if flags & 0x8000:
        initial, at = _cstring(payload, at, end)
    if at != end:
        raise FormatError('trailing DefineEditText bytes')
    return EditText(character_id, variable, initial)


def _tags(data, at, size):
    while at + 2 <= size:
        rec = struct.unpack_from('<H', data, at)[0]
        at += 2
        tag, length = rec >> 6, rec & 63
        if length == 63:
            if at + 4 > size:
                raise FormatError('truncated long tag length')
            length = struct.unpack_from('<I', data, at)[0]
            at += 4
        if length > size - at:
            raise FormatError('tag exceeds movie')
        payload = data[at:at+length]
        at += length
        if tag == 0:
            if length or at != size:
                raise FormatError('invalid End tag or trailing bytes')
            return
        yield tag, payload
    raise FormatError('missing End tag')


def movie_tags(data):
    """Iterate top-level tags in a length-bounded uncompressed FWS/GFX movie."""
    if len(data) < 8 or data[:3] not in (b'FWS', b'GFX'):
        raise FormatError('unsupported movie signature')
    size = struct.unpack_from('<I', data, 4)[0]
    if size != len(data) or size < 8:
        raise FormatError('movie size mismatch')
    at = _rect_end(data, 8, size)
    if at + 4 > size:
        raise FormatError('truncated frame header')
    yield from _tags(data, at + 4, size)


def nested_tags(data, max_depth=32):
    """Yield (sprite-ID path, tag, payload), including DefineSprite children.

    Each sprite's tag stream must terminate within its own payload. The depth
    limit prevents malicious or malformed nesting from exhausting the stack.
    """
    if max_depth < 0:
        raise ValueError('max_depth must be nonnegative')
    def walk(tags, path):
        for tag, payload in tags:
            yield path, tag, payload
            if tag == 39:  # DefineSprite: character ID, frame count, tags
                if len(payload) < 4:
                    raise FormatError('truncated DefineSprite header')
                if len(path) >= max_depth:
                    raise FormatError('sprite nesting limit exceeded')
                sprite_id = int.from_bytes(payload[:2], 'little')
                yield from walk(_tags(payload, 4, len(payload)), path + (sprite_id,))
    yield from walk(movie_tags(data), ())
