"""Translate reviewed descriptions in the observed guard-skill record."""
import re
from . import ini
I=r'[+-]?[0-9]+'
Q=r'"(?:\\.|[^"\\\r\n])*"'
FIELDS=(('ApocalypseGuardId',I),('ExclusiveSkillWeapon',I),('ExclusiveSkillName',Q),('ExclusiveSkillIconID',I),('ExclusiveSkillCondition',Q),('ExclusiveSkillDescription',f'(?P<exclusive>{Q})'),('SkillName',Q),('SkillIconID',I),('SkillCondition',Q),('SkillDescription',f'(?P<skill>{Q})'),('SkillGetTips',Q))
RECORD=re.compile(r'^[ \t]*ApocalypseGuardSkillList[ \t]*=[ \t]*\('
    +r'[ \t]*,[ \t]*'.join(r'[ \t]*'+n+r'[ \t]*=[ \t]*'+p for n,p in FIELDS)+r'[ \t]*\)[ \t]*$')

def replace(text,approved):
    result=[];changed=0
    for line in text.splitlines(keepends=True):
        body=line.rstrip('\r\n');ending=line[len(body):];match=RECORD.fullmatch(body);edits=[]
        if match:
            for field in ('exclusive','skill'):
                src=match.group(field)[1:-1];target=approved.get(field,{}).get(src)
                if target is not None and ini.valid(src,target):
                    a,b=match.span(field);edits.append((a+1,b-1,target))
            for a,b,target in reversed(edits):body=body[:a]+target+body[b:];changed+=1
        result.append(body+ending)
    return ''.join(result),changed
