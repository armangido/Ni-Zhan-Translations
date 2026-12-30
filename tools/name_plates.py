"""The achievement name plates (the player's title under their portrait).

Each title is a picture: AchiCardIcon_<card id> in CookedPC/UI/UI_TGAchievement.upk, once in the group
AchiCardIcons and once in AchiCardIconsInGame.  overrides/name-plates.json holds a suggested English title per
card id, and where each Chinese title leaves room for it; the player can change any of them in the dog tag
editor (tools/dogtags.py)."""
import json
import re
from pathlib import Path


TABLE = Path(__file__).resolve().parents[1] / "overrides" / "name-plates.json"
NAME = re.compile(r"AchiCardIcon_(\d+)$")
STUB = 100      # some names also have an empty stub export


def table():
    return json.loads(TABLE.read_text("utf-8"))
