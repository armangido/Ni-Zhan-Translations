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

PET_RECORD=make('SwallowPetMaps',(('HostPetItemID',I),('IconPath',Q),('PetItemID',I),('Description',Q),('Param1',N),('Param2',N),('StrengthenParam1',N),('StrengthenParam2',N),('MainWeaponItemIDMaps',r'\([ \t]*(?:'+I+r'(?:[ \t]*,[ \t]*'+I+r')*)?[ \t]*\)')))

TALENT_RECORD=re.compile(
    r'^[ \t]*\.?TGMassacreTalentList[ \t]*=[ \t]*\('
    + r'[ \t]*,[ \t]*'.join(
        r'[ \t]*'+name+r'[ \t]*=[ \t]*'+pattern
        for name,pattern in (
            ('nTalentID',I),('nGunType',I),('nItemID',I),('nTalentType',I),
            ('nTalentLevel',I),('nSubTalentLevel',I),('nTalentName',Q),
            ('nTalentDescription',r'(?P<description>'+Q+r')')))
    + r'[ \t]*\)[ \t]*$')

def replace_talent(text,approved):
    result=[]; changed=0
    for line in text.splitlines(keepends=True):
        body=line.rstrip('\r\n'); ending=line[len(body):]
        match=TALENT_RECORD.fullmatch(body)
        if match:
            source=match.group('description')[1:-1]; target=approved.get(source)
            if target is not None and ini.valid(source,target):
                start,end=match.span('description')
                body=body[:start+1]+target+body[end-1:]; changed+=1
        result.append(body+ending)
    return ''.join(result),changed

def trap_record(key,allow_array):
    fields=(('ToolId',I),('ToolName',r'(?P<name>'+Q+r')'),('ToolDescription',r'(?P<description>'+Q+r')'),
            ('GainPath',Q),('TechnologyPoint',I),('UpdateMaxTime',I),
            ('QuickFinishCost',I),('PiecesId',I))
    body=r'[ \t]*,[ \t]*'.join(r'[ \t]*'+name+r'[ \t]*=[ \t]*'+pattern for name,pattern in fields)
    if allow_array:
        body+=r'(?:[ \t]*,[ \t]*ExToolArray[ \t]*=[ \t]*\([ \t]*(?:'+I+r'(?:[ \t]*,[ \t]*'+I+r')*)?[ \t]*\))?'
    return re.compile(r'^[ \t]*\.?'+key+r'[ \t]*=[ \t]*\('+body+r'[ \t]*\)[ \t]*$')

TRAP_RECORDS=(trap_record('TGATDGrowSystemDataArray',True),trap_record('TGATDGrowSystemDataArrayEx',False))

def replace_trap(text,approved,name_approved=None):
    result=[]; changed=0
    for line in text.splitlines(keepends=True):
        body=line.rstrip('\r\n'); ending=line[len(body):]
        match=next((m for pattern in TRAP_RECORDS if (m:=pattern.fullmatch(body))),None)
        if match:
            for field,mappings in (('description',approved),('name',name_approved)):
                if mappings is None: continue
                source=match.group(field)[1:-1]; target=mappings.get(source)
                if target is not None and ini.valid(source,target):
                    start,end=match.span(field)
                    body=body[:start+1]+target+body[end-1:]; changed+=1
        result.append(body+ending)
    return ''.join(result),changed

SEASON_TASK_RECORD=re.compile(
    r'^[ \t]*\.?SeasonTaskDescriptionMaps[ \t]*=[ \t]*\('
    r'[ \t]*TaskID[ \t]*=[ \t]*'+I+r'[ \t]*,[ \t]*'
    r'GroupID[ \t]*=[ \t]*'+I+r'[ \t]*,[ \t]*'
    r'TaskDescription[ \t]*=[ \t]*(?P<description>'+Q+r')[ \t]*,[ \t]*'
    r'GoBtnType[ \t]*=[ \t]*'+I+r'[ \t]*\)[ \t]*$')
SEASON_DYNAMIC=re.compile(r'(?<![A-Za-z0-9_])value[0-9]+(?![A-Za-z0-9_])')

def replace_season_task(text,approved):
    result=[]; changed=0
    for line in text.splitlines(keepends=True):
        body=line.rstrip('\r\n'); ending=line[len(body):]
        match=SEASON_TASK_RECORD.fullmatch(body)
        if match:
            source=match.group('description')[1:-1]; target=approved.get(source)
            if (target is not None and ini.valid(source,target)
                    and SEASON_DYNAMIC.findall(source)==SEASON_DYNAMIC.findall(target)):
                start,end=match.span('description')
                body=body[:start+1]+target+body[end-1:]; changed+=1
        result.append(body+ending)
    return ''.join(result),changed

def replace(text,approved,include_pet=False):
    result=[]; changed=0
    for line in text.splitlines(keepends=True):
        body=line.rstrip('\r\n'); ending=line[len(body):]
        match=next((m for pattern in (RECORDS+(PET_RECORD,) if include_pet else RECORDS) if (m:=pattern.fullmatch(body))),None)
        if match:
            source=match.group('description')[1:-1]; target=approved.get(source)
            if target is not None and ini.valid(source,target):
                start,end=match.span('description')
                body=body[:start+1]+target+body[end-1:]; changed+=1
        result.append(body+ending)
    return ''.join(result),changed
