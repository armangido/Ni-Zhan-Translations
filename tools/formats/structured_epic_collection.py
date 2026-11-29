"""Rewrite reviewed descriptions in complete nested epic-collection records."""
import re
from . import catalog, ini
Q=r'"(?:\\.|[^"\\\r\n])*"';I=r'[+-]?[0-9]+'
W=r'[ \t]*';SEP=W+','+W

def field(name,value): return W+name+W+'='+W+value

def array(item): return r'\('+W+'(?:'+item+'(?:'+SEP+item+')*)?'+W+r'\)'
item=r'\('+SEP.join((field('EpicItemId',I),field('EpicItemAddDescriptio',Q)))+W+r'\)'
origin=r'\('+SEP.join((field('ComeFromType',I),field('WebAddress',Q),field('JumpToTab',I)))+W+r'\)'
RECORD=re.compile(r'^[ \t]*\.?MarkEpicSuitInfoArray[ \t]*=[ \t]*\('+SEP.join((field('EpicSuitId',I),field('EpicName',f'(?P<name>{Q})'),field('EpicDescription',f'(?P<summary>{Q})'),field('ItemComeFromInfo',origin),field('EpicItemInfoArray',array(item))))+W+r'\)[ \t]*$',re.I)
ITEM=re.compile(item,re.I)
DESC=re.compile(r'(?P<prefix>EpicItemAddDescriptio[ \t]*=[ \t]*)(?P<value>'+Q+r')',re.I)

def replace(text,approved):
    out=[];count=0
    for line in text.splitlines(keepends=True):
        body=line.rstrip('\r\n');ending=line[len(body):];edits=[]
        if RECORD.fullmatch(body):
            for item_match in ITEM.finditer(body):
                desc=DESC.search(item_match.group())
                if not desc:continue
                source=desc.group('value')[1:-1];target=approved.get(source)
                if target is not None and ini.valid(source,target) and catalog.assess(source,target) is None:
                    start,end=desc.span('value');edits.append((item_match.start()+start+1,item_match.start()+end-1,target))
        for start,end,target in reversed(edits):body=body[:start]+target+body[end:];count+=1
        out.append(body+ending)
    return ''.join(out),count


def replace_headers(text,names,summaries):
    out=[];count=0
    for line in text.splitlines(keepends=True):
        body=line.rstrip('\r\n');ending=line[len(body):];match=RECORD.fullmatch(body);edits=[]
        if match:
            for field,approved in (('name',names),('summary',summaries)):
                source=match.group(field)[1:-1];target=approved.get(source)
                if target is not None and ini.valid(source,target) and catalog.assess(source,target) is None:
                    start,end=match.span(field);edits.append((start+1,end-1,target))
        for start,end,target in reversed(edits):body=body[:start]+target+body[end:];count+=1
        out.append(body+ending)
    return ''.join(out),count
