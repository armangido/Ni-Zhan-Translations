#!/usr/bin/env python3
"""Read v155 originals, existing inventories and private staging receipts.

Only the two reports are written. Paths to private inputs stay out of the output.
The staging receipt is produced separately with nzqq_tr.py stage --all.
"""
import argparse
from collections import Counter, defaultdict
import hashlib
import json
from pathlib import Path
import re
import struct
import subprocess
import zlib
from unittest.mock import patch

import audit_structured_strings as structured
import create_room_gfx
from formats import catalog, create_room, ini
import gfx_readonly
import gfx_writer as gfx
import nzqq_tr as tr
import pkgscan
import ui_install
import ui_package
import upk_protected
import v155_source_review_coverage as acceptance

BASELINE = "33b0f637031fc95a96617de716869d512720c930"
CATEGORIES = {1: "F4 catalog", 2: "GFX writer misses", 3: "GFX outside writer coverage",
              4: "Bitmap or glyph candidates", 5: "Config and localization", 6: "Loading screens"}
ORDER = ("lobby", "menus", "in-match", "tooltip", "rare", "internal")
TAG = {0: "End", 1: "ShowFrame", 2: "DefineShape", 6: "DefineBits", 7: "DefineButton",
       8: "JPEGTables", 9: "SetBackgroundColor", 10: "DefineFont", 11: "DefineText",
       12: "DoAction", 13: "DefineFontInfo", 14: "DefineSound", 15: "StartSound",
       17: "DefineButtonSound", 18: "SoundStreamHead", 19: "SoundStreamBlock",
       20: "DefineBitsLossless", 21: "DefineBitsJPEG2", 22: "DefineShape2", 23: "DefineButtonCxform",
       24: "Protect", 26: "PlaceObject2", 28: "RemoveObject2", 32: "DefineShape3",
       33: "DefineText2", 34: "DefineButton2", 35: "DefineBitsJPEG3",
       36: "DefineBitsLossless2", 37: "DefineEditText", 39: "DefineSprite",
       43: "FrameLabel", 45: "SoundStreamHead2", 46: "DefineMorphShape",
       48: "DefineFont2", 56: "ExportAssets", 57: "ImportAssets", 58: "EnableDebugger",
       59: "DoInitAction", 60: "DefineVideoStream", 61: "VideoFrame", 62: "DefineFontInfo2",
       64: "EnableDebugger2", 65: "ScriptLimits", 66: "SetTabIndex", 69: "FileAttributes",
       70: "PlaceObject3", 71: "ImportAssets2", 72: "DoABC", 73: "DefineFontAlignZones",
       74: "CSMTextSettings", 75: "DefineFont3", 76: "SymbolClass", 77: "Metadata",
       78: "DefineScalingGrid", 82: "DoABC", 83: "DefineShape4", 84: "DefineMorphShape2",
       86: "DefineSceneAndFrameLabelData", 87: "DefineBinaryData", 88: "DefineFontName",
       90: "DefineBitsJPEG4", 91: "DefineFont4"}
WRITTEN = {12, 26, 37, 59, 70, 72, 82}
SHAPES = {2, 22, 32, 46, 83, 84}
BITMAPS = {6, 20, 21, 35, 36, 90}
FONT_CODES = {13, 48, 62, 75}
SUGGESTIONS = {
    "开始游戏": "Start Game", "取消匹配": "Cancel Matchmaking", "开始匹配": "Start Matchmaking",
    "正在匹配": "Matching…", "寻找房间": "Find Room", "创建房间": "Create Room",
    "快速加入": "Quick Join", "返回大厅": "Return to Lobby", "重新连接": "Reconnect",
    "退出游戏": "Exit Game", "退出房间": "Leave Room", "返回": "Back", "关闭": "Close",
    "确定": "OK", "取消": "Cancel", "确认": "Confirm", "接受": "Accept", "拒绝": "Decline",
    "好友列表": "Friends List", "添加好友": "Add Friend", "刷新": "Refresh",
    "设置": "Settings", "游戏设置": "Game Settings", "帮助": "Help",
    "武器": "Weapons", "道具": "Items", "仓库": "Inventory", "商店": "Shop",
    "购买": "Buy", "领取": "Claim", "查看详情": "View Details", "装备": "Equip",
    "已装备": "Equipped", "继续": "Continue", "下一步": "Next", "上一步": "Back",
    "准备": "Ready", "取消准备": "Cancel Ready", "新手教程": "Tutorial",
    "全部": "All", "活动": "Events", "任务": "Missions", "奖励": "Rewards",
    "保存": "Save", "应用": "Apply", "重置": "Reset", "默认": "Default",
    "加载中": "Loading…", "敬请期待": "Coming Soon", "暂无数据": "No data",
    "简体中文": "Simplified Chinese", "繁体中文": "Traditional Chinese",
    "个人信息": "Profile", "玩家": "Player", "排行榜": "Leaderboard", "战绩": "Match History",
    "语音设置": "Voice Settings", "音效": "Sound Effects", "全屏": "Fullscreen",
    "返回上级": "Back", "开启专家模式": "Enable Expert Mode", "地图": "Map",
    "房间名": "Room Name", "地图名称": "Map Name", "爆破模式": "Demolition",
    "允许友军伤害": "Allow Friendly Fire", "生存模式": "Survival",
    "开启死亡回放": "Enable Killcam", "禁用投掷武器": "Disable Throwables",
    "房间列表": "Room List", "搜索": "Search", "模式": "Mode", "密码": "Password",
    "服务器": "Server", "选择地图": "Select Map", "最后一页": "Last Page",
    "重试": "Retry", "正在加载": "Loading…", "当前地图": "Current Map",
}
PRIVATE = re.compile(r"(?i)https?://|[A-Z]:[\\/]|/(?:home|mnt|tmp|Users)/|"
                     r"\b[\w.+-]+@[\w.-]+\.[a-z]{2,}\b|\b\d{7,}\b|"
                     r"\b[0-9a-f]{32,}\b")
REDACTED = re.compile(r"^SHA-256 [0-9a-f]{64}$")
IDENTITY = re.compile(r"(?i)charname|accountname|playername|personaname|realname|username")
GFX_EXCEPTIONS = (ValueError, IndexError, struct.error, zlib.error)


def sha(text):
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def git_file(ref, path):
    return subprocess.check_output(["git", "show", f"{ref}:{path}"],
                                   cwd=tr.ROOT, text=True)


def read_prior():
    notes = {}
    text = git_file(BASELINE, "reports/v155-remaining-holds-20261209.md")
    for line in text.splitlines():
        if not line.startswith("- "):
            continue
        value, evidence = line[2:].rsplit(" — `", 1)
        context, note = evidence.split("`: ", 1)
        if value.startswith("SHA-256 "):
            digest = value.split()[1]
        else:
            value = value[1:-1] if value.startswith("`") else json.loads(value)
            digest = sha(value)
        notes[digest] = (context, note)
    report_only = json.loads(git_file(
        BASELINE, "reports/v155-accepted-no-writer-complex-20261209.json"))["entries"]
    resolved = json.loads(git_file(
        BASELINE, "reports/v155-strict-format-resolved-20261209.json"))["accepted"]
    return notes, {r["source"]: r["english"] for r in report_only}, {
        r["source"]: r["english"] for r in resolved}


def visibility(location):
    path = " ".join(str(v) for v in location.values()).lower()
    if re.search(r"fragmenttype|cityname|provincename|tgmapmappings|tgmatchtypemappings|"
                 r"charname|texname|routing|profan|filterword|test(?:_|\.)|debug", path):
        return "internal"
    if re.search(r"gameroom|matchmaking|battlelobby|roomlist|lobby|maincity|chatbase|login|roommain", path):
        return "lobby"
    if re.search(r"tooltip|description|pickupmessage|tipsinfo|attrdesc|helptext|/ desc|_desc", path):
        return "tooltip"
    if re.search(r"loadingword|hud|inmatch|spectat|crosshair|scoreboard|storytips", path):
        return "in-match"
    if re.search(r"shop|menu|inventory|setting|option|friend|bag|keybind|reward|"
                 r"defaultui|gf[x]?movie|itemname|uititle|button|tab", path):
        return "menus"
    if "package" in location and "/ui/" in path and "/maps/" not in path:
        return "menus"
    return "rare"


class Audit:
    def __init__(self, glossary, notes, report_only, resolved):
        self.glossary = glossary
        self.notes = notes
        self.report_only = report_only
        self.resolved = resolved
        self.handles = {key for key, (ctx, note) in notes.items()
                        if "personal handle" in note.casefold()}
        self.sensitive_literals = set()
        self.records = {}
        self.metadata = {}

    def protect(self, value, forced=False):
        if value is None or REDACTED.fullmatch(value):
            return value
        if forced or PRIVATE.search(value) or sha(value) in self.handles:
            return "SHA-256 " + sha(value)
        if any(literal in value for literal in self.sensitive_literals):
            return "SHA-256 " + sha(value)
        return value

    def add(self, category, source, location, reason, count=1, suggestion=None,
            suggestion_status=None, vis=None, **evidence):
        if source is not None:
            identity = bool(IDENTITY.search(str(location)))
            source = self.protect(source, identity)
            if source.startswith("SHA-256 "):
                suggestion = None
                vis = "internal"
            elif re.fullmatch(r"一二三四五六七八[.。…]*", source.strip()):
                vis = "internal"
        location = {k: self.protect(v) if isinstance(v, str) else v for k, v in location.items()}
        key = (category, source, json.dumps(location, sort_keys=True), reason)
        if key in self.records:
            self.records[key]["occurrence_count"] += count
            return
        if suggestion is None and reason in {"no translation", "package absent from UI manifest"}:
            suggestion = SUGGESTIONS.get((source or "").strip())
        self.records[key] = {
            "source": source, "category": category, "location": location, "hold_reason": reason,
            "occurrence_count": count, "estimated_visibility": vis or visibility(location),
            "suggested_english": self.protect(suggestion),
            "suggestion_status": (suggestion_status or "audit suggestion, unaccepted") if suggestion else None,
            **evidence,
        }

    def hold(self, src, location, fallback):
        ctx, note = self.notes.get(sha(src), ("", ""))
        key = " ".join(str(v) for v in location.values()) + " " + ctx
        if sha(src) in self.handles or IDENTITY.search(key):
            return "possible personal handle"
        if re.search(r"TGMapMappings|TGMatchTypeMappings|\+GameMapSettings|map mapping key", key + " " + note, re.I):
            return "map-name key"
        if re.search(r"ChatZoneProvince|CityChangeLineInfoArray|FragmentType|"
                     r"trading-center item type|routing identifier|concatenat|single-character", key + " " + note, re.I):
            return "fragment/ID"
        if re.search(r"item ID|item identity|source-name match", note, re.I):
            return "item-ID mismatch or unresolved identity"
        if re.search(r"strict.format|placeholder|exact.format", note, re.I) or src in self.resolved:
            return "format hold"
        if src in self.report_only:
            return "no writer"
        return fallback


class Captured(gfx.Edits):
    def __init__(self):
        super().__init__()
        self.strings = []

    def capture(self, raw, kind):
        try:
            value = raw.decode("utf-8")
        except UnicodeDecodeError:
            return
        if gfx.gfx_has_han(value):
            self.strings.append((kind, value))


def label_values(data, skip):
    """Identify literal labelID assignments in a clip action's AVM1 pushes."""
    actions, _ = gfx._split_actions(data, skip)
    pool, stack, labels = [], [], set()
    sizes = {1: 4, 2: 0, 3: 0, 4: 1, 5: 1, 6: 8, 7: 4}
    for code, body in actions:
        if code == 0x88:
            pool = body[2:].split(b"\0")[:-1]
        elif code == 0x96:
            at = 0
            while at < len(body):
                kind = body[at]
                at += 1
                if kind == 0:
                    end = body.index(0, at)
                    stack.append(("AS push", body[at:end]))
                    at = end + 1
                elif kind in (8, 9):
                    width = kind - 7
                    index = int.from_bytes(body[at:at + width], "little")
                    at += width
                    stack.append(("AS constant", pool[index]) if index < len(pool) else ("", b""))
                else:
                    at += sizes[kind]
                    stack.append(("", b""))
        else:
            # SetMember and SetVariable take a name followed by a value.
            if code in (0x4F, 0x1D) and len(stack) >= 2 and stack[-2][1] == b"labelID":
                kind, value = stack[-1]
                try:
                    labels.add((kind, value.decode("utf-8")))
                except UnicodeDecodeError:
                    pass
            stack.clear()
    return labels


def inspect_tag(code, payload, translate):
    """Reuse the writer parser and capture each encounter before translation."""
    read = Captured()
    real = gfx._tr
    actions = gfx.actions_payload
    labels = set()

    def capture(lookup, raw, kind, edits, utf8_ok=True):
        read.capture(raw, kind)
        return real(lookup, raw, kind, edits, utf8_ok)

    def clip_actions(body, skip, *args):
        rewritten = actions(body, skip, *args)
        if code in (26, 70):
            try:
                labels.update(label_values(body, skip))
            except (*GFX_EXCEPTIONS, KeyError):
                pass
        return rewritten

    data = gfx.tag_bytes(code, payload, False) + b"\0\0"
    with patch.object(gfx, "_tr", capture), patch.object(gfx, "actions_payload", clip_actions):
        gfx.rewrite_tags(data, 0, len(data), translate, read, True)
    if any(reason.startswith("unparsed:") for _, _, reason in read.skipped):
        return [], set(), read.skipped[0][2].removeprefix("unparsed: ")
    return read.strings, labels, None


def field_strings(value, replacement, placement):
    """Match the installer's HTML text-node semantics and retain uncovered nodes."""
    html = not placement and bool(re.search(r"<[^>]*>", value))
    if not html:
        return [(value, replacement, None)]
    src = re.split(r"(<[^>]*>)", value)
    dst = re.split(r"(<[^>]*>)", replacement) if replacement is not None else src
    if len(src) != len(dst) or src[1::2] != dst[1::2]:
        return [(value, replacement, "HTML text")]
    return [(old, new if new != old else None, "HTML text node")
            for old, new in zip(src[::2], dst[::2]) if gfx.gfx_has_han(old)]


def skipped_strings(code, payload):
    """Find structurally bounded AVM1 pools/push strings in skipped byte ranges."""
    recovered = []
    if code in {7, 12, 26, 34, 59, 70}:
        for m in re.finditer(rb"[\x88\x96]", payload):
            at = m.start()
            if at + 3 > len(payload):
                continue
            end = at + 3 + struct.unpack_from("<H", payload, at + 1)[0]
            if end > len(payload):
                continue
            read = Captured()
            def capture(raw, kind):
                read.capture(raw, kind)
                return None
            with patch.object(gfx, "_tr", lambda _t, b, k, _e, _u: capture(b, k)):
                try:
                    fn = gfx._pool if payload[at] == 0x88 else gfx._push
                    fn(payload[at + 3:end], None, read, True)
                except GFX_EXCEPTIONS:
                    continue
            recovered.extend(read.strings)
    if recovered:
        return recovered
    if code in SHAPES | BITMAPS | FONT_CODES | {10, 11, 14, 19, 33, 60, 61, 91}:
        return []
    return [("UTF-8 candidate", m.group().decode("utf-8")) for m in pkgscan.U8.finditer(payload)
            if m.end() < len(payload) and payload[m.end()] == 0
            and len(ini.HAN.findall(m.group().decode("utf-8"))) >= 2]


def font_codes(code, payload):
    """Read code tables from DefineFont2/3; return the number of Han code points."""
    if code not in (48, 75) or len(payload) < 8:
        return 0
    flags, name_len = payload[2], payload[4]
    at = 5 + name_len
    count = struct.unpack_from("<H", payload, at)[0]
    at += 2
    offset_size = 4 if flags & 8 else 2
    off = struct.unpack_from("<I" if flags & 8 else "<H", payload, at + count * offset_size)[0]
    width = 2 if flags & 4 else 1
    start = at + off
    if start < at + (count + 1) * offset_size or start + count * width > len(payload):
        return 0
    return sum(gfx.gfx_has_han(chr(int.from_bytes(payload[i:i+width], "little")))
               for i in range(start, start + count * width, width))


def walk(data, start, where=()):
    for i, (code, _, ps, pe, _) in enumerate(gfx.split_tags(data, start, len(data))):
        payload = data[ps:pe]
        index = (*where, i)
        yield code, payload, index
        if code == 39:
            yield from walk(payload, 4, index)


def inventory_movie(audit, raw, location, admission, package_ok, translate, stats):
    plain = pkgscan.decompress_movie(raw)
    start = gfx_readonly._rect_end(plain, 8, len(plain)) + 4
    try:
        _, _ = gfx.edit_movie(raw, translate)
        movie_ok = True
    except GFX_EXCEPTIONS:
        movie_ok = False
        stats["movies refused by writer"] += 1
    counts = Counter()
    found = set()
    parsed_han = 0
    fonts = 0
    for code, payload, index in walk(plain, start):
        counts[code] += 1
        tag = TAG.get(code, f"tag {code}")
        here = dict(location, tag=tag)
        if code in (48, 75):
            try:
                fonts += font_codes(code, payload)
            except GFX_EXCEPTIONS:
                stats["unknown font code tables"] += 1
        if code not in WRITTEN:
            if code != 39:
                recovered = skipped_strings(code, payload)
                stats["unhandled tags"][(code, bool(recovered))] += 1
                for kind, source in recovered:
                    # Unstructured byte-run evidence is hashed for privacy and
                    # remains separate from structurally decoded script strings.
                    if kind == "UTF-8 candidate":
                        stats["skipped-tag UTF-8 candidate runs"] += 1
                        continue
                    found.add(source)
                    audit.add(3, source, dict(here, type=kind), "unhandled GFX tag",
                              evidence="bounded AVM1 action candidate")
            continue
        placement = code in (26, 70)
        action = code in (12, 26, 59, 70)
        try:
            strings, labels, problem = inspect_tag(code, payload, lambda _: None)
        except GFX_EXCEPTIONS:
            strings, labels, problem = [], set(), "tag parse failure"
        if problem:
            recovered = skipped_strings(code, payload)
            stats["tag refusals"][(code, problem, any(k != "UTF-8 candidate" for k, _ in recovered),
                                   any(k == "UTF-8 candidate" for k, _ in recovered))] += 1
            refusal_key = (location["package"], location["movie"], location["movie_index"], code, problem)
            stats["tag refusal locations"][refusal_key] += 1
            for kind, source in recovered:
                if kind == "UTF-8 candidate":
                    continue
                found.add(source)
                audit.add(3, source, dict(here, type=kind), "writer skipped tag",
                          evidence="bounded AVM1 action candidate", skip_detail=problem)
            continue
        parsed_han += len(strings)
        lookup = translate.label if placement else translate
        for kind, raw_source in strings:
            found.add(raw_source)
            replacement = lookup(raw_source)
            for source, target, html_type in field_strings(raw_source, replacement, placement):
                found.add(source)
                covered = target is not None and not gfx.gfx_has_han(target)
                label = kind
                if placement:
                    if (kind, raw_source) in labels:
                        label = "labelID / " + kind
                    elif b"labelID\0" in payload:
                        label = "labelID-capable clip action / " + kind
                    else:
                        label = "clip action / " + kind
                details = dict(here, type=html_type or label)
                if admission is None and package_ok and movie_ok and covered:
                    continue
                if admission:
                    reason = admission
                elif not package_ok:
                    reason = "package rewrite or verification refused"
                elif not movie_ok:
                    reason = "movie rewrite refused"
                else:
                    reason = "no translation" if target is None else "replacement retains Chinese"
                candidate = target.strip() if covered else None
                audit.add(2 if admission is None and package_ok and movie_ok else 3,
                          source, details, reason, suggestion=candidate,
                          suggestion_status="existing lookup, installation blocked" if candidate else None)
        if action:
            recovered = Counter(skipped_strings(code, payload)) - Counter(strings)
            for (kind, source), count in recovered.items():
                if kind == "UTF-8 candidate":
                    continue
                found.add(source)
                audit.add(3, source, dict(here, type=kind), "possible nested or skipped AVM1 action",
                          count=count, evidence="bounded AVM1 scan outside writer encounters")
    static = counts[11] + counts[33]
    shapes = sum(counts[k] for k in SHAPES)
    bitmaps = sum(counts[k] for k in BITMAPS)
    if (static and (fonts or counts[10] or counts[13] or counts[62])) or (shapes and bitmaps and not counts[37]):
        audit.add(4, None, dict(location, tag="movie art"), "bitmap or glyph candidate",
                  count=1, evidence={"static_glyph_text_tags": static, "shape_tags": shapes,
                                     "bitmap_tags": bitmaps, "han_glyph_codes": fonts,
                                     "parsed_han_strings": parsed_han})
    return len(found)


def ui_audit(audit, game):
    manifest = tr.load(tr.ROOT / "versions/v155/ui-manifest.json")["files"]
    translate = ui_install.make_translate(audit.glossary)
    stats = {"unhandled tags": Counter(), "tag refusals": Counter(), "tag refusal locations": Counter()}
    for key in ("movies refused by writer", "unknown font code tables", "skipped-tag UTF-8 candidate runs"):
        stats[key] = 0
    movies = packages = 0
    package_results = {}
    for path in ui_install.ui_files(game):
        rel = path.relative_to(game).as_posix()
        packages += 1
        raw = path.read_bytes()
        known = manifest.get(rel)
        manifest_ok = bool(known and tr.digest(raw) == known["sha256"])
        admission = None if manifest_ok else ("UI manifest hash mismatch" if known else "package absent from UI manifest")
        package_ok = True
        result = {"manifest": rel in manifest, "manifest_match": manifest_ok, "movies": 0, "movies_with_han": 0}
        try:
            pkg = upk_protected.parse(raw)
        except GFX_EXCEPTIONS:
            result["unreadable_package"] = True
            package_results[rel] = result
            continue
        if manifest_ok:
            try:
                new, report = ui_install.patch_ui_package(raw, translate, "v155", rel)
                ui_install.verify(raw, new, report)
                if rel == create_room_gfx.PATH:
                    result["Create Room display captions"] = len(create_room_gfx.LABELS)
            except GFX_EXCEPTIONS:
                package_ok = False
                result["rewrite_refused"] = True
        names_han = [name for name in pkg.names if gfx.gfx_has_han(name)]
        result["han_package_names"] = len(names_han)
        if not manifest_ok:
            for name in names_han:
                # Package names are identifiers and may include author names.
                audit.add(3, "SHA-256 " + sha(name), {"package": rel, "tag": "UE3 name table"},
                          "Chinese package identifier", vis="internal")
        for export in pkg.exports:
            offset, size = export["offset"], export["size"]
            payload = raw[offset:offset+size]
            try:
                embedded = list(ui_package.find_movies(payload))
            except GFX_EXCEPTIONS:
                embedded = []
                result["invalid movie property scan"] = result.get("invalid movie property scan", 0) + 1
            validated_offsets = {start for _, start, _ in embedded}
            candidate_movies = [(payload[start:start+size], admission)
                                for _, start, size in embedded]
            for offset, movie, _ in pkgscan.find_embedded_movies(payload):
                if offset in validated_offsets:
                    continue
                try:
                    plain = pkgscan.decompress_movie(movie)
                    list(walk(plain, gfx_readonly._rect_end(plain, 8, len(plain)) + 4))
                except GFX_EXCEPTIONS:
                    continue
                result["movies outside validated properties"] = result.get(
                    "movies outside validated properties", 0) + 1
                candidate_movies.append((movie, "movie outside validated UE3 byte-array property"))
            for number, (movie, movie_admission) in enumerate(candidate_movies, 1):
                result["movies"] += 1
                movies += 1
                loc = {"package": rel, "movie": export["name"], "movie_index": number}
                try:
                    hit = inventory_movie(audit, movie, loc, movie_admission,
                                          package_ok, translate, stats)
                except GFX_EXCEPTIONS:
                    result["unreadable_movies"] = result.get("unreadable_movies", 0) + 1
                    continue
                result["movies_with_han"] += bool(hit)
        package_results[rel] = result
    stats["unhandled tags"] = [{"tag_id": k, "tag": TAG.get(k, f"tag {k}"),
                               "han_evidence": "bounded action or UTF-8 candidate" if hit else "none detected",
                               "tags": n} for (k, hit), n in sorted(stats["unhandled tags"].items())]
    stats["tag refusals"] = [{"tag_id": k, "tag": TAG.get(k, f"tag {k}"), "reason": problem,
                             "bounded_action_han": hit, "utf8_candidate": candidate, "tags": n}
                            for (k, problem, hit, candidate), n in sorted(stats["tag refusals"].items())]
    stats["tag refusal locations"] = [
        {"package": rel, "movie": audit.protect(movie), "movie_index": index,
         "tag_id": code, "reason": reason, "tags": n}
        for (rel, movie, index, code, reason), n in sorted(stats["tag refusal locations"].items())]
    audit.metadata["ui"] = {
        "packages": packages, "movies": movies, "manifest_packages": len(manifest),
        "manifest_packages_missing": sorted(set(manifest) - set(package_results)),
        "manifest_hash_mismatches": sorted(k for k, r in package_results.items()
                                           if r["manifest"] and not r["manifest_match"]),
        "outside_manifest_packages_with_han": sum(not r["manifest"] and bool(
            r["movies_with_han"] or r.get("han_package_names")) for r in package_results.values()),
        "packages_detail": package_results, **stats,
    }


def config_fields(text):
    """Parse known simple/compound candidates plus UE3 array and indexed keys."""
    simple = {r.line: r for r in ini.records(text)}
    section = ""
    for i, line in enumerate(text.splitlines()):
        match = ini.SECTION.fullmatch(line)
        if match:
            section = match.group(1)
            continue
        if not section or not ini.HAN.search(line):
            continue
        if i in simple:
            r = simple[i]
            yield i, section, r.key, "", "simple_ini", r.source
            continue
        rows = list(structured.discover(line))
        if not rows:
            match = re.fullmatch(r"[ \t]*([.+-]?[A-Za-z_][\w.\[\]()+-]*)[ \t]*=[ \t]*(.*)", line)
            if match and ini.HAN.search(match[2]):
                key, value = match.groups()
                fields = [(field[1], field[2]) for field in structured.QUOTED_FIELD.finditer(value)
                          if ini.HAN.search(field[2])]
                rows = [("quoted_field", key, field, val) for field, val in fields]
                if not rows:
                    rows = [("complex_scalar", key, "", value.strip())]
        for kind, key, field, source in rows:
            yield i, section, key, field, kind, source


def create_room_counts(rel, text):
    counts = Counter()
    for _, _, field, _, _, source, _ in create_room.caption_lists(rel, text):
        counts[field] += bool(ini.HAN.search(source))
    if rel == create_room.HELP_FILE:
        counts["help descriptions"] = sum(bool(ini.HAN.search(source))
                                          for _, _, _, _, source in create_room.help_spans(text))
    if rel == create_room.ENGINE:
        counts["MatchTypeName (Create Room modes)"] = sum(
            section == "UTGame.TGOnlineLogic" and key == "+TGMatchTypeMappings"
            and field == "MatchTypeName" and source in create_room_gfx.LABELS
            for _, section, key, field, _, source in config_fields(text))
        counts["ModeTitle"] = sum(
            section == "UTGame.TGModeGuideController" and key == ".TGPVEMODELIST" and field == "ModeTitle"
            for _, section, key, field, _, _ in config_fields(text))
    return counts


def config_audit(audit, export, stage, source_root):
    actual_fields = set()
    pending = []
    contexts = defaultdict(dict)
    stats = Counter()
    room_counts = defaultdict(Counter)
    for part in ("TGame", "Engine"):
        ref_name = "manifest.json" if part == "TGame" else "engine-f4-source-manifest.json"
        reference = tr.load(tr.ROOT / "versions/v155" / ref_name)["files"]
        client = source_root if part == "TGame" else source_root.parent / "Engine"
        export_manifest = tr.load(export / f"{part}-manifest.json")["files"]
        export_audit = tr.load(export / part / "f4-export-audit.json")
        export_receipts = {r["path"]: r for r in export_audit["files"]}
        stats[f"{part} F4 decode failures"] = len(export_audit["failures"])
        staged = tr.load(stage / part / "staged-manifest.json")["files"]
        for rel, ref in sorted(reference.items()):
            if not rel.startswith(("Config/", "Localization/")):
                continue
            client_file = tr.safe_path(client, rel)
            original_ok = client_file.is_file() and tr.filehash(client_file) == ref["sha256"]
            if not original_ok:
                stats["missing or mismatched originals"] += 1
            plain = tr.safe_path(export / part, rel)
            if not plain.is_file():
                f4_original = ref.get("format") == "f4_container" or ref_name.startswith("engine-")
                if f4_original or not original_ok:
                    stats["files without plaintext export"] += 1
                    continue
                plain = client_file
            else:
                receipt = export_receipts[rel]
                if (receipt["source_sha256"] != ref["sha256"] or
                    tr.filehash(plain) != receipt["export_sha256"] or
                    receipt["export_sha256"] != export_manifest[rel]["sha256"]):
                    raise ValueError("private plaintext inventory mismatch")
            try:
                text = ini.decode(plain.read_bytes())[0]
            except (ValueError, UnicodeError):
                stats["unreadable exports"] += 1
                continue
            if not any(ini.SECTION.fullmatch(line) for line in text.splitlines()):
                stats["text files without INI sections"] += 1
                continue
            stats[f"{part} files read"] += 1
            before = list(config_fields(text))
            staged_file = tr.safe_path(stage / part, rel)
            if rel in staged:
                if tr.filehash(staged_file) != staged[rel]["staged_sha256"] or tr.filehash(plain) != staged[rel]["source_sha256"]:
                    raise ValueError("private staging receipt mismatch")
                after_text = ini.decode(staged_file.read_bytes())[0]
                if len(text.splitlines()) != len(after_text.splitlines()):
                    raise ValueError("staging changed line counts; exact occurrence comparison unavailable")
                after = Counter(config_fields(after_text))
                stats[f"{part} staged files compared"] += 1
            else:
                after_text = text
                after = Counter(before)
            if part == "TGame":
                for label, contents in (("original", text), ("staged", after_text)):
                    room_counts[label].update(create_room_counts(rel, contents))
            for row in before:
                index, section, key, field, kind, source = row
                loc = {"part": part, "file": rel, "section": section, "key": key}
                if field:
                    loc["field"] = field
                schema = (part, rel, section, key, field, kind)
                is_left = after[row] > 0
                if is_left:
                    after[row] -= 1
                else:
                    actual_fields.add(schema)
                    stats["Chinese occurrences changed in staging"] += 1
                if IDENTITY.search(key + field):
                    audit.handles.add(sha(source))
                    if 3 <= len(source) <= 48:
                        audit.sensitive_literals.add(source.strip('\"'))
                contexts[source][schema] = loc
                if is_left:
                    pending.append((schema, loc, source, kind, index))
    for schema, loc, source, kind, index in pending:
        if kind == "simple_ini":
            # A registered generic writer already handles this grammar.
            stats["unwritten simple INI occurrences"] += 1
            continue
        registered = schema in actual_fields
        if registered:
            stats["unwritten occurrences in empirically writable fields"] += 1
            continue
        reason = audit.hold(source, loc, "unregistered field writer" if kind == "quoted_field" else "INI-only")
        if reason == "possible personal handle":
            audit.handles.add(sha(source))
        guess = audit.glossary.get(source)
        if guess and (not ini.valid(source, guess) or catalog.assess(source, guess) is not None):
            guess = None
        if reason in {"map-name key", "fragment/ID", "possible personal handle", "item-ID mismatch or unresolved identity"}:
            guess = None
        if source in audit.report_only and reason == "no writer":
            guess = audit.report_only[source]
        audit.add(5, source, loc, reason, suggestion=guess,
                  suggestion_status="existing wording, no writer proof" if guess else None,
                  syntax=kind, first_line=index + 1)
    audit.metadata["config"] = dict(stats)
    audit.metadata["create_room_config_chinese"] = {k: dict(v) for k, v in room_counts.items()}
    return contexts


def catalog_audit(audit, export, contexts):
    draft = tr.load(tr.ROOT / "drafts/v155-offline-mt-candidates.json")
    queue = tr.load(export / "TGame-review-queue-final.json")
    queue_by_source = {r["source"]: r for r in queue["entries"]}
    if set(queue_by_source) != {r["source"] for r in draft["entries"]}:
        raise ValueError("private queue does not match original 19,757 sources")
    summary = acceptance.summarize(draft, audit.glossary)
    historical = acceptance.summarize(draft, pr_glossary())
    audit.metadata["catalog"] = {"main": summary, "pr_47": historical,
                                 "pr_47_head": BASELINE}
    for row in draft["entries"]:
        source = row["source"]
        english = audit.glossary.get(source)
        if english is not None and ini.valid(source, english) and catalog.assess(source, english) is None:
            continue
        queue_row = queue_by_source[source]
        known = list(contexts.get(source, {}).values())
        rough = queue_row["contexts"][0]
        original = {"part": "TGame", "file": rough["file"], "section": rough["section"], "key": rough["key"]}
        if rough.get("attribute"):
            original["field"] = rough["attribute"]
        context = next((c for c in known if c == original), original)
        kinds = queue_row["source_kinds"]
        fallback = ("format hold" if english is not None else
                    "unregistered field writer" if "quoted_field" in kinds and "simple_ini" not in kinds else
                    "INI-only" if "simple_ini" in kinds else "no writer")
        reason = audit.hold(source, context, fallback)
        if reason == "possible personal handle":
            audit.handles.add(sha(source))
        prior = pr_glossary_cache.get(source)
        suggestion = prior if prior and ini.valid(source, prior) and catalog.assess(source, prior) is None else None
        if source in audit.report_only:
            suggestion = audit.report_only[source]
        if reason in {"map-name key", "fragment/ID", "possible personal handle", "item-ID mismatch or unresolved identity"}:
            suggestion = None
        audit.add(1, source, context, reason, row["occurrences"], suggestion=suggestion,
                  suggestion_status="PR #47 review wording, inactive on main" if suggestion else None,
                  context_count=len(known), queue_priority=row["priority"],
                  pr_47_state=("report-only" if source in audit.report_only else
                               "accepted" if prior and ini.valid(source, prior) and catalog.assess(source, prior) is None
                               else "held"))
    if sum(r["category"] == 1 for r in audit.records.values()) != summary["manual_review_remaining"]:
        raise ValueError("catalog rows did not reconcile")


pr_glossary_cache = {}


def pr_glossary():
    """Replay the glossary order from PR #47 without checking out its branch."""
    if pr_glossary_cache:
        return pr_glossary_cache
    files = subprocess.check_output(["git", "ls-tree", "-r", "--name-only", BASELINE, "glossary"],
                                    cwd=tr.ROOT, text=True).splitlines()
    for name in sorted(p for p in files if p.endswith(".json")):
        data = json.loads(git_file(BASELINE, name))
        pr_glossary_cache.update(data)
    return pr_glossary_cache


def loading_audit(audit, game):
    import loading_screens as loading
    import ue3_texture

    names = loading.load_names()
    manifest = tr.load(tr.ROOT / "versions/v155/loading-manifest.json")["files"]
    locations = {p.stem.removeprefix("HUD_Map_"): p for p in sorted(
        (game / "CookedPC/UI/Maps").glob("HUD_Map_*.upk")) if p.is_file() and not p.is_symlink()}
    stats = Counter()
    results = defaultdict(list)
    for name in sorted(names.keys() | locations.keys()):
        entry = names.get(name, {})
        loc = {"map": name, "package": f"CookedPC/UI/Maps/HUD_Map_{name}.upk"}
        path = locations.get(name)
        known = manifest.get(loc["package"])
        words = []
        issue = None
        if path is None:
            issue = "map package missing"
        else:
            raw = path.read_bytes()
            try:
                package = upk_protected.parse(raw)
                words = [e for e in package.exports if e["name"].casefold().startswith("loadingword")]
            except GFX_EXCEPTIONS:
                package = None
                issue = "unbuildable: unreadable package"
            if package and not words:
                issue = "no LoadingWord"
        if known and path is not None and tr.digest(raw) != known["sha256"]:
            issue = "loading manifest hash mismatch"
        if issue:
            stats[issue] += 1
            results[issue].append(name)
            audit.add(6, entry.get("zh"), dict(loc, tag="LoadingWord"), issue,
                      vis="in-match" if issue != "no LoadingWord" else "rare",
                      evidence="source is the map-name catalog, texture text untranscribed")
            continue
        approved = loading.is_approved(names, name)
        if not approved:
            reason = "needs_review" if entry else "no loading catalog entry"
            stats[reason] += 1
            results[reason].append(name)
        elif not known:
            stats["approved packages absent from loading manifest"] += 1
        else:
            stats["manifest-matched approved maps"] += 1
        attempted_build = None
        for export in words:
            export_name = export["name"]
            if known and export_name in known["exports"] and approved:
                continue
            reason = "needs_review" if entry and not approved else "no loading catalog entry" if not entry else None
            if reason is None:
                try:
                    tex = ue3_texture.read_texture(raw, package, export)
                    size = tex["width"], tex["height"]
                    if tex["format"] != "PF_DXT5" or size not in ((512, 128), (256, 32)):
                        reason = f"unbuildable: unsupported {tex['format']} {size[0]}x{size[1]}"
                    else:
                        if attempted_build is None:
                            try:
                                _, patched, _ = loading.build_bytes(name, raw, names)
                                attempted_build = (set(patched), None)
                            except (ValueError, IndexError, KeyError, OSError, struct.error, zlib.error) as error:
                                attempted_build = (set(), type(error).__name__)
                        built, failure = attempted_build
                        if export_name in built:
                            reason = "buildable but absent from loading manifest"
                        elif failure:
                            reason = f"unbuildable: loading writer {failure}"
                        else:
                            reason = "LoadingWord skipped by current builder"
                except (ValueError, IndexError, KeyError, struct.error, zlib.error):
                    reason = "unbuildable: unreadable LoadingWord"
                stats[reason] += 1
                results[reason].append(name)
            audit.add(6, entry.get("zh"), dict(loc, tag=export_name), reason,
                      suggestion=entry.get("title") if entry.get("zh") else None,
                      suggestion_status="loading catalog candidate, installation blocked",
                      vis="in-match", evidence="catalog title proxy; original texture text untranscribed")
    audit.metadata["loading"] = {"catalog_maps": len(names), "original_packages": len(locations),
                                 "manifest_packages": len(manifest), "counts": dict(stats),
                                 "rejected_or_skipped_maps": {k: sorted(set(v)) for k, v in results.items()}}


def location_text(location):
    if "package" in location:
        out = list(dict.fromkeys(location[k] for k in ("package", "movie", "tag", "type") if k in location))
        if location.get("movie_index", 1) > 1:
            out[1] = f"{out[1]} #{location['movie_index']}"
        return " / ".join(out)
    value = f"{location.get('part', 'TGame')}/{location['file']} [{location['section']}] {location['key']}"
    return value + (" / " + location["field"] if "field" in location else "")


def ranking(row):
    location = location_text(row["location"]).lower()
    frequent = bool(re.search(r"gameroom|matchmaking|roommain|battlelobby|mainmenu|login|option|settings", location))
    kind = row["location"].get("type", "")
    label = kind in ("DefineEditText", "HTML text node") or kind.startswith("labelID / ")
    return (ORDER.index(row["estimated_visibility"]), not frequent, row["category"] not in (2, 3),
            not label, row["suggested_english"] is None, -row["occurrence_count"],
            len(row["source"] or ""), location, row["source"] or "")


def top_visible(items):
    visible = {}
    candidates = (r for r in items if r["source"] and not REDACTED.fullmatch(r["source"])
                  and r["estimated_visibility"] in ORDER[:4])
    for row in sorted(candidates, key=ranking):
        visible.setdefault(row["source"].strip(), row)
        if len(visible) == 100:
            break
    return list(visible.values())


def md_cell(text):
    from html import escape
    return escape(str(text or "—")).replace("|", "&#124;").replace("\n", "<br>").replace("\r", "")


WORK = {
    "no translation": ("Review exact GFX strings in context and add scoped wording with fit checks.", 1),
    "replacement retains Chinese": ("Review the residual Chinese in existing GFX wording.", 1),
    "package absent from UI manifest": ("Review the strings and verify original-package manifest admission.", 2),
    "INI-only": ("Add a lossless writer or exact scoped mapping for the uncovered INI scalar or array.", 3),
    "unregistered field writer": ("Register the exact record and field after validating serialization and consumer use.", 4),
    "no writer": ("Build a quote and markup-aware writer and verify the accepted wording in place.", 3),
    "format hold": ("Prove token order, delimiters and spacing and exercise a format round trip.", 3),
    "map-name key": ("Prove lookup behavior and translate only the display field or renderer output.", 5),
    "fragment/ID": ("Trace matching and concatenation at the consumer and preserve lookup identifiers.", 5),
    "possible personal handle": ("Verify display-name status locally and keep the source private.", 5),
    "item-ID mismatch or unresolved identity": ("Match item ID, original label and field scope before staging.", 4),
    "bitmap or glyph candidate": ("Inspect the screen visually and confirm caption-bearing assets or glyph runs.", 5),
    "needs_review": ("Confirm canonical map wording and regenerate the title texture with read-back checks.", 2),
    "no LoadingWord": ("Trace which asset supplies this map title.", 5),
    "writer skipped tag": ("Parse the skipped placement/action safely and verify record lengths.", 4),
    "possible nested or skipped AVM1 action": ("Add bounded nested action traversal and branch-offset tests.", 4),
    "unhandled GFX tag": ("Add a read-only tag parser and confirm string purpose before enabling edits.", 4),
}


def blockers(rows):
    groups = defaultdict(list)
    for row in rows:
        reason = row["hold_reason"]
        if reason.startswith("unbuildable"):
            reason = "unbuildable LoadingWord"
        groups[reason].append(row)
    result = []
    for reason, group in groups.items():
        work, effort = WORK.get(reason, ("Inspect the exact refusal and validate the affected package or field.", 4))
        sources = {r["source"] for r in group if r["source"] and not r["source"].startswith("SHA-256 ")}
        visible = {r["source"] for r in group if r["source"] in sources and
                   r["estimated_visibility"] in ORDER[:4]}
        result.append({"blocker": reason, "records": len(group), "distinct_sources": len(sources),
                       "visible_distinct_sources": len(visible), "effort": effort,
                       "score": round(len(visible) / effort, 2), "work": work})
    return sorted(result, key=lambda b: (-b["score"], b["effort"], b["blocker"]))


def coverage_table(rows, key, labels):
    out = ["| Group | Records | Occurrences |", "| --- | ---: | ---: |"]
    for ident, label in labels.items():
        group = [r for r in rows if r[key] == ident]
        out.append(f"| {label} | {len(group):,} | {sum(r['occurrence_count'] for r in group):,} |")
    return out


def markdown(data):
    rows, meta = data["items"], data["coverage"]
    cat, ui, ini_counts, loading = (meta[k] for k in ("catalog", "ui", "config", "loading"))
    f4_failures = sum(ini_counts.get(f"{p} F4 decode failures", 0) for p in ("TGame", "Engine"))
    out = ["# v155 untranslated client audit", "",
           f"Translation main audited at `{data['main_commit']}`. This is a static read-only audit of the "
           "documented v155 local client, repository catalogs and private plaintext staging.",
           "",
           f"The original 19,757-source F4 queue has **{cat['main']['manual_review_remaining']:,}** sources "
           f"without strict active acceptance on main. The draft PR #47 head has "
           f"**{cat['pr_47']['manual_review_remaining']:,}** under the same acceptance tooling, including "
           "53 report-only English pairs without a validated writer. PR #51 merged the review into main.",
           "",
           "## Counts by category", "", *coverage_table(rows, "category", CATEGORIES), "",
           "## Counts by estimated visibility", "",
           *coverage_table(rows, "estimated_visibility", dict(zip(ORDER, ORDER))), "",
           "Catalog counts use the original queue’s occurrence definition. Config records group exact Chinese "
           "values by part, file, section and key. GFX records group values by package, movie and tag/type. "
           "The same source can occur at multiple locations or in multiple categories. Art entries count "
           "candidate movies and loading entries count skipped exports or map-level gaps. Visibility is "
           "inferred from context names. The audit did not run the client. The top 100 uses one location per "
           "distinct source so duplicate labels do not crowd out other findings.",
           "", "## Coverage details", "",
           f"- UI inventory covered {ui['packages']} packages and {ui['movies']} writer-style embedded movies. "
           f"The UI manifest lists {ui['manifest_packages']} packages. "
           f"{ui['outside_manifest_packages_with_han']} outside it had Han in parsed movie strings, bounded "
           "script candidates or UE3 names. The JSON includes per-package observations. "
           "GFX types distinguish literal labelID assignments from other strings in clips that mention labelID.",
           f"- Config and localization included {ini_counts.get('TGame files read',0)} TGame and "
           f"{ini_counts.get('Engine files read',0)} Engine files. Staging changed "
           f"{ini_counts.get('Chinese occurrences changed in staging',0):,} Chinese occurrences. "
           "Category 5 reports leftover compound or unsupported scalar contexts with no observed write in the "
           "same section, key, field and syntax. An unchanged context can still have a specialized writer that "
           "requires a different source, record or approved binding. Simple INI locations already have a generic writer.",
           f"- The private F4 export recorded {f4_failures} decode failures. The configuration counts also "
           "track missing or mismatched originals and input files without readable INI sections.",
           f"- Loading covered {loading['catalog_maps']} map-name entries and {loading['original_packages']} "
           f"original packages. The loading manifest lists {loading['manifest_packages']}. "
           "Chinese names are catalog proxies for artwork. A blank source means no verified transcription.",
           "- Hashed text includes possible personal handles and sensitive-looking values. GFX tag tallies distinguish "
           "bounded AVM1 action evidence from weak UTF-8 byte runs. Binary art and unknown encodings remain "
           "unconfirmed. Unparsed action candidates may need manual verification. Fonts and images were not extracted.",
           "", "### PlaceObject and other skipped writer tags", "",
           "| Tag | Refusal | Action Han | UTF-8 candidate | Tags |",
           "| --- | --- | --- | --- | ---: |"]
    for row in ui["tag refusals"]:
        out.append(f"| {row['tag']} | {md_cell(row['reason'])} | {row['bounded_action_han']} | "
                   f"{row['utf8_candidate']} | {row['tags']:,} |")
    out.extend(["", "The JSON lists counts for every unhandled tag code. Detection in opaque assets is incomplete.",
                "", "### F4 holds on main", "", "| Hold | Sources |", "| --- | ---: |"])
    for reason, n in Counter(r["hold_reason"] for r in rows if r["category"] == 1).most_common():
        out.append(f"| {md_cell(reason)} | {n:,} |")
    out.extend(["", "### Parsed GFX misses by string type", "", "| String type | Records |",
                "| --- | ---: |"])
    for kind, n in Counter(r["location"]["type"] for r in rows if r["category"] == 2).most_common():
        out.append(f"| {md_cell(kind)} | {n:,} |")
    out.extend(["", "### Loading outcomes", "",
                "| Outcome | Count |", "| --- | ---: |"])
    for key, n in sorted(loading["counts"].items()):
        out.append(f"| {md_cell(key)} | {n:,} |")
    out.extend(["", "## Top 100 visible untranslated items", "",
                "| Rank | Chinese | Location | English suggestion |",
                "| ---: | --- | --- | --- |"])
    for i, row in enumerate(data["top_visible"], 1):
        out.append(f"| {i} | {md_cell(row['source'])} | {md_cell(location_text(row['location']))} | "
                   f"{md_cell(row['suggested_english'])} |")
    out.extend(["", "## Prioritized next steps and blockers", "",
                "Score is distinct source strings estimated visible divided by relative effort "
                "(1 for wording review through 5 for consumer or art investigation). Counts are "
                "candidate unlocks, can overlap across blockers and require the listed verification. "
                "Unknown art has zero transcribed strings.", "",
                "| Blocker | Records | Distinct strings | Visible strings | Effort | Score | Tool work |",
                "| --- | ---: | ---: | ---: | ---: | ---: | --- |"])
    for b in data["priorities"]:
        out.append(f"| {md_cell(b['blocker'])} | {b['records']:,} | {b['distinct_sources']:,} | "
                   f"{b['visible_distinct_sources']:,} | {b['effort']} | {b['score']:.2f} | {b['work']} |")
    out.extend(["", "## Reproduce", "",
                "Use the v155 game root documented by the existing loading tests and the private, manifest-verified "
                "F4 plaintext export. Run the current `nzqq_tr.py stage --all` for TGame and Engine into separate "
                "scratch directories under a single staging root. Supply those roots to the audit with Pillow available.",
                "", "```sh",
                'python3 tools/audit_v155_untranslated.py --game "$GAME" --export "$EXPORT" --staging "$STAGING" --report-dir "$REPORTS"',
                "```"])
    return "\n".join(out) + "\n"


def write_json(path, data):
    """Keep one audit record per line so locations can be reviewed in a diff."""
    metadata = {key: value for key, value in data.items() if key != "items"}
    header = json.dumps(metadata, ensure_ascii=False, indent=2, sort_keys=True)
    tmp = path.with_suffix(".json.tmp")
    with tmp.open("x", encoding="utf-8") as report:
        report.write(header[:-2] + ',\n  "items": [\n')
        for index, row in enumerate(data["items"]):
            if index:
                report.write(",\n")
            report.write("    " + json.dumps(row, ensure_ascii=False, sort_keys=True))
        report.write("\n  ]\n}\n")
    tmp.replace(path)


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--game", type=Path, required=True)
    p.add_argument("--export", type=Path, required=True)
    p.add_argument("--staging", type=Path, required=True)
    p.add_argument("--report-dir", type=Path, required=True)
    args = p.parse_args()
    destinations = [args.report_dir / f"v155-untranslated-audit.{ext}" for ext in ("json", "md")]
    if any(d.exists() for d in destinations):
        p.error("reports must be new files")
    if any(args.report_dir.resolve().is_relative_to(root.resolve())
           for root in (args.game.parent, args.export, args.staging, Path("/mnt/media"))):
        p.error("report directory must be outside game and private input trees")
    notes, complex_pairs, resolved = read_prior()
    audit = Audit(tr.dictionary()[0], notes, complex_pairs, resolved)
    draft = tr.load(tr.ROOT / "drafts/v155-offline-mt-candidates.json")
    audit.sensitive_literals.update(row["source"] for row in draft["entries"]
                                    if sha(row["source"]) in audit.handles)
    del draft
    contexts = config_audit(audit, args.export, args.staging, args.game)
    catalog_audit(audit, args.export, contexts)
    print("Catalog and config complete", flush=True)
    ui_audit(audit, args.game)
    print("GFX and art inventory complete", flush=True)
    loading_audit(audit, args.game)
    items = sorted(audit.records.values(), key=lambda r: (r["category"], location_text(r["location"]),
                                                          r["source"] or "", r["hold_reason"]))
    visible = top_visible(items)
    data = {"schema": 1, "version": "v155", "main_commit": subprocess.check_output(
        ["git", "rev-parse", "HEAD"], cwd=tr.ROOT, text=True).strip(),
        "coverage": audit.metadata, "items": items, "top_visible": visible, "priorities": blockers(items)}
    write_json(destinations[0], data)
    destinations[1].write_text(markdown(data), encoding="utf-8")
    print("Report records by category:", dict(sorted(Counter(r["category"] for r in items).items())))


if __name__ == "__main__":
    main()
