"""Apply reviewed acquisition messages only within validated upgrade records."""
import re
from formats import ini,catalog,structured_upgrade_items as u
FIELD=re.compile(r'CostItemAchievedPathString\s*=\s*(?P<path>"(?:\\.|[^"\\\r\n])*")')
def replace(text,mapping):
    lines=[];count=0
    for line in text.splitlines(keepends=True):
        body=line.rstrip('\r\n')
        if u.RECORD.fullmatch(body):
            m=FIELD.search(body)
            if m:
                a,b=m.span('path');source=body[a+1:b-1]
                if source in mapping:
                    target=mapping[source]
                    if not ini.valid(source,target) or catalog.assess(source,target) is not None:raise ValueError('invalid upgrade acquisition message')
                    line=body[:a+1]+target+body[b-1:]+line[len(body):];count+=1
        lines.append(line)
    return ''.join(lines),count
