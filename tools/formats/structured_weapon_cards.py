"""Replace reviewed weapon-card display fields, retaining gameplay metadata."""
import re
from formats import ini,catalog
Q=r'"(?:\\.|[^"\\])*"';N=r'-?\d+'
MARKUP=re.compile(r'#[0-9A-F]{6}|#End|#CD\d+s')
RECORD=re.compile(r'WeaponCardArray=\(WeaponCardID='+N+r',WeaponCardName=(?P<name>'+Q+r'),WeaponCardValidStage='+N+r',WeaponCardQuality='+N+r',WeaponCardChain1='+N+r',WeaponCardChain2='+N+r',WeaponCardChain3='+N+r',WeaponCardBuyPrice='+N+r',WeaponCardSellPrice='+N+r',WeaponCardDescribe=(?P<description>'+Q+r'),WeaponCardDescribe2=(?P<description2>'+Q+r'),WeaponCardisMax='+N+r',WeaponCardLevelUpCost='+N+r'\)')
def replace(text,names,descriptions):
    lines=[];count=0
    for line in text.splitlines(keepends=True):
        body=line.rstrip('\r\n');m=RECORD.fullmatch(body);edits=[]
        if m:
            for field,mapping in (('name',names),('description',descriptions),('description2',descriptions)):
                a,b=m.span(field);src=body[a+1:b-1]
                if src in mapping:
                    target=mapping[src]
                    if not ini.valid(src,target) or catalog.assess(src,target) is not None or MARKUP.findall(src)!=MARKUP.findall(target):raise ValueError('invalid weapon card text')
                    edits.append((a+1,b-1,target))
            for a,b,target in sorted(edits,reverse=True):body=body[:a]+target+body[b:];count+=1
            line=body+line[len(line.rstrip('\r\n')):]
        lines.append(line)
    return ''.join(lines),count
