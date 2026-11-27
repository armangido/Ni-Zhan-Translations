"""Translate reviewed descriptions in three observed fixed UI record shapes."""
import re
from . import ini

Q=r'"(?:\\.|[^"\\\r\n])*"'
N=r'[+-]?[0-9]+(?:\.[0-9]+)?'
I=r'[+-]?[0-9]+'
def make(key,fields):
    parts=[]
    for name,pattern in fields:
        parts.append(r'[ \t]*'+name+r'[ \t]*=[ \t]*'+
                     ('(?P<description>'+pattern+')' if name=='Description' else pattern))
    return re.compile(r'^[ \t]*\.'+key+r'[ \t]*=[ \t]*\('+r'[ \t]*,[ \t]*'.join(parts)+r'[ \t]*\)[ \t]*$')

RECORDS=(
    make('WingsPhagocytosisMap',(('HostWingsItemID',I),('IconPath',Q),('WingsItemID',I),('Description',Q),('DisplayJudgeItemID',I))),
    make('SwallowAvatarMaps',(('HostAvatarItemID',I),('IconPath',Q),('AvatarItemID',I),('Description',Q),('Param1',N),('Param2',N),('StrengthenParam1',N),('StrengthenParam2',N),('MainWeaponItemIDMaps',r'\([ \t]*\)'))),
    make('SwallowMiniPetMaps',(('HostMiniPetItemID',I),('IconPath',Q),('MiniPetItemID',I),('Description',Q))),
)

def replace(text,approved):
    result=[]; changed=0
    for line in text.splitlines(keepends=True):
        body=line.rstrip('\r\n'); ending=line[len(body):]
        match=next((m for pattern in RECORDS if (m:=pattern.fullmatch(body))),None)
        if match:
            source=match.group('description')[1:-1]; target=approved.get(source)
            if target is not None and ini.valid(source,target):
                start,end=match.span('description')
                body=body[:start+1]+target+body[end-1:]; changed+=1
        result.append(body+ending)
    return ''.join(result),changed
