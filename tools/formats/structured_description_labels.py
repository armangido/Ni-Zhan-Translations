"""Translate help-page labels while preserving referenced content keys."""
import re
from formats import ini,catalog
Q=r'"(?:\\.|[^"\\])*"';N=r'-?\d+';W=r'\s*';E=W+r'='+W;C=W+r','+W
ITEM=r'\(Content'+E+Q+W+r'\)'
RECORD=re.compile(r'\.DescriptionMappings'+E+r'\(DecriptionType'+E+r'[A-Za-z_][A-Za-z_0-9]*'+C+r'LabelName'+E+r'(?P<label>'+Q+r')'+C+r'nRowCount'+E+N+C+r'nColumnCount'+E+N+C+r'nIconWidth'+E+N+C+r'nIconHeight'+E+N+C+r'ShowArray'+E+r'\('+W+r'(?:'+ITEM+r'(?:'+C+ITEM+r')*)?'+W+r'\)'+W+r'\)')
def replace(text,mapping):
    lines=[];count=0
    for line in text.splitlines(keepends=True):
        body=line.rstrip('\r\n');m=RECORD.fullmatch(body)
        if m:
            a,b=m.span('label');src=body[a+1:b-1]
            if src in mapping:
                target=mapping[src]
                if not ini.valid(src,target) or catalog.assess(src,target) is not None:raise ValueError('invalid help label')
                line=body[:a+1]+target+body[b-1:]+line[len(body):];count+=1
        lines.append(line)
    return ''.join(lines),count
