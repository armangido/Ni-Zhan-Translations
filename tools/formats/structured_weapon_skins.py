"""Rewrite reviewed display fields in strictly validated weapon-skin records."""
import re
from . import catalog, ini

Q = r'"(?:\\.|[^"\\\r\n])*"'
I = r'[+-]?[0-9]+'
A = r'\([ \t]*(?:' + Q + r'(?:[ \t]*,[ \t]*' + Q + r')*)?[ \t]*\)'
FIELDS = tuple('ItemName ResID1 ResID2 nSkinItemId nWeaponItemId nItemIconID nCommodityID WeaponSpecialIcon GainPathDescr ItemChineseName Description nUniversalSkinID FrameStyle BackrgroundImgId PropSkinType PropertiesDesc'.split())
STRINGS = {'ItemName', 'WeaponSpecialIcon', 'GainPathDescr', 'ItemChineseName', 'Description', 'FrameStyle'}

def field_pattern(field):
    value = Q if field in STRINGS else A if field == 'PropertiesDesc' else I
    return f'(?P<{field}>{value})' if field in ('ItemChineseName', 'Description') else value

RECORD = re.compile(r'^[ \t]*WeaponSkinItemDatas[ \t]*=[ \t]*\('
    + r'[ \t]*,[ \t]*'.join(r'[ \t]*' + name + r'[ \t]*=[ \t]*' + field_pattern(name) for name in FIELDS)
    + r'[ \t]*\)[ \t]*$', re.I)

def replace(text, names, descriptions):
    result=[]; changed=0
    for line in text.splitlines(keepends=True):
        body=line.rstrip('\r\n'); ending=line[len(body):]
        match=RECORD.fullmatch(body); edits=[]
        if match:
            for field,approved in (('ItemChineseName',names),('Description',descriptions)):
                value=match.group(field); source=value[1:-1]; target=approved.get(source)
                if target is not None and ini.valid(source,target) and catalog.assess(source,target) is None:
                    start,end=match.span(field); edits.append((start+1,end-1,target))
        for start,end,target in reversed(edits):
            body=body[:start]+target+body[end:]; changed+=1
        result.append(body+ending)
    return ''.join(result),changed
