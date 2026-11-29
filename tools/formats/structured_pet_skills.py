"""Translate reviewed pet skill descriptions in observed awake-skill records."""
import re
from . import ini

I=r'[+-]?[0-9]+'
N=r'[+-]?[0-9]+(?:\.[0-9]+)?'
Q=r'"(?:\\.|[^"\\\r\n])*"'
A=r'\([ \t]*(?:'+I+r'(?:[ \t]*,[ \t]*'+I+r')*)?[ \t]*\)'
COMMON=(('PetIndex',I),('PetSkillId',I),('PetSkillImgIconId',I),('PetSkillBelong',I))
def make(key,fields):
    return re.compile(r'^[ \t]*'+key+r'[ \t]*=[ \t]*\('
        +r'[ \t]*,[ \t]*'.join(r'[ \t]*'+n+r'[ \t]*=[ \t]*'+(f'(?P<description>{p})' if n=='PetSkillDesc' else f'(?P<name>{p})' if n=='PetSkillName' else p) for n,p in fields)+r'[ \t]*\)[ \t]*$')
INLAID=(('PetIndex',I),('PetSkillQuality',I))+COMMON[1:]+(('PetLocation',Q),('PetSkillName',Q),('PetSkillDesc',Q),('PetSkillDescNum',I),('PetSkillDescType',A),('PetSellId',I),('PetSellNum',I),('PetSkillIsActive',I))
AWAKE=(('PetIndex',I),('PetQuality',I))+COMMON[1:]+(('PetLocation',I),('PetSkillName',Q),('PetSkillDesc',Q),('PetSkillDescNum',I),('PetSkillDescType',A),('PetSkillIsAwake',I),('PetSkillIsActive',I),('PetPreSkillNum',I),('PetPreSkillId',A),('PetSkillMaxLevel',I),('PetSkillConsumId',I),('PetSkillConsumIconId',I),('PetAnother',I),('PetAnotherEffect',N),('PetAnotherDiscountNum',A),('PetIsGraduate',I),('PetSkillIsweapon',I),('PetSkillweaponAddition',N),('PetSkillweaponMaxLevel',I),('PetSkillConsumNum',A),('PetSkillweaponConsumNum',A))
RECORDS=(make('PetAwakeInlaidSkillConfig',INLAID),make('PetAwakeSkillConfig',AWAKE))

def replace(text,approved):
    result=[];changed=0
    for line in text.splitlines(keepends=True):
        body=line.rstrip('\r\n');ending=line[len(body):]
        match=next((m for p in RECORDS if (m:=p.fullmatch(body))),None)
        if match:
            src=match.group('description')[1:-1];target=approved.get(src)
            if target is not None and ini.valid(src,target):
                a,b=match.span('description');body=body[:a+1]+target+body[b-1:];changed+=1
        result.append(body+ending)
    return ''.join(result),changed


def replace_names(text,approved):
    from . import catalog
    result=[];changed=0
    for line in text.splitlines(keepends=True):
        body=line.rstrip('\r\n');ending=line[len(body):]
        match=next((m for p in RECORDS if (m:=p.fullmatch(body))),None)
        if match:
            src=match.group('name')[1:-1];target=approved.get(src)
            if target is not None and ini.valid(src,target) and catalog.assess(src,target) is None:
                a,b=match.span('name');body=body[:a+1]+target+body[b-1:];changed+=1
        result.append(body+ending)
    return ''.join(result),changed
