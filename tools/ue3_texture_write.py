"""Write a replacement Texture2D (PF_DXT5) into a COPY of a Tencent protected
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
                for i in range(4):
                    o = (min(by + j, h - 1) * w + min(bx + i, w - 1)) * 4
                    px.append(rgba[o:o + 4])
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


def encode_dxt1(w, h, rgb):
    """RGBA bytes (alpha ignored) -> opaque DXT1 blocks: the colour half of each DXT5 block. encode_dxt5 orders
    the endpoints c0 >= c1, so a block is always in DXT1's four-colour mode (c0 == c1 only with every index 0)."""
    opaque = bytearray(rgb)
    opaque[3::4] = b"\xff" * (len(opaque) // 4)
    dxt5 = encode_dxt5(w, h, bytes(opaque))
    return b"".join(dxt5[i + 8:i + 16] for i in range(0, len(dxt5), 16))


def encode(fmt, w, h, rgba):
    if fmt == "PF_DXT5":
        return encode_dxt5(w, h, rgba)
    if fmt == "PF_DXT1":
        return encode_dxt1(w, h, rgba)
    if fmt == "PF_A8R8G8B8":
        out = bytearray(rgba)
        out[0::4], out[2::4] = rgba[2::4], rgba[0::4]
        return bytes(out)
    raise ValueError("cannot encode %r" % (fmt,))


def make_chunk(raw):
    """UE3 compressed bulk block (tag, block size, totals, per-block sizes, LZO1X data)."""
    blocks = [lzo1x.compress(raw[i:i + BLOCK]) for i in range(0, len(raw), BLOCK)]
    sizes = [(len(c), min(BLOCK, len(raw) - i * BLOCK)) for i, c in enumerate(blocks)]
    head = struct.pack("<IIII", CHUNK_TAG, BLOCK, sum(c for c, _ in sizes), len(raw))
    return head + b"".join(struct.pack("<II", c, u) for c, u in sizes) + b"".join(blocks)


def downscale(rgba, w, h, nw, nh):
    """Box-filter resize (premultiplied) with Pillow; only needed for textures with lower mips."""
    from PIL import Image
    img = Image.frombytes("RGBA", (w, h), bytes(rgba)).convert("RGBa").resize((nw, nh), Image.BOX).convert("RGBA")
    return img.tobytes()


def build_export(old, pkg, export, rgba, w, h, target_offset, *, base_dxt5=None, fmt="PF_DXT5"):
    """New export payload for a DXT5 (or, with fmt, DXT1) texture of any mip count: keep everything before the mip array, rewrite
    each mip's bulk header (size on disk, absolute offset) and payload (chunk-compressed iff the original was),
    keep each mip's trailing SizeX/SizeY.  Lower mips are box-downscaled from the base image."""
    b = old[export["offset"]:export["offset"] + export["size"]]
    props, at = ue3_texture.read_props(pkg, b)
    n, at = ue3_texture.mip_count(b, at)
    head = b[:at]
    body = bytearray()
    pos = at
    for k in range(n):
        flags, count, ondisk, _off = struct.unpack_from("<iiii", b, pos)
        payload = b[pos + 16:pos + 16 + ondisk]
        mw, mh = struct.unpack_from("<ii", b, pos + 16 + ondisk)
        pos += 16 + ondisk + 8
        if (mw, mh) == (w, h):
            raw = base_dxt5 if base_dxt5 is not None else encode(fmt, w, h, rgba)
        else:
            raw = encode(fmt, mw, mh, downscale(rgba, w, h, mw, mh))
        if len(raw) != count:
            raise ValueError("mip %d: encoded %d bytes, expected %d" % (k, len(raw), count))
        data = make_chunk(raw) if payload[:4] == struct.pack("<I", CHUNK_TAG) else raw
        if flags & ue3_texture.OODLE_FLAG:  # written back LZO-compressed, which every reader here and the game decode
            flags = (flags & ~ue3_texture.OODLE_FLAG) | ue3_texture.LZO_FLAG
        start = target_offset + len(head) + len(body) + 16
        body += struct.pack("<iiii", flags, count, len(data), start) + data + struct.pack("<ii", mw, mh)
    return head + bytes(body) + b[pos:]


def _drop_faint(rgba, thr):
    """Zero pixels whose alpha is <= thr (invisible halo tails that only cost compressed size)."""
    out = bytearray(rgba)
    for i in range(3, len(out), 4):
        if out[i] <= thr:
            out[i - 3:i + 1] = b"\0\0\0\0"
    return bytes(out)


def replace_texture(data, export_name, rgba, w=512, h=128, *, position=None):
    """Return new package bytes with the named Texture2D replaced by `rgba` (w*h*4 bytes).  The export is
    kept in place (its SerialSize set to the new length) if it fits: faint alpha (<= 6, 10, 16, 24 in turn) is dropped until the
    compressed texture fits the original export; otherwise it is appended before the footer.

    position (the export's place in the export table) picks one export when the name repeats: some packages
    keep an empty stub and the real texture under the same name, and the first one by name is the stub."""
    pkg = upk_protected.parse(data)
    if position is not None:
        e = pkg.exports[position]
        if e["name"] != export_name:
            raise ValueError("export %d is %s, not %s" % (position, e["name"], export_name))
    else:
        e = next(x for x in pkg.exports if x["name"] == export_name)
    blob = None
    for thr in (0, 6, 10, 16, 24):
        img = _drop_faint(rgba, thr) if thr else rgba
        blob = build_export(data, pkg, e, img, w, h, e["offset"])
        if len(blob) <= e["size"]:
            break
    else:
        blob = build_export(data, pkg, e, img, w, h, pkg.data_end)
    # Do not zero-pad a smaller blob: the engine checks the export's SerialSize against the bytes it
    # actually reads ("Serial size mismatch: Got N, Expected M") and aborts.  rebuild() writes the real size.
    return upk_protected.rebuild(data, {e["index"]: blob})
