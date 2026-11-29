"""Rewrite reviewed elemental labels in validated Abyss map records."""
import re
from . import catalog, ini
Q=r'"(?:\\.|[^"\\\r\n])*"';I=r'[+-]?[0-9]+'
FIELDS=tuple('NowMapID RMEL_BossID RMEL_BossName ElementalID ElementalName ElementalEffect ElementalDefenseNum ElementalDamageNum EMShieldText1 EMShieldText2 EMShieldText3 EMShieldText4'.split())
STRINGS={'RMEL_BossName','ElementalName','ElementalEffect','EMShieldText1','EMShieldText2','EMShieldText3','EMShieldText4'}

def value(field):
    pattern=Q if field in STRINGS else I
    return f'(?P<name>{pattern})' if field=='ElementalName' else f'(?P<effect>{pattern})' if field=='ElementalEffect' else pattern
RECORD=re.compile(r'^[ \t]*\.?RougeMapElementa[ \t]*=[ \t]*\('
    +r'[ \t]*,[ \t]*'.join(r'[ \t]*'+field+r'[ \t]*=[ \t]*'+value(field) for field in FIELDS)
    +r'[ \t]*\)[ \t]*$',re.I)

def replace(text,names,effects):
    out=[];count=0
    for line in text.splitlines(keepends=True):
        body=line.rstrip('\r\n');ending=line[len(body):];match=RECORD.fullmatch(body);edits=[]
        if match:
            for field,approved in (('name',names),('effect',effects)):
                source=match.group(field)[1:-1];target=approved.get(source)
                if target is not None and ini.valid(source,target) and catalog.assess(source,target) is None:
                    start,end=match.span(field);edits.append((start+1,end-1,target))
        for start,end,target in reversed(edits):body=body[:start]+target+body[end:];count+=1
        out.append(body+ending)
    return ''.join(out),count
