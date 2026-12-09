"""Translate reviewed weapon inheritance and endless-weapon display text."""
import re
from formats import ini,catalog
Q=r'"(?:\\.|[^"\\])*"';N=r'-?\d+';W=r'\s*';E=W+r'='+W;C=r','+W
RECORDS=(re.compile(r'WeaponInheritList'+E+r'\(nItemID'+E+N+C+r'nBeInheritItemId'+E+N+C+r'nResultWeaponItemId'+E+N+C+r'nResultWeaponDesc'+E+r'(?P<text>'+Q+r')'+C+r'nProficient'+E+N+r'\)'),re.compile(r'EndlessWeaponInfoList=\(EndlessWeaponID='+N+C+r'EWIName=(?P<text>'+Q+r')'+C+r'EWILevel='+N+C+r'EWIDamageType='+N+C+r'EWIDamageValue='+N+C+r'EWIFixedDamageValue='+N+r'\)'))
def replace(text,mapping,index):
    lines=[];count=0
    for line in text.splitlines(keepends=True):
        body=line.rstrip('\r\n');m=RECORDS[index].fullmatch(body)
        if m:
            a,b=m.span('text');source=body[a+1:b-1]
            if source in mapping:
                target=mapping[source]
                if not ini.valid(source,target) or catalog.assess(source,target) is not None:raise ValueError('invalid weapon label')
                line=body[:a+1]+target+body[b-1:]+line[len(body):];count+=1
        lines.append(line)
    return ''.join(lines),count
