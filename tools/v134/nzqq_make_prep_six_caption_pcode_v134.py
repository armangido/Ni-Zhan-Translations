"""Offline-only exact-caption guard injected into AVM1 P-code UpdateMainMenuName().
Does not edit game, preserves all existing action blocks and event behavior.
"""
from pathlib import Path
import hashlib
R=Path(r"C:\Users\Admin\Downloads\NZQQ_v132_Prep_Friends_Inspection")
SRC=R/"v134_Prep_PCODE_EXPORT/scripts/DefineSprite_2157/frame_1/DoAction.pcode"
OUT=R/"v134_Prep_EXACT_CHINESE_TRANSLATION.pcode"
orig=SRC.read_text(encoding="utf8")
needle='Push "label", "MainMenuNameArray"\nGetVariable\nPush "i"\nGetVariable\nGetMember\nSetMember\nPush "changeTab", "this"'
assert orig.count(needle)==1,(orig.count(needle),"setter not unique")
translations=[
 ("猎场","Hunt"),
 ("塔防","Tower"),
 ("钢铁战士","Steel"),
 ("技能","Skill"),
 ("变异","Mut."),
 ("宠物觉醒","Pet Awk."),
]
block=[]
for i,(zh,en) in enumerate(translations,1):
    name="locfcb"+str(i)
    block.extend([
      'Push "_CurMenu"',
      'GetVariable',
      'Push "label"',
      'GetMember',
      'Push "'+zh+'"',
      'Equals2',
      'Not',
      'If '+name,
      'Push "_CurMenu"',
      'GetVariable',
      'Push "label", "'+en+'"',
      'SetMember',
      name+':',
    ])
extra='\n'.join(block)
# Labels attach to next command, not a standalone pseudo instruction.
for i in range(1,7):
    extra=extra.replace('locfcb'+str(i)+':\n','locfcb'+str(i)+':')
# Last label goes with original next command.
assert extra.endswith("locfcb6:")
new=orig.replace(needle,needle.replace('SetMember\nPush "changeTab", "this"','SetMember\n'+extra+'Push "changeTab", "this"'))
assert len(new)>len(orig)
assert new.count('DefineFunction "UpdateMainMenuName"')==1
assert new.count('Push "changeTab", "this"')==orig.count('Push "changeTab", "this"')
assert new.count("MainMenuTypeArray")==orig.count("MainMenuTypeArray")
if OUT.exists():assert OUT.read_text(encoding="utf8")==new,"Existing output mismatch"
else:OUT.write_text(new,encoding="utf8")
print("PCODE_TRANSLATION_INSERTED_LINES",len(block),"ADDED_CHARS",len(new)-len(orig))
print("OFFLINE_PCODE",OUT)
print("ORIGINAL_PCODE_SHA",hashlib.sha256(orig.encode("utf8")).hexdigest())
print("TRANSLATED_PCODE_SHA",hashlib.sha256(new.encode("utf8")).hexdigest())
