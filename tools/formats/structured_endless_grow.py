"""Rewrite reviewed Endless upgrade text in strictly validated records."""
import re
from . import catalog, ini
Q=r'"(?:\\.|[^"\\\r\n])*"'
I=r'[+-]?[0-9]+'
N=r'[+-]?(?:[0-9]+(?:\.[0-9]+)?|\.[0-9]+)'
A=r'\([ \t]*(?:'+N+r'(?:[ \t]*,[ \t]*'+N+r')*)?[ \t]*\)'
FIELDS=tuple('EndlessGrowID EndlessGrowName EndlessGrowDesc EndlessGrowOrder EndlessGrowLevel EndlessGrowValueList UpgradeConsumeID UpgradeConsumeNum'.split())

def value(field):
    pattern=Q if field in ('EndlessGrowName','EndlessGrowDesc') else A if field=='EndlessGrowValueList' else I
    return f'(?P<name>{pattern})' if field=='EndlessGrowName' else f'(?P<description>{pattern})' if field=='EndlessGrowDesc' else pattern
RECORD=re.compile(r'^[ \t]*\.?EndlessGrowCfg[ \t]*=[ \t]*\('
    +r'[ \t]*,[ \t]*'.join(r'[ \t]*'+field+r'[ \t]*=[ \t]*'+value(field) for field in FIELDS)
    +r'[ \t]*\)[ \t]*$',re.I)

def replace(text,names,descriptions):
    out=[];count=0
    for line in text.splitlines(keepends=True):
        body=line.rstrip('\r\n');ending=line[len(body):];match=RECORD.fullmatch(body);edits=[]
        if match:
            for field,approved in (('name',names),('description',descriptions)):
                source=match.group(field)[1:-1];target=approved.get(source)
                if target is not None and ini.valid(source,target) and catalog.assess(source,target) is None:
                    start,end=match.span(field);edits.append((start+1,end-1,target))
        for start,end,target in reversed(edits):body=body[:start]+target+body[end:];count+=1
        out.append(body+ending)
    return ''.join(out),count
