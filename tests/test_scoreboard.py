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
import player_install
import scoreboard_texture as score
import ue3_texture as texture
import ue3_texture_write as writer
import upk_protected as upk

PILLOW = importlib.util.find_spec("PIL") is not None
GAME = Path(os.environ.get("NZ_V155_GAME", ""))


def synthetic_package():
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
    head = props + struct.pack("<2i", 8, 0) + bytes(16) + struct.pack("<i", 1)
    other = b"unrelated export"
    offset = start + len(other)
    blob = (head + struct.pack("<4i", 0, w * h, len(chunk), offset + len(head) + 16)
            + chunk + struct.pack("<2i", w, h) + b"tail")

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


class TabCaptionDataTests(unittest.TestCase):
    """Checks of overrides/tab-scoreboard-captions.json that need neither Pillow nor the game."""

    def test_captions_fit_their_textures(self):
        data = score.tr.load(score.tr.ROOT / "overrides" / score.TAB_CAPTIONS)
        textures = data[score.TAB_REL]
        self.assertGreaterEqual(len(textures), 20)
        for path, spec in textures.items():
            w, h = spec["size"]
            self.assertTrue(spec["captions"], path)
            for c in spec["captions"]:
                l, t, r, b = c["box"]
                self.assertTrue(0 < l < r < w and 0 < t < b < h, (path, c))
                room_l, room_r = c.get("room", (l, r))
                self.assertTrue(0 <= room_l <= l and r <= room_r <= w, (path, c))
                self.assertTrue(c["source"] and c["english"], (path, c))
                self.assertFalse(any("\u4e00" <= ch <= "\u9fff" for ch in c["english"]), (path, c))

    def test_manifest_lists_both_packages(self):
        manifest = score.tr.load(score.tr.ROOT / "versions/v155/scoreboard-manifest.json")
        self.assertIn(score.REL, manifest["files"])
        self.assertIn(score.TAB_REL, manifest["files"])

    @unittest.skipUnless((GAME / score.TAB_REL).is_file(), "v155 game required")
    def test_v155_tab_textures_exist(self):
        data = (GAME / score.TAB_REL).read_bytes()
        pkg = upk.parse(data)
        textures = score.tr.load(score.tr.ROOT / "overrides" / score.TAB_CAPTIONS)[score.TAB_REL]
        for path, spec in textures.items():
            tex = texture.read_texture(data, pkg, score.find_texture(pkg, path))
            self.assertEqual(tex["format"], "PF_DXT5", path)
            self.assertEqual([list(m[:2]) for m in tex["mips"]], [spec["size"]], path)
