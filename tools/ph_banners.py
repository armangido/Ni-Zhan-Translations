"""Mission success and fail banners made from Assault Fire PH's own pictures, read from the player's copy of
that game when update.bat runs.  Nothing from Assault Fire PH is kept in this repo.

The result screen is an animation, so its pictures and its particle systems are copied together
("animations", see ph_effects.py).  Everything else is a single picture.

overrides/ph-banners.json lists the PH pictures used ("sources", each pinned by its hash) and, per Ni Zhan
package, what goes into which texture:
  "copy"                    PH has the same picture in English: taken as it is
  "scale"/"anchor"/"centre" PH's picture scaled so that its point "anchor" lands on "centre"
  "style"                   PH's two-line "MISSION / FAILED!" set on one line, where the Chinese line was.
                            "solid" is PH's art, "outline" and "blur" are the flashes the game plays over it,
                            "white" is plain lettering; "piece" 0-3 is one animated frame's share of the line.
                            Without "centre" and "size" it goes where the lettering is now.
The pictures are applied after the ones drawn by match_banners.  Without PH (or with a PH whose pictures are
not the expected ones) those stay."""
import hashlib

import description_cards
import match_banners
import nzqq_tr as tr
import ph_effects
import ph_folder
import ue3_texture as texture
import ue3_texture_write as writer
import ui_texture_captions as captions
import upk_protected

DATA = "ph-banners.json"
MARGIN = 20            # room for the glow around the line while it is put together
_CACHE = {}


def table():
    path = tr.ROOT / "overrides" / DATA
    return tr.load(path) if path.is_file() else {"sources": {}, "packages": {}}


def folder():
    """The folder of the player's Assault Fire PH that holds CookedPC, or None."""
    return ph_folder.find()


def fingerprint():
    """Changes when the PH copy appears, goes or changes, so update.bat redraws the pictures."""
    base = folder()
    if base is None:
        return b""
    h = hashlib.sha256(b"ph-banners\0")
    for rel in sorted({s["package"] for s in table()["sources"].values()} | {spec.get("package", rel) for rel, systems in table().get("animations", {}).items()
                                                                 for spec in systems.values()}):
        if (base / rel).is_file():
            stat = (base / rel).stat()
            h.update(("%s %d %d\n" % (rel, stat.st_size, stat.st_mtime_ns)).encode())
    return h.digest()


def _texture_exports(data, pkg):
    for e in pkg.exports:
        c = e["class_index"]
        if c < 0 and pkg.imports[-c - 1]["name"] == "Texture2D" and e["size"]:
            outer = pkg.exports[e["outer"] - 1]["name"] if e["outer"] > 0 else ""
            yield "%s.%s" % (outer, e["name"]), e


def source(base, spec):
    """-> {"image", "raw", "fmt"} of one PH picture, or None when it is not there or not the expected one."""
    path = base / spec["package"]
    key = (str(path), spec["name"])
    if key not in _CACHE:
        found = None
        if path.is_file():
            from PIL import Image
            data = path.read_bytes()
            pkg = upk_protected.parse(data)
            for name, e in _texture_exports(data, pkg):
                if name == spec["name"]:
                    original = texture.read_texture(data, pkg, e)
                    w, h, raw = original["mips"][0]
                    if match_banners.key(raw) == spec["key"]:
                        fmt = original["format"]
                        found = {"image": Image.frombytes("RGBA", (w, h), bytes(texture.decode_dxt(raw, w, h, fmt))),
                                 "raw": raw, "fmt": fmt}
                    break
        _CACHE[key] = found
    return _CACHE[key]


def summary():
    """What update.bat says about these banners."""
    base = folder()
    if base is None:
        return ("Mission banners: Assault Fire PH was not found (D:\\AssaultFirePH - Copy), so the translation's "
                "own English banners were used.")
    try:
        sources = table()["sources"]
        missing = sorted(name for name, spec in sources.items() if source(base, spec) is None)
    except (OSError, ValueError) as e:
        return "Mission banners: Assault Fire PH could not be read (%s)." % str(e)[:80]
    if missing:
        return ("Mission banners: %d of %d pictures in this Assault Fire PH are missing or different, so the "
                "banners that need them were not taken from it." % (len(missing), len(sources)))
    return "Mission banners: taken from your Assault Fire PH."


# ---------- the line ----------

def face(image, threshold=150):
    """The light letter faces, without their edge and glow."""
    from PIL import ImageChops
    return ImageChops.multiply(image.convert("L").point(lambda v: 255 if v > threshold else 0),
                               image.getchannel("A").point(lambda v: 255 if v > 128 else 0))


def letters_only(image):
    """Solid letter shapes: the light faces, their darker patches (orange rust) where the faces surround them,
    and the small holes left filled."""
    from PIL import ImageChops, ImageFilter
    light = face(image)
    near = light.filter(ImageFilter.MaxFilter(5)).filter(ImageFilter.MinFilter(5))
    return fill_specks(ImageChops.lighter(light, ImageChops.multiply(near, face(image, 110))))


def fill_specks(mask, largest=60):
    """Fill the holes of up to `largest` pixels in the letters (PH's art is speckled); the holes of an O stay."""
    w, h = mask.size
    pixels = bytearray(mask.tobytes())
    seen = bytearray(w * h)
    for start in range(w * h):
        if pixels[start] or seen[start]:
            continue
        seen[start] = 1
        hole, todo = [start], [start]
        while todo:
            at = todo.pop()
            x = at % w
            for near in (at - w, at + w, at - 1 if x else -1, at + 1 if x < w - 1 else -1):
                if 0 <= near < w * h and not pixels[near] and not seen[near]:
                    seen[near] = 1
                    hole.append(near)
                    todo.append(near)
        if len(hole) <= largest:
            for at in hole:
                pixels[at] = 255
    from PIL import Image
    return Image.frombytes("L", (w, h), bytes(pixels))


def one_line(art, split, cuts):
    """PH's two lines side by side on one baseline -> (picture, where the four animated pieces start and end)."""
    from PIL import Image

    top, bottom = art.crop((0, 0, art.width, split)), art.crop((0, split, art.width, art.height))
    a, b = face(top).getbbox(), face(bottom).getbbox()
    if not a or not b:
        raise ValueError("no lettering found")
    height = max(a[3] - a[1], b[3] - b[1])
    gap = round(height * 0.4)
    width = (a[2] - a[0]) + gap + (b[2] - b[0])
    line = Image.new("RGBA", (width + 2 * MARGIN, height + 2 * MARGIN), (0, 0, 0, 0))
    offsets = []
    for part, box, x in ((top, a, MARGIN), (bottom, b, MARGIN + (a[2] - a[0]) + gap)):
        dx, dy = x - box[0], MARGIN + height - box[3]
        layer = Image.new("RGBA", line.size, (0, 0, 0, 0))
        layer.paste(part, (dx, dy))
        line.alpha_composite(layer)
        offsets.append(dx)
    middle = MARGIN + (a[2] - a[0]) + gap // 2
    return line, [0, offsets[0] + cuts[0], middle, offsets[1] + cuts[1], line.width]


def lettering(art, spec, ref, size, current):
    """-> the RGBA picture of a "style" entry."""
    from PIL import Image

    line, edges = one_line(art, ref["split"], ref["cuts"])
    style = spec["style"]
    if "centre" in spec:
        (cx, cy), (room_w, room_h) = spec["centre"], spec["size"]
    else:
        box = current.getchannel("A").point(lambda v: 255 if v > 40 else 0).getbbox()
        if not box:
            raise ValueError("empty picture")
        cx, cy = (box[0] + box[2]) / 2, (box[1] + box[3]) / 2
        room_w, room_h = box[2] - box[0], min((box[3] - box[1]) * 1.3, size[1])
    scale = min(room_w / (line.width - 2 * MARGIN), room_h / (line.height - 2 * MARGIN))
    if style != "solid":
        # the letters alone, their specks closed at full size (closing them after scaling would shut the letters)
        letters = letters_only(line)
        line = Image.new("RGBA", line.size, (255, 255, 255, 0))
        line.putalpha(letters)
    tall = spec.get("tall", 1)     # for a quad the game draws wider than its picture
    scaled = line.resize((max(round(line.width * scale), 1), max(round(line.height * scale * tall), 1)), Image.LANCZOS)
    x, y = round(cx - scaled.width / 2), round(cy - scaled.height / 2)
    whole = Image.new("RGBA", size, (0, 0, 0, 0))
    whole.paste(scaled, (x, y))
    piece = spec.get("piece")
    if piece is not None:
        left, right = (max(x + round(edges[i] * scale), 0) for i in (piece, piece + 1))
        cut = Image.new("RGBA", size, (0, 0, 0, 0))
        cut.paste(whole.crop((left, 0, right, size[1])), (left, 0))
        whole = cut
    if style == "solid":
        return whole
    mask = whole.getchannel("A")
    if style == "white":
        out = Image.new("RGBA", size, (255, 255, 255, 255))
        out.putalpha(mask)
        return out
    out = Image.new("RGBA", size, (0, 0, 0, 0))
    description_cards._finish(out, {"style": style}, mask, None)
    return out


def placed(art, spec, size):
    from PIL import Image

    scale = spec["scale"]
    scaled = art.resize((round(art.width * scale), round(art.height * scale)), Image.LANCZOS)
    out = Image.new("RGBA", size, (0, 0, 0, 0))
    out.paste(scaled, tuple(round(c - a * scale) for c, a in zip(spec["centre"], spec["anchor"])))
    return out


def _draw(data, wanted, base, report=None):
    """-> (the package with each {texture name: spec} drawn from PH, how many were done)."""
    from PIL import Image, ImageChops

    sources = table()["sources"]
    pkg = upk_protected.parse(data)
    replaced, written, end, done = {}, {}, pkg.data_end, 0
    for name, e in sorted(_texture_exports(data, pkg), key=lambda item: item[1]["index"]):
        spec = wanted.get(name)
        if spec is None:
            continue
        try:
            ref = sources[spec["source"]]
            ph = source(base, ref)
            if ph is None:
                raise ValueError("its Assault Fire PH picture is missing or different")
            original = texture.read_texture(data, pkg, e)
            w, h, raw = original["mips"][0]
            fmt = original["format"]
            if fmt not in ("PF_DXT5", "PF_DXT1"):
                raise ValueError("unexpected picture format")
            before = Image.frombytes("RGBA", (w, h), bytes(texture.decode_dxt(raw, w, h, fmt)))
            if (spec.get("copy") or spec.get("stretch")) and ph["fmt"] == fmt and ph["image"].size == (w, h):
                changed = ph["raw"]                  # as it is, so nothing is lost
            else:
                if spec.get("stretch"):              # the game stretches the picture over its quad anyway
                    after = ph["image"].resize((w, h), Image.LANCZOS)
                elif spec.get("copy"):
                    if ph["image"].size != (w, h):
                        raise ValueError("Assault Fire PH's picture has another size")
                    after = ph["image"]
                elif "style" in spec:
                    after = lettering(ph["image"], spec, ref, (w, h), before)
                else:
                    after = placed(ph["image"], spec, (w, h))
                box = ImageChops.difference(before, after).getbbox(alpha_only=False)
                if not box:
                    done += 1
                    continue
                changed = captions._blocks(raw, w, h, fmt, after.tobytes(), box)
            lower = texture.decode_dxt(changed, w, h, fmt) if len(original["mips"]) > 1 else None
            blob = writer.build_export(data, pkg, e, lower, w, h, e["offset"], base_dxt5=changed, fmt=fmt)
            if len(blob) > e["size"]:
                blob = writer.build_export(data, pkg, e, lower, w, h, end, base_dxt5=changed, fmt=fmt)
                end += len(blob)
        except Exception as error:  # noqa: BLE001 - that picture keeps the drawn English, the others still install
            if report is not None:
                report.append("%s: %s" % (name, str(error)[:60]))
            continue
        done += 1
        replaced[e["index"]] = blob
        written[e["index"]] = (w, h, changed)
    if not replaced:
        return data, done
    new = upk_protected.rebuild(data, replaced)
    parsed = upk_protected.parse(new)
    for e in parsed.exports:
        if e["index"] in written and texture.read_texture(new, parsed, e)["mips"][0] != written[e["index"]]:
            raise ValueError(e["name"] + ": texture read-back failed")
    return new, done


def animate(data, ph_data, system, spec, base):
    """-> the package with `system` playing as PH's does: PH's art in the named textures, PH's emitters."""
    pictures = {name: {"source": key, "stretch": True} for name, key in spec.get("pictures", {}).items()}
    new = data
    if pictures:
        problems = []
        new, done = _draw(data, pictures, base, problems)
        if problems or done != len(pictures):
            raise ValueError(problems[0] if problems else "a picture of it is missing")
    new = ph_effects.copy_systems(new, ph_data, {system: spec})
    if not ph_effects.plays_as_ph(new, ph_data, system, spec):
        raise ValueError("it did not read back as Assault Fire PH's")
    if "lifetime" in spec:          # a screen PH does not have: the words leave when the grade lands, as before
        drawn = {spec["materials"].get(name, name) for name in spec["bring"]}
        new = ph_effects.set_lifetime(new, system, drawn, spec["lifetime"])
    return new


def apply(data, rel, report=None, base=None):
    """-> the package with its listed banners taken from PH (the same bytes when there is nothing to do)."""
    wanted = table()["packages"].get(rel, {})
    animations = table().get("animations", {}).get(rel, {})
    base = base or folder()
    if not (wanted or animations) or base is None:
        return data
    if wanted:
        data, _done = _draw(data, wanted, base, report)
    for system, spec in sorted(animations.items()):
        try:
            ph_data = (base / spec.get("package", rel)).read_bytes()
            data = animate(data, ph_data, system, spec, base)
        except Exception as error:  # noqa: BLE001 - this result keeps the drawn English, the rest still installs
            if report is not None:
                report.append("%s: %s" % (system, str(error)[:80]))
    return data
