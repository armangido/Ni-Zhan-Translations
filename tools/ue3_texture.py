"""Read-only Texture2D extraction from Tencent protected UE3 packages (feasibility tool).

Parses tagged properties, the mip bulk data (including UE3 chunk-compressed LZO
blocks), and decodes DXT1/DXT5/A8R8G8B8 to RGBA and PNG.  Pure Python.
"""
import struct
import zlib

import lzo1x
import upk_protected

BULK_COMPRESSED_TAG = 0x9E2A83C1
LZO_FLAG = 0x10
OODLE_FLAG = 0x100   # chunk blocks are Oodle-compressed (a few v155 HUD textures)
oodle = None         # decode(block, raw_length) -> bytes for Oodle chunks; set by the installer (see oodle.py)


class OodleUnavailable(ValueError):
    pass


def read_props(pkg, b, at=4):
    names = pkg.names
    props = {}
    while True:
        ni, _nn = struct.unpack_from("<ii", b, at)
        at += 8
        if names[ni] == "None":
            return props, at
        ti, _tn, sz, _ai = struct.unpack_from("<iiii", b, at)
        at += 16
        t = names[ti]
        extra = 8 if t in ("ByteProperty", "StructProperty") else 0
        if t == "BoolProperty":      # value is one byte after the header, size field is 0
            props[names[ni]] = bool(b[at])
            at += 1
            continue
        raw = b[at + extra:at + extra + sz]
        at += extra + sz
        if t == "IntProperty":
            props[names[ni]] = struct.unpack("<i", raw)[0]
        elif t == "ByteProperty":
            props[names[ni]] = names[struct.unpack_from("<i", raw, 0)[0]]
        else:
            props[names[ni]] = raw


def unchunk(b, at, ondisk, decode=None):
    """Decode a UE3 compressed bulk chunk starting at the 0x9E2A83C1 tag (LZO blocks unless `decode` is given)."""
    tag, blocksize, ctot, utot = struct.unpack_from("<IIII", b, at)
    if tag != BULK_COMPRESSED_TAG:
        raise ValueError("no compressed chunk tag")
    p = at + 16
    blocks, got = [], 0
    while got < utot:
        c, u = struct.unpack_from("<II", b, p)
        blocks.append((c, u))
        got += u
        p += 8
    out = bytearray()
    for c, u in blocks:
        out += (decode or lzo1x.decompress)(bytes(b[p:p + c]), u)
        p += c
    return bytes(out)


def mip_count(b, at):
    """(mip count, offset of the first mip) after a Texture2D's properties: 12 zero bytes and a skip-offset
    dword (observed identical in v155 and PH), then one or three zero dwords in v155 packages, then the count."""
    at += 16
    for _ in range(4):
        n = struct.unpack_from("<i", b, at)[0]
        at += 4
        if n:
            break
    return n, at


def read_texture(data, pkg, export):
    """Return dict(format, width, height, mips=[(w, h, bytes)]) for a Texture2D export."""
    b = data[export["offset"]:export["offset"] + export["size"]]
    props, at = read_props(pkg, b)
    nmips, at = mip_count(b, at)
    if not 0 < nmips < 32:
        raise ValueError("implausible mip count %r" % nmips)
    mips = []
    for _ in range(nmips):
        flags, count, ondisk, _off = struct.unpack_from("<iiii", b, at)
        at += 16
        payload = b[at:at + ondisk]
        if payload[:4] == struct.pack("<I", BULK_COMPRESSED_TAG):
            if flags & OODLE_FLAG and oodle is None:
                raise OodleUnavailable("Oodle-compressed texture and no Oodle library")
            raw = unchunk(payload, 0, ondisk, oodle if flags & OODLE_FLAG else None)
        else:
            raw = bytes(payload)
        at += ondisk
        w, h = struct.unpack_from("<ii", b, at)
        at += 8
        mips.append((w, h, raw))
    return {"format": props.get("Format"), "width": props.get("SizeX"),
            "height": props.get("SizeY"), "mips": mips, "props": props}


def _c565(v):
    r, g, bl = (v >> 11) & 31, (v >> 5) & 63, v & 31
    return (r * 255 // 31, g * 255 // 63, bl * 255 // 31)


def decode_dxt(raw, w, h, fmt):
    """Decode DXT1/DXT5 into a bytearray of RGBA."""
    bs = 16 if fmt == "PF_DXT5" else 8
    out = bytearray(w * h * 4)
    bw = (w + 3) // 4
    for by in range((h + 3) // 4):
        for bx in range(bw):
            o = (by * bw + bx) * bs
            alpha = None
            if fmt == "PF_DXT5":
                a0, a1 = raw[o], raw[o + 1]
                bits = int.from_bytes(raw[o + 2:o + 8], "little")
                if a0 > a1:
                    pal = [a0, a1] + [((7 - i) * a0 + i * a1) // 7 for i in range(1, 7)]
                else:
                    pal = [a0, a1] + [((5 - i) * a0 + i * a1) // 5 for i in range(1, 5)] + [0, 255]
                alpha = [pal[(bits >> (3 * i)) & 7] for i in range(16)]
                o += 8
            c0, c1 = struct.unpack_from("<HH", raw, o)
            idx = struct.unpack_from("<I", raw, o + 4)[0]
            p0, p1 = _c565(c0), _c565(c1)
            if c0 > c1 or alpha is not None:
                pal = [p0, p1, tuple((2 * x + y) // 3 for x, y in zip(p0, p1)),
                       tuple((x + 2 * y) // 3 for x, y in zip(p0, p1))]
            else:
                pal = [p0, p1, tuple((x + y) // 2 for x, y in zip(p0, p1)), (0, 0, 0)]
            for i in range(16):
                x, y = bx * 4 + (i & 3), by * 4 + (i >> 2)
                if x >= w or y >= h:
                    continue
                r, g, bl = pal[(idx >> (2 * i)) & 3]
                a = alpha[i] if alpha else (0 if (c0 <= c1 and ((idx >> (2 * i)) & 3) == 3) else 255)
                q = (y * w + x) * 4
                out[q:q + 4] = bytes((r, g, bl, a))
    return out


def decode(tex, level=0):
    w, h, raw = tex["mips"][level]
    fmt = tex["format"]
    if fmt in ("PF_DXT5", "PF_DXT1"):
        return w, h, decode_dxt(raw, w, h, fmt)
    if fmt == "PF_A8R8G8B8":
        out = bytearray(w * h * 4)
        for i in range(w * h):
            bl, g, r, a = raw[4 * i:4 * i + 4]
            out[4 * i:4 * i + 4] = bytes((r, g, bl, a))
        return w, h, out
    raise ValueError("unsupported pixel format %r" % (fmt,))


def png_bytes(w, h, rgba):
    def chunk(t, d):
        c = struct.pack(">I", len(d)) + t + d
        return c + struct.pack(">I", zlib.crc32(t + d) & 0xFFFFFFFF)
    rows = b"".join(b"\0" + bytes(rgba[y * w * 4:(y + 1) * w * 4]) for y in range(h))
    return (b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", struct.pack(">IIBBBBB", w, h, 8, 6, 0, 0, 0))
            + chunk(b"IDAT", zlib.compress(rows, 6)) + chunk(b"IEND", b""))


def load(path):
    data = open(path, "rb").read()
    return data, upk_protected.parse(data)
