"""Translate reviewed store descriptions in the observed commodity schema."""
import re
from . import ini

Q = r'"(?:\\.|[^"\\\r\n])*"'
I = r'[+-]?[0-9]+'
B = r'(?:true|false)'
A = r'\([ \t]*(?:(?:'+I+'|'+B+r')(?:[ \t]*,[ \t]*(?:'+I+'|'+B+r'))*)?[ \t]*\)'
FIELDS = tuple('nCommodityID nGroupID IconID sItemName nSaleTag ItemOnSaleDate ItemOnSaleTime ItemRecallDate ItemRecallTime CustomIdentify sCommodityType MPReplaceNZArray nPriceArray nAvailPreiodArray PeriodArrayForSuite nMemberRebate nCommonRebate nSaleType nSaleSubType nThreeLevelType nSaleThirdType nItemIDArray nItemLocation nBuyGrade nBuyLimitedNum SpecialCommodityType bIsPackage bGiveAndAskable bCartAdded bGoodsAdded bStackProp bCanTryWeapon ShowURL bShowCommodity bDisplayCommodity nOriginalPrice sItemGetPath sItemDescription bFestival bTeamCommodity RecommandCommodityArray bCanUpgradeToPermanent PermanentMeasuredTime PermanentMeasuredPrice PermanentMeasuredItemId bDisableUseDiscountCard bGroupCommodity MoneyType ConsumeType MaxMonthTicketBuyNumPerMonth MaxBattlePassBuyNumPerSeason'.split())
STRINGS = {'sItemName','sCommodityType','ShowURL','sItemGetPath','sItemDescription'}
ARRAYS = {'MPReplaceNZArray','nPriceArray','nAvailPreiodArray','PeriodArrayForSuite','nItemIDArray','bGiveAndAskable','RecommandCommodityArray'}
BOOLS = {'bIsPackage','bCartAdded','bGoodsAdded','bStackProp','bCanTryWeapon','bShowCommodity','bDisplayCommodity','bFestival','bTeamCommodity','bCanUpgradeToPermanent','bDisableUseDiscountCard','bGroupCommodity'}
def pattern(field):
    value = Q if field in STRINGS else A if field in ARRAYS else B if field in BOOLS else I
    return f'(?P<description>{value})' if field=='sItemDescription' else f'(?P<name>{value})' if field=='sItemName' else f'(?P<path>{value})' if field=='sItemGetPath' else value
RECORD = re.compile(r'^[ \t]*RawCommodityDatas[ \t]*=[ \t]*\('
    + r'[ \t]*,[ \t]*'.join(r'[ \t]*'+name+r'[ \t]*=[ \t]*'+pattern(name) for name in FIELDS)
    + r'[ \t]*\)[ \t]*$', re.I)


def replace(text, approved):
    result = []
    changed = 0
    for line in text.splitlines(keepends=True):
        body = line.rstrip('\r\n')
        ending = line[len(body):]
        match = RECORD.fullmatch(body)
        if match:
            source = match.group('description')[1:-1]
            target = approved.get(source)
            if target is not None and ini.valid(source, target):
                start, end = match.span('description')
                body = body[:start+1]+target+body[end-1:]
                changed += 1
        result.append(body+ending)
    return ''.join(result), changed


def replace_names(text, approved):
    result = []
    changed = 0
    for line in text.splitlines(keepends=True):
        body = line.rstrip('\r\n')
        ending = line[len(body):]
        match = RECORD.fullmatch(body)
        if match:
            source = match.group('name')[1:-1]
            target = approved.get(source)
            if target is not None and ini.valid(source, target):
                start, end = match.span('name')
                body = body[:start+1]+target+body[end-1:]
                changed += 1
        result.append(body+ending)
    return ''.join(result), changed


def replace_paths(text, approved):
    result=[]; changed=0
    for line in text.splitlines(keepends=True):
        body=line.rstrip('\r\n'); ending=line[len(body):]
        match=RECORD.fullmatch(body)
        if match:
            source=match.group('path')[1:-1]; target=approved.get(source)
            if target is not None and ini.valid(source,target):
                start,end=match.span('path')
                body=body[:start+1]+target+body[end-1:]; changed+=1
        result.append(body+ending)
    return ''.join(result),changed
