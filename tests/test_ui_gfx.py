import struct
import sys
import unittest
import zlib
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'tools'))
import gfx_writer as gw
import ui_install
import ui_package as up
import upk_protected as upk

GLOSS = {'商城': 'Shop', '仓库': 'Warehouse and storage room', '解除': 'Unequip', '匹配模式': 'Matchmaking Mode'}


def tr(text):
    core = text.strip()
    return GLOSS.get(core)


def tag(code, body, long_form=False):
    if long_form or len(body) >= 63:
        return struct.pack('<HI', code << 6 | 63, len(body)) + body
    return struct.pack('<H', code << 6 | len(body)) + body


def edit_text(cid, text):
    return tag(37, struct.pack('<H', cid) + b'\x08\x00' + b'\x80\x00' + b'var\0' + text.encode() + b'\0')


def pool(*items):
    body = struct.pack('<H', len(items)) + b''.join(i.encode() + b'\0' for i in items)
    return b'\x88' + struct.pack('<H', len(body)) + body


def push(text):
    body = b'\0' + text.encode() + b'\0'
    return b'\x96' + struct.pack('<H', len(body)) + body


def u30(v):
    return gw._w30(v)


def abc(*strings):
    out = b'\x10\0\x2e\0' + u30(1) + u30(1) + u30(1) + u30(len(strings) + 1)
    out += b''.join(u30(len(s.encode())) + s.encode() for s in strings)
    return out + b'\x01\x01\x01\x05\x06'


def movie(tags, version=8, sig=b'GFX'):
    data = sig + bytes([version]) + b'\0' * 4 + b'\x08\x00' + b'\x00\x18\x01\x00' + tags + b'\x00\x00'
    return data[:4] + struct.pack('<I', len(data)) + data[8:]


def sample_movie():
    sprite = struct.pack('<HH', 7, 1) + edit_text(9, '仓库') + b'\x00\x00'
    tags = (edit_text(1, '商城') + edit_text(2, 'Plain') + edit_text(3, '没有翻译') +
            tag(39, sprite) + tag(12, pool('解除', 'hello') + push('匹配模式') + b'\0') +
            tag(82, b'\0\0\0\0name\0' + abc('商城', 'x')) + tag(1, b''))
    return movie(tags)


def fstr(s):
    return struct.pack('<i', len(s) + 1) + s.encode() + b'\0'


def package(payloads):
    """Build a synthetic protected package, one export per payload (each holds one movie)."""
    summary = bytes((i * 37 + 11) & 0xFF for i in range(117))
    names = [b'Core', b'Class', b'Texture', b'Obj']
    head = struct.pack('<II', upk.TAGS[0], 125) + summary[:117 - 0]
    head = head[:8] + summary[:117]
    nt = b''.join(fstr(n.decode()) + bytes(8) for n in names)
    imp = struct.pack('<7i', 0, 0, 1, 0, 0, 2, 0)
    table_len = 125 + len(nt) + len(imp) + 68 * len(payloads) + 4 * len(payloads)
    exports, body, off = b'', b'', table_len
    for i, p in enumerate(payloads):
        exports += struct.pack('<6iQ2i', -1, 0, 0, 3, i, 0, 1 << 20, len(p), off) + bytes(4) + struct.pack('<I', 0) + bytes(20)
        body += p
        off += len(p)
    raw = head[:125] + nt + imp + exports + bytes(4 * len(payloads)) + body
    return raw + summary[:117] + bytes(11)


def payload_for(mv):
    return bytes(12) + struct.pack('<iii', len(mv) + 4, 0, len(mv)) + mv + b'\x03\x00\x00\x00None\0pad'


class WriterTests(unittest.TestCase):
    def test_no_change_is_identity(self):
        mv = sample_movie()
        new, ed = gw.edit_movie(mv, lambda t: None)
        self.assertEqual(new, mv)
        self.assertEqual(ed.done, [])

    def test_all_text_kinds_replaced_and_lengths_fixed(self):
        mv = sample_movie()
        new, ed = gw.edit_movie(mv, tr)
        self.assertEqual({d[1] for d in ed.done}, {'商城', '仓库', '解除', '匹配模式'})
        self.assertEqual(struct.unpack_from('<I', new, 4)[0], len(new))
        import pkgscan
        rows, notes, reason = pkgscan.scan_movie(new, scan_raw=False)
        self.assertEqual([r['text'] for r in rows if r['tag'] != 'raw'], ['没有翻译'])
        self.assertIsNone(reason)
        for text in (b'Shop', b'Warehouse and storage room', b'Unequip', b'Matchmaking Mode'):
            self.assertIn(text, new)
        self.assertEqual(sum(1 for x in ed.done if x[0] == 'ABC string'), 1)

    def test_compressed_movie_roundtrip(self):
        plain = sample_movie()
        cws = b'CFX' + plain[3:8] + zlib.compress(plain[8:])
        new, ed = gw.edit_movie(cws, tr)
        self.assertEqual(new[:3], b'CFX')
        body = zlib.decompress(new[8:])
        self.assertEqual(struct.unpack_from('<I', new, 4)[0], len(body) + 8)
        self.assertIn(b'Shop', body)
        same, _ = gw.edit_movie(cws, lambda t: None)
        self.assertEqual(same, cws)

    def test_long_text_uses_long_tag_header(self):
        mv = movie(edit_text(1, '仓库'))
        new, _ = gw.edit_movie(mv, lambda t: 'L' * 100)
        self.assertEqual(struct.unpack_from('<H', new, 8 + 2 + 4)[0] & 63, 63)

    def test_old_swf_version_is_skipped_not_guessed(self):
        mv = movie(edit_text(1, '商城'), version=5)
        new, ed = gw.edit_movie(mv, tr)
        self.assertEqual(new, mv)
        self.assertEqual(len(ed.skipped), 1)

    def test_string_after_branch_refused(self):
        body = b'\x99\x02\x00\x00\x00'   # ActionJump
        mv = movie(tag(12, body + pool('商城') + b'\0'))
        with self.assertRaises(gw.Refused):
            gw.edit_movie(mv, tr)
        ok = movie(tag(12, pool('商城') + body + b'\0'))
        self.assertIn(b'Shop', gw.edit_movie(ok, tr)[0])

    def test_truncated_movie_refused(self):
        mv = sample_movie()
        with self.assertRaises(gw.Refused):
            gw.edit_movie(mv[:-3], tr)


class PackageTests(unittest.TestCase):
    def setUp(self):
        self.mv = sample_movie()
        self.other = b'\x01' * 40
        self.raw = package([payload_for(self.mv), self.other, payload_for(movie(edit_text(1, '商城')))])

    def test_parse(self):
        pkg = upk.parse(self.raw)
        self.assertEqual(len(pkg.exports), 3)
        self.assertEqual(pkg.names[:2], ['Core', 'Class'])
        self.assertEqual(pkg.data_end, len(self.raw) - 128)

    def test_rebuild_without_changes_is_identity(self):
        self.assertEqual(upk.rebuild(self.raw, {}), self.raw)
        pkg = upk.parse(self.raw)
        e = pkg.exports[1]
        self.assertEqual(upk.rebuild(self.raw, {2: self.raw[e['offset']:e['offset'] + e['size']]}), self.raw)

    def test_patch_noop_identity(self):
        new, rep = up.patch_package(self.raw, lambda t: None)
        self.assertEqual(new, self.raw)

    def test_patch_grows_and_keeps_header_footer(self):
        new, rep = up.patch_package(self.raw, tr)
        self.assertGreater(len(new), len(self.raw))
        self.assertEqual(new[:125], self.raw[:125])
        self.assertEqual(new[-128:], self.raw[-128:])
        pkg = upk.parse(new)
        self.assertEqual([e['size'] > 0 for e in pkg.exports], [True, True, True])
        old = upk.parse(self.raw)
        # the untouched export keeps offset and bytes
        self.assertEqual(pkg.exports[1]['offset'], old.exports[1]['offset'])
        # the moved export's old area is zeroed
        o = old.exports[0]
        self.assertEqual(new[o['offset']:o['offset'] + o['size']], bytes(o['size']))
        ui_install.verify(self.raw, new, rep)
        again, _ = up.patch_package(new, lambda t: None)
        self.assertEqual(again, new)

    def test_small_change_stays_in_place(self):
        raw = package([payload_for(movie(edit_text(1, '匹配模式')))])
        new, rep = up.patch_package(raw, lambda t: 'Mode' if t.strip() == '匹配模式' else None)
        self.assertEqual(len(new), len(raw))
        ui_install.verify(raw, new, rep)

    def test_refuses_unknown_layouts(self):
        bad = bytearray(self.raw)
        bad[-5] ^= 0xFF
        bad[8] ^= 1                        # footer no longer mirrors the header
        with self.assertRaises(upk.Unsupported):
            upk.parse(bytes(bad))
        bad = bytearray(self.raw)
        struct.pack_into('<I', bad, 4, 200)
        with self.assertRaises(upk.Unsupported):
            upk.parse(bytes(bad))
        with self.assertRaises(upk.Unsupported):
            upk.parse(b'\x00' * 1000)

    def test_unvalidated_property_triple_not_touched(self):
        mv = sample_movie()
        payload = bytes(12) + struct.pack('<iii', 999, 0, len(mv)) + mv     # size != count + 4
        raw = package([payload])
        new, rep = up.patch_package(raw, tr)
        self.assertEqual(new, raw)

    def test_pkgscan_reads_protected(self):
        import pkgscan
        info = pkgscan.parse_package(self.raw)
        self.assertTrue(info['protected'])
        self.assertEqual(len(info['exports']), 3)

    def test_width_report(self):
        _, rep = up.patch_package(self.raw, tr)
        rows = ui_install.width_report(rep, 'x.upk')
        wide = {r['source'] for r in rows if r['wide']}
        self.assertIn('仓库', wide)         # 2 chars -> 26
        self.assertNotIn('匹配模式', wide)  # 16 Latin chars = 8 em vs 4 em: exactly 2.0, not wider
        self.assertNotIn('商城', wide)      # 4 Latin chars = 2 em vs 2 em
        self.assertEqual(ui_install.wide_summary(rows)[0]['source'], '仓库')

    def test_html_text_nodes_are_translated_markup_kept(self):
        t = ui_install.make_translate({'赛季': 'Season'})
        html = '<p align="center"><font size="20"><b>赛季</b></font></p>'
        self.assertEqual(t(html), html.replace('赛季', 'Season'))
        self.assertIsNone(t('<b>x</b>'))


class TranslatorTests(unittest.TestCase):
    def test_exact_match_keeps_whitespace(self):
        t = ui_install.make_translate({'商城': 'Shop'})
        self.assertEqual(t(' 商城 '), ' Shop ')
        self.assertIsNone(t('商城2'))
        self.assertIsNone(t('  '))


class InstallTests(unittest.TestCase):
    def setUp(self):
        import tempfile
        import nzqq_tr
        self.tr = nzqq_tr
        self.tmp = Path(tempfile.mkdtemp())
        self.game = self.tmp / 'TGame'
        (self.game / 'CookedPC/UI').mkdir(parents=True)
        self.raw = package([payload_for(sample_movie())])
        self.path = self.game / 'CookedPC/UI/A.upk'
        self.path.write_bytes(self.raw)
        self.mpath = self.tmp / 'ui-manifest.json'
        nzqq_tr.save(self.mpath, {'schema': 1, 'version': 'vT', 'files': {
            'CookedPC/UI/A.upk': {'size': len(self.raw), 'sha256': nzqq_tr.digest(self.raw), 'edits': 5}}})
        self._mp, self._mk = ui_install.manifest_path, ui_install.make_translate
        ui_install.manifest_path = lambda v: self.mpath
        ui_install.make_translate = lambda g=None: tr
        self.backup = self.tmp / 'backup'

    def tearDown(self):
        import shutil
        ui_install.manifest_path, ui_install.make_translate = self._mp, self._mk
        shutil.rmtree(self.tmp, ignore_errors=True)

    def test_install_uninstall_roundtrip_and_guards(self):
        import transactions
        n, msgs = ui_install.install(self.game, 'vT', self.backup)
        self.assertEqual(n, 1)
        patched = self.path.read_bytes()
        self.assertNotEqual(patched, self.raw)
        self.assertIn(b'Shop', patched)
        n, msgs = ui_install.install(self.game, 'vT', self.backup)     # second run changes nothing
        self.assertEqual(n, 0)
        self.assertTrue(any('already patched' in m for m in msgs))
        res = transactions.uninstall(self.game, self.backup, self.tr, apply=True)
        self.assertEqual([r['state'] for r in res['plan']], ['restore'])
        self.assertEqual(self.path.read_bytes(), self.raw)

    def test_an_undone_batch_still_on_disk_is_recognised(self):
        ui_install.install(self.game, 'vT', self.backup)
        patched = self.path.read_bytes()
        for p in self.backup.glob('*/install-log.json'):
            log = self.tr.load(p)
            log['state'] = 'uninstalled'
            self.tr.save(p, log)
        n, msgs = ui_install.install(self.game, 'vT', self.backup)     # same text, but listed again
        self.assertEqual((n, self.path.read_bytes()), (1, patched))
        import transactions
        transactions.uninstall(self.game, self.backup, self.tr, apply=True)
        self.assertEqual(self.path.read_bytes(), self.raw)

    def test_changed_game_file_is_skipped(self):
        self.path.write_bytes(self.raw + b'x')
        n, msgs = ui_install.install(self.game, 'vT', self.backup)
        self.assertEqual(n, 0)
        self.assertTrue(any('differs' in m for m in msgs))
        self.assertEqual(self.path.read_bytes(), self.raw + b'x')


if __name__ == '__main__':
    unittest.main()
