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
            ('nTalentLevel',I),('nSubTalentLevel',I),('nTalentName',r'(?P<name>'+Q+r')'),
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

def replace_talent_names(text,approved):
    from . import catalog
    result=[]; changed=0
    for line in text.splitlines(keepends=True):
        body=line.rstrip('\r\n'); ending=line[len(body):]
        match=TALENT_RECORD.fullmatch(body)
        if match:
            source=match.group('name')[1:-1]; target=approved.get(source)
            if target is not None and ini.valid(source,target) and catalog.assess(source,target) is None:
                start,end=match.span('name');body=body[:start+1]+target+body[end-1:];changed+=1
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

ITEM_BASE=tuple('ItemName nItemID ResID1 ResID2 nItemIconID nRepairPrice nRepairPrice1 bDefaultItem bDroppable bCanDeleteItem bCanDonate Location ConsumeType Power Distance Speed Accuracy Weight Steady AmmoCount Description ThrowRage DurableMax ItemChineseName ProficientType bHasUniqueness bHidden MainShowType SubShowType ThirdShowType StackNum bCanUnequip nDecomPoseType EquipLevel UnlockWay_1 UnlockWay_2 ShowURL nResDataIndex bCanUpgrade bCanReBorn bCanDisassemble bCanRepay RepayUrl ATDWeaponScore bCanExchange TipsType TipsSequence AmmorDescr AdditionDescr RecModeDescr ItemLevel RoleLevel WeaponTagType ItemShowTag_1 ItemShowTag_2 ItemShowTag_3 PVPWeaponTag RelevantItemIDArray UseType bCanNewPVP FragmentExchangeUrl'.split())
ITEM_SHORT=tuple('ItemName nItemID ResID1 ResID2 bDefaultItem bDroppable bCanDonate Location ItemChineseName Description bHasUniqueness bHidden'.split())
ITEM_ORDERS={ITEM_SHORT}
for missing in ((),('ProficientType',),('ProficientType','SubShowType')):
    order=tuple(x for x in ITEM_BASE if x not in missing)
    ITEM_ORDERS.add(order)
    if 'SubShowType' not in missing:
        idx=order.index('ThrowRage')+1
        ITEM_ORDERS.add(order[:idx]+('RepairType',)+order[idx:])
ITEM_STRINGS=set('ItemName AmmoCount Description ItemChineseName ShowURL RepayUrl AmmorDescr AdditionDescr RecModeDescr FragmentExchangeUrl'.split())
ITEM_BOOLS=set('bDefaultItem bDroppable bCanDeleteItem bCanDonate bHasUniqueness bHidden bCanUnequip bCanUpgrade bCanReBorn bCanDisassemble bCanRepay bCanExchange bCanNewPVP'.split())
ITEM_HEAD=re.compile(r'^[ \t]*\.?ItemDatas[ \t]*=[ \t]*\(')
ITEM_TOKEN=re.compile(r'[ \t]*([A-Za-z_][A-Za-z0-9_]*)[ \t]*=[ \t]*('
                      +Q+r'|\([ \t]*(?:'+I+r'(?:[ \t]*,[ \t]*'+I+r')*)?[ \t]*\)|'+I+r'|true|false|(?=,))[ \t]*(,|\))',re.I)

def item_fields(body):
    head=ITEM_HEAD.match(body)
    if not head: return None
    pos=head.end(); fields=[]
    while True:
        match=ITEM_TOKEN.match(body,pos)
        if not match: return None
        name,value,separator=match.groups(); pos=match.end()
        if name in ITEM_STRINGS:
            if not value.startswith('"'): return None
        elif name in ITEM_BOOLS:
            if value.lower() not in ('true','false'): return None
        elif name=='RelevantItemIDArray':
            if not value.startswith('('): return None
        elif not (name=='ThrowRage' and value=='') and not re.fullmatch(I,value): return None
        fields.append((name,value,match.span(2)))
        if separator==')': break
    if body[pos:].strip() or tuple(x[0] for x in fields) not in ITEM_ORDERS: return None
    return fields

def replace_item(text,names,descriptions):
    from . import catalog
    result=[]; changed=0
    for line in text.splitlines(keepends=True):
        body=line.rstrip('\r\n'); ending=line[len(body):]
        fields=item_fields(body)
        edits=[]
        if fields:
            for field,value,(start,end) in fields:
                mappings=names if field=='ItemChineseName' else descriptions if field=='Description' else None
                if mappings is None: continue
                source=value[1:-1]; target=mappings.get(source)
                if target is not None and ini.valid(source,target) and catalog.assess(source,target) is None:
                    edits.append((start+1,end-1,target))
        for start,end,target in reversed(edits):
            body=body[:start]+target+body[end:]; changed+=1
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
