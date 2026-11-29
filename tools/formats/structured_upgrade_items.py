"""Translate upgrade item labels by verified item ID and original label."""
import re
from formats import ini,catalog
Q=r'"(?:\\.|[^"\\])*"';N=r'-?\d+';W=r'\s*';E=W+r'='+W;C=r','+W
RECORD=re.compile(r'UpgradeItemTable=\(ExchangeItemAmount'+E+N+C+r'ExchangeItemId'+E+r'(?P<exchange_id>'+N+r')'+C+r'ExchangeItemName'+E+r'(?P<exchange>'+Q+r')'+C+r'CostItemAmount'+E+N+C+r'CostItemId'+E+r'(?P<cost_id>'+N+r')'+C+r'CostItemName'+E+r'(?P<cost>'+Q+r')'+C+r'AchieveItemAmount'+E+N+C+r'AchieveItemId'+E+r'(?P<achieve_id>'+N+r')'+C+r'AchieveItemAvailTime'+E+N+C+r'AchieveItemName'+E+r'(?P<achieve>'+Q+r')'+C+r'CostItemShopItemId'+E+N+C+r'CostItemAchievedPathString'+E+Q+C+r'UpgradeType'+E+N+r'\)')
def replace(text,mapping):
    lines=[];count=0
    for line in text.splitlines(keepends=True):
        body=line.rstrip('\r\n');m=RECORD.fullmatch(body);edits=[]
        if m:
            for field in ('exchange','cost','achieve'):
                row=mapping.get(m.group(field+'_id'));a,b=m.span(field);source=body[a+1:b-1]
                if row and source==row['source']:
                    target=row['target']
                    if not ini.valid(source,target) or catalog.assess(source,target) is not None:raise ValueError('invalid upgrade item name')
                    edits.append((a+1,b-1,target))
            for a,b,target in sorted(edits,reverse=True):body=body[:a]+target+body[b:];count+=1
            line=body+line[len(line.rstrip('\r\n')):]
        lines.append(line)
    return ''.join(lines),count
