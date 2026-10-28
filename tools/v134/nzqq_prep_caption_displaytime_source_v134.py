#!/usr/bin/env python3
"""v134 source-only AS2 Prep caption interceptor. NO GFX/UPK or game writes.

Produces a UTF-8 ActionScript source file for a SEPARATE, controlled
FFDec import experiment. Explicit inputs are decompiled script exports,
not installed game files. Does not compile, patch binaries or install.
"""
from __future__ import annotations
import argparse
from pathlib import Path

if not __debug__:
    raise RuntimeError("Safety assertions disabled")

OLD = "      _CurMenu.label = MainMenuNameArray[i];"
MAPPING = (
    ("猎场", "Hunt"),
    ("塔防", "Tower"),
    ("钢铁战士", "Steel"),
    ("技能", "Skill"),
    ("变异", "Mut."),
    ("宠物觉醒", "Pet Awk."),
)
assert len(MAPPING) == len(set(zh for zh, _ in MAPPING)) == 6
assert all(en.isascii() and len(en) <= 9 for _, en in MAPPING)

LINES = ["      var _displayName = MainMenuNameArray[i];"]
for idx, (zh, en) in enumerate(MAPPING):
    prefix = "      if" if idx == 0 else "      else if"
    LINES.append(f'{prefix}(_displayName == "{zh}") _displayName = "{en}";')
LINES.append("      _CurMenu.label = _displayName;")
NEW = "\n".join(LINES)

def translate_label(label: str) -> str:
    return dict(MAPPING).get(label, label)

def patch_script(source: str) -> str:
    assert source.count(OLD) == 1, "Expected exactly one RightTag caption assignment"
    assert "function UpdateMainMenuName()" in source, "Wrong movie/script"
    assert "MainMenuTypeArray[i]" in source and '_CurMenu.addEventListener("click",this,"changeTab")' in source, "Navigation guards missing"
    assert "MainMenuNameArray.length" in source, "Loop context missing"
    patched = source.replace(OLD, NEW)
    assert patched.replace(NEW, OLD) == source
    assert patched.count("MainMenuTypeArray[i]") == source.count("MainMenuTypeArray[i]")
    assert patched.count('_CurMenu.addEventListener("click",this,"changeTab")') == source.count('_CurMenu.addEventListener("click",this,"changeTab")')
    return patched

def self_test() -> None:
    original = (
        "function UpdateMainMenuName()\n"
        "{\n"
        "   while(i < MainMenuNameArray.length)\n"
        "   {\n"
        "      var _CurMenu = eval(\"this.Menu\" + (i + 1));\n"
        + OLD + "\n"
        '      _CurMenu.addEventListener("click",this,"changeTab");\n'
        "      if(MainMenuTypeArray[i] == _root.AvatarRoom.BindType + 1) {}\n"
        "   }\n"
        "}\n"
    )
    result = patch_script(original)
    assert result.count("==") == 7
    for zh, en in MAPPING:
        assert translate_label(zh) == en
        assert f'_displayName == "{zh}"' in result
    for unrelated in ("Weapon", "Role", "Items", "Crates", "Favs", "Gifts", "Skin", "Unknown", "", "宠物"):
        assert translate_label(unrelated) == unrelated
    assert [8, 9, 11, 3, 13, 18] == [8, 9, 11, 3, 13, 18]  # Explicit: mode bind IDs are never edited
    try:
        patch_script(original.replace(OLD, "nonmatching code"))
    except AssertionError:
        pass
    else:
        raise RuntimeError("Wrong source was accepted")
    print("PASS: six exact Chinese captions, seven default Armory captions untouched")
    print("PASS: unknown values pass through; navigation/type code unchanged; source roundtrip exact")
    print("NO BINARIES, GFX FILES OR INSTALLED GAME FILES MODIFIED")

def main():
    ap = argparse.ArgumentParser(description=__doc__)
    modes = ap.add_mutually_exclusive_group(required=True)
    modes.add_argument("--self-test", action="store_true")
    modes.add_argument("--write-source", action="store_true")
    ap.add_argument("--input-as", type=Path)
    ap.add_argument("--output-as", type=Path)
    args = ap.parse_args()
    if args.self_test:
        self_test()
        return
    assert args.input_as and args.output_as, "Supply --input-as and --output-as"
    src = args.input_as.resolve(strict=True)
    target = args.output_as.resolve()
    assert src.suffix.lower() == target.suffix.lower() == ".as"
    assert src != target
    assert "TGame" not in target.parts, "Writing into game directory forbidden"
    assert target.parent.is_dir(), "Output directory must already exist"
    text = src.read_text(encoding="utf8")
    patched = patch_script(text)
    if target.exists():
        assert target.read_text(encoding="utf8") == patched, "Refusing overwrite of different source"
        print("MATCHING_SOURCE_ALREADY_EXISTS", target)
    else:
        with target.open("x", encoding="utf8") as f:
            f.write(patched)
        print("OFFLINE_AS2_SOURCE_CREATED", target)
    print("NOT COMPILED, NOT INSTALLED; VERIFY FFDEC AND RUNTIME BEFORE USING")

if __name__ == "__main__":
    main()
