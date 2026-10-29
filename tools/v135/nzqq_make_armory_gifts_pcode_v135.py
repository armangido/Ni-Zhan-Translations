"""v135 offline-only gift subtabs translation based on exact v134 P-code.

Target: UpdateSubButtons second branch, existing _SubMenBtn.label assignment.
Preserve each sub-menu click/action and native data/provider values.
"""
from pathlib import Path
from hashlib import sha256
R=Path(r"C:\Users\Admin\Downloads\NZQQ_v132_Prep_Friends_Inspection")
SOURCE=R/"v134_Prep_EXACT_SIZE_TRANSLATION.pcode"
OUT=R/"v135_Prep_GIFTS_PRE_BUDGET.pcode"
s=SOURCE.read_text(encoding="utf8")
anchor="""loc47f2:Push "_SubMenBtn"
GetVariable
Push "label", "SubMenuNameArray"
GetVariable
Push "CurMainIndex"
GetVariable
GetMember
Push "i"
GetVariable
GetMember
SetMember
Push "_SubMenBtn"
GetVariable
Push "_visible", true
SetMember"""
assert s.count(anchor)==1
checks=[]
for i,(zh,en) in enumerate([("收到的礼物","Received"),("发送的礼物","Sent")],1):
 jump="locgift"+str(i)
 checks.extend([
   'Push "_SubMenBtn"',
   'GetVariable',
   'Push "label"',
   'GetMember',
   'Push "'+zh+'"',
   'Equals2',
   'Not',
   'If '+jump,
   'Push "_SubMenBtn"',
   'GetVariable',
   'Push "label", "'+en+'"',
   'SetMember',
   jump+':'
 ])
extra="\n".join(checks)
for i in (1,2):extra=extra.replace("locgift"+str(i)+":\n","locgift"+str(i)+":")
assert extra.endswith("locgift2:")
insert="SetMember\n"+extra+'Push "_SubMenBtn"\nGetVariable\nPush "_visible", true'
new=s.replace(anchor,anchor.replace('SetMember\nPush "_SubMenBtn"\nGetVariable\nPush "_visible", true',insert))
assert new.count(anchor)==0
assert new.count('locgift')==4
assert new.count('DefineFunction "UpdateSubButtons"')==1
assert new.count("MainMenuTypeArray")==s.count("MainMenuTypeArray")
assert new.count('Push "changeTab", "this"')==s.count('Push "changeTab", "this"')
assert all(f'Push "{zh}"' in new and f'Push "label", "{en}"' in new for zh,en in [("收到的礼物","Received"),("发送的礼物","Sent")])
if OUT.exists():assert OUT.read_text(encoding="utf8")==new
else:OUT.write_text(new,encoding="utf8")
print("GIFT_GUARDS_SOURCE_ONLY_SHA",sha256(new.encode()).hexdigest())
print("P-CODE_ADDED_CHARS",len(new)-len(s))
print("OUTPUT",OUT)
