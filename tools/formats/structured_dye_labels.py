"""Rewrite reviewed dye labels in validated cosmetic records."""
import re
from . import catalog, ini
Q=r'"(?:\\.|[^"\\\r\n])*"';I=r'[+-]?[0-9]+'
FIELDS=tuple('Dye_RoleId Dye_UniqueId Dye_SuitId Dye_SuitName Dye_SlotIndex Dye_PartName Dye_Quality Dye_SuitIndex Dye_RefreshWeight'.split())

def value(field):
    pattern=Q if field in ('Dye_SuitName','Dye_PartName') else I
    return f'(?P<suit>{pattern})' if field=='Dye_SuitName' else f'(?P<part>{pattern})' if field=='Dye_PartName' else pattern
RECORD=re.compile(r'^[ \t]*\.?Dye_ItemConfigs[ \t]*=[ \t]*\('
    +r'[ \t]*,[ \t]*'.join(r'[ \t]*'+field+r'[ \t]*=[ \t]*'+value(field) for field in FIELDS)
    +r'[ \t]*\)[ \t]*$',re.I)

def replace(text,suits,parts):
    out=[];count=0
    for line in text.splitlines(keepends=True):
        body=line.rstrip('\r\n');ending=line[len(body):];match=RECORD.fullmatch(body);edits=[]
        if match:
            for field,approved in (('suit',suits),('part',parts)):
                source=match.group(field)[1:-1];target=approved.get(source)
                if target is not None and ini.valid(source,target) and catalog.assess(source,target) is None:
                    start,end=match.span(field);edits.append((start+1,end-1,target))
        for start,end,target in reversed(edits):body=body[:start]+target+body[end:];count+=1
        out.append(body+ending)
    return ''.join(out),count
