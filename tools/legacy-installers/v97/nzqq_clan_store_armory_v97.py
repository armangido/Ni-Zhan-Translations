#!/usr/bin/env python3
"""NZQQ v97 Clan + Store/Armory + Shards text audit: guarded same-size UTF-8 patch.

No installs; Python 3.12. Existing v94/v95/v96 changes are preserved.
 --plan (default) : read-only plan + per-package JSON files.
 --apply          : guarded in-place edits with small rollback receipt.
 --restore        : revert only edits performed by v97.

Important: only source-verified text entries inside validated Clan windows or
Shard- and Store-specific source clusters are considered. Does not modify font/layout,
F4 configs, compressed resources, or server-provided text. Short strings are
chosen to reduce clipped controls; in-game confirmation is still required.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import mmap
import os
import sys
from collections import Counter
from pathlib import Path

VERSION = 97
BLOCK = 4 * 1024 * 1024
# These exact regions/anchors are from the user's v94 plan. Both untouched
# Chinese bytes and the v94 replacement are legitimate states. The anchors
# below are deliberately NOT the strings changed by the v95 update.
CLAN_REGIONS = {
 'TGUI_Movies.upk': {
  'size':110372279,
  'windows':[(19512564,19709164,[
   (19535092,'战队名片','Clan Card'),(19587164,'在线人数/总人数','Online/Total'),
   (19597831,'队员昵称','Nickname'),(19603608,'战队成员','Members'),
   (19650791,'战队公告','Clan Notice')])]},
 'TGUI_Movies_NewUI.upk': {
  'size':203473453,
  'windows':[(41996125,42177639,[
   (42018653,'在线人数/总人数','Online/Total'),(42029355,'队员昵称','Nickname'),
   (42029641,'职务','Role'),(42115081,'今日积分','Today Pts'),
   (42122474,'战队名片','Clan Card')]),
   (42538997,42690844,[
   (42574818,'现任队长','Leader'),(42587076,'在线人数/总人数','Online/Total'),
   (42597711,'队员昵称','Nickname'),(42628955,'战队公告','Clan Notice'),
   (42635188,'战队名片','Clan Card')])]},
 'TGUI_Movies_NewUI_Two.upk': {
  'size':105570169,
  'windows':[(10283602,10465144,[
   (10306130,'在线人数/总人数','Online/Total'),(10316832,'队员昵称','Nickname'),
   (10317118,'职务','Role'),(10402558,'今日积分','Today Pts'),
   (10402937,'战队公告','Clan Notice')])]}
}

# Only replace complete, exact UTF-8 byte sequences; UTF-8 byte length is
# preserved with ASCII spaces. Chinese descriptions and dynamic text that
# exceed available width are not blindly edited.
CLAN = {
 '移交战队':'Hand Over', '重置安全码':'Reset Code', '认证邮箱':'Verify Email',
 '战队留言':'Clan Message', '战队改名':'Rename Clan',
 '无需审批':'Auto Approve','需要审批':'Approval Req','不招募成员':'Recruit Closed',
 '应用设置':'Apply','申请时间':'Applied At','玩家操作':'Actions',
 '同意':'Accept','拒绝':'Reject',
 '组名(4个字节)':'Group (4B)','组名(4个字符)':'Group (4 chars)',
 '组名(4个字)':'Group (4 chars)',
 '成员数':'Members','操作':'Action','更名':'Rename','新增':'Add',
 '投诉管理说明':'Complaint Guide','辱骂投诉':'Abuse','外挂投诉':'Cheating',
 '其他投诉':'Other','仓库容量':'Capacity','支持四字节':'Up to 4 Bytes',
 '此页面仅队长可以查看和操作':'Leader only: view and manage',
 'Edit 认证邮箱':'Verify Email', '改名':'Rename',
 '此页面仅战队队长、荣誉队长和副队长可见':'Leaders and vice captains only',
 '此页面仅战队队长，荣誉队长和副队长可见':'Leaders and vice captains only',
 '显示被投诉成员的昵称及被投诉次数（一月内）':'Shows reported members and monthly complaint counts',
 '战队资金捐献TOP10排行榜（每小时刷新一次）':'Top 10 Donors (hourly update)',
 '战队资金捐献 TOP10 排行榜（每小时刷新一次）':'Top 10 Donors (hourly update)',
 '选择主战区（最多选择两个主战区）':'Choose up to two primary regions',
 '选择主战区（最多选择两个）':'Choose up to two primary regions',
 '仅战队队长和荣誉队长可见':'Leaders only',
 '确认提交':'Submit','选择主战区':'Primary Region',
 '战队资金捐献TOP10排行榜（每小时刷新一次）':'Top 10 Donors (hourly update)',
 '数量':'Count','保存':'Save',
 '青铜级':'Bronze','贫瘠之地':'Barren Land'
}
# ASCII replacements must not change unrelated parts of the UI. These are
# scanned only inside verified Clan regions. Clipped GUI labels can sometimes
# be fixed by shorter values; actual font metrics remain client-dependent.
CLAN_ENGLISH = {
 # Do not patch partial notice prefixes: a remaining '(up to N chars)'
 # suffix could corrupt the visible label. We only accept a complete field.
 'Clan announcement (up to 50 characters)':'Clan Notice',
 'Clan announcement (up to 100 characters)':'Clan Notice',
 'Reputation List':'Rep. List',
 'Reputation Li':'Rep. List',
 'Group Mgmt':'Groups', 'Storage Mgr':'Storage', 'Clan Mgmt':'Manage',
 'Group Mgml':'Groups', 'Add Mem':'Invite', 'Add Member':'Invite',
 'Recruim':'Recruit', 'Recruitment':'Recruit',
 'Recruitm':'Recruit', 'Group Po':'Points',
 '0 [ 0~49Players ]':'0 [0-49 Players]',
 'Player Nar':'Player', 'Player Name':'Player',
 'Group Management':'Groups', 'Storage Management':'Storage',
 'Clan Management':'Manage', 'Reputation Guide':'Rep. Guide',
 'Complaint Management':'Complaints',
}
SHARD = {
 '碎片清单':'Shard List', '查看全部奖励':'View All Rewards',
 '奖励清单':'Rewards', '合成一次':'Craft Once', '本次免费':'Free Now',
 '合成十次':'Craft x10', '消耗9碎片':'9 Shards',
 '跳过动画':'Skip Anim', '本周进度':'This Week',
 '规则说明':'Rules', '碎片兑换':'Shard Trade',
 '暂未开放':'Coming Soon', '本期精品道具':'Featured Items',
 '开始自选':'Choose Items', '关闭':'Close',
 '开始合成':'Start Craft',
 '在开始合成之前，您可以对奖池进行重置，重新生成您的抽奖表':'Before crafting, reset the pool to generate a new prize list.',
 '开始合成之后，您将不能重置奖池，直到将本轮道具全部合成完毕':'Once crafting starts, you cannot reset until all items are crafted.',
 '您可以从本期自选道具中任意选择2个道具，生成你本次的抽奖列表':'Choose any 2 items to create your prize pool.',
 '您可以从本期自选道具中任意选择 2 个道具，生成你本次的抽奖列表':'Choose any 2 items to create your prize pool.',
}
# Strong labels unlikely to occur in other interfaces. Requiring multiple
# nearby originals makes raw substring patching more conservative.
SHARD_STRONG = ('碎片清单','查看全部奖励','本期精品道具','开始自选',
                '碎片兑换','合成十次','跳过动画','奖励清单')
# High-confidence Chinese snippets seen in screenshots; kept as audit-only
# until their actual binary slots and container are understood.
AUDIT_ONLY = {
 'shards': [
  '您可以从本期自选道具中任意选择', '在开始合成之前', '开始合成之后',
  '本期精品道具','本周进度','合成一次','合成十次',
  '碎片清单','奖励清单','规则说明','关闭'],
 'clan': [
  '主战区','搜索战队','查看本队排名','搜索结果','积分排行榜每小时更新一次',
  'Clan signature file (up','Clan history (up','Clan personnel (up',
  'Clan announcement (up','Reputation Li','青铜级','贫瘠之地',
  'Clan','Today','Recruitm', '战队资金捐献',
  '此页面仅战队队长','选择主战区','队长才可以',
  '查看全部奖励','需要审批','投诉管理说明'],
 'store':['热门活动','非卖品','已持有','月券商城','月券可以通过',
          'Character','Battle Pass','Not for Sale','Previous']
}

# v97: screenshot-derived translations, scoped to validated Clan movie regions.
# Do not patch free-standing short tokens like 无, 青铜级, or 贫瘠之地 unless
# the string's provenance is confirmed: these may come from live Clan data.
CLAN.update({
 '主战区':'Region','搜索战队':'Find Clan',
 '查看本队排名':'My Rank','搜索结果':'Results',
 '积分排行榜每小时更新一次':'Rankings update hourly',
 '积分排行榜每小时更新一次。':'Rankings update hourly.',
 '战队名会在排行榜中显示，方便其他人更好地了解并加入您的战队。':
    'Your clan name appears in rankings so others can find and join.',
 '战队名会在排行榜中显示，方便其他人更好地了解并加入您的战队。':
    'Your clan name appears in rankings so others can join.',
 '任命职位':'Assign Role','任命职务':'Assign Role',
 '无需审批':'Open Join','需要审批':'Approval Req',
 '不招募成员':'Recruit Off',
 '组名(4个字节)':'Group (4B)',
 '战队资金捐献TOP10排行榜（每小时刷新一次）':'Top Donors (hourly)',
 '战队资金捐献 TOP10 排行榜（每小时刷新一次）':'Top Donors (hourly)',
 '设立历史':'Founded', '建队历史':'Clan History',
 '改名':'Rename','不招募成员':'Recruit Off',
 '队长':'Captain','申请时间':'Applied At',
 '战队会在排行榜中显示，方便其他人更好地了解并加入您的战队。':
    'Your clan appears in rankings so others can find and join.',
})
# Only complete exact English strings inside anchored Clan windows are changed.
CLAN_ENGLISH.update({
 'Storage Mgr':'Storage','Reputation List':'Rep. List',
 'Reputation Li':'Rep. List',
 'Clan announcement (up to 50 characters)':'Clan Notice',
 'Clan announcement (up to 100 characters)':'Clan Notice',
 'Clan announcement (up to 50 chars)':'Clan Notice',
 'Clan signature file (up to 50 characters)':'Clan Intro',
 'Clan signature file (up to 50 chars)':'Clan Intro',
 'Clan history (up to 50 characters)':'History',
 'Clan history (up to 50 chars)':'History',
 'Clan personnel (up to 50 characters)':'Roster',
 'Clan personnel (up to 50 chars)':'Roster',
 'Clan personnel (up to 50)':'Roster',
 'Reputation Guide':'Rep. Guide',
 'Clan Mgmt':'Manage','Group Mgmt':'Groups',
 'Storage Management':'Storage',
 'Verify Email':'Verify Email',
 'Group Po':'Points',
 'Clan Message':'Message',
})

STORE = {
 '热门活动':'Hot Deals','每日活动':'Daily Deals',
 '月券可以通过日常签到/日常任务获得':'Earn vouchers from daily logins and tasks',
 '月券商城中的道具会不定期进行更新':'Monthly Shop items change periodically',
 '已持有':'Owned','非卖品':'Unlisted',
 '武器':'Weapons','角色':'Characters',
 '月券':'Vchr','日券':'D.Vchr',
 'NZ点':'NZPts',
}
STORE_ENGLISH = {
 'Not for Sale':'Unlisted','Not for S':'Unlisted',
 'Battle Pass':'Pass',
 'Character':'Chars','Characters':'Chars',
 'Reputation List':'Rep. List',
 'Featured':'Featured',
 'Monthly Shop':'Monthly',
 'Previous':'Prev',
 'Primary Weapon':'Primary',
 'Weapon Internet Cafe':'Internet',
 'Clan Armory':'Clan Store',
 'Vchrs.':'Vchr.',
}
STORE_STRONG = (
 '热门活动','月券可以通过','月券商城中的道具',
 '非卖品','已持有',
)
STORE_FILES = (
 'TGUI_Movies.upk','TGUI_Movies_NewUI.upk',
 'TGUI_Movies_NewUI_Two.upk','TGUI_NewMovies.upk',
 'TGUI_Movies_NewUI_Armor.upk',
)

# Visible text not reliably patchable using UTF-8 substring replacement.
LAYOUT_TARGETS = [
 {'screen':'Clan/header','visible':'Clan announcement (up','proposal':'Clan Notice',
  'type':'truncated_text_field_or_dynamic_suffix'},
 {'screen':'Clan/header','visible':'Clan / Leader / Clan / Today / Clan / Clan',
  'proposal':'Clan / Leader / Members / Daily Pts / Donations / Territory',
  'type':'missing_field_origin_and_width'},
 {'screen':'Clan/events','visible':'Clan signature file (up to 50',
  'proposal':'Clan Intro','type':'truncated_field'},
 {'screen':'Clan/events','visible':'Clan history (up to 50','proposal':'History',
  'type':'overlap_with_establishment_history'},
 {'screen':'Clan/events','visible':'Clan personnel (up to 50','proposal':'Roster',
  'type':'truncated_field'},
 {'screen':'Clan/rankings','visible':'800–1000Pl / 500–799Pla',
  'proposal':'800–1000 / 500–799','type':'numeric_dynamic_tabs_overflow'},
 {'screen':'Clan/manage','visible':'Edit Verify E / Clan Messag / Rename Clan',
  'proposal':'Verify Email / Message / Rename',
  'type':'button_text_fit_and_multiple_text_objects'},
 {'screen':'Clan/funds','visible':'Reputation Li','proposal':'Rep. List',
  'type':'button_text_fit'},
 {'screen':'Store/tabs','visible':'Not for S / Battle Pa / Charact',
  'proposal':'Unlisted / Pass / Chars',
  'type':'tab_width_and_text_alignment'},
 {'screen':'Store/items','visible':'Nano Agent Character P...; Golden Crow - 1543 Bur...',
  'proposal':'auto-size or ellipsis with full name in item details',
  'type':'dynamic_item_name_textfield'},
 {'screen':'Store/items','visible':'1000(1Items) / 3800(1Items)',
  'proposal':'1 item (normalized currency/price display)',
  'type':'runtime_formatting'},
 {'screen':'Armory','visible':'Armory top navigation only; no Armory panel screenshot',
  'proposal':'scan additional Armory GFX labels',
  'type':'requires_actual_armory_screen'},
]

SHARD_FILES = ('TGUI_Movies.upk','TGUI_Movies_NewUI.upk',
               'TGUI_Movies_NewUI_Two.upk','TGUI_NewMovies.upk',
               'TGUI_Movies_NewUI_Armor.upk')


def sha_file(path):
    h=hashlib.sha256()
    with path.open('rb') as f:
        for block in iter(lambda:f.read(BLOCK),b''):h.update(block)
    return h.hexdigest()


def write_json(path,obj):
    path.parent.mkdir(parents=True,exist_ok=True)
    tmp=path.with_name(path.name+'.tmp')
    with tmp.open('w',encoding='utf-8') as f:
        json.dump(obj,f,ensure_ascii=False,indent=2);f.write('\n')
        f.flush();os.fsync(f.fileno())
    tmp.replace(path)


def fixed(source,target):
    a=source.encode('utf-8');b=target.encode('utf-8')
    if len(b)>len(a):return None
    return a,b.ljust(len(a),b' ')


def han_edge(piece):
    if len(piece)!=3:return False
    try:
        ch=piece.decode('utf-8')
        return '\u3400'<=ch<='\u9fff'
    except UnicodeDecodeError:return False


def complete_field(mm,pos,size,source):
    # Reject Chinese subexpressions embedded in a larger word or sentence;
    # nearby ASCII is allowed because XML/HTML often borders UI text.
    if source and '\u3400'<=source[0]<='\u9fff' and pos>=3:
        if han_edge(mm[pos-3:pos]):return False
    if source and '\u3400'<=source[-1]<='\u9fff':
        if han_edge(mm[pos+size:pos+size+3]):return False
    # Never shorten part of an English word (e.g. 'Add Mem' within
    # 'Add Member'), or truncate an unknown notice suffix.
    if source.isascii():
        def word(c):return (65<=c<=90) or (97<=c<=122) or (48<=c<=57) or c==95
        if pos>0 and word(mm[pos-1]):return False
        if pos+size<len(mm) and word(mm[pos+size]):return False
        # When an ASCII label is part of an already-English sentence, do
        # not replace the inner phrase. Allow trailing space padding only
        # if it stops before another English word.
        if pos>0 and mm[pos-1]==32:
            preceding=bytes(mm[max(0,pos-24):pos]).rsplit(b'\x00',1)[-1].rsplit(b'>',1)[-1]
            if any(word(c) for c in preceding):return False
        if pos+size<len(mm) and mm[pos+size]==32:
            suffix=bytes(mm[pos+size:pos+size+32]);first=next((c for c in suffix if c not in (0,32)),0)
            if first and word(first):return False
    # Also reject a field followed immediately by a CJK delimiter only if it
    # is a Chinese word; punctuation marks are valid string boundaries.
    return True


def windows_and_checks(mm,name):
    out=[]
    ref=CLAN_REGIONS.get(name)
    if not ref or len(mm)!=ref['size']:return out
    for start,end,anchors in ref['windows']:
        evidence=[]
        for pos,source,target in anchors:
            vals=fixed(source,target)
            if not vals:continue
            before,after=vals
            current=mm[pos:pos+len(before)]
            state='original' if current==before else ('v94_english' if current==after else 'mismatch')
            evidence.append({'offset':pos,'source':source,'state':state})
        good=(len(evidence)>=4 and all(x['state']!='mismatch' for x in evidence))
        out.append({'start':start,'end':end,'verified':good,'anchors':evidence})
    return out


def occurrences(mm,term,start=0,end=None,cap=3000):
    needle=term.encode('utf-8');res=[];pos=start
    stop=len(mm) if end is None else min(end,len(mm))
    while len(res)<cap:
        n=mm.find(needle,pos,stop)
        if n<0:break
        res.append(n);pos=n+len(needle)
    return res


def patchable_in_window(mm,start,end,mapping,domain):
    found=[];missing_capacity=[];seen=set()
    # Descending source size ensures longer phrases win before embedded words.
    for source,target in sorted(mapping.items(),key=lambda x:-len(x[0].encode('utf-8'))):
        value=fixed(source,target)
        positions=occurrences(mm,source,start,end)
        for off in positions:
            if not value:
                missing_capacity.append({'source':source,'translation':target,'offset':off,'reason':'replacement exceeds source byte capacity'})
                continue
            before,after=value
            if not complete_field(mm,off,len(before),source):continue
            rng=set(range(off,off+len(before)))
            if seen.intersection(rng):continue
            seen.update(rng)
            if before==after:continue
            found.append({'domain':domain,'offset':off,'source':source,'translation':target,
                          'length':len(before),'before_hex':before.hex(),'after_hex':after.hex(),
                          'status':'unverified_in_game'})
    return sorted(found,key=lambda x:x['offset']),missing_capacity


def shard_ranges(mm):
    # Limit to actual clusters of strong shard-UI source strings; if only one
    # anchor exists, reject instead of sweeping generic strings across UPKs.
    points=[]
    for term in SHARD_STRONG:
        for pos in occurrences(mm,term,cap=100):points.append((pos,term))
    points.sort()
    candidates=[]
    for p,term in points:
        near={t for q,t in points if abs(q-p)<=140000}
        if len(near)>=3:
            low=max(0,p-140000);high=min(len(mm),p+140000)
            candidates.append((low,high,near))
    merged=[]
    for lo,hi,terms in candidates:
        if merged and lo<=merged[-1][1]:
            x,y,t=merged[-1];merged[-1]=(x,max(y,hi),t|terms)
        else:merged.append((lo,hi,set(terms)))
    return [{'start':a,'end':b,'anchor_labels':sorted(s),
             'verified':len(s)>=3} for a,b,s in merged]


def store_ranges(mm):
    """Return conservative Store regions only when 3+ distinct exact static strings cluster.
    No generic items or short words can establish provenance alone.
    """
    points=[]
    for term in STORE_STRONG:
        for pos in occurrences(mm,term,cap=150):
            if len(term.encode('utf-8'))>=6:
                points.append((pos,term))
    points.sort()
    candidates=[]
    for p,term in points:
        near={t for q,t in points if abs(q-p)<=120000}
        if len(near)>=3:
            candidates.append((max(0,p-120000),min(len(mm),p+120000),near))
    merged=[]
    for lo,hi,terms in candidates:
        if merged and lo<=merged[-1][1]:
            a,b,t=merged[-1]; merged[-1]=(a,max(b,hi),t|terms)
        else:merged.append((lo,hi,set(terms)))
    return [{'start':a,'end':b,'anchor_labels':sorted(t),'verified':len(t)>=3}
            for a,b,t in merged]


def run_scan(root):
    rows=[]
    names=list(dict.fromkeys(list(CLAN_REGIONS)+list(SHARD_FILES)+list(STORE_FILES)))
    for name in names:
        rel='CookedPC/UI/'+name
        path=root/'CookedPC'/'UI'/name
        record={'target_file':rel,'exists':path.is_file(),'clan_windows':[],
                'shard_windows':[],'store_windows':[],'operations':[],'not_patchable':[],
                'observations':[]}
        if not path.is_file():rows.append(record);continue
        record['size']=path.stat().st_size
        record['sha256']=sha_file(path)
        with path.open('rb') as f,mmap.mmap(f.fileno(),0,access=mmap.ACCESS_READ) as mm:
            region=windows_and_checks(mm,name)
            record['clan_windows']=region
            shard=shard_ranges(mm)
            record['shard_windows']=shard
            store=store_ranges(mm)
            record['store_windows']=store
            ops=[]
            for win in region:
                if not win['verified']:continue
                for mapping in (CLAN,CLAN_ENGLISH):
                    found,skipped=patchable_in_window(mm,win['start'],win['end'],mapping,'clan')
                    ops+=found;record['not_patchable']+=skipped
            for win in shard:
                if not win['verified']:continue
                found,skipped=patchable_in_window(mm,win['start'],win['end'],SHARD,'shards')
                ops+=found;record['not_patchable']+=skipped
            for win in store:
                if not win['verified']:continue
                for mapping in (STORE,STORE_ENGLISH):
                    found,skipped=patchable_in_window(mm,win['start'],win['end'],mapping,'store')
                    ops+=found;record['not_patchable']+=skipped
            # Duplicate region overlap can produce duplicate operations;
            # no two different edits are allowed to touch the same byte.
            unique={}
            for op in ops:
                old=unique.get(op['offset'])
                if old and old!=op:raise ValueError('conflicting edits at '+rel)
                unique[op['offset']]=op
            ops=sorted(unique.values(),key=lambda x:x['offset'])
            for a,b in zip(ops,ops[1:]):
                if a['offset']+a['length']>b['offset']:
                    raise ValueError('overlapping edits in '+rel)
            record['operations']=ops
            for domain,terms in AUDIT_ONLY.items():
                for term in terms:
                    # Generic single 'Clan' could be thousands of times;
                    # keep counts without listing unrelated arbitrary offsets.
                    positions=occurrences(mm,term,cap=250)
                    if positions:
                        record['observations'].append({'domain':domain,'text':term,
                            'hits_at_most':len(positions),'first_offsets':positions[:5],
                            'sample_contexts':[bytes(mm[max(0,p-42):min(len(mm),p+len(term.encode("utf-8"))+70)]).decode('utf-8',errors='replace') for p in positions[:2]]})
        rows.append(record)
    return rows


def normalized_sha(path,ops):
    h=hashlib.sha256();off=0
    with path.open('rb') as f:
        for op in ops:
            jump=op['offset']-off
            if jump<0:raise ValueError('overlap in hash normalization')
            while jump:
                b=f.read(min(jump,BLOCK))
                if not b:raise ValueError('truncated package')
                h.update(b);jump-=len(b)
            before=bytes.fromhex(op['before_hex']);after=bytes.fromhex(op['after_hex'])
            current=f.read(len(before))
            if current not in (before,after):raise ValueError('unknown patch slot data')
            h.update(before);off=op['offset']+len(before)
        for b in iter(lambda:f.read(BLOCK),b''):h.update(b)
    return h.hexdigest()


def update_ops(path,ops,reverse=False):
    completed=[]
    try:
        with path.open('r+b',buffering=0) as f:
            for op in ops:
                before=bytes.fromhex(op['before_hex']);after=bytes.fromhex(op['after_hex'])
                old,new=(after,before) if reverse else (before,after)
                f.seek(op['offset']);current=f.read(len(before))
                if current==new:continue
                if current!=old:raise ValueError('unexpected bytes at '+path.name+'+0x%x'%op['offset'])
                f.seek(op['offset']);f.write(new)
                completed.append((op['offset'],current))
            f.flush();os.fsync(f.fileno())
    except BaseException:
        with path.open('r+b',buffering=0) as f:
            for off,data in reversed(completed):f.seek(off);f.write(data)
            f.flush();os.fsync(f.fileno())
        raise


def restore(root,receipt):
    if not receipt.is_file():raise ValueError('Recovery receipt missing; no safe restore')
    note=json.loads(receipt.read_text(encoding='utf-8'))
    if note.get('version')!=VERSION or Path(note.get('root','')).resolve()!=root:
        raise ValueError('Receipt root/version mismatch')
    if note.get('status')=='restored':print('V97 already restored');return 0
    for row in note['files']:
        path=root.joinpath(*row['target_file'].split('/'))
        if not path.is_file() or path.stat().st_size!=row['size']:
            raise ValueError('Changed package size; refusing restore: '+str(path))
        if normalized_sha(path,row['operations'])!=row['sha256']:
            raise ValueError('Unrelated package data changed; refusing restore: '+str(path))
    for row in note['files']:
        path=root.joinpath(*row['target_file'].split('/'))
        update_ops(path,row['operations'],reverse=True)
        if sha_file(path)!=row['sha256']:raise ValueError('Restore digest mismatch: '+str(path))
        print('RESTORED',row['target_file'])
    note['status']='restored';write_json(receipt,note)
    return 0


def main(args=None):
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--game-dir',type=Path,required=True)
    mode=ap.add_mutually_exclusive_group()
    mode.add_argument('--plan',action='store_true',help='read-only; default')
    mode.add_argument('--apply',action='store_true')
    mode.add_argument('--restore',action='store_true')
    ap.add_argument('--output',type=Path,default=Path('NZQQ_UI_v97_Plan.json'))
    ap.add_argument('--receipt',type=Path,default=Path('NZQQ_UI_v97_Recovery.json'))
    argv=ap.parse_args(args)
    root=argv.game_dir.expanduser().resolve()
    if not root.is_dir():ap.error('game folder missing')
    try:
        if argv.restore:return restore(root,argv.receipt)
        if argv.apply and argv.receipt.exists():
            note=json.loads(argv.receipt.read_text(encoding='utf-8'))
            if note.get('status')=='installed' and note.get('version')==VERSION and Path(note.get('root','')).resolve()==root:
                same=True
                for row in note.get('files',[]):
                    path=root.joinpath(*row['target_file'].split('/'))
                    if not path.is_file() or path.stat().st_size!=row['size'] or normalized_sha(path,row['operations'])!=row['sha256']:
                        same=False;break
                    with path.open('rb') as f:
                        for op in row['operations']:
                            f.seek(op['offset'])
                            if f.read(op['length'])!=bytes.fromhex(op['after_hex']):same=False;break
                    if not same:break
                if same:
                    print('V97 ALREADY INSTALLED; no change needed');return 0
            if note.get('status')!='restored':
                raise ValueError('Existing active v97 receipt with modified/incomplete state; inspect before retry')
        rows=run_scan(root)
        target=sum(len(x['operations']) for x in rows)
        report={'schema_version':1,'version':VERSION,'root':str(root),'apply_requested':bool(argv.apply),
                'source_verified_operations':target,'by_domain':dict(Counter(op['domain'] for row in rows for op in row['operations'])),
                'files':rows,'layout_targets':LAYOUT_TARGETS,'limitations':[
                    'Only raw UTF-8 text in anchored UI regions can be patched',
                    'Script does NOT resize font glyphs or GFX TextField geometry',
                    'Store region patches require 3 distinctive exact Chinese anchors in proximity',
                    'Store item names can be server-supplied or catalog-supplied; do not shorten by blind binary substring',
                    'Untranslated dynamic/server text, F4 configs, and compressed embedded GFX are not patched',
                    'Trailing ASCII spaces preserve binary field size; in-game layout must be verified',
                    'Do not assume a Chinese phrase was fixed unless report lists it as an operation']}
        write_json(argv.output,report)
        base=argv.output.parent/'NZQQ_UI_v97_Manifests'
        for row in rows:
            if not row['exists']:continue
            p=base.joinpath(*row['target_file'].split('/'))/'v97.json'
            write_json(p,{'schema_version':1,'version':97,'target_file':row['target_file'],
               'source_sha256':row['sha256'],'operations':row['operations'],
               'unpatched':row['not_patchable'],'observations':row['observations'],
               'in_game_verified':False,'layout_targets':LAYOUT_TARGETS})
        print('V97 PLAN',target,'source-verified replacement(s)')
        for row in rows:
            print(' ',row['target_file'],'changes',len(row['operations']),
                  'clan_windows',sum(w['verified'] for w in row['clan_windows']),
                  'shard_windows',sum(w['verified'] for w in row['shard_windows']),
                  'store_windows',sum(w['verified'] for w in row['store_windows']))
        print('REPORT',argv.output.resolve())
        if not argv.apply:
            print('READ-ONLY. No game files changed.');return 0
        jobs=[row for row in rows if row['operations']]
        if not jobs:
            print('NO VERIFIED PATCH TARGETS. Nothing changed. Supply the v97 plan.');return 2
        # Preflight all inputs before writing; never trust a stale scan.
        for row in jobs:
            path=root.joinpath(*row['target_file'].split('/'))
            if path.stat().st_size!=row['size'] or sha_file(path)!=row['sha256']:
                raise ValueError('Game package changed after scanning: '+str(path))
            with path.open('rb') as f:
                for op in row['operations']:
                    f.seek(op['offset'])
                    if f.read(op['length'])!=bytes.fromhex(op['before_hex']):
                        raise ValueError('Patch source mismatch: '+str(path))
        note={'version':VERSION,'root':str(root),'status':'prepared','files':jobs}
        write_json(argv.receipt,note)
        completed=[]
        try:
            for row in jobs:
                path=root.joinpath(*row['target_file'].split('/'))
                update_ops(path,row['operations'])
                completed.append(row)
                if normalized_sha(path,row['operations'])!=row['sha256']:
                    raise ValueError('Post-install bytes outside slots changed: '+str(path))
                print('PATCHED',row['target_file'],len(row['operations']))
        except BaseException:
            for row in reversed(completed):
                try:update_ops(root.joinpath(*row['target_file'].split('/')),row['operations'],reverse=True)
                except Exception as e:print('ROLLBACK FAILED',row['target_file'],str(e),file=sys.stderr)
            note['status']='rollback_attempted';write_json(argv.receipt,note)
            raise
        note['status']='installed';write_json(argv.receipt,note)
        print('V97 INSTALLED; preserve recovery file',argv.receipt.resolve())
        return 0
    except (OSError,ValueError,KeyError,UnicodeError) as exc:
        print('ERROR:',str(exc),file=sys.stderr)
        return 2

if __name__=='__main__':raise SystemExit(main())
