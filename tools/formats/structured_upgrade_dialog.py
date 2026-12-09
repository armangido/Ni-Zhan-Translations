"""Translate reviewed mech upgrade-dialog display strings in validated records."""
import re
from formats import ini,catalog
Q=r'"(?:\\.|[^"\\])*"';N=r'-?\d+';W=r'\s*'
RECORD=re.compile(r'UpgradeDialogMoreMatrialInfosList=\(wfItermIndex='+N+r','+W+r'wfItemID='+N+r','+W+r'wfItemName=(?P<name>'+Q+r'),'+W+r'wfItemTipsName=(?P<tips>'+Q+r'),'+W+r'wfItemTipsDesInfos=(?P<description>'+Q+r')\)')
def replace(text,names,descriptions):
    lines=[];count=0
    for line in text.splitlines(keepends=True):
        body=line.rstrip('\r\n');m=RECORD.fullmatch(body);edits=[]
        if m:
            for field,mapping in (('name',names),('tips',names),('description',descriptions)):
                a,b=m.span(field);source=body[a+1:b-1]
                if source in mapping:
                    target=mapping[source]
                    if not ini.valid(source,target) or catalog.assess(source,target) is not None:raise ValueError('invalid upgrade dialog text')
                    edits.append((a+1,b-1,target))
            for a,b,target in sorted(edits,reverse=True):body=body[:a]+target+body[b:];count+=1
            line=body+line[len(line.rstrip('\r\n')):]
        lines.append(line)
    return ''.join(lines),count
