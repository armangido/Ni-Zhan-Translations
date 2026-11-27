"""Build version-independent translation data from the intact v154 archive."""
from pathlib import Path
import json, re
from collections import Counter

ROOT = Path(__file__).resolve().parents[1]
ARCHIVE = ROOT / "archive/v154"
HAN = re.compile(r"[\u3400-\u9fff\uf900-\ufaff]")
def load(p):
    return json.loads(p.read_text(encoding="utf-8-sig"))
def dump(path, obj):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(obj, ensure_ascii=False, indent=2, sort_keys=True)+"\n", encoding="utf-8")
def version(p):
    m = re.search(r"v(\d+)\.json$", p.name)
    return int(m.group(1)) if m else 0

def main():
    merged, provenance, groups, conflicts, contextual, stats = {}, {}, {}, [], [], Counter()
    def add(mapping, file, topic):
        for zh, en in mapping.items():
            if not isinstance(zh,str) or not isinstance(en,str) or not HAN.search(zh) or not en:
                stats["non_phrase_entries"] += 1
                continue
            name = file.relative_to(ROOT).as_posix()
            if zh in merged and merged[zh] != en:
                conflicts.append(dict(source=zh, previous=merged[zh], previous_file=provenance[zh], selected=en, selected_file=name))
            merged[zh], provenance[zh], groups[zh] = en, name, topic
            stats[topic] += 1
    for f in sorted(ARCHIVE.glob("archive/v31/cache-v31-part-*.json")):
        add(load(f), f, "catalog")
    for f in sorted(ARCHIVE.glob("English-Translations-v72-part-*.json")):
        add(load(f), f, "catalog")
    f = ARCHIVE / "item-name-glossary-v72.json"
    add(load(f)["names"], f, "items")
    f = ARCHIVE / "armory-store-menu-v39.json"
    for key, mapping in load(f).items():
        add(mapping, f, "ui")
    # Contextual structured QA records are not global replacements. Preserve
    # source, proposed English, evidence path and record location for review.
    def walk(value, file, pointer=()):
        if isinstance(value, dict):
            for sk, ek in [("zh","en"),("old","new"),("source","translation"),("source","full"),("source_chinese","proposed_english"),("source_chinese","card_label_candidate"),("source_chinese","skills_card_display"),("original","candidate"),("source","english")]:
                zh,en = value.get(sk), value.get(ek)
                if isinstance(zh,str) and isinstance(en,str) and HAN.search(zh) and en:
                    contextual.append(dict(source=zh, english=en, evidence=file.relative_to(ROOT).as_posix(), record="/".join(map(str,pointer)), context=str(value.get("context", value.get("screen",""))), status="requires_target_binding"))
                    break
            for k,v in value.items():
                walk(v,file,(*pointer,k))
        elif isinstance(value,list):
            for i,v in enumerate(value):
                walk(v,file,(*pointer,i))
    for f in sorted(ARCHIVE.glob("ui-*.json"), key=lambda p:(version(p),p.name)):
        if f.name == "ui-reviewed-overrides.json":
            continue
        walk(load(f), f)
    for name in ["armory-reviewed-v24.json","ui-reviewed-overrides.json"]:
        f = ARCHIVE / name
        add(load(f),f,"ui")
    for topic in sorted(set(groups.values())):
        dump(ROOT/"glossary"/(topic+".json"),{k:v for k,v in merged.items() if groups[k]==topic})
    dump(ROOT/"overrides"/"bindings.json",[])
    dump(ROOT/"overrides"/"review-candidates.json",contextual)
    dump(ROOT/"reports"/"v154-conflicts.json",conflicts)
    dump(ROOT/"reports"/"v154-migration.json",dict(unique_phrases=len(merged),topic_counts=dict(Counter(groups.values())),input_counts=dict(stats),conflict_count=len(conflicts),contextual_candidates=len(contextual)))
    assert len(merged)>=21083, len(merged)
    print(json.dumps(load(ROOT/"reports"/"v154-migration.json"),ensure_ascii=False))
if __name__=="__main__":
    main()
