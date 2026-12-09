"""Replace reviewed talent storage display fields in the exact known shape."""
import re
from formats import catalog,ini
Q=r'"(?:\\.|[^"\\])*"'; N=r'-?\d+'
RECORD=re.compile(r'TalentGrowUpStorageList=\(StorageId='+N+r',StorageIconId='+N+r',StorageGunId='+N+r',StorageName=(?P<name>'+Q+r'),StorageDes=(?P<description>'+Q+r')\)')
def replace(text,names,descriptions):
    lines=[];count=0
    for line in text.splitlines(keepends=True):
        body=line.rstrip('\r\n');m=RECORD.fullmatch(body);edits=[]
        if m:
            for group,mapping in (('name',names),('description',descriptions)):
                a,b=m.span(group);source=body[a+1:b-1]
                if source in mapping:
                    target=mapping[source]
                    if not ini.valid(source,target) or catalog.assess(source,target) is not None:raise ValueError('invalid storage display')
                    edits.append((a+1,b-1,target))
            for a,b,target in sorted(edits,reverse=True):body=body[:a]+target+body[b:];count+=1
            line=body+line[len(line.rstrip('\r\n')):]
        lines.append(line)
    return ''.join(lines),count
