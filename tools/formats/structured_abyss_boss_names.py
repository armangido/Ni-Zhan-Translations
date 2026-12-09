"""Translate Abyss boss display names only within validated records."""
import re
from formats import ini,catalog,structured_rouge as r
FIELD=re.compile(r'RMEL_BossName\s*=\s*(?P<name>"(?:\\.|[^"\\\r\n])*")')
def replace(text,mapping):
    lines=[];count=0
    for line in text.splitlines(keepends=True):
        body=line.rstrip('\r\n');m=FIELD.search(body) if r.RECORD.fullmatch(body) else None
        if m:
            a,b=m.span('name');source=body[a+1:b-1]
            if source in mapping:
                target=mapping[source]
                if not ini.valid(source,target) or catalog.assess(source,target) is not None:raise ValueError('invalid Abyss boss name')
                line=body[:a+1]+target+body[b-1:]+line[len(body):];count+=1
        lines.append(line)
    return ''.join(lines),count
