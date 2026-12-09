"""Replace reviewed mode and bonus labels within validated item records."""
from . import ini, structured_skills


def replace(text, approved):
    result=[]
    changed=0
    for line in text.splitlines(keepends=True):
        body=line.rstrip('\r\n')
        ending=line[len(body):]
        fields=structured_skills.item_fields(body)
        edits=[]
        if fields:
            for name,value,span in fields:
                if name not in ('RecModeDescr','AdditionDescr'): continue
                source=value[1:-1]
                target=approved.get(name, {}).get(source)
                if target is not None and ini.valid(source,target):
                    edits.append((span[0]+1,span[1]-1,target))
            for start,end,target in reversed(edits):
                body=body[:start]+target+body[end:]
                changed+=1
        result.append(body+ending)
    return ''.join(result),changed
