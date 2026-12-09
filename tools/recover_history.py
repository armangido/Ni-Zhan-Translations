"""Recover mapping-only historical branch records, retaining provenance."""
from pathlib import Path
import subprocess, hashlib, json
from collections import Counter, defaultdict
ROOT=Path(__file__).resolve().parents[1]
REFS={
    "v140-v151":"origin/translation/v141-cht-residual-ui",
    "maya3-scoreboard":"origin/translation/work-maya3-scoreboard",
    "prep-gifts":"origin/translation/work-prep-gifts",
}
def git(*args): return subprocess.check_output(["git",*args],cwd=ROOT)
def save(path,value):
    path.parent.mkdir(parents=True,exist_ok=True)
    path.write_text(json.dumps(value,ensure_ascii=False,indent=2,sort_keys=True)+"\n",encoding="utf-8")
def main():
    provenance=[]
    candidates=[]
    for group,ref in REFS.items():
        commit=git("rev-parse",ref).decode().strip()
        paths=git("diff","--name-only","--diff-filter=AM","v154-final",commit,"--","translations").decode().splitlines()
        for rel in paths:
            if Path(rel).suffix not in (".json",".csv",".md"): continue
            raw=git("show",commit+":"+rel)
            path=ROOT/"archive/v154-supplemental"/group/Path(rel).relative_to("translations")
            path.parent.mkdir(parents=True,exist_ok=True)
            path.write_bytes(raw)
            provenance.append(dict(ref=ref,commit=commit,source_path=rel,archive_path=path.relative_to(ROOT).as_posix(),sha256=hashlib.sha256(raw).hexdigest()))
            if path.suffix!=".json": continue
            doc=json.loads(raw)
            for f in doc.get("files",[]):
                name=f["file"]
                if Path(name).name!=name or not name.lower().endswith(".cht"): continue
                for row in f.get("entries",[]):
                    source,english=row["source"],row["english"]
                    if source.startswith('"') and source.endswith('"') and english.startswith('"') and english.endswith('"'):
                        source,english=source[1:-1],english[1:-1]
                    candidates.append(dict(file="Localization/CHT/"+name,section=row["section"],key=row["key"],source=source,english=english,evidence=path.relative_to(ROOT).as_posix(),version=doc["version"],status="historical_offline_candidate"))
    groups=defaultdict(set)
    for r in candidates: groups[tuple(r[k] for k in ("file","section","key","source"))].add(r["english"])
    collisions=[dict(zip(("file","section","key","source"),key),alternatives=sorted(vals)) for key,vals in groups.items() if len(vals)>1]
    save(ROOT/"overrides/localization-candidates.json",candidates)
    save(ROOT/"reports/supplemental-history.json",{"files":provenance,"localization_candidate_count":len(candidates),"unique_selectors":len(groups),"selector_conflicts":collisions})
    print("Recovered archive files",len(provenance),"localized candidates",len(candidates),"unique selectors",len(groups),"conflicts",len(collisions))
if __name__=="__main__": main()
