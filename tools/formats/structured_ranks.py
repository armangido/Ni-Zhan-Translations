"""Translate only reviewed names in the observed five-field UI rank schema."""
import re
from . import ini

Q=r'"(?:\\.|[^"\\\r\n])*"'
I=r'[+-]?[0-9]+'
RECORD=re.compile(
    r'^[ \t]*\.RankInfo[ \t]*=[ \t]*\([ \t]*Name[ \t]*=[ \t]*(?P<name>'+Q+r')'
    r'[ \t]*,[ \t]*Exp[ \t]*=[ \t]*'+I+
    r'[ \t]*,[ \t]*Node[ \t]*=[ \t]*'+Q+
    r'[ \t]*,[ \t]*Skill[ \t]*=[ \t]*'+Q+
    r'[ \t]*,[ \t]*Level[ \t]*=[ \t]*'+I+r'[ \t]*\)[ \t]*$'
)

def replace(text,approved):
    lines=[]; changed=0
    for line in text.splitlines(keepends=True):
        body=line.rstrip('\r\n'); ending=line[len(body):]
        match=RECORD.fullmatch(body)
        if match:
            source=match.group('name')[1:-1]; target=approved.get(source)
            if target is not None and ini.valid(source,target):
                start,end=match.span('name')
                body=body[:start+1]+target+body[end-1:]; changed+=1
        lines.append(body+ending)
    return ''.join(lines),changed
