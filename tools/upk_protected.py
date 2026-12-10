"""Tencent protected UE3 package container (first dword 0x3E27A8FF / 0x3E27A900).

Own implementation, pure Python, no third-party packages.  Layout verified on
all 428 UI packages of v155 (CookedPC/UI):

    [0:4]    tag 0x3E27A8FF            (instead of the UE3 tag 0x9E2A83C1)
    [4:8]    PREFIX = 125              offset of the name table
    [8:125]  opaque 117-byte summary   (not decodable with the published key;
                                        never modified by this tool)
    [125:]   name table, import table, export table, depends table  (plain)
    ...      export payloads at the raw file offsets named by the export table
    [-128:]  footer = copy of bytes [8:125] + 11 more bytes

Everything in the plain tables uses raw file offsets.  Compressed packages
are not seen in this layout; anything that does not validate is refused
(``Unsupported``), never guessed.
"""
import struct

PKG_TAG = 0x9E2A83C1
TAGS = (0x3E27A8FF, 0x3E27A900)
PREFIX = 125
FOOTER = 128
SUMMARY = (8, 125)


class Unsupported(ValueError):
    pass


def is_protected(head):
    return len(head) >= 4 and struct.unpack_from("<I", head, 0)[0] in TAGS


def _fstring(data, at):
    if at + 4 > len(data):
        raise Unsupported("truncated FString")
    n = struct.unpack_from("<i", data, at)[0]
    at += 4
    if n == 0:
        return "", at
    if not -65536 <= n <= 65536:
        raise Unsupported("implausible FString length")
    nbytes = n if n > 0 else -2 * n
    if at + nbytes > len(data):
        raise Unsupported("FString overruns file")
    raw = bytes(data[at:at + nbytes])
    if n > 0:
        if raw[-1:] != b"\0":
            raise Unsupported("unterminated FString")
        try:
            return raw[:-1].decode("utf-8"), at + nbytes
        except UnicodeDecodeError:
            return raw[:-1].decode("latin-1"), at + nbytes
    if raw[-2:] != b"\0\0":
        raise Unsupported("unterminated UTF-16 FString")
    return raw[:-2].decode("utf-16-le"), at + nbytes


def _fname(names, index, number):
    if not 0 <= index < len(names) or number < 0:
        raise Unsupported("invalid FName reference")
    return names[index] + ("_%d" % (number - 1) if number > 0 else "")


class Package:
    """Parsed table of contents of a protected package (payloads are not copied)."""

    def __init__(self, **kw):
        self.__dict__.update(kw)

    def name_range(self):
        return (self.name_off, self.import_off)


def parse(data):
    """Validate the layout and return a Package, or raise Unsupported."""
    size = len(data)
    if size < PREFIX + FOOTER + 16:
        raise Unsupported("file too small")
    tag, start = struct.unpack_from("<II", data, 0)
    if tag not in TAGS:
        raise Unsupported("not a Tencent protected package (tag 0x%08x)" % tag)
    if start != PREFIX:
        raise Unsupported("unexpected protected-header size %d" % start)
    foot = size - FOOTER
    if bytes(data[SUMMARY[0]:SUMMARY[1]]) != bytes(data[foot:foot + SUMMARY[1] - SUMMARY[0]]):
        raise Unsupported("footer does not mirror the header; unknown layout")
    try:
        names, at = [], PREFIX
        while True:
            if at + 8 > foot:
                raise Unsupported("name table overruns file")
            if struct.unpack_from("<I", data, at + 4)[0] == 0 and names:
                break          # first import: ClassPackageNumber == 0 where a name would have chars
            s, nxt = _fstring(data, at)
            if not s or len(s) > 4096:
                raise Unsupported("invalid name entry at %d" % at)
            names.append(s)
            at = nxt + 8
            if len(names) > 1_000_000:
                raise Unsupported("name table too large")
        name_end = at
        n = len(names)
        imports = []
        while at + 28 <= foot:
            cp, cpn, cn, cnn, outer, nm, inst = struct.unpack_from("<7i", data, at)
            if not (0 <= cp < n and 0 <= cn < n and 0 <= nm < n and cpn >= 0 and cnn >= 0 and inst >= 0):
                break
            imports.append({"name": _fname(names, nm, inst), "class_name": _fname(names, cn, cnn), "outer": outer})
            at += 28
        export_off = at
        exports = []
        while at + 68 <= foot:
            cls, sup, outer, nidx, num, arch, flags, ssize, soff = struct.unpack_from("<6iQ2i", data, at)
            gens = struct.unpack_from("<I", data, at + 44)[0]
            if cls >= 0 or gens > 64 or not 0 <= nidx < n or num < 0 or ssize < 0 or soff < 0 or soff + ssize > foot:
                break
            if not flags and not ssize and not soff and not cls and not nidx and not outer:
                break          # all-zero run = depends table
            if ssize and soff < at + 68:
                break
            exports.append({"index": len(exports) + 1, "entry": at, "entry_len": 68 + 4 * gens,
                            "name": _fname(names, nidx, num), "class_index": cls, "outer": outer,
                            "size": ssize, "offset": soff})
            at += 68 + 4 * gens
    except struct.error:
        raise Unsupported("truncated table")
    if not exports:
        raise Unsupported("no exports found")
    depends_off = at
    firsts = [e["offset"] for e in exports if e["size"]]
    gap = (min(firsts) - depends_off - 4 * len(exports)) if firsts else -1
    if gap < 0:
        raise Unsupported("depends table does not lead into the first payload; unknown layout")
    if bytes(data[depends_off:depends_off + 4 * len(exports)]).strip(b"\0"):
        raise Unsupported("non-empty depends table; unknown layout")
    spans = sorted((e["offset"], e["offset"] + e["size"]) for e in exports if e["size"])
    for (a0, a1), (b0, b1) in zip(spans, spans[1:]):
        if b0 < a1:
            raise Unsupported("overlapping export payloads")
    return Package(names=names, imports=imports, exports=exports, name_off=PREFIX, import_off=name_end,
                   export_off=export_off, depends_off=depends_off, size=size, data_end=foot,
                   payload_end=max(a1 for _, a1 in spans))


def rebuild(data, replacements):
    """Return new package bytes with some export payloads replaced.

    replacements: {export_index (1-based): bytes}.  A payload that fits is written
    in place (rest zero-filled); a larger one is appended after the last payload.
    The footer (mirror of the summary) is kept last.  Nothing else is modified.
    """
    pkg = parse(data)
    out = bytearray(bytes(data[:pkg.data_end]))
    by_index = {e["index"]: e for e in pkg.exports}
    for idx, blob in sorted(replacements.items()):
        e = by_index.get(idx)
        if e is None:
            raise Unsupported("no such export %r" % (idx,))
        blob = bytes(blob)
        if bytes(out[e["offset"]:e["offset"] + e["size"]]) == blob:
            continue
        if len(blob) <= e["size"] and e["size"]:
            off = e["offset"]
            out[off:off + e["size"]] = blob + bytes(e["size"] - len(blob))
        else:
            out[e["offset"]:e["offset"] + e["size"]] = bytes(e["size"])   # no stale copy left behind
            off = len(out)
            out += blob
        struct.pack_into("<2i", out, e["entry"] + 32, len(blob), off)
    return bytes(out) + bytes(data[pkg.data_end:])
