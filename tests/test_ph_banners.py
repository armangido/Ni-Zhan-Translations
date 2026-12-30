import sys
import unittest
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools"))
import player_install  # noqa: E402
import ph_banners  # noqa: E402
import ph_effects  # noqa: E402

try:
    from PIL import Image, ImageChops, ImageDraw
except ImportError:
    Image = None


def art():
    """Two lines of light blocks on a see-through picture, like PH's "MISSION / FAILED!"."""
    image = Image.new("RGBA", (512, 256), (0, 0, 0, 0))
    draw = ImageDraw.Draw(image)
    for top, lefts in ((73, (120, 180, 240, 300)), (133, (135, 195, 260, 320))):
        for left in lefts:
            draw.rectangle([left, top, left + 40, top + 45], fill=(250, 240, 220, 255))
    return image


REF = {"split": 126, "cuts": [231, 245]}


class PhBannerTests(unittest.TestCase):
    def test_every_picture_names_a_known_source(self):
        table = ph_banners.table()
        for rel, pictures in table["packages"].items():
            for name, spec in pictures.items():
                self.assertIn(spec["source"], table["sources"], "%s %s" % (rel, name))

    def test_packages_are_ones_the_pictures_piece_installs(self):
        import nzqq_tr as tr
        files = tr.load(tr.ROOT / "versions" / "v155" / "scoreboard-manifest.json")["files"]
        self.assertFalse(set(ph_banners.table()["packages"]) - set(files))

    def test_no_name_is_listed_twice(self):
        # JSON keeps only the last of two equal names, so a second block for a package would drop the first
        def unique(pairs):
            names = [k for k, _ in pairs]
            self.assertEqual(sorted(names), sorted(set(names)))
            return dict(pairs)
        import json
        path = player_install.tr.ROOT / "overrides" / "ph-banners.json"
        json.loads(path.read_text(encoding="utf-8"), object_pairs_hook=unique)

    def test_animation_pictures_name_known_sources(self):
        table = ph_banners.table()
        for systems in table["animations"].values():
            for spec in systems.values():
                for name, key in spec.get("pictures", {}).items():
                    self.assertIn(key, table["sources"], name)

    def test_every_source_is_in_the_bundled_art(self):
        base = ph_banners.folder()
        self.assertIsNotNone(base)
        table = ph_banners.table()
        for systems_rel, systems in table["animations"].items():
            for system, spec in systems.items():
                path = base / spec.get("package", systems_rel)
                self.assertTrue(path.is_file(), path)
                source = ph_effects.Source(path.read_bytes())
                for emitter in ph_effects.emitters(source, source.system(spec.get("from", system))):
                    ph_effects.switched_on(source, emitter)
                    ph_effects.material_of(source, emitter)
        if Image is not None:
            missing = [name for name, spec in table["sources"].items() if ph_banners.source(base, spec) is None]
            self.assertEqual(missing, [])
            self.assertEqual(ph_banners.summary(), "Mission banners: Assault Fire PH's art is in.")

    def test_the_bundled_plates_are_there(self):
        import dogtags
        plates = dogtags.Plates(dogtags.ph_package().read_bytes())
        self.assertGreater(len(plates.exports), 200)

    def test_without_the_art_nothing_changes(self):
        with mock.patch.object(ph_banners, "folder", return_value=None):
            rel = sorted(ph_banners.table()["packages"])[0]
            self.assertEqual(ph_banners.apply(b"package", rel), b"package")
            self.assertIn("missing", ph_banners.summary())

    def test_table_change_redoes_only_the_pictures(self):
        self.assertIn("overrides/ph-banners.json", player_install.ONLY["pictures"])
        self.assertIn("tools/ph_banners.py", player_install.ONLY["pictures"])

    @unittest.skipIf(Image is None, "Pillow is not installed")
    def test_four_pieces_add_up_to_the_line(self):
        spec = {"style": "solid", "centre": [513, 120], "size": [480, 70]}
        whole = ph_banners.lettering(art(), spec, REF, (1024, 256), None)
        joined = Image.new("RGBA", (1024, 256), (0, 0, 0, 0))
        for piece in range(4):
            part = ph_banners.lettering(art(), dict(spec, piece=piece), REF, (1024, 256), None)
            self.assertIsNotNone(part.getbbox())
            joined.alpha_composite(part)
        self.assertIsNone(ImageChops.difference(whole, joined).getbbox(alpha_only=False))
        left, top, right, bottom = whole.getchannel("A").point(lambda v: 255 if v > 40 else 0).getbbox()
        self.assertLessEqual(right - left, 481)
        self.assertLessEqual(bottom - top, 71)
        self.assertAlmostEqual((left + right) / 2, 513, delta=2)

    @unittest.skipIf(Image is None, "Pillow is not installed")
    def test_specks_are_filled_and_counters_kept(self):
        mask = Image.new("L", (60, 40), 0)
        draw = ImageDraw.Draw(mask)
        draw.rectangle([5, 5, 50, 35], fill=255)
        draw.rectangle([10, 10, 12, 12], fill=0)      # a speck
        draw.rectangle([25, 12, 40, 28], fill=0)      # the inside of an O
        filled = ph_banners.fill_specks(mask)
        self.assertEqual(filled.getpixel((11, 11)), 255)
        self.assertEqual(filled.getpixel((30, 20)), 0)
        self.assertEqual(filled.getpixel((1, 1)), 0)

    @unittest.skipIf(Image is None, "Pillow is not installed")
    def test_every_style_draws_something(self):
        for style in ("solid", "outline", "blur", "white"):
            spec = {"style": style, "centre": [513, 120], "size": [480, 70]}
            self.assertIsNotNone(ph_banners.lettering(art(), spec, REF, (1024, 256), None).getbbox(), style)


if __name__ == "__main__":
    unittest.main()
