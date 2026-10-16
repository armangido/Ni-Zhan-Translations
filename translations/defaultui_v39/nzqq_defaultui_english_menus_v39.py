#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""NZQQ v39 Store/Armory/menu display text translation (F4-encrypted DefaultUI.ini).

Standalone translation source, not a redistributed game asset. Only works on
verified original DefaultUI.ini with the expected sha256 and restores the exact
original file using its own backup. Does not affect UPK, IDs, or gameplay.

py -3.12 nzqq_defaultui_english_menus_v39.py --game-dir "D:\\WeGame\\逆战(30)\\TGame" --scan
py -3.12 nzqq_defaultui_english_menus_v39.py --game-dir "D:\\WeGame\\逆战(30)\\TGame" --apply
py -3.12 nzqq_defaultui_english_menus_v39.py --game-dir "D:\\WeGame\\逆战(30)\\TGame" --restore
Requires the cryptography Python package, closes TGame before application.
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


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--game-dir', required=True)
    p.add_argument('--backup-dir', default=str(Path.home()/'Downloads'/'NZQQ_DefaultUI_v39_Backup'))
    group = p.add_mutually_exclusive_group(required=True)
    for cmd in ('scan', 'apply', 'restore'):
        group.add_argument('--'+cmd, action='store_true')
    args = p.parse_args()
    root = Path(args.game_dir).expanduser().resolve()
    game = root/'Config'/'DefaultUI.ini'
    backup_dir = Path(args.backup_dir).expanduser().resolve()
    backup = backup_dir/'DefaultUI.ini.before_v39'
    manifest = backup_dir/'v39_manifest.json'
    if args.restore:
        if not backup.exists() or not manifest.exists():
            raise FileNotFoundError('Cannot restore without verified v39 backup and manifest')
        state = json.loads(manifest.read_text('utf-8'))
        if (state.get('game_dir') != str(root) or state.get('before') != digest(backup.read_bytes())
                or state.get('after') != digest(game.read_bytes()) or state.get('before') != SOURCE_SHA):
            raise ValueError('Restore refused: original/current file differs from recorded v39 state')
        atomic_write(game, backup.read_bytes())
        print('Restored exact pre-v39 DefaultUI.ini')
        return
    original = game.read_bytes()
    if digest(original) != SOURCE_SHA:
        if manifest.is_file():
            state = json.loads(manifest.read_text('utf-8'))
            if state.get('after') == digest(original) and state.get('game_dir') == str(root):
                print('v39 already installed; no changes required')
                return
        raise ValueError('DefaultUI.ini differs from verified v39 source; refused to overwrite newer edits')
    raw = decode(original)
    codec = 'utf-8-sig' if raw.startswith(b'\xef\xbb\xbf') else 'gb18030'
    before = raw.decode(codec)
    if before.encode(codec) != raw:
        raise ValueError('Unable to round-trip source text')
    after, changes = translated(before)
    out = encode(after.encode(codec))
    if len(changes) != 109 or len(set(old for _,_,old,_ in changes)) != 72:
        raise ValueError('Unexpected v39 translation coverage; refusing partial patch')
    print('v39 translated', len(changes), 'labels across', len(set(x[2] for x in changes)), 'source phrases')
    if args.scan:
        print('Read-only scan; sha256(after) =', digest(out))
        return
    if backup.exists() or manifest.exists():
        raise FileExistsError('Existing v39 recovery files: inspect before retrying; no overwrite')
    backup_dir.mkdir(parents=True, exist_ok=True)
    with backup.open('xb') as f:
        f.write(original); f.flush(); os.fsync(f.fileno())
    if digest(backup.read_bytes()) != SOURCE_SHA:
        raise ValueError('Backup checksum mismatch; game unchanged')
    state = {'game_dir':str(root), 'version':VERSION, 'before':SOURCE_SHA,
             'after':digest(out), 'file':'DefaultUI.ini'}
    manifest.write_text(json.dumps(state, indent=2), encoding='utf-8')
    atomic_write(game, out)
    print('Applied v39 to', game)

if __name__ == '__main__':
    main()
