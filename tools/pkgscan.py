"""Strictly read-only scanner for Chinese strings in UE3 packages and Scaleform movies.

Limits (by design, never guessed):
* UE3 headers are parsed best effort (Tencent builds may differ).  If the tag,
  header, or compression flags do not validate, the file is reported
  "unreadable" with a reason, or "partial" (raw scan only) when only the
  name/export tables fail validation.
* Strings inside serialized exports are found by a raw UTF-16LE / UTF-8 /
  GB18030 scan and attributed to an export only by byte range.
* DefineText/DefineText2 use glyph indices and are counted, not decoded.
* Constant pools of AS1/2 (DoAction/DoInitAction) and AVM2 (DoABC) are read;
  everything else falls back to the raw scan.
* Compressed UE3 packages (chunked) are never decompressed or scanned.
"""
import mmap
import re
import struct
import zlib

import gfx_readonly as gfx
import upk_protected
from formats import ini

PKG_TAG = 0x9E2A83C1
HAN_CLASS = "㐀-鿿豈-﫿"
U16 = re.compile(rb"(?:(?:[\x20-\x7e]\x00)|(?:[\x00-\xff][\x34-\x9f\xf9\xfa])|(?:[\x00-\xff][\x30\xff])){2,}")
U8 = re.compile(rb"(?:[\x20-\x7e]|[\xe3-\xe9][\x80-\xbf]{2}|\xef[\xbc-\xbf][\x80-\xbf]|\xe2[\x80-\x82][\x80-\xbf])+")
GB = re.compile(rb"(?:[\x20-\x7e]|[\x81-\xfe][\x40-\x7e\x80-\xfe]){3,}")
MAGICS = (b"FWS", b"CWS", b"GFX", b"CFX")


def has_han(text):
    return bool(ini.HAN.search(text))


def raw_scan(data, base=0):
    """Yield (offset, encoding, text) for runs containing CJK; overlaps removed."""
    hits = []
    for m in U16.finditer(data):
        raw = m.group()
        raw = raw[:len(raw) // 2 * 2]
        pairs = [raw[i:i + 2] for i in range(0, len(raw), 2)]
        # Misaligned reads of ASCII ("v\0", "ar") give pairs with a zero or printable low and printable high byte.
        bad = sum(1 for q in pairs if (q[1] > 0x7e and q[0] == 0) or (0x20 <= q[0] <= 0x7e and 0x20 <= q[1] <= 0x7e))
        if bad * 3 > len(pairs):
            continue
        try:
            t = raw.decode("utf-16-le")
        except UnicodeDecodeError:
            continue
        if has_han(t):
            hits.append((m.start(), "utf-16le", t, len(raw)))
    for m in U8.finditer(data):
        try:
            t = m.group().decode("utf-8")
        except UnicodeDecodeError:
            continue
        if has_han(t):
            hits.append((m.start(), "utf-8", t, m.end() - m.start()))
    # UTF-8 runs win over overlapping UTF-16 interpretations (UTF-16 CJK rarely forms valid UTF-8).
    out, taken = [], []
    for enc_pref in ("utf-8", "utf-16le"):
        for off, enc, t, n in sorted(h for h in hits if h[1] == enc_pref):
            if not any(off < b and a < off + n for a, b in taken):
                taken.append((off, off + n)); out.append((base + off, enc, t))
    out.sort()
    covered = [(o - base, o - base + (len(t) * 2 if e == "utf-16le" else len(t.encode("utf-8")))) for o, e, t in out]
    for m in GB.finditer(data):
        s, e = m.start(), m.end()
        if any(s < b and a < e for a, b in covered):
            continue
        try:
            t = m.group().decode("gb18030")
        except UnicodeDecodeError:
            continue
        if len(re.findall("[" + HAN_CLASS + "]", t)) >= 3:
            out.append((base + s, "gb18030-heuristic", t))
    return sorted(out)


# ---------------------------------------------------------------- UE3 package
class Unreadable(Exception):
    pass


def _fstring(data, at):
    n = struct.unpack_from("<i", data, at)[0]; at += 4
    if n == 0:
        return "", at
    if n > 0:
        raw = bytes(data[at:at + n]).rstrip(b"\0")
        try:
            s = raw.decode("utf-8")
        except UnicodeDecodeError:
            s = raw.decode("latin-1")
        return s, at + n
    n = -n
    s = bytes(data[at:at + 2 * n]).decode("utf-16-le").rstrip("\0"); return s, at + 2 * n


def parse_package(data):
    """Return dict(names, name_range, exports) or raise Unreadable(reason)."""
    size = len(data)
    if size < 64:
        raise Unreadable("file too small for a package header")
    tag = struct.unpack_from("<I", data, 0)[0]
    if tag in upk_protected.TAGS:
        try:
            p = upk_protected.parse(data)
        except upk_protected.Unsupported as e:
            raise Unreadable("protected package not understood: %s" % e)
        return {"version": None, "licensee": None, "protected": True, "names": p.names,
                "name_range": p.name_range(), "notes": [],
                "exports": [(e["offset"], e["offset"] + e["size"], e["name"]) for e in p.exports if e["size"]]}
    if tag != PKG_TAG:
        raise Unreadable("no UE3 package tag (encrypted, byte-swapped or not a package)")
    try:
        ver, lic, _hdr = struct.unpack_from("<HHi", data, 4)
        _, at = _fstring(data, 12)
        flags, ncount, noff, ecount, eoff, icount, ioff, doff = struct.unpack_from("<I7i", data, at); at += 32
        if ver >= 584:
            at += 16
        at += 16
        gens = struct.unpack_from("<i", data, at)[0]; at += 4
        if not 0 <= gens < 1000:
            raise Unreadable("implausible generation count; header layout differs")
        at += 12 * gens + 8
        comp = struct.unpack_from("<I", data, at)[0]
    except (struct.error, UnicodeDecodeError):
        raise Unreadable("truncated or non-standard header")
    if comp:
        raise Unreadable("compressed package (CompressionFlags=%d); not decompressed" % comp)
    info = {"version": ver, "licensee": lic, "names": None, "exports": None, "name_range": None, "notes": []}
    try:
        if not (0 < ncount <= 2_000_000 and 0 < noff < size):
            raise ValueError("bad name table header")
        at, names = noff, []
        for _ in range(ncount):
            s, at = _fstring(data, at); at += 8; names.append(s)
        if at > size:
            raise ValueError("name table overruns file")
        info["names"], info["name_range"] = names, (noff, at)
    except (struct.error, UnicodeDecodeError, ValueError) as e:
        info["notes"].append("name table not validated: %s" % e)
        return info
    try:
        if not (0 <= ecount <= 5_000_000 and 0 <= eoff < size):
            raise ValueError("bad export table header")
        at, ex = eoff, []
        for _ in range(ecount):
            cls, sup, outer, nidx, nnum, arch = struct.unpack_from("<6i", data, at); at += 24
            at += 8
            ssize, soff = struct.unpack_from("<2i", data, at); at += 8
            at += 4
            n = struct.unpack_from("<i", data, at)[0]; at += 4
            if not 0 <= n < 10000:
                raise ValueError("implausible net object count")
            at += 4 * n + 16 + 4
            if not (0 <= nidx < ncount) or ssize < 0 or soff < 0 or soff + ssize > size:
                raise ValueError("export entry fails validation")
            ex.append((soff, soff + ssize, names[nidx] + ("_%d" % (nnum - 1) if nnum > 0 else "")))
        info["exports"] = ex
    except (struct.error, ValueError) as e:
        info["notes"].append("export table not validated: %s" % e)
    return info


def attribute(offset, info):
    if info is None:
        return None
    nr = info.get("name_range")
    if nr and nr[0] <= offset < nr[1]:
        return "<name-table>"
    for lo, hi, name in info.get("exports") or ():
        if lo <= offset < hi:
            return name
    return None


# ---------------------------------------------------------------- Scaleform
def decompress_movie(data):
    sig = bytes(data[:3])
    if sig in (b"FWS", b"GFX"):
        return bytes(data)
    if sig not in (b"CWS", b"CFX"):
        raise gfx.FormatError("unsupported movie signature")
    size = struct.unpack_from("<I", data, 4)[0]
    if not 8 <= size <= 256 * 1024 * 1024:
        raise gfx.FormatError("implausible decompressed size")
    d = zlib.decompressobj()
    try:
        body = d.decompress(bytes(data[8:]), size - 8 + 1)
    except zlib.error as e:
        raise gfx.FormatError("zlib error: %s" % e)
    if len(body) != size - 8:
        raise gfx.FormatError("decompressed length mismatch")
    return (b"GFX" if sig == b"CFX" else b"FWS") + bytes(data[3:8]) + body


def _actions(payload, skip=0):
    """Yield strings from AS1/2 ActionConstantPool and ActionPush."""
    at, end = skip, len(payload)
    while at < end:
        code = payload[at]; at += 1
        if code == 0:
            return
        if code < 0x80:
            continue
        if at + 2 > end:
            raise gfx.FormatError("truncated action")
        n = struct.unpack_from("<H", payload, at)[0]; at += 2
        body = payload[at:at + n]; at += n
        if len(body) != n:
            raise gfx.FormatError("action overruns tag")
        if code == 0x88:
            cnt = struct.unpack_from("<H", body, 0)[0]; p = 2
            for _ in range(cnt):
                e = body.find(b"\0", p)
                if e < 0:
                    raise gfx.FormatError("unterminated pool string")
                yield body[p:e]; p = e + 1
        elif code == 0x96:
            p = 0
            sizes = {1: 4, 2: 0, 3: 0, 4: 1, 5: 1, 6: 8, 7: 4, 8: 1, 9: 2}
            while p < n:
                t = body[p]; p += 1
                if t == 0:
                    e = body.find(b"\0", p)
                    if e < 0:
                        raise gfx.FormatError("unterminated push string")
                    yield body[p:e]; p = e + 1
                elif t in sizes:
                    p += sizes[t]
                else:
                    break


def _u30(b, at):
    v = 0
    for i in range(5):
        c = b[at]; at += 1
        v |= (c & 0x7F) << (7 * i)
        if not c & 0x80:
            return v, at
    raise gfx.FormatError("bad u30")


def _abc_strings(abc):
    at = 4
    n, at = _u30(abc, at)
    for _ in range(max(n - 1, 0)):
        _, at = _u30(abc, at)
    n, at = _u30(abc, at)
    for _ in range(max(n - 1, 0)):
        _, at = _u30(abc, at)
    n, at = _u30(abc, at)
    at += 8 * max(n - 1, 0)
    n, at = _u30(abc, at)
    for _ in range(max(n - 1, 0)):
        ln, at = _u30(abc, at)
        if at + ln > len(abc):
            raise gfx.FormatError("ABC string overruns")
        yield abc[at:at + ln]; at += ln


def _decode(raw):
    for enc in ("utf-8", "gb18030"):
        try:
            return raw.decode(enc), enc
        except UnicodeDecodeError:
            pass
    return None, None


def scan_movie(data, scan_raw=True):
    """Return (rows, notes, partial_reason).  rows: dict(tag,id,offset,encoding,text)."""
    movie = decompress_movie(data)
    rows, notes, seen = [], {"undecoded_text_tags": 0}, set()
    reason = None
    names = {37: "DefineEditText", 12: "DoAction", 59: "DoInitAction", 82: "DoABC", 72: "DoABC", 11: "DefineText", 33: "DefineText2"}
    idx = 0
    try:
        for path, tag, payload in gfx.nested_tags(movie):
            idx += 1
            where = "/".join(str(x) for x in path) or "-"
            def add(tname, ident, text, enc):
                if has_han(text):
                    seen.add(text)
                    rows.append({"tag": tname, "id": ident, "tag_index": idx, "sprite_path": where, "offset": None, "encoding": enc, "text": text})
            if tag == 37:
                try:
                    e = gfx.edit_text(payload)
                    if e.initial_text:
                        add("DefineEditText", e.character_id, e.initial_text, "utf-8")
                except gfx.FormatError as ex:
                    notes.setdefault("bad_tags", []).append("DefineEditText #%d: %s" % (idx, ex))
            elif tag in (11, 33):
                notes["undecoded_text_tags"] += 1
            elif tag in (12, 59):
                try:
                    for raw in _actions(payload, 2 if tag == 59 else 0):
                        t, enc = _decode(raw)
                        if t:
                            add(names[tag] + "/constant", None, t, enc)
                except (gfx.FormatError, struct.error) as ex:
                    notes.setdefault("bad_tags", []).append("%s #%d: %s" % (names[tag], idx, ex))
            elif tag in (72, 82):
                try:
                    abc = payload
                    if tag == 82:
                        e = payload.find(b"\0", 4)
                        abc = payload[e + 1:]
                    for raw in _abc_strings(abc):
                        t, enc = _decode(raw)
                        if t:
                            add("DoABC/constant", None, t, enc)
                except (gfx.FormatError, IndexError, struct.error) as ex:
                    notes.setdefault("bad_tags", []).append("DoABC #%d: %s" % (idx, ex))
    except gfx.FormatError as ex:
        if idx == 0:
            raise
        reason = "tag stream stopped: %s" % ex
    for off, enc, text in (raw_scan(movie) if scan_raw else ()):
        if not any(text in s or s in text for s in seen):
            rows.append({"tag": "raw", "id": None, "tag_index": None, "sprite_path": None, "offset": off, "encoding": enc, "text": text})
    return rows, notes, reason


def find_embedded_movies(data):
    """Yield (offset, bytes_or_None, reason) for plausible movies inside a package."""
    for magic in MAGICS:
        start = 0
        while True:
            i = data.find(magic, start)
            if i < 0:
                break
            start = i + 1
            if i + 8 > len(data) or not 6 <= data[i + 3] <= 20:
                continue
            size = struct.unpack_from("<I", data, i + 4)[0]
            if not 16 <= size <= (len(data) - i) * 8:
                continue
            if magic in (b"FWS", b"GFX"):
                if i + size > len(data):
                    continue
                yield i, bytes(data[i:i + size]), None
            else:
                yield i, bytes(data[i:min(len(data), i + size)]), None


# ---------------------------------------------------------------- driver
def covered_sources(glossary, bindings):
    out = set(glossary)
    out.update(k[4] for k in bindings)
    return out


def state_of(text, known):
    return "covered" if text in known or text.strip() in known else "missing"


def scan_file(path, rel, known):
    """Return (file_report, string_rows)."""
    size = path.stat().st_size
    rep = {"file": rel, "size": size, "status": "ok", "reason": None, "kind": None}
    if size == 0:
        rep.update(status="unreadable", reason="empty file"); return rep, []
    with path.open("rb") as f, mmap.mmap(f.fileno(), 0, access=mmap.ACCESS_READ) as data:
        head = bytes(data[:4])
        rows = []
        if head[:3] in MAGICS:
            rep["kind"] = "movie"
            try:
                r, notes, reason = scan_movie(data)
            except gfx.FormatError as e:
                rep.update(status="unreadable", reason=str(e)); return rep, []
            rep["notes"] = notes
            if reason:
                rep.update(status="partial", reason=reason)
            rows = [dict(x, file=rel, package=None, export=None) for x in r]
        else:
            rep["kind"] = "package"
            try:
                info = parse_package(data)
            except Unreadable as e:
                rep.update(status="unreadable", reason=str(e)); return rep, []
            if info["names"] is None or info["exports"] is None:
                rep.update(status="partial", reason="; ".join(info["notes"]))
            # protected UI packages: payloads are binary UE3 objects (textures, meshes); a raw
            # scan only produces noise, the movies are read structurally below
            for off, enc, text in (() if info.get("protected") else raw_scan(data)):
                rows.append({"file": rel, "package": rel, "export": attribute(off, info), "tag": None, "id": None,
                             "tag_index": None, "sprite_path": None, "offset": off, "encoding": enc, "text": text})
            embedded = []
            if info.get("protected"):
                sources = ((lo + o, b, x) for lo, hi, _n in info["exports"]
                           for o, b, x in find_embedded_movies(data[lo:hi]))
            else:
                sources = find_embedded_movies(data)
            for off, blob, _ in sources:
                try:
                    r, notes, reason = scan_movie(blob)
                except gfx.FormatError as e:
                    embedded.append({"offset": off, "status": "unreadable", "reason": str(e)}); continue
                embedded.append({"offset": off, "status": "partial" if reason else "ok", "reason": reason, "notes": notes})
                for x in r:
                    rows.append(dict(x, file=rel, package=rel, export=attribute(off, info), offset=(x["offset"] or 0) + off,
                                     embedded_movie_offset=off))
            if embedded:
                rep["embedded_movies"] = embedded
    for r in rows:
        r["state"] = state_of(r["text"], known)
    return rep, rows


def scan_tree(root, patterns, known):
    files, strings, seen = [], [], set()
    for pat in patterns:
        for p in sorted(root.glob(pat)):
            if p.is_file() and not p.is_symlink() and p.resolve().is_relative_to(root) and p not in seen:
                seen.add(p)
                rep, rows = scan_file(p, p.relative_to(root).as_posix(), known)
                c = {"covered": sum(r["state"] == "covered" for r in rows), "missing": sum(r["state"] == "missing" for r in rows)}
                rep["counts"] = c
                files.append(rep); strings.extend(rows)
    summary = {"per_file": {f["file"]: dict(f["counts"], status=f["status"]) for f in files},
               "totals": {"files": len(files), "unreadable": sum(f["status"] == "unreadable" for f in files),
                          "partial": sum(f["status"] == "partial" for f in files),
                          "covered": sum(f["counts"]["covered"] for f in files),
                          "missing": sum(f["counts"]["missing"] for f in files)}}
    return {"files": files, "strings": strings, "summary": summary}
