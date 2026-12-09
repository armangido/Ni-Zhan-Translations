"""Replace reviewed hero and device skill descriptions in observed schemas."""
import re
from . import ini
I=r'[+-]?[0-9]+'
N=r'[+-]?[0-9]+(?:\.[0-9]+)?'
Q=r'"(?:\\.|[^"\\\r\n])*"'
def make(key,fields):
    return re.compile(r'^[ \t]*'+key+r'[ \t]*=[ \t]*\('
        +r'[ \t]*,[ \t]*'.join(r'[ \t]*'+n+r'[ \t]*=[ \t]*'+(f'(?P<description>{p})' if n=='SkillDescription' else p) for n,p in fields)+r'[ \t]*\)[ \t]*$')
BASE=(('HeroId',I),('Name',Q),('MaxLevel',I),('Space',Q),('Time',N))
RECORDS=(make('TGATDGrowSystemHeroDataArray',BASE+(('OccupationType',Q),('SkillDescription',Q))),
         make('TGATDDeviceGunDataArray',BASE+(('IsDeployable',I),('SkillDescription',Q))))

def replace(text,approved):
    result=[];changed=0
    for line in text.splitlines(keepends=True):
        body=line.rstrip('\r\n');ending=line[len(body):];match=next((m for p in RECORDS if (m:=p.fullmatch(body))),None)
        if match:
            src=match.group('description')[1:-1];target=approved.get(src)
            if target is not None and ini.valid(src,target):
                a,b=match.span('description');body=body[:a+1]+target+body[b-1:];changed+=1
        result.append(body+ending)
    return ''.join(result),changed
