"""Fail-closed translation of two fields in one observed UI record schema."""
import re
from . import ini

INT=r"[+-]?[0-9]+"
BOOL=r"(?:True|False)"
ENUM=r"[A-Za-z_][A-Za-z_0-9]*"
QUOTED=r'"(?:\\.|[^"\\\r\n])*"'
FIELDS=(
    ("CBMissionID",INT), ("CBMissionZHName",QUOTED),
    ("CBMissionZNDetails",QUOTED), ("CBMissionIconType",INT),
    ("IsCBMissionHaveGuid",BOOL), ("CBMissionGuidType",INT),
    ("IsCBMissionHaveGOTO",BOOL), ("CBMissionGOTO",ENUM),
    ("IsAutoOpenAwardBox",BOOL), ("CBMItem1Id",INT),
    ("CBMItem1Period",INT), ("CBMItem1Count",INT),
)
RECORD=re.compile(
    r'^[ \t]*\.CombatBattleMissonZHDeatilsList[ \t]*=[ \t]*\('
    +r'[ \t]*,[ \t]*'.join(
        r'[ \t]*'+name+r'[ \t]*=[ \t]*(?P<'+name+r'>'+pattern+r')'
        for name,pattern in FIELDS)
    +r'[ \t]*\)[ \t]*$'
)
TEXT_FIELDS=("CBMissionZHName","CBMissionZNDetails")


def replace(text,approved):
    """Replace approved values only in a complete, exact record shape."""
    result=[]; changed=0
    for line in text.splitlines(keepends=True):
        body=line.rstrip("\r\n"); ending=line[len(body):]
        match=RECORD.fullmatch(body)
        if not match:
            result.append(line); continue
        replacements=[]
        for field in TEXT_FIELDS:
            source=match.group(field)[1:-1]
            target=approved.get(source)
            if target is None or not ini.valid(source,target):
                continue
            start,end=match.span(field)
            replacements.append((start+1,end-1,target))
        for start,end,target in reversed(replacements):
            body=body[:start]+target+body[end:]
            changed+=1
        result.append(body+ending)
    return "".join(result),changed
