#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""NZQQ v42 — source-verified incremental English Armory button localization.

Targets the verified original DefaultUI.ini (or skips it when v39 is already
installed) and exactly four `labelID` texts in the verified AvatarRoom.swf
movie inside TGUI_Movies_NewUI.upk. It does NOT patch unknown movies, change
item IDs or rebuild game packages. Backup and rollback are checksum-guarded.

    py -3.12 nzqq_armory_buttons_v42.py --game-dir "D:\\WeGame\\逆战(30)\\TGame" --scan
    py -3.12 nzqq_armory_buttons_v42.py --game-dir "D:\\WeGame\\逆战(30)\\TGame" --apply
    py -3.12 nzqq_armory_buttons_v42.py --game-dir "D:\\WeGame\\逆战(30)\\TGame" --restore

Close TGame before --apply or --restore. Requires `cryptography`.
Some labels, notably Favorites, Skins, Hide Equipped and First/Prev/Next,
remain unresolved and are NOT claimed fixed by this release.
"""
import argparse
import hashlib
import json
import os
import re
import struct
import tempfile
import zlib
from pathlib import Path
from cryptography.hazmat.primitives.ciphers import Cipher, algorithms, modes

VERSION = 39
KEY = b'TGAMEINIFILESKEY'
MAGIC = b'\xf4' * 4
SOURCE_SHA = '74ca43f8e65b15aeea733aeca759055a2a53a518c1a78056408d104255657b5b'
MENU_MAP = {
    '首页': 'Home', '武器': 'Weapons', '全部': 'All', '主武器': 'Primary',
    '步枪': 'Rifles', '狙击枪': 'Sniper Rifles', '机枪': 'Machine Guns',
    '冲锋枪': 'SMGs', '霰弹枪': 'Shotguns', '副武器': 'Secondary',
    '近身武器': 'Melee', '投掷武器': 'Throwables', '武器零件': 'Weapon Parts',
    '网吧': 'Internet Cafe', '角色': 'Characters', '头部': 'Head',
    '面部': 'Face', '腰部': 'Waist', '道具': 'Items', '喷漆道具': 'Sprays',
    '竞技类': 'PvP', '闯关类': 'PvE', '弹匣类': 'Magazines', '其他': 'Other',
    '技能': 'Skills', '陷阱': 'Traps', '战队': 'Clan', '挂件': 'Charms',
    '非卖品': 'Not For Sale', '套装': 'Sets', '幸运靶场': 'Lucky Range',
    '碎片合成': 'Fragment Crafting', '稀有碎片': 'Rare Fragments',
    '精良碎片': 'Fine Fragments', '升级武器': 'Upgradeable Weapons',
    '臂章': 'Arm Patches', '活动道具': 'Event Items', '宝箱': 'Crates',
    '百宝箱': 'Treasure Chest', '闯关': 'PvE', '常用': 'Favorites',
    '礼物': 'Gifts', '收到': 'Received', '发送': 'Sent',
    '工程': 'Engineering', '工程分解': 'Dismantle', '工程制造': 'Crafting',
    '杀戮': 'Slaughter', '装备': 'Equipment', '图纸制造': 'Blueprint Crafting',
    '新兵训练': 'Recruit Training', '领取福利': 'Claim Rewards',
    '奖励': 'Rewards', '任务': 'Missions', '排行': 'Rankings',
    '深渊挑战': 'Abyss Challenge', '赛季商城': 'Season Shop',
    '赛季典藏': 'Season Collection', '排行榜': 'Leaderboard',
    '赛季信息': 'Season Info',
}
WEB_TITLE_MAP = {
    'NZLive直播': 'NZLive Streaming', '逆战充值': 'NZQQ Top-Up',
    '版本更新': 'Version Update', '使用红包': 'Use Red Packet',
    '天梯信用星级说明': 'Ranked Credit Rating',
    'PVE奖励规则说明': 'PvE Reward Rules', '兑换水晶': 'Redeem Crystals',
    '兑换券': 'Vouchers', '八周年纪念币×5': '8th Anniversary Coins x5',
    '免费材料': 'Free Materials', '专属礼包': 'Exclusive Bundle',
    '查看教学': 'View Tutorial',
}
SECTIONS = {
    '[TGameGfxUI_New.TGUI_MenuHelp]': ('ShopMainMenuList', 'AvatarMainMenuList'),
    '[TGameGfxUI_New.GfxMovie_NewGuide_New]': ('TabList',),
    '[UTGame.TGNewGuideData]': ('TabList',),
    '[TGameGfxUI.GfxMovie_Season_BackGround]': ('SeasonNormalMainMenuMaps',),
    '[TGameGfxUI.GfxMovie_SeasonSystem_Main]': ('SeasonSystemMainMenuMaps',),
    '[TGameGfxUI.GfxMovie_WebWindow]': ('NewUITitleArray',),
}
ASSIGN = re.compile(r'\b(?P<key>Name|TabListItemName|MainMenuName)\s*=\s*"(?P<val>[^"\r\n]*)"')
WEB = re.compile(r'(?P<key>\.?(?:NewUITitleArray))(?P<gap>\s*=\s*)"(?P<val>[^"\r\n]*)"')


def digest(data):
    return hashlib.sha256(data).hexdigest()


def decode(blob):
    if len(blob) < 20 or blob[:4] != MAGIC or (len(blob)-4) % 16:
        raise ValueError('Expected valid F4-encrypted DefaultUI.ini')
    aes = Cipher(algorithms.AES(KEY), modes.ECB()).decryptor()
    packed = aes.update(blob[4:]) + aes.finalize()
    size = struct.unpack_from('<I', packed)[0]
    if size <= 0 or size > 64 * 1024 * 1024:
        raise ValueError('Invalid F4 plaintext length')
    z = zlib.decompressobj()
    raw = z.decompress(packed[4:], size + 1)
    if len(raw) != size or not z.eof:
        raise ValueError('Bad F4 payload')
    return raw


def encode(raw):
    packed = struct.pack('<I', len(raw)) + zlib.compress(raw)
    packed += b'\0' * (-len(packed) % 16)
    enc = Cipher(algorithms.AES(KEY), modes.ECB()).encryptor()
    out = MAGIC + enc.update(packed) + enc.finalize()
    if decode(out) != raw:
        raise ValueError('F4 round-trip failed')
    return out


def translated(source):
    rendered, changes, section = [], [], ''
    for line_no, line in enumerate(source.splitlines(keepends=True), 1):
        stripped = line.strip()
        if stripped.startswith('[') and stripped.endswith(']'):
            section = stripped
        allowed = SECTIONS.get(section, ())
        if (not allowed or stripped.startswith((';', '#', '//'))
                or not any(re.match(r'\.?'+re.escape(k)+r'\s*=', stripped) for k in allowed)):
            rendered.append(line)
            continue
        if section == '[TGameGfxUI.GfxMovie_WebWindow]':
            def replace_web(m):
                old = m['val']; new = WEB_TITLE_MAP.get(old)
                if not new:
                    return m.group(0)
                changes.append((line_no, 'NewUITitleArray', old, new))
                return m['key'] + m['gap'] + '"' + new + '"'
            out = WEB.sub(replace_web, line)
        else:
            wanted = ('Name' if section == '[TGameGfxUI_New.TGUI_MenuHelp]'
                      else 'TabListItemName' if 'Guide' in section else 'MainMenuName')
            def replace(m):
                old = m['val']; new = MENU_MAP.get(old)
                if m['key'] != wanted or not new:
                    return m.group(0)
                changes.append((line_no, m['key'], old, new))
                return m.group(0).replace('"'+old+'"', '"'+new+'"', 1)
            out = ASSIGN.sub(replace, line)
        rendered.append(out)
    return ''.join(rendered), changes


def atomic_write(path, payload):
    fd, name = tempfile.mkstemp(dir=path.parent, prefix='.nzqq_v39_', suffix='.tmp')
    try:
        with os.fdopen(fd, 'wb') as f:
            f.write(payload); f.flush(); os.fsync(f.fileno())
        os.replace(name, path)
    finally:
        if os.path.exists(name):
            os.unlink(name)


# v42: Source-verified standalone localization. The v39 functions above are
# retained so older, original DefaultUI.ini installs can be translated in one
# pass, but verified v39 installations are NEVER re-applied or overwritten.
import csv
import mmap
import subprocess
import sys

V39_SHA = 'a0bce4ac4cc780087dff4fa2ba8fd619a688ad61be1af6447dbe901fb8e66b84'
MOVIE_SHA = '2877f98fca8258f8ba7cf0e5dc4f945bc54675d5e124f6012c915431a8966ccb'
MOVIE_NAME = b'AvatarRoom.swf'
GFX_HEADER = b'GFX\x09'
# Fixed-width replacements inside verified `labelID` text fields only.
# A regular `find` anywhere in a UPK is NOT sufficient to classify a match.
GFX_LABELS = {'尾页': 'Last', '工程': 'Craft'}
EXPECTED_COUNTS = {'尾页': 3, '工程': 1}
GFX_PACKAGE = 'TGUI_Movies_NewUI.upk'
UNRESOLVED = ('收藏 / Favorites', '皮肤 / Skins',
              '隐藏已装备 / Hide Equipped', '首页 / First',
              '上一页 / Previous', '下一页 / Next')


def sha_bytes(data):
    return hashlib.sha256(data).hexdigest()


def choose_movie(package):
    """Locate one named movie, refuse accidental matches outside it."""
    with package.open('rb') as f, mmap.mmap(f.fileno(), 0, access=mmap.ACCESS_READ) as view:
        cur = 0
        matches = []
        while (at := view.find(GFX_HEADER, cur)) != -1:
            cur = at + 4
            if at + 8 > len(view):
                continue
            n = struct.unpack_from('<I', view, at + 4)[0]
            if not 20 <= n <= 8_000_000 or at+n > len(view):
                continue
            prefixes = re.findall(rb'([A-Za-z0-9_.-]+\.swf)', view[max(0,at-768):at], re.I)
            if prefixes and prefixes[-1] == MOVIE_NAME:
                matches.append((at, bytes(view[at:at+n])))
        if len(matches) != 1:
            raise ValueError(f'Expected exactly one named AvatarRoom.swf, found {len(matches)}')
        start, movie = matches[0]
        if sha_bytes(movie) != MOVIE_SHA:
            raise ValueError('AvatarRoom.swf SHA does not match the original v40 extraction. '
                             'UPK has changed or a translation was already applied; refused.')
        patches = []
        counts = {}
        for chinese, english in GFX_LABELS.items():
            needle = b'labelID\0' + chinese.encode('utf-8') + b'\0'
            indexes = [m.start() for m in re.finditer(re.escape(needle), movie)]
            if len(indexes) != EXPECTED_COUNTS[chinese]:
                raise ValueError(f'Expected {EXPECTED_COUNTS[chinese]} {chinese} labelID fields; '
                                 f'found {len(indexes)}')
            available = len(chinese.encode('utf-8'))
            translation = english.encode('ascii').ljust(available, b' ')
            if len(translation) != available:
                raise ValueError('English replacement is too long')
            for idx in indexes:
                pos = start + idx + len(b'labelID\0')
                patches.append((pos, chinese.encode('utf-8'), translation))
            counts[chinese] = len(indexes)
        return movie, sorted(patches), counts


def game_running():
    if os.name != 'nt':
        return False
    try:
        run = subprocess.run(['tasklist', '/FO', 'CSV', '/NH'],
                             capture_output=True, text=True, errors='replace', timeout=15)
        if run.returncode:
            raise RuntimeError('Could not check tasklist; close TGame and rerun.')
        return any(row and row[0].casefold() == 'tgame.exe'
                   for row in csv.reader(run.stdout.splitlines()))
    except (OSError, subprocess.TimeoutExpired) as ex:
        raise RuntimeError('Cannot verify if TGame is running') from ex


def prepared_files(root):
    cfg = root / 'Config' / 'DefaultUI.ini'
    upk = root / 'CookedPC' / 'UI' / GFX_PACKAGE
    if not cfg.is_file() or not upk.is_file():
        raise FileNotFoundError('Expected DefaultUI.ini and ' + GFX_PACKAGE)
    cfg_data = cfg.read_bytes()
    cfg_sha = sha_bytes(cfg_data)
    files = []
    if cfg_sha == SOURCE_SHA:
        raw = decode(cfg_data)
        codec = 'utf-8-sig' if raw.startswith(b'\xef\xbb\xbf') else 'gb18030'
        original = raw.decode(codec)
        if original.encode(codec) != raw:
            raise ValueError('DefaultUI plaintext not safely roundtrippable')
        translated_text, rows = translated(original)
        if len(rows) != 109 or len(set(x[2] for x in rows)) != 72:
            raise ValueError('DefaultUI is not the verified v39 original')
        result = encode(translated_text.encode(codec))
        if sha_bytes(result) != V39_SHA:
            raise ValueError('v39 translator output is not byte-identical to approved translation')
        files.append((cfg, cfg_data, result))
        cfg_status = f'ORIGINAL: {len(rows)} source labels ready for verified v39 English conversion'
    elif cfg_sha == V39_SHA:
        cfg_status = 'v39 VERIFIED: config labels already English (will NOT reapply)'
    else:
        raise ValueError('Unrecognized DefaultUI.ini SHA256: ' + cfg_sha + '\n'
                         'Refusing to overwrite unverified client edits. '
                         'Use the original file and/or provide a read-only report.')
    movie, patches, counts = choose_movie(upk)
    # Prepare the GFX package entirely in memory; only exact fixed-length
    # labelID strings may differ. This does NOT change the UPK size or offsets.
    original_upk = upk.read_bytes()
    buf = bytearray(original_upk)
    for off, old, replacement in patches:
        if buf[off:off+len(old)] != old:
            raise ValueError('UPK label context changed during scan')
        if len(old) != len(replacement):
            raise ValueError('UPK byte-width mismatch')
        buf[off:off+len(old)] = replacement
    changed_upk = bytes(buf)
    if len(original_upk) != len(changed_upk):
        raise AssertionError('UPK changed size')
    files.append((upk, original_upk, changed_upk))
    return cfg_status, counts, files


def safe_atomic_write(path, data):
    fd, filename = tempfile.mkstemp(dir=path.parent, prefix='.nzqq_v42_', suffix='.tmp')
    try:
        with os.fdopen(fd, 'wb') as fp:
            fp.write(data)
            fp.flush()
            os.fsync(fp.fileno())
        os.replace(filename, path)
    finally:
        if os.path.exists(filename):
            os.unlink(filename)


def restore(root, backup_dir):
    manifest = backup_dir / 'v42_manifest.json'
    if not manifest.is_file():
        raise FileNotFoundError('No v42 manifest; no restoration attempted')
    state = json.loads(manifest.read_text(encoding='utf-8'))
    if state.get('game_root') != str(root):
        raise ValueError('Manifest belongs to a different game directory')
    # Preflight every file: do not begin restoring unless ALL current files
    # are still either their pre-v42 or post-v42 exact checksums.
    restore_plan = []
    for item in state.get('files', []):
        file = root / item['relative']
        backup = backup_dir / item['backup']
        if not backup.is_file() or sha_bytes(backup.read_bytes()) != item['before']:
            raise ValueError('Corrupt/missing backup: ' + str(backup))
        if not file.is_file():
            raise FileNotFoundError(str(file))
        now = sha_bytes(file.read_bytes())
        if now not in (item['before'], item['after']):
            raise ValueError('Refusing to overwrite newer edits: ' + str(file))
        if now == item['after'] and now != item['before']:
            restore_plan.append((file, backup.read_bytes()))
    if game_running():
        raise RuntimeError('TGame.exe is running; close game first')
    for file, data in restore_plan:
        safe_atomic_write(file, data)
        if sha_bytes(file.read_bytes()) != sha_bytes(data):
            raise ValueError('Restored bytes mismatch: ' + str(file))
        print('RESTORED', file)
    print('Recovery complete. Keep backup files for audit; no other translation patches were undone.')


def v42_main():
    p = argparse.ArgumentParser(description='NZQQ v42 source-verified Armory button translation')
    p.add_argument('--game-dir', required=True)
    p.add_argument('--backup-dir', default=str(Path.home() / 'Downloads' / 'NZQQ_Armory_v42_Backup'))
    opt = p.add_mutually_exclusive_group(required=True)
    opt.add_argument('--scan', action='store_true')
    opt.add_argument('--apply', action='store_true')
    opt.add_argument('--restore', action='store_true')
    args = p.parse_args()
    root = Path(args.game_dir).expanduser().resolve()
    backups = Path(args.backup_dir).expanduser().resolve()
    if args.restore:
        restore(root, backups)
        return
    if (backups / 'v42_manifest.json').is_file():
        data = json.loads((backups / 'v42_manifest.json').read_text(encoding='utf-8'))
        if data.get('game_root') != str(root):
            raise ValueError('Backup manifest was created for a different client')
        for entry in data.get('files', []):
            path = root / entry['relative']
            if not path.is_file() or sha_bytes(path.read_bytes()) != entry['after']:
                raise ValueError('Previous v42 run did not leave an identical final file: '
                                 + str(path) + '. Use --restore before retrying.')
        print('ALREADY INSTALLED: v42 checksums match; no changes made.')
        return
    cfg_status, counts, files = prepared_files(root)
    print('DefaultUI.ini:', cfg_status)
    print('Verified AvatarRoom.swf labelID entries:', counts)
    print('Changes ready:', [str(p.relative_to(root)) for p, _, new in files])
    print('Unresolved sources (not modified):', ', '.join(UNRESOLVED))
    if args.scan:
        print('READ-ONLY SCAN COMPLETE: 0 files modified')
        return
    if game_running():
        raise RuntimeError('TGame.exe is running. Close the game before applying.')
    if backups.exists() and any(backups.iterdir()):
        raise FileExistsError('Existing v42 backup directory not empty: ' + str(backups))
    backups.mkdir(parents=True, exist_ok=True)
    manifest_rows = []
    for ix, (path, previous, new) in enumerate(files):
        # Re-check no edits occurred after preparing the patch.
        if path.read_bytes() != previous:
            raise ValueError('Game file changed during patch preparation: ' + str(path))
        backup_name = 'source_%d.bak' % ix
        target = backups / backup_name
        with target.open('xb') as fp:
            fp.write(previous)
            fp.flush()
            os.fsync(fp.fileno())
        if sha_bytes(target.read_bytes()) != sha_bytes(previous):
            raise ValueError('Backup checksum mismatch: ' + str(path))
        manifest_rows.append(dict(relative=str(path.relative_to(root)),
                                  backup=backup_name,before=sha_bytes(previous),after=sha_bytes(new)))
    state = dict(version=42,game_root=str(root),files=manifest_rows)
    (backups / 'v42_manifest.json').write_text(json.dumps(state,indent=2),encoding='utf-8')
    try:
        for path, previous, new in files:
            safe_atomic_write(path, new)
            if sha_bytes(path.read_bytes()) != sha_bytes(new):
                raise ValueError('After-write checksum mismatch: ' + str(path))
            print('PATCHED', path)
    except Exception:
        print('Partial v42 installation possible. Close TGame and run --restore with '
              'the SAME game/backup directories; backups remain intact.',file=sys.stderr)
        raise
    print('v42 applied. Restart TGame to load updated UI text.')
    print('NOTE: Some screenshot labels remain unresolved; no unsupported edits made.')

if __name__ == '__main__':
    v42_main()
