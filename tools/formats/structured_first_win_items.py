"""Translate first-win reward labels by verified item ID and source name."""
import re
from formats import ini,catalog
Q=r'"(?:\\.|[^"\\])*"';N=r'-?\d+';W=r'\s*';E=W+r'='+W;C=r','+W
RECORD=re.compile(r'FirstWinBoxAwardItemArray=\(ModeId'+E+N+C+r'ModeName'+E+Q+C+r'MapId'+E+N+C+r'MapName'+E+Q+C+r'ItemId'+E+r'(?P<id>'+N+r')'+C+r'ItemName'+E+r'(?P<name>'+Q+r')'+C+r'IsLimit'+E+N+C+r'IsDebris'+E+N+C+r'IsForever'+E+N+C+r'IsSelected'+E+N+C+r'IsSkinItem'+E+N+C+r'SkinExclusiveItemId'+E+N+C+r'SkinTips'+E+Q+r'\)')
def replace(text,mapping):
    lines=[];count=0
    for line in text.splitlines(keepends=True):
        body=line.rstrip('\r\n');m=RECORD.fullmatch(body)
        if m:
            row=mapping.get(m.group('id'));a,b=m.span('name');src=body[a+1:b-1]
            if row and src==row['source']:
                target=row['target']
                if not ini.valid(src,target) or catalog.assess(src,target) is not None:raise ValueError('invalid first-win reward name')
                line=body[:a+1]+target+body[b-1:]+line[len(body):];count+=1
        lines.append(line)
    return ''.join(lines),count
