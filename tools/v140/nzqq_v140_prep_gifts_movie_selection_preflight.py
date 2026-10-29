"""Read-only source fingerprint for v140 Prep/Gifts active-menu investigation.

No game/backup writes, no installer, and no editing game binaries.
Distinguishes the earlier patched NewUI AvatarRoom movie from the separate
NewUI_Two AvatarRoom containing an unpatched MainMenuNameArray binding.
"""
from pathlib import Path
from hashlib import sha256
import struct
root = next(p for p in Path("D:/WeGame").iterdir() if p.is_dir() and p.name.endswith("(30)")) / "TGame/CookedPC/UI"
specs = [
    ("TGUI_Movies_NewUI_Two.upk", 105570169,
     "60844e6b097d4fae676a03a123fbb670f6224e8e7a8588673630cee406af87f8",
     795421, 935647,
     "f10e5b021b2426765d774aa2f9258f3557827b55d2956449d54dd1b386608172"),
    ("TGUI_Movies_NewUI.upk", 203473453,
     "c80c70a60f6db8bf3390ab01e61f758aa5f5897b63c4e77cd02494c2af133b96",
     2079164, 889253,
     "163681cdcb809cfb7778c570e013740e0b6cfb4bc84c69408228d49d1685f630"),
]
for name, expected_size, expected_sha, at, n, movie_sha in specs:
    p = root / name
    assert p.is_file() and p.stat().st_size == expected_size, p
    b = p.read_bytes()
    assert sha256(b).hexdigest() == expected_sha, name
    gfx = b[at:at+n]
    assert gfx[:4] == bytes((71, 70, 88, 9)), name
    assert struct.unpack_from("<I", gfx, 4)[0] == n
    assert len(gfx) == n and sha256(gfx).hexdigest() == movie_sha
    for s in ("MainMenuNameArray", "UpdateMainMenuName", "SubMenuNameArray", "GiftBindType", "ResearchRoom"):
        assert s.encode("ascii") in gfx, (name,s)
    print("PACKAGE",name,"SIZE",expected_size,"SHA",expected_sha)
    print("AVATARROOM_GFX",at,"SIZE",n,"SHA",movie_sha)
    print("MENU_SYMBOLS_PRESENT", "MainMenuNameArray","UpdateMainMenuName","GiftBindType","ResearchRoom")
    for chinese in ("猎场", "塔防", "钢铁战士", "技能", "变异", "宠物觉醒", "收到的礼物", "发送的礼物"):
        print(" UTF8_LITERAL",chinese.encode("unicode_escape").decode("ascii"), gfx.count(chinese.encode("utf8")))
print("READ_ONLY_V140_SOURCE_FINGERPRINT_PASS")
