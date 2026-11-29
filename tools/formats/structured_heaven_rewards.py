"""Translate reviewed Heaven Gate reward labels, preserving reward data."""
import re
from formats import ini,catalog
Q=r'"(?:\\.|[^"\\])*"';N=r'-?\d+';W=r'\s*';E=W+r'='+W;C=W+r','+W
RECORD=re.compile(r'HeavenConfigArray'+E+r'\(ConfigID'+E+N+C+r'GroupID'+E+N+C+r'Weight'+E+N+C+r'RewardType'+E+N+C+r'RewardItemID'+E+N+C+r'RewardName'+E+r'(?P<name>'+Q+r')'+C+r'RewardNum'+E+N+C+r'RewardTime'+E+N+W+r'\)')
def replace(text,mapping):
    lines=[];count=0
    for line in text.splitlines(keepends=True):
        body=line.rstrip('\r\n');m=RECORD.fullmatch(body)
        if m:
            a,b=m.span('name');source=body[a+1:b-1]
            if source in mapping:
                target=mapping[source]
                if not ini.valid(source,target) or catalog.assess(source,target) is not None:raise ValueError('invalid Heaven Gate reward')
                line=body[:a+1]+target+body[b-1:]+line[len(body):];count+=1
        lines.append(line)
    return ''.join(lines),count
