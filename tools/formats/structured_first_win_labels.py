"""Translate reviewed first-win mode and map display labels."""
import re
from formats import catalog,ini,structured_first_win_items as records
FIELD=re.compile(r'\b(?P<key>ModeName|MapName)\s*=\s*(?P<value>"(?:\\.|[^"\\\r\n])*")')
def replace(text,modes,maps):
    lines=[];count=0
    for line in text.splitlines(keepends=True):
        body=line.rstrip('\r\n');edits=[]
        if records.RECORD.fullmatch(body):
            for m in FIELD.finditer(body):
                mapping=modes if m.group('key')=='ModeName' else maps;a,b=m.span('value');source=body[a+1:b-1]
                if source in mapping:
                    target=mapping[source]
                    if not ini.valid(source,target) or catalog.assess(source,target) is not None:raise ValueError('invalid first-win label')
                    edits.append((a+1,b-1,target))
            for a,b,target in sorted(edits,reverse=True):body=body[:a]+target+body[b:];count+=1
            line=body+line[len(line.rstrip('\r\n')):]
        lines.append(line)
    return ''.join(lines),count
