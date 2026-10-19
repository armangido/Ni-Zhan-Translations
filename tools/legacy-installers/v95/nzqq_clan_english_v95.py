#!/usr/bin/env python3
"""NZQQ v95 follow-up: conservative, self-contained Clan translation scanner/installer.

Only touches standalone UTF-8 text slots in Clan movie byte regions identified
by the user's installed v94 plan. Preserves file size and all other bytes.

Read-only preflight:
 py -3.12 nzqq_clan_english_v95.py --game-dir "D:\\WeGame\\逆战(30)\\TGame" --plan
Apply on top of v94 (TGame closed):
 py -3.12 nzqq_clan_english_v95.py --game-dir "D:\\WeGame\\逆战(30)\\TGame" --apply
Restore just v95 edits (preserving v94):
 py -3.12 nzqq_clan_english_v95.py --game-dir "D:\\WeGame\\逆战(30)\\TGame" --restore

No dependencies or whole-file backups. Rollback journal stays beside the script.
Unknown/changed package layouts or compressed strings are NOT automatically
patched. Clipped English text needs separate GFX layout investigation.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import mmap
import os
import sys
from pathlib import Path

VERSION = 95
BLOCK = 4 * 1024 * 1024
# Exact v94 package/cluster fingerprints, taken from the user's v93 scan + v94 plan.
# v94 original *and* v94-patched anchor bytes are accepted to support partial installs.
REFS = {'CookedPC/UI/TGUI_Movies.upk': {'size': 110372279, 'original_sha256': '515721dc1aaa79c051711e5a12c79f49542329b318caa7732a997fc33044929e', 'windows': [{'start': 19512564, 'end': 19709164, 'anchors': [{'offset': 19535092, 'before': 'e68898e9989fe5908de78987', 'after': '436c616e2043617264202020', 'source': '战队名片'}, {'offset': 19572919, 'before': 'e78eb0e4bbbbe9989fe995bf', 'after': '4c6561646572202020202020', 'source': '现任队长'}, {'offset': 19587164, 'before': 'e59ca8e7babfe4babae695b02fe680bbe4babae695b0', 'after': '4f6e6c696e652f546f74616c20202020202020202020', 'source': '在线人数/总人数'}, {'offset': 19597831, 'before': 'e9989fe59198e698b5e7a7b0', 'after': '4e69636b6e616d6520202020', 'source': '队员昵称'}, {'offset': 19598117, 'before': 'e8818ce58aa1', 'after': '526f6c652020', 'source': '职务'}, {'offset': 19598689, 'before': 'e68890e59198e58886e7bb84', 'after': '47726f757020202020202020', 'source': '成员分组'}, {'offset': 19600710, 'before': 'e69fa5e79c8be887aae5b7b1', 'after': '566965772053656c66202020', 'source': '查看自己'}, {'offset': 19603608, 'before': 'e68898e9989fe68890e59198', 'after': '4d656d626572732020202020', 'source': '战队成员'}, {'offset': 19650412, 'before': 'e4bb8ae697a5e7a7afe58886', 'after': '546f64617920507473202020', 'source': '今日积分'}, {'offset': 19650791, 'before': 'e68898e9989fe585ace5918a', 'after': '436c616e204e6f7469636520', 'source': '战队公告'}]}]}, 'CookedPC/UI/TGUI_Movies_NewUI.upk': {'size': 203473453, 'original_sha256': '823fe4a9b936b1713ccf07d1a6dfd32435f67c85995eafd5adecfcdd9d4cc5c2', 'windows': [{'start': 41996125, 'end': 42177639, 'anchors': [{'offset': 42018653, 'before': 'e59ca8e7babfe4babae695b02fe680bbe4babae695b0', 'after': '4f6e6c696e652f546f74616c20202020202020202020', 'source': '在线人数/总人数'}, {'offset': 42029355, 'before': 'e9989fe59198e698b5e7a7b0', 'after': '4e69636b6e616d6520202020', 'source': '队员昵称'}, {'offset': 42029641, 'before': 'e8818ce58aa1', 'after': '526f6c652020', 'source': '职务'}, {'offset': 42030213, 'before': 'e68890e59198e58886e7bb84', 'after': '47726f757020202020202020', 'source': '成员分组'}, {'offset': 42032495, 'before': 'e69fa5e79c8be887aae5b7b1', 'after': '566965772053656c66202020', 'source': '查看自己'}, {'offset': 42082497, 'before': 'e78eb0e4bbbbe9989fe995bf', 'after': '4c6561646572202020202020', 'source': '现任队长'}, {'offset': 42115081, 'before': 'e4bb8ae697a5e7a7afe58886', 'after': '546f64617920507473202020', 'source': '今日积分'}, {'offset': 42115460, 'before': 'e68898e9989fe585ace5918a', 'after': '436c616e204e6f7469636520', 'source': '战队公告'}, {'offset': 42115880, 'before': 'e68898e9989fe68d90e78cae', 'after': '446f6e617465202020202020', 'source': '战队捐献'}, {'offset': 42122474, 'before': 'e68898e9989fe5908de78987', 'after': '436c616e2043617264202020', 'source': '战队名片'}]}, {'start': 42538997, 'end': 42690844, 'anchors': [{'offset': 42574818, 'before': 'e78eb0e4bbbbe9989fe995bf', 'after': '4c6561646572202020202020', 'source': '现任队长'}, {'offset': 42587076, 'before': 'e59ca8e7babfe4babae695b02fe680bbe4babae695b0', 'after': '4f6e6c696e652f546f74616c20202020202020202020', 'source': '在线人数/总人数'}, {'offset': 42597711, 'before': 'e9989fe59198e698b5e7a7b0', 'after': '4e69636b6e616d6520202020', 'source': '队员昵称'}, {'offset': 42597997, 'before': 'e8818ce58aa1', 'after': '526f6c652020', 'source': '职务'}, {'offset': 42598569, 'before': 'e68890e59198e58886e7bb84', 'after': '47726f757020202020202020', 'source': '成员分组'}, {'offset': 42600851, 'before': 'e69fa5e79c8be887aae5b7b1', 'after': '566965772053656c66202020', 'source': '查看自己'}, {'offset': 42628955, 'before': 'e68898e9989fe585ace5918a', 'after': '436c616e204e6f7469636520', 'source': '战队公告'}, {'offset': 42629380, 'before': 'e68898e9989fe68d90e78cae', 'after': '446f6e617465202020202020', 'source': '战队捐献'}, {'offset': 42635188, 'before': 'e68898e9989fe5908de78987', 'after': '436c616e2043617264202020', 'source': '战队名片'}, {'offset': 42637993, 'before': 'e69fa5e79c8be4bb93e5ba93', 'after': '53746f726167652020202020', 'source': '查看仓库'}]}]}, 'CookedPC/UI/TGUI_Movies_NewUI_Two.upk': {'size': 105570169, 'original_sha256': '1efb4c9a7bcfb8f2a99994e51e42a521d256ca873a3d5f9744622a3b00a28df2', 'windows': [{'start': 10283602, 'end': 10465144, 'anchors': [{'offset': 10306130, 'before': 'e59ca8e7babfe4babae695b02fe680bbe4babae695b0', 'after': '4f6e6c696e652f546f74616c20202020202020202020', 'source': '在线人数/总人数'}, {'offset': 10316832, 'before': 'e9989fe59198e698b5e7a7b0', 'after': '4e69636b6e616d6520202020', 'source': '队员昵称'}, {'offset': 10317118, 'before': 'e8818ce58aa1', 'after': '526f6c652020', 'source': '职务'}, {'offset': 10317398, 'before': 'e69c80e8bf91e4b880e6aca1e59ca8e7babf', 'after': '4c617374204f6e6c696e6520202020202020', 'source': '最近一次在线'}, {'offset': 10317690, 'before': 'e68890e59198e58886e7bb84', 'after': '47726f757020202020202020', 'source': '成员分组'}, {'offset': 10319972, 'before': 'e69fa5e79c8be887aae5b7b1', 'after': '566965772053656c66202020', 'source': '查看自己'}, {'offset': 10369974, 'before': 'e78eb0e4bbbbe9989fe995bf', 'after': '4c6561646572202020202020', 'source': '现任队长'}, {'offset': 10402558, 'before': 'e4bb8ae697a5e7a7afe58886', 'after': '546f64617920507473202020', 'source': '今日积分'}, {'offset': 10402937, 'before': 'e68898e9989fe585ace5918a', 'after': '436c616e204e6f7469636520', 'source': '战队公告'}, {'offset': 10403357, 'before': 'e68898e9989fe68d90e78cae', 'after': '446f6e617465202020202020', 'source': '战队捐献'}]}]}}

# Target the NEW screenshot: don't revisit v94's already-patched UI labels.
# English strings MUST fit in the original UTF-8 byte slots with ASCII space padding.
TEXT = {
    '设置徽章': 'Set Emblem',
    '战队管理': 'Clan Mgmt',
    '分组管理': 'Group Mgmt',
    '投诉管理': 'Complaints',
    '仓库管理': 'Storage Mgmt',
    '添加成员': 'Add Member',
    '任命职位': 'Assign Role',
    '批量删除': 'Bulk Remove',
    '批量任命': 'Bulk Assign',
    '批量分组': 'Bulk Group',
    '青铜级': 'Bronze',
    '贫瘠之地': 'Barren Land',
}
# Only survey these terms; the source / context must be investigated separately.
DIAGNOSTIC_TEXT = [
    'Clan announcement', 'Clan announcement (up', '0~49Players', '49Players',
    '设置徽章', '战队管理', '分组管理', '投诉管理', '仓库管理',
    '添加成员', '任命职位', '批量删除', '批量任命', '批量分组',
    '青铜级', '贫瘠之地',
]


def digest_file(path):
    h = hashlib.sha256()
    with path.open('rb') as f:
        while x := f.read(BLOCK):
            h.update(x)
    return h.hexdigest()


def json_write(path, payload):
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_name(path.name + '.writing')
    with tmp.open('w', encoding='utf-8') as f:
        json.dump(payload, f, indent=2, ensure_ascii=False)
        f.write('\n')
        f.flush()
        os.fsync(f.fileno())
    tmp.replace(path)


def root_file(root, rel):
    path = (root / Path(*rel.split('/'))).resolve()
    path.relative_to(root)
    return path


def anchor_status(mm, win):
    checked = []
    for a in win['anchors']:
        src = bytes.fromhex(a['before']); dest = bytes.fromhex(a['after'])
        off = a['offset']
        data = mm[off:off + len(src)]
        state = ('v94_original' if data == src else
                 'v94_english' if data == dest else 'MISMATCH')
        checked.append({'offset': off, 'source': a['source'], 'state': state})
    valid = len(checked) >= 6 and all(a['state'] != 'MISMATCH' for a in checked)
    return valid, checked


def hit_offsets(mm, phrase, cap=300):
    out = []
    ptr = 0
    while len(out) < cap:
        pos = mm.find(phrase, ptr)
        if pos < 0: break
        out.append(pos)
        ptr = pos + len(phrase)
    truncated = mm.find(phrase, ptr) >= 0
    return out, truncated


def han_edge(fragment):
    if len(fragment) != 3 or fragment[0] not in (0xe3,0xe4,0xe5,0xe6,0xe7,0xe8,0xe9):
        return False
    try:
        ch = fragment.decode('utf-8')
        return '\u3400' <= ch <= '\u9fff'
    except UnicodeError:
        return False


def is_independent(mm, off, length):
    # Never replace a subphrase embedded in a longer Chinese field.
    left = mm[off - 3:off] if off >= 3 else b''
    right = mm[off + length:off + length + 3]
    return not han_edge(left) and not han_edge(right)


def scan(root):
    output = []
    for rel, ref in REFS.items():
        p = root_file(root, rel)
        row = {'target_file': rel, 'size_expected': ref['size'], 'windows': [],
               'operations': [], 'unpatched_observations': [], 'status': 'unscanned'}
        if not p.is_file():
            row['status'] = 'missing_file'; output.append(row); continue
        if p.stat().st_size != ref['size']:
            row['status'] = 'size_mismatch';row['size_actual'] = p.stat().st_size
            output.append(row);continue
        row['source_sha256'] = digest_file(p)
        with p.open('rb') as f, mmap.mmap(f.fileno(), 0, access=mmap.ACCESS_READ) as mm:
            good_windows=[]
            for window in ref['windows']:
                valid, anchors = anchor_status(mm, window)
                row['windows'].append({'start':window['start'],'end':window['end'],
                                       'anchor_valid': valid,'anchors':anchors})
                if valid:good_windows.append(window)
            if not good_windows:
                row['status']='no_v94_clan_fingerprint'
            else:
                row['status']='anchored'
            seen_ranges=[]
            for name, english in sorted(TEXT.items(), key=lambda p: -len(p[0])):
                src = name.encode('utf-8')
                dest = english.encode('utf-8')
                if len(dest)>len(src):raise ValueError('replacement exceeds source: '+name)
                padded = dest + b' ' * (len(src)-len(dest))
                found, truncated = hit_offsets(mm, src)
                if truncated:
                    row['status']='truncated_matches'
                for off in found:
                    scope = next((w for w in good_windows if w['start']<=off and off+len(src)<=w['end']),None)
                    if scope is None:
                        row['unpatched_observations'].append({'source':name,'offset':off,'reason':'outside validated Clan region'})
                        continue
                    if any(off < right and left < off + len(src) for left,right in seen_ranges):
                        row['unpatched_observations'].append({'source':name,'offset':off,'reason':'overlaps longer match'})
                        continue
                    if not is_independent(mm,off,len(src)):
                        row['unpatched_observations'].append({'source':name,'offset':off,'reason':'embedded inside longer Chinese text'})
                        continue
                    op={'offset':off,'source':name,'english':english,
                        'before_hex':src.hex(),'after_hex':padded.hex(),
                        'length':len(src), 'window_start':scope['start']}
                    row['operations'].append(op)
                    seen_ranges.append((off,off+len(src)))
            for term in DIAGNOSTIC_TEXT:
                if term in TEXT:continue
                offsets,truncated=hit_offsets(mm,term.encode('ascii'),80)
                row['unpatched_observations'].extend({
                    'source':term,'offset':off,'reason':'diagnostic only; clipping/layout is not proved from bytes'
                } for off in offsets if any(w['start']<=off<w['end'] for w in good_windows))
            row['operations'].sort(key=lambda x:x['offset'])
            if any(a['offset']+a['length']>b['offset'] for a,b in zip(row['operations'],row['operations'][1:])):
                raise ValueError('overlapping operations')
        output.append(row)
    return output


def mutate(path, operations, reverse=False, accept_mixed=False):
    changed=[]
    try:
        with path.open('r+b',buffering=0) as f:
            for op in operations:
                pos = op['offset']
                before = bytes.fromhex(op['before_hex']);after=bytes.fromhex(op['after_hex'])
                old,new=(after,before) if reverse else (before,after)
                f.seek(pos)
                actual=f.read(len(old))
                if accept_mixed and actual==new:continue
                if actual !=old:raise ValueError(f'unexpected bytes at {path.name}+0x{pos:x}')
                f.seek(pos);f.write(new);changed.append((pos,actual))
            f.flush();os.fsync(f.fileno())
    except BaseException:
        with path.open('r+b',buffering=0) as f:
            for pos,value in reversed(changed):f.seek(pos);f.write(value)
            f.flush();os.fsync(f.fileno())
        raise


def virtual_hash(path,operations,source_side=True):
    # Reconstruct the expected original hash, even if part of a patch was
    # interrupted, by normalizing all slots to the recorded original bytes.
    h=hashlib.sha256();at=0
    with path.open('rb') as f:
        for op in operations:
            remaining=op['offset']-at
            if remaining<0:raise ValueError('overlap in hash stream')
            while remaining:
                b=f.read(min(remaining,BLOCK))
                if not b:raise ValueError('short package')
                h.update(b);remaining-=len(b)
            old=bytes.fromhex(op['before_hex']);new=bytes.fromhex(op['after_hex'])
            data=f.read(len(old))
            if data not in (old,new):raise ValueError('unexpected altered bytes')
            h.update(old if source_side else new)
            at=op['offset']+len(old)
        while b:=f.read(BLOCK):h.update(b)
    return h.hexdigest()


def manifest(output_dir, rows):
    for row in rows:
        if row['status']=='missing_file':continue
        rel=row['target_file']
        path=output_dir.joinpath(*rel.split('/'))/'v95.json'
        json_write(path,{'schema_version':1,'version':95,'target_file':rel,
                         'source_sha256':row.get('source_sha256'),
                         'status':'source matched; in-game unverified',
                         'operations':[{'type':'gfx_fixed_utf8',**a} for a in row['operations']],
                         'unpatched_observations':row['unpatched_observations'],
                         'windows':row['windows']})


def restore(root,receipt):
    if not receipt.is_file():raise ValueError('v95 recovery journal missing')
    data=json.loads(receipt.read_text(encoding='utf-8'))
    if data['version']!=95 or Path(data['root']).resolve()!=root:raise ValueError('wrong v95 recovery journal')
    if data['status']=='restored':
        print('V95 already restored');return
    rows=[x for x in data['files'] if x['operations']]
    for row in rows:
        path=root_file(root,row['target_file'])
        if not path.is_file() or path.stat().st_size != row['size_expected']:
            raise ValueError('restore blocked, package missing or size differs')
        if virtual_hash(path,row['operations']) != row['source_sha256']:
            raise ValueError('restore blocked: package modified outside known v95 slots')
    for row in rows:
        path=root_file(root,row['target_file'])
        mutate(path,row['operations'],reverse=True,accept_mixed=True)
        if digest_file(path)!=row['source_sha256']:raise ValueError('restore sha mismatch')
        print('RESTORED',row['target_file'])
    data['status']='restored';json_write(receipt,data)


def main(argv=None):
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--game-dir',type=Path,required=True)
    choice=ap.add_mutually_exclusive_group()
    choice.add_argument('--plan',action='store_true')
    choice.add_argument('--apply',action='store_true')
    choice.add_argument('--restore',action='store_true')
    ap.add_argument('--output',type=Path,default=Path('NZQQ_Clan_v95_Plan.json'))
    ap.add_argument('--receipt',type=Path,default=Path('NZQQ_Clan_v95_Recovery.json'))
    args=ap.parse_args(argv)
    root=args.game_dir.expanduser().resolve()
    if not root.is_dir():ap.error('game directory not found')
    try:
        if args.restore:
            restore(root,args.receipt);return 0
        if args.apply and args.receipt.is_file():
            old=json.loads(args.receipt.read_text(encoding='utf-8'))
            if old.get('status')=='installed' and old.get('version')==95 and Path(old.get('root','')).resolve()==root:
                for row in old['files']:
                    path=root_file(root,row['target_file'])
                    if not path.is_file() or path.stat().st_size!=row['size_expected']:
                        raise ValueError('v95 install state changed: size')
                    if virtual_hash(path,row['operations'])!=row['source_sha256']:
                        raise ValueError('v95 install state changed: bytes outside patched slots')
                    with path.open('rb') as f:
                        for op in row['operations']:
                            f.seek(op['offset'])
                            if f.read(op['length'])!=bytes.fromhex(op['after_hex']):
                                raise ValueError('v95 install state changed: patch slot')
                print('V95 ALREADY INSTALLED; nothing changed')
                return 0
        rows=scan(root)
        found={name:0 for name in TEXT}
        installed={name:0 for name in TEXT}
        for row in rows:
            for op in row['operations']:
                installed[op['source']]+=1
            for obs in row['unpatched_observations']:
                if obs['source'] in found:
                    found[obs['source']]+=1
        for name,count in installed.items():
            found[name]+=count
        summary={'schema_version':1,'version':95,'root':str(root),'mode':'read_only' if not args.apply else 'apply_candidate',
                 'proposed_operations':sum(len(r['operations']) for r in rows),
                 'per_string':{name:{'patchable':installed[name],'unpatched_or_outside':found[name]-installed[name],
                                       'present_in_scanned_packages':found[name]>0} for name in TEXT},
                 'unlocated_raw_strings':[name for name,count in found.items() if count==0],
                 'files':rows,
                 'notes':['Only exact UTF-8 matches within v94-verified Clan regions are patchable',
                          'Fixed byte length with padding; nothing outside Clan windows is changed',
                          'Blue and gold rank/territory text may be dynamic or encrypted, report as unlocated if absent',
                          'Clipped English labels require separate movie text-field/layout repair']}
        json_write(args.output,summary)
        manifest(args.output.parent/'NZQQ_Clan_v95_Manifests',rows)
        print('V95 CLAN PLAN: target replacements',summary['proposed_operations'])
        for row in rows:
            print(' ',row['target_file'],row['status'],'changes',len(row['operations']),'unpatched',len(row['unpatched_observations']))
        print('REPORT',args.output.resolve())
        if not args.apply:
            print('READ-ONLY; no game files modified');return 0
        jobs=[r for r in rows if r['operations']]
        if not jobs:
            print('NO SAFE ADDITIONAL UTF-8 EDITS: upload v95 plan to investigate packed/movie sources');return 2
        if args.receipt.is_file():
            old=json.loads(args.receipt.read_text(encoding='utf-8'))
            if old.get('status')!='restored':
                print('Previous v95 journal exists; no changes made. Use --restore if appropriate.');return 2
        # Establish exact snapshots; do not touch files until every preflight is done.
        for row in jobs:
            path=root_file(root,row['target_file'])
            if digest_file(path)!=row['source_sha256']:raise ValueError('file changed during v95 scan: '+str(path))
            with path.open('rb') as f:
                for op in row['operations']:
                    f.seek(op['offset']);b=f.read(op['length'])
                    if b != bytes.fromhex(op['before_hex']):raise ValueError('source bytes changed after plan')
        recovery={'version':95,'root':str(root),'status':'prepared','files':jobs,
                  'instructions':'Keep this journal for --restore; v94 is preserved.'}
        json_write(args.receipt,recovery)
        completed=[]
        try:
            for row in jobs:
                path=root_file(root,row['target_file'])
                mutate(path,row['operations']);completed.append(row)
                if digest_file(path)!=virtual_hash(path,row['operations'],source_side=False):
                    raise ValueError('postwrite checksum failed')
                if virtual_hash(path,row['operations']) != row['source_sha256']:
                    raise ValueError('outside-slot bytes changed during apply')
                print('PATCHED',row['target_file'],len(row['operations']))
        except BaseException:
            for row in reversed(completed):
                try:mutate(root_file(root,row['target_file']),row['operations'],reverse=True,accept_mixed=True)
                except Exception as e:print('ROLLBACK ERROR',row['target_file'],str(e),file=sys.stderr)
            recovery['status']='rollback_attempted';json_write(args.receipt,recovery)
            raise
        recovery['status']='installed';json_write(args.receipt,recovery)
        print('V95 INSTALLED. Keep',args.receipt.resolve())
        return 0
    except (OSError,ValueError,KeyError) as exc:
        print('ERROR:',str(exc),file=sys.stderr);return 2


if __name__=='__main__':
    raise SystemExit(main())
