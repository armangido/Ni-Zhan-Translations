"""Version-independent translation inventory and plaintext export workflow."""
import argparse
from collections import Counter
import hashlib
import json
from pathlib import Path, PurePosixPath
import re
import sys

from formats import ini

ROOT=Path(__file__).resolve().parents[1]
LATEST_REVIEWED_UI_MODE=153


def mode_at_least(mode, first, include_mission_v2=False):
    """Match released structured modes, including the optional v2 precursor."""
    if mode == "reviewed_mission_fields_v2":
        return include_mission_v2
    if not isinstance(mode,str):
        return False
    match=re.fullmatch(r"reviewed_ui_fields_v([1-9][0-9]*)",mode)
    return bool(match and first <= int(match.group(1)) <= LATEST_REVIEWED_UI_MODE)


def supported_structured_mode(mode):
    return mode in (None,"reviewed_mission_fields_v1","reviewed_mission_fields_v2") or mode_at_least(mode,3)

def digest(data): return hashlib.sha256(data).hexdigest()
def filehash(path):
    with path.open("rb") as f:
        h=hashlib.sha256()
        for block in iter(lambda:f.read(1024*1024),b""):
            h.update(block)
        return h.hexdigest()
def load(path): return json.loads(path.read_text(encoding="utf-8-sig"))
def save(path,data):
    path.parent.mkdir(parents=True,exist_ok=True)
    tmp=path.with_name(path.name+".tmp")
    tmp.write_text(json.dumps(data,ensure_ascii=False,indent=2,sort_keys=True)+"\n",encoding="utf-8")
    tmp.replace(path)

def safe_path(root,rel):
    relative=PurePosixPath(rel)
    if relative.is_absolute() or ".." in relative.parts or "\\" in rel or ":" in rel:
        raise ValueError("invalid resource path")
    path=(root/rel).resolve()
    if not path.is_relative_to(root.resolve()) or path==root.resolve():
        raise ValueError("invalid resource path")
    return path
def resources(root):
    candidates=[]
    for folder in ("Config","Localization","CookedPC/UI"):
        d=root/folder
        if not d.is_dir(): continue
        for p in d.rglob("*"):
            if p.is_file() and not p.is_symlink() and p.suffix.lower() in (".ini",".int",".cht",".loc",".upk",".gfx",".swf"):
                candidates.append(p)
    return sorted(set(candidates))
def classify(path):
    with path.open("rb") as f: head=f.read(8)
    if head.startswith(b"\xf4"*4): return "f4_container"
    if path.suffix.lower() in (".upk",".gfx",".swf"): return "binary_ui"
    try:
        text,_,_=ini.decode(path.read_bytes())
        if not re.search(r"(?m)^\s*\[[^\]\r\n]+\]",text):
            return "unknown_text"
        return "plain_ini"
    except (UnicodeError,ValueError): return "unknown"
def scan(root,version):
    files={}
    for path in resources(root):
        rel=path.relative_to(root).as_posix()
        files[rel]={"sha256":filehash(path),"size":path.stat().st_size,"format":classify(path)}
    return {"schema":1,"version":version,"files":files}
def manifest_path(version):
    if not re.fullmatch(r"v[0-9]+",version): raise ValueError("invalid version")
    return ROOT/"versions"/version/"manifest.json"
def dictionary():
    out={}
    for p in sorted((ROOT/"glossary").glob("*.json")):
        for k,v in load(p).items():
            if k in out: raise ValueError("duplicate glossary key: "+k)
            out[k]=v
    bindings={}
    for row in load(ROOT/"overrides/bindings.json"):
        k=(row["file"],row["section"],row["key"],row["occurrence"],row["source"])
        if k in bindings: raise ValueError("duplicate override binding")
        bindings[k]=row["english"]
    return out,bindings
def lookup(rel,r,glossary,bindings):
    return bindings.get((rel,r.section,r.key,r.occurrence,r.source),glossary.get(r.source))
def check(root,manifest):
    problems=[]
    for rel,info in manifest["files"].items():
        path=safe_path(root,rel)
        if not path.is_file() or path.stat().st_size!=info["size"] or filehash(path)!=info["sha256"]:
            problems.append(rel)
    return problems

def extract(root,manifest):
    glossary,bindings=dictionary()
    rows=[]; skipped=[]; unparsed=[]
    for rel,info in manifest["files"].items():
        if info["format"]!="plain_ini":
            skipped.append({"file":rel,"reason":info["format"]}); continue
        path=safe_path(root,rel)
        raw=path.read_bytes()
        if digest(raw)!=info["sha256"]: raise ValueError("source changed: "+rel)
        text,_,_=ini.decode(raw)
        parsed=ini.records(text)
        seen_lines={r.line for r in parsed}
        for i,line in enumerate(text.splitlines(keepends=True)):
            if i not in seen_lines and ini.HAN.search(line):
                unparsed.append({"file":rel,"line":i+1,"reason":"non-simple Chinese-bearing line"})
        for r in parsed:
            target=lookup(rel,r,glossary,bindings)
            state="missing" if target is None else "covered" if ini.valid(r.source,target) else "review"
            rows.append(dict(file=rel,section=r.section,key=r.key,occurrence=r.occurrence,source=r.source,english=target,state=state))
    return {"rows":rows,"skipped":skipped,"unparsed_lines":unparsed,"counts":dict(Counter(x["state"] for x in rows))}
def mission_field_mappings(glossary, mode="reviewed_mission_fields_v2"):
    """Permit explicitly reviewed batches and reject stale or conflicting mappings."""
    paths=["overrides/v155_ui_manual_batch13.json"]
    if mode_at_least(mode,3,include_mission_v2=True):
        paths.append("overrides/v155_ui_manual_batch16.json")
    elif mode!="reviewed_mission_fields_v1":
        raise ValueError("unsupported structured staging mode")
    if mode_at_least(mode,5):
        paths.append("overrides/v155_ui_manual_batch30.json")
    if mode_at_least(mode,11):
        paths.append("overrides/v155_ui_manual_batch53.json")
    if mode_at_least(mode,16):
        paths.append("overrides/v155_ui_manual_batch58.json")
    approved={}
    for path in paths:
        for source,target in load(ROOT/path).items():
            if source in approved and approved[source]!=target:
                raise ValueError("conflicting reviewed mission mapping")
            approved[source]=target
    if any(glossary.get(source)!=target or not ini.valid(source,target)
           for source,target in approved.items()):
        raise ValueError("stale or invalid reviewed mission mapping")
    return approved

def rank_field_mappings(glossary):
    approved=load(ROOT/"overrides/v155_ui_manual_batch18.json")
    if any(glossary.get(source)!=target or not ini.valid(source,target)
           for source,target in approved.items()):
        raise ValueError("stale or invalid reviewed rank mapping")
    return approved

def skill_field_mappings(glossary,include_pet=False,extra=False,latest=False):
    approved={}
    paths=["overrides/v155_ui_manual_batch16.json","overrides/v155_ui_manual_batch28.json"]
    if include_pet: paths.append("overrides/v155_ui_manual_batch33.json")
    if extra: paths.append("overrides/v155_ui_manual_batch59.json")
    if latest: paths.append("overrides/v155_ui_manual_batch60.json")
    for path in paths:
        for source,target in load(ROOT/path).items():
            if source in approved and approved[source]!=target:
                raise ValueError("conflicting reviewed skill mapping")
            approved[source]=target
    if any(glossary.get(source)!=target or not ini.valid(source,target)
           for source,target in approved.items()):
        raise ValueError("stale or invalid reviewed skill mapping")
    return approved

def talent_field_mappings(glossary,more=False,extra=False):
    approved=load(ROOT/"overrides/v155_ui_manual_batch49.json")
    if more:
        for source,target in load(ROOT/"overrides/v155_ui_manual_batch50.json").items():
            if source in approved and approved[source]!=target:
                raise ValueError("conflicting reviewed talent mapping")
            approved[source]=target
    if extra:
        for source,target in load(ROOT/"overrides/v155_ui_manual_batch56.json").items():
            if source in approved and approved[source]!=target:
                raise ValueError("conflicting reviewed talent mapping")
            approved[source]=target
    if any(glossary.get(source)!=target or not ini.valid(source,target) for source,target in approved.items()):
        raise ValueError("stale or invalid reviewed talent mapping")
    return approved

def trap_field_mappings(glossary,more=False,extra=False):
    approved=load(ROOT/"overrides/v155_ui_manual_batch51.json")
    if more:
        for source,target in load(ROOT/"overrides/v155_ui_manual_batch52_descriptions.json").items():
            if source in approved and approved[source]!=target:
                raise ValueError("conflicting reviewed trap mapping")
            approved[source]=target
    if extra:
        for source,target in load(ROOT/"overrides/v155_ui_manual_batch57_descriptions.json").items():
            if source in approved and approved[source]!=target:
                raise ValueError("conflicting reviewed trap mapping")
            approved[source]=target
    if any(glossary.get(source)!=target or not ini.valid(source,target) for source,target in approved.items()):
        raise ValueError("stale or invalid reviewed trap mapping")
    return approved

def trap_name_mappings(glossary,extra=False):
    approved=load(ROOT/"overrides/v155_ui_manual_batch52_names.json")
    if extra:
        for source,target in load(ROOT/"overrides/v155_ui_manual_batch57_names.json").items():
            if source in approved and approved[source]!=target:
                raise ValueError("conflicting reviewed trap name mapping")
            approved[source]=target
    if any(glossary.get(source)!=target or not ini.valid(source,target) for source,target in approved.items()):
        raise ValueError("stale or invalid reviewed trap name mapping")
    return approved

def research_trap_names(names):
    """The research list's cards are narrow: its own shorter names win over the usual ones."""
    path=ROOT/"overrides/research-names.json"
    return {**names,**load(path)["traps"]} if path.is_file() else names

def season_field_mappings(glossary,more=False):
    approved=load(ROOT/"overrides/v155_ui_manual_batch54.json")
    if more:
        for source,target in load(ROOT/"overrides/v155_ui_manual_batch55.json").items():
            if source in approved and approved[source]!=target:
                raise ValueError("conflicting reviewed season mapping")
            approved[source]=target
    if any(glossary.get(source)!=target or not ini.valid(source,target) for source,target in approved.items()):
        raise ValueError("stale or invalid reviewed season mapping")
    return approved

def item_field_mappings(glossary,more=False,context=False,extra=False,latest=False,next_batch=False,next_names=False,more_names=False,more_descriptions=False,latest_descriptions=False,extra_descriptions=False,final_descriptions=False,additional_descriptions=False,later_descriptions=False,next_descriptions=False,supplemental_descriptions=False,further_descriptions=False,more_item_batch=False,context_descriptions=False,latest_item_names=False):
    from formats import catalog
    mappings=[]
    for path in ("overrides/v155_ui_manual_batch61_item_names.json","overrides/v155_ui_manual_batch61_item_descriptions.json"):
        approved=load(ROOT/path)
        if any(glossary.get(source)!=target or not ini.valid(source,target) or catalog.assess(source,target) is not None for source,target in approved.items()):
            raise ValueError("stale or invalid reviewed item mapping")
        mappings.append(approved)
    if more:
        for source,target in load(ROOT/"overrides/v155_ui_manual_batch62_item_names.json").items():
            if source in mappings[0] and mappings[0][source]!=target:
                raise ValueError("conflicting reviewed item name mapping")
            if glossary.get(source)!=target or not ini.valid(source,target) or catalog.assess(source,target) is not None:
                raise ValueError("stale or invalid reviewed item name mapping")
            mappings[0][source]=target
    if extra:
        for index,path in enumerate(("overrides/v155_ui_manual_batch64_item_names.json","overrides/v155_ui_manual_batch64_item_descriptions.json")):
            for source,target in load(ROOT/path).items():
                if source in mappings[index] and mappings[index][source]!=target:
                    raise ValueError("conflicting reviewed item mapping")
                if glossary.get(source)!=target or not ini.valid(source,target) or catalog.assess(source,target) is not None:
                    raise ValueError("stale or invalid reviewed item mapping")
                mappings[index][source]=target
    if context:
        original=load(ROOT/"archive/v154/item-name-glossary-v72.json")["names"]
        for source,target in load(ROOT/"overrides/v155_ui_manual_batch63_item_names.json").items():
            if source in mappings[0] and mappings[0][source]!=target:
                raise ValueError("conflicting reviewed item name mapping")
            if original.get(source)!=target or not ini.valid(source,target) or catalog.assess(source,target) is not None:
                raise ValueError("stale or invalid context-specific item name")
            mappings[0][source]=target
    if latest:
        for source,target in load(ROOT/"overrides/v155_ui_manual_batch65_item_descriptions.json").items():
            if source in mappings[1] and mappings[1][source]!=target:
                raise ValueError("conflicting reviewed item description mapping")
            if glossary.get(source)!=target or not ini.valid(source,target) or catalog.assess(source,target) is not None:
                raise ValueError("stale or invalid reviewed item description mapping")
            mappings[1][source]=target
    if next_batch:
        for source,target in load(ROOT/"overrides/v155_ui_manual_batch66_item_descriptions.json").items():
            if source in mappings[1] and mappings[1][source]!=target:
                raise ValueError("conflicting reviewed item description mapping")
            if glossary.get(source)!=target or not ini.valid(source,target) or catalog.assess(source,target) is not None:
                raise ValueError("stale or invalid reviewed item description mapping")
            mappings[1][source]=target
    if next_names:
        for source,target in load(ROOT/"overrides/v155_ui_manual_batch67_item_names.json").items():
            if source in mappings[0] and mappings[0][source]!=target:
                raise ValueError("conflicting reviewed item name mapping")
            if glossary.get(source)!=target or not ini.valid(source,target) or catalog.assess(source,target) is not None:
                raise ValueError("stale or invalid reviewed item name mapping")
            mappings[0][source]=target
    if more_names:
        for source,target in load(ROOT/"overrides/v155_ui_manual_batch68_item_names.json").items():
            if source in mappings[0] and mappings[0][source]!=target:
                raise ValueError("conflicting reviewed item name mapping")
            if glossary.get(source)!=target or not ini.valid(source,target) or catalog.assess(source,target) is not None:
                raise ValueError("stale or invalid reviewed item name mapping")
            mappings[0][source]=target
    if more_descriptions:
        for source,target in load(ROOT/"overrides/v155_ui_manual_batch69_item_descriptions.json").items():
            if source in mappings[1] and mappings[1][source]!=target:
                raise ValueError("conflicting reviewed item description mapping")
            if glossary.get(source)!=target or not ini.valid(source,target) or catalog.assess(source,target) is not None:
                raise ValueError("stale or invalid reviewed item description mapping")
            mappings[1][source]=target
    if latest_descriptions:
        for source,target in load(ROOT/"overrides/v155_ui_manual_batch70_item_descriptions.json").items():
            if source in mappings[1] and mappings[1][source]!=target:
                raise ValueError("conflicting reviewed item description mapping")
            if glossary.get(source)!=target or not ini.valid(source,target) or catalog.assess(source,target) is not None:
                raise ValueError("stale or invalid reviewed item description mapping")
            mappings[1][source]=target
    if extra_descriptions:
        for source,target in load(ROOT/"overrides/v155_ui_manual_batch73_item_descriptions.json").items():
            if source in mappings[1] and mappings[1][source]!=target:
                raise ValueError("conflicting reviewed item description mapping")
            if glossary.get(source)!=target or not ini.valid(source,target) or catalog.assess(source,target) is not None:
                raise ValueError("stale or invalid reviewed item description mapping")
            mappings[1][source]=target
    if final_descriptions:
        for source,target in load(ROOT/"overrides/v155_ui_manual_batch74_item_descriptions.json").items():
            if source in mappings[1] and mappings[1][source]!=target:
                raise ValueError("conflicting reviewed item description mapping")
            if glossary.get(source)!=target or not ini.valid(source,target) or catalog.assess(source,target) is not None:
                raise ValueError("stale or invalid reviewed item description mapping")
            mappings[1][source]=target
    if additional_descriptions:
        for source,target in load(ROOT/"overrides/v155_ui_manual_batch77_item_descriptions.json").items():
            if source in mappings[1] and mappings[1][source]!=target:
                raise ValueError("conflicting reviewed item description mapping")
            if glossary.get(source)!=target or not ini.valid(source,target) or catalog.assess(source,target) is not None:
                raise ValueError("stale or invalid reviewed item description mapping")
            mappings[1][source]=target
    if later_descriptions:
        for source,target in load(ROOT/"overrides/v155_ui_manual_batch78_item_descriptions.json").items():
            if source in mappings[1] and mappings[1][source]!=target:
                raise ValueError("conflicting reviewed item description mapping")
            if glossary.get(source)!=target or not ini.valid(source,target) or catalog.assess(source,target) is not None:
                raise ValueError("stale or invalid reviewed item description mapping")
            mappings[1][source]=target
    if next_descriptions:
        for source,target in load(ROOT/"overrides/v155_ui_manual_batch79_item_descriptions.json").items():
            if source in mappings[1] and mappings[1][source]!=target:
                raise ValueError("conflicting reviewed item description mapping")
            if glossary.get(source)!=target or not ini.valid(source,target) or catalog.assess(source,target) is not None:
                raise ValueError("stale or invalid reviewed item description mapping")
            mappings[1][source]=target
    if supplemental_descriptions:
        for source,target in load(ROOT/"overrides/v155_ui_manual_batch80_item_descriptions.json").items():
            if source in mappings[1] and mappings[1][source]!=target:
                raise ValueError("conflicting reviewed item description mapping")
            if glossary.get(source)!=target or not ini.valid(source,target) or catalog.assess(source,target) is not None:
                raise ValueError("stale or invalid reviewed item description mapping")
            mappings[1][source]=target
    if further_descriptions:
        for source,target in load(ROOT/"overrides/v155_ui_manual_batch81_item_descriptions.json").items():
            if source in mappings[1] and mappings[1][source]!=target:
                raise ValueError("conflicting reviewed item description mapping")
            if glossary.get(source)!=target or not ini.valid(source,target) or catalog.assess(source,target) is not None:
                raise ValueError("stale or invalid reviewed item description mapping")
            mappings[1][source]=target
    if more_item_batch:
        for index,path in enumerate(("overrides/v155_item_names_batch102.json","overrides/v155_item_descriptions_batch102.json")):
            for source,target in load(ROOT/path).items():
                if source in mappings[index] and mappings[index][source]!=target:
                    raise ValueError("conflicting reviewed item mapping")
                if glossary.get(source)!=target or not ini.valid(source,target) or catalog.assess(source,target) is not None:
                    raise ValueError("stale or invalid reviewed item mapping")
                mappings[index][source]=target
    if context_descriptions:
        for source,record in load(ROOT/"overrides/v155_item_context_descriptions_batch103.json").items():
            if not isinstance(record,dict) or set(record)!={"expected_glossary","target"}:
                raise ValueError("invalid contextual item description record")
            target=record["target"]
            if glossary.get(source)!=record["expected_glossary"] or not ini.valid(source,target) or catalog.assess(source,target) is not None:
                raise ValueError("stale or invalid contextual item description")
            if source in mappings[1] and mappings[1][source]!=target:
                raise ValueError("conflicting contextual item description")
            mappings[1][source]=target
    if latest_item_names:
        for source,target in load(ROOT/"overrides/v155_item_names_batch104.json").items():
            if source in mappings[0] and mappings[0][source]!=target:
                raise ValueError("conflicting reviewed item name")
            if glossary.get(source)!=target or not ini.valid(source,target) or catalog.assess(source,target) is not None:
                raise ValueError("stale or invalid reviewed item name")
            mappings[0][source]=target
    return tuple(mappings)

def reward_field_mappings(glossary):
    from formats import catalog
    approved=load(ROOT/"glossary/v155-localization-reviewed-batch71.json")
    if any(glossary.get(source)!=target or not ini.valid(source,target) or catalog.assess(source,target) is not None for source,target in approved.items()):
        raise ValueError("stale or invalid reviewed rank reward mapping")
    return approved

def rouge_field_mappings(glossary):
    from formats import catalog
    approved=load(ROOT/"overrides/v155_rouge_manual_batch76.json")
    if any(glossary.get(source)!=target or not ini.valid(source,target) or catalog.assess(source,target) is not None for source,target in approved.items()):
        raise ValueError("stale or invalid reviewed shield help mapping")
    return approved

def card_field_mappings(glossary):
    from formats import catalog
    approved=load(ROOT/"overrides/v155_cards_manual_batch82.json")
    if set(approved)!={"name","description1","description2"}:
        raise ValueError("invalid card display mapping fields")
    if any(glossary.get(source)!=target or not ini.valid(source,target) or catalog.assess(source,target) is not None for values in approved.values() for source,target in values.items()):
        raise ValueError("stale or invalid reviewed card display mapping")
    return approved

def season_store_mappings(glossary):
    from formats import catalog
    approved=load(ROOT/"overrides/v155_season_store_manual_batch83.json")
    if any(glossary.get(source)!=target or not ini.valid(source,target) or catalog.assess(source,target) is not None for source,target in approved.items()):
        raise ValueError("stale or invalid reviewed season store description")
    return approved

def commodity_field_mappings(glossary):
    from formats import catalog
    approved=load(ROOT/"overrides/v155_commodity_descriptions_batch84.json")
    if any(glossary.get(source)!=target or not ini.valid(source,target) or catalog.assess(source,target) is not None for source,target in approved.items()):
        raise ValueError("stale or invalid reviewed commodity description")
    return approved

def item_label_mappings(glossary):
    from formats import catalog
    approved=load(ROOT/"overrides/v155_item_labels_batch85.json")
    if set(approved)!={"RecModeDescr","AdditionDescr"}:
        raise ValueError("invalid reviewed item label fields")
    if any(glossary.get(source)!=target or not ini.valid(source,target) or catalog.assess(source,target) is not None for values in approved.values() for source,target in values.items()):
        raise ValueError("stale or invalid reviewed item label mapping")
    return approved

def commodity_name_mappings(glossary):
    from formats import catalog
    approved=load(ROOT/"overrides/v155_commodity_names_batch86.json")
    if any(glossary.get(source)!=target or not ini.valid(source,target) or catalog.assess(source,target) is not None for source,target in approved.items()):
        raise ValueError("stale or invalid reviewed commodity name")
    return approved

def ranked_core_mappings(glossary):
    from formats import catalog
    approved=load(ROOT/"overrides/v155_ranked_core_text_batch87.json")
    if set(approved)!={"mission","core"}:
        raise ValueError("invalid ranked/core mapping fields")
    if any(glossary.get(source)!=target or not ini.valid(source,target) or catalog.assess(source,target) is not None for values in approved.values() for source,target in values.items()):
        raise ValueError("stale or invalid reviewed ranked/core mapping")
    return approved

def pet_skill_field_mappings(glossary):
    from formats import catalog
    approved=load(ROOT/"overrides/v155_pet_skills_batch88.json")
    if any(glossary.get(source)!=target or not ini.valid(source,target) or catalog.assess(source,target) is not None for source,target in approved.items()):
        raise ValueError("stale or invalid reviewed pet skill description")
    return approved

def favor_reward_mappings(glossary):
    from formats import catalog
    approved=load(ROOT/"overrides/v155_favor_rewards_batch90.json")
    if any(glossary.get(source)!=target or not ini.valid(source,target) or catalog.assess(source,target) is not None for source,target in approved.items()):
        raise ValueError("stale or invalid reviewed favor reward description")
    return approved

def hero_skill_mappings(glossary):
    from formats import catalog
    approved=load(ROOT/"overrides/v155_hero_skills_batch91.json")
    if any(glossary.get(source)!=target or not ini.valid(source,target) or catalog.assess(source,target) is not None for source,target in approved.items()):
        raise ValueError("stale or invalid reviewed hero skill description")
    return approved

def more_commodity_mappings(glossary):
    from formats import catalog
    approved=load(ROOT/"overrides/v155_commodity_more_descriptions_batch94.json")
    if any(glossary.get(source)!=target or not ini.valid(source,target) or catalog.assess(source,target) is not None for source,target in approved.items()):
        raise ValueError("stale or invalid reviewed commodity description")
    return approved

def guard_skill_mappings(glossary):
    from formats import catalog
    approved=load(ROOT/"overrides/v155_guard_skills_batch96.json")
    if set(approved)!={"exclusive","skill"}:
        raise ValueError("invalid reviewed guard skill fields")
    if any(glossary.get(source)!=target or not ini.valid(source,target) or catalog.assess(source,target) is not None for values in approved.values() for source,target in values.items()):
        raise ValueError("stale or invalid reviewed guard skill description")
    return approved

def more_core_mappings(glossary):
    from formats import catalog
    approved=load(ROOT/"glossary/v155-core-reviewed-batch97.json")
    if any(glossary.get(source)!=target or not ini.valid(source,target) or catalog.assess(source,target) is not None for source,target in approved.items()):
        raise ValueError("stale or invalid reviewed core stat description")
    return approved

def more_store_mappings(glossary):
    from formats import catalog
    approved=load(ROOT/"glossary/v155-season-reviewed-batch98.json")
    if any(glossary.get(source)!=target or not ini.valid(source,target) or catalog.assess(source,target) is not None for source,target in approved.items()):
        raise ValueError("stale or invalid reviewed season-store description")
    return approved

def extra_store_mappings(glossary):
    from formats import catalog
    approved=load(ROOT/"glossary/v155-season-reviewed-batch99.json")
    if any(glossary.get(source)!=target or not ini.valid(source,target) or catalog.assess(source,target) is not None for source,target in approved.items()):
        raise ValueError("stale or invalid reviewed season-store description")
    return approved

def latest_store_mappings(glossary):
    from formats import catalog
    approved=load(ROOT/"glossary/v155-season-reviewed-batch100.json")
    if any(glossary.get(source)!=target or not ini.valid(source,target) or catalog.assess(source,target) is not None for source,target in approved.items()):
        raise ValueError("stale or invalid reviewed season-store description")
    return approved

def next_store_mappings(glossary):
    from formats import catalog
    approved=load(ROOT/"glossary/v155-season-reviewed-batch101.json")
    if any(glossary.get(source)!=target or not ini.valid(source,target) or catalog.assess(source,target) is not None for source,target in approved.items()):
        raise ValueError("stale or invalid reviewed season-store description")
    return approved

def more_commodity_name_mappings(glossary):
    from formats import catalog
    approved=load(ROOT/"overrides/v155_commodity_more_names_batch105.json")
    if any(glossary.get(source)!=target or not ini.valid(source,target) or catalog.assess(source,target) is not None for source,target in approved.items()):
        raise ValueError("stale or invalid reviewed commodity name")
    return approved

def extra_commodity_description_mappings(glossary):
    from formats import catalog
    approved=load(ROOT/"overrides/v155_commodity_extra_descriptions_batch106.json")
    if any(glossary.get(source)!=target or not ini.valid(source,target) or catalog.assess(source,target) is not None for source,target in approved.items()):
        raise ValueError("stale or invalid reviewed commodity description")
    return approved

def extra_commodity_name_mappings(glossary):
    from formats import catalog
    approved=load(ROOT/"overrides/v155_commodity_extra_names_batch107.json")
    if any(glossary.get(source)!=target or not ini.valid(source,target) or catalog.assess(source,target) is not None for source,target in approved.items()):
        raise ValueError("stale or invalid reviewed commodity name")
    return approved

def latest_commodity_name_mappings(glossary):
    from formats import catalog
    approved=load(ROOT/"overrides/v155_commodity_latest_names_batch108.json")
    if any(glossary.get(source)!=target or not ini.valid(source,target) or catalog.assess(source,target) is not None for source,target in approved.items()):
        raise ValueError("stale or invalid reviewed commodity name")
    return approved

def context_commodity_name_mappings(glossary):
    from formats import catalog
    records=load(ROOT/"overrides/v155_commodity_context_names_batch109.json")
    approved={}
    for source,record in records.items():
        if not isinstance(record,dict) or set(record)!={"expected_glossary","target"}:
            raise ValueError("invalid contextual commodity name record")
        target=record["target"]
        if glossary.get(source)!=record["expected_glossary"] or not ini.valid(source,target) or catalog.assess(source,target) is not None:
            raise ValueError("stale or invalid contextual commodity name")
        approved[source]=target
    return approved

def reviewed_commodity_description_mappings(glossary):
    from formats import catalog
    approved=load(ROOT/"overrides/v155_commodity_reviewed_descriptions_batch110.json")
    if any(glossary.get(source)!=target or not ini.valid(source,target) or catalog.assess(source,target) is not None for source,target in approved.items()):
        raise ValueError("stale or invalid reviewed commodity description")
    return approved

def next_commodity_description_mappings(glossary):
    from formats import catalog
    approved=load(ROOT/"overrides/v155_commodity_more_reviewed_descriptions_batch111.json")
    if any(glossary.get(source)!=target or not ini.valid(source,target) or catalog.assess(source,target) is not None for source,target in approved.items()):
        raise ValueError("stale or invalid reviewed commodity description")
    return approved

def legacy_commodity_description_mappings(glossary):
    from formats import catalog
    approved=load(ROOT/"overrides/v155_commodity_legacy_descriptions_batch112.json")
    if any(glossary.get(source)!=target or not ini.valid(source,target) or catalog.assess(source,target) is not None for source,target in approved.items()):
        raise ValueError("stale or invalid reviewed commodity description")
    return approved

def further_commodity_description_mappings(glossary):
    from formats import catalog
    approved=load(ROOT/"overrides/v155_commodity_reviewed_descriptions_batch113.json")
    if any(glossary.get(source)!=target or not ini.valid(source,target) or catalog.assess(source,target) is not None for source,target in approved.items()):
        raise ValueError("stale or invalid reviewed commodity description")
    return approved

def checked_commodity_description_mappings(glossary):
    from formats import catalog
    approved=load(ROOT/"overrides/v155_commodity_checked_descriptions_batch114.json")
    if any(glossary.get(source)!=target or not ini.valid(source,target) or catalog.assess(source,target) is not None for source,target in approved.items()):
        raise ValueError("stale or invalid reviewed commodity description")
    return approved

def extra_review_commodity_description_mappings(glossary):
    from formats import catalog
    approved=load(ROOT/"overrides/v155_commodity_checked_descriptions_batch115.json")
    if any(glossary.get(source)!=target or not ini.valid(source,target) or catalog.assess(source,target) is not None for source,target in approved.items()):
        raise ValueError("stale or invalid reviewed commodity description")
    return approved

def final_review_commodity_description_mappings(glossary):
    from formats import catalog
    approved=load(ROOT/"overrides/v155_commodity_final_descriptions_batch116.json")
    if any(glossary.get(source)!=target or not ini.valid(source,target) or catalog.assess(source,target) is not None for source,target in approved.items()):
        raise ValueError("stale or invalid reviewed commodity description")
    return approved

def context_review_commodity_description_mappings(glossary):
    from formats import catalog
    records=load(ROOT/"overrides/v155_commodity_context_descriptions_batch117.json")
    approved={}
    for source,record in records.items():
        if not isinstance(record,dict) or set(record)!={"expected_glossary","target"}:
            raise ValueError("invalid contextual commodity description record")
        target=record["target"]
        if glossary.get(source)!=record["expected_glossary"] or not ini.valid(source,target) or catalog.assess(source,target) is not None:
            raise ValueError("stale or invalid contextual commodity description")
        approved[source]=target
    return approved

def consistent_review_commodity_description_mappings(glossary):
    from formats import catalog
    records=load(ROOT/"overrides/v155_commodity_consistent_descriptions_batch118.json")
    approved={}
    for source,record in records.items():
        if not isinstance(record,dict) or set(record)!={"expected_glossary","target"}:
            raise ValueError("invalid contextual commodity description record")
        target=record["target"]
        if glossary.get(source)!=record["expected_glossary"] or not ini.valid(source,target) or catalog.assess(source,target) is not None:
            raise ValueError("stale or invalid contextual commodity description")
        approved[source]=target
    return approved

def refined_review_commodity_description_mappings(glossary):
    from formats import catalog
    records=load(ROOT/"overrides/v155_commodity_refined_descriptions_batch119.json")
    approved={}
    for source,record in records.items():
        if not isinstance(record,dict) or set(record)!={"expected_glossary","target"}:
            raise ValueError("invalid contextual commodity description record")
        target=record["target"]
        if glossary.get(source)!=record["expected_glossary"] or not ini.valid(source,target) or catalog.assess(source,target) is not None:
            raise ValueError("stale or invalid contextual commodity description")
        approved[source]=target
    return approved

def format_review_commodity_description_mappings(glossary):
    from formats import catalog
    records=load(ROOT/"overrides/v155_commodity_format_descriptions_batch120.json")
    approved={}
    for source,record in records.items():
        if not isinstance(record,dict) or set(record)!={"expected_glossary","target"}:
            raise ValueError("invalid contextual commodity description record")
        target=record["target"]
        if glossary.get(source)!=record["expected_glossary"] or not ini.valid(source,target) or catalog.assess(source,target) is not None:
            raise ValueError("stale or invalid contextual commodity description")
        approved[source]=target
    return approved

def restored_review_commodity_description_mappings(glossary):
    from formats import catalog
    records=load(ROOT/"overrides/v155_commodity_restored_descriptions_batch121.json")
    approved={}
    for source,record in records.items():
        if not isinstance(record,dict) or set(record)!={"expected_glossary","target"}:
            raise ValueError("invalid contextual commodity description record")
        target=record["target"]
        if glossary.get(source)!=record["expected_glossary"] or not ini.valid(source,target) or catalog.assess(source,target) is not None:
            raise ValueError("stale or invalid contextual commodity description")
        approved[source]=target
    return approved

def complete_review_commodity_description_mappings(glossary):
    from formats import catalog
    records=load(ROOT/"overrides/v155_commodity_complete_descriptions_batch122.json")
    approved={}
    for source,record in records.items():
        if not isinstance(record,dict) or set(record)!={"expected_glossary","target"}:
            raise ValueError("invalid contextual commodity description record")
        target=record["target"]
        if glossary.get(source)!=record["expected_glossary"] or not ini.valid(source,target) or catalog.assess(source,target) is not None:
            raise ValueError("stale or invalid contextual commodity description")
        approved[source]=target
    return approved

def extra_skin_mappings(glossary,final=False):
    from formats import catalog
    result=[]
    for path in ("overrides/v155_skin_reviewed_names_batch124.json", "overrides/v155_skin_reviewed_descriptions_batch124.json"):
        approved={}
        for source,record in load(ROOT/path).items():
            if not isinstance(record,dict) or set(record)!={"expected_glossary","target"}:
                raise ValueError("invalid weapon-skin mapping")
            target=record["target"]
            if glossary.get(source)!=record["expected_glossary"] or not ini.valid(source,target) or catalog.assess(source,target) is not None:
                raise ValueError("stale or invalid weapon-skin mapping")
            approved[source]=target
        result.append(approved)
    if final:
        for source,record in load(ROOT/"overrides/v155_skin_final_descriptions_batch125.json").items():
            if not isinstance(record,dict) or set(record)!={"expected_glossary","target"}:
                raise ValueError("invalid final weapon-skin mapping")
            target=record["target"]
            if glossary.get(source)!=record["expected_glossary"] or not ini.valid(source,target) or catalog.assess(source,target) is not None:
                raise ValueError("stale or invalid final weapon-skin mapping")
            if source in result[1] and result[1][source]!=target:
                raise ValueError("conflicting weapon-skin description")
            result[1][source]=target
    return tuple(result)

def commodity_acquisition_mappings(glossary,additional=False,further=False,final=False):
    from formats import catalog
    approved={}
    paths=["overrides/v155_commodity_acquisition_batch126.json"]
    if additional: paths.append("overrides/v155_commodity_acquisition_batch127.json")
    if further: paths.append("overrides/v155_commodity_acquisition_batch128.json")
    if final: paths.append("overrides/v155_commodity_acquisition_batch129.json")
    records={}
    for path in paths:
        for source,record in load(ROOT/path).items():
            if source in records: raise ValueError("duplicate commodity acquisition mapping")
            records[source]=record
    for source,record in records.items():
        if not isinstance(record,dict) or set(record)!={"expected_glossary","target"}:
            raise ValueError("invalid commodity acquisition mapping")
        target=record["target"]
        if glossary.get(source)!=record["expected_glossary"] or not ini.valid(source,target) or catalog.assess(source,target) is not None:
            raise ValueError("stale or invalid commodity acquisition mapping")
        approved[source]=target
    return approved

def season_entry_mappings(additional=False):
    from formats import catalog
    approved=load(ROOT/"overrides/v155_season_entry_descriptions_batch130.json")
    if additional:
        extra=load(ROOT/"overrides/v155_season_entry_descriptions_batch131.json")
        if set(approved).intersection(extra): raise ValueError("duplicate season-entry description")
        approved.update(extra)
    if any(not ini.valid(source,target) or catalog.assess(source,target) is not None for source,target in approved.items()):
        raise ValueError("invalid season-entry description")
    return approved

def collection_hint_mappings(glossary):
    from formats import catalog
    approved=load(ROOT/"overrides/v155_collection_hints_batch132.json")
    if any(glossary.get(source)!=target or not ini.valid(source,target) or catalog.assess(source,target) is not None for source,target in approved.items()):
        raise ValueError("stale or invalid collection hint")
    return approved

def fragment_hint_mappings():
    from formats import catalog
    approved=load(ROOT/"overrides/v155_fragment_hints_batch133.json")
    if any(not ini.valid(source,target) or catalog.assess(source,target) is not None for source,target in approved.items()):
        raise ValueError("invalid fragment hint")
    return approved

def mecha_chip_mappings(additional=False, latest=False):
    from formats import catalog
    approved=load(ROOT/"overrides/v155_mecha_chip_descriptions_batch134.json")
    if additional:
        extra=load(ROOT/"overrides/v155_mecha_chip_descriptions_batch135.json")
        if set(approved).intersection(extra): raise ValueError("duplicate armor-chip description")
        approved.update(extra)
    if latest:
        revised=load(ROOT/"overrides/v155_mecha_chip_descriptions_batch501_reconciled.json")
        if not revised.keys() <= approved.keys(): raise ValueError("unknown armor-chip correction")
        approved.update(revised)
    if any(not ini.valid(source,target) or catalog.assess(source,target) is not None for source,target in approved.items()):
        raise ValueError("invalid armor-chip description")
    return approved

def mecha_chip_stats_mappings(additional=False):
    from formats import catalog
    approved=load(ROOT/"overrides/v155_mecha_chip_stats_batch136.json")
    if additional:
        extra=load(ROOT/"overrides/v155_mecha_chip_stats_batch137.json")
        if set(approved).intersection(extra): raise ValueError("duplicate armor-chip stat string")
        approved.update(extra)
    if any(not ini.valid(source,target) or catalog.assess(source,target) is not None for source,target in approved.items()):
        raise ValueError("invalid armor-chip stat string")
    return approved

def season_book_mappings():
    from formats import catalog
    approved=load(ROOT/"overrides/v155_season_book_descriptions_batch139.json")
    if any(not ini.valid(source,target) or catalog.assess(source,target) is not None for source,target in approved.items()):
        raise ValueError("invalid season-book description")
    return approved

def season_book_name_mappings():
    from formats import catalog
    approved=load(ROOT/"overrides/v155_season_book_names_batch140.json")
    if any(not ini.valid(source,target) or catalog.assess(source,target) is not None for source,target in approved.items()):
        raise ValueError("invalid season-book name")
    return approved

def mecha_word_labels_mappings():
    from formats import catalog
    approved=load(ROOT/"overrides/v155_mecha_word_labels_batch141.json")
    if any(not ini.valid(source,target) or catalog.assess(source,target) is not None for source,target in approved.items()):
        raise ValueError("invalid armor-chip word label")
    return approved

def mecha_word_descriptions_mappings():
    from formats import catalog
    approved=load(ROOT/"overrides/v155_mecha_word_descriptions_batch142.json")
    if any(not ini.valid(source,target) or catalog.assess(source,target) is not None for source,target in approved.items()):
        raise ValueError("invalid armor-chip word description")
    return approved

def tactics_description_mappings():
    from formats import catalog
    approved=load(ROOT/"overrides/v155_tactics_descriptions_batch143.json")
    if any(not ini.valid(source,target) or catalog.assess(source,target) is not None for source,target in approved.items()):
        raise ValueError("invalid tactical-card description")
    return approved

def tactics_name_mappings():
    from formats import catalog
    approved=load(ROOT/"overrides/v155_tactics_names_batch144.json")
    if any(not ini.valid(source,target) or catalog.assess(source,target) is not None for source,target in approved.items()):
        raise ValueError("invalid tactical-card name")
    return approved

def shop_suit_mappings(glossary,additional=False):
    from formats import catalog
    approved={}
    paths=["overrides/v155_shop_suit_descriptions_batch145.json"]
    if additional: paths.append("overrides/v155_shop_suit_descriptions_batch146.json")
    records={}
    for path in paths:
        for source,record in load(ROOT/path).items():
            if source in records: raise ValueError("duplicate shop-suit description")
            records[source]=record
    for source,record in records.items():
        if not isinstance(record,dict) or set(record)!={"expected_glossary","target"}:
            raise ValueError("invalid shop-suit mapping")
        target=record["target"]
        if glossary.get(source)!=record["expected_glossary"] or not ini.valid(source,target) or catalog.assess(source,target) is not None:
            raise ValueError("stale or invalid shop-suit description")
        approved[source]=target
    return approved

def endless_grow_mappings():
    from formats import catalog
    result=[]
    for path in ("overrides/v155_endless_grow_names_batch147.json","overrides/v155_endless_grow_descriptions_batch147.json"):
        approved=load(ROOT/path)
        if any(not ini.valid(source,target) or catalog.assess(source,target) is not None for source,target in approved.items()):
            raise ValueError("invalid Endless upgrade text")
        result.append(approved)
    return tuple(result)

def weapon_damage_mappings():
    from formats import catalog
    approved=load(ROOT/"overrides/v155_weapon_damage_descriptions_batch148.json")
    if any(not ini.valid(source,target) or catalog.assess(source,target) is not None for source,target in approved.items()):
        raise ValueError("invalid weapon damage description")
    return approved

def legend_source_mappings():
    from formats import catalog
    approved=load(ROOT/"overrides/v155_legend_sources_batch149.json")
    if any(not ini.valid(source,target) or catalog.assess(source,target) is not None for source,target in approved.items()):
        raise ValueError("invalid legendary-weapon source")
    return approved

def legend_extra_name_mappings(glossary):
    from formats import catalog
    approved={}
    for source,record in load(ROOT/"overrides/v155_legend_names_batch150.json").items():
        if not isinstance(record,dict) or set(record)!={"expected_glossary","target"}:
            raise ValueError("invalid legendary-weapon name record")
        target=record["target"]
        if glossary.get(source)!=record["expected_glossary"] or not ini.valid(source,target) or catalog.assess(source,target) is not None:
            raise ValueError("stale or invalid legendary-weapon name")
        approved[source]=target
    return approved

def legend_suit_mappings(additional=False,further=False,latest=False,final=False):
    from formats import catalog
    approved=load(ROOT/"overrides/v155_legend_suit_attributes_batch151.json")
    if additional:
        extra=load(ROOT/"overrides/v155_legend_suit_attributes_batch152.json")
        if set(approved).intersection(extra): raise ValueError("duplicate legendary-suit attribute")
        approved.update(extra)
    if further:
        extra=load(ROOT/"overrides/v155_legend_suit_attributes_batch153.json")
        if set(approved).intersection(extra): raise ValueError("duplicate legendary-suit attribute")
        approved.update(extra)
    if latest:
        extra=load(ROOT/"overrides/v155_legend_suit_attributes_batch154.json")
        if set(approved).intersection(extra): raise ValueError("duplicate legendary-suit attribute")
        approved.update(extra)
    if final:
        extra=load(ROOT/"overrides/v155_legend_suit_attributes_batch155.json")
        if set(approved).intersection(extra): raise ValueError("duplicate legendary-suit attribute")
        approved.update(extra)
    if any(not ini.valid(source,target) or catalog.assess(source,target) is not None for source,target in approved.items()):
        raise ValueError("invalid legendary-suit attribute")
    return approved

def legend_suit_name_mappings():
    from formats import catalog
    approved=load(ROOT/"overrides/v155_legend_suit_names_batch156.json")
    if any(not ini.valid(source,target) or catalog.assess(source,target) is not None for source,target in approved.items()):
        raise ValueError("invalid legendary-suit name")
    return approved

def talent_name_mappings(glossary):
    from formats import catalog
    approved={}
    for source,record in load(ROOT/"overrides/v155_talent_names_batch157.json").items():
        if not isinstance(record,dict) or set(record)!={"expected_glossary","target"}:
            raise ValueError("invalid talent name record")
        target=record["target"]
        if glossary.get(source)!=record["expected_glossary"] or not ini.valid(source,target) or catalog.assess(source,target) is not None:
            raise ValueError("stale or invalid talent name")
        approved[source]=target
    return approved

def pet_skill_name_mappings(glossary):
    from formats import catalog
    approved=load(ROOT/"overrides/v155_pet_skill_names_batch158.json")
    if any(glossary.get(source)!=target or not ini.valid(source,target) or catalog.assess(source,target) is not None for source,target in approved.items()):
        raise ValueError("stale or invalid pet skill name")
    return approved

def favor_level_mappings():
    from formats import catalog
    result=[]
    for path in ("overrides/v155_favor_stages_batch159.json","overrides/v155_favor_reward_names_batch159.json"):
        approved=load(ROOT/path)
        if any(not ini.valid(source,target) or catalog.assess(source,target) is not None for source,target in approved.items()):
            raise ValueError("invalid affection level text")
        result.append(approved)
    return tuple(result)

def favor_reward_description_mappings():
    from formats import catalog
    approved=load(ROOT/"overrides/v155_favor_reward_descriptions_batch160.json")
    if any(not ini.valid(source,target) or catalog.assess(source,target) is not None for source,target in approved.items()):
        raise ValueError("invalid affection reward description")
    return approved

def season_store_name_mappings():
    from formats import catalog
    approved=load(ROOT/"overrides/v155_season_store_names_batch161.json")
    if any(not ini.valid(source,target) or catalog.assess(source,target) is not None for source,target in approved.items()):
        raise ValueError("invalid season-store name")
    return approved

def context_term_mappings():
    from formats import catalog
    approved=load(ROOT/"overrides/v155_context_terms_batch162.json")
    if any(ini.HAN.search(source) or not ini.valid(source,target) or catalog.assess(source,target) is not None for source,target in approved.items()):
        raise ValueError("invalid context terminology correction")
    return approved

def final_skill_description_mappings():
    from formats import catalog
    result=[]
    for path in ("overrides/v155_talent_descriptions_batch163.json","overrides/v155_pet_skill_descriptions_batch163.json"):
        approved=load(ROOT/path)
        if any(not ini.valid(source,target) or catalog.assess(source,target) is not None for source,target in approved.items()):
            raise ValueError("invalid skill description")
        result.append(approved)
    return tuple(result)

def abyss_element_mappings():
    from formats import catalog
    result=[]
    for path in ("overrides/v155_elemental_names_batch164.json","overrides/v155_elemental_effects_batch164.json"):
        approved=load(ROOT/path)
        if any(not ini.valid(source,target) or catalog.assess(source,target) is not None for source,target in approved.items()):
            raise ValueError("invalid Abyss elemental label")
        result.append(approved)
    return tuple(result)

def epic_collection_mappings(additional=False):
    from formats import catalog
    approved=load(ROOT/"overrides/v155_epic_collection_descriptions_batch165.json")
    if additional:
        extra=load(ROOT/"overrides/v155_epic_collection_descriptions_batch166.json")
        if set(approved).intersection(extra): raise ValueError("duplicate epic-collection description")
        approved.update(extra)
    if any(not ini.valid(source,target) or catalog.assess(source,target) is not None for source,target in approved.items()):
        raise ValueError("invalid epic-collection description")
    return approved

def epic_collection_header_mappings():
    from formats import catalog
    result=[]
    for path in ("overrides/v155_epic_collection_names_batch167.json","overrides/v155_epic_collection_summaries_batch167.json"):
        approved=load(ROOT/path)
        if any(not ini.valid(source,target) or catalog.assess(source,target) is not None for source,target in approved.items()):
            raise ValueError("invalid epic-collection header")
        result.append(approved)
    return tuple(result)

def cosmetic_label_mappings():
    from formats import catalog
    result=[]
    for path in ("overrides/v155_shop_suit_names_batch168.json","overrides/v155_dye_suits_batch168.json","overrides/v155_dye_parts_batch168.json"):
        approved=load(ROOT/path)
        if any(not ini.valid(source,target) or catalog.assess(source,target) is not None for source,target in approved.items()):
            raise ValueError("invalid cosmetic label")
        result.append(approved)
    return tuple(result)

def boss_chest_mappings(more=False,further=False,final=False):
    from formats import catalog
    result=[]
    for path in ("overrides/v155_chest_names_batch169.json","overrides/v155_boss_names_batch169.json"):
        approved=load(ROOT/path)
        if any(not ini.valid(source,target) or catalog.assess(source,target) is not None for source,target in approved.items()):
            raise ValueError("invalid boss or chest name")
        result.append(approved)
    if more:
        for i,kind in enumerate(("chest","boss")):
            extra=load(ROOT/f"overrides/v155_{kind}_names_batch170.json")
            if any(not ini.valid(source,target) or catalog.assess(source,target) is not None for source,target in extra.items()):
                raise ValueError("invalid additional boss or chest name")
            if set(result[i]) & set(extra): raise ValueError("duplicate boss or chest name")
            result[i].update(extra)
    if further:
        for i,kind in enumerate(("chest","boss")):
            extra=load(ROOT/f"overrides/v155_{kind}_names_batch171.json")
            if any(not ini.valid(source,target) or catalog.assess(source,target) is not None for source,target in extra.items()):
                raise ValueError("invalid further boss or chest name")
            if set(result[i]) & set(extra): raise ValueError("duplicate boss or chest name")
            result[i].update(extra)
    if final:
        for i,kind in enumerate(("chest","boss")):
            extra=load(ROOT/f"overrides/v155_{kind}_names_batch172.json")
            if any(not ini.valid(source,target) or catalog.assess(source,target) is not None for source,target in extra.items()):
                raise ValueError("invalid remaining boss or chest name")
            if set(result[i]) & set(extra): raise ValueError("duplicate boss or chest name")
            result[i].update(extra)
    return tuple(result)

def key_binding_mappings():
    from formats import catalog
    approved=load(ROOT/"overrides/v155_key_binding_descriptions_batch173.json")
    if any(not ini.valid(source,target) or catalog.assess(source,target) is not None for source,target in approved.items()):
        raise ValueError("invalid key binding description")
    return approved

def skill_name_mappings():
    from formats import catalog
    approved=load(ROOT/"overrides/v155_skill_names_batch174.json")
    if any(not ini.valid(source,target) or catalog.assess(source,target) is not None for source,target in approved.items()):
        raise ValueError("invalid skill name")
    return approved

def storage_mappings(more=False):
    from formats import catalog
    result=[]
    for path in ("overrides/v155_storage_names_batch175.json","overrides/v155_storage_descriptions_batch175.json"):
        approved=load(ROOT/path)
        if any(not ini.valid(source,target) or catalog.assess(source,target) is not None for source,target in approved.items()):
            raise ValueError("invalid storage display")
        result.append(approved)
    if more:
        extra=load(ROOT/"overrides/v155_storage_descriptions_batch176.json")
        if any(not ini.valid(source,target) or catalog.assess(source,target) is not None for source,target in extra.items()):
            raise ValueError("invalid additional storage description")
        if set(result[1]) & set(extra): raise ValueError("duplicate storage description")
        result[1].update(extra)
    return tuple(result)

def rank_name_mappings():
    from formats import catalog
    approved=load(ROOT/"overrides/v155_rank_names_batch177.json")
    if any(not ini.valid(source,target) or catalog.assess(source,target) is not None for source,target in approved.items()):
        raise ValueError("invalid rank name")
    return approved

def upgrade_dialog_mappings():
    from formats import catalog
    result=[]
    for path in ("overrides/v155_upgrade_names_batch178.json","overrides/v155_upgrade_descriptions_batch178.json"):
        approved=load(ROOT/path)
        if any(not ini.valid(source,target) or catalog.assess(source,target) is not None for source,target in approved.items()): raise ValueError("invalid upgrade dialog text")
        result.append(approved)
    return tuple(result)

def suit_item_name_mappings(more=False):
    from formats import catalog
    approved=load(ROOT/"overrides/v155_suit_item_names_batch179.json")
    if more:
        extra=load(ROOT/"overrides/v155_suit_item_names_batch180.json")
        if set(approved) & set(extra): raise ValueError("duplicate suit item ID")
        approved.update(extra)
    for item_id,row in approved.items():
        if not item_id.isdecimal() or set(row)!={"source","target"} or not ini.valid(row["source"],row["target"]) or catalog.assess(row["source"],row["target"]) is not None:
            raise ValueError("invalid suit item name")
    return approved

def upgrade_item_name_mappings():
    from formats import catalog
    approved=load(ROOT/"overrides/v155_upgrade_item_names_batch181.json")
    for item_id,row in approved.items():
        if not item_id.isdecimal() or set(row)!={"source","target"} or not ini.valid(row["source"],row["target"]) or catalog.assess(row["source"],row["target"]) is not None:
            raise ValueError("invalid upgrade item name")
    return approved

def first_win_name_mappings(more=False,further=False):
    from formats import catalog
    approved=load(ROOT/"overrides/v155_first_win_names_batch182.json")
    if more:
        extra=load(ROOT/"overrides/v155_first_win_names_batch183.json")
        if set(approved) & set(extra): raise ValueError("duplicate first-win item ID")
        approved.update(extra)
    if further:
        extra=load(ROOT/"overrides/v155_first_win_names_batch189.json")
        if set(approved) & set(extra): raise ValueError("duplicate first-win item ID")
        approved.update(extra)
    for item_id,row in approved.items():
        if not item_id.isdecimal() or set(row)!={"source","target"} or not ini.valid(row["source"],row["target"]) or catalog.assess(row["source"],row["target"]) is not None:
            raise ValueError("invalid first-win name")
    return approved

def fragment_reward_name_mappings():
    from formats import catalog
    approved=load(ROOT/"overrides/v155_fragment_reward_names_batch184.json")
    for item_id,row in approved.items():
        if not item_id.isdecimal() or set(row)!={"source","target"} or not ini.valid(row["source"],row["target"]) or catalog.assess(row["source"],row["target"]) is not None:
            raise ValueError("invalid fragment reward name")
    return approved

def upgrade_path_mappings(more=False):
    from formats import catalog
    approved=load(ROOT/"overrides/v155_upgrade_paths_batch185.json")
    if more:
        extra=load(ROOT/"overrides/v155_upgrade_paths_batch186.json")
        if set(approved) & set(extra): raise ValueError("duplicate upgrade acquisition message")
        approved.update(extra)
    if any(not ini.valid(source,target) or catalog.assess(source,target) is not None for source,target in approved.items()): raise ValueError("invalid upgrade acquisition message")
    return approved

def first_win_label_mappings(more=False):
    from formats import catalog
    result=[]
    for path in ("overrides/v155_first_win_modes_batch187.json","overrides/v155_first_win_maps_batch187.json"):
        approved=load(ROOT/path)
        if any(not ini.valid(source,target) or catalog.assess(source,target) is not None for source,target in approved.items()): raise ValueError("invalid first-win label")
        result.append(approved)
    if more:
        extra=load(ROOT/"overrides/v155_first_win_maps_batch188.json")
        if any(not ini.valid(source,target) or catalog.assess(source,target) is not None for source,target in extra.items()): raise ValueError("invalid additional first-win map")
        if set(result[1]) & set(extra): raise ValueError("duplicate first-win map")
        result[1].update(extra)
    return tuple(result)

def battle_pass_task_mappings():
    from formats import catalog
    approved=load(ROOT/"overrides/v155_battle_pass_tasks_batch190.json")
    if any(not ini.valid(source,target) or catalog.assess(source,target) is not None or source.count("value1")!=target.count("value1") for source,target in approved.items()): raise ValueError("invalid battle-pass task")
    return approved

def season_talent_mappings(more=False):
    from formats import catalog
    result=[]
    for path in ("overrides/v155_season_talent_names_batch191.json","overrides/v155_season_talent_descriptions_batch191.json"):
        approved=load(ROOT/path)
        if any(not ini.valid(source,target) or catalog.assess(source,target) is not None for source,target in approved.items()): raise ValueError("invalid season talent")
        result.append(approved)
    if more:
        for i,kind in enumerate(("names","descriptions")):
            extra=load(ROOT/f"overrides/v155_season_talent_{kind}_batch192.json")
            if any(not ini.valid(source,target) or catalog.assess(source,target) is not None for source,target in extra.items()): raise ValueError("invalid additional season talent")
            if set(result[i]) & set(extra): raise ValueError("duplicate season talent")
            result[i].update(extra)
    return tuple(result)

def weapon_card_mappings():
    from formats import catalog,structured_weapon_cards
    result=[]
    for path in ("overrides/v155_weapon_card_names_batch193.json","overrides/v155_weapon_card_descriptions_batch193.json"):
        approved=load(ROOT/path)
        if any(not ini.valid(source,target) or catalog.assess(source,target) is not None or structured_weapon_cards.MARKUP.findall(source)!=structured_weapon_cards.MARKUP.findall(target) for source,target in approved.items()): raise ValueError("invalid weapon card text")
        result.append(approved)
    return tuple(result)

def weapon_label_mappings():
    from formats import catalog
    result=[]
    for path in ("overrides/v155_weapon_labels_inherit_batch194.json","overrides/v155_weapon_labels_endless_batch194.json"):
        approved=load(ROOT/path)
        if any(not ini.valid(source,target) or catalog.assess(source,target) is not None for source,target in approved.items()): raise ValueError("invalid weapon label")
        result.append(approved)
    return tuple(result)

def emote_mappings():
    from formats import catalog
    result=[]
    for path in ("overrides/v155_emote_groups_batch195.json","overrides/v155_emote_names_batch195.json"):
        approved=load(ROOT/path)
        if any(not ini.valid(source,target) or catalog.assess(source,target) is not None for source,target in approved.items()): raise ValueError("invalid emote label")
        result.append(approved)
    return tuple(result)

def abyss_boss_name_mappings():
    from formats import catalog
    approved=load(ROOT/"overrides/v155_abyss_boss_names_batch196.json")
    if any(not ini.valid(source,target) or catalog.assess(source,target) is not None for source,target in approved.items()): raise ValueError("invalid Abyss boss name")
    return approved

def help_label_mappings():
    from formats import catalog
    approved=load(ROOT/"overrides/v155_help_labels_batch197.json")
    if any(not ini.valid(source,target) or catalog.assess(source,target) is not None for source,target in approved.items()): raise ValueError("invalid help label")
    return approved

def heaven_reward_mappings():
    from formats import catalog
    approved=load(ROOT/"overrides/v155_heaven_rewards_batch198.json")
    if any(not ini.valid(source,target) or catalog.assess(source,target) is not None for source,target in approved.items()): raise ValueError("invalid Heaven Gate reward")
    return approved

def shop_category_mappings():
    from formats import catalog
    approved=load(ROOT/"overrides/v155_shop_categories_batch199.json")
    if any(not ini.valid(source,target) or catalog.assess(source,target) is not None for source,target in approved.items()): raise ValueError("invalid shop category")
    return approved

def weapon_handbook_mappings():
    from formats import catalog
    approved=load(ROOT/"overrides/v155_weapon_handbook_batch200.json")
    if set(approved)!={"HandbookName","HandbookInfo","AttrDesc"} or any(not ini.valid(source,target) or catalog.assess(source,target) is not None for mapping in approved.values() for source,target in mapping.items()): raise ValueError("invalid handbook label")
    return approved

_RAW_INI_LINES=None
def raw_ini_lines():
    """overrides/raw-ini-lines.json, loaded once (empty when absent)."""
    global _RAW_INI_LINES
    if _RAW_INI_LINES is None:
        p=ROOT/"overrides"/"raw-ini-lines.json"
        _RAW_INI_LINES=load(p) if p.is_file() else {}
    return _RAW_INI_LINES
def staged_translation(rel,text,glossary,bindings,mission_mappings=None,rank_mappings=None,skill_mappings=None,include_pet=False,talent_mappings=None,trap_mappings=None,trap_names=None,season_mappings=None,item_mappings=None,reward_mappings=None,rouge_mappings=None,card_mappings=None,store_mappings=None,commodity_mappings=None,label_mappings=None,commodity_names=None,ranked_core=None,pet_skill_fields=None,favor_mappings=None,hero_skill_map=None,more_commodity=None,guard_skills=None,more_core=None,more_store=None,extra_store=None,latest_store=None,next_store=None,more_commodity_names=None,extra_commodity_descriptions=None,extra_commodity_names=None,latest_commodity_names=None,context_commodity_names=None,reviewed_commodity_descriptions=None,next_commodity_descriptions=None,legacy_commodity_descriptions=None,further_commodity_descriptions=None,checked_commodity_descriptions=None,extra_review_commodity_descriptions=None,final_review_commodity_descriptions=None,context_review_commodity_descriptions=None,consistent_review_commodity_descriptions=None,refined_review_commodity_descriptions=None,format_review_commodity_descriptions=None,restored_review_commodity_descriptions=None,complete_review_commodity_descriptions=None,weapon_skin_fields=False,skin_extra_mappings=None,commodity_acquisition=None,season_entries=None,collection_hints=None,fragment_hints=None,mecha_chips=None,mecha_chip_stats=None,mecha_chip_names=False,season_book=None,season_book_names=None,mecha_word_labels=None,mecha_word_descriptions=None,tactics_descriptions=None,tactics_names=None,shop_suits=None,endless_grow=None,weapon_damage=None,legend_sources=None,legend_extra_names=None,legend_suits=None,legend_suit_names=None,talent_names=None,pet_skill_names=None,favor_levels=None,favor_reward_descriptions=None,season_store_names=None,context_terms=None,final_skill_descriptions=None,abyss_elements=None,epic_collection=None,epic_collection_headers=None,cosmetic_labels=None,boss_chests=None,key_bindings=None,skill_names=None,storage=None,rank_names=None,upgrade_dialog=None,suit_item_names=None,upgrade_item_names=None,first_win_names=None,fragment_reward_names=None,upgrade_paths=None,first_win_labels=None,battle_pass_tasks=None,season_talents=None,weapon_cards=None,weapon_labels=None,emotes=None,abyss_boss_names=None,help_labels=None,heaven_rewards=None,shop_categories=None,weapon_handbook=None):
    changed,simple=ini.replace(text,lambda r:lookup(rel,r,glossary,bindings))
    structured=0
    if mission_mappings is not None and rel=="Config/DefaultUI.ini":
        from formats import structured_missions
        changed,structured=structured_missions.replace(changed,mission_mappings)
    if rank_mappings is not None and rel=="Config/DefaultUI.ini":
        from formats import structured_ranks
        changed,n=structured_ranks.replace(changed,rank_mappings)
        structured+=n
    if skill_mappings is not None and rel=="Config/DefaultUI.ini":
        from formats import structured_skills
        changed,n=structured_skills.replace(changed,skill_mappings,include_pet=include_pet)
        structured+=n
    if talent_mappings is not None and rel=="Config/DefaultUI.ini":
        from formats import structured_skills
        changed,n=structured_skills.replace_talent(changed,talent_mappings)
        structured+=n
    if trap_mappings is not None and rel=="Config/DefaultUI.ini":
        from formats import structured_skills
        if trap_names is not None: trap_names=research_trap_names(trap_names)
        changed,n=structured_skills.replace_trap(changed,trap_mappings,name_approved=trap_names)
        structured+=n
    if season_mappings is not None and rel=="Config/DefaultUI.ini":
        from formats import structured_skills
        changed,n=structured_skills.replace_season_task(changed,season_mappings)
        structured+=n
    if item_mappings is not None and rel=="Config/DefaultItemLibrary.ini":
        from formats import structured_skills
        changed,n=structured_skills.replace_item(changed,*item_mappings)
        structured+=n
    if reward_mappings is not None and rel=="Localization/CHT/TGameGfxUI.cht":
        from formats import structured_rewards
        changed,n=structured_rewards.replace(changed,reward_mappings)
        structured+=n
    if rouge_mappings is not None and rel=="Config/DefaultRougeMode.ini":
        from formats import structured_rouge
        changed,n=structured_rouge.replace(changed,rouge_mappings)
        structured+=n
    if card_mappings is not None and rel=="Config/DefaultMainCityCardLibrary.ini":
        from formats import structured_cards
        changed,n=structured_cards.replace(changed,card_mappings)
        structured+=n
    if store_mappings is not None and rel=="Config/DefaultSeasonSystem.ini":
        from formats import structured_season_store
        changed,n=structured_season_store.replace(changed,store_mappings)
        structured+=n
    if commodity_mappings is not None and rel=="Config/DefaultCommodityLibrary.ini":
        from formats import structured_commodities
        changed,n=structured_commodities.replace(changed,commodity_mappings)
        structured+=n
    if label_mappings is not None and rel=="Config/DefaultItemLibrary.ini":
        from formats import structured_item_labels
        changed,n=structured_item_labels.replace(changed,label_mappings)
        structured+=n
    if commodity_names is not None and rel=="Config/DefaultCommodityLibrary.ini":
        from formats import structured_commodities
        changed,n=structured_commodities.replace_names(changed,commodity_names)
        structured+=n
    if ranked_core is not None and rel=="Config/DefaultCommonDataLibrary.ini":
        from formats import structured_ranked_missions
        changed,n=structured_ranked_missions.replace(changed,ranked_core["mission"])
        structured+=n
    if ranked_core is not None and rel=="Config/DefaultWingmanCoreInlay.ini":
        from formats import structured_core_stats
        changed,n=structured_core_stats.replace(changed,ranked_core["core"])
        structured+=n
    if pet_skill_fields is not None and rel=="Config/DefaultPetDataLibrary.ini":
        from formats import structured_pet_skills
        changed,n=structured_pet_skills.replace(changed,pet_skill_fields)
        structured+=n
    if favor_mappings is not None and rel=="Config/DefaultAvatarFavor.ini":
        from formats import structured_favor_rewards
        changed,n=structured_favor_rewards.replace(changed,favor_mappings)
        structured+=n
    if hero_skill_map is not None and rel=="Config/DefaultItemLibrary.ini":
        from formats import structured_hero_skills
        changed,n=structured_hero_skills.replace(changed,hero_skill_map)
        structured+=n
    if more_commodity is not None and rel=="Config/DefaultCommodityLibrary.ini":
        from formats import structured_commodities
        changed,n=structured_commodities.replace(changed,more_commodity)
        structured+=n
    if guard_skills is not None and rel=="Config/DefaultItemLibrary.ini":
        from formats import structured_guard_skills
        changed,n=structured_guard_skills.replace(changed,guard_skills)
        structured+=n
    if more_core is not None and rel=="Config/DefaultWingmanCoreInlay.ini":
        from formats import structured_core_stats
        changed,n=structured_core_stats.replace(changed,more_core)
        structured+=n
    if more_store is not None and rel=="Config/DefaultSeasonSystem.ini":
        from formats import structured_season_store
        changed,n=structured_season_store.replace(changed,more_store)
        structured+=n
    if extra_store is not None and rel=="Config/DefaultSeasonSystem.ini":
        from formats import structured_season_store
        changed,n=structured_season_store.replace(changed,extra_store)
        structured+=n
    if latest_store is not None and rel=="Config/DefaultSeasonSystem.ini":
        from formats import structured_season_store
        changed,n=structured_season_store.replace(changed,latest_store)
        structured+=n
    if next_store is not None and rel=="Config/DefaultSeasonSystem.ini":
        from formats import structured_season_store
        changed,n=structured_season_store.replace(changed,next_store)
        structured+=n
    if more_commodity_names is not None and rel=="Config/DefaultCommodityLibrary.ini":
        from formats import structured_commodities
        changed,n=structured_commodities.replace_names(changed,more_commodity_names)
        structured+=n
    if extra_commodity_descriptions is not None and rel=="Config/DefaultCommodityLibrary.ini":
        from formats import structured_commodities
        changed,n=structured_commodities.replace(changed,extra_commodity_descriptions)
        structured+=n
    if extra_commodity_names is not None and rel=="Config/DefaultCommodityLibrary.ini":
        from formats import structured_commodities
        changed,n=structured_commodities.replace_names(changed,extra_commodity_names)
        structured+=n
    if latest_commodity_names is not None and rel=="Config/DefaultCommodityLibrary.ini":
        from formats import structured_commodities
        changed,n=structured_commodities.replace_names(changed,latest_commodity_names)
        structured+=n
    if context_commodity_names is not None and rel=="Config/DefaultCommodityLibrary.ini":
        from formats import structured_commodities
        changed,n=structured_commodities.replace_names(changed,context_commodity_names)
        structured+=n
    if reviewed_commodity_descriptions is not None and rel=="Config/DefaultCommodityLibrary.ini":
        from formats import structured_commodities
        changed,n=structured_commodities.replace(changed,reviewed_commodity_descriptions)
        structured+=n
    if next_commodity_descriptions is not None and rel=="Config/DefaultCommodityLibrary.ini":
        from formats import structured_commodities
        changed,n=structured_commodities.replace(changed,next_commodity_descriptions)
        structured+=n
    if legacy_commodity_descriptions is not None and rel=="Config/DefaultCommodityLibrary.ini":
        from formats import structured_commodities
        changed,n=structured_commodities.replace(changed,legacy_commodity_descriptions)
        structured+=n
    if further_commodity_descriptions is not None and rel=="Config/DefaultCommodityLibrary.ini":
        from formats import structured_commodities
        changed,n=structured_commodities.replace(changed,further_commodity_descriptions)
        structured+=n
    if checked_commodity_descriptions is not None and rel=="Config/DefaultCommodityLibrary.ini":
        from formats import structured_commodities
        changed,n=structured_commodities.replace(changed,checked_commodity_descriptions)
        structured+=n
    if extra_review_commodity_descriptions is not None and rel=="Config/DefaultCommodityLibrary.ini":
        from formats import structured_commodities
        changed,n=structured_commodities.replace(changed,extra_review_commodity_descriptions)
        structured+=n
    if final_review_commodity_descriptions is not None and rel=="Config/DefaultCommodityLibrary.ini":
        from formats import structured_commodities
        changed,n=structured_commodities.replace(changed,final_review_commodity_descriptions)
        structured+=n
    if context_review_commodity_descriptions is not None and rel=="Config/DefaultCommodityLibrary.ini":
        from formats import structured_commodities
        changed,n=structured_commodities.replace(changed,context_review_commodity_descriptions)
        structured+=n
    if consistent_review_commodity_descriptions is not None and rel=="Config/DefaultCommodityLibrary.ini":
        from formats import structured_commodities
        changed,n=structured_commodities.replace(changed,consistent_review_commodity_descriptions)
        structured+=n
    if refined_review_commodity_descriptions is not None and rel=="Config/DefaultCommodityLibrary.ini":
        from formats import structured_commodities
        changed,n=structured_commodities.replace(changed,refined_review_commodity_descriptions)
        structured+=n
    if format_review_commodity_descriptions is not None and rel=="Config/DefaultCommodityLibrary.ini":
        from formats import structured_commodities
        changed,n=structured_commodities.replace(changed,format_review_commodity_descriptions)
        structured+=n
    if restored_review_commodity_descriptions is not None and rel=="Config/DefaultCommodityLibrary.ini":
        from formats import structured_commodities
        changed,n=structured_commodities.replace(changed,restored_review_commodity_descriptions)
        structured+=n
    if complete_review_commodity_descriptions is not None and rel=="Config/DefaultCommodityLibrary.ini":
        from formats import structured_commodities
        changed,n=structured_commodities.replace(changed,complete_review_commodity_descriptions)
        structured+=n
    if weapon_skin_fields and item_mappings is not None and rel=="Config/DefaultItemLibrary.ini":
        from formats import structured_weapon_skins
        skin_names,skin_descriptions=item_mappings
        if skin_extra_mappings is not None:
            skin_names={**skin_names,**skin_extra_mappings[0]}
            skin_descriptions={**skin_descriptions,**skin_extra_mappings[1]}
        changed,n=structured_weapon_skins.replace(changed,skin_names,skin_descriptions)
        structured+=n
    if commodity_acquisition is not None and rel=="Config/DefaultCommodityLibrary.ini":
        from formats import structured_commodities
        changed,n=structured_commodities.replace_paths(changed,commodity_acquisition)
        structured+=n
    if season_entries is not None and rel=="Config/DefaultSeasonSystem.ini":
        from formats import structured_season_entries
        changed,n=structured_season_entries.replace(changed,season_entries)
        structured+=n
    if collection_hints is not None and rel=="Config/DefaultMarkSystem.ini":
        from formats import structured_collection_hints
        changed,n=structured_collection_hints.replace(changed,collection_hints)
        structured+=n
    if fragment_hints is not None and rel=="Config/DefaultLotteryLibrary.ini":
        from formats import structured_fragment_hints
        changed,n=structured_fragment_hints.replace(changed,fragment_hints)
        structured+=n
    if mecha_chips is not None and rel=="Config/DefaultArmorMechaProperty.ini":
        from formats import structured_mecha_chips
        changed,n=structured_mecha_chips.replace(changed,mecha_chips)
        structured+=n
    if mecha_chip_stats is not None and rel=="Config/DefaultArmorMechaProperty.ini":
        from formats import structured_mecha_chips
        changed,n=structured_mecha_chips.replace_stats(changed,mecha_chip_stats)
        structured+=n
    if mecha_chip_names and item_mappings is not None and rel=="Config/DefaultArmorMechaProperty.ini":
        from formats import structured_mecha_chips
        changed,n=structured_mecha_chips.replace_names(changed,item_mappings[0])
        structured+=n
    if season_book is not None and rel=="Config/DefaultSeasonSystem.ini":
        from formats import structured_season_book
        changed,n=structured_season_book.replace(changed,season_book)
        structured+=n
    if season_book_names is not None and rel=="Config/DefaultSeasonSystem.ini":
        from formats import structured_season_book
        changed,n=structured_season_book.replace_names(changed,season_book_names)
        structured+=n
    if mecha_word_labels is not None and rel=="Config/DefaultArmorMechaProperty.ini":
        from formats import structured_mecha_words
        changed,n=structured_mecha_words.replace(changed,mecha_word_labels)
        structured+=n
    if mecha_word_descriptions is not None and rel=="Config/DefaultArmorMechaProperty.ini":
        from formats import structured_mecha_words
        changed,n=structured_mecha_words.replace(changed,mecha_word_descriptions,"description")
        structured+=n
    if tactics_descriptions is not None and rel=="Config/DefaultRougeMode.ini":
        from formats import structured_tactics_cards
        changed,n=structured_tactics_cards.replace(changed,tactics_descriptions)
        structured+=n
    if tactics_names is not None and rel=="Config/DefaultRougeMode.ini":
        from formats import structured_tactics_cards
        changed,n=structured_tactics_cards.replace_names(changed,tactics_names)
        structured+=n
    if shop_suits is not None and rel=="Config/DefaultCommodityLibrary.ini":
        from formats import structured_shop_suits
        changed,n=structured_shop_suits.replace(changed,shop_suits)
        structured+=n
    if endless_grow is not None and rel=="Config/DefaultEndlessMode.ini":
        from formats import structured_endless_grow
        changed,n=structured_endless_grow.replace(changed,*endless_grow)
        structured+=n
    if weapon_damage is not None and rel=="Config/DefaultUI.ini":
        from formats import structured_weapon_damage
        changed,n=structured_weapon_damage.replace(changed,weapon_damage)
        structured+=n
    if legend_sources is not None and item_mappings is not None and rel=="Config/DefaultLegendWeapon.ini":
        from formats import structured_legend_weapons
        legend_names=item_mappings[0]
        if legend_extra_names is not None: legend_names={**legend_names,**legend_extra_names}
        changed,n=structured_legend_weapons.replace(changed,legend_names,legend_sources)
        structured+=n
    if legend_suits is not None and rel=="Config/DefaultLegendWeapon.ini":
        from formats import structured_legend_suits
        changed,n=structured_legend_suits.replace(changed,legend_suits)
        structured+=n
    if legend_suit_names is not None and rel=="Config/DefaultLegendWeapon.ini":
        from formats import structured_legend_suits
        changed,n=structured_legend_suits.replace_names(changed,legend_suit_names)
        structured+=n
    if talent_names is not None and rel=="Config/DefaultUI.ini":
        from formats import structured_skills
        changed,n=structured_skills.replace_talent_names(changed,talent_names)
        structured+=n
    if pet_skill_names is not None and rel=="Config/DefaultPetDataLibrary.ini":
        from formats import structured_pet_skills
        changed,n=structured_pet_skills.replace_names(changed,pet_skill_names)
        structured+=n
    if favor_levels is not None and rel=="Config/DefaultAvatarFavor.ini":
        from formats import structured_favor_levels
        changed,n=structured_favor_levels.replace(changed,*favor_levels)
        structured+=n
    if favor_reward_descriptions is not None and rel=="Config/DefaultAvatarFavor.ini":
        from formats import structured_favor_levels
        changed,n=structured_favor_levels.replace_descriptions(changed,favor_reward_descriptions)
        structured+=n
    if season_store_names is not None and rel=="Config/DefaultSeasonSystem.ini":
        from formats import structured_season_store
        changed,n=structured_season_store.replace_names(changed,season_store_names)
        structured+=n
    if context_terms is not None and rel=="Config/DefaultCommodityLibrary.ini":
        from formats import structured_commodities
        changed,n=structured_commodities.replace(changed,context_terms)
        structured+=n
    if context_terms is not None and rel=="Config/DefaultSeasonSystem.ini":
        from formats import structured_season_entries
        changed,n=structured_season_entries.replace(changed,context_terms)
        structured+=n
    if final_skill_descriptions is not None and rel=="Config/DefaultUI.ini":
        from formats import structured_skills
        changed,n=structured_skills.replace_talent(changed,final_skill_descriptions[0])
        structured+=n
    if final_skill_descriptions is not None and rel=="Config/DefaultPetDataLibrary.ini":
        from formats import structured_pet_skills
        changed,n=structured_pet_skills.replace(changed,final_skill_descriptions[1])
        structured+=n
    if abyss_elements is not None and rel=="Config/DefaultRougeMode.ini":
        from formats import structured_abyss_elements
        changed,n=structured_abyss_elements.replace(changed,*abyss_elements)
        structured+=n
    if epic_collection is not None and rel=="Config/DefaultMarkSystem.ini":
        from formats import structured_epic_collection
        changed,n=structured_epic_collection.replace(changed,epic_collection)
        structured+=n
    if epic_collection_headers is not None and rel=="Config/DefaultMarkSystem.ini":
        from formats import structured_epic_collection
        changed,n=structured_epic_collection.replace_headers(changed,*epic_collection_headers)
        structured+=n
    if cosmetic_labels is not None and rel=="Config/DefaultCommodityLibrary.ini":
        from formats import structured_shop_suits
        changed,n=structured_shop_suits.replace_names(changed,cosmetic_labels[0])
        structured+=n
    if cosmetic_labels is not None and rel=="Config/DefaultDye.ini":
        from formats import structured_dye_labels
        changed,n=structured_dye_labels.replace(changed,cosmetic_labels[1],cosmetic_labels[2])
        structured+=n
    if boss_chests is not None and rel=="Config/DefaultCommonDataLibrary.ini":
        from formats import structured_boss_chests
        changed,n=structured_boss_chests.replace(changed,*boss_chests)
        structured+=n
    if key_bindings is not None and rel=="Config/DefaultTGSystemSettings.ini":
        from formats import structured_key_bindings
        changed,n=structured_key_bindings.replace(changed,key_bindings)
        structured+=n
    if skill_names is not None and rel in ("Config/DefaultCommonDataLibrary.ini","Config/DefaultUI.ini"):
        from formats import structured_skill_names
        changed,n=structured_skill_names.replace(changed,skill_names,0 if rel.endswith("DefaultCommonDataLibrary.ini") else 1)
        structured+=n
    if storage is not None and rel=="Config/DefaultCommonDataLibrary.ini":
        from formats import structured_storage
        changed,n=structured_storage.replace(changed,*storage)
        structured+=n
    if rank_names is not None and rel=="Config/DefaultRankData.ini":
        from formats import structured_rank_names
        changed,n=structured_rank_names.replace(changed,rank_names)
        structured+=n
    if upgrade_dialog is not None and rel=="Config/DefaultArmorMechaProperty.ini":
        from formats import structured_upgrade_dialog
        changed,n=structured_upgrade_dialog.replace(changed,*upgrade_dialog)
        structured+=n
    if suit_item_names is not None and rel=="Config/DefaultUI.ini":
        from formats import structured_suit_item_names
        changed,n=structured_suit_item_names.replace(changed,suit_item_names)
        structured+=n
    if upgrade_item_names is not None and rel=="Config/DefaultUpgradeItemManager.ini":
        from formats import structured_upgrade_items
        changed,n=structured_upgrade_items.replace(changed,upgrade_item_names)
        structured+=n
    if first_win_names is not None and rel=="Config/DefaultPVECryptWeaponBox.ini":
        from formats import structured_first_win_items
        changed,n=structured_first_win_items.replace(changed,first_win_names)
        structured+=n
    if fragment_reward_names is not None and rel=="Config/DefaultLotteryLibrary.ini":
        from formats import structured_fragment_names
        changed,n=structured_fragment_names.replace(changed,fragment_reward_names)
        structured+=n
    if upgrade_paths is not None and rel=="Config/DefaultUpgradeItemManager.ini":
        from formats import structured_upgrade_paths
        changed,n=structured_upgrade_paths.replace(changed,upgrade_paths)
        structured+=n
    if first_win_labels is not None and rel=="Config/DefaultPVECryptWeaponBox.ini":
        from formats import structured_first_win_labels
        changed,n=structured_first_win_labels.replace(changed,*first_win_labels)
        structured+=n
    if battle_pass_tasks is not None and rel=="Config/DefaultBattlePassSystem.ini":
        from formats import structured_battle_pass_tasks
        changed,n=structured_battle_pass_tasks.replace(changed,battle_pass_tasks)
        structured+=n
    if season_talents is not None and rel=="Config/DefaultSeasonSystem.ini":
        from formats import structured_season_talents
        changed,n=structured_season_talents.replace(changed,*season_talents)
        structured+=n
    if weapon_cards is not None and rel=="Config/DefaultRougeMode.ini":
        from formats import structured_weapon_cards
        changed,n=structured_weapon_cards.replace(changed,*weapon_cards)
        structured+=n
    if weapon_labels is not None and rel in ("Config/DefaultCommonDataLibrary.ini","Config/DefaultEndlessMode.ini"):
        from formats import structured_weapon_labels
        index=0 if rel.endswith("DefaultCommonDataLibrary.ini") else 1
        changed,n=structured_weapon_labels.replace(changed,weapon_labels[index],index)
        structured+=n
    if emotes is not None and rel=="Config/DefaultUI.ini":
        from formats import structured_emotes
        changed,n=structured_emotes.replace(changed,*emotes)
        structured+=n
    if abyss_boss_names is not None and rel=="Config/DefaultRougeMode.ini":
        from formats import structured_abyss_boss_names
        changed,n=structured_abyss_boss_names.replace(changed,abyss_boss_names)
        structured+=n
    if help_labels is not None and rel=="Config/DefaultUI.ini":
        from formats import structured_description_labels
        changed,n=structured_description_labels.replace(changed,help_labels)
        structured+=n
    if heaven_rewards is not None and rel=="Config/DefaultHeavenGateSystem.ini":
        from formats import structured_heaven_rewards
        changed,n=structured_heaven_rewards.replace(changed,heaven_rewards)
        structured+=n
    if shop_categories is not None and rel=="Config/DefaultCommonDataLibrary.ini":
        from formats import structured_shop_categories
        changed,n=structured_shop_categories.replace(changed,shop_categories)
        structured+=n
    if weapon_handbook is not None and rel=="Config/DefaultLegendWeapon.ini":
        from formats import structured_weapon_handbook
        changed,n=structured_weapon_handbook.replace(changed,weapon_handbook)
        structured+=n
    from formats import raw_lines
    changed,n=raw_lines.replace(changed,raw_lines.entries(rel,raw_ini_lines()))
    structured+=n
    from formats import chat_tags
    changed,n=chat_tags.replace(rel,changed)
    structured+=n
    from formats import prep_tabs
    changed,n=prep_tabs.replace(rel,changed)
    structured+=n
    return changed,simple,structured

def stage(root,manifest,dest,mission_fields=False,rank_fields=False,skill_fields=False,more_missions=False,pet_fields=False,talent_fields=False,more_talents=False,trap_fields=False,more_traps=False,extra_missions=False,season_fields=False,more_season=False,extra_talents=False,extra_traps=False,latest_missions=False,extra_skills=False,latest_skills=False,item_fields=False,more_items=False,context_items=False,extra_items=False,latest_items=False,next_items=False,next_names=False,more_names=False,more_descriptions=False,latest_descriptions=False,reward_fields=False,extra_descriptions=False,final_descriptions=False,rouge_fields=False,additional_descriptions=False,later_descriptions=False,next_descriptions=False,supplemental_descriptions=False,further_descriptions=False,card_fields=False,store_fields=False,commodity_fields=False,label_fields=False,commodity_names=False,ranked_core_fields=False,pet_skill_fields=False,favor_fields=False,hero_fields=False,more_commodity_fields=False,guard_fields=False,more_core_fields=False,more_store_fields=False,extra_store_fields=False,latest_store_fields=False,next_store_fields=False,more_item_batch=False,context_descriptions=False,latest_item_names=False,more_commodity_names=False,extra_commodity_fields=False,extra_commodity_names=False,latest_commodity_names=False,context_commodity_names=False,reviewed_commodity_fields=False,next_commodity_fields=False,legacy_commodity_fields=False,further_commodity_fields=False,checked_commodity_fields=False,extra_review_commodity_fields=False,final_review_commodity_fields=False,context_review_commodity_fields=False,consistent_review_commodity_fields=False,refined_review_commodity_fields=False,format_review_commodity_fields=False,restored_review_commodity_fields=False,complete_review_commodity_fields=False,weapon_skin_fields=False,extra_skin_fields=False,final_skin_fields=False,acquisition_fields=False,more_acquisition_fields=False,further_acquisition_fields=False,final_acquisition_fields=False,season_entry_fields=False,more_season_entry_fields=False,collection_hint_fields=False,fragment_hint_fields=False,mecha_chip_fields=False,more_mecha_chip_fields=False,mecha_chip_stat_fields=False,more_mecha_chip_stat_fields=False,mecha_chip_name_fields=False,season_book_fields=False,season_book_name_fields=False,mecha_word_label_fields=False,mecha_word_description_fields=False,tactics_description_fields=False,tactics_name_fields=False,shop_suit_fields=False,more_shop_suit_fields=False,endless_grow_fields=False,weapon_damage_fields=False,legend_fields=False,extra_legend_fields=False,legend_suit_fields=False,more_legend_suit_fields=False,further_legend_suit_fields=False,latest_legend_suit_fields=False,final_legend_suit_fields=False,legend_suit_name_fields=False,talent_name_fields=False,pet_skill_name_fields=False,favor_level_fields=False,favor_reward_description_fields=False,season_store_name_fields=False,context_term_fields=False,final_skill_description_fields=False,abyss_element_fields=False,epic_collection_fields=False,more_epic_collection_fields=False,epic_collection_header_fields=False,cosmetic_label_fields=False,boss_chest_fields=False,more_boss_chest_fields=False,further_boss_chest_fields=False,final_boss_chest_fields=False,key_binding_fields=False,skill_name_fields=False,storage_fields=False,more_storage_fields=False,rank_name_fields=False,upgrade_dialog_fields=False,suit_item_name_fields=False,more_suit_item_name_fields=False,upgrade_item_name_fields=False,first_win_name_fields=False,more_first_win_name_fields=False,fragment_reward_name_fields=False,upgrade_path_fields=False,more_upgrade_path_fields=False,first_win_label_fields=False,more_first_win_label_fields=False,further_first_win_name_fields=False,battle_pass_task_fields=False,season_talent_fields=False,more_season_talent_fields=False,weapon_card_fields=False,weapon_label_fields=False,emote_fields=False,abyss_boss_name_fields=False,help_label_fields=False,heaven_reward_fields=False,shop_category_fields=False,weapon_handbook_fields=False,all_reviewed=False,incoming=None):
    # Only output to a separate, empty staging directory. Never write source.
    if all_reviewed:
        mission_fields=rank_fields=skill_fields=more_missions=pet_fields=True
        talent_fields=more_talents=trap_fields=more_traps=extra_missions=True
        season_fields=more_season=extra_talents=extra_traps=latest_missions=True
        extra_skills=latest_skills=item_fields=more_items=context_items=extra_items=latest_items=next_items=next_names=more_names=more_descriptions=latest_descriptions=reward_fields=extra_descriptions=final_descriptions=rouge_fields=additional_descriptions=later_descriptions=next_descriptions=supplemental_descriptions=further_descriptions=card_fields=store_fields=commodity_fields=label_fields=commodity_names=ranked_core_fields=pet_skill_fields=favor_fields=hero_fields=more_commodity_fields=guard_fields=more_core_fields=more_store_fields=extra_store_fields=latest_store_fields=next_store_fields=more_item_batch=context_descriptions=latest_item_names=more_commodity_names=extra_commodity_fields=extra_commodity_names=latest_commodity_names=context_commodity_names=reviewed_commodity_fields=next_commodity_fields=legacy_commodity_fields=further_commodity_fields=checked_commodity_fields=extra_review_commodity_fields=final_review_commodity_fields=context_review_commodity_fields=consistent_review_commodity_fields=refined_review_commodity_fields=format_review_commodity_fields=restored_review_commodity_fields=complete_review_commodity_fields=weapon_skin_fields=extra_skin_fields=final_skin_fields=acquisition_fields=more_acquisition_fields=further_acquisition_fields=final_acquisition_fields=season_entry_fields=more_season_entry_fields=collection_hint_fields=fragment_hint_fields=mecha_chip_fields=more_mecha_chip_fields=mecha_chip_stat_fields=more_mecha_chip_stat_fields=mecha_chip_name_fields=season_book_fields=season_book_name_fields=mecha_word_label_fields=mecha_word_description_fields=tactics_description_fields=tactics_name_fields=shop_suit_fields=more_shop_suit_fields=endless_grow_fields=weapon_damage_fields=legend_fields=extra_legend_fields=legend_suit_fields=more_legend_suit_fields=further_legend_suit_fields=latest_legend_suit_fields=final_legend_suit_fields=legend_suit_name_fields=talent_name_fields=pet_skill_name_fields=favor_level_fields=favor_reward_description_fields=season_store_name_fields=context_term_fields=final_skill_description_fields=abyss_element_fields=epic_collection_fields=more_epic_collection_fields=epic_collection_header_fields=cosmetic_label_fields=boss_chest_fields=more_boss_chest_fields=further_boss_chest_fields=final_boss_chest_fields=key_binding_fields=skill_name_fields=storage_fields=more_storage_fields=rank_name_fields=upgrade_dialog_fields=suit_item_name_fields=more_suit_item_name_fields=upgrade_item_name_fields=first_win_name_fields=more_first_win_name_fields=fragment_reward_name_fields=upgrade_path_fields=more_upgrade_path_fields=first_win_label_fields=more_first_win_label_fields=further_first_win_name_fields=battle_pass_task_fields=season_talent_fields=more_season_talent_fields=weapon_card_fields=weapon_label_fields=emote_fields=abyss_boss_name_fields=help_label_fields=heaven_reward_fields=shop_category_fields=weapon_handbook_fields=True
    if dest.resolve().is_relative_to(root.resolve()) or root.resolve().is_relative_to(dest.resolve()):
        raise ValueError("staging must be outside source")
    if dest.exists() and any(dest.iterdir()): raise ValueError("staging directory must be empty")
    if check(root,manifest): raise ValueError("source manifest mismatch")
    if rank_fields and not mission_fields: raise ValueError("rank staging requires reviewed mission fields")
    if skill_fields and not rank_fields: raise ValueError("skill staging requires reviewed rank fields")
    if more_missions and not skill_fields: raise ValueError("extra mission staging requires reviewed skill fields")
    if pet_fields and not more_missions: raise ValueError("pet staging requires extra reviewed missions")
    if talent_fields and not pet_fields: raise ValueError("talent staging requires reviewed pet fields")
    if more_talents and not talent_fields: raise ValueError("extra talent staging requires reviewed talent fields")
    if trap_fields and not more_talents: raise ValueError("trap staging requires extra talent fields")
    if more_traps and not trap_fields: raise ValueError("extra trap staging requires reviewed trap fields")
    if extra_missions and not more_traps: raise ValueError("additional mission staging requires extra trap fields")
    if season_fields and not extra_missions: raise ValueError("season staging requires additional mission fields")
    if more_season and not season_fields: raise ValueError("extra season staging requires reviewed season fields")
    if extra_talents and not more_season: raise ValueError("additional talent staging requires extra season fields")
    if extra_traps and not extra_talents: raise ValueError("additional trap staging requires additional talent fields")
    if latest_missions and not extra_traps: raise ValueError("latest mission staging requires additional trap fields")
    if extra_skills and not latest_missions: raise ValueError("additional skill staging requires latest mission fields")
    if latest_skills and not extra_skills: raise ValueError("latest skill staging requires additional skill fields")
    if item_fields and not latest_skills: raise ValueError("item staging requires latest skill fields")
    if more_items and not item_fields: raise ValueError("additional item staging requires reviewed item fields")
    if context_items and not more_items: raise ValueError("context item staging requires additional item fields")
    if extra_items and not context_items: raise ValueError("extra item staging requires context item fields")
    if latest_items and not extra_items: raise ValueError("latest item staging requires extra item fields")
    if next_items and not latest_items: raise ValueError("next item staging requires latest item fields")
    if next_names and not next_items: raise ValueError("next item names require previous item fields")
    if more_names and not next_names: raise ValueError("additional item names require previous item names")
    if more_descriptions and not more_names: raise ValueError("additional item descriptions require previous item names")
    if latest_descriptions and not more_descriptions: raise ValueError("latest item descriptions require prior descriptions")
    if reward_fields and not latest_descriptions: raise ValueError("rank reward fields require prior item descriptions")
    if extra_descriptions and not reward_fields: raise ValueError("extra item descriptions require prior rank rewards")
    if final_descriptions and not extra_descriptions: raise ValueError("final item descriptions require prior item descriptions")
    if rouge_fields and not final_descriptions: raise ValueError("shield help requires prior item descriptions")
    if additional_descriptions and not rouge_fields: raise ValueError("additional item descriptions require prior shield help")
    if later_descriptions and not additional_descriptions: raise ValueError("additional item descriptions require prior shield help")
    if next_descriptions and not later_descriptions: raise ValueError("next item descriptions require prior descriptions")
    if supplemental_descriptions and not next_descriptions: raise ValueError("next item descriptions require prior descriptions")
    if further_descriptions and not supplemental_descriptions: raise ValueError("next item descriptions require prior descriptions")
    if card_fields and not further_descriptions: raise ValueError("card display fields require prior item descriptions")
    if store_fields and not card_fields: raise ValueError("season store descriptions require prior card fields")
    if commodity_fields and not store_fields: raise ValueError("commodity descriptions require prior store fields")
    if label_fields and not commodity_fields: raise ValueError("item labels require prior commodity fields")
    if commodity_names and not label_fields: raise ValueError("commodity names require prior item labels")
    if ranked_core_fields and not commodity_names: raise ValueError("ranked/core text requires prior commodity names")
    if pet_skill_fields and not ranked_core_fields: raise ValueError("pet skill descriptions require prior ranked/core fields")
    if favor_fields and not pet_skill_fields: raise ValueError("favor descriptions require prior pet skill fields")
    if hero_fields and not favor_fields: raise ValueError("hero descriptions require prior favor fields")
    if more_commodity_fields and not hero_fields: raise ValueError("additional commodity descriptions require prior hero fields")
    if guard_fields and not more_commodity_fields: raise ValueError("guard skills require prior commodity descriptions")
    if more_core_fields and not guard_fields: raise ValueError("additional core stats require prior guard skills")
    if more_store_fields and not more_core_fields: raise ValueError("additional store descriptions require prior core stats")
    if extra_store_fields and not more_store_fields: raise ValueError("extra store descriptions require prior store descriptions")
    if latest_store_fields and not extra_store_fields: raise ValueError("extra store descriptions require prior store descriptions")
    if next_store_fields and not latest_store_fields: raise ValueError("extra store descriptions require prior store descriptions")
    if more_item_batch and not next_store_fields: raise ValueError("additional item mappings require prior store fields")
    if context_descriptions and not more_item_batch: raise ValueError("context descriptions require prior item mappings")
    if latest_item_names and not context_descriptions: raise ValueError("latest item names require contextual descriptions")
    if more_commodity_names and not latest_item_names: raise ValueError("additional commodity names require prior item names")
    if extra_commodity_fields and not more_commodity_names: raise ValueError("extra commodity descriptions require prior commodity names")
    if extra_commodity_names and not extra_commodity_fields: raise ValueError("extra commodity names require prior descriptions")
    if latest_commodity_names and not extra_commodity_names: raise ValueError("latest commodity names require prior commodity names")
    if context_commodity_names and not latest_commodity_names: raise ValueError("context commodity names require prior commodity names")
    if reviewed_commodity_fields and not context_commodity_names: raise ValueError("reviewed commodity descriptions require prior commodity names")
    if next_commodity_fields and not reviewed_commodity_fields: raise ValueError("additional commodity descriptions require prior reviewed fields")
    if legacy_commodity_fields and not next_commodity_fields: raise ValueError("additional commodity descriptions require prior reviewed fields")
    if further_commodity_fields and not legacy_commodity_fields: raise ValueError("additional commodity descriptions require prior reviewed fields")
    if checked_commodity_fields and not further_commodity_fields: raise ValueError("additional commodity descriptions require prior reviewed fields")
    if extra_review_commodity_fields and not checked_commodity_fields: raise ValueError("additional commodity descriptions require prior reviewed fields")
    if final_review_commodity_fields and not extra_review_commodity_fields: raise ValueError("additional commodity descriptions require prior reviewed fields")
    if context_review_commodity_fields and not final_review_commodity_fields: raise ValueError("additional commodity descriptions require prior reviewed fields")
    if consistent_review_commodity_fields and not context_review_commodity_fields: raise ValueError("additional commodity descriptions require prior reviewed fields")
    if refined_review_commodity_fields and not consistent_review_commodity_fields: raise ValueError("additional commodity descriptions require prior reviewed fields")
    if format_review_commodity_fields and not refined_review_commodity_fields: raise ValueError("additional commodity descriptions require prior reviewed fields")
    if restored_review_commodity_fields and not format_review_commodity_fields: raise ValueError("additional commodity descriptions require prior reviewed fields")
    if complete_review_commodity_fields and not restored_review_commodity_fields: raise ValueError("additional commodity descriptions require prior reviewed fields")
    if weapon_skin_fields and not complete_review_commodity_fields: raise ValueError("weapon skin fields require prior reviewed fields")
    if extra_skin_fields and not weapon_skin_fields: raise ValueError("additional skin fields require prior reviewed fields")
    if final_skin_fields and not extra_skin_fields: raise ValueError("final skin fields require prior reviewed fields")
    if acquisition_fields and not final_skin_fields: raise ValueError("acquisition fields require prior reviewed fields")
    if more_acquisition_fields and not acquisition_fields: raise ValueError("additional acquisition fields require prior reviewed fields")
    if further_acquisition_fields and not more_acquisition_fields: raise ValueError("further acquisition fields require prior reviewed fields")
    if final_acquisition_fields and not further_acquisition_fields: raise ValueError("final acquisition fields require prior reviewed fields")
    if season_entry_fields and not final_acquisition_fields: raise ValueError("season entries require prior reviewed fields")
    if more_season_entry_fields and not season_entry_fields: raise ValueError("additional season entries require prior reviewed fields")
    if collection_hint_fields and not more_season_entry_fields: raise ValueError("collection hints require prior reviewed fields")
    if fragment_hint_fields and not collection_hint_fields: raise ValueError("fragment hints require prior reviewed fields")
    if mecha_chip_fields and not fragment_hint_fields: raise ValueError("armor-chip descriptions require prior reviewed fields")
    if more_mecha_chip_fields and not mecha_chip_fields: raise ValueError("additional armor-chip descriptions require prior reviewed fields")
    if mecha_chip_stat_fields and not more_mecha_chip_fields: raise ValueError("armor-chip stats require prior reviewed fields")
    if more_mecha_chip_stat_fields and not mecha_chip_stat_fields: raise ValueError("additional armor-chip stats require prior reviewed fields")
    if mecha_chip_name_fields and not more_mecha_chip_stat_fields: raise ValueError("armor-chip names require prior reviewed fields")
    if season_book_fields and not mecha_chip_name_fields: raise ValueError("season book requires prior reviewed fields")
    if season_book_name_fields and not season_book_fields: raise ValueError("season-book names require prior reviewed fields")
    if mecha_word_label_fields and not season_book_name_fields: raise ValueError("armor-chip reference labels require prior reviewed fields")
    if mecha_word_description_fields and not mecha_word_label_fields: raise ValueError("armor-chip reference descriptions require prior reviewed fields")
    if tactics_description_fields and not mecha_word_description_fields: raise ValueError("tactical descriptions require prior reviewed fields")
    if tactics_name_fields and not tactics_description_fields: raise ValueError("tactical names require prior reviewed fields")
    if shop_suit_fields and not tactics_name_fields: raise ValueError("shop-suit descriptions require prior reviewed fields")
    if more_shop_suit_fields and not shop_suit_fields: raise ValueError("additional shop-suit descriptions require prior reviewed fields")
    if endless_grow_fields and not more_shop_suit_fields: raise ValueError("Endless upgrades require prior reviewed fields")
    if weapon_damage_fields and not endless_grow_fields: raise ValueError("weapon damage descriptions require prior reviewed fields")
    if legend_fields and not weapon_damage_fields: raise ValueError("legendary weapons require prior reviewed fields")
    if extra_legend_fields and not legend_fields: raise ValueError("additional legendary names require prior reviewed fields")
    if legend_suit_fields and not extra_legend_fields: raise ValueError("legendary suit attributes require prior reviewed fields")
    if more_legend_suit_fields and not legend_suit_fields: raise ValueError("additional legendary suits require prior reviewed fields")
    if further_legend_suit_fields and not more_legend_suit_fields: raise ValueError("further legendary suits require prior reviewed fields")
    if latest_legend_suit_fields and not further_legend_suit_fields: raise ValueError("latest legendary suits require prior reviewed fields")
    if final_legend_suit_fields and not latest_legend_suit_fields: raise ValueError("final legendary suits require prior reviewed fields")
    if legend_suit_name_fields and not final_legend_suit_fields: raise ValueError("legendary suit names require prior reviewed fields")
    if talent_name_fields and not legend_suit_name_fields: raise ValueError("talent names require prior reviewed fields")
    if pet_skill_name_fields and not talent_name_fields: raise ValueError("pet skill names require prior reviewed fields")
    if favor_level_fields and not pet_skill_name_fields: raise ValueError("affection levels require prior reviewed fields")
    if favor_reward_description_fields and not favor_level_fields: raise ValueError("affection reward descriptions require prior reviewed fields")
    if season_store_name_fields and not favor_reward_description_fields: raise ValueError("season store names require prior reviewed fields")
    if context_term_fields and not season_store_name_fields: raise ValueError("terminology corrections require prior reviewed fields")
    if final_skill_description_fields and not context_term_fields: raise ValueError("additional skill descriptions require prior reviewed fields")
    if abyss_element_fields and not final_skill_description_fields: raise ValueError("Abyss elements require prior reviewed fields")
    if epic_collection_fields and not abyss_element_fields: raise ValueError("epic collection requires prior reviewed fields")
    if more_epic_collection_fields and not epic_collection_fields: raise ValueError("additional epic collection text requires prior reviewed fields")
    if epic_collection_header_fields and not more_epic_collection_fields: raise ValueError("epic collection headers require prior reviewed fields")
    if cosmetic_label_fields and not epic_collection_header_fields: raise ValueError("cosmetic labels require prior reviewed fields")
    if boss_chest_fields and not cosmetic_label_fields: raise ValueError("boss and chest labels require prior reviewed fields")
    if more_boss_chest_fields and not boss_chest_fields: raise ValueError("additional boss and chest labels require prior reviewed fields")
    if further_boss_chest_fields and not more_boss_chest_fields: raise ValueError("further boss and chest labels require prior reviewed fields")
    if final_boss_chest_fields and not further_boss_chest_fields: raise ValueError("remaining boss and chest labels require prior reviewed fields")
    if key_binding_fields and not final_boss_chest_fields: raise ValueError("key bindings require prior reviewed fields")
    if skill_name_fields and not key_binding_fields: raise ValueError("skill names require prior reviewed fields")
    if storage_fields and not skill_name_fields: raise ValueError("storage displays require prior reviewed fields")
    if more_storage_fields and not storage_fields: raise ValueError("additional storage descriptions require prior reviewed fields")
    if rank_name_fields and not more_storage_fields: raise ValueError("rank names require prior reviewed fields")
    if upgrade_dialog_fields and not rank_name_fields: raise ValueError("upgrade dialog requires prior reviewed fields")
    if suit_item_name_fields and not upgrade_dialog_fields: raise ValueError("suit item names require prior reviewed fields")
    if more_suit_item_name_fields and not suit_item_name_fields: raise ValueError("additional suit item names require prior reviewed fields")
    if upgrade_item_name_fields and not more_suit_item_name_fields: raise ValueError("upgrade item names require prior reviewed fields")
    if first_win_name_fields and not upgrade_item_name_fields: raise ValueError("first-win names require prior reviewed fields")
    if more_first_win_name_fields and not first_win_name_fields: raise ValueError("additional first-win names require prior reviewed fields")
    if fragment_reward_name_fields and not more_first_win_name_fields: raise ValueError("fragment reward names require prior reviewed fields")
    if upgrade_path_fields and not fragment_reward_name_fields: raise ValueError("upgrade messages require prior reviewed fields")
    if more_upgrade_path_fields and not upgrade_path_fields: raise ValueError("additional upgrade messages require prior reviewed fields")
    if first_win_label_fields and not more_upgrade_path_fields: raise ValueError("first-win labels require prior reviewed fields")
    if more_first_win_label_fields and not first_win_label_fields: raise ValueError("additional first-win labels require prior reviewed fields")
    if further_first_win_name_fields and not more_first_win_label_fields: raise ValueError("further first-win names require prior reviewed fields")
    if battle_pass_task_fields and not further_first_win_name_fields: raise ValueError("battle-pass tasks require prior reviewed fields")
    if season_talent_fields and not battle_pass_task_fields: raise ValueError("season talents require prior reviewed fields")
    if more_season_talent_fields and not season_talent_fields: raise ValueError("additional season talents require prior reviewed fields")
    if weapon_card_fields and not more_season_talent_fields: raise ValueError("weapon cards require prior reviewed fields")
    if weapon_label_fields and not weapon_card_fields: raise ValueError("weapon labels require prior reviewed fields")
    if emote_fields and not weapon_label_fields: raise ValueError("emotes require prior reviewed fields")
    if abyss_boss_name_fields and not emote_fields: raise ValueError("Abyss boss names require prior reviewed fields")
    if help_label_fields and not abyss_boss_name_fields: raise ValueError("help labels require prior reviewed fields")
    if heaven_reward_fields and not help_label_fields: raise ValueError("Heaven Gate rewards require prior reviewed fields")
    if shop_category_fields and not heaven_reward_fields: raise ValueError("shop categories require prior reviewed fields")
    if weapon_handbook_fields and not shop_category_fields: raise ValueError("weapon handbook requires prior reviewed fields")
    glossary,bindings=dictionary()
    if incoming:
        import incoming as incoming_mod
        bindings=incoming_mod.merge_bindings(bindings,incoming)
    mission_mappings=mission_field_mappings(glossary,"reviewed_ui_fields_v152" if weapon_handbook_fields else "reviewed_ui_fields_v151" if shop_category_fields else "reviewed_ui_fields_v150" if heaven_reward_fields else "reviewed_ui_fields_v149" if help_label_fields else "reviewed_ui_fields_v148" if abyss_boss_name_fields else "reviewed_ui_fields_v147" if emote_fields else "reviewed_ui_fields_v146" if weapon_label_fields else "reviewed_ui_fields_v145" if weapon_card_fields else "reviewed_ui_fields_v144" if more_season_talent_fields else "reviewed_ui_fields_v143" if season_talent_fields else "reviewed_ui_fields_v142" if battle_pass_task_fields else "reviewed_ui_fields_v141" if further_first_win_name_fields else "reviewed_ui_fields_v140" if more_first_win_label_fields else "reviewed_ui_fields_v139" if first_win_label_fields else "reviewed_ui_fields_v138" if more_upgrade_path_fields else "reviewed_ui_fields_v137" if upgrade_path_fields else "reviewed_ui_fields_v136" if fragment_reward_name_fields else "reviewed_ui_fields_v135" if more_first_win_name_fields else "reviewed_ui_fields_v134" if first_win_name_fields else "reviewed_ui_fields_v133" if upgrade_item_name_fields else "reviewed_ui_fields_v132" if more_suit_item_name_fields else "reviewed_ui_fields_v131" if suit_item_name_fields else "reviewed_ui_fields_v130" if upgrade_dialog_fields else "reviewed_ui_fields_v129" if rank_name_fields else "reviewed_ui_fields_v128" if more_storage_fields else "reviewed_ui_fields_v127" if storage_fields else "reviewed_ui_fields_v126" if skill_name_fields else "reviewed_ui_fields_v125" if key_binding_fields else "reviewed_ui_fields_v124" if final_boss_chest_fields else "reviewed_ui_fields_v123" if further_boss_chest_fields else "reviewed_ui_fields_v122" if more_boss_chest_fields else "reviewed_ui_fields_v121" if boss_chest_fields else "reviewed_ui_fields_v120" if cosmetic_label_fields else "reviewed_ui_fields_v119" if epic_collection_header_fields else "reviewed_ui_fields_v118" if more_epic_collection_fields else "reviewed_ui_fields_v117" if epic_collection_fields else "reviewed_ui_fields_v116" if abyss_element_fields else "reviewed_ui_fields_v115" if final_skill_description_fields else "reviewed_ui_fields_v114" if context_term_fields else "reviewed_ui_fields_v113" if season_store_name_fields else "reviewed_ui_fields_v112" if favor_reward_description_fields else "reviewed_ui_fields_v111" if favor_level_fields else "reviewed_ui_fields_v110" if pet_skill_name_fields else "reviewed_ui_fields_v109" if talent_name_fields else "reviewed_ui_fields_v108" if legend_suit_name_fields else "reviewed_ui_fields_v107" if final_legend_suit_fields else "reviewed_ui_fields_v106" if latest_legend_suit_fields else "reviewed_ui_fields_v105" if further_legend_suit_fields else "reviewed_ui_fields_v104" if more_legend_suit_fields else "reviewed_ui_fields_v103" if legend_suit_fields else "reviewed_ui_fields_v102" if extra_legend_fields else "reviewed_ui_fields_v101" if legend_fields else "reviewed_ui_fields_v100" if weapon_damage_fields else "reviewed_ui_fields_v99" if endless_grow_fields else "reviewed_ui_fields_v98" if more_shop_suit_fields else "reviewed_ui_fields_v97" if shop_suit_fields else "reviewed_ui_fields_v96" if tactics_name_fields else "reviewed_ui_fields_v95" if tactics_description_fields else "reviewed_ui_fields_v94" if mecha_word_description_fields else "reviewed_ui_fields_v93" if mecha_word_label_fields else "reviewed_ui_fields_v92" if season_book_name_fields else "reviewed_ui_fields_v91" if season_book_fields else "reviewed_ui_fields_v90" if mecha_chip_name_fields else "reviewed_ui_fields_v89" if more_mecha_chip_stat_fields else "reviewed_ui_fields_v88" if mecha_chip_stat_fields else "reviewed_ui_fields_v87" if more_mecha_chip_fields else "reviewed_ui_fields_v86" if mecha_chip_fields else "reviewed_ui_fields_v85" if fragment_hint_fields else "reviewed_ui_fields_v84" if collection_hint_fields else "reviewed_ui_fields_v83" if more_season_entry_fields else "reviewed_ui_fields_v82" if season_entry_fields else "reviewed_ui_fields_v81" if final_acquisition_fields else "reviewed_ui_fields_v80" if further_acquisition_fields else "reviewed_ui_fields_v79" if more_acquisition_fields else "reviewed_ui_fields_v78" if acquisition_fields else "reviewed_ui_fields_v77" if final_skin_fields else "reviewed_ui_fields_v76" if extra_skin_fields else "reviewed_ui_fields_v75" if weapon_skin_fields else "reviewed_ui_fields_v74" if complete_review_commodity_fields else "reviewed_ui_fields_v73" if restored_review_commodity_fields else "reviewed_ui_fields_v72" if format_review_commodity_fields else "reviewed_ui_fields_v71" if refined_review_commodity_fields else "reviewed_ui_fields_v70" if consistent_review_commodity_fields else "reviewed_ui_fields_v69" if context_review_commodity_fields else "reviewed_ui_fields_v68" if final_review_commodity_fields else "reviewed_ui_fields_v67" if extra_review_commodity_fields else "reviewed_ui_fields_v66" if checked_commodity_fields else "reviewed_ui_fields_v65" if further_commodity_fields else "reviewed_ui_fields_v64" if legacy_commodity_fields else "reviewed_ui_fields_v63" if next_commodity_fields else "reviewed_ui_fields_v62" if reviewed_commodity_fields else "reviewed_ui_fields_v61" if context_commodity_names else "reviewed_ui_fields_v60" if latest_commodity_names else "reviewed_ui_fields_v59" if extra_commodity_names else "reviewed_ui_fields_v58" if extra_commodity_fields else "reviewed_ui_fields_v57" if more_commodity_names else "reviewed_ui_fields_v56" if latest_item_names else "reviewed_ui_fields_v55" if context_descriptions else "reviewed_ui_fields_v54" if more_item_batch else "reviewed_ui_fields_v53" if next_store_fields else "reviewed_ui_fields_v52" if latest_store_fields else "reviewed_ui_fields_v51" if extra_store_fields else "reviewed_ui_fields_v50" if more_store_fields else "reviewed_ui_fields_v49" if more_core_fields else "reviewed_ui_fields_v48" if guard_fields else "reviewed_ui_fields_v47" if more_commodity_fields else "reviewed_ui_fields_v46" if hero_fields else "reviewed_ui_fields_v45" if favor_fields else "reviewed_ui_fields_v44" if pet_skill_fields else "reviewed_ui_fields_v43" if ranked_core_fields else "reviewed_ui_fields_v42" if commodity_names else "reviewed_ui_fields_v41" if label_fields else "reviewed_ui_fields_v40" if commodity_fields else "reviewed_ui_fields_v39" if store_fields else "reviewed_ui_fields_v38" if card_fields else "reviewed_ui_fields_v37" if further_descriptions else "reviewed_ui_fields_v36" if supplemental_descriptions else "reviewed_ui_fields_v35" if next_descriptions else "reviewed_ui_fields_v34" if later_descriptions else "reviewed_ui_fields_v33" if additional_descriptions else "reviewed_ui_fields_v32" if rouge_fields else "reviewed_ui_fields_v31" if final_descriptions else "reviewed_ui_fields_v30" if extra_descriptions else "reviewed_ui_fields_v29" if reward_fields else "reviewed_ui_fields_v28" if latest_descriptions else "reviewed_ui_fields_v27" if more_descriptions else "reviewed_ui_fields_v26" if more_names else "reviewed_ui_fields_v25" if next_names else "reviewed_ui_fields_v24" if next_items else "reviewed_ui_fields_v23" if latest_items else "reviewed_ui_fields_v22" if extra_items else "reviewed_ui_fields_v21" if context_items else "reviewed_ui_fields_v20" if more_items else "reviewed_ui_fields_v19" if item_fields else "reviewed_ui_fields_v18" if latest_skills else "reviewed_ui_fields_v17" if extra_skills else "reviewed_ui_fields_v16" if latest_missions else "reviewed_ui_fields_v15" if extra_traps else "reviewed_ui_fields_v14" if extra_talents else "reviewed_ui_fields_v13" if more_season else "reviewed_ui_fields_v12" if season_fields else "reviewed_ui_fields_v11" if extra_missions else "reviewed_ui_fields_v10" if more_traps else "reviewed_ui_fields_v9" if trap_fields else "reviewed_ui_fields_v8" if more_talents else "reviewed_ui_fields_v7" if talent_fields else "reviewed_ui_fields_v6" if pet_fields else "reviewed_ui_fields_v5" if more_missions else "reviewed_mission_fields_v2") if mission_fields else None
    rank_mappings=rank_field_mappings(glossary) if rank_fields else None
    skill_mappings=skill_field_mappings(glossary,include_pet=pet_fields,extra=extra_skills,latest=latest_skills) if skill_fields else None
    talent_mappings=talent_field_mappings(glossary,more=more_talents,extra=extra_talents) if talent_fields else None
    trap_mappings=trap_field_mappings(glossary,more=more_traps,extra=extra_traps) if trap_fields else None
    trap_names=trap_name_mappings(glossary,extra=extra_traps) if more_traps else None
    season_mappings=season_field_mappings(glossary,more=more_season) if season_fields else None
    item_mappings=item_field_mappings(glossary,more=more_items,context=context_items,extra=extra_items,latest=latest_items,next_batch=next_items,next_names=next_names,more_names=more_names,more_descriptions=more_descriptions,latest_descriptions=latest_descriptions,extra_descriptions=extra_descriptions,final_descriptions=final_descriptions,additional_descriptions=additional_descriptions,later_descriptions=later_descriptions,next_descriptions=next_descriptions,supplemental_descriptions=supplemental_descriptions,further_descriptions=further_descriptions,more_item_batch=more_item_batch,context_descriptions=context_descriptions,latest_item_names=latest_item_names) if item_fields else None
    reward_mappings=reward_field_mappings(glossary) if reward_fields else None
    rouge_mappings=rouge_field_mappings(glossary) if rouge_fields else None
    card_mappings=card_field_mappings(glossary) if card_fields else None
    store_mappings=season_store_mappings(glossary) if store_fields else None
    commodity_mappings=commodity_field_mappings(glossary) if commodity_fields else None
    label_mappings=item_label_mappings(glossary) if label_fields else None
    commodity_name_map=commodity_name_mappings(glossary) if commodity_names else None
    ranked_core=ranked_core_mappings(glossary) if ranked_core_fields else None
    pet_skill_map=pet_skill_field_mappings(glossary) if pet_skill_fields else None
    favor_mappings=favor_reward_mappings(glossary) if favor_fields else None
    hero_skill_map=hero_skill_mappings(glossary) if hero_fields else None
    more_commodity=more_commodity_mappings(glossary) if more_commodity_fields else None
    guard_skills=guard_skill_mappings(glossary) if guard_fields else None
    more_core=more_core_mappings(glossary) if more_core_fields else None
    more_store=more_store_mappings(glossary) if more_store_fields else None
    extra_store=extra_store_mappings(glossary) if extra_store_fields else None
    latest_store=latest_store_mappings(glossary) if latest_store_fields else None
    next_store=next_store_mappings(glossary) if next_store_fields else None
    more_commodity_name_map=more_commodity_name_mappings(glossary) if more_commodity_names else None
    extra_commodity_map=extra_commodity_description_mappings(glossary) if extra_commodity_fields else None
    extra_commodity_names_map=extra_commodity_name_mappings(glossary) if extra_commodity_names else None
    latest_commodity_names_map=latest_commodity_name_mappings(glossary) if latest_commodity_names else None
    context_commodity_names_map=context_commodity_name_mappings(glossary) if context_commodity_names else None
    reviewed_commodity_map=reviewed_commodity_description_mappings(glossary) if reviewed_commodity_fields else None
    next_commodity_map=next_commodity_description_mappings(glossary) if next_commodity_fields else None
    legacy_commodity_map=legacy_commodity_description_mappings(glossary) if legacy_commodity_fields else None
    further_commodity_map=further_commodity_description_mappings(glossary) if further_commodity_fields else None
    checked_commodity_map=checked_commodity_description_mappings(glossary) if checked_commodity_fields else None
    extra_review_commodity_map=extra_review_commodity_description_mappings(glossary) if extra_review_commodity_fields else None
    final_review_commodity_map=final_review_commodity_description_mappings(glossary) if final_review_commodity_fields else None
    context_review_commodity_map=context_review_commodity_description_mappings(glossary) if context_review_commodity_fields else None
    consistent_review_commodity_map=consistent_review_commodity_description_mappings(glossary) if consistent_review_commodity_fields else None
    refined_review_commodity_map=refined_review_commodity_description_mappings(glossary) if refined_review_commodity_fields else None
    format_review_commodity_map=format_review_commodity_description_mappings(glossary) if format_review_commodity_fields else None
    restored_review_commodity_map=restored_review_commodity_description_mappings(glossary) if restored_review_commodity_fields else None
    complete_review_commodity_map=complete_review_commodity_description_mappings(glossary) if complete_review_commodity_fields else None
    skin_extra_mappings=extra_skin_mappings(glossary,final=final_skin_fields) if extra_skin_fields else None
    acquisition_map=commodity_acquisition_mappings(glossary,additional=more_acquisition_fields,further=further_acquisition_fields,final=final_acquisition_fields) if acquisition_fields else None
    season_entry_map=season_entry_mappings(additional=more_season_entry_fields) if season_entry_fields else None
    collection_hint_map=collection_hint_mappings(glossary) if collection_hint_fields else None
    fragment_hint_map=fragment_hint_mappings() if fragment_hint_fields else None
    mecha_chip_map=mecha_chip_mappings(additional=more_mecha_chip_fields, latest=all_reviewed) if mecha_chip_fields else None
    mecha_chip_stats_map=mecha_chip_stats_mappings(additional=more_mecha_chip_stat_fields) if mecha_chip_stat_fields else None
    season_book_map=season_book_mappings() if season_book_fields else None
    season_book_name_map=season_book_name_mappings() if season_book_name_fields else None
    mecha_word_label_map=mecha_word_labels_mappings() if mecha_word_label_fields else None
    mecha_word_description_map=mecha_word_descriptions_mappings() if mecha_word_description_fields else None
    tactics_description_map=tactics_description_mappings() if tactics_description_fields else None
    tactics_name_map=tactics_name_mappings() if tactics_name_fields else None
    shop_suit_map=shop_suit_mappings(glossary,additional=more_shop_suit_fields) if shop_suit_fields else None
    endless_grow_map=endless_grow_mappings() if endless_grow_fields else None
    weapon_damage_map=weapon_damage_mappings() if weapon_damage_fields else None
    legend_source_map=legend_source_mappings() if legend_fields else None
    legend_extra_name_map=legend_extra_name_mappings(glossary) if extra_legend_fields else None
    legend_suit_map=legend_suit_mappings(additional=more_legend_suit_fields,further=further_legend_suit_fields,latest=latest_legend_suit_fields,final=final_legend_suit_fields) if legend_suit_fields else None
    legend_suit_name_map=legend_suit_name_mappings() if legend_suit_name_fields else None
    talent_name_map=talent_name_mappings(glossary) if talent_name_fields else None
    pet_skill_name_map=pet_skill_name_mappings(glossary) if pet_skill_name_fields else None
    favor_level_map=favor_level_mappings() if favor_level_fields else None
    favor_reward_description_map=favor_reward_description_mappings() if favor_reward_description_fields else None
    season_store_name_map=season_store_name_mappings() if season_store_name_fields else None
    context_term_map=context_term_mappings() if context_term_fields else None
    final_skill_description_map=final_skill_description_mappings() if final_skill_description_fields else None
    abyss_element_map=abyss_element_mappings() if abyss_element_fields else None
    epic_collection_map=epic_collection_mappings(additional=more_epic_collection_fields) if epic_collection_fields else None
    epic_collection_header_map=epic_collection_header_mappings() if epic_collection_header_fields else None
    cosmetic_label_map=cosmetic_label_mappings() if cosmetic_label_fields else None
    boss_chest_map=boss_chest_mappings(more_boss_chest_fields,further_boss_chest_fields,final_boss_chest_fields) if boss_chest_fields else None
    key_binding_map=key_binding_mappings() if key_binding_fields else None
    skill_name_map=skill_name_mappings() if skill_name_fields else None
    storage_map=storage_mappings(more_storage_fields) if storage_fields else None
    rank_name_map=rank_name_mappings() if rank_name_fields else None
    upgrade_dialog_map=upgrade_dialog_mappings() if upgrade_dialog_fields else None
    suit_item_name_map=suit_item_name_mappings(more_suit_item_name_fields) if suit_item_name_fields else None
    upgrade_item_name_map=upgrade_item_name_mappings() if upgrade_item_name_fields else None
    first_win_name_map=first_win_name_mappings(more_first_win_name_fields,further_first_win_name_fields) if first_win_name_fields else None
    fragment_reward_name_map=fragment_reward_name_mappings() if fragment_reward_name_fields else None
    upgrade_path_map=upgrade_path_mappings(more_upgrade_path_fields) if upgrade_path_fields else None
    first_win_label_map=first_win_label_mappings(more_first_win_label_fields) if first_win_label_fields else None
    battle_pass_task_map=battle_pass_task_mappings() if battle_pass_task_fields else None
    season_talent_map=season_talent_mappings(more_season_talent_fields) if season_talent_fields else None
    weapon_card_map=weapon_card_mappings() if weapon_card_fields else None
    weapon_label_map=weapon_label_mappings() if weapon_label_fields else None
    emote_map=emote_mappings() if emote_fields else None
    abyss_boss_name_map=abyss_boss_name_mappings() if abyss_boss_name_fields else None
    help_label_map=help_label_mappings() if help_label_fields else None
    heaven_reward_map=heaven_reward_mappings() if heaven_reward_fields else None
    shop_category_map=shop_category_mappings() if shop_category_fields else None
    weapon_handbook_map=weapon_handbook_mappings() if weapon_handbook_fields else None
    room_captions = all_reviewed and manifest.get("version") == "v155"
    staged={}
    for rel,info in manifest["files"].items():
        if info["format"]!="plain_ini": continue
        raw=safe_path(root,rel).read_bytes()
        if digest(raw)!=info["sha256"]: raise ValueError("source changed: "+rel)
        text,enc,bom=ini.decode(raw)
        changed,simple,structured=staged_translation(rel,text,glossary,bindings,mission_mappings,rank_mappings,skill_mappings,pet_fields,talent_mappings,trap_mappings,trap_names,season_mappings,item_mappings,reward_mappings,rouge_mappings,card_mappings,store_mappings,commodity_mappings,label_mappings,commodity_name_map,ranked_core,pet_skill_map,favor_mappings,hero_skill_map,more_commodity,guard_skills,more_core,more_store,extra_store,latest_store,next_store,more_commodity_name_map,extra_commodity_map,extra_commodity_names_map,latest_commodity_names_map,context_commodity_names_map,reviewed_commodity_map,next_commodity_map,legacy_commodity_map,further_commodity_map,checked_commodity_map,extra_review_commodity_map,final_review_commodity_map,context_review_commodity_map,consistent_review_commodity_map,refined_review_commodity_map,format_review_commodity_map,restored_review_commodity_map,complete_review_commodity_map,weapon_skin_fields,skin_extra_mappings,acquisition_map,season_entry_map,collection_hint_map,fragment_hint_map,mecha_chip_map,mecha_chip_stats_map,mecha_chip_name_fields,season_book_map,season_book_name_map,mecha_word_label_map,mecha_word_description_map,tactics_description_map,tactics_name_map,shop_suit_map,endless_grow_map,weapon_damage_map,legend_source_map,legend_extra_name_map,legend_suit_map,legend_suit_name_map,talent_name_map,pet_skill_name_map,favor_level_map,favor_reward_description_map,season_store_name_map,context_term_map,final_skill_description_map,abyss_element_map,epic_collection_map,epic_collection_header_map,cosmetic_label_map,boss_chest_map,key_binding_map,skill_name_map,storage_map,rank_name_map,upgrade_dialog_map,suit_item_name_map,upgrade_item_name_map,first_win_name_map,fragment_reward_name_map,upgrade_path_map,first_win_label_map,battle_pass_task_map,season_talent_map,weapon_card_map,weapon_label_map,emote_map,abyss_boss_name_map,help_label_map,heaven_reward_map,shop_category_map,weapon_handbook_map)
        if incoming:
            import incoming as incoming_mod
            changed,extra=incoming_mod.apply_fields(rel,changed,incoming)
            structured+=extra
        if room_captions:
            from formats import create_room
            changed, extra = create_room.replace(rel, changed)
            structured += extra
        n=simple+structured
        if not n: continue
        output=bom+changed.encode(enc)
        target=safe_path(dest,rel)
        target.parent.mkdir(parents=True,exist_ok=True)
        target.write_bytes(output)
        staged[rel]={"source_sha256":digest(raw),"staged_sha256":digest(output),"changes":n}
        if mission_fields:
            staged[rel].update(simple_changes=simple,structured_changes=structured)
    result={"files":staged}
    if room_captions:
        result["create_room_captions"] = 1
    if mission_fields:
        result["structured_mode"]="reviewed_ui_fields_v153" if all_reviewed else "reviewed_ui_fields_v152" if weapon_handbook_fields else "reviewed_ui_fields_v151" if shop_category_fields else "reviewed_ui_fields_v150" if heaven_reward_fields else "reviewed_ui_fields_v149" if help_label_fields else "reviewed_ui_fields_v148" if abyss_boss_name_fields else "reviewed_ui_fields_v147" if emote_fields else "reviewed_ui_fields_v146" if weapon_label_fields else "reviewed_ui_fields_v145" if weapon_card_fields else "reviewed_ui_fields_v144" if more_season_talent_fields else "reviewed_ui_fields_v143" if season_talent_fields else "reviewed_ui_fields_v142" if battle_pass_task_fields else "reviewed_ui_fields_v141" if further_first_win_name_fields else "reviewed_ui_fields_v140" if more_first_win_label_fields else "reviewed_ui_fields_v139" if first_win_label_fields else "reviewed_ui_fields_v138" if more_upgrade_path_fields else "reviewed_ui_fields_v137" if upgrade_path_fields else "reviewed_ui_fields_v136" if fragment_reward_name_fields else "reviewed_ui_fields_v135" if more_first_win_name_fields else "reviewed_ui_fields_v134" if first_win_name_fields else "reviewed_ui_fields_v133" if upgrade_item_name_fields else "reviewed_ui_fields_v132" if more_suit_item_name_fields else "reviewed_ui_fields_v131" if suit_item_name_fields else "reviewed_ui_fields_v130" if upgrade_dialog_fields else "reviewed_ui_fields_v129" if rank_name_fields else "reviewed_ui_fields_v128" if more_storage_fields else "reviewed_ui_fields_v127" if storage_fields else "reviewed_ui_fields_v126" if skill_name_fields else "reviewed_ui_fields_v125" if key_binding_fields else "reviewed_ui_fields_v124" if final_boss_chest_fields else "reviewed_ui_fields_v123" if further_boss_chest_fields else "reviewed_ui_fields_v122" if more_boss_chest_fields else "reviewed_ui_fields_v121" if boss_chest_fields else "reviewed_ui_fields_v120" if cosmetic_label_fields else "reviewed_ui_fields_v119" if epic_collection_header_fields else "reviewed_ui_fields_v118" if more_epic_collection_fields else "reviewed_ui_fields_v117" if epic_collection_fields else "reviewed_ui_fields_v116" if abyss_element_fields else "reviewed_ui_fields_v115" if final_skill_description_fields else "reviewed_ui_fields_v114" if context_term_fields else "reviewed_ui_fields_v113" if season_store_name_fields else "reviewed_ui_fields_v112" if favor_reward_description_fields else "reviewed_ui_fields_v111" if favor_level_fields else "reviewed_ui_fields_v110" if pet_skill_name_fields else "reviewed_ui_fields_v109" if talent_name_fields else "reviewed_ui_fields_v108" if legend_suit_name_fields else "reviewed_ui_fields_v107" if final_legend_suit_fields else "reviewed_ui_fields_v106" if latest_legend_suit_fields else "reviewed_ui_fields_v105" if further_legend_suit_fields else "reviewed_ui_fields_v104" if more_legend_suit_fields else "reviewed_ui_fields_v103" if legend_suit_fields else "reviewed_ui_fields_v102" if extra_legend_fields else "reviewed_ui_fields_v101" if legend_fields else "reviewed_ui_fields_v100" if weapon_damage_fields else "reviewed_ui_fields_v99" if endless_grow_fields else "reviewed_ui_fields_v98" if more_shop_suit_fields else "reviewed_ui_fields_v97" if shop_suit_fields else "reviewed_ui_fields_v96" if tactics_name_fields else "reviewed_ui_fields_v95" if tactics_description_fields else "reviewed_ui_fields_v94" if mecha_word_description_fields else "reviewed_ui_fields_v93" if mecha_word_label_fields else "reviewed_ui_fields_v92" if season_book_name_fields else "reviewed_ui_fields_v91" if season_book_fields else "reviewed_ui_fields_v90" if mecha_chip_name_fields else "reviewed_ui_fields_v89" if more_mecha_chip_stat_fields else "reviewed_ui_fields_v88" if mecha_chip_stat_fields else "reviewed_ui_fields_v87" if more_mecha_chip_fields else "reviewed_ui_fields_v86" if mecha_chip_fields else "reviewed_ui_fields_v85" if fragment_hint_fields else "reviewed_ui_fields_v84" if collection_hint_fields else "reviewed_ui_fields_v83" if more_season_entry_fields else "reviewed_ui_fields_v82" if season_entry_fields else "reviewed_ui_fields_v81" if final_acquisition_fields else "reviewed_ui_fields_v80" if further_acquisition_fields else "reviewed_ui_fields_v79" if more_acquisition_fields else "reviewed_ui_fields_v78" if acquisition_fields else "reviewed_ui_fields_v77" if final_skin_fields else "reviewed_ui_fields_v76" if extra_skin_fields else "reviewed_ui_fields_v75" if weapon_skin_fields else "reviewed_ui_fields_v74" if complete_review_commodity_fields else "reviewed_ui_fields_v73" if restored_review_commodity_fields else "reviewed_ui_fields_v72" if format_review_commodity_fields else "reviewed_ui_fields_v71" if refined_review_commodity_fields else "reviewed_ui_fields_v70" if consistent_review_commodity_fields else "reviewed_ui_fields_v69" if context_review_commodity_fields else "reviewed_ui_fields_v68" if final_review_commodity_fields else "reviewed_ui_fields_v67" if extra_review_commodity_fields else "reviewed_ui_fields_v66" if checked_commodity_fields else "reviewed_ui_fields_v65" if further_commodity_fields else "reviewed_ui_fields_v64" if legacy_commodity_fields else "reviewed_ui_fields_v63" if next_commodity_fields else "reviewed_ui_fields_v62" if reviewed_commodity_fields else "reviewed_ui_fields_v61" if context_commodity_names else "reviewed_ui_fields_v60" if latest_commodity_names else "reviewed_ui_fields_v59" if extra_commodity_names else "reviewed_ui_fields_v58" if extra_commodity_fields else "reviewed_ui_fields_v57" if more_commodity_names else "reviewed_ui_fields_v56" if latest_item_names else "reviewed_ui_fields_v55" if context_descriptions else "reviewed_ui_fields_v54" if more_item_batch else "reviewed_ui_fields_v53" if next_store_fields else "reviewed_ui_fields_v52" if latest_store_fields else "reviewed_ui_fields_v51" if extra_store_fields else "reviewed_ui_fields_v50" if more_store_fields else "reviewed_ui_fields_v49" if more_core_fields else "reviewed_ui_fields_v48" if guard_fields else "reviewed_ui_fields_v47" if more_commodity_fields else "reviewed_ui_fields_v46" if hero_fields else "reviewed_ui_fields_v45" if favor_fields else "reviewed_ui_fields_v44" if pet_skill_fields else "reviewed_ui_fields_v43" if ranked_core_fields else "reviewed_ui_fields_v42" if commodity_names else "reviewed_ui_fields_v41" if label_fields else "reviewed_ui_fields_v40" if commodity_fields else "reviewed_ui_fields_v39" if store_fields else "reviewed_ui_fields_v38" if card_fields else "reviewed_ui_fields_v37" if further_descriptions else "reviewed_ui_fields_v36" if supplemental_descriptions else "reviewed_ui_fields_v35" if next_descriptions else "reviewed_ui_fields_v34" if later_descriptions else "reviewed_ui_fields_v33" if additional_descriptions else "reviewed_ui_fields_v32" if rouge_fields else "reviewed_ui_fields_v31" if final_descriptions else "reviewed_ui_fields_v30" if extra_descriptions else "reviewed_ui_fields_v29" if reward_fields else "reviewed_ui_fields_v28" if latest_descriptions else "reviewed_ui_fields_v27" if more_descriptions else "reviewed_ui_fields_v26" if more_names else "reviewed_ui_fields_v25" if next_names else "reviewed_ui_fields_v24" if next_items else "reviewed_ui_fields_v23" if latest_items else "reviewed_ui_fields_v22" if extra_items else "reviewed_ui_fields_v21" if context_items else "reviewed_ui_fields_v20" if more_items else "reviewed_ui_fields_v19" if item_fields else "reviewed_ui_fields_v18" if latest_skills else "reviewed_ui_fields_v17" if extra_skills else "reviewed_ui_fields_v16" if latest_missions else "reviewed_ui_fields_v15" if extra_traps else "reviewed_ui_fields_v14" if extra_talents else "reviewed_ui_fields_v13" if more_season else "reviewed_ui_fields_v12" if season_fields else "reviewed_ui_fields_v11" if extra_missions else "reviewed_ui_fields_v10" if more_traps else "reviewed_ui_fields_v9" if trap_fields else "reviewed_ui_fields_v8" if more_talents else "reviewed_ui_fields_v7" if talent_fields else "reviewed_ui_fields_v6" if pet_fields else "reviewed_ui_fields_v5" if more_missions else "reviewed_ui_fields_v4" if skill_fields else "reviewed_ui_fields_v3" if rank_fields else "reviewed_mission_fields_v2"
    if incoming:
        import incoming as incoming_mod
        result["incoming"]=incoming_mod.summary(incoming)
    save(dest/"staged-manifest.json",result)
    return len(staged)

def format_corrections():
    rows=[]
    for path in sorted((ROOT/"reports").glob("v155-format-reviewed-batch*-provenance.json")):
        rows.extend(load(path))
    return rows

def current_numeric_reviews(glossary, rows, corrections):
    """Keep historical numeric approvals unless a verified strict correction replaced them."""
    corrected={}
    for row in corrections:
        source=row["source"]
        if source in corrected: raise ValueError("duplicate format correction: "+source)
        corrected[source]=row
    numeric_reviews={}
    seen=set()
    for row in rows:
        source,target=row["source"],row["english"]
        if source in seen: raise ValueError("duplicate numeric review")
        seen.add(source)
        if glossary.get(source)==target:
            numeric_reviews[source]=target
            continue
        correction=corrected.get(source)
        if (not correction or correction["previous_english"]!=target
                or correction["english"]!=glossary.get(source)
                or not ini.valid(source,correction["english"])):
            raise ValueError("stale numeric review: "+source)
        from formats import catalog
        if catalog.assess(source,correction["english"]) is not None:
            raise ValueError("invalid numeric correction: "+source)
    return numeric_reviews

def main():
    p=argparse.ArgumentParser(description=__doc__)
    sub=p.add_subparsers(dest="cmd",required=True)
    q=sub.add_parser("status",help="Read-only: classify client files against the scanned manifest")
    q.add_argument("--game-dir",type=Path,required=True)
    q.add_argument("--version",required=True)
    q.add_argument("--manifest",type=Path)
    q.add_argument("--install-log",type=Path,help="backup root holding <stamp>/install-log.json")
    q.add_argument("--output",type=Path,help="optional full per-file JSON report (outside the game dir)")
    q.add_argument("--workers",type=int,help="parallel hashing threads (default min(8,cpus))")
    q.add_argument("--cache",type=Path,help="hash cache file (default local/hash-cache-<version>.json)")
    q.add_argument("--no-cache",action="store_true")
    q.add_argument("--baseline",type=Path,help="package (.u/.upk) baseline file (default local/packages-baseline-<version>.json)")
    q.add_argument("--save-baseline",action="store_true",help="record current .u/.upk hashes as the baseline")
    q=sub.add_parser("install",help="Install a packed private F4 package into a real client (dry run unless --apply)")
    q.add_argument("--game-dir",type=Path,required=True)
    q.add_argument("--version",required=True)
    q.add_argument("--manifest",type=Path)
    q.add_argument("--package",type=Path,required=True,help="a TGame/ or Engine/ part, or a packed dir holding both")
    q.add_argument("--engine-dir",type=Path,help="client Engine folder (default: sibling of --game-dir)")
    q.add_argument("--backup-root",type=Path,required=True)
    q.add_argument("--apply",action="store_true")
    q=sub.add_parser("uninstall",help="Restore originals recorded by an install (dry run unless --apply)")
    q.add_argument("--game-dir",type=Path,required=True)
    q.add_argument("--engine-dir",type=Path,help="client Engine folder (default: sibling of --game-dir)")
    q.add_argument("--backup-root",type=Path,required=True)
    q.add_argument("--stamp")
    q.add_argument("--apply",action="store_true")
    q=sub.add_parser("history",help="List installs under a backup root")
    q.add_argument("--backup-root",type=Path,required=True)
    q.add_argument("--game-dir",type=Path,help="optionally report current on-disk state")
    q.add_argument("--engine-dir",type=Path)
    q=sub.add_parser("scan-packages",help="Read-only: find Chinese strings in .u/.upk packages and .gfx movies")
    q.add_argument("--game-dir",type=Path,required=True)
    q.add_argument("--version",required=True)
    q.add_argument("--output",type=Path,required=True)
    q.add_argument("--glob",action="append",help="repeatable; default CookedPC/**/*.u, CookedPC/**/*.upk, **/*.gfx")
    q=sub.add_parser("source-diff",help="Compare two extract/catalog exports")
    q.add_argument("--old",type=Path,required=True)
    q.add_argument("--new",type=Path,required=True)
    q.add_argument("--output",type=Path,required=True)
    for cmd in ("scan","verify","extract","diff","stage","apply","restore"):
        q=sub.add_parser(cmd)
        q.add_argument("--game-dir",type=Path,required=True)
        q.add_argument("--version",required=True)
        q.add_argument("--manifest",type=Path)
        if cmd in ("extract","diff","stage"): q.add_argument("--output",type=Path,required=True)
        if cmd=="stage":
            q.add_argument("--all",action="store_true",help="Apply every reviewed override and every translations/<version>/incoming/*.json file")
            q.add_argument("--incoming-dir",type=Path,help="override incoming directory")
            q.add_argument("--reviewed-all",action="store_true",help="Enable all currently reviewed structured field scopes")
            q.add_argument("--reviewed-mission-fields",action="store_true")
            q.add_argument("--reviewed-rank-fields",action="store_true")
            q.add_argument("--reviewed-skill-fields",action="store_true")
            q.add_argument("--reviewed-more-missions",action="store_true")
            q.add_argument("--reviewed-pet-fields",action="store_true")
            q.add_argument("--reviewed-talent-fields",action="store_true")
            q.add_argument("--reviewed-more-talent-fields",action="store_true")
            q.add_argument("--reviewed-trap-fields",action="store_true")
            q.add_argument("--reviewed-more-trap-fields",action="store_true")
            q.add_argument("--reviewed-extra-mission-fields",action="store_true")
            q.add_argument("--reviewed-season-fields",action="store_true")
            q.add_argument("--reviewed-more-season-fields",action="store_true")
            q.add_argument("--reviewed-extra-talent-fields",action="store_true")
            q.add_argument("--reviewed-extra-trap-fields",action="store_true")
            q.add_argument("--reviewed-latest-mission-fields",action="store_true")
            q.add_argument("--reviewed-extra-skill-fields",action="store_true")
            q.add_argument("--reviewed-latest-skill-fields",action="store_true")
            q.add_argument("--reviewed-item-fields",action="store_true")
            q.add_argument("--reviewed-more-item-fields",action="store_true")
            q.add_argument("--reviewed-context-item-fields",action="store_true")
            q.add_argument("--reviewed-extra-item-fields",action="store_true")
            q.add_argument("--reviewed-latest-item-fields",action="store_true")
            q.add_argument("--reviewed-next-item-fields",action="store_true")
            q.add_argument("--reviewed-next-item-names",action="store_true")
            q.add_argument("--reviewed-more-item-names",action="store_true")
            q.add_argument("--reviewed-more-item-descriptions",action="store_true")
            q.add_argument("--reviewed-latest-item-descriptions",action="store_true")
            q.add_argument("--reviewed-rank-reward-fields",action="store_true")
            q.add_argument("--reviewed-extra-item-descriptions",action="store_true")
            q.add_argument("--reviewed-final-item-descriptions",action="store_true")
            q.add_argument("--reviewed-shield-help-fields",action="store_true")
            q.add_argument("--reviewed-additional-item-descriptions",action="store_true")
            q.add_argument("--reviewed-later-item-descriptions",action="store_true")
            q.add_argument("--reviewed-next-item-descriptions",action="store_true")
            q.add_argument("--reviewed-supplemental-item-descriptions",action="store_true")
            q.add_argument("--reviewed-further-item-descriptions",action="store_true")
            q.add_argument("--reviewed-card-display-fields",action="store_true")
            q.add_argument("--reviewed-season-store-fields",action="store_true")
            q.add_argument("--reviewed-commodity-descriptions",action="store_true")
            q.add_argument("--reviewed-item-labels",action="store_true")
            q.add_argument("--reviewed-commodity-names",action="store_true")
            q.add_argument("--reviewed-ranked-core-text",action="store_true")
            q.add_argument("--reviewed-pet-skill-descriptions",action="store_true")
            q.add_argument("--reviewed-favor-descriptions",action="store_true")
            q.add_argument("--reviewed-hero-skill-descriptions",action="store_true")
            q.add_argument("--reviewed-more-commodity-descriptions",action="store_true")
            q.add_argument("--reviewed-guard-skill-descriptions",action="store_true")
            q.add_argument("--reviewed-more-core-stats",action="store_true")
            q.add_argument("--reviewed-more-season-store-descriptions",action="store_true")
            q.add_argument("--reviewed-extra-season-store-descriptions",action="store_true")
            q.add_argument("--reviewed-latest-season-store-descriptions",action="store_true")
            q.add_argument("--reviewed-next-season-store-descriptions",action="store_true")
            q.add_argument("--reviewed-more-item-mappings",action="store_true")
            q.add_argument("--reviewed-context-item-descriptions",action="store_true")
            q.add_argument("--reviewed-latest-item-names",action="store_true")
            q.add_argument("--reviewed-more-commodity-names",action="store_true")
            q.add_argument("--reviewed-extra-commodity-descriptions",action="store_true")
            q.add_argument("--reviewed-extra-commodity-names",action="store_true")
            q.add_argument("--reviewed-latest-commodity-names",action="store_true")
            q.add_argument("--reviewed-context-commodity-names",action="store_true")
            q.add_argument("--reviewed-commodity-text",action="store_true")
            q.add_argument("--reviewed-complete-review-commodity-text",action="store_true")
            q.add_argument("--reviewed-weapon-skin-fields",action="store_true")
            q.add_argument("--reviewed-extra-skin-fields",action="store_true")
            q.add_argument("--reviewed-final-skin-fields",action="store_true")
            q.add_argument("--reviewed-commodity-acquisition",action="store_true")
            q.add_argument("--reviewed-more-commodity-acquisition",action="store_true")
            q.add_argument("--reviewed-further-commodity-acquisition",action="store_true")
            q.add_argument("--reviewed-final-commodity-acquisition",action="store_true")
            q.add_argument("--reviewed-season-entries",action="store_true")
            q.add_argument("--reviewed-more-season-entries",action="store_true")
            q.add_argument("--reviewed-collection-hints",action="store_true")
            q.add_argument("--reviewed-fragment-hints",action="store_true")
            q.add_argument("--reviewed-mecha-chip-descriptions",action="store_true")
            q.add_argument("--reviewed-more-mecha-chip-descriptions",action="store_true")
            q.add_argument("--reviewed-mecha-chip-stats",action="store_true")
            q.add_argument("--reviewed-more-mecha-chip-stats",action="store_true")
            q.add_argument("--reviewed-mecha-chip-names",action="store_true")
            q.add_argument("--reviewed-season-book",action="store_true")
            q.add_argument("--reviewed-season-book-names",action="store_true")
            q.add_argument("--reviewed-mecha-word-labels",action="store_true")
            q.add_argument("--reviewed-mecha-word-descriptions",action="store_true")
            q.add_argument("--reviewed-tactics-descriptions",action="store_true")
            q.add_argument("--reviewed-tactics-names",action="store_true")
            q.add_argument("--reviewed-shop-suits",action="store_true")
            q.add_argument("--reviewed-more-shop-suits",action="store_true")
            q.add_argument("--reviewed-endless-grow",action="store_true")
            q.add_argument("--reviewed-weapon-damage",action="store_true")
            q.add_argument("--reviewed-legend-weapons",action="store_true")
            q.add_argument("--reviewed-extra-legend-names",action="store_true")
            q.add_argument("--reviewed-legend-suits",action="store_true")
            q.add_argument("--reviewed-more-legend-suits",action="store_true")
            q.add_argument("--reviewed-further-legend-suits",action="store_true")
            q.add_argument("--reviewed-latest-legend-suits",action="store_true")
            q.add_argument("--reviewed-final-legend-suits",action="store_true")
            q.add_argument("--reviewed-legend-suit-names",action="store_true")
            q.add_argument("--reviewed-talent-names",action="store_true")
            q.add_argument("--reviewed-pet-skill-names",action="store_true")
            q.add_argument("--reviewed-favor-levels",action="store_true")
            q.add_argument("--reviewed-favor-reward-descriptions",action="store_true")
            q.add_argument("--reviewed-season-store-names",action="store_true")
            q.add_argument("--reviewed-context-terms",action="store_true")
            q.add_argument("--reviewed-final-skill-descriptions",action="store_true")
            q.add_argument("--reviewed-abyss-elements",action="store_true")
            q.add_argument("--reviewed-epic-collection",action="store_true")
            q.add_argument("--reviewed-more-epic-collection",action="store_true")
            q.add_argument("--reviewed-epic-collection-headers",action="store_true")
            q.add_argument("--reviewed-cosmetic-labels",action="store_true")
            q.add_argument("--reviewed-boss-chests",action="store_true")
            q.add_argument("--reviewed-more-boss-chests",action="store_true")
            q.add_argument("--reviewed-further-boss-chests",action="store_true")
            q.add_argument("--reviewed-final-boss-chests",action="store_true")
            q.add_argument("--reviewed-key-bindings",action="store_true")
            q.add_argument("--reviewed-skill-names",action="store_true")
            q.add_argument("--reviewed-storage",action="store_true")
            q.add_argument("--reviewed-more-storage",action="store_true")
            q.add_argument("--reviewed-rank-names",action="store_true")
            q.add_argument("--reviewed-upgrade-dialog",action="store_true")
            q.add_argument("--reviewed-suit-item-names",action="store_true")
            q.add_argument("--reviewed-more-suit-item-names",action="store_true")
            q.add_argument("--reviewed-upgrade-item-names",action="store_true")
            q.add_argument("--reviewed-first-win-names",action="store_true")
            q.add_argument("--reviewed-more-first-win-names",action="store_true")
            q.add_argument("--reviewed-fragment-reward-names",action="store_true")
            q.add_argument("--reviewed-upgrade-paths",action="store_true")
            q.add_argument("--reviewed-more-upgrade-paths",action="store_true")
            q.add_argument("--reviewed-first-win-labels",action="store_true")
            q.add_argument("--reviewed-more-first-win-labels",action="store_true")
            q.add_argument("--reviewed-further-first-win-names",action="store_true")
            q.add_argument("--reviewed-battle-pass-tasks",action="store_true")
            q.add_argument("--reviewed-season-talents",action="store_true")
            q.add_argument("--reviewed-more-season-talents",action="store_true")
            q.add_argument("--reviewed-weapon-cards",action="store_true")
            q.add_argument("--reviewed-weapon-labels",action="store_true")
            q.add_argument("--reviewed-emotes",action="store_true")
            q.add_argument("--reviewed-abyss-boss-names",action="store_true")
            q.add_argument("--reviewed-help-labels",action="store_true")
            q.add_argument("--reviewed-heaven-rewards",action="store_true")
            q.add_argument("--reviewed-shop-categories",action="store_true")
            q.add_argument("--reviewed-weapon-handbook",action="store_true")
            q.add_argument("--reviewed-restored-review-commodity-text",action="store_true")
            q.add_argument("--reviewed-format-review-commodity-text",action="store_true")
            q.add_argument("--reviewed-refined-review-commodity-text",action="store_true")
            q.add_argument("--reviewed-consistent-review-commodity-text",action="store_true")
            q.add_argument("--reviewed-context-review-commodity-text",action="store_true")
            q.add_argument("--reviewed-final-review-commodity-text",action="store_true")
            q.add_argument("--reviewed-extra-review-commodity-text",action="store_true")
            q.add_argument("--reviewed-checked-commodity-text",action="store_true")
            q.add_argument("--reviewed-further-commodity-text",action="store_true")
            q.add_argument("--reviewed-legacy-commodity-text",action="store_true")
            q.add_argument("--reviewed-next-commodity-text",action="store_true")
        if cmd in ("apply","restore"):
            q.add_argument("--backup-dir",type=Path,required=True)
            q.add_argument("--approve-plaintext-export",action="store_true")
        if cmd=="verify": q.add_argument("--backup-dir",type=Path)
    q=sub.add_parser("catalog",help="Translate a supported plaintext JSON exchange")
    q.add_argument("--input",type=Path,required=True)
    q.add_argument("--output",type=Path,required=True)
    q.add_argument("--version",required=True)
    q.add_argument("--todo-only",action="store_true")
    args=p.parse_args()
    if args.cmd in ("install","uninstall","history"):
        import transactions
        me=sys.modules[__name__]
        game=args.game_dir.resolve() if args.game_dir else None
        engine=(args.engine_dir or (args.game_dir.parent/"Engine" if args.game_dir else None))
        engine=engine.resolve() if engine else None
        # Two-part layout: backup root holds TGame/ and Engine/ sub-roots.
        def parts_in(base):
            return [x for x in ("TGame","Engine") if (base/x).is_dir()]
        def part_root(part):
            r=game if part=="TGame" else engine
            if r is None or not r.is_dir(): raise ValueError(part+" directory missing: "+str(r))
            return r
        def part_manifest(part):
            mp=manifest_path(args.version) if part=="TGame" else ROOT/"versions"/args.version/"engine-f4-source-manifest.json"
            m=load(mp)
            if m["version"]!=args.version: raise ValueError("version mismatch: "+part)
            return m
        if args.cmd=="history":
            bases=[(x,args.backup_root/x) for x in parts_in(args.backup_root)] or [(None,args.backup_root)]
            for part,b in bases:
                r=None if game is None else (game if part in (None,"TGame") else engine)
                for row in transactions.history(b,me,r):
                    if part: row["part"]=part
                    print(json.dumps(row,ensure_ascii=False,sort_keys=True))
            return 0
        if args.cmd=="install":
            if (args.package/"private-f4-manifest.json").is_file():
                part="Engine" if args.package.resolve().name=="Engine" else "TGame"
                jobs=[(part,args.package)]
                single=True
            else:
                jobs=[(x,args.package/x) for x in parts_in(args.package) if (args.package/x/"private-f4-manifest.json").is_file()]
                if not jobs: raise ValueError("no private-f4-manifest.json in package or its TGame/Engine parts")
                single=False
            results={}
            if single and args.manifest is None and jobs[0][0]=="TGame" and not (args.backup_root/"TGame").is_dir():
                broot=lambda part: args.backup_root   # legacy single-part layout
            else:
                broot=lambda part: args.backup_root/part
            # Plan every part first so nothing is written unless all parts validate.
            for part,pkg in jobs:
                transactions.plan_install(part_root(part),args.manifest and load(args.manifest) or part_manifest(part),pkg,broot(part),me)
            applied=[]
            try:
                for part,pkg in jobs:
                    m=args.manifest and load(args.manifest) or part_manifest(part)
                    res=transactions.install(part_root(part),m,pkg,broot(part),me,apply=args.apply)
                    results[part]=res
                    if res["applied"]: applied.append((part,res["stamp"]))
            except Exception:
                for part,stamp in reversed(applied):
                    transactions.uninstall(part_root(part),broot(part),me,stamp=stamp,apply=True)
                    print("rolled back "+part+" install "+stamp,file=sys.stderr)
                raise
            print(json.dumps(results,ensure_ascii=False,indent=2,sort_keys=True))
            print("APPLIED" if applied else "DRY RUN (no files changed)")
            return 0
        bases=[(x,args.backup_root/x) for x in parts_in(args.backup_root)] or [("TGame",args.backup_root)]
        results={}; refused=False
        for part,b in bases:
            try:
                res=transactions.uninstall(part_root(part),b,me,stamp=args.stamp,apply=args.apply)
            except ValueError as e:
                if len(bases)>1 and str(e).startswith(("no installed batch","unknown install stamp")):
                    results[part]={"applied":False,"skipped":str(e)}; continue
                raise
            results[part]=res
            refused=refused or bool(res.get("refused"))
        print(json.dumps(results,ensure_ascii=False,indent=2,sort_keys=True))
        print("APPLIED" if any(r["applied"] for r in results.values()) else "DRY RUN (no files changed)")
        if not any("plan" in r for r in results.values()): raise ValueError("no installed batch found")
        return 1 if refused else 0
    if args.cmd=="scan-packages":
        import pkgscan
        manifest_path(args.version)
        root=args.game_dir.resolve()
        if not root.is_dir(): raise ValueError("source directory missing")
        if args.output.resolve().is_relative_to(root): raise ValueError("output must be outside game dir")
        glossary,bindings=dictionary()
        result=pkgscan.scan_tree(root,args.glob or ["CookedPC/**/*.u","CookedPC/**/*.upk","**/*.gfx"],pkgscan.covered_sources(glossary,bindings))
        result["version"]=args.version
        save(args.output,result)
        for name,c in result["summary"]["per_file"].items(): print(name,json.dumps(c))
        print("TOTAL",json.dumps(result["summary"]["totals"]))
        return 0
    if args.cmd=="source-diff":
        import tracking
        result=tracking.source_diff(load(args.old),load(args.new))
        save(args.output,result)
        print(json.dumps(result["counts"]))
        return 0
    if args.cmd=="status":
        import tracking
        manifest_path(args.version)
        root=args.game_dir.resolve()
        if not root.is_dir(): raise ValueError("source directory missing")
        m=load(args.manifest or manifest_path(args.version))
        if args.version!=m["version"]: raise ValueError("version mismatch")
        cache_path=None if args.no_cache else (args.cache or ROOT/"local"/("hash-cache-"+args.version+".json"))
        if cache_path and cache_path.resolve().is_relative_to(root): raise ValueError("cache must be outside game dir")
        cache=load(cache_path) if cache_path and cache_path.is_file() else {}
        try:
            bpath=args.baseline or ROOT/"local"/("packages-baseline-"+args.version+".json")
            if bpath.resolve().is_relative_to(root): raise ValueError("baseline must be outside game dir")
            bdoc=load(bpath) if bpath.is_file() else {"version":args.version,"files":{}}
            if bdoc.get("version")!=args.version: raise ValueError("baseline version mismatch")
            result=tracking.status(root,m,args.install_log,sys.modules[__name__],cache=cache,workers=args.workers,progress=sys.stderr.isatty(),baseline=bdoc["files"],save_baseline=args.save_baseline)
            if args.save_baseline:
                save(bpath,bdoc)
                print("saved baseline: %d packages -> %s"%(len(bdoc["files"]),bpath),file=sys.stderr)
        finally:
            if cache_path: save(cache_path,cache)
        if args.output:
            if args.output.resolve().is_relative_to(root): raise ValueError("output must be outside game dir")
            save(args.output,result)
        print(json.dumps(result["counts"]))
        for rel,state in result["files"].items():
            if state!="unchanged": print(state,rel)
        return 0
    if args.cmd=="catalog":
        from formats import catalog
        import bind_candidates
        manifest_path(args.version)
        if args.input.resolve()==args.output.resolve() or args.output.exists():
            raise ValueError("catalog output must be a new separate file")
        glossary,bindings=dictionary()
        numeric_reviews=current_numeric_reviews(
            glossary,load(ROOT/"overrides/content-reviewed-numbers.json"),
            format_corrections())
        result=catalog.translate(load(args.input),args.version,glossary,bindings,bind_candidates.candidates(),numeric_reviews)
        result["input_sha256"]=filehash(args.input)
        if args.todo_only:
            result["entries"]=[r for r in result["entries"] if r["state"] not in ("covered","not_chinese")]
        save(args.output,result)
        print(json.dumps(result["counts"]))
        return 0
    root=args.game_dir.resolve()
    if not root.is_dir(): raise ValueError("source directory missing")
    mp=args.manifest or manifest_path(args.version)
    if args.cmd=="restore":
        if not args.approve_plaintext_export: raise ValueError("explicit plaintext export approval required")
        import transactions
        print("restored",transactions.restore(root,args.backup_dir,args.version,sys.modules[__name__]))
        return 0
    if args.cmd=="scan":
        obj=scan(root,args.version)
        if not obj["files"]: raise ValueError("no resource files")
        if mp.resolve().is_relative_to(root): raise ValueError("manifest must be outside source")
        save(mp,obj)
        print(json.dumps(dict(Counter(v["format"] for v in obj["files"].values()))))
    else:
        m=load(mp)
        if args.version!=m["version"]: raise ValueError("version mismatch")
        if args.cmd=="apply":
            if not args.approve_plaintext_export: raise ValueError("explicit plaintext export approval required")
            import transactions
            print("applied",transactions.apply(root,m,args.backup_dir,sys.modules[__name__]))
            return 0
        if args.cmd=="verify":
            if args.backup_dir:
                import transactions
                journal=load(args.backup_dir/"restore-manifest.json")
                if journal["version"]!=args.version: raise ValueError("backup version mismatch")
                states=transactions.preflight(root,args.backup_dir,journal,sys.modules[__name__])
                print(json.dumps(dict(Counter(states.values()))))
                return 0
            failures=check(root,m)
            print(json.dumps({"mismatches":failures,"checked":len(m["files"])}))
            return 1 if failures else 0
        if args.output.resolve().is_relative_to(root): raise ValueError("output must be outside source")
        if args.cmd=="stage":
            print("staged",stage(root,m,args.output,mission_fields=args.reviewed_mission_fields,rank_fields=args.reviewed_rank_fields,skill_fields=args.reviewed_skill_fields,more_missions=args.reviewed_more_missions,pet_fields=args.reviewed_pet_fields,talent_fields=args.reviewed_talent_fields,more_talents=args.reviewed_more_talent_fields,trap_fields=args.reviewed_trap_fields,more_traps=args.reviewed_more_trap_fields,extra_missions=args.reviewed_extra_mission_fields,season_fields=args.reviewed_season_fields,more_season=args.reviewed_more_season_fields,extra_talents=args.reviewed_extra_talent_fields,extra_traps=args.reviewed_extra_trap_fields,latest_missions=args.reviewed_latest_mission_fields,extra_skills=args.reviewed_extra_skill_fields,latest_skills=args.reviewed_latest_skill_fields,item_fields=args.reviewed_item_fields,more_items=args.reviewed_more_item_fields,context_items=args.reviewed_context_item_fields,extra_items=args.reviewed_extra_item_fields,latest_items=args.reviewed_latest_item_fields,next_items=args.reviewed_next_item_fields,next_names=args.reviewed_next_item_names,more_names=args.reviewed_more_item_names,more_descriptions=args.reviewed_more_item_descriptions,latest_descriptions=args.reviewed_latest_item_descriptions,reward_fields=args.reviewed_rank_reward_fields,extra_descriptions=args.reviewed_extra_item_descriptions,final_descriptions=args.reviewed_final_item_descriptions,rouge_fields=args.reviewed_shield_help_fields,additional_descriptions=args.reviewed_additional_item_descriptions,later_descriptions=args.reviewed_later_item_descriptions,next_descriptions=args.reviewed_next_item_descriptions,supplemental_descriptions=args.reviewed_supplemental_item_descriptions,further_descriptions=args.reviewed_further_item_descriptions,card_fields=args.reviewed_card_display_fields,store_fields=args.reviewed_season_store_fields,commodity_fields=args.reviewed_commodity_descriptions,label_fields=args.reviewed_item_labels,commodity_names=args.reviewed_commodity_names,ranked_core_fields=args.reviewed_ranked_core_text,pet_skill_fields=args.reviewed_pet_skill_descriptions,favor_fields=args.reviewed_favor_descriptions,hero_fields=args.reviewed_hero_skill_descriptions,more_commodity_fields=args.reviewed_more_commodity_descriptions,guard_fields=args.reviewed_guard_skill_descriptions,more_core_fields=args.reviewed_more_core_stats,more_store_fields=args.reviewed_more_season_store_descriptions,extra_store_fields=args.reviewed_extra_season_store_descriptions,latest_store_fields=args.reviewed_latest_season_store_descriptions,next_store_fields=args.reviewed_next_season_store_descriptions,more_item_batch=args.reviewed_more_item_mappings,context_descriptions=args.reviewed_context_item_descriptions,latest_item_names=args.reviewed_latest_item_names,more_commodity_names=args.reviewed_more_commodity_names,extra_commodity_fields=args.reviewed_extra_commodity_descriptions,extra_commodity_names=args.reviewed_extra_commodity_names,latest_commodity_names=args.reviewed_latest_commodity_names,context_commodity_names=args.reviewed_context_commodity_names,reviewed_commodity_fields=args.reviewed_commodity_text,next_commodity_fields=args.reviewed_next_commodity_text,legacy_commodity_fields=args.reviewed_legacy_commodity_text,further_commodity_fields=args.reviewed_further_commodity_text,checked_commodity_fields=args.reviewed_checked_commodity_text,extra_review_commodity_fields=args.reviewed_extra_review_commodity_text,final_review_commodity_fields=args.reviewed_final_review_commodity_text,context_review_commodity_fields=args.reviewed_context_review_commodity_text,consistent_review_commodity_fields=args.reviewed_consistent_review_commodity_text,refined_review_commodity_fields=args.reviewed_refined_review_commodity_text,format_review_commodity_fields=args.reviewed_format_review_commodity_text,restored_review_commodity_fields=args.reviewed_restored_review_commodity_text,complete_review_commodity_fields=args.reviewed_complete_review_commodity_text,weapon_skin_fields=args.reviewed_weapon_skin_fields,extra_skin_fields=args.reviewed_extra_skin_fields,final_skin_fields=args.reviewed_final_skin_fields,acquisition_fields=args.reviewed_commodity_acquisition,more_acquisition_fields=args.reviewed_more_commodity_acquisition,further_acquisition_fields=args.reviewed_further_commodity_acquisition,final_acquisition_fields=args.reviewed_final_commodity_acquisition,season_entry_fields=args.reviewed_season_entries,more_season_entry_fields=args.reviewed_more_season_entries,collection_hint_fields=args.reviewed_collection_hints,fragment_hint_fields=args.reviewed_fragment_hints,mecha_chip_fields=args.reviewed_mecha_chip_descriptions,more_mecha_chip_fields=args.reviewed_more_mecha_chip_descriptions,mecha_chip_stat_fields=args.reviewed_mecha_chip_stats,more_mecha_chip_stat_fields=args.reviewed_more_mecha_chip_stats,mecha_chip_name_fields=args.reviewed_mecha_chip_names,season_book_fields=args.reviewed_season_book,season_book_name_fields=args.reviewed_season_book_names,mecha_word_label_fields=args.reviewed_mecha_word_labels,mecha_word_description_fields=args.reviewed_mecha_word_descriptions,tactics_description_fields=args.reviewed_tactics_descriptions,tactics_name_fields=args.reviewed_tactics_names,shop_suit_fields=args.reviewed_shop_suits,more_shop_suit_fields=args.reviewed_more_shop_suits,endless_grow_fields=args.reviewed_endless_grow,weapon_damage_fields=args.reviewed_weapon_damage,legend_fields=args.reviewed_legend_weapons,extra_legend_fields=args.reviewed_extra_legend_names,legend_suit_fields=args.reviewed_legend_suits,more_legend_suit_fields=args.reviewed_more_legend_suits,further_legend_suit_fields=args.reviewed_further_legend_suits,latest_legend_suit_fields=args.reviewed_latest_legend_suits,final_legend_suit_fields=args.reviewed_final_legend_suits,legend_suit_name_fields=args.reviewed_legend_suit_names,talent_name_fields=args.reviewed_talent_names,pet_skill_name_fields=args.reviewed_pet_skill_names,favor_level_fields=args.reviewed_favor_levels,favor_reward_description_fields=args.reviewed_favor_reward_descriptions,season_store_name_fields=args.reviewed_season_store_names,context_term_fields=args.reviewed_context_terms,final_skill_description_fields=args.reviewed_final_skill_descriptions,abyss_element_fields=args.reviewed_abyss_elements,epic_collection_fields=args.reviewed_epic_collection,more_epic_collection_fields=args.reviewed_more_epic_collection,epic_collection_header_fields=args.reviewed_epic_collection_headers,cosmetic_label_fields=args.reviewed_cosmetic_labels,boss_chest_fields=args.reviewed_boss_chests,more_boss_chest_fields=args.reviewed_more_boss_chests,further_boss_chest_fields=args.reviewed_further_boss_chests,final_boss_chest_fields=args.reviewed_final_boss_chests,key_binding_fields=args.reviewed_key_bindings,skill_name_fields=args.reviewed_skill_names,storage_fields=args.reviewed_storage,more_storage_fields=args.reviewed_more_storage,rank_name_fields=args.reviewed_rank_names,upgrade_dialog_fields=args.reviewed_upgrade_dialog,suit_item_name_fields=args.reviewed_suit_item_names,more_suit_item_name_fields=args.reviewed_more_suit_item_names,upgrade_item_name_fields=args.reviewed_upgrade_item_names,first_win_name_fields=args.reviewed_first_win_names,more_first_win_name_fields=args.reviewed_more_first_win_names,fragment_reward_name_fields=args.reviewed_fragment_reward_names,upgrade_path_fields=args.reviewed_upgrade_paths,more_upgrade_path_fields=args.reviewed_more_upgrade_paths,first_win_label_fields=args.reviewed_first_win_labels,more_first_win_label_fields=args.reviewed_more_first_win_labels,further_first_win_name_fields=args.reviewed_further_first_win_names,battle_pass_task_fields=args.reviewed_battle_pass_tasks,season_talent_fields=args.reviewed_season_talents,more_season_talent_fields=args.reviewed_more_season_talents,weapon_card_fields=args.reviewed_weapon_cards,weapon_label_fields=args.reviewed_weapon_labels,emote_fields=args.reviewed_emotes,abyss_boss_name_fields=args.reviewed_abyss_boss_names,help_label_fields=args.reviewed_help_labels,heaven_reward_fields=args.reviewed_heaven_rewards,shop_category_fields=args.reviewed_shop_categories,weapon_handbook_fields=args.reviewed_weapon_handbook,all_reviewed=args.reviewed_all or args.all,incoming=(__import__("incoming").load_all(sys.modules[__name__],args.version,args.incoming_dir) if args.all else None)))
        else:
            obj=extract(root,m)
            if args.cmd=="diff": obj["rows"]=[r for r in obj["rows"] if r["state"]!="covered"]
            save(args.output,obj)
            print(json.dumps({"counts":obj["counts"],"skipped":len(obj["skipped"]),"unparsed_lines":len(obj["unparsed_lines"])}))
    return 0
if __name__=="__main__":
    try: sys.exit(main())
    except (ValueError,OSError,UnicodeError,KeyError) as e:
        print("ERROR:",e,file=sys.stderr)
        sys.exit(1)
