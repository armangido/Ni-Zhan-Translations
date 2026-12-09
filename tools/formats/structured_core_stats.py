"""Replace reviewed stat descriptions in the observed three-attribute core record."""
import re
from . import ini

I=r'[+-]?[0-9]+'
N=r'[+-]?[0-9]+(?:\.[0-9]+)?'
Q=r'"(?:\\.|[^"\\\r\n])*"'
def attr(i):
    fields=(('AttributeId',I),('AttributeName',Q),('AttributeType',I),('AttributeDesc',f'(?P<description{i}>{Q})'),('AttributeValue',N))
    return r'\('+r'[ \t]*,[ \t]*'.join(r'[ \t]*'+n+r'[ \t]*=[ \t]*'+p for n,p in fields)+r'[ \t]*\)'
RECORD=re.compile(r'^[ \t]*CoreConfigInfoList[ \t]*=[ \t]*\([ \t]*CoreItemId[ \t]*=[ \t]*'+I
    +r'[ \t]*,[ \t]*ColorId[ \t]*=[ \t]*'+I+r'[ \t]*,[ \t]*AttributeNum[ \t]*=[ \t]*3'
    +r'[ \t]*,[ \t]*CoreAttrList[ \t]*=[ \t]*\([ \t]*'
    +r'[ \t]*,[ \t]*'.join(attr(i) for i in range(3))+r'[ \t]*\)[ \t]*\)[ \t]*$')

def replace(text,approved):
    result=[];changed=0
    for line in text.splitlines(keepends=True):
        body=line.rstrip('\r\n');ending=line[len(body):];match=RECORD.fullmatch(body);edits=[]
        if match:
            for i in range(3):
                field=f'description{i}';src=match.group(field)[1:-1];target=approved.get(src)
                if target is not None and ini.valid(src,target):
                    a,b=match.span(field);edits.append((a+1,b-1,target))
            for a,b,target in reversed(edits):body=body[:a]+target+body[b:];changed+=1
        result.append(body+ending)
    return ''.join(result),changed
