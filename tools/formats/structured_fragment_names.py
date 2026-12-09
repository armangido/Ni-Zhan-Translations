"""Translate fragment reward display names, leaving fragment type unchanged."""
import re
from formats import catalog,ini,structured_fragment_hints as hints
FIELD=re.compile(r'AwardPropName\s*=\s*(?P<name>"(?:\\.|[^"\\\r\n])*")\s*,\s*AwardPropId\s*=\s*(?P<id>[+-]?\d+)',re.I)
def replace(text,mapping):
    lines=[];count=0
    for line in text.splitlines(keepends=True):
        body=line.rstrip('\r\n')
        if hints.RECORD.fullmatch(body):
            m=FIELD.search(body)
            if m:
                row=mapping.get(m.group('id'));a,b=m.span('name');src=body[a+1:b-1]
                if row and src==row['source']:
                    target=row['target']
                    if not ini.valid(src,target) or catalog.assess(src,target) is not None:raise ValueError('invalid fragment reward name')
                    line=body[:a+1]+target+body[b-1:]+line[len(body):];count+=1
        lines.append(line)
    return ''.join(lines),count
