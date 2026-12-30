"""Dog tags (the name plates under the player's portrait): the player's choices and how they are drawn.

Each plate is a picture, AchiCardIcon_<id> in CookedPC/UI/UI_TGAchievement.upk.  For each id the player picks:

  "ph"    Assault Fire PH's own English plate, from the copy in overrides/ph-art (see ph_folder.py)
  "text"  their own words, written small beside the Chinese title, which stays as it is
  "off"   the game's picture, untouched

update.bat gives every plate its default.  dogtag-editor.bat saves the player's own choices to dog-tags.json
in the translation's data folder, and update.bat applies those instead."""
import hashlib
import json
import os
from pathlib import Path

import name_plates
import nzqq_tr as tr
import ph_folder
import ue3_texture as texture
import ue3_texture_write as writer
import ui_texture_captions as captions
import upk_protected
from ph_folder import settings_path

PACKAGE = name_plates.table()["package"]
MODES = ("ph", "text", "off")
PH_STILL_CHINESE = {10237, 10238}          # Assault Fire PH never translated these two
PH_NOT_ENGLISH = {10019: "Butcher Ender"}  # PH's plate is in Tagalog, so own words are the better start
PH_OTHER_TITLE = {10245}                   # PH calls this hero title "Elite"; our own name goes beside the Chinese
# Titles sit in the top left of a 256x64 plate; the rest of the picture tells whether two plates share their art.
TITLE_BAND = (176, 35)
SAME_ART = 20          # mean colour difference outside the title band (same art: under 11, other art: over 25)
FONTS = ("timesbd.ttf", "/usr/share/fonts/truetype/liberation/LiberationSerif-Bold.ttf",
         "LiberationSerif-Bold.ttf")
TEXT_COLOUR = (242, 238, 232, 255)
OUTLINE_COLOUR = (20, 8, 8, 255)
SIZES = {(256, 64), (512, 128)}
NUMBERS = ("size", "x", "y")
# Pixels of a 256x64 plate.  The game draws the player's name row over the lower half, so the English sits
# beside the Chinese title, level with it.
BESIDE = 132           # where it starts: no one-line Chinese title reaches this far
MIDDLE = 20            # the middle of the title's line
TWO_LINE_MIDDLE = 22   # the middle of a title whose Chinese takes two lines
RIGHT = 252            # where it has to end
LAYOUT = 2             # saved files without this are from when the English went under the title


# ---------- the saved choices ----------

def clean(settings):
    """-> the settings with only known keys and sensible values (the file and the editor's request are both input)."""
    tags = {}
    for card, choice in (settings.get("tags") or {}).items():
        if not str(card).isdigit() or not isinstance(choice, dict) or choice.get("mode") not in MODES:
            continue
        kept = {"mode": choice["mode"]}
        if isinstance(choice.get("text"), str) and choice["text"].strip():
            kept["text"] = choice["text"].strip()[:60]
        for key in NUMBERS:
            value = choice.get(key)
            if isinstance(value, (int, float)) and not isinstance(value, bool) and 0 <= value <= 256:
                kept[key] = value
        tags[str(int(card))] = kept
    left = settings.get("left")
    if not (isinstance(left, (int, float)) and not isinstance(left, bool) and 0 <= left <= 200):
        left = None          # no setting for all plates: each one goes by its own title
    return {"layout": LAYOUT, "left": left, "tags": tags}


def load_settings(path=None):
    """-> the saved choices, or None when the player has never saved any."""
    path = Path(path) if path else settings_path()
    if not path.is_file():
        return None
    try:
        raw = json.loads(path.read_text("utf-8-sig"))
        settings = clean(raw)
        if raw.get("layout") != LAYOUT:
            # places picked for the English under the title would now be hidden or cover the Chinese
            settings["left"] = None
            for choice in settings["tags"].values():
                if choice.get("y", 64) >= 32:
                    choice.pop("x", None)
                    choice.pop("y", None)
        return settings
    except (ValueError, AttributeError):
        raise ValueError("%s is damaged; open dogtag-editor.bat and press Save again" % path)


def save_settings(settings, path=None):
    path = Path(path) if path else settings_path()
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(".tmp")
    tmp.write_text(json.dumps(clean(settings), indent=1, ensure_ascii=False), "utf-8")
    os.replace(tmp, path)
    return path


def ph_package():
    """Assault Fire PH's plate package in the bundled art, or None when it is missing."""
    base = ph_folder.find()
    path = base / PACKAGE if base else None
    return path if path and path.is_file() else None


def fingerprint():
    """Changes whenever the choices change, so update.bat redoes the plates."""
    path = settings_path()
    if not path.is_file():
        return b""
    return hashlib.sha256(b"dog-tags\0" + path.read_bytes()).digest()


def summary():
    """What update.bat says about the plates."""
    try:
        settings = load_settings()
    except ValueError as e:
        return "Dog tags: %s." % e
    if settings is None:
        return "Dog tags: English is in. Run dogtag-editor.bat to change any of them."
    if not ph_package():
        return "Dog tags: the plates in overrides/ph-art are missing, so Assault Fire PH's were left out."
    return "Dog tags: your choices from the dog tag editor are in."


# ---------- the pictures ----------

class Plates:
    """The plate pictures of one package, decoded when first asked for."""

    def __init__(self, raw):
        self.raw = raw
        self.pkg = upk_protected.parse(raw)
        self.exports = {}        # id -> the Texture2D exports with that id (the two groups)
        for e in self.pkg.exports:
            found = name_plates.NAME.match(e["name"])
            if (found and e["size"] > name_plates.STUB and e["class_index"] < 0
                    and self.pkg.imports[-e["class_index"] - 1]["name"] == "Texture2D"):
                self.exports.setdefault(int(found[1]), []).append(e)
        self._cache = {}

    def texture(self, export):
        """-> {"w", "h", "fmt", "blocks", "rgba"} of one export."""
        key = export["index"]
        if key not in self._cache:
            try:
                original = texture.read_texture(self.raw, self.pkg, export)
                w, h, blocks = original["mips"][0]
                _, _, rgba = texture.decode(original)
            except texture.OodleUnavailable as e:
                raise captions.Unavailable(str(e)) from e
            self._cache[key] = {"w": w, "h": h, "fmt": original["format"], "blocks": blocks, "rgba": bytes(rgba)}
        return self._cache[key]

    def plate(self, card):
        return self.texture(self.exports[card][0]) if card in self.exports else None


def same_art(game, ph):
    """Whether the two plates are the same picture apart from their titles."""
    if (game["w"], game["h"]) != (ph["w"], ph["h"]) or (game["w"], game["h"]) != (256, 64):
        return False
    a, b = game["rgba"], ph["rgba"]
    total = count = 0
    for y in range(64):
        for x in range(TITLE_BAND[0] if y < TITLE_BAND[1] else 0, 256):
            at = (y * 256 + x) * 4
            total += abs(a[at] - b[at]) + abs(a[at + 1] - b[at + 1]) + abs(a[at + 2] - b[at + 2])
            count += 3
    return total / count < SAME_ART


def default_left(card, left=None):
    """Where a plate's English starts unless it has its own value: right of its Chinese title, or the one
    setting for all plates."""
    beside = name_plates.table()["beside"].get(str(card))     # this title takes two lines and more room
    if left is None:
        return beside or BESIDE
    return max(left, beside or 0)        # never on top of a two-line title


def drop_default_left(card, choice, left):
    """A plate set by hand to the usual place follows the setting from then on."""
    if choice.get("x") == default_left(card, left):
        del choice["x"]


def default_choice(card, matched):
    if card in PH_NOT_ENGLISH:
        return {"mode": "text", "text": PH_NOT_ENGLISH[card]}
    if matched and card not in PH_STILL_CHINESE | PH_OTHER_TITLE:
        return {"mode": "ph"}
    # every other plate with an English name gets it small beside the Chinese
    return {"mode": "text" if str(card) in name_plates.table()["plates"] else "off"}


def choice_for(card, settings, matched):
    return settings["tags"].get(str(card)) or default_choice(card, matched)


def font(size):
    try:
        from PIL import ImageFont
    except ImportError as e:
        raise captions.Unavailable("Pillow is not installed") from e
    for name in FONTS:
        try:
            return ImageFont.truetype(name, size)
        except OSError:
            continue
    raise captions.Unavailable("Times New Roman Bold was not found")


def two_lines(line):
    words = line.split()
    cut = min(range(1, len(words)), key=lambda n: max(len(" ".join(words[:n])), len(" ".join(words[n:]))))
    return [" ".join(words[:cut]), " ".join(words[cut:])]


def fit(lines, size, room, over):
    """-> (lines, size, font) that fit the room: smaller first, then on two lines."""
    full = size
    face = font(max(1, round(size * over)))
    while size > full * 0.75 and max(face.getlength(line) for line in lines) > room:
        size -= 0.5
        face = font(round(size * over))
    if len(lines) == 1 and " " in lines[0] and face.getlength(lines[0]) > room:
        return fit(two_lines(lines[0]), full * 11 / 12.5, room, over)
    return lines, size, face


def layout(card, choice, w, h, left=None):
    """-> (lines, font size, left, middle, room) in pixels of this plate.  "|" starts a second line."""
    scale = h / 64
    text = choice.get("text") or name_plates.table()["plates"].get(str(card), "")
    lines = [line.strip() for line in text.split("|") if line.strip()][:2]
    beside = name_plates.table()["beside"].get(str(card))     # the Chinese takes both lines
    if beside and len(lines) == 1 and "|" not in text and " " in lines[0]:
        lines = two_lines(lines[0])
    x = choice.get("x", default_left(card, left))
    size = choice.get("size", 12.5 if len(lines) == 1 else 11)
    middle = choice.get("y", TWO_LINE_MIDDLE if beside else MIDDLE)
    room = max(8, RIGHT - x)
    return lines, size * scale, x * scale, middle * scale, room * scale


def draw_title(rgba, w, h, card, choice, left=None):
    """The words small and light with a dark outline, beside the Chinese title; nothing is taken off the plate."""
    from PIL import Image, ImageChops, ImageDraw
    lines, size, left, middle, room = layout(card, choice, w, h, left)
    if not lines:
        return bytes(rgba)
    over = 4                        # drawn large and scaled down, for smooth edges
    outline = max(1, round(0.9 * h / 64 * over))
    face = font(max(1, round(size * over)))
    if "size" not in choice:        # a chosen size is kept as asked
        lines, size, face = fit(lines, size, room * over, over)
    step = size * 0.98 * over
    ink = Image.new("RGBA", (w * over, h * over), OUTLINE_COLOUR[:3] + (0,))
    draw = ImageDraw.Draw(ink)
    for n, line in enumerate(lines):
        y = middle * over + (n - (len(lines) - 1) / 2) * step
        draw.text((left * over, y), line, font=face, fill=TEXT_COLOUR, anchor="lm", stroke_width=outline,
                  stroke_fill=OUTLINE_COLOUR)
    ink = ink.resize((w, h), Image.LANCZOS)
    image = Image.frombytes("RGBA", (w, h), bytes(rgba))
    alpha = ImageChops.lighter(image.getchannel("A"), ink.getchannel("A"))
    image.paste(ink, (0, 0), ink)
    image.putalpha(alpha)
    return image.tobytes()


def render(card, choice, game, ph, left=None):
    """-> RGBA of the plate as it will look in game, or None to leave it alone.  game/ph: Plates.texture()."""
    w, h = game["w"], game["h"]
    if choice["mode"] == "ph":
        if ph is None or (ph["w"], ph["h"]) != (w, h):
            return None
        out = bytearray(ph["rgba"])
        out[3::4] = game["rgba"][3::4]     # the game's own transparency
        return bytes(out)
    if choice["mode"] != "text" or (w, h) not in SIZES or not layout(card, choice, w, h)[0]:
        return None
    return draw_title(game["rgba"], w, h, card, choice, left)


def patch_package(raw, settings, report=None, progress=None):
    """-> the plate package with the player's choices in it (the same bytes when there are none)."""
    if settings is None:
        return raw
    game = Plates(raw)
    path = ph_package()
    ph = Plates(path.read_bytes()) if path else None
    blobs, skipped, counts, done = {}, [], {"ph": 0, "text": 0}, {}
    end = game.pkg.data_end
    todo = sorted((e for card in game.exports for e in game.exports[card]), key=lambda e: e["index"])
    for n, export in enumerate(todo):
        if progress is not None:
            progress(n, len(todo))
        card = int(name_plates.NAME.match(export["name"])[1])
        english = ph.plate(card) if ph is not None else None
        chosen = settings["tags"].get(str(card))
        if chosen is None and english is None and default_choice(card, False)["mode"] == "off":
            continue        # nothing to do, and no need to decode the game's picture
        picture = game.texture(export)
        matched = english is not None and same_art(picture, english)
        choice = chosen or default_choice(card, matched)
        if choice["mode"] == "off":
            continue
        w, h, fmt = picture["w"], picture["h"], picture["fmt"]
        key = (card, picture["blocks"])       # the two groups usually hold the same picture
        if key not in done:
            rgba = None
            if fmt in ("PF_DXT1", "PF_DXT5"):
                rgba = render(card, choice, picture, english, settings.get("left"))
            if rgba is None:
                done[key] = None
            elif choice["mode"] == "ph" and english["fmt"] == fmt:
                done[key] = english["blocks"], rgba        # copied as they are, so nothing is lost
            elif choice["mode"] == "ph":
                done[key] = captions._blocks(picture["blocks"], w, h, fmt, rgba, [0, 0, w, h]), rgba
            else:       # only the blocks that hold changed pixels are encoded again
                done[key] = captions._blocks(picture["blocks"], w, h, fmt, rgba,
                                             changed_box(picture["rgba"], rgba, w, h)), rgba
        if done[key] is None:
            skipped.append(card)
            continue
        blocks, rgba = done[key]
        blob = writer.build_export(raw, game.pkg, export, rgba, w, h, export["offset"], base_dxt5=blocks, fmt=fmt)
        if len(blob) > export["size"]:
            # appended after the last payload; rebuild() writes appended blobs in export-index order
            blob = writer.build_export(raw, game.pkg, export, rgba, w, h, end, base_dxt5=blocks, fmt=fmt)
            end += len(blob)
        blobs[export["index"]] = blob
        counts[choice["mode"]] += 1
    if report is not None:
        report.append("dog tags: %d pictures from Assault Fire PH, %d with your words" % (counts["ph"], counts["text"]))
        if ph is None:
            report.append("dog tags: the plates in overrides/ph-art are missing")
        if skipped:
            report.append("dog tags: could not change %s" % sorted(set(skipped)))
    if not blobs:
        return raw
    new = upk_protected.rebuild(raw, blobs)
    by_index = {e["index"]: e for e in upk_protected.parse(new).exports}
    for index, blob in blobs.items():
        written = by_index[index]
        if new[written["offset"]:written["offset"] + written["size"]] != blob:
            raise ValueError("dog tags: read-back failed for export %d" % index)
    return new


def changed_box(before, after, w, h):
    xs, ys = [], []
    for y in range(h):
        row = slice(y * w * 4, (y + 1) * w * 4)
        if before[row] != after[row]:
            ys.append(y)
            a, b = before[row], after[row]
            xs += [x for x in range(w) if a[x * 4:x * 4 + 4] != b[x * 4:x * 4 + 4]]
    return [min(xs), min(ys), max(xs) + 1, max(ys) + 1] if xs else [0, 0, 4, 4]
