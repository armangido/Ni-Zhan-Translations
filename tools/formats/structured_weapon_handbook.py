"""Translate reviewed handbook labels in validated nested records."""
import re
from formats import ini,catalog
Q=r'"(?:\\.|[^"\\])*"';N=r'-?\d+';W=r'\s*';E=W+r'='+W;C=W+r','+W
NUMBERS=r'\('+W+r'(?:'+N+r'(?:'+C+N+r')*)?'+W+r'\)'
ATTR=r'\(AttrDesc'+E+Q+C+r'AttrValue'+E+N+C+r'GameModeType'+E+Q+C+r'AttrValueType'+E+N+W+r'\)'
MINI=r'\(HandbookID'+E+N+C+r'HandbookMiniID'+E+N+C+r'WeaponNum'+E+N+C+r'StarLevel'+E+N+C+r'AttrbuiteList'+E+r'\('+W+r'(?:'+ATTR+r'(?:'+C+ATTR+r')*)?'+W+r'\)'+W+r'\)'
RECORD=re.compile(r'WeaponHandbookConfig'+E+r'\(HandbookID'+E+N+C+r'HandbookName'+E+Q+C+r'HandbookInfo'+E+Q+C+r'WeaponNum'+E+N+C+r'WeaponList'+E+NUMBERS+C+r'AttrList'+E+r'\('+W+r'(?:'+MINI+r'(?:'+C+MINI+r')*)?'+W+r'\)'+W+r'\)')
FIELD=re.compile(r'\b(?P<key>HandbookName|HandbookInfo|AttrDesc)'+E+r'(?P<value>'+Q+r')')
def replace(text,mapping):
    lines=[];count=0
    for line in text.splitlines(keepends=True):
        body=line.rstrip('\r\n');edits=[]
        if RECORD.fullmatch(body):
            for m in FIELD.finditer(body):
                a,b=m.span('value');src=body[a+1:b-1];target=mapping.get(m.group('key'),{}).get(src)
                if target is not None:
                    if not ini.valid(src,target) or catalog.assess(src,target) is not None:raise ValueError('invalid handbook label')
                    edits.append((a+1,b-1,target))
            for a,b,target in sorted(edits,reverse=True):body=body[:a]+target+body[b:];count+=1
            line=body+line[len(line.rstrip('\r\n')):]
        lines.append(line)
    return ''.join(lines),count
