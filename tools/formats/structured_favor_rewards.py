"""Replace reviewed descriptions in observed nested favor reward records."""
import re
from . import ini
I=r'[+-]?[0-9]+'
Q=r'"(?:\\.|[^"\\\r\n])*"'
A=r'\([ \t]*(?:'+I+r'(?:[ \t]*,[ \t]*'+I+r')*)?[ \t]*\)'
FIELDS=(('FavorLevelId',I),('FavorStageId',I),('FavorStageName',Q),('FavorStageLevel',I),('FavorExp',I),('ItemId',I),('ItemName',Q),('ItemDescribe',f'(?P<description>{Q})'),('ItemType',I),('ItemPeriod',I),('ItemCount',I),('BreakthroughCostItem',A),('BreakthroughCostItemCount',A))
RECORD=re.compile(r'^[ \t]*RoleLevelInfoConfig[ \t]*=[ \t]*\([ \t]*FavorRoleId[ \t]*=[ \t]*'+I
    +r'[ \t]*,[ \t]*LevelRewardInfo[ \t]*=[ \t]*\('
    +r'[ \t]*,[ \t]*'.join(r'[ \t]*'+n+r'[ \t]*=[ \t]*'+p for n,p in FIELDS)+r'[ \t]*\)[ \t]*\)[ \t]*$')

def replace(text,approved):
    result=[];changed=0
    for line in text.splitlines(keepends=True):
        body=line.rstrip('\r\n');ending=line[len(body):];match=RECORD.fullmatch(body)
        if match:
            src=match.group('description')[1:-1];target=approved.get(src)
            if target is not None and ini.valid(src,target):
                a,b=match.span('description');body=body[:a+1]+target+body[b-1:];changed+=1
        result.append(body+ending)
    return ''.join(result),changed
