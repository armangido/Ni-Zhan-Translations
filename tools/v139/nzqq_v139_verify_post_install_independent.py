"""Independent read-only v139 post-install hash and backup audit."""
from pathlib import Path
from hashlib import sha256
import json,csv,io,subprocess
G=next(x for x in Path('D:/WeGame').iterdir() if x.name.endswith('(30)'))/'TGame'
B=Path(r'C:\Users\Admin\Downloads\NZQQ_v139_Backups')
checks=[
('INSTALLED_PASS_UPK',G/'CookedPC/UI/TGUI_Movies_NewUI_BattlePass.upk',8443578,'80812fb0bd2a6ee8766ed44e47b1d23413bdea3e70dad6fbe1489a78f01f10a7'),
('BACKUP_ORIGINAL_PASS_UPK',B/'TGUI_Movies_NewUI_BattlePass_pre_v139.upk',8443578,'d583a10b48c13056548e51017c36faa3ad2ece73d8ee210e3ec2086ff1e9d35b'),
('INSTALLED_PASS_CONFIG',G/'Config/DefaultBattlePassSystem.ini',1268,'a84541bfb7dff1c92961b412d120ee013e21d98f55a4b39ac3dc8ef15c59dfc1'),
('BACKUP_ORIGINAL_PASS_CONFIG',B/'DefaultBattlePassSystem_pre_v139.ini',1268,'9bbc54b99727685799fa5b95b17952198ce2dae1fbf09beda1cfa8b1f8b2311a'),
('PRESERVED_V138_UI',G/'CookedPC/UI/TGUI_Movies_NewUI.upk',203473453,'c80c70a60f6db8bf3390ab01e61f758aa5f5897b63c4e77cd02494c2af133b96'),
('PRESERVED_V138_CONFIG',G/'Config/DefaultUI.ini',89844,'919944ad07abdc623d72ae4bf9c70db5cf1c2774a9f2110ccd345ed61da2d0d7'),
('PRESERVED_USER_CUSTOM_UTGAME',G/'CookedPC/UTGame.u',103963014,'313ad7e65ee871f177d74efb63de360775a4b049025fd26205d15b0dfb2535a1'),
('PRESERVED_RANK_CATALOG',G/'Config/DefaultRankData.ini',3108,'4023de2a0a517058549c7e4eeffef64eb72306257da770f70e2aa7fd073e37aa')]
for label,path,size,wanted in checks:
 assert path.is_file() and path.stat().st_size==size,(label,'bad size/missing')
 h=sha256()
 with path.open('rb') as f:
  for chunk in iter(lambda:f.read(4*1024*1024),b''):h.update(chunk)
 assert h.hexdigest()==wanted,(label,h.hexdigest(),wanted)
 print('PASS',label, 'BYTES',size,'SHA',wanted)
m=json.loads((B/'v139_install_manifest.json').read_text('utf8'))
assert m['version']==139 and m['state']=='installed_pre_visual_QA'
assert len(m['changes'])==2
assert m['protected_custom_utgame_sha256']==checks[6][3]
print('PASS_MANIFEST',m['version'],m['state'])
r=subprocess.run(['tasklist.exe','/FO','CSV','/NH'],text=True,capture_output=True,errors='replace',check=True)
hit=[x[:2] for x in csv.reader(io.StringIO(r.stdout)) if x and x[0].lower().removesuffix('.exe').startswith(('tgame','wegame'))]
print('GAME_LAUNCHER_RUNNING',hit)
print('INDEPENDENT_V139_INSTALL_VERIFIED')
