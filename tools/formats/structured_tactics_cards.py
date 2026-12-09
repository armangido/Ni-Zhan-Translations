"""Rewrite reviewed descriptions in the observed tactical-card schema."""
import re
from . import catalog, ini
Q=r'"(?:\\.|[^"\\\r\n])*"'
I=r'[+-]?[0-9]+'
A=r'\([ \t]*(?:'+I+r'(?:[ \t]*,[ \t]*'+I+r')*)?[ \t]*\)'
FIELDS=tuple('TacticsCardID TacticsCardName TacticsCardValidStage TacticsCardQuality TacticsCardDescribe TacticsCardBuyPrice TacticsCardSellPrice TacticsAttribute1 TacticsAttributeNum1 TacticsAttribute2 TacticsAttributeNum2 TacticsAttribute3 TacticsAttributeNum3 TacticsAttribute4 TacticsAttributeNum4 TacticsAttribute5 TacticsAttributeNum5 TacticsCardisMax TacticsCardisCanFusion TacticsCardLevelUpCost TacticsCardFusionCost TacticsCardFusionCore'.split())

def value(field):
    pattern=Q if field in ('TacticsCardName','TacticsCardDescribe') else A if field=='TacticsAttributeNum1' else I
    return f'(?P<description>{pattern})' if field=='TacticsCardDescribe' else f'(?P<name>{pattern})' if field=='TacticsCardName' else pattern
RECORD=re.compile(r'^[ \t]*\.?TacticsCardArray[ \t]*=[ \t]*\('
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


def replace_names(text,approved):
    out=[];count=0
    for line in text.splitlines(keepends=True):
        body=line.rstrip('\r\n');ending=line[len(body):];match=RECORD.fullmatch(body)
        if match:
            source=match.group('name')[1:-1];target=approved.get(source)
            if target is not None and ini.valid(source,target) and catalog.assess(source,target) is None:
                start,end=match.span('name');body=body[:start+1]+target+body[end-1:];count+=1
        out.append(body+ending)
    return ''.join(out),count
