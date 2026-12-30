import importlib.util
import os
from pathlib import Path
import shutil
import struct
import sys
import tempfile
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools"))
import lzo1x
import oodle
import player_install
import scoreboard_texture as score
import ue3_texture as texture
import ue3_texture_write as writer
import upk_protected as upk

PILLOW = importlib.util.find_spec("PIL") is not None
GAME = Path(os.environ.get("NZ_V155_GAME", ""))


def synthetic_package(zeros=0, small_mip=False, oodle=False):
    """One DXT5 TabScoreBG texture.  zeros: extra zero dwords before the mip count (v155 has one or three);
    small_mip: add an uncompressed half-size second mip; oodle: mark the chunk Oodle-compressed (flag 0x100; the
    blocks stay LZO, so a test can stand in lzo1x for the Oodle library)."""
    names = ["Core", "Class", "Texture2D", "Textures", "TabScoreBG",
             "Format", "ByteProperty", "PF_DXT5", "None"]
    table = b"".join(struct.pack("<i", len(n) + 1) + n.encode() + bytes(9) for n in names)
    imp = struct.pack("<7i", 0, 0, 1, 0, 0, 2, 0)
    start = 125 + len(table) + len(imp) + 2 * (68 + 4)
    w, h = score.SIZE
    black = bytes((255, 255)) + bytes(14)
    white = black[:8] + b"\xff\xff" + black[10:]
    raw = (black * 3 + white) * (writer.BLOCK // 64)
    # Use a literal LZO stream to make the original allocation deliberately large.
    stream = bytearray()
    for _ in range(3):
        block = raw
        count = len(block) - 18
        extension = bytes((count - 1) // 255) + bytes(((count - 1) % 255 + 1,))
        stream += b"\0" + extension + block + b"\x11\0\0"
    comp = len(stream) // 3
    chunk = (struct.pack("<4I", writer.CHUNK_TAG, writer.BLOCK, len(stream), w * h)
             + struct.pack("<2I", comp, writer.BLOCK) * 3 + stream)
    props = bytes(4) + struct.pack("<10i", 5, 0, 6, 0, 8, 0, 7, 0, 7, 0)
    head = props + struct.pack("<2i", 8, 0) + bytes(16 + 4 * zeros) + struct.pack("<i", 2 if small_mip else 1)
    other = b"unrelated export"
    offset = start + len(other)
    blob = (head + struct.pack("<4i", texture.OODLE_FLAG if oodle else 0, w * h, len(chunk), offset + len(head) + 16)
            + chunk + struct.pack("<2i", w, h))
    if small_mip:
        half = black * (w * h // 4 // 16)
        blob += (struct.pack("<4i", 0, len(half), len(half), offset + len(blob) + 16)
                 + half + struct.pack("<2i", w // 2, h // 2))
    blob += b"tail"

    def entry(outer, name, size, offset):
        return struct.pack("<6iQ2i", -1, 0, outer, name, 0, 0, 1 << 20, size, offset) + bytes(28)

    summary = bytes((i * 37 + 11) & 255 for i in range(117))
    return (struct.pack("<II", upk.TAGS[0], 125) + summary + table + imp
            + entry(0, 3, len(other), start) + entry(1, 4, len(blob), offset)
            + bytes(8) + other + blob + summary + bytes(11))


def payload(data, export):
    return data[export["offset"]:export["offset"] + export["size"]]


@unittest.skipUnless(PILLOW, "Pillow is required to render captions")
class ScoreboardTests(unittest.TestCase):
    def check_rebuild(self, original, captions, must_shrink=False):
        new = score.build_bytes(original, captions)
        old_pkg, new_pkg = upk.parse(original), upk.parse(new)
        old_e, new_e = score.target(old_pkg), score.target(new_pkg)
        old_tex = texture.read_texture(original, old_pkg, old_e)
        w, h, raw = old_tex["mips"][0]
        expected = score.repaint(raw, w, h, captions)
        self.assertEqual(texture.read_texture(new, new_pkg, new_e)["mips"], [(w, h, expected)])
        changed = set()
        allowed = set()
        for caption in captions.values():
            l, t, r, b = caption["box"]
            allowed.update(y * (w // 4) + x for y in range(t // 4, (b + 3) // 4)
                           for x in range(l // 4, (r + 3) // 4))
        for i in range(0, len(raw), 16):
            if expected[i:i + 16] != raw[i:i + 16]:
                changed.add(i // 16)
        self.assertTrue(changed)
        self.assertLessEqual(changed, allowed)
        old_blob, new_blob = payload(original, old_e), payload(new, new_e)
        _, at = texture.read_props(old_pkg, old_blob)
        at += 20
        if not struct.unpack_from("<i", old_blob, at - 4)[0]:
            at += 4
        old_bulk = struct.unpack_from("<i", old_blob, at + 8)[0]
        new_bulk, bulk_offset = struct.unpack_from("<2i", new_blob, at + 8)
        self.assertEqual(bulk_offset, new_e["offset"] + at + 16)
        self.assertEqual(new_e["size"], old_e["size"] - old_bulk + new_bulk)
        if must_shrink:
            self.assertLess(new_e["size"], old_e["size"])
        self.assertEqual(len(old_pkg.exports), len(new_pkg.exports))
        for before, after in zip(old_pkg.exports, new_pkg.exports):
            if before != old_e:
                self.assertEqual(before, after)
                self.assertEqual(payload(original, before), payload(new, after))

    def test_synthetic_roundtrip(self):
        raw = synthetic_package()
        self.check_rebuild(raw, {"test": {"english": "Rank", "box": [4, 4, 38, 20]}},
                           must_shrink=True)

    def test_install_and_uninstall_restore_sha256(self):
        original = synthetic_package()
        with tempfile.TemporaryDirectory() as scratch:
            root = Path(scratch)
            game, backups = root / "TGame", root / "backups"
            path = game / score.REL
            path.parent.mkdir(parents=True)
            path.write_bytes(original)
            manifest = root / "versions/v155/scoreboard-manifest.json"
            manifest.parent.mkdir(parents=True)
            sha = score.tr.digest(original)
            score.tr.save(manifest, {"files": {score.REL: {"sha256": sha, "size": len(original)}}})
            (root / "overrides").mkdir()
            score.tr.save(root / "overrides/scoreboard-captions.json",
                          {"test": {"english": "Rank", "box": [4, 4, 38, 20]}})
            with patch.object(score.tr, "ROOT", root):
                count, messages, _ = score.install(game, "v155", backups / "Scoreboard")
            self.assertEqual(count, 1, messages)
            self.assertNotEqual(path.read_bytes(), original)
            self.assertEqual(player_install.do_uninstall(game, backups, False), (1, []))
            self.assertEqual(score.tr.digest(path.read_bytes()), sha)

    def test_tab_textures_roundtrip(self):
        original = synthetic_package()
        spec = {"Textures.TabScoreBG": {"size": list(score.SIZE), "captions": [
            {"source": "\u6740\u654c", "english": "Kills", "box": [8, 4, 30, 18], "room": [2, 44]},
            {"source": "\u9635\u4ea1", "english": "Deaths", "box": [60, 4, 90, 18]}]}}
        new = score.build_textures(original, spec)
        old_pkg, new_pkg = upk.parse(original), upk.parse(new)
        old_e = score.find_texture(old_pkg, "Textures.TabScoreBG")
        new_e = score.find_texture(new_pkg, "Textures.TabScoreBG")
        w, h, raw = texture.read_texture(original, old_pkg, old_e)["mips"][0]
        captions = [dict({"size": score.TAB_FONT_SIZE}, **c) for c in spec["Textures.TabScoreBG"]["captions"]]
        self.assertEqual(texture.read_texture(new, new_pkg, new_e)["mips"], [(w, h, score.repaint(raw, w, h, captions))])
        with self.assertRaises(ValueError):
            score.build_textures(original, {"Textures.TabScoreBG": {"size": [64, 64], "captions": []}})
        with self.assertRaises(ValueError):
            score.build_textures(original, {"Textures.Missing": {"size": list(score.SIZE), "captions": []}})

    def test_lower_mips_are_rebuilt_after_three_zero_dwords(self):
        original = synthetic_package(zeros=3, small_mip=True)
        spec = {"Textures.TabScoreBG": {"size": list(score.SIZE), "font_size": 12, "captions": [
            {"source": "\u6392\u540d", "english": "Rank", "box": [8, 4, 40, 18], "align": "left", "room": [8, 120]}]}}
        old = texture.read_texture(original, upk.parse(original), score.find_texture(upk.parse(original), "Textures.TabScoreBG"))
        new = score.build_textures(original, spec)
        pkg = upk.parse(new)
        tex = texture.read_texture(new, pkg, score.find_texture(pkg, "Textures.TabScoreBG"))
        w, h = score.SIZE
        self.assertEqual([m[:2] for m in tex["mips"]], [(w, h), (w // 2, h // 2)])
        self.assertNotEqual(tex["mips"][0][2], old["mips"][0][2])
        self.assertNotEqual(tex["mips"][1][2], old["mips"][1][2])
        self.assertEqual(len(tex["mips"][1][2]), len(old["mips"][1][2]))

    def test_oodle_texture_is_written_back_lzo(self):
        original = synthetic_package(oodle=True)
        spec = {"Textures.TabScoreBG": {"size": list(score.SIZE), "font_size": 12, "captions": [
            {"source": "\u6392\u540d", "english": "Rank", "box": [8, 4, 40, 18], "room": [4, 80]}]}}
        with patch.object(texture, "oodle", lzo1x.decompress):
            new = score.build_textures(original, spec)
        pkg = upk.parse(new)
        export = score.find_texture(pkg, "Textures.TabScoreBG")
        b = payload(new, export)
        _props, at = texture.read_props(pkg, b)
        _n, at = texture.mip_count(b, at)
        flags = struct.unpack_from("<i", b, at)[0]
        self.assertFalse(flags & texture.OODLE_FLAG)
        self.assertTrue(flags & texture.LZO_FLAG)
        with patch.object(texture, "oodle", None):
            tex = texture.read_texture(new, pkg, export)  # the game and these tools read it without Oodle
        self.assertEqual(tex["mips"][0][:2], score.SIZE)

    def test_left_aligned_label_starts_at_the_box(self):
        original = synthetic_package()
        pkg = upk.parse(original)
        w, h, raw = texture.read_texture(original, pkg, score.target(pkg))["mips"][0]
        box = [8, 4, 100, 18]
        left = texture.decode_dxt(score.repaint(raw, w, h, [{"english": "Rank", "box": box, "align": "left",
                                                              "room": [8, 200]}]), w, h, "PF_DXT5")
        centered = texture.decode_dxt(score.repaint(raw, w, h, [{"english": "Rank", "box": box, "room": [8, 200]}]),
                                      w, h, "PF_DXT5")
        moved = [x for y in range(4, 18) for x in range(w)
                 if left[(y * w + x) * 4:(y * w + x) * 4 + 3] != centered[(y * w + x) * 4:(y * w + x) * 4 + 3]]
        self.assertTrue(moved)
        self.assertLess(min(moved), 20)

    @unittest.skipUnless((GAME / score.REL).is_file() and PILLOW, "v155 game and Pillow required")
    def test_v155_package_dry_run(self):
        original = (GAME / score.REL).read_bytes()
        self.check_rebuild(original, score.tr.load(score.tr.ROOT / "overrides/scoreboard-captions.json"))
        with tempfile.TemporaryDirectory() as scratch:
            root = Path(scratch)
            game = root / "TGame"
            path = game / score.REL
            path.parent.mkdir(parents=True)
            shutil.copyfile(GAME / score.REL, path)
            count, messages, summary = score.install(game, "v155", root / "Scoreboard", apply=False)
            self.assertFalse(summary["skipped"], messages)
            self.assertEqual(path.read_bytes(), original)


class OodleTests(unittest.TestCase):
    def test_oodle_texture_needs_a_decoder(self):
        original = synthetic_package(oodle=True)
        pkg = upk.parse(original)
        with patch.object(texture, "oodle", None):
            with self.assertRaises(texture.OodleUnavailable):
                texture.read_texture(original, pkg, score.target(pkg))
        with patch.object(texture, "oodle", lzo1x.decompress):
            self.assertEqual(texture.read_texture(original, pkg, score.target(pkg))["mips"][0][:2], score.SIZE)

    def test_numbered_texture_key_picks_one_export(self):
        pkg = upk.parse(synthetic_package())
        self.assertEqual(len(score.find_textures(pkg, "Textures.TabScoreBG")), 1)
        self.assertEqual(score.find_textures(pkg, "Textures.TabScoreBG#0"), score.find_textures(pkg, "Textures.TabScoreBG"))
        self.assertEqual(score.find_textures(pkg, "Textures.TabScoreBG#1"), [])

    def test_no_library_means_no_decoder(self):
        with patch.dict(os.environ, {"NZ_OODLE_LIB": ""}), patch.object(oodle.os, "name", "posix"):
            self.assertIsNone(oodle.load("/nowhere/TGame"))
        with patch.dict(os.environ, {"NZ_OODLE_LIB": "/nowhere/liboodle.so"}):
            self.assertIsNone(oodle.load())


class TabCaptionDataTests(unittest.TestCase):
    """Checks of overrides/tab-scoreboard-captions.json that need neither Pillow nor the game."""

    def packages(self):
        data = score.tr.load(score.tr.ROOT / "overrides" / score.TAB_CAPTIONS)
        return {rel: textures for rel, textures in data.items() if rel != "_comment"}

    def test_captions_fit_their_textures(self):
        packages = self.packages()
        self.assertGreaterEqual(len(packages[score.TAB_REL]), 20)
        self.assertGreaterEqual(len(packages), 13)
        for rel, textures in packages.items():
            self.assertTrue(rel.startswith("CookedPC/") and rel.endswith(".upk"), rel)
            for path, spec in textures.items():
                w, h = spec["size"]
                self.assertTrue(spec["captions"], path)
                self.assertTrue(set(spec) <= {"size", "font_size", "captions"}, path)
                for c in spec["captions"]:
                    l, t, r, b = c["box"]
                    self.assertTrue(0 < l < r < w and 0 < t < b < h, (path, c))
                    room_l, room_r = c.get("room", (l, r))
                    self.assertTrue(0 <= room_l <= l and r <= room_r <= w, (path, c))
                    self.assertIn(c.get("align", "center"), ("center", "left"), (path, c))
                    self.assertTrue(c["source"] and c["english"], (path, c))
                    self.assertFalse(any("\u4e00" <= ch <= "\u9fff" for ch in c["english"]), (path, c))

    def test_manifest_lists_every_package(self):
        manifest = score.tr.load(score.tr.ROOT / "versions/v155/scoreboard-manifest.json")
        import match_hud

        import description_cards

        import match_banners

        self.assertEqual(set(manifest["files"]),
                         {score.REL} | set(self.packages()) | set(match_hud.table()) | set(match_banners.table()["packages"])
                         | set(description_cards.table()["packages"]) | set(score.emote_table()))

    @unittest.skipUnless((GAME / score.TAB_REL).is_file(), "v155 game required")
    @patch.object(texture, "oodle", oodle.load(GAME))
    def test_v155_tab_textures_exist(self):
        for rel, textures in self.packages().items():
            data = (GAME / rel).read_bytes()
            pkg = upk.parse(data)
            for path, spec in textures.items():
                found = score.find_textures(pkg, path)
                self.assertTrue(found, (rel, path))
                for export in found:
                    try:
                        tex = texture.read_texture(data, pkg, export)
                    except texture.OodleUnavailable:  # set NZ_OODLE_LIB to check these too
                        continue
                    self.assertEqual(tex["format"], "PF_DXT5", path)
                    self.assertEqual(list(tex["mips"][0][:2]), spec["size"], path)
