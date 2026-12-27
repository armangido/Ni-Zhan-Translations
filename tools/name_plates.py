"""Paint English titles onto the achievement name plates (the player's title under their portrait).

Each title is a picture: AchiCardIcon_<card id> in CookedPC/UI/UI_TGAchievement.upk, once in the group
AchiCardIcons and once in AchiCardIconsInGame.  overrides/name-plates.json lists the English title per card
id.  The installer only patches the package when it is the listed original (ui-manifest.json), so no
per-texture hashes are kept.  All textures are replaced in one rebuild of the package."""
import json
import re
from pathlib import Path

import ue3_texture as texture
import ue3_texture_write as writer
import ui_texture_captions as captions
import upk_protected

TABLE = Path(__file__).resolve().parents[1] / "overrides" / "name-plates.json"
NAME = re.compile(r"AchiCardIcon_(\d+)$")
STUB = 100      # some names also have an empty stub export


def table():
    return json.loads(TABLE.read_text("utf-8"))


def spec_for(card, size, data):
    """-> how to repaint one plate, or None for an unknown layout."""
    english = data["plates"][str(card)]
    if size == (512, 128):
        return {"box": [74, 13, 242, 61], "font_size": 30, "english": english}
    if size == (256, 64):
        left = 8 if card in data["plain"] else 31
        right = 154 if card in data["wide"] else 138
        return {"box": [left, 6, right, 30], "font_size": 15, "english": english, "align": "left"}
    return None


def repaint(rgba, w, h, spec):
    """The title box filled from the pixels at its sides, then the English title."""
    last = None
    for squeeze in (1.0, 0.85, 0.7, 0.6):
        try:
            return captions.repaint(rgba, w, h, dict(spec, squeeze=squeeze, outline=1, margin=2))
        except ValueError as e:
            last = e
    raise last


def patch_package(raw, report=None, only=None, progress=None):
    """-> new package bytes.  only: card ids to limit the work to (tests and previews)."""
    data = table()
    pkg = upk_protected.parse(raw)
    todo = []
    for e in pkg.exports:
        found = NAME.match(e["name"])
        if (not found or e["size"] <= STUB or e["class_index"] >= 0
                or pkg.imports[-e["class_index"] - 1]["name"] != "Texture2D"):
            continue
        card = int(found[1])
        if str(card) in data["plates"] and (only is None or card in only):
            todo.append((card, e))
    done, blobs, skipped = {}, {}, []
    end = pkg.data_end
    for n, (card, export) in enumerate(sorted(todo, key=lambda t: t[1]["index"])):
        if progress is not None:
            progress(n, len(todo))
        try:
            original = texture.read_texture(raw, pkg, export)
            w, h, mip = original["mips"][0]
        except texture.OodleUnavailable as e:
            raise captions.Unavailable(str(e)) from e
        fmt = original["format"]
        spec = spec_for(card, (w, h), data)
        if spec is None or fmt not in ("PF_DXT1", "PF_DXT5"):
            skipped.append(card)
            continue
        key = (card, mip)       # the two groups usually hold the same picture
        if key not in done:
            _, _, rgba = texture.decode(original)
            rgba = repaint(rgba, w, h, spec)
            done[key] = captions._blocks(mip, w, h, fmt, rgba, spec["box"]), rgba
        blocks, rgba = done[key]    # rgba also makes the smaller mips, where a texture has them
        blob = writer.build_export(raw, pkg, export, rgba, w, h, export["offset"], base_dxt5=blocks, fmt=fmt)
        if len(blob) > export["size"]:
            # appended after the last payload; rebuild() writes appended blobs in export-index order
            blob = writer.build_export(raw, pkg, export, rgba, w, h, end, base_dxt5=blocks, fmt=fmt)
            end += len(blob)
        blobs[export["index"]] = blob
    new = upk_protected.rebuild(raw, blobs)
    parsed = upk_protected.parse(new)
    by_index = {e["index"]: e for e in parsed.exports}
    for card, export in todo:
        if export["index"] in blobs:
            written = by_index[export["index"]]
            blob = blobs[export["index"]]
            if new[written["offset"]:written["offset"] + written["size"]] != blob:
                raise ValueError("name plate %d: read-back failed" % card)
    if report is not None:
        report.append("name plates: %d painted" % len(blobs))
        if skipped:
            report.append("name plates: unknown layout left alone for %s" % sorted(set(skipped)))
    return new
