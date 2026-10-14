# Ni Zhan / NZQQ — English Translations (WIP)

Community-maintained **Chinese → English translation data** for Ni Zhan (逆战 / NZQQ). This repository contains text resources only. It does **not** include game binaries, assets, decryption code, anti-cheat modifications, private-server code, or binary patchers.

## Contents

- `translations/cache-v31-part-01.json` through `cache-v31-part-04.json`: source-string → English translation mappings from the latest full v31 language cache. **Machine-assisted draft**; translations may be awkward or too long for the game's original UI.
- `translations/ui-reviewed-overrides.json`: manually refined short UI translations and terminology, intended to take precedence over the base cache.

The source catalog had approximately **20,346 unique entries**; the v31 cache contained **19,949 nonempty translations** (~98.05% catalog coverage), leaving about **397 unresolved** at that point. **Catalog coverage does not mean 98% of visible UI text is English**: runtime-provided strings, different UI packages and layout constraints still matter. Subsequent on-screen cleanup/Armory work is ongoing and not all of it is represented in the v31 base cache.

## Data format

Each JSON file is a UTF-8 JSON object:
```json
{
  "武器": "Weapons",
  "取消": "Cancel"
}
```

Keys are the original source strings and should be matched **exactly**, including spaces, tags, escapes, variables and punctuation. The reviewed overrides take precedence when they match exactly. Preserve markup, placeholders and line breaks when integrating translations.

Example for **reading the data** (not modifying game files):
```python
import json
from pathlib import Path

translations = {}
for path in sorted(Path("translations").glob("cache-v31-part-*.json")):
    translations.update(json.loads(path.read_text(encoding="utf-8")))
translations.update(json.loads(Path("translations/ui-reviewed-overrides.json").read_text(encoding="utf-8")))

print(translations.get("取消", "取消"))
```

## Status and contributing

Translations are a work in progress, particularly Armory labels, item names, hidden menus, runtime-populated fields, untranslated fragments and text overflow. Corrections should prefer concise natural English suitable for narrow buttons; avoid assigning meanings to isolated glyph fragments. Preserve control codes and variables.

This is a fan/community translation effort, **not affiliated with the game publisher**. All original game content remains with its respective rights holders. No original UPK, GFX, executable, compressed package, or decryption-related files are distributed here.
