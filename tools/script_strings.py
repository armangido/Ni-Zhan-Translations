"""Replace Chinese string constants inside the compiled UnrealScript of a compressed script package.

Some labels are not read from config or localization but written straight into script code, e.g.
TGameGfxUI.u sets the Depot's Chest and Gifts sub-tabs with

    Tag2NameArray[3] = "说明_闯关";
    Tag2NameArray[5] = "收到的礼物_发送的礼物";

Layout (verified on v155 TGameGfxUI.u, read only before writing):

    [0:4]     Tencent protected tag 0x3E27A900
    [4:8]     size of the protected header (781); bytes [8:header] are opaque and never touched
    [header:] UE3 compressed chunks back to back: tag 0x9E2A83C1, block size, compressed size,
              uncompressed size, then (compressed, uncompressed) per block, then the LZO1X blocks
    [-N:]     footer = copy of bytes [8:header] + 11 more bytes, never touched

In bytecode a Unicode string constant is token 0x34 followed by zero-terminated UTF-16.  It is
replaced *with the same number of bytes* so no code offset moves: token 0x1F (ANSI string constant),
the English text, a zero byte, then 0x0B (EX_Nothing, an empty statement) as filler when the constant
ends a statement, or the English padded with spaces when it sits inside an expression.  Only the
blocks that change are recompressed; every chunk keeps its place and span in the file (a smaller
chunk is zero-padded), because the opaque header holds the chunk table.  A replacement that does
not fit, or a chunk that would grow, is refused, never guessed.

A package that is not compressed (v155 UTGame.u: the protected header is followed straight by the
UE3 package) holds its Chinese text as serialized string defaults instead, e.g. the chat channel tags
"[系统]", "[大厅]" in the chat manager's defaults. A Unicode FString is a negative int32 length
(characters + 1) followed by zero-terminated UTF-16; it is replaced in place by an ANSI FString of the
*same byte size*: positive length, the English padded with trailing spaces, a zero byte. The
property and array sizes around it therefore stay valid. Only text between the header and the
mirrored footer is touched, and only exact FString runs are matched.

An uncompressed package can also hold string constants in its bytecode, e.g. UTGame.u's
TGOnlineClient.GetPVESubNameByIndex, which names the in-room difficulty with

    return "冒险";   (or "活动" on event maps and World Boss)

Those are listed apart, under "code" in overrides/script-strings.json, and replaced exactly like the
compressed case: token 0x34 + UTF-16 becomes 0x1F + ASCII + zero, padded with 0x0B (EX_Nothing), so
the bytecode keeps its size and every jump offset.

A compressed package can hold a string default too, e.g. Engine.u's "screenshot saved" notice. Those are
listed under "defaults" and replaced like the uncompressed ones, by an ANSI FString of the same byte size.

A constant that opens a string join, such as the Depot item cards' kit badge in TGameGfxUI.u

    "[背包" $ string(N) $ "]"      (shown as [背包1], centred on the badge)

cannot simply be padded with spaces, because the padding would show between the label and the
number. Those are listed under "wrapped" in overrides/script-strings.json together with the ASCII
constant that closes the join: both are rewritten at once and the bytes between them (the number
expression, kept byte for byte) move to make room, so the spare space can go after the closing text
instead. The run from the opening constant to the end of the closing one keeps its length, so no jump
offset or skip count outside it changes; the closing constant must follow within 64 bytes and sit
inside an expression, and anything else is refused.
"""
import struct

import lzo1x

TAGS = (0x3E27A8FF, 0x3E27A900)
CHUNK_TAG = 0x9E2A83C1
EX_UNICODE_STRING = 0x34
EX_STRING = 0x1F
EX_NOTHING = 0x0B


class Unsupported(ValueError):
    pass


def chunks(data):
    """-> list of chunks: {off, span, block_size, blocks: [(file offset, compressed, uncompressed)]}."""
    if len(data) < 16 or struct.unpack_from("<I", data, 0)[0] not in TAGS:
        raise Unsupported("not a Tencent protected package")
    at = struct.unpack_from("<I", data, 4)[0]
    if not 8 <= at < len(data):
        raise Unsupported("implausible header size")
    foot = len(data) - (at - 8 + 11)
    if foot <= at or bytes(data[8:at]) != bytes(data[foot:foot + at - 8]):
        raise Unsupported("footer does not mirror the header; unknown layout")
    out = []
    while at < foot:
        if data[at] == 0:          # zero padding left after a chunk that this tool shrank
            at += 1
            continue
        if at + 16 > foot:
            raise Unsupported("truncated chunk header")
        tag, bs, cs, us = struct.unpack_from("<4I", data, at)
        if tag != CHUNK_TAG or not bs or not us:
            raise Unsupported("expected a compressed chunk at %d" % at)
        p, sizes, total = at + 16, [], 0
        while total < us:
            if p + 8 > foot:
                raise Unsupported("truncated block table")
            bc, bu = struct.unpack_from("<II", data, p)
            if not bc or not bu or bu > bs:
                raise Unsupported("bad block sizes in chunk at %d" % at)
            sizes.append((bc, bu))
            total += bu
            p += 8
        if total != us or sum(c for c, _ in sizes) != cs:
            raise Unsupported("chunk sizes do not add up at %d" % at)
        blocks = []
        for bc, bu in sizes:
            blocks.append((p, bc, bu))
            p += bc
        if p > foot:
            raise Unsupported("chunk overruns the file")
        out.append({"off": at, "span": p - at, "block_size": bs, "blocks": blocks})
        at = p
    if not out:
        raise Unsupported("no compressed chunks")
    return out


def decompress(data, table=None):
    table = chunks(data) if table is None else table
    out = bytearray()
    for c in table:
        for p, bc, bu in c["blocks"]:
            out += lzo1x.decompress(data[p:p + bc], bu)
    return bytes(out)


# Tokens that can only start a new statement.  EX_Nothing filler is safe only in front of one of these
# (the constant ended a statement, e.g. ``X = "..."``).  Inside an expression, such as a function
# argument (``SetString("PowerLabel", "...")`` is followed by EX_EndFunctionParms 0x16), the VM would run
# the filler as extra arguments and then loop forever on 0x16, so there the English is padded with spaces.
STATEMENT_START = frozenset((0x0F, 0x04, 0x06, 0x07, 0x0B, 0x53))
FOLLOWED_WITHIN = 48


def encode(source, english, statement_follows=True):
    """Old and new byte runs of one string constant (same length)."""
    old = bytes([EX_UNICODE_STRING]) + source.encode("utf-16-le") + b"\0\0"
    if not english or not all(0x20 <= ord(ch) < 0x7F for ch in english):
        raise Unsupported("replacement must be printable ASCII: %r" % english)
    new = bytes([EX_STRING]) + english.encode("ascii") + b"\0"
    if len(new) > len(old):
        raise Unsupported("%r is too long for %r (at most %d characters)" % (english, source, len(old) - 3))
    if statement_follows:
        return old, new + bytes([EX_NOTHING]) * (len(old) - len(new))
    return old, bytes([EX_STRING]) + english.ljust(len(old) - 2).encode("ascii") + b"\0"


def encode_wrapped(source, english, close, close_english, middle):
    """Old and new byte runs of open constant + middle + close constant (same total length)."""
    for text in (english, close_english):
        if not text or not all(0x20 <= ord(ch) < 0x7F for ch in text):
            raise Unsupported("replacement must be printable ASCII: %r" % text)
    if not close or not all(0x20 <= ord(ch) < 0x7F for ch in close):
        raise Unsupported("closing constant must be ASCII: %r" % close)
    old = (bytes([EX_UNICODE_STRING]) + source.encode("utf-16-le") + b"\0\0" + middle
           + bytes([EX_STRING]) + close.encode("ascii") + b"\0")
    new = (bytes([EX_STRING]) + english.encode("ascii") + b"\0" + middle
           + bytes([EX_STRING]) + close_english.encode("ascii") + b"\0")
    if len(new) != len(old):
        raise Unsupported("%r + %r must together be %d characters to replace %r ... %r (got %d)"
                          % (english, close_english, len(source) * 2 + 1 + len(close),
                             source, close, len(english) + len(close_english)))
    return old, new


def encode_fstring(source, english):
    """Old and new byte runs of one serialized string default (same length; English space-padded)."""
    old = struct.pack("<i", -(len(source) + 1)) + source.encode("utf-16-le") + b"\0\0"
    if not english or not all(0x20 <= ord(ch) < 0x7F for ch in english):
        raise Unsupported("replacement must be printable ASCII: %r" % english)
    size = len(old) - 4
    if len(english) + 1 > size:
        raise Unsupported("%r is too long for %r (at most %d characters)" % (english, source, size - 1))
    new = struct.pack("<i", size) + english.ljust(size - 1).encode("ascii") + b"\0"
    return old, new


def compressed(data):
    """True for a protected header followed by UE3 compressed chunks, False for a plain package."""
    if len(data) < 16 or struct.unpack_from("<I", data, 0)[0] not in TAGS:
        raise Unsupported("not a Tencent protected package")
    at = struct.unpack_from("<I", data, 4)[0]
    if not 8 <= at < len(data) - 4:
        raise Unsupported("implausible header size")
    return struct.unpack_from("<I", data, at)[0] == CHUNK_TAG


def patch_plain(data, table_, code=None):
    """String defaults (table_) and bytecode string constants (code) in an uncompressed protected
    package. -> (new bytes, {source: count})."""
    at = struct.unpack_from("<I", data, 4)[0]
    foot = len(data) - (at - 8 + 11)
    if foot <= at or bytes(data[8:at]) != bytes(data[foot:foot + at - 8]):
        raise Unsupported("footer does not mirror the header; unknown layout")
    out, counts = bytearray(data), {}
    runs = [(source, *encode_fstring(source, english)) for source, english in table_.items()]
    runs += [(source, *encode(source, english)) for source, english in (code or {}).items()]
    if len({source for source, _, _ in runs}) != len(runs):
        raise Unsupported("a source is listed both as a string default and as a code constant")
    for source, old, new in runs:
        n, pos = 0, out.find(old, at, foot)
        while pos >= 0:
            out[pos:pos + len(old)] = new
            n += 1
            pos = out.find(old, pos + len(new), foot)
        counts[source] = n
    if len(out) != len(data) or out[:at] != data[:at] or out[foot:] != data[foot:]:
        raise Unsupported("patched package changed outside the package body")
    return bytes(out), counts


def patch(data, table_, code=None, wrapped=None, defaults=None, followed=None):
    """table_: {Chinese source: English}.  -> (new bytes, {source: count replaced}).

    code: bytecode constants of an uncompressed package (in a compressed one table_ already holds them).
    wrapped: {Chinese source: {"english", "close", "close_english"}}, constants that open a string join
    in a compressed package (see the module notes).
    defaults: {Chinese source: English}, serialized string defaults of a compressed package.
    followed: {Chinese source: {"english", "by"}}, constants of a compressed package replaced only where
    the ASCII constant "by" comes within FOLLOWED_WITHIN bytes after them, for a word the script uses in
    other places that must stay as they are (the unit of the room's respawn times)."""
    if not compressed(data):
        if wrapped or followed:
            raise Unsupported("wrapped and followed constants are listed only for compressed packages")
        if defaults:
            raise Unsupported("an uncompressed package lists its string defaults with its other strings")
        return patch_plain(data, table_, code)
    if code:
        raise Unsupported("code constants are listed only for uncompressed packages")
    wrapped = wrapped or {}
    if set(wrapped) & set(table_):
        raise Unsupported("a source is listed both as a plain and as a wrapped constant")
    followed = followed or {}
    if set(followed) & (set(table_) | set(wrapped)):
        raise Unsupported("a source is listed both as a followed and as another constant")
    table = chunks(data)
    plain = bytearray(decompress(data, table))
    original = bytes(plain)
    counts = {}
    for source, english in table_.items():
        old, _ = encode(source, english)
        n, at = 0, plain.find(old)
        while at >= 0:
            end = at + len(old)
            _, new = encode(source, english, end < len(plain) and plain[end] in STATEMENT_START)
            plain[at:end] = new
            n += 1
            at = plain.find(old, at + len(new))
        counts[source] = n
    for source, row in followed.items():
        old, _ = encode(source, row["english"])
        mark = bytes([EX_STRING]) + row["by"].encode("ascii") + b"\0"
        n, at = 0, plain.find(old)
        while at >= 0:
            end = at + len(old)
            if plain.find(mark, end, end + FOLLOWED_WITHIN) >= 0:
                _, new = encode(source, row["english"], end < len(plain) and plain[end] in STATEMENT_START)
                plain[at:end] = new
                n += 1
            at = plain.find(old, end)
        counts[source] = n
    for source, row in wrapped.items():
        head = bytes([EX_UNICODE_STRING]) + source.encode("utf-16-le") + b"\0\0"
        tail = bytes([EX_STRING]) + row["close"].encode("ascii") + b"\0"
        n, at = 0, plain.find(head)
        while at >= 0:
            stop = plain.find(tail, at + len(head), at + len(head) + 64 + len(tail))
            if stop < 0:
                raise Unsupported("no %r closes the join after %r at %d" % (row["close"], source, at))
            end = stop + len(tail)
            if end >= len(plain) or plain[end] in STATEMENT_START:
                raise Unsupported("the join opened by %r at %d is not inside an expression" % (source, at))
            old, new = encode_wrapped(source, row["english"], row["close"], row["close_english"],
                                      bytes(plain[at + len(head):stop]))
            assert bytes(plain[at:end]) == old
            plain[at:end] = new
            n += 1
            at = plain.find(head, at + len(new))
        counts[source] = n
    for source, english in (defaults or {}).items():
        old, new = encode_fstring(source, english)
        n, at = 0, plain.find(old)
        while at >= 0:
            plain[at:at + len(old)] = new
            n += 1
            at = plain.find(old, at + len(new))
        counts[source] = n
    if plain == original:
        return bytes(data), counts
    out = bytearray(data)
    u = 0
    for c in table:
        start, changed, sizes, blobs = u, False, [], []
        for p, bc, bu in c["blocks"]:
            piece = bytes(plain[u:u + bu])
            if piece != original[u:u + bu]:
                blob, changed = lzo1x.compress(piece), True
                if lzo1x.decompress(blob, bu) != piece:
                    raise Unsupported("recompressed block does not read back")
            else:
                blob = bytes(data[p:p + bc])
            sizes.append((len(blob), bu))
            blobs.append(blob)
            u += bu
        if not changed:
            continue
        body = struct.pack("<4I", CHUNK_TAG, c["block_size"], sum(s for s, _ in sizes), u - start)
        body += b"".join(struct.pack("<II", *s) for s in sizes) + b"".join(blobs)
        if len(body) > c["span"]:
            raise Unsupported("chunk at %d would grow (%d > %d bytes)" % (c["off"], len(body), c["span"]))
        out[c["off"]:c["off"] + c["span"]] = body + bytes(c["span"] - len(body))
    new = bytes(out)
    if len(new) != len(data) or decompress(new) != bytes(plain):
        raise Unsupported("patched package does not read back")
    return new, counts


def strings_for(rel, root=None, section="files"):
    import nzqq_tr as tr

    data = tr.load((root or tr.ROOT) / "overrides" / "script-strings.json")
    return data.get(section, {}).get(rel, {})


def code_for(rel, root=None):
    """Bytecode string constants of an uncompressed package ("code" in script-strings.json)."""
    return strings_for(rel, root, "code")


def wrapped_for(rel, root=None):
    """Constants that open a string join, with the constant that closes it ("wrapped")."""
    return strings_for(rel, root, "wrapped")


def followed_for(rel, root=None):
    """Constants replaced only in front of a named ASCII constant ("followed" in script-strings.json)."""
    return strings_for(rel, root, "followed")


def defaults_for(rel, root=None):
    """String defaults of a compressed package ("defaults" in script-strings.json)."""
    return strings_for(rel, root, "defaults")


def install(game, version, backup_root, apply=True):
    """Patch the script packages listed in versions/<v>/script-manifest.json (backed up, undone by uninstall)."""
    import loading_install
    import nzqq_tr as tr

    manifest = tr.ROOT / "versions" / version / "script-manifest.json"

    def build(rel, raw):
        table, code, wrapped, defaults = strings_for(rel), code_for(rel), wrapped_for(rel), defaults_for(rel)
        followed = followed_for(rel)
        new, counts = patch(raw, table, code, wrapped, defaults, followed)
        missing = [s for s, n in counts.items() if n == 0]
        if missing:
            raise Unsupported("not found in %s: %s" % (rel, ", ".join(missing)))
        rows = {**wrapped, **followed}
        return new, sorted({**table, **code, **defaults, **{s: r["english"] for s, r in rows.items()}})

    return loading_install.install(game, version, backup_root, apply=apply, builder=build,
                                   check_fonts=False, manifest_file=manifest)
