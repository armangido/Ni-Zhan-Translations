"""Rewrite reviewed season-entry descriptions in the observed record schema."""
import re
from . import catalog, ini

Q=r'"(?:\\.|[^"\\\r\n])*"'
I=r'[+-]?[0-9]+'
RECORD=re.compile(r'^[ \t]*\.?EntryListConfig[ \t]*=[ \t]*\([ \t]*EntryId[ \t]*=[ \t]*'+I
    +r'[ \t]*,[ \t]*EntryDesc[ \t]*=[ \t]*(?P<description>'+Q+r')'
    +r'[ \t]*,[ \t]*EntryName[ \t]*=[ \t]*'+Q
    +r'[ \t]*,[ \t]*EntryNumType1[ \t]*=[ \t]*'+I
    +r'[ \t]*,[ \t]*EntryNumType2[ \t]*=[ \t]*'+I+r'[ \t]*\)[ \t]*$',re.I)

def replace(text, approved):
    out=[]; count=0
    for line in text.splitlines(keepends=True):
        body=line.rstrip('\r\n');ending=line[len(body):];match=RECORD.fullmatch(body)
        if match:
            source=match.group('description')[1:-1];target=approved.get(source)
            if target is not None and ini.valid(source,target) and catalog.assess(source,target) is None:
                start,end=match.span('description');body=body[:start+1]+target+body[end-1:];count+=1
        out.append(body+ending)
    return ''.join(out),count
