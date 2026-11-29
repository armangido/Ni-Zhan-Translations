"""Rewrite reviewed set-bonus descriptions only in validated nested shop records."""
import re
from . import catalog, ini
Q=r'"(?:\\.|[^"\\\r\n])*"'
I=r'[+-]?[0-9]+'
B=r'(?:true|false)'
W=r'[ \t]*';SEP=W+','+W

def field(name,value): return W+name+W+'='+W+value

def array(item): return r'\('+W+'(?:'+item+'(?:'+SEP+item+')*)?'+W+r'\)'
addition=r'\('+SEP.join((field('AddCommodityID',I),field('AddDescription',Q)))+W+r'\)'
commodity=r'\('+SEP.join((field('nCommodityID',I),field('AddCommodityArray',array(addition))))+W+r'\)'
RECORD=re.compile(r'^[ \t]*\.?ShopSuitArray[ \t]*=[ \t]*\('+SEP.join((field('nSuitType',I),field('sSuitName',f'(?P<name>{Q})'),field('bDisableCompose',B),field('CommodityList',array(commodity))))+W+r'\)[ \t]*$',re.I)
ADDITION=re.compile(addition,re.I)
DESC=re.compile(r'(?P<prefix>AddDescription[ \t]*=[ \t]*)(?P<value>'+Q+r')',re.I)

def replace(text,approved):
    out=[];count=0
    for line in text.splitlines(keepends=True):
        body=line.rstrip('\r\n');ending=line[len(body):];edits=[]
        if RECORD.fullmatch(body):
            for item in ADDITION.finditer(body):
                desc=DESC.search(item.group())
                if not desc: continue
                source=desc.group('value')[1:-1];target=approved.get(source)
                if target is not None and ini.valid(source,target) and catalog.assess(source,target) is None:
                    start,end=desc.span('value');edits.append((item.start()+start+1,item.start()+end-1,target))
        for start,end,target in reversed(edits):
            body=body[:start]+target+body[end:];count+=1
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
