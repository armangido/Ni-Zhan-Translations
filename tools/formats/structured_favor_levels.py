"""Rewrite reviewed affection-stage and reward names in validated nested records."""
import re
from . import catalog, ini
Q=r'"(?:\\.|[^"\\\r\n])*"';I=r'[+-]?[0-9]+'
A=r'\([ \t]*(?:'+I+r'(?:[ \t]*,[ \t]*'+I+r')*)?[ \t]*\)'
W=r'[ \t]*';SEP=W+','+W

def field(name,value): return W+name+W+'='+W+value
inner=(field('FavorLevelId',I),field('FavorStageId',I),field('FavorStageName',f'(?P<stage>{Q})'),field('FavorStageLevel',I),field('FavorExp',I),field('ItemId',I),field('ItemName',f'(?P<name>{Q})'),field('ItemDescribe',f'(?P<description>{Q})'),field('ItemType',I),field('ItemPeriod',I),field('ItemCount',I),field('BreakthroughCostItem',A),field('BreakthroughCostItemCount',A))
RECORD=re.compile(r'^[ \t]*\.?RoleLevelInfoConfig[ \t]*=[ \t]*\('+SEP.join((field('FavorRoleId',I),field('LevelRewardInfo',r'\('+SEP.join(inner)+W+r'\)')))+W+r'\)[ \t]*$',re.I)

def replace(text,stages,names):
    out=[];count=0
    for line in text.splitlines(keepends=True):
        body=line.rstrip('\r\n');ending=line[len(body):];match=RECORD.fullmatch(body);edits=[]
        if match:
            for field,approved in (('stage',stages),('name',names)):
                source=match.group(field)[1:-1];target=approved.get(source)
                if target is not None and ini.valid(source,target) and catalog.assess(source,target) is None:
                    start,end=match.span(field);edits.append((start+1,end-1,target))
        for start,end,target in reversed(edits):body=body[:start]+target+body[end:];count+=1
        out.append(body+ending)
    return ''.join(out),count


def replace_descriptions(text,approved):
    out=[];count=0
    for line in text.splitlines(keepends=True):
        body=line.rstrip('\r\n');ending=line[len(body):];match=RECORD.fullmatch(body)
        if match:
            source=match.group('description')[1:-1];target=approved.get(source)
            if target is not None and ini.valid(source,target) and catalog.assess(source,target) is None:
                start,end=match.span('description');body=body[:start+1]+target+body[end-1:];count+=1
        out.append(body+ending)
    return ''.join(out),count
