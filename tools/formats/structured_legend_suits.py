"""Rewrite reviewed set attributes only in complete nested legend-suit records."""
import re
from . import catalog, ini
Q=r'"(?:\\.|[^"\\\r\n])*"';I=r'[+-]?[0-9]+'
W=r'[ \t]*';SEP=W+','+W

def field(name,value): return W+name+W+'='+W+value

def array(item): return r'\('+W+'(?:'+item+'(?:'+SEP+item+')*)?'+W+r'\)'
attribute=r'\('+SEP.join((field('AttrDesc',Q),field('AttrGroup',I)))+W+r'\)'
level=r'\('+SEP.join((field('RequiredNum',I),field('RequiredStar',I),field('Attrs',array(attribute))))+W+r'\)'
RECORD=re.compile(r'^[ \t]*\.?LegendWeaponSuitConfig[ \t]*=[ \t]*\('+SEP.join((field('SuitID',I),field('SuitName',f'(?P<name>{Q})'),field('SuitWeaponIDList',array(I)),field('SuitAttrs',array(level))))+W+r'\)[ \t]*$',re.I)
ATTRIBUTE=re.compile(attribute,re.I)
DESC=re.compile(r'(?P<prefix>AttrDesc[ \t]*=[ \t]*)(?P<value>'+Q+r')',re.I)

def replace(text,approved):
    out=[];count=0
    for line in text.splitlines(keepends=True):
        body=line.rstrip('\r\n');ending=line[len(body):];edits=[]
        if RECORD.fullmatch(body):
            for item in ATTRIBUTE.finditer(body):
                desc=DESC.search(item.group())
                if not desc: continue
                source=desc.group('value')[1:-1];target=approved.get(source)
                if target is not None and ini.valid(source,target) and catalog.assess(source,target) is None:
                    start,end=desc.span('value');edits.append((item.start()+start+1,item.start()+end-1,target))
        for start,end,target in reversed(edits):body=body[:start]+target+body[end:];count+=1
        out.append(body+ending)
    return ''.join(out),count


def replace_names(text,approved):
    out=[];count=0
    for line in text.splitlines(keepends=True):
        body=line.rstrip('\r\n');ending=line[len(body):];match=RECORD.fullmatch(body)
        if match:
            source=match.group('name')[1:-1];target=approved.get(source)
            if target is not None and ini.valid(source,target) and catalog.assess(source,target) is None:
                start,end=match.span('name');body=body[:start+1]+target+body[end-1:];count+=1
        out.append(body+ending)
    return ''.join(out),count
