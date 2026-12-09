"""Replace skill display names in two strictly recognized record shapes."""
import re
from formats import catalog, ini
Q=r'"(?:\\.|[^"\\])*"'; N=r'-?\d+'
RECORDS=(re.compile(r'MassacreSkillList\s*=\s*\(SkillGroupId='+N+r',SkillLevel='+N+r',SkillId='+N+r',SkillName=(?P<name>'+Q+r')\)'),re.compile(r'\.TGDefNaturalSkillList\s*=\s*\(SkillId='+N+r',SkillLevel='+N+r',SkillName=(?P<name>'+Q+r'),SkillType='+N+r',PositionIn='+N+r',TalentLevel='+N+r',Belong='+N+r',bVisible='+N+r'\)'))

def replace(text,mapping,record_index):
    lines=[]; count=0
    for line in text.splitlines(keepends=True):
        body=line.rstrip('\r\n'); match=RECORDS[record_index].fullmatch(body)
        if match:
            a,b=match.span('name'); source=body[a+1:b-1]
            if source in mapping:
                target=mapping[source]
                if not ini.valid(source,target) or catalog.assess(source,target) is not None: raise ValueError('invalid skill name')
                line=body[:a+1]+target+body[b-1:]+line[len(body):]; count+=1
        lines.append(line)
    return ''.join(lines),count
