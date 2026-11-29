"""Rewrite season-book descriptions only in fully validated nested records."""
import re
from . import catalog, ini
Q=r'"(?:\\.|[^"\\\r\n])*"'
I=r'[+-]?[0-9]+'
W=r'[ \t]*'
SEP=W+','+W

def field(name,value): return W+name+W+'='+W+value

def array(item): return r'\('+W+'(?:'+item+'(?:'+SEP+item+')*)?'+W+r'\)'
item=r'\('+SEP.join((field('SeasonBookItemId',I),field('SeasonBookIconId',I),field('SeasonBookItemType',I),field('SeasonBookItemName',Q),field('MapItemDesc',Q)))+W+r'\)'
map_record=r'\('+SEP.join((field('MapId',I),field('MapName',Q),field('WeaponList',array(item)),field('SkillList',array(item)),field('MaterialList',array(item)),field('EntryList',array(item))))+W+r'\)'
RECORD=re.compile(r'^[ \t]*\.?SeasonBookConfig[ \t]*=[ \t]*\('+SEP.join((field('SeasonId',I),field('MapArray',array(map_record))))+W+r'\)[ \t]*$',re.I)
ITEM=re.compile(item,re.I)
DESC=re.compile(r'(?P<prefix>MapItemDesc[ \t]*=[ \t]*)(?P<value>'+Q+r')',re.I)
NAME=re.compile(r'(?P<prefix>SeasonBookItemName[ \t]*=[ \t]*)(?P<value>'+Q+r')',re.I)

def replace(text,approved):
    out=[];count=0
    for line in text.splitlines(keepends=True):
        body=line.rstrip('\r\n');ending=line[len(body):];edits=[]
        if RECORD.fullmatch(body):
            for item_match in ITEM.finditer(body):
                desc=DESC.search(item_match.group())
                if not desc: continue
                source=desc.group('value')[1:-1];target=approved.get(source)
                if target is not None and ini.valid(source,target) and catalog.assess(source,target) is None:
                    start,end=desc.span('value');edits.append((item_match.start()+start+1,item_match.start()+end-1,target))
        for start,end,target in reversed(edits):
            body=body[:start]+target+body[end:];count+=1
        out.append(body+ending)
    return ''.join(out),count


def replace_names(text,approved):
    out=[];count=0
    for line in text.splitlines(keepends=True):
        body=line.rstrip('\r\n');ending=line[len(body):];edits=[]
        if RECORD.fullmatch(body):
            for item_match in ITEM.finditer(body):
                name=NAME.search(item_match.group())
                if not name: continue
                source=name.group('value')[1:-1];target=approved.get(source)
                if target is not None and ini.valid(source,target) and catalog.assess(source,target) is None:
                    start,end=name.span('value');edits.append((item_match.start()+start+1,item_match.start()+end-1,target))
        for start,end,target in reversed(edits):
            body=body[:start]+target+body[end:];count+=1
        out.append(body+ending)
    return ''.join(out),count
