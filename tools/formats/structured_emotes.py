"""Translate emote display labels in validated nested group records."""
import re
from formats import ini,catalog
Q=r'"(?:\\.|[^"\\])*"';N=r'-?\d+';W=r'\s*';E=W+r'='+W;C=W+r','+W
ITEM=r'\(ExpressionIDForever'+E+N+C+r'ExpressionIDDue'+E+N+C+r'ExpressionName'+E+Q+C+r'bObligate'+E+r'(?:true|false)'+W+r'\)'
RECORD=re.compile(r'\.GroupBtnConfig'+E+r'\(GroupId'+E+N+C+r'GroupName'+E+r'(?P<group>'+Q+r')'+C+r'ExpressionItemArray'+E+r'\('+W+r'(?:'+ITEM+r'(?:'+C+ITEM+r')*)?'+W+r'\)'+W+r'\)',re.I)
NAME=re.compile(r'ExpressionName'+E+r'(?P<name>'+Q+r')',re.I)
def replace(text,groups,names):
    lines=[];count=0
    for line in text.splitlines(keepends=True):
        body=line.rstrip('\r\n');m=RECORD.fullmatch(body);edits=[]
        if m:
            fields=[(m.span('group'),groups)]+[(x.span('name'),names) for x in NAME.finditer(body)]
            for (a,b),mapping in fields:
                source=body[a+1:b-1]
                if source in mapping:
                    target=mapping[source]
                    if not ini.valid(source,target) or catalog.assess(source,target) is not None:raise ValueError('invalid emote label')
                    edits.append((a+1,b-1,target))
            for a,b,target in sorted(edits,reverse=True):body=body[:a]+target+body[b:];count+=1
            line=body+line[len(line.rstrip('\r\n')):]
        lines.append(line)
    return ''.join(lines),count
