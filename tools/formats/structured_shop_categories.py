"""Translate shop category labels in validated nested category records."""
import re
from formats import ini,catalog
Q=r'"(?:\\.|[^"\\])*"';N=r'-?\d+';W=r'\s*';E=W+r'='+W;C=W+r','+W
THIRD=r'\(\s*Type'+E+N+C+r'Name'+E+Q+W+r'\)'
SECOND=r'\(\s*Type'+E+N+C+r'Name'+E+Q+r'(?:'+C+r'ThirdClassifyArray'+E+r'\('+W+THIRD+r'(?:'+C+THIRD+r')*'+W+r'\))?'+W+r'\)'
RECORD=re.compile(r'ShopClassifyArray'+E+r'\('+W+r'Type'+E+N+C+r'Name'+E+Q+r'(?:'+C+r'SecondClassifyArray'+E+r'\('+W+r'(?:'+SECOND+r'(?:'+C+SECOND+r')*)?'+W+r'\))?'+W+r'\)')
NAME=re.compile(r'\bName'+E+r'(?P<name>'+Q+r')')
def replace(text,mapping):
    lines=[];count=0
    for line in text.splitlines(keepends=True):
        body=line.rstrip('\r\n');edits=[]
        if RECORD.fullmatch(body):
            for m in NAME.finditer(body):
                a,b=m.span('name');source=body[a+1:b-1]
                if source in mapping:
                    target=mapping[source]
                    if not ini.valid(source,target) or catalog.assess(source,target) is not None:raise ValueError('invalid shop category')
                    edits.append((a+1,b-1,target))
            for a,b,target in sorted(edits,reverse=True):body=body[:a]+target+body[b:];count+=1
            line=body+line[len(line.rstrip('\r\n')):]
        lines.append(line)
    return ''.join(lines),count
