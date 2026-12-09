"""Replace reviewed display text in the observed main-city card record."""
import re
from . import ini

Q = r'"(?:\\.|[^"\\\r\n])*"'
I = r'[+-]?[0-9]+'
B = r'(?:true|false)'
FIELDS = (
    ('CardIndex', I), ('CardName', f'(?P<name>{Q})'),
    ('CardWorthStar', I), ('CardIconId', I), ('BattleRoundLimit', I),
    ('CardPerDamage', I), ('CardAmmo', I), ('CardGetPercent', I),
    ('CardDescription1', f'(?P<description1>{Q})'),
    ('CardDescription2', f'(?P<description2>{Q})'),
    ('HoldAmount', I), ('CollectProgress', I), ('CardType', I),
    ('AddArmo', I), ('IgnoreArmo', I), ('AddHealth', I),
    ('bImmuneDamage', B), ('bImmuneDamageSometimes', B),
    ('bIgnoreImmuneDamage', B), ('AddDamage', I), ('AppliedObject', I),
)
RECORD = re.compile(r'^[ \t]*CommonCardInfoArray[ \t]*=[ \t]*\('
    + r'[ \t]*,[ \t]*'.join(r'[ \t]*'+name+r'[ \t]*=[ \t]*'+pattern for name, pattern in FIELDS)
    + r'[ \t]*\)[ \t]*$', re.I)


def replace(text, approved):
    result = []
    changed = 0
    for line in text.splitlines(keepends=True):
        body = line.rstrip('\r\n')
        ending = line[len(body):]
        match = RECORD.fullmatch(body)
        if match:
            edits = []
            for field in ('name', 'description1', 'description2'):
                source = match.group(field)[1:-1]
                target = approved.get(field, {}).get(source)
                if target is not None and ini.valid(source, target):
                    start, end = match.span(field)
                    edits.append((start+1, end-1, target))
            for start, end, target in reversed(edits):
                body = body[:start]+target+body[end:]
                changed += 1
        result.append(body+ending)
    return ''.join(result), changed
