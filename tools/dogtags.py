"""Dog tags (the name plates under the player's portrait): the player's choices and how they are drawn.

Each plate is a picture, AchiCardIcon_<id> in CookedPC/UI/UI_TGAchievement.upk.  For each id the player picks:

  "ph"    Assault Fire PH's own English plate, read from the player's copy of that game
  "text"  their own words, written on this game's plate in PH's lettering after the Chinese is wiped off
  "off"   the game's picture, untouched

dogtag-editor.bat saves the choices to dog-tags.json in the translation's data folder, and update.bat applies
them.  Without that file nothing is changed.  No art or fonts from either game are kept in this repo."""
import hashlib
import json
import os
from pathlib import Path

import name_plates
import nzqq_tr as tr
import ue3_texture as texture
import ue3_texture_write as writer
import ui_texture_captions as captions
import upk_protected

PACKAGE = name_plates.table()["package"]
MODES = ("ph", "text", "off")
PH_STILL_CHINESE = {10237, 10238}          # Assault Fire PH never translated these two
PH_NOT_ENGLISH = {10019: "Butcher Ender"}  # PH's plate is in Tagalog, so own words are the better start
# Titles sit in the top left of a 256x64 plate; the rest of the picture tells whether two plates share their art.
TITLE_BAND = (176, 35)
SAME_ART = 20          # mean colour difference outside the title band (same art: under 11, other art: over 25)
FONTS = ("timesbd.ttf", "/usr/share/fonts/truetype/liberation/LiberationSerif-Bold.ttf",
         "LiberationSerif-Bold.ttf")
TEXT_COLOUR = (236, 232, 228, 255)
SHADOW_COLOUR = (24, 6, 6, 255)
NUMBERS = ("size", "x", "y", "wipe")


# ---------- the saved choices ----------

def settings_path():
    # player_install.data_root(), repeated because the installers that import this file are imported by it
    own = tr.ROOT.parent
    if not (own / "python" / "python.exe").is_file():
        own = Path(os.environ.get("LOCALAPPDATA")
                   or os.path.join(os.path.expanduser("~"), ".local", "share")) / "NiZhanTranslation"
    return own / "dog-tags.json"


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
    return {"ph": str(settings.get("ph") or ""), "tags": tags}


def load_settings(path=None):
    """-> the saved choices, or None when the player has never saved any."""
    path = Path(path) if path else settings_path()
    if not path.is_file():
        return None
    try:
        return clean(json.loads(path.read_text("utf-8-sig")))
    except (ValueError, AttributeError):
        raise ValueError("%s is damaged; open dogtag-editor.bat and press Save again" % path)


def save_settings(settings, path=None):
    path = Path(path) if path else settings_path()
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(".tmp")
    tmp.write_text(json.dumps(clean(settings), indent=1, ensure_ascii=False), "utf-8")
    os.replace(tmp, path)
    return path


def ph_package(folder):
    """The plate package inside an Assault Fire PH folder (the game folder or its TGame folder), or None."""
    if not folder:
        return None
    for base in (Path(folder), Path(folder) / "TGame"):
        p = base / PACKAGE
        if p.is_file():
            return p
    return None


def find_ph(saved=""):
    guesses = [saved, os.environ.get("NZQQ_PH_DIR", "")]
    guesses += ["%s:\\%s" % (drive, name) for drive in "DCE" for name in ("AssaultFirePH - Copy", "AssaultFirePH")]
    for folder in guesses:
        if ph_package(folder):
            return str(folder)
    return ""


def fingerprint():
    """Changes whenever the choices (or the PH copy they draw from) change, so update.bat redoes the plates."""
    path = settings_path()
    if not path.is_file():
        return b""
    h = hashlib.sha256(b"dog-tags\0" + path.read_bytes())
    try:
        package = ph_package(load_settings(path)["ph"])
    except ValueError:
        package = None
    if package:
        h.update(("%d %d" % (package.stat().st_size, package.stat().st_mtime_ns)).encode())
    return h.digest()


def summary():
    """What update.bat says about the plates, or None when nothing was ever saved."""
    try:
        settings = load_settings()
    except ValueError as e:
        return "Dog tags: %s." % e
    if settings is None:
        return None
    if settings["ph"] and not ph_package(settings["ph"]):
        return ("Dog tags: Assault Fire PH was not found at %s, so its plates were left out. Open "
                "dogtag-editor.bat and press Save again." % settings["ph"])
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


def default_choice(card, matched):
    if card in PH_NOT_ENGLISH:
        return {"mode": "text", "text": PH_NOT_ENGLISH[card]}
    return {"mode": "ph" if matched and card not in PH_STILL_CHINESE else "off"}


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


def layout(card, choice, w, h):
    """-> (lines, font size, left, middle, room) in pixels of this plate.  "|" starts a second line."""
    scale = h / 64
    text = choice.get("text") or name_plates.table()["plates"].get(str(card), "")
    lines = [line.strip() for line in text.split("|") if line.strip()][:2]
    if len(lines) == 1 and "|" not in text and "size" not in choice:
        lines = two_lines(card, choice, lines[0])
    plain = card in name_plates.table()["plain"]      # no icon box on the left
    left = choice.get("x", 6 if plain else 39 if len(lines) == 1 else 32)
    size = choice.get("size", 17 if len(lines) == 1 else 14)
    middle = choice.get("y", 18)
    room = (150 if card in name_plates.table()["wide"] else 134) - left
    return lines, size * scale, left * scale, middle * scale, max(8, room) * scale


def two_lines(card, choice, line):
    """A long title goes on two lines, as Assault Fire PH does, rather than shrinking."""
    words = line.split()
    left = choice.get("x", 6 if card in name_plates.table()["plain"] else 39)
    room = (150 if card in name_plates.table()["wide"] else 134) - left
    try:
        if len(words) < 2 or font(64).getlength(line) * 15 / 64 <= room:      # fits, slightly smaller at most
            return [line]
    except captions.Unavailable:
        return [line]
    cut = min(range(1, len(words)), key=lambda n: max(len(" ".join(words[:n])), len(" ".join(words[n:]))))
    return [" ".join(words[:cut]), " ".join(words[cut:])]


def draw_title(rgba, w, h, card, choice):
    """The words written PH's way: white serif bold on a soft dark shadow, shrunk until they fit."""
    from PIL import Image, ImageDraw, ImageFilter
    lines, size, left, middle, room = layout(card, choice, w, h)
    if not lines:
        return bytes(rgba)
    over = 4                        # drawn large and scaled down, for smooth edges
    face = font(max(1, round(size * over)))
    if "size" not in choice:        # a chosen size is kept as asked
        smallest = size * 0.7
        while size > smallest and max(face.getlength(line) for line in lines) > room * over:
            size -= 0.5
            face = font(round(size * over))
    step = size * 0.93 * over
    masks = []
    for n, line in enumerate(lines):
        width = max(1, round(face.getlength(line)))
        mask = Image.new("L", (width, round(size * over * 1.4)), 0)
        ImageDraw.Draw(mask).text((0, mask.height / 2), line, font=face, fill=255, anchor="lm")
        if "size" not in choice and width > room * over:        # still too long: narrow the letters
            mask = mask.resize((round(room * over), mask.height), Image.LANCZOS)
        y = middle * over + (n - (len(lines) - 1) / 2) * step - mask.height / 2
        masks.append((mask, round(left * over), round(y)))
    ink = Image.new("L", (w * over, h * over), 0)
    for mask, x, y in masks:
        ink.paste(mask, (x, y), mask)
    ink = ink.resize((w, h), Image.LANCZOS)
    scale = h / 64
    shadow = Image.new("L", (w, h), 0)
    shadow.paste(ink, (round(scale), round(scale)))
    shadow = shadow.filter(ImageFilter.GaussianBlur(0.8 * scale)).point(lambda v: min(255, v * 2))
    image = Image.frombytes("RGBA", (w, h), bytes(rgba))
    alpha = image.getchannel("A")
    for colour, mask in ((SHADOW_COLOUR, shadow), (TEXT_COLOUR, ink)):
        image.paste(Image.new("RGBA", (w, h), colour), (0, 0), mask)
    image.putalpha(alpha)
    return image.tobytes()


def render(card, choice, game, ph):
    """-> RGBA of the plate as it will look in game, or None to leave it alone.  game/ph: Plates.texture()."""
    w, h = game["w"], game["h"]
    if choice["mode"] == "ph":
        if ph is None or (ph["w"], ph["h"]) != (w, h):
            return None
        out = bytearray(ph["rgba"])
        out[3::4] = game["rgba"][3::4]     # the game's own transparency
        return bytes(out)
    if choice["mode"] != "text":
        return None
    spec = name_plates.spec_for(card, (w, h), name_plates.table())
    if spec is None or not layout(card, choice, w, h)[0]:
        return None
    wipe = choice.get("wipe", name_plates.table()["wipe"].get(str(card)))
    if wipe is not None:        # where the Chinese ends, when it cannot be told from the picture
        end = max(spec["box"][0] + 1, min(w - 8, round(wipe * h / 64)))
        spec = dict(spec, box=[spec["box"][0], spec["box"][1], end, spec["box"][3]], end=end)
    return draw_title(name_plates.erase(game["rgba"], w, h, spec), w, h, card, choice)


def patch_package(raw, settings, report=None, progress=None):
    """-> the plate package with the player's choices in it (the same bytes when there are none)."""
    if settings is None:
        return raw
    game = Plates(raw)
    ph, missing = None, False
    path = ph_package(settings["ph"])
    if path:
        ph = Plates(path.read_bytes())
    elif settings["ph"]:
        missing = True
    blobs, skipped, counts, done = {}, [], {"ph": 0, "text": 0}, {}
    end = game.pkg.data_end
    todo = sorted((e for card in game.exports for e in game.exports[card]), key=lambda e: e["index"])
    for n, export in enumerate(todo):
        if progress is not None:
            progress(n, len(todo))
        card = int(name_plates.NAME.match(export["name"])[1])
        english = ph.plate(card) if ph is not None else None
        chosen = settings["tags"].get(str(card))
        if chosen is None and (english is None or card in PH_STILL_CHINESE) and card not in PH_NOT_ENGLISH:
            continue        # nothing to do, and no need to decode the game's picture
        picture = game.texture(export)
        matched = english is not None and same_art(picture, english)
        choice = chosen or default_choice(card, matched)
        if choice["mode"] == "off":
            continue
        w, h, fmt = picture["w"], picture["h"], picture["fmt"]
        key = (card, picture["blocks"])       # the two groups usually hold the same picture
        if key not in done:
            rgba = render(card, choice, picture, english) if fmt in ("PF_DXT1", "PF_DXT5") else None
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
        if missing:
            report.append("dog tags: Assault Fire PH was not found at %s" % settings["ph"])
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
