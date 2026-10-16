# Per-file JSON translations

**This is the primary format for translation changes.** Open [index.json](index.json) to find the patch for a specific game file. Each target has its own folder, with a separate `vNN.json` for each translation pass.

For example:

```
translations/patches/
  Config/DefaultCommonDataLibrary.ini/v59.json
  Config/DefaultCommonDataLibrary.ini/v61.json
  Config/DefaultUI.ini/v39.json
  CookedPC/UI/TGUI_Movies_NewUI_Two.upk/v53.json
  CookedPC/UI/TGUI_Movies_NewUI_Two.upk/v69.json
  Localization/CHT/TGameGfxUI.cht/v67.json
  Localization/CHT/UTGameUI.cht/v67.json
  catalog-targets.json
  index.json
```

Each JSON has `target_file` (game-relative path), `version`, `source_installer`, and an `operations` array. Operations preserve **before/after** text, applicable configuration array selectors, or exact GFX-relative/absolute offsets and expected hexadecimal bytes.

**Data versus execution:** JSON files record what must change; they do **not** directly patch a game. Encrypted F4 config files require correct decoding and re-encryption, and GFX strings must preserve structural constraints and lengths. Original source-only Python installers have moved to [tools/legacy-installers](../../../tools/legacy-installers/) for optional checked application and byte-for-byte restoration. They are tools, not the translation data format.

Do not apply all versions in succession. Version 60 is included in v61, and v63/v65 were unsuccessful experiments on the visible Equip button. Later versions may require particular existing checksum-verified states; do not bypass their source guards.

The older v72 catalog mapping is already split into [five JSON parts](../../), not one giant JSON. [catalog-targets.json](catalog-targets.json) lists its source files. That metadata does not assert that every string can be globally replaced.
