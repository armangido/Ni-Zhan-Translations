"""Rewrite reviewed hints in validated fragment-reward records."""
import re
from . import catalog, ini
Q=r'"(?:\\.|[^"\\\r\n])*"'
I=r'[+-]?[0-9]+'
B=r'(?:true|false)'
FIELDS=tuple('FragmentType FragmentPropId FragmentCommodityId FragmentNeedNum bCanBuy AwardPropName AwardPropId FragmentExchangeChance AwardPropDuration AwardPropNum IsBroadcast FragmentTips'.split())

def value(field):
    pattern=Q if field in ('FragmentType','AwardPropName','FragmentTips') else B if field=='bCanBuy' else I
    return f'(?P<hint>{pattern})' if field=='FragmentTips' else pattern
RECORD=re.compile(r'^[ \t]*\.?BestFragmentDatas[ \t]*=[ \t]*\('
    +r'[ \t]*,[ \t]*'.join(r'[ \t]*'+field+r'[ \t]*=[ \t]*'+value(field) for field in FIELDS)
    +r'[ \t]*\)[ \t]*$',re.I)

def replace(text,approved):
    out=[];count=0
    for line in text.splitlines(keepends=True):
        body=line.rstrip('\r\n');ending=line[len(body):];match=RECORD.fullmatch(body)
        if match:
            source=match.group('hint')[1:-1];target=approved.get(source)
            if target is not None and ini.valid(source,target) and catalog.assess(source,target) is None:
                start,end=match.span('hint');body=body[:start+1]+target+body[end-1:];count+=1
        out.append(body+ending)
    return ''.join(out),count
