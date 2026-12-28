"""Lossless simple INI/localization reader; refuses ambiguous records."""
import codecs
import re
from collections import Counter
from dataclasses import dataclass

HAN = re.compile(r"[\u3400-\u9fff\uf900-\ufaff]")
SECTION = re.compile(r"^\s*\[([^\]]+)\]\s*(?:[;#].*)?$")
ENTRY = re.compile(r"^([ \t]*[A-Za-z_][\w.\[\]()+-]*[ \t]*=[ \t]*)(.*?)([ \t]*)$")
TOKEN = re.compile(r"""<[^<>]*>|\{[^{}\r\n]+\}|%[A-Za-z_][A-Za-z0-9_]+%|%%|(?<!\d)%(?:\d+\$)?[-+#0-9.*]*(?:hh|ll|[hlLzjt])?[diuoxXfFeEgGaAcspn]|%|％|\$[^$\r\n]+\$|\\(?:u[0-9A-Fa-f]{4}|[A-Za-z\\"\x27])|@@|(?<![A-Za-z0-9_])(?:RePlaceName\d*|NickName|TeamName|KickReason|KickCount|KickPlayerCount|TaskName)(?![A-Za-z0-9_])""")
NUMBER = re.compile(r"(?<![A-Za-z0-9])\d+(?:\.\d+)?(?!\d)")
# control characters other than tab, CR and LF: such a file is not plain text
CONTROL = re.compile(r"[\x00-\x08\x0b\x0c\x0e-\x1f]")
STRUCTURAL = re.compile(r'[\r\n\x00]')
@dataclass(frozen=True)
class Record:
    line: int
    section: str
    key: str
    occurrence: int
    source: str
    prefix: str
    suffix: str
    quote: str

def decode(data):
    if data.startswith(b"\xf4"*4):
        raise ValueError("F4 container: supported plaintext export required")
    for bom, enc in [(codecs.BOM_UTF8,"utf-8"),(codecs.BOM_UTF16_LE,"utf-16-le"),(codecs.BOM_UTF16_BE,"utf-16-be")]:
        if data.startswith(bom):
            text=data[len(bom):].decode(enc,errors="strict")
            break
    else:
        bom=b""
        for enc in ("utf-8","gb18030"):
            try:
                text=data.decode(enc,errors="strict")
                break
            except UnicodeError:
                pass
        else:
            raise ValueError("unknown encoding")
    if CONTROL.search(text):
        raise ValueError("not plain text")
    if bom+text.encode(enc)!=data:
        raise ValueError("encoding round-trip mismatch")
    return text,enc,bom

def records(text):
    section=""
    counts=Counter()
    result=[]
    for i,line in enumerate(text.splitlines(keepends=True)):
        body=line.rstrip("\r\n")
        match=SECTION.fullmatch(body)
        if match:
            section=match.group(1)
            continue
        match=ENTRY.fullmatch(body)
        if not match:
            continue
        prefix,val,suffix=match.groups()
        key=prefix.split("=",1)[0].strip()
        counts[(section,key)]+=1
        if not section or not val or not HAN.search(val):
            continue
        # Do not parse structured arrays or inline comments as simple strings.
        if val.startswith(("(","[","{")) or re.search(r"[ \t][;#]",val):
            continue
        quote=""
        if val.startswith('"'):
            if not re.fullmatch(r'"(?:\\.|[^"\\])*"',val):
                continue
            quote='"'
            val=val[1:-1]
        elif '"' in val:
            continue
        result.append(Record(i,section,key,counts[(section,key)],val,prefix,suffix+line[len(body):],quote))
    return result

def valid(source,target):
    if not isinstance(target,str) or not target or STRUCTURAL.search(target):
        return False
    if TOKEN.findall(source) != TOKEN.findall(target):
        return False
    if NUMBER.findall(source) != NUMBER.findall(target):
        return False
    if source[:len(source)-len(source.lstrip())] != target[:len(target)-len(target.lstrip())]:
        return False
    if source[len(source.rstrip()):] != target[len(target.rstrip()):]:
        return False
    # New unescaped quote or comment delimiters can change parsing.
    if re.search(r'(?<!\\)"',target) or re.search(r"[ \t][;#]",target):
        return False
    return not HAN.search(target)

def replace(text, resolver):
    lines=text.splitlines(keepends=True)
    changed=0
    for r in records(text):
        target=resolver(r)
        if target is None or not valid(r.source,target):
            continue
        lines[r.line]=r.prefix+r.quote+target+r.quote+r.suffix
        changed+=1
    return "".join(lines),changed
