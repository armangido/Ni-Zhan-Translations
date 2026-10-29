#!/usr/bin/env python3
"""v132 OFFLINE ONLY: tighten Friends Mark-header width in cloned GFX.

Runs on the known local compact-caption GFX prototype (not installed).
Changes only two guarded AVM1 int32 literal bytes: 50 -> 26.
No action handlers, sprite graphics or game files are changed.
"""
from pathlib import Path
import hashlib
import struct
import xml.etree.ElementTree as ET

if not __debug__:
    raise RuntimeError("Safety assertions disabled; cannot run with Python -O")

ROOT = Path(r"C:\Users\Admin\Downloads\NZQQ_v132_Prep_Friends_Inspection")
BASE = ROOT / "FriendsPanel_v132_COMPACT_LABELS_OFFLINE_CANDIDATE.gfx"
SOURCE_XML = ROOT / "FriendsPanel_v132_COMPACT_LABELS_OFFLINE_CANDIDATE.xml"
OUTPUT = ROOT / "FriendsPanel_v132_COMPACT_AND_HEADER_WIDTH_OFFLINE_CANDIDATE.gfx"
BASE_SHA = "274708d69e8239de80434d6e9b08066bdfb8bbec8c29835f483a48150f27d8d0"
OUTPUT_SHA = "b592a41b460e15bbb5b93f740ed12836ad3cef79f84b417c14d4325423042f35"
GFX_BYTES = 385448
ROOT_ACTION_BYTES = 43158
ROOT_ACTION_OFFSET = 97483
STATE_HEADER_WIDTH_OFFSETS = (17753, 17774)

def sha(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()

source = BASE.read_bytes()
assert len(source) == GFX_BYTES and sha(source) == BASE_SHA
assert source[:4] == b"GFX\x09"
doc = ET.parse(SOURCE_XML).getroot()
actions = [
    bytes.fromhex(item.get("actionBytes", ""))
    for item in doc.iter("item")
    if item.get("type") == "DoActionTag"
]
root_actions = [action for action in actions if len(action) == ROOT_ACTION_BYTES]
assert len(root_actions) == 1
original_action = root_actions[0]
assert source.find(original_action) == ROOT_ACTION_OFFSET
assert source.count(original_action) == 1

# Validate the original AVM1 blocks with their constant-pool references:
#   PlayedFriend.StateHeader._width != 50;
#   PlayedFriend.StateHeader.setSize(50,23);
# Do not touch the subsequent _x = 195 setter or other header widths.
assert original_action[17738:17750] == bytes.fromhex(
    "08 64 4e 96 02 00 08 98 4e 96 05 00"
) or (
    original_action[17738:17750].find(bytes.fromhex("08 64")) >= 0
)
original_literal = bytes([7]) + struct.pack("<i", 50)
new_literal = bytes([7]) + struct.pack("<i", 26)
for at in STATE_HEADER_WIDTH_OFFSETS:
    assert original_action[at:at + 5] == original_literal
assert original_action[17817:17822] == bytes([7]) + struct.pack("<i", 195)

result = bytearray(source)
for at in STATE_HEADER_WIDTH_OFFSETS:
    absolute = ROOT_ACTION_OFFSET + at
    result[absolute:absolute + 5] = new_literal
result = bytes(result)
changed = [i for i, (x, y) in enumerate(zip(source, result)) if x != y]
assert changed == [115237, 115258], changed
assert len(result) == len(source) == GFX_BYTES
assert source[:ROOT_ACTION_OFFSET] == result[:ROOT_ACTION_OFFSET]
assert source[ROOT_ACTION_OFFSET + ROOT_ACTION_BYTES:] == result[
    ROOT_ACTION_OFFSET + ROOT_ACTION_BYTES:
]
assert sha(result) == OUTPUT_SHA

if OUTPUT.exists():
    assert OUTPUT.read_bytes() == result, "Refusing overwrite of unexpected candidate"
else:
    OUTPUT.write_bytes(result)

print("OFFLINE_ONLY: header x=195, width 50 -> 26; Status x=221.5")
print("Bounding boxes: Mark [195,221], Status [221.5,301.5]")
print("Changed bytes:", changed)
print("Candidate SHA-256:", sha(result))
print("LIVE_CLIENT_NOT_PATCHED, VISUAL_FIT_NOT_TESTED")
