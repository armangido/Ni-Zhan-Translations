"""Replace reviewed text in the observed rank-reward localization record."""
import re
from . import ini

RECORD = re.compile(
    r'^[ \t]*GiftContentArray[ \t]*=[ \t]*\([ \t]*'
    r'LevelLimit[ \t]*=[ \t]*[0-9]+[ \t]*,[ \t]*'
    r'GiftContent[ \t]*=[ \t]*"(?P<description>[^"\\\r\n]*)"[ \t]*\)[ \t]*$'
)


def replace(text, approved):
    result = []
    changed = 0
    for line in text.splitlines(keepends=True):
        body = line.rstrip('\r\n')
        ending = line[len(body):]
        match = RECORD.fullmatch(body)
        if match:
            source = match.group('description')
            target = approved.get(source)
            if target is not None and ini.valid(source, target):
                start, end = match.span('description')
                body = body[:start] + target + body[end:]
                changed += 1
        result.append(body + ending)
    return ''.join(result), changed
