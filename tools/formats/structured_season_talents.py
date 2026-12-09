"""Translate reviewed season talent text in validated records."""
import re
from formats import ini,catalog
Q=r'"(?:\\.|[^"\\])*"';W=r'\s*';E=W+r'='+W
RECORD=re.compile(r'TalentListConfig'+E+r'\(TalentId'+E+r'-?\d+,'+W+r'TalentDesc'+E+r'(?P<description>'+Q+r'),'+W+r'TalentName'+E+r'(?P<name>'+Q+r')\)')
def replace(text,names,descriptions):
    lines=[];count=0
    for line in text.splitlines(keepends=True):
        body=line.rstrip('\r\n');m=RECORD.fullmatch(body);edits=[]
        if m:
            for field,mapping in (('name',names),('description',descriptions)):
                a,b=m.span(field);src=body[a+1:b-1]
                if src in mapping:
                    target=mapping[src]
                    if not ini.valid(src,target) or catalog.assess(src,target) is not None:raise ValueError('invalid season talent')
                    edits.append((a+1,b-1,target))
            for a,b,target in sorted(edits,reverse=True):body=body[:a]+target+body[b:];count+=1
            line=body+line[len(line.rstrip('\r\n')):]
        lines.append(line)
    return ''.join(lines),count
