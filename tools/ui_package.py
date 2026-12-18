"""Text-only patching of GFX movies stored in Tencent protected UI packages.

Per export: the movie sits in a tagged byte-array property
    ... [size = L + 4][array index = 0][count = L][movie bytes (L)] ...
Only that triple and the movie are rewritten; the export table entry
(size/offset) is updated by upk_protected.rebuild.  Anything that does not
match this exact pattern is left untouched and reported.
"""
import struct

import gfx_writer
import upk_protected

MAGICS = (b"GFX", b"CFX", b"FWS", b"CWS")


def find_movies(payload):
    """Yield (pos_of_size_field, movie_start, length) for validated movie properties."""
    start = 12
    while start < len(payload):
        hits = [i for i in (payload.find(m, start) for m in MAGICS) if i >= 0]
        if not hits:
            return
        g = min(hits)
        start = g + 1
        if g < 12 or not 6 <= payload[g + 3] <= 20:
            continue
        size, idx, count = struct.unpack_from("<iii", payload, g - 12)
        if idx != 0 or size != count + 4 or count < 16 or g + count > len(payload):
            continue
        if payload[g:g + 3] in (b"GFX", b"FWS") and struct.unpack_from("<I", payload, g + 4)[0] != count:
            continue
        yield g - 12, g, count


def patch_payload(payload, translate):
    """Return (new_payload, Edits-list, notes).  notes: refusals."""
    out, last, edits, notes = bytearray(), 0, [], []
    for pos, g, count in find_movies(payload):
        if g < last:
            continue
        movie = payload[g:g + count]
        try:
            new, ed = gfx_writer.edit_movie(movie, translate)
        except gfx_writer.Refused as e:
            notes.append(str(e)); continue
        except (ValueError, struct.error) as e:
            notes.append("unparsed movie: %s" % e); continue
        edits.append(ed)
        if new == movie:
            continue
        out += payload[last:pos] + struct.pack("<iii", len(new) + 4, 0, len(new)) + new
        last = g + count
    if not out and not last:
        return payload, edits, notes
    return bytes(out) + payload[last:], edits, notes


def patch_package(raw, translate):
    """Return (new_raw, report).  new_raw == raw when nothing changed."""
    pkg = upk_protected.parse(raw)
    repl, report = {}, {"exports": [], "notes": []}
    for e in pkg.exports:
        if not e["size"]:
            continue
        payload = bytes(raw[e["offset"]:e["offset"] + e["size"]])
        if not any(m in payload for m in MAGICS):
            continue
        # A movie may carry its own short labels (overrides/ui-movie-short.json).
        movie_translate = translate.for_movie(e["name"]) if hasattr(translate, "for_movie") else translate
        new, edits, notes = patch_payload(payload, movie_translate)
        for n in notes:
            report["notes"].append({"export": e["name"], "note": n})
        done = [d for ed in edits for d in ed.done]
        skipped = [d for ed in edits for d in ed.skipped]
        if new != payload:
            repl[e["index"]] = new
        seen = sorted({t for ed in edits for t in ed.seen})
        report["exports"].append({"export": e["name"], "index": e["index"], "edits": done, "skipped": skipped,
                                  "seen": seen})
    if not repl:
        return bytes(raw), report
    return upk_protected.rebuild(raw, repl), report
