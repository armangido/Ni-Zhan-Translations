"""Rewrite reviewed weapon-damage descriptions in validated records."""
import re
from . import catalog, ini
Q=r'"(?:\\.|[^"\\\r\n])*"';I=r'[+-]?[0-9]+';N=r'[+-]?(?:[0-9]+(?:\.[0-9]+)?|\.[0-9]+)'
FIELDS=tuple('WeaponTypes WeaponLevel FirstMaterialItemID FirstMaterialNum SecondMaterialItemID SecondMaterialNum DmgScale DmgDscrib'.split())

def value(field):
    pattern=Q if field in ('WeaponTypes','DmgDscrib') else N if field=='DmgScale' else I
    return f'(?P<description>{pattern})' if field=='DmgDscrib' else pattern
RECORD=re.compile(r'^[ \t]*\.?WeaponDmgInfo[ \t]*=[ \t]*\('
    +r'[ \t]*,[ \t]*'.join(r'[ \t]*'+field+r'[ \t]*=[ \t]*'+value(field) for field in FIELDS)
    +r'[ \t]*\)[ \t]*$',re.I)

def replace(text,approved):
    out=[];count=0
    for line in text.splitlines(keepends=True):
        body=line.rstrip('\r\n');ending=line[len(body):];match=RECORD.fullmatch(body)
        if match:
            source=match.group('description')[1:-1];target=approved.get(source)
            if target is not None and ini.valid(source,target) and catalog.assess(source,target) is None:
                start,end=match.span('description');body=body[:start+1]+target+body[end-1:];count+=1
        out.append(body+ending)
    return ''.join(out),count
