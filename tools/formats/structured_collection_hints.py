"""Rewrite reviewed hints within the observed collection record schema."""
import re
from . import catalog, ini
Q=r'"(?:\\.|[^"\\\r\n])*"'
I=r'[+-]?[0-9]+'
WS=r'[ \t]*'

def integer(name): return WS+name+WS+'='+WS+I

def quoted(name,group=None):
    value=f'(?P<{group}>{Q})' if group else Q
    return WS+name+WS+'='+WS+value

SEP=WS+','+WS
inner=SEP.join((integer('ComeFromType'),integer('JumpToTab'),quoted('WebAddress'),quoted('TipsMessage','hint'),integer('ItemShopId')))
reward=SEP.join((integer('RewardExp'),integer('RewardItemId')))
fields=(integer('ItemYears'),integer('ItemId'),integer('ItemType'),integer('MapId'),WS+'ItemComeFromInfo'+WS+'='+WS+r'\('+inner+WS+r'\)',WS+'ItemRewardInfo'+WS+'='+WS+r'\('+reward+WS+r'\)')
RECORD=re.compile(r'^[ \t]*\.?ItemCollectionInfoConfigArray[ \t]*=[ \t]*\('+SEP.join(fields)+WS+r'\)[ \t]*$',re.I)

def replace(text, approved):
    out=[];count=0
    for line in text.splitlines(keepends=True):
        body=line.rstrip('\r\n');ending=line[len(body):];match=RECORD.fullmatch(body)
        if match:
            source=match.group('hint')[1:-1];target=approved.get(source)
            if target is not None and ini.valid(source,target) and catalog.assess(source,target) is None:
                start,end=match.span('hint');body=body[:start+1]+target+body[end-1:];count+=1
        out.append(body+ending)
    return ''.join(out),count
