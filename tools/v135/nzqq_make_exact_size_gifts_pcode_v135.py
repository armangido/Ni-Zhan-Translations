"""v135 offline P-code exact-size budget for Armory Gifts, based on v134.

118-byte space reallocated from two debug logging prefixes, whose PUSHes
are each followed by the original root.log call. No branch identifiers
or navigation data are modified.
"""
from pathlib import Path
from hashlib import sha256
R=Path(r"C:\Users\Admin\Downloads\NZQQ_v132_Prep_Friends_Inspection")
SRC=R/"v135_Prep_GIFTS_PRE_BUDGET.pcode"
OUT=R/"v135_Prep_GIFTS_EXACT_SIZE.pcode"
s=SRC.read_text(encoding="utf8")
logs=[
("[JensenJH-Zhao]::CorrectSelectMenu case CollectionBindType _Index = ","Collect: "),
("[JensenJH-Zhao]::CorrectSelectMenu case MutationSkillBindType _Index = ","MutationBind")
]
saved=sum(len(old)-len(new) for old,new in logs)
assert saved==118,(saved,[(len(a),len(b)) for a,b in logs])
lines=s.splitlines()
for old,new in logs:
 assert s.count('"'+old+'"')==2
 positions=[i for i,line in enumerate(lines) if line.startswith('Push "'+old+'"') or ':Push "'+old+'"' in line]
 assert len(positions)==1,positions
 segment=lines[positions[0]:positions[0]+6]
 assert any('CallMethod' in x for x in segment) and any('log' in x for x in segment),segment
 assert all(new not in x for x in lines)
modified=s
for old,new in logs:modified=modified.replace('"'+old+'"','"'+new+'"')
assert modified.count('locgift')==s.count('locgift')==4
assert modified.count('locfcb')==s.count('locfcb')
assert modified.count('MainMenuTypeArray')==s.count('MainMenuTypeArray')
assert modified.count('SubMenuTypeArray')==s.count('SubMenuTypeArray')
assert modified.count('GetMember')==s.count('GetMember')
if OUT.exists():assert OUT.read_text(encoding="utf8")==modified
else:OUT.write_text(modified,encoding="utf8")
print("DEBUG_LOG_PREFIX_BYTES_RECLAIMED",saved)
print("PCODE_SHA",sha256(modified.encode()).hexdigest())
print("OUTPUT",OUT)
print("OFFLINE_ONLY")
