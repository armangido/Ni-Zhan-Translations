"""Replace reviewed descriptions in observed season-store record shapes."""
import re
from . import ini

Q = r'"(?:\\.|[^"\\\r\n])*"'
I = r'[+-]?[0-9]+'
ARRAY = r'\([ \t]*(?:'+I+r'(?:[ \t]*,[ \t]*'+I+r')*)?[ \t]*\)'
FIELDS = (
    ('StoreIndex', I), ('StoreId', I), ('SeasonId', I), ('StoreName', f'(?P<name>{Q})'),
    ('ImgIconID', I), ('Description', f'(?P<description>{Q})'),
    ('RecycleBaseExp', I), ('SkillType', I), ('StoreType', I),
    ('CanQuickFlag', I), ('DefaultSkillId', ARRAY),
)
RECORD = re.compile(r'^[ \t]*LiZhanStoreConfig[ \t]*=[ \t]*\('
    + r'[ \t]*,[ \t]*'.join(r'[ \t]*'+name+r'[ \t]*=[ \t]*'+pattern for name, pattern in FIELDS)
    + r'(?:[ \t]*,[ \t]*CoreEntranceType[ \t]*=[ \t]*[A-Za-z_][A-Za-z0-9_]*)?[ \t]*\)[ \t]*$')


def replace(text, approved):
    result = []
    changed = 0
    for line in text.splitlines(keepends=True):
        body = line.rstrip('\r\n')
        ending = line[len(body):]
        match = RECORD.fullmatch(body)
        if match:
            source = match.group('description')[1:-1]
            target = approved.get(source)
            if target is not None and ini.valid(source, target):
                start, end = match.span('description')
                body = body[:start+1]+target+body[end-1:]
                changed += 1
        result.append(body+ending)
    return ''.join(result), changed


def replace_names(text, approved):
    from . import catalog
    result=[];changed=0
    for line in text.splitlines(keepends=True):
        body=line.rstrip('\r\n');ending=line[len(body):];match=RECORD.fullmatch(body)
        if match:
            source=match.group('name')[1:-1];target=approved.get(source)
            if target is not None and ini.valid(source,target) and catalog.assess(source,target) is None:
                start,end=match.span('name');body=body[:start+1]+target+body[end-1:];changed+=1
        result.append(body+ending)
    return ''.join(result),changed
