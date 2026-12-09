"""Replace reviewed key-binding descriptions in the exact known record shape."""
import re
from formats import catalog, ini

Q=r'"(?:\\.|[^"\\])*"'
RECORD=re.compile(r'KeyBindingStore=\(Name='+Q+r',Command='+Q+r',Description=(?P<description>'+Q+r'),Index=-?\d+,Editable=(?:true|false)\)')

def replace(text,mapping):
    lines=[]; count=0
    for line in text.splitlines(keepends=True):
        body=line.rstrip('\r\n'); match=RECORD.fullmatch(body)
        if match:
            a,b=match.span('description'); source=body[a+1:b-1]
            if source in mapping:
                target=mapping[source]
                if not ini.valid(source,target) or catalog.assess(source,target) is not None:
                    raise ValueError('invalid key-binding description')
                line=body[:a+1]+target+body[b-1:]+line[len(body):]; count+=1
        lines.append(line)
    return ''.join(lines),count
