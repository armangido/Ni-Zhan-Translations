"""Conservative formatting review; restore only exact outer whitespace."""
from pathlib import Path
import nzqq_tr as tr
from formats import ini
from collections import Counter
ROOT=tr.ROOT
def main():
    repairs=[]
    unresolved=[]
    for p in sorted((ROOT/"glossary").glob("*.json")):
        d=tr.load(p)
        changed=False
        for s,t in d.items():
            if ini.valid(s,t): continue
            normalized=s[:len(s)-len(s.lstrip())]+t.strip()+s[len(s.rstrip()):]
            if normalized!=t and ini.valid(s,normalized):
                repairs.append(dict(source=s,previous=t,english=normalized,glossary=p.name,reason="outer_whitespace_only"))
                d[s]=normalized
                changed=True
                continue
            reasons=[]
            if ini.TOKEN.findall(s)!=ini.TOKEN.findall(normalized): reasons.append("format_tokens")
            if ini.NUMBER.findall(s)!=ini.NUMBER.findall(normalized): reasons.append("numbers")
            if ini.HAN.search(normalized): reasons.append("chinese_residual")
            if ini.STRUCTURAL.search(normalized): reasons.append("controls")
            if not reasons: reasons.append("quote_or_comment_syntax")
            unresolved.append(dict(source=s,english=t,reasons=reasons))
        if changed: tr.save(p,d)
    tr.save(ROOT/"reports/format-repairs.json",repairs)
    tr.save(ROOT/"reports/format-review-remaining.json",unresolved)
    print("Whitespace-only repairs",len(repairs),"remaining",len(unresolved),dict(Counter(r for x in unresolved for r in x["reasons"])))
if __name__=="__main__": main()
