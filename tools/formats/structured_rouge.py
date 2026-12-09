"""Replace reviewed shield help text in the observed RougeMapElementa shape."""
import re
from . import ini

Q = r'"(?:\\.|[^"\\\r\n])*"'
I = r'[+-]?[0-9]+'
FIELDS = (
    ('NowMapID', I), ('RMEL_BossID', I), ('RMEL_BossName', Q),
    ('ElementalID', I), ('ElementalName', Q), ('ElementalEffect', Q),
    ('ElementalDefenseNum', I), ('ElementalDamageNum', I),
    *((f'EMShieldText{i}', f'(?P<text{i}>{Q})') for i in range(1, 5)),
)
RECORD = re.compile(r'^[ \t]*RougeMapElementa[ \t]*=[ \t]*\('
    + r'[ \t]*,[ \t]*'.join(r'[ \t]*'+name+r'[ \t]*=[ \t]*'+pattern for name, pattern in FIELDS)
    + r'[ \t]*\)[ \t]*$')


def replace(text, approved):
    result = []
    changed = 0
    for line in text.splitlines(keepends=True):
        body = line.rstrip('\r\n')
        ending = line[len(body):]
        match = RECORD.fullmatch(body)
        if match:
            edits = []
            for i in range(1, 5):
                source = match.group(f'text{i}')[1:-1]
                target = approved.get(source)
                if target is not None and ini.valid(source, target):
                    start, end = match.span(f'text{i}')
                    edits.append((start+1, end-1, target))
            for start, end, target in reversed(edits):
                body = body[:start] + target + body[end:]
                changed += 1
        result.append(body+ending)
    return ''.join(result), changed
