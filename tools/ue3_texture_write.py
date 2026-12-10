"""Write a replacement Texture2D (PF_DXT5, single 512x128 mip) into a COPY of a Tencent protected
HUD package: DXT5 encoder, UE3 chunk wrapper, and export rebuild.  Pure Python."""
import struct

import lzo1x
import ue3_texture
import upk_protected

CHUNK_TAG = ue3_texture.BULK_COMPRESSED_TAG
BLOCK = 0x20000


def _565(r, g, b):
    return ((r * 31 + 127) // 255) << 11 | ((g * 63 + 127) // 255) << 5 | ((b * 31 + 127) // 255)


def _un565(v):
    return ((v >> 11) & 31) * 255 // 31, ((v >> 5) & 63) * 255 // 63, (v & 31) * 255 // 31


def encode_dxt5(w, h, rgba):
    """RGBA bytes -> DXT5 blocks.  Alpha: min/max endpoints in 8-step mode; colour: luminance
    min/max endpoints over visible pixels (colour of fully transparent pixels is ignored)."""
    out = bytearray()
    for by in range(0, h, 4):
        for bx in range(0, w, 4):
            px = []
            for j in range(4):
                o = ((by + j) * w + bx) * 4
                for i in range(4):
                    px.append(rgba[o + 4 * i:o + 4 * i + 4])
            al = [p[3] for p in px]
            amin, amax = min(al), max(al)
            if amax == amin:
                a0, a1, idx = amax, amin, [0] * 16
            else:
                a0, a1 = amax, amin
                pal = [a0, a1] + [((7 - i) * a0 + i * a1) // 7 for i in range(1, 7)]
                idx = [min(range(8), key=lambda k: abs(pal[k] - a)) for a in al]
            abits = 0
            for i, v in enumerate(idx):
                abits |= v << (3 * i)
            vis = [p for p in px if p[3] > 8] or px
            lum = [(p[0] * 299 + p[1] * 587 + p[2] * 114) for p in vis]
            lo, hi = vis[lum.index(min(lum))], vis[lum.index(max(lum))]
            c0, c1 = _565(*hi[:3]), _565(*lo[:3])
            if c0 < c1:
                c0, c1 = c1, c0
            if c0 == c1:
                cbits = 0
            else:
                e0, e1 = _un565(c0), _un565(c1)
                cp = [e0, e1, tuple((2 * x + y) // 3 for x, y in zip(e0, e1)),
                      tuple((x + 2 * y) // 3 for x, y in zip(e0, e1))]
                cbits = 0
                for i, p in enumerate(px):
                    k = min(range(4), key=lambda q: (cp[q][0] - p[0]) ** 2 + (cp[q][1] - p[1]) ** 2 + (cp[q][2] - p[2]) ** 2)
                    cbits |= k << (2 * i)
            out += bytes((a0, a1)) + abits.to_bytes(6, "little") + struct.pack("<HHI", c0, c1, cbits)
    return bytes(out)


def make_chunk(raw):
    """UE3 compressed bulk block (tag, block size, totals, per-block sizes, LZO1X data)."""
    blocks = [lzo1x.compress(raw[i:i + BLOCK]) for i in range(0, len(raw), BLOCK)]
    sizes = [(len(c), min(BLOCK, len(raw) - i * BLOCK)) for i, c in enumerate(blocks)]
    head = struct.pack("<IIII", CHUNK_TAG, BLOCK, sum(c for c, _ in sizes), len(raw))
    return head + b"".join(struct.pack("<II", c, u) for c, u in sizes) + b"".join(blocks)


def build_export(old, pkg, export, raw, target_offset):
    """New export payload for a one-mip texture: keep everything before the mip array, rewrite the
    bulk header (size on disk, absolute offset) and payload, keep the trailing SizeX/SizeY."""
    b = old[export["offset"]:export["offset"] + export["size"]]
    props, at = ue3_texture.read_props(pkg, b)
    at += 16
    n = struct.unpack_from("<i", b, at)[0]
    at += 4
    if n == 0:
        n = struct.unpack_from("<i", b, at)[0]
        at += 4
    if n != 1:
        raise ValueError("expected a single mip, got %d" % n)
    flags, count, ondisk, _off = struct.unpack_from("<iiii", b, at)
    tail = b[at + 16 + ondisk:]
    chunk = make_chunk(raw)
    hdr = struct.pack("<iiii", flags, len(raw), len(chunk), target_offset + at + 16)
    return b[:at] + hdr + chunk + tail


def replace_texture(data, export_name, rgba, w=512, h=128):
    """Return new package bytes with the named Texture2D replaced by `rgba` (w*h*4 bytes)."""
    pkg = upk_protected.parse(data)
    e = next(x for x in pkg.exports if x["name"] == export_name)
    raw = encode_dxt5(w, h, rgba)
    blob = build_export(data, pkg, e, raw, e["offset"])
    if len(blob) > e["size"]:
        blob = build_export(data, pkg, e, raw, pkg.data_end)
    if len(blob) < e["size"]:       # keep the export table byte-identical: pad with zeros
        blob += bytes(e["size"] - len(blob))
    return upk_protected.rebuild(data, {e["index"]: blob})
