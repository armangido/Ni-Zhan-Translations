"""Rewrite reviewed display text in the observed legendary-weapon schema."""
import re
from . import catalog, ini
Q=r'"(?:\\.|[^"\\\r\n])*"';I=r'[+-]?[0-9]+'
FIELDS=tuple('WeaponID WeaponName Quality MaxStar WeaponSource ExtAttrsDesc ExtAttrsMode'.split())

def value(field):
    pattern=Q if field in ('WeaponName','WeaponSource','ExtAttrsDesc','ExtAttrsMode') else I
    return f'(?P<name>{pattern})' if field=='WeaponName' else f'(?P<source>{pattern})' if field=='WeaponSource' else pattern
RECORD=re.compile(r'^[ \t]*\.?LegendWeaponConfig[ \t]*=[ \t]*\('
    +r'[ \t]*,[ \t]*'.join(r'[ \t]*'+field+r'[ \t]*=[ \t]*'+value(field) for field in FIELDS)
    +r'[ \t]*\)[ \t]*$',re.I)

def replace(text,names,sources):
    out=[];count=0
    for line in text.splitlines(keepends=True):
        body=line.rstrip('\r\n');ending=line[len(body):];match=RECORD.fullmatch(body);edits=[]
        if match:
            for field,approved in (('name',names),('source',sources)):
                original=match.group(field)[1:-1];target=approved.get(original)
                if target is not None and ini.valid(original,target) and catalog.assess(original,target) is None:
                    start,end=match.span(field);edits.append((start+1,end-1,target))
        for start,end,target in reversed(edits):body=body[:start]+target+body[end:];count+=1
        out.append(body+ending)
    return ''.join(out),count
