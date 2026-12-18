# v155 map and mode names (2026-12-18)

Goal: every map and mode name has one English name, used the same way everywhere.

## The table

`translations/v155/maps-modes.json` holds 59 mode names and 336 map names, one English name each,
keyed by the Chinese source text. `tests/test_map_mode_names.py` keeps it one-to-one and checks that
every whole-name entry in `glossary/`, `overrides/` and `translations/v155/incoming/` (except the
deliberately short `overrides/ui-short.json` and the generic word 普通) and every loading-screen title
uses it.

How names were picked:

- Official Assault Fire names first, where the corrected Assault Fire loading art has them
  (`loading-screens.json` entries with source `assault-fire-art-corrected`), for example
  吊桥 Aztec, 光电厂 Refinery, 码头 Silent Dock, 变异地带 Virus Zone, 魔都惊魂 Horror City.
- Otherwise the name the repo already used most, then a plain readable translation.
- Exceptions: 训练场 stays Training Ground (also the lobby button; the art says Tutorial);
  樱都庆典 is Sakura Festival and 诡境地宫 is Haunted Palace, to fit the 22-character
  loading-title budget; 变异战 keeps the reviewed Mutation Mode.

Existing whole-name entries were updated to the table (about 140 lines). Reviewed records that pin
the English (`reports/v155-new-mapping-provenance.json`, `reports/label-overflow-v155.json`) were
updated for the renamed pairs only.

## New Room mode list

`tools/create_room_gfx.py` now builds its labels from the table instead of the old 8-mode list, so all
modes in the Create Room dropdown show English. Names longer than the box get a short label
(`short_labels` in `translations/v155/maps-modes.json`, about 6.5 em; used by this list only), for example 无尽塔防 Endless TD, 猎场番外篇 Hunt Bonus, 变异战 Mutation.

## Fields kept Chinese on purpose

Some INI fields are read by game code as lookup keys. Translating them in the INI could break
matchmaking or map logic, so `translations/v155/incoming/maps-modes-20261218.json` leaves them alone
(listed in `held_fields` and tested):

| Field | Evidence |
| --- | --- |
| DefaultEngine `+TGMatchTypeMappings` MatchTypeName | TGameGfxUI `FindModeNameIndex` searches names from `GetQuickGameModeNames` and is called with Chinese literals (个人战, 团队战, 爆破战, 保卫战, 生存战) |
| DefaultEngine `+TGMapMappings` MapName | Script compares and assigns Chinese literals (`MapName == "祭坛"`, `MapName = "异变樱之都"`, `CurMapType = "时光流金"`); held in v155-remaining-holds-20261209 |
| DefaultGame `+GameMapSettings` NickName, DefaultEngine `+MapFpsBindArray` MapName | Possible runtime map keys; held in v155-remaining-holds-20261209 |
| RMEL_BossName, ItemDatas ItemName | Held in v155-remaining-holds-20261209 |
| `+PMLoadingTexSettings` NickName, SeasonSystemMainMenuMaps MainMenuName | Consumer not traced yet |

The batch translates the fields shown as display text only: `+LoadingTexSettings` NickName (385),
SeasonBookConfig MapName (looked up by MapId, set with `SetString("MapName")`), first-win box MapName
(already translated by the repo's first-win map overrides),
achievement ClassifyName, adventure StatusName, DefaultUI mode-list ModeName and ModeTitle, and the
research menu Name.

## Follow-ups

- Map names that come from `+TGMapMappings` MapName (the room map picker and room list) stay Chinese
  until a display-side patch translates them where they are drawn, like the New Room mode labels.
- Longer reviewed item and quest text that mentions a map or mode inside a sentence still uses the
  wording it was reviewed with; those strings are pinned by review records and were left as reviewed.
- 下水道 The Sewer and 码头 Silent Dock now overflow the catalog label budget where the old shorter
  names fit; they are recorded in `reports/label-overflow-v155.json` with the other known overflows.

## Follow-up: New Room list stayed Chinese (owner test, 2026-12-18)

The New Room movie ships in three packages: `CookedPC/UI/CreateRoom.upk`, `CookedPC/UI/TGUI_Movies_NewUI.upk` (1920x1080, preloaded by the lobby per `DefaultLobbyPreloadPackages.ini`) and `CookedPC/UI/TGUI_Movies.upk` (old 1024x768 UI). The display patch was only applied to `CreateRoom.upk`, so the list the player sees did not change. `create_room_gfx.PATHS` now covers all three. `TGUI_Movies.upk` carries the same `SetMatchTypeData` setter with different constant-pool indexes (identical disassembly), so its body hash is accepted as a second guard value. A read-only `ui_install.plan()` against the v155 install plans all three with the prefix and no skips.

v154 translated these names by editing `MatchTypeName` in `DefaultEngine.ini` (`archive/v154/patches/Config/DefaultEngine.ini/v82.json`). v155 keeps that field Chinese because the scripts look modes up by those Chinese names, so the display-only patch is used instead.

## Round 3: map list, room names, overflow, lobby labels

- New Room map list (SetMapData) is now translated in all three copies of the dialog, the same way as the mode list. Names and short labels live in `translations/v155/maps-modes.json` (`short_labels.maps`); the patch script holds no translation text.
- Default room names (`<n>DefaultName` in UTGameUI) are translated through `overrides/create-room-help.json`, keyed by the source text's SHA-256. Spectator counts drop the 人 suffix.
- Overflowing captions are shortened in `overrides/ui-short.json`. Labels that need a different short form in one movie only go in the new `overrides/ui-movie-short.json` (friends list Lvl/Menu, lobby Evts).
- The lobby event banner titles and the "loading" banners are images, not text; they are not translatable through text data.

## Round 4: every New Room option list

The dialog's own movie text was already fully English; the remaining Chinese came from game data the scripts pass in at runtime (traced in `GfxMovie_CreateRoom`, `GfxMovie_BaseRoom` and `TGOnlineChannelController.GetTargetData` / `GetTargetValueData`).

- Sub-type list, PvP modes: `Localize("TGRoomTips", "<id>PVPSubModeName")`. These keys start with a digit, so they are translated like the mode help, through `overrides/create-room-help.json` keyed by source SHA-256 (all 17 ids).
- Sub-type list, special and duel rooms: filled with each sub-mode's Chinese `MatchTypeName`. The `SetSubMatchTypeData` setter (a v1 DefineFunction, body 36 bytes) now carries the same mode lookup as the mode list, in all three copies of the dialog.
- Rule list: `TGRuleMappings` RuleNames in DefaultEngine, now a caption array whose text lives in the new `overrides/create-room-captions.json`. The rot-mode and football rule names (`KillScoreName`, `FootRuleName`) are bound in `overrides/bindings.json`.
- Rule values and respawn: number plus a TGRoomTips unit with no space between (`16Rnd`, `10min`, `50kills`, `100pts`, `5goals`, `5s`). `ScoreRuleSuffixName` was "m", which read as minutes; it is now "pts".
- Spectator default `DefaultObserverNumLoc` (0人) is now `0`.
- Cut-off captions: 子类型 Subtype (the hyphen in Sub-type wrapped), 录像功能 Record, 己方战队房间 Clan Only, and the lobby top bar 全民排位 Open (90 px box at 20 px; the tab beside it already reads Ranked, owner screenshot 2026-12-18). These are per-movie entries in `overrides/ui-movie-short.json`.
- Not text: the banner art (寒冬深入探索 and the others) and the "loading" banners are images.
- Not changed: the long TGRoomTips HTML notices (PvE hero/purgatory entry requirements) and the room-list respawn words are not part of the New Room dialog.
