"""Translate rank display names only in recognized rank records."""
import re
from formats import ini,catalog
Q=r'"(?:\\.|[^"\\])*"'; N=r'-?\d+'; L=r'\(\s*(?:'+N+r'(?:\s*,\s*'+N+r')*)?\s*\)'; W=r'\s*'
RECORD=re.compile(r'RankDatas'+W+r'='+W+r'\(Level'+W+r'='+W+N+r','+W+r'RankName'+W+r'='+W+r'(?P<name>'+Q+r'),'+W+r'ExpValue'+W+r'='+W+N+r','+W+r'Node'+W+r'='+W+Q+r','+W+r'Skill'+W+r'='+W+Q+r','+W+r'CommodityIDList'+W+r'='+W+L+r','+W+r'ItemIDList'+W+r'='+W+L+r'\)')
def replace(text,mapping):
    lines=[];count=0
    for line in text.splitlines(keepends=True):
        body=line.rstrip('\r\n');m=RECORD.fullmatch(body)
        if m:
            a,b=m.span('name');src=body[a+1:b-1]
            if src in mapping:
                target=mapping[src]
                if not ini.valid(src,target) or catalog.assess(src,target) is not None:raise ValueError('invalid rank name')
                line=body[:a+1]+target+body[b-1:]+line[len(body):];count+=1
        lines.append(line)
    return ''.join(lines),count
