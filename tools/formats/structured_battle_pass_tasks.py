"""Translate reviewed battle-pass task descriptions, preserving placeholders."""
import re
from formats import ini,catalog
Q=r'"(?:\\.|[^"\\])*"';N=r'-?\d+';W=r'\s*';E=W+r'='+W
RECORD=re.compile(r'BattlePassTaskDescriptionMaps'+E+r'\(TaskID'+E+N+r','+W+r'TaskType'+E+N+r','+W+r'GoBtnType'+E+N+r','+W+r'TaskDescription'+E+r'(?P<description>'+Q+r')\)')
def replace(text,mapping):
    lines=[];count=0
    for line in text.splitlines(keepends=True):
        body=line.rstrip('\r\n');m=RECORD.fullmatch(body)
        if m:
            a,b=m.span('description');src=body[a+1:b-1]
            if src in mapping:
                target=mapping[src]
                if not ini.valid(src,target) or catalog.assess(src,target) is not None or src.count('value1')!=target.count('value1'):raise ValueError('invalid battle-pass task')
                line=body[:a+1]+target+body[b-1:]+line[len(body):];count+=1
        lines.append(line)
    return ''.join(lines),count
