# run on the device: id|English lines -> overrides/match-hud-banners.json + manifest entries
import json,sys,hashlib,glob
from pathlib import Path
root=Path(sys.argv[1]); G=Path("/mnt/media/NiZhan155Version/逆战/TGame")
meta=json.load(open('/tmp/buy/meta.json'))
banners={}
for line in open(root/'banners.tmp',encoding='utf-8'):
    i,en=line.rstrip('\n').split('|',1)
    if en!='-': banners[meta[int(i)][0]]=en
rows=json.load(open('/tmp/buy/census.json'))
packages=sorted({'CookedPC/'+r[0] for r in rows if r[6] in banners and r[0]!='UI/AD14HUD.upk'})
json.dump({"about":"Mission lines and prompts painted into HUD textures, repainted by tools/match_banners.py with the scoreboard install. banners: first 10 hex digits of the SHA-1 of a picture's base pixels -> English ('|' marks a gap where the game draws a key or a number).",
 "packages":packages,"banners":dict(sorted(banners.items()))},open(root/'overrides/match-hud-banners.json','w'),ensure_ascii=False,indent=1)
mp=root/'versions/v155/scoreboard-manifest.json'; m=json.load(open(mp))
for rel in packages:
    d=(G/rel).read_bytes(); h=hashlib.sha256(d).hexdigest()
    if rel in m['files']: assert m['files'][rel]['sha256']==h,rel
    m['files'][rel]={'sha256':h,'size':len(d)}
m['files']=dict(sorted(m['files'].items()))
open(mp,'w').write(json.dumps(m,indent=2))
print(len(banners),len(packages))
