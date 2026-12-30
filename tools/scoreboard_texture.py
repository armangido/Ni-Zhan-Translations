"""Repaint the scoreboard captions that are baked into textures.

PvE: the ten captions of Textures.TabScoreBG in CookedPC/PVE/SVHUD.upk (overrides/scoreboard-captions.json).
PvP: the column headings and side names of every Tab scoreboard background in CookedPC/UI/TG_InGameHud.upk
(overrides/tab-scoreboard-captions.json, one entry per texture "Group.Name").
The same install also repaints the buy panel, mission banners and HUD labels (tools/match_hud.py)."""
import contextlib
import os
from pathlib import Path

import loading_install
import nzqq_tr as tr
import ue3_texture as texture
import ue3_texture_write as writer
import upk_protected

REL = "CookedPC/PVE/SVHUD.upk"
SIZE = (512, 768)
TAB_REL = "CookedPC/UI/TG_InGameHud.upk"
TAB_CAPTIONS = "tab-scoreboard-captions.json"
TAB_FONT_SIZE = 11  # the PvP headings are about 11 px tall; a texture can set "font_size", a caption "size"


def target(pkg):
    return next(e for e in pkg.exports if e["name"] == "TabScoreBG"
                and e["outer"] > 0 and pkg.exports[e["outer"] - 1]["name"] == "Textures"
                and e["class_index"] < 0
                and pkg.imports[-e["class_index"] - 1]["name"] == "Texture2D")


def find_textures(pkg, path):
    """Every Texture2D export named "Group.Name" (a few packages carry the same texture twice); "Group.Name#k"
    is the k-th of them only, for two same-named textures that differ."""
    path, _, only = path.partition("#")
    outer, name = path.split(".")
    found = [e for e in pkg.exports
             if e["name"] == name and e["outer"] > 0 and pkg.exports[e["outer"] - 1]["name"] == outer
             and e["class_index"] < 0 and pkg.imports[-e["class_index"] - 1]["name"] == "Texture2D"]
    return found[int(only):int(only) + 1] if only else found


def find_texture(pkg, path):
    """The first Texture2D export named "Group.Name"."""
    found = find_textures(pkg, path)
    if not found:
        raise ValueError("texture not found: " + path)
    return found[0]


def caption_font(size, face=None):
    """Arial Bold, or with face="regular" the thin Arial that suits light Chinese lettering."""
    from PIL import ImageFont

    windows, linux = ("arial.ttf", "Regular") if face == "regular" else ("arialbd.ttf", "Bold")
    for path in (Path(os.environ.get("WINDIR", "C:/Windows")) / "Fonts" / windows,
                 Path("/usr/share/fonts/truetype/liberation2/LiberationSans-%s.ttf" % linux),
                 Path("/usr/share/fonts/truetype/liberation/LiberationSans-%s.ttf" % linux)):
        if path.is_file():
            return ImageFont.truetype(str(path), size)
    return ImageFont.load_default(size=size)


def repaint(raw, w, h, captions):
    from PIL import Image, ImageDraw

    source = Image.frombytes("RGBA", (w, h), bytes(texture.decode_dxt(raw, w, h, "PF_DXT5")))
    image = source.copy()
    draw = ImageDraw.Draw(image)
    pixels = source.load()
    blocks = set()
    for caption in (captions.values() if isinstance(captions, dict) else captions):
        l, t, r, b = caption["box"]
        if not (0 < l < r < w and 0 < t < b < h):
            raise ValueError("caption box outside the texture")
        label = caption["english"]
        # "room" lets a label use the empty bar beside the source text; it never shrinks the repainted box.
        room_l, room_r = caption.get("room", (l, r))
        if not (0 <= room_l <= l and r <= room_r <= w):
            raise ValueError("caption room must contain the box")
        for size in range(min(caption.get("size", 14), b - t), 0, -1):
            font = caption_font(size)
            x0, y0, x1, y1 = draw.textbbox((0, 0), label, font=font)
            if x1 - x0 <= room_r - room_l and y1 - y0 <= b - t:
                break
        else:
            raise ValueError("caption does not fit: " + label)

        # Interpolate across each row to retain the panel's vertical shading.
        for y in range(t, b):
            left, right = pixels[l - 1, y], pixels[r, y]
            span = r - l + 1
            for x in range(l, r):
                weight = x - l + 1
                draw.point((x, y), tuple(round((a * (span - weight) + z * weight) / span)
                                         for a, z in zip(left, right)))
        glyphs = sorted(source.crop((l, t, r, b)).getdata(),
                        key=lambda p: sum(p[:3]) * p[3])
        colour = glyphs[len(glyphs) * 95 // 100]
        if caption.get("align") == "left":
            # Row labels start where the source text started.
            x = min(l, room_r - (x1 - x0))
        elif "room" in caption:
            # Keep the label over its column: centered on the source text, inside the room.
            x = min(max((l + r - (x1 - x0)) // 2, room_l), room_r - (x1 - x0))
        else:
            # Column headings and the rewards title are centered in the source.
            x = l + (r - l - (x1 - x0)) // 2 if t < 140 or label == "Stage Rewards" else l
        y = t + (b - t - (y1 - y0)) // 2
        overlay = Image.new("RGBA", (room_r - room_l, b - t))
        ImageDraw.Draw(overlay).text((x - room_l - x0, y - t - y0), label, font=font, fill=colour)
        image.alpha_composite(overlay, (room_l, t))
        blocks.update((bx, by) for by in range(t // 4, (b + 3) // 4)
                      for bx in range(room_l // 4, (room_r + 3) // 4))

    result = bytearray(raw)
    for bx, by in blocks:
        x, y = bx * 4, by * 4
        offset = (by * ((w + 3) // 4) + bx) * 16
        patch = image.crop((x, y, min(x + 4, w), min(y + 4, h)))
        result[offset:offset + 16] = writer.encode_dxt5(*patch.size, patch.tobytes())
    return bytes(result)


def build_bytes(data, captions):
    pkg = upk_protected.parse(data)
    export = target(pkg)
    original = texture.read_texture(data, pkg, export)
    if original["format"] != "PF_DXT5" or len(original["mips"]) != 1:
        raise ValueError("expected one PF_DXT5 mip")
    w, h, raw = original["mips"][0]
    if (w, h) != SIZE or len(raw) != w * h:
        raise ValueError("unexpected scoreboard mip size")
    changed = repaint(raw, w, h, captions)
    blob = writer.build_export(data, pkg, export, None, w, h, export["offset"], base_dxt5=changed)
    if len(blob) > export["size"]:
        blob = writer.build_export(data, pkg, export, None, w, h, pkg.data_end, base_dxt5=changed)
    new = upk_protected.rebuild(data, {export["index"]: blob})
    parsed = upk_protected.parse(new)
    written = target(parsed)
    if written["size"] != len(blob) or texture.read_texture(new, parsed, written)["mips"] != [(w, h, changed)]:
        raise ValueError("scoreboard texture read-back failed")
    return new


def build_textures(data, textures):
    """Repaint several textures of one package: {"Group.Name": {"size": [w, h], "captions": [...]}}.
    Every export of that name is repainted; lower mips, where a texture has them, are rebuilt from the new image."""
    for path, spec in sorted(textures.items()):
        count = len(find_textures(upk_protected.parse(data), path))
        if not count:
            raise ValueError("texture not found: " + path)
        captions = [dict({"size": spec.get("font_size", TAB_FONT_SIZE)}, **c) for c in spec["captions"]]
        for k in range(count):
            pkg = upk_protected.parse(data)
            export = find_textures(pkg, path)[k]
            original = texture.read_texture(data, pkg, export)
            if original["format"] != "PF_DXT5":
                raise ValueError(path + ": expected PF_DXT5")
            w, h, raw = original["mips"][0]
            if [w, h] != list(spec["size"]) or len(raw) != w * h:
                raise ValueError(path + ": unexpected mip size")
            changed = repaint(raw, w, h, captions)
            rgba = texture.decode_dxt(changed, w, h, "PF_DXT5") if len(original["mips"]) > 1 else None
            blob = writer.build_export(data, pkg, export, rgba, w, h, export["offset"], base_dxt5=changed)
            if len(blob) > export["size"]:
                blob = writer.build_export(data, pkg, export, rgba, w, h, pkg.data_end, base_dxt5=changed)
            data = upk_protected.rebuild(data, {export["index"]: blob})
            parsed = upk_protected.parse(data)
            written = find_textures(parsed, path)[k]
            mips = texture.read_texture(data, parsed, written)["mips"]
            if (written["size"] != len(blob) or mips[0] != (w, h, changed)
                    or [m[:2] for m in mips] != [m[:2] for m in original["mips"]]):
                raise ValueError(path + ": texture read-back failed")
    return data


def emote_table():
    """Package -> textures of the emote drawings whose lettering is repainted."""
    path = tr.ROOT / "overrides" / "emote-captions.json"
    if not path.is_file():
        return {}
    return {k: v for k, v in tr.load(path).items() if k.startswith("CookedPC/")}


def lettered_like_the_game(rel):
    """The mutant mode HUD is lettered in faces that match the game's Chinese ones."""
    return rel.startswith("CookedPC/Bio/")


def make_builder(game):
    """The builder of the in-game pictures; every worker process makes its own."""
    if texture.oodle is None:
        import oodle
        texture.oodle = oodle.load(game)  # the game's own Oodle library, for the few Oodle-compressed textures

    def build(rel, raw):
        import match_hud

        with match_hud.game_face() if lettered_like_the_game(rel) else contextlib.nullcontext():
            return paint_package(rel, raw)

    def paint_package(rel, raw):
        import description_cards
        import dialogue_boxes
        import match_banners
        import match_hud
        import ph_banners

        data, names = raw, []
        if rel == REL:
            captions = tr.load(tr.ROOT / "overrides" / "scoreboard-captions.json")
            data, names = build_bytes(data, captions), ["Textures.TabScoreBG"]
        else:
            tabs = tr.load(tr.ROOT / "overrides" / TAB_CAPTIONS).get(rel)
            if tabs:
                data, names = build_textures(data, tabs), sorted(tabs)
        hud = match_hud.table().get(rel)
        if hud:
            data = match_hud.build_textures(data, hud)
            names += sorted(hud)
        banners, dialogs, cards = match_banners.table(), dialogue_boxes.table(), description_cards.table()
        dialogs = {"packages": set(dialogs["packages"]) | set(cards["packages"]),
                   "named": {r: dialogs["named"].get(r, []) + cards["named"].get(r, [])
                             for r in set(dialogs["named"]) | set(cards["named"])},
                   "boxes": {**dialogs["boxes"], **cards["boxes"]}}
        if rel in banners["packages"] or rel in dialogs["packages"]:
            report = []
            named = list(banners.get("named", {}).get(rel, ())) + dialogs["named"].get(rel, [])
            data = match_banners.build_package(data, banners["banners"], skip=hud or (), report=report, named=named,
                                               words=set(banners.get("words", ())), buttons=banners.get("buttons"),
                                               dialogs=dialogs["boxes"],
                                               labels=banners.get("labels", {}).get(rel),
                                               bare=set(banners.get("bare", ())), gaps=banners.get("gaps"))
            names += ["mission lines and dialogue"] + report
        emotes = emote_table().get(rel)
        if emotes:
            import ui_texture_captions

            report = []
            patched = ui_texture_captions.patch_package(data, rel, specs=emotes, report=report)
            if patched != data:
                data, names = patched, names + ["emote lettering"]
            names += report
        if rel in ph_banners.table()["packages"]:
            report = []
            patched = ph_banners.apply(data, rel, report=report)
            if patched != data:
                data, names = patched, names + ["Assault Fire PH banners"]
            names += report
        return data, names

    return build


def install(game, version, backup_root, apply=True, progress=None):
    manifest = tr.ROOT / "versions" / version / "scoreboard-manifest.json"
    return loading_install.install(game, version, backup_root, apply=apply,
                                   factory=("scoreboard_texture", "make_builder", (str(game),)),
                                   check_fonts=False, manifest_file=manifest,
                                   progress=progress)
