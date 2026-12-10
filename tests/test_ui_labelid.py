"""Scaleform component ``labelID`` strings (PlaceObject2/3 clip-action constant pools)."""
import struct
import sys
import unittest
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'tools'))
sys.path.insert(0, str(Path(__file__).resolve().parent))
import gfx_writer as gw
import ui_install
import test_ui_gfx as base

GLOSS = {'仓库': 'Armory', '备战': 'Loadout', '游戏地图': 'Map'}
LABELS = {'仓库': 'Depot', '备战': 'Prep'}


def tr(text):
    return GLOSS.get(text.strip())


def tr_label(text):
    return LABELS.get(text.strip()) or GLOSS.get(text.strip())


tr.label = tr_label


def clip_pool(*items):
    # init clip action: ConstantPool + one Push, End
    pool = base.pool(*items)
    return pool + base.push('x') + b'\0'


def place_object2(name, record_bodies, key=False, matrix=True):
    flags = 0x80 | 0x20 | (0x04 if matrix else 0)
    p = bytes([flags]) + struct.pack('<H', 3)
    if matrix:
        p += b'\x00'                       # empty MATRIX (translate nbits 0), byte aligned
        p = p[:-1] + bytes([0b00000000])
    p += name.encode() + b'\0' + b'\0\0' + struct.pack('<I', 0x00004000)
    for body in record_bodies:
        ev = 0x00004000 | (0x00020000 if key else 0)
        p += struct.pack('<II', ev, len(body)) + body
    p += b'\0\0\0\0'
    return base.tag(26, p)


def sample(bodies=None, key=False, ver=9):
    bodies = bodies or [clip_pool('autoSize', 'labelID', '仓库', '备战', 'soundMap')]
    tags = place_object2('shop_btn', bodies, key)
    sprite = struct.pack('<HH', 7, 1) + tags + b'\0\0'
    return base.movie(base.tag(39, sprite) + base.tag(26, bytes([0x02, 0, 1, 0, 2])), version=ver)


class LabelIdTests(unittest.TestCase):
    def test_label_overrides_win_and_sizes_rebuilt(self):
        new, ed = gw.edit_movie(sample(), tr)
        self.assertEqual([(d[1], d[2]) for d in ed.done], [('仓库', 'Depot'), ('备战', 'Prep')])
        self.assertEqual(struct.unpack_from('<I', new, 4)[0], len(new))
        self.assertIn(b'labelID\0Depot\0Prep\0soundMap', new)
        again, ed2 = gw.edit_movie(new, tr)
        self.assertEqual(again, new)
        self.assertEqual(ed2.done, [])

    def test_keypress_record_and_two_records(self):
        bodies = [b'\x01' + clip_pool('仓库'), b'\x01' + clip_pool('备战')]
        new, ed = gw.edit_movie(sample(bodies, key=True), tr)
        self.assertEqual(len(ed.done), 2)
        self.assertIn(b'Depot', new)
        self.assertIn(b'Prep', new)

    def test_unparsable_placement_only_skips_that_tag(self):
        bad = base.tag(70, bytes([0x80, 0x01, 0, 1]) + b'\0' * 12)       # PlaceObject3 with filters
        mv = base.movie(bad + base.edit_text(1, '仓库'))
        new, ed = gw.edit_movie(mv, tr)
        self.assertEqual([d[1] for d in ed.done], ['仓库'])
        self.assertTrue(any(s[0] == 'PlaceObject' for s in ed.skipped))
        self.assertIn(b'Armory', new)

    def test_no_label_leaves_bytes(self):
        mv = sample([clip_pool('autoSize', 'labelID', 'Enter')])
        new, ed = gw.edit_movie(mv, tr)
        self.assertEqual(new, mv)

    def test_real_translate_has_label_table(self):
        t = ui_install.make_translate({'仓库': 'Armory', '备战': 'Loadout'})
        self.assertEqual(t('仓库'), 'Armory')
        self.assertEqual(t.label('仓库'), 'Depot')
        self.assertEqual(t.label('备战'), 'Prep')
        self.assertEqual(t('单机训练'), 'Training')
        self.assertEqual(t.label('发送'), 'Send')


class PackageRoundtrip(unittest.TestCase):
    def test_install_uninstall_byte_identical(self):
        import shutil
        import tempfile
        import nzqq_tr
        import transactions
        tmp = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, tmp, True)
        game = tmp / 'TGame'
        (game / 'CookedPC/UI').mkdir(parents=True)
        raw = base.package([base.payload_for(sample())])
        path = game / 'CookedPC/UI/A.upk'
        path.write_bytes(raw)
        mp = tmp / 'm.json'
        nzqq_tr.save(mp, {'schema': 1, 'version': 'vT', 'files': {
            'CookedPC/UI/A.upk': {'size': len(raw), 'sha256': nzqq_tr.digest(raw), 'edits': 2}}})
        old = ui_install.manifest_path, ui_install.make_translate
        ui_install.manifest_path = lambda v: mp
        ui_install.make_translate = lambda g=None: tr
        self.addCleanup(lambda: setattr(ui_install, 'manifest_path', old[0]))
        self.addCleanup(lambda: setattr(ui_install, 'make_translate', old[1]))
        n, _ = ui_install.install(game, 'vT', tmp / 'bk')
        self.assertEqual(n, 1)
        self.assertIn(b'labelID\0Depot', path.read_bytes())
        transactions.uninstall(game, tmp / 'bk', nzqq_tr, apply=True)
        self.assertEqual(path.read_bytes(), raw)


if __name__ == '__main__':
    unittest.main()
