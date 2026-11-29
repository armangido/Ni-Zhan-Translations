"""Rewrite reviewed display text in validated armor-chip stat reference records."""
import re
from . import catalog, ini
Q=r'"(?:\\.|[^"\\\r\n])*"'
I=r'[+-]?[0-9]+'
FIELDS=tuple('MecaChipWordID MecaChipWordDiscibtion MecaChipWordType MecaSkillChipWordDiscib MecaChipForWarFameMecaID WarFameMecaSkillSlotID'.split())

def value(field):
    pattern=Q if field in ('MecaChipWordDiscibtion','MecaSkillChipWordDiscib') else I
    return f'(?P<label>{pattern})' if field=='MecaChipWordDiscibtion' else f'(?P<description>{pattern})' if field=='MecaSkillChipWordDiscib' else pattern
RECORD=re.compile(r'^[ \t]*\.?MecaWarFramClientChipsWordValueInfoList[ \t]*=[ \t]*\('
    +r'[ \t]*,[ \t]*'.join(r'[ \t]*'+field+r'[ \t]*=[ \t]*'+value(field) for field in FIELDS)
    +r'[ \t]*\)[ \t]*$',re.I)

def replace(text,approved,field='label'):
    if field not in ('label','description'): raise ValueError('unsupported armor-chip field')
    out=[];count=0
    for line in text.splitlines(keepends=True):
        body=line.rstrip('\r\n');ending=line[len(body):];match=RECORD.fullmatch(body)
        if match:
            source=match.group(field)[1:-1];target=approved.get(source)
            if target is not None and ini.valid(source,target) and catalog.assess(source,target) is None:
                start,end=match.span(field);body=body[:start+1]+target+body[end-1:];count+=1
        out.append(body+ending)
    return ''.join(out),count
