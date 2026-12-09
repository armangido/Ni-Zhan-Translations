"""Rewrite reviewed descriptions in the observed armor-chip record schema."""
import re
from . import catalog, ini
Q=r'"(?:\\.|[^"\\\r\n])*"'
I=r'[+-]?[0-9]+'
N=r'[+-]?(?:[0-9]+(?:\.[0-9]+)?|\.[0-9]+)'
FIELDS=tuple('MecaChipsID MecaChipsName MecaChipsType MecaChipsSecondType MecaChipsIconId MecaChipsBGColor MecaICONSuperURL MecaICONTipsURL ChipDisInfosStr ChipWordDisStr DefaultNoSuitValue'.split())
STRINGS={'MecaChipsName','MecaChipsType','MecaChipsSecondType','MecaChipsBGColor','MecaICONSuperURL','MecaICONTipsURL','ChipDisInfosStr','ChipWordDisStr'}

def value(field):
    pattern=Q if field in STRINGS else N if field=='DefaultNoSuitValue' else I
    return f'(?P<description>{pattern})' if field=='ChipDisInfosStr' else f'(?P<stats>{pattern})' if field=='ChipWordDisStr' else f'(?P<name>{pattern})' if field=='MecaChipsName' else pattern
RECORD=re.compile(r'^[ \t]*\.?MecaWarFramClientChipsInfoList[ \t]*=[ \t]*\('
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


def replace_stats(text,approved):
    out=[];count=0
    for line in text.splitlines(keepends=True):
        body=line.rstrip('\r\n');ending=line[len(body):];match=RECORD.fullmatch(body)
        if match:
            source=match.group('stats')[1:-1];target=approved.get(source)
            if target is not None and ini.valid(source,target) and catalog.assess(source,target) is None:
                start,end=match.span('stats');body=body[:start+1]+target+body[end-1:];count+=1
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
