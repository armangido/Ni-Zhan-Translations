"""Apply reviewed suit-item names using both item ID and original label."""
import re
from formats import ini,catalog
Q=r'"(?:\\.|[^"\\])*"'
RECORD=re.compile(r'\.SF5EffectSuitItemListInfors=\(SF5SuitEffectItemID=(?P<id>\d+),SF5SuitEffectItemName=(?P<name>'+Q+r'),SF5SuitEffectItemType=[A-Za-z_][A-Za-z_0-9]*,bIsNewSuit=(?:true|false)\)')
def replace(text,mapping):
    lines=[];count=0
    for line in text.splitlines(keepends=True):
        body=line.rstrip('\r\n');m=RECORD.fullmatch(body)
        if m and m.group('id') in mapping:
            a,b=m.span('name');source=body[a+1:b-1];row=mapping[m.group('id')]
            if source==row['source']:
                target=row['target']
                if not ini.valid(source,target) or catalog.assess(source,target) is not None:raise ValueError('invalid suit item name')
                line=body[:a+1]+target+body[b-1:]+line[len(body):];count+=1
        lines.append(line)
    return ''.join(lines),count
