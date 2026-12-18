"""Generate translations/v155/loading-screens.json (322 v155 maps -> English title + subtitle).

Inputs (read-only): v155 Config/DefaultGame.ini (F4) for map -> Chinese NickName, the repo's reviewed
glossary for Chinese -> English, and AF_TITLES below (transcribed by eye from the English reference art,
typos corrected).  Nothing from the game is written; output is a small JSON of plain strings.
usage: build_loading_names.py GAME_DIR [OUT]
"""
import collections
import glob
import json
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import nzqq_f4_codec  # noqa: E402

MODES = {
    "mech": "Mech Match - Face the power of Storm Mech.",
    "snd": "Search & Destroy - GSDU must prevent Rangers from blowing up the target position.",
    "mut": "Mutation - Human or Mutation camp? Only evolution can decide.",
    "td": "Tower Defense - Deploy traps to prevent the base from being destroyed.",
    "tdm": "Team Deathmatch - Eliminate enemies in sight!",
    "surv": "Survival - Defend the center from Cyborgs attack.",
    "mtdm": "Mech TDM - Autobots, roll out!",
    "mdest": "Mech Destruction - Drive a MECH to defend or destroy the base core.",
    "ffa": "Free-for-all - Take down everyone and you will be the winner.",
    "snip": "Sniper Match - Welcome to the battlefield for snipers only.",
    "elim": "Elimination - Don't hesitate to kill every single enemy.",
    "esc": "Search & Escape - GSDU must prevent Rangers from escaping through the target position.",
    "def": "Defense Match - Defend the base from Cyborgs attack!",
    "dom": "Domination - Capture the target position and hold it to gather resources.",
    "gren": "Grenade Match - Fire in the hole!",
    "melee": "Melee Match - Leave all behind, it's grenade time!",
    "crazy": "Crazy TDM - Bring on the cutting-edge weapon system.",
    "tmatch": "Tank Match - King of land war, let enemies tremble in the fire!",
    "tseige": "Tank Siege - Destroy the target building in the limited time.",
    "stdm": "Super TDM - Enlarge the battlefield and let the killing begin.",
    "duel": "One-on-One - Two players are pitted against each other in a classic duel to the finish!",
    "encl": "Encirclement - Get in the position and smack down the enemy, move!",
}

# Assault Fire art titles (typos fixed): map -> (title, mode key or None)
AF = {
    "Canyon": ("Storm Rift", "mech"), "Capital_1": ("London", "snd"), "Capital_12": ("Old Town", "mut"),
    "Capital_14": ("Champion Land", "mech"), "Capital_15": ("800 Show", "snd"),
    "Capital_17": ("Alliance Mansion", "td"), "Capital_22": ("Desert Temple", "td"),
    "Capital_3": ("Sun Plaza", "mech"), "Capital_4": ("Horror City", "mut"),
    "Capital_5": ("Railway Station", "snd"), "Capital_6": ("The Bridge", "tdm"),
    "Capital_9": ("The Quarry", "snd"), "Factory_1": ("Assembly Center", "surv"),
    "Factory_10": ("Parking Lot", "tdm"), "Factory_100": ("Angel City 2033", "mtdm"),
    "Factory_101": ("Eye of Apocalypse", "mdest"), "Factory_102": ("Industrial Park", "snd"),
    "Factory_13": ("Factory 13", "snd"), "Factory_18": ("Death Construction Site", "ffa"),
    "Factory_19": ("Slaughter City", "snip"), "Factory_2": ("Supplies Warehouse", "elim"),
    "Factory_20": ("Building Yard", "mech"), "Factory_21": ("Polar Fortress", "mech"),
    "Factory_22": ("Virus Zone", "mut"), "Factory_26": ("Storage Center", "snd"),
    "Factory_27": ("Lab D9", "esc"), "Factory_3": ("Steel Forest", "def"),
    "Factory_35_simple": ("Ice World", "tdm"), "Factory_37": ("Industrial Park - Grey", "snd"),
    "Factory_4": ("Material Station", "elim"), "Factory_5": ("Oil Well", "dom"),
    "Factory_6": ("Distribution Room", "tdm"), "Factory_7": ("The Prison", "snd"),
    "Factory_8": ("Snow Valley", "elim"), "Factory_83": ("Shadow of Cyborgs", "def"),
    "Forge": ("Fuel Station", "snd"), "Grenade_1": ("Ice Fortress", "gren"),
    "Grenade_2": ("Winter Paradise", "gren"), "Knife_1": ("The Sewer", "melee"),
    "Knife_2": ("Hydraulic Workshop", "melee"), "Knife_3": ("Snow Outpost", "melee"),
    "Knife_4": ("The Colosseum", "melee"), "Knife_5": ("Gravity Lab", "melee"),
    "Knife_6": ("Waterfall", "melee"), "Knife_7": ("Research Center", "melee"),
    "Maya_1": ("The Temple", "tdm"), "Maya_2": ("Maya Garden", "tdm"), "Maya_3": ("The Altar", "surv"),
    "Maya_4": ("Aztec", "snd"), "Maya_5": ("The Mine", "snip"), "Maya_6": ("Archaeological Base", "mut"),
    "Maya_7": ("OCT Bay", "mut"), "Nuke": ("Refinery", "snd"), "Seashore": ("Seashore Town", "snd"),
    "Seashore_3": ("Neighborhoods", "tdm"), "Seashore_4": ("The Beacon", "tdm"),
    "Seashore_6": ("Crazy Town", "crazy"), "Seashore_8": ("Island Camp", "tdm"),
    "Seashore_9": ("Greece", "snd"), "Ship_2": ("Cargo Ship", "snip"), "Ship_4": ("Aircraft Carrier", "tdm"),
    "Ship_5": ("Silent Dock", "tdm"), "Ship_6": ("Ammunition Depot", "tdm"),
    "Ship_7": ("Harbor Entrance", "stdm"), "Tank": ("Wild Frontier", "tmatch"),
    "Tank_2": ("Wild Frontier", "tseige"), "Tank_3": ("Ammar Tower", "tmatch"),
    "Tuscan": ("Blood Castle", "snd"), "Tutorial": ("Tutorial", None),
    "Tutorial_1": ("Desert Camp", "duel"), "Tutorial_2": ("Trenches", "duel"),
    "Tutorial_4": ("Area 21", "snd"), "Tutorial_5": ("Hidden Place", "encl"),
    "Tutorial_9": ("Base X", "duel"),
}
# AF file names without a v155 twin of the same name, matched to the v155 map of the same title
ALIAS = {"Nuke": "Nuke_1", "Seashore": "Seashore_1"}

PREFIX_MODE = {"BM": "snd", "NBM": "snd", "TM": "tdm", "NTM": "tdm", "CTM": "tdm", "TTM": "tdm", "SV": "surv",
               "SV3": "surv", "SV4": "surv", "Bio": "mut", "Bio2": "mut", "Bio3": "mut", "MHM": "mech",
               "MTM": "mtdm", "IM": "melee", "TDB": "tmatch"}
MAX_TITLE = 22


def read_nicks(game_dir):
    raw = open(os.path.join(game_dir, "Config", "DefaultGame.ini"), "rb").read()
    text = nzqq_f4_codec.decode(raw).decode("gbk", "replace")
    by = collections.defaultdict(list)
    for _id, nick, mapname in re.findall(r'GameMapSettings=\(MapId=(\d+),\s*NickName="([^"]*)",\s*MapName="([^"]*)"', text):
        m = re.match(r"(?:([A-Za-z0-9]+)-)?(.+?)(?:_Main)?$", mapname)
        by[m.group(2)].append((m.group(1) or "", nick))
    return by


def read_glossary(root):
    gl = {}
    for f in sorted(glob.glob(os.path.join(root, "glossary", "*.json"))):
        d = json.load(open(f, encoding="utf-8"))
        if isinstance(d, dict):
            for k, v in d.items():
                if isinstance(v, str):
                    gl.setdefault(k, v)
    # The map/mode table is the one source for map names, so loading screens match the lobby.
    table = json.load(open(os.path.join(root, "translations", "v155", "maps-modes.json"), encoding="utf-8"))
    gl.update(table["maps"])
    gl.update(table["modes"])
    return gl


def build(game_dir, root):
    maps = sorted(os.path.basename(p)[8:-4] for p in glob.glob(os.path.join(game_dir, "CookedPC/UI/Maps/HUD_Map_*.upk")))
    nicks, gl = read_nicks(game_dir), read_glossary(root)
    af = dict(AF)
    for a, b in ALIAS.items():
        if a in af:
            af[b] = af.pop(a)
    out = {}
    for m in maps:
        rows = nicks.get(m, [])
        mode = next((PREFIX_MODE[p] for p, _ in rows if p in PREFIX_MODE), None)
        nick = rows[0][1] if rows else ""
        if m in af:
            title, mode = af[m][0], af[m][1]
            e = {"title": title, "source": "assault-fire-art-corrected", "needs_review": False}
        elif nick and nick in gl:
            e = {"title": gl[nick], "source": "v155-translation", "needs_review": False}
        else:
            e = {"title": re.sub(r"_+", " ", m), "source": "fallback-from-file-name", "needs_review": True}
        if len(e["title"]) > MAX_TITLE:
            e["needs_review"] = True
            e["review_reason"] = "title longer than %d characters; check it fits" % MAX_TITLE
        e["subtitle"] = MODES[mode] if mode else ""
        e["subtitle_source"] = ("assault-fire-art-corrected" if m in af else "mode-from-map-prefix") if mode else "none"
        if nick:
            e["zh"] = nick
        out[m] = e
    return out


if __name__ == "__main__":
    game = sys.argv[1]
    dest = sys.argv[2] if len(sys.argv) > 2 else os.path.join(HERE, "..", "translations", "v155", "loading-screens.json")
    data = build(game, os.path.join(HERE, ".."))
    json.dump({"schema": 1, "maps": data}, open(dest, "w", encoding="utf-8"), ensure_ascii=False, indent=1, sort_keys=True)
    c = collections.Counter(v["source"] for v in data.values())
    print(len(data), dict(c), "needs_review", sum(v["needs_review"] for v in data.values()))
