# Loading-screen title and mode overlays (v87 investigation)

The v86 map names translated the Create Room dropdown and Config `NickName` values. They do **not** translate the loading-screen title and gameplay-description artwork, which is held separately in map-specific `LoadingWord` texture assets.

Verified from the user's 2026-10-18 Altar loading screenshot and F4-decoded `Config/DefaultGame.ini`:

- **MapId 47**: `HUD_Map_Maya_3.LoadingBG_Maya_3` background and `HUD_Map_Maya_3.LoadingWord_Maya_3` word overlay.
- **MapId 156**: `HUD_Map_City_15.LoadingWord_City_15`.
- **MapId 440**: `HUD_Map_Capital_118.LoadingWord_Capital_118`.
- **MapId 529**: `HUD_Map_Capital_18_PBR.LoadingWord_Capital_18_PBR`.

Screenshot original: **祭坛** (“Altar”) and **生存战：坚守阵地，在敌人疯狂的围攻中生存。** (“Survival: Hold your position and survive relentless enemy attacks.”).

**Not yet translated:** these texture-rendered strings. A text-only replacement in `DefaultEngine.ini`/`DefaultGame.ini` cannot change the pixels in `LoadingWord` assets. The appropriate next phase is a safe, source-verified Texture2D overlay replacement beginning with `CookedPC/UI/Maps/HUD_Map_Maya_3.upk`, preserving package exports, pixel format, dimensions, original backups and runtime bindings, then generalizing to all map IDs. No game assets are redistributed in this repository.
