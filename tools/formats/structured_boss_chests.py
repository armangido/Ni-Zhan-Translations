"""Rewrite reviewed boss and chest labels in validated nested map records."""
import re
from . import catalog, ini
Q=r'"(?:\\.|[^"\\\r\n])*"';I=r'[+-]?[0-9]+';B=r'(?:true|false)'
W=r'[ \t]*';SEP=W+','+W

def field(name,value):return W+name+W+'='+W+value

def array(item):return r'\('+W+'(?:'+item+'(?:'+SEP+item+')*)?'+W+r'\)'
item_ids=r'\('+field('ItemIDs',array(I))+W+r'\)'
box=r'\('+SEP.join((field('sBoxName',Q),field('bExclusive',B),field('ItemIDArray',array(item_ids)),field('ItemAvailTimeArray',array(I)),field('bShowInLoadingArray',array(B))))+W+r'\)'
boss=r'\('+SEP.join((field('sBossName',Q),field('nBossID',I),field('bExclusive',B)))+W+r'\)'
RECORD=re.compile(r'^[ \t]*\.?ADBossBoxMappings[ \t]*=[ \t]*\('+SEP.join((field('nMapId',I),field('AwardItemID',I),field('AwardTime',I),field('BoxArray',array(box)),field('BossArray',array(boss))))+W+r'\)[ \t]*$',re.I)
BOX=re.compile(box,re.I);BOSS=re.compile(boss,re.I)
NAME=re.compile(r'(?P<prefix>sBoxName[ \t]*=[ \t]*)(?P<value>'+Q+r')',re.I)
BOSSNAME=re.compile(r'(?P<prefix>sBossName[ \t]*=[ \t]*)(?P<value>'+Q+r')',re.I)

def replace(text,boxes,bosses):
    out=[];count=0
    for line in text.splitlines(keepends=True):
        body=line.rstrip('\r\n');ending=line[len(body):];edits=[]
        if RECORD.fullmatch(body):
            for pattern,name_pattern,approved in ((BOX,NAME,boxes),(BOSS,BOSSNAME,bosses)):
                for item in pattern.finditer(body):
                    name=name_pattern.search(item.group())
                    if not name:continue
                    source=name.group('value')[1:-1];target=approved.get(source)
                    if target is not None and ini.valid(source,target) and catalog.assess(source,target) is None:
                        start,end=name.span('value');edits.append((item.start()+start+1,item.start()+end-1,target))
        for start,end,target in sorted(edits,reverse=True):body=body[:start]+target+body[end:];count+=1
        out.append(body+ending)
    return ''.join(out),count
