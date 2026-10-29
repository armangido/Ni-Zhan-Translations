"""v134 offline exact-size P-code: six guarded Prep translations.

Reclaims precisely 307 bytes by shortening five _root.log debug labels,
all of which were independently verified to be used ONLY with log calls.
No navigation, type IDs, graphic fields or installed binaries touched.
"""
from pathlib import Path
from hashlib import sha256
R=Path(r"C:\Users\Admin\Downloads\NZQQ_v132_Prep_Friends_Inspection")
INPUT=R/"v134_Prep_EXACT_CHINESE_TRANSLATION.pcode"
OUTPUT=R/"v134_Prep_EXACT_SIZE_TRANSLATION.pcode"
src=INPUT.read_text(encoding="utf8")
logs=[
("[JensenJH-Zhao]::CorrectSelectMenu case WeaponBindType _Index = ","W="),
("[JensenJH-Zhao]::CorrectSelectMenu case RoleBindType _Index = ","R="),
("[JensenJH-Zhao]::CorrectSelectMenu case FunctionBindType _Index = ","F="),
("[JensenJH-Zhao]::CorrectSelectMenu case SkillBindType _Index = ","S="),
("[JensenJH-Zhao]::CorrectSelectMenu case GiftBindType _Index = ","G="),
]
assert sum(len(old)-len(new) for old,new in logs)==307
assert len({old for old,_ in logs})==len(logs)
for old,new in logs:
 assert src.count('"'+old+'"')==2,(old,src.count('"'+old+'"'))
 # Verify the one actual opcode PUSH is immediately followed by debug log.
 lines=src.splitlines()
 indices=[i for i,line in enumerate(lines) if line.startswith('Push "'+old+'"') or ':Push "'+old+'"' in line]
 assert len(indices)==1,indices
 snippet=lines[indices[0]:indices[0]+6]
 assert any('CallMethod' in line for line in snippet)
 assert any('log' in line for line in snippet)
modified=src
for old,new in logs:
 modified=modified.replace('"'+old+'"','"'+new+'"')
assert all(src.count(old)==2 and modified.count(old)==0 for old,new in logs)
assert all(modified.count('"'+new+'"')==2 for old,new in logs)
assert modified.count('locfcb')==src.count('locfcb')
assert modified.count('MainMenuTypeArray')==src.count('MainMenuTypeArray')
assert all('Push "'+x+'"' in modified for x in ("猎场","塔防","钢铁战士","技能","变异","宠物觉醒"))
assert modified.count('DefineFunction "UpdateMainMenuName"')==1
if OUTPUT.exists():assert OUTPUT.read_text(encoding="utf8")==modified
else:OUTPUT.write_text(modified,encoding="utf8")
print("LOG_BYTES_RECLAIMED",sum(len(old)-len(new) for old,new in logs))
print("OUTPUT",OUTPUT)
print("PCODE_SHA",sha256(modified.encode("utf8")).hexdigest())
print("GAME_UNCHANGED_NO_EXTERNAL_SCRIPT_REMOVAL")
