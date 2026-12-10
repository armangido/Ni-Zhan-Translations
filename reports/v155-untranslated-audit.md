# v155 untranslated client audit

Translation main audited at `5a85ecc7a8e77ce383b697f3bda3a8a8879afbbf`. This is a static read-only audit of the documented v155 local client, repository catalogs and private plaintext staging.

The original 19,757-source F4 queue has **952** sources without strict active acceptance on main. The draft PR #47 head has **952** under the same acceptance tooling, including 53 report-only English pairs without a validated writer. PR #51 merged the review into main.

## Counts by category

| Group | Records | Occurrences |
| --- | ---: | ---: |
| F4 catalog | 952 | 1,329 |
| GFX writer misses | 1,460 | 3,577 |
| GFX outside writer coverage | 146 | 146 |
| Bitmap or glyph candidates | 6 | 6 |
| Config and localization | 36,237 | 40,921 |
| Loading screens | 158 | 158 |

## Counts by estimated visibility

| Group | Records | Occurrences |
| --- | ---: | ---: |
| lobby | 59 | 73 |
| menus | 6,065 | 10,626 |
| in-match | 499 | 501 |
| tooltip | 150 | 202 |
| rare | 29,873 | 32,219 |
| internal | 2,313 | 2,516 |

Catalog counts use the original queue’s occurrence definition. Config records group exact Chinese values by part, file, section and key. GFX records group values by package, movie and tag/type. The same source can occur at multiple locations or in multiple categories. Art entries count candidate movies and loading entries count skipped exports or map-level gaps. Visibility is inferred from context names. The audit did not run the client. The top 100 uses one location per distinct source so duplicate labels do not crowd out other findings.

## Coverage details

- UI inventory covered 428 packages and 646 writer-style embedded movies. The UI manifest lists 49 packages. 20 outside it had Han in parsed movie strings, bounded script candidates or UE3 names. The JSON includes per-package observations. GFX types distinguish literal labelID assignments from other strings in clips that mention labelID.
- Config and localization included 380 TGame and 23 Engine files. Staging changed 123,845 Chinese occurrences. Category 5 reports leftover compound or unsupported scalar contexts with no observed write in the same section, key, field and syntax. An unchanged context can still have a specialized writer that requires a different source, record or approved binding. Simple INI locations already have a generic writer.
- The private F4 export recorded 8 decode failures. The configuration counts also track missing or mismatched originals and input files without readable INI sections.
- Loading covered 322 map-name entries and 322 original packages. The loading manifest lists 208. Chinese names are catalog proxies for artwork. A blank source means no verified transcription.
- Hashed text includes possible personal handles and sensitive-looking values. GFX tag tallies distinguish bounded AVM1 action evidence from weak UTF-8 byte runs. Binary art and unknown encodings remain unconfirmed. Unparsed action candidates may need manual verification. Fonts and images were not extracted.

### PlaceObject and other skipped writer tags

| Tag | Refusal | Action Han | UTF-8 candidate | Tags |
| --- | --- | --- | --- | ---: |
| PlaceObject3 | PlaceObject3 with filters | False | False | 22 |
| PlaceObject3 | clip action record overruns tag | False | False | 10 |
| PlaceObject3 | clip action record overruns tag | True | False | 4 |

The JSON lists counts for every unhandled tag code. Detection in opaque assets is incomplete.

### F4 holds on main

| Hold | Sources |
| --- | ---: |
| fragment/ID | 484 |
| item-ID mismatch or unresolved identity | 187 |
| map-name key | 81 |
| unregistered field writer | 67 |
| no writer | 60 |
| format hold | 42 |
| INI-only | 16 |
| possible personal handle | 15 |

### Parsed GFX misses by string type

| String type | Records |
| --- | ---: |
| AS constant | 498 |
| HTML text node | 459 |
| AS push | 331 |
| DefineEditText | 171 |
| labelID / AS push | 1 |

### Loading outcomes

| Outcome | Count |
| --- | ---: |
| approved packages absent from loading manifest | 11 |
| manifest-matched approved maps | 208 |
| needs_review | 74 |
| no LoadingWord | 29 |
| unbuildable: loading writer error | 1 |
| unbuildable: unreadable LoadingWord | 22 |
| unbuildable: unsupported PF_DXT5 1024x128 | 1 |
| unbuildable: unsupported PF_DXT5 512x136 | 2 |
| unbuildable: unsupported PF_DXT5 512x256 | 1 |
| unbuildable: unsupported PF_DXT5 512x512 | 5 |

## Top 100 visible untranslated items

| Rank | Chinese | Location | English suggestion |
| ---: | --- | --- | --- |
| 1 | 伞姬 | TGame/Config/DefaultUI.ini [TGameGfxUI.GfxMovie_MainCityAvatar] .CityBossUITable / BossName | Umbrella Maiden |
| 2 | 扇姬 | TGame/Config/DefaultUI.ini [TGameGfxUI.GfxMovie_MainCityAvatar] .CityBossUITable / BossName | Fan Maiden |
| 3 | 蝎虎 | TGame/Config/DefaultUI.ini [TGameGfxUI.GfxMovie_MainCityAvatar] .CityBossUITable / BossName | Scorpion Lizard |
| 4 | 地狱使者 | TGame/Config/DefaultUI.ini [TGameGfxUI.GfxMovie_MainCityAvatar] .CityBossUITable / BossName | Hell&#x27;s Messenger |
| 5 | 每5分钟5点 | TGame/Config/DefaultUI.ini [TGameGfxUI.GfxMovie_MainCityPray] .PrayInfoArray / TipTextString | Every 5 minutes, 5 points |
| 6 | +2 战队城市 | TGame/Config/DefaultUI.ini [TGameGfxUI.GfxMovie_MainCityPray] .PrayInfoArray / ExtraTextString | +2 Clan City |
| 7 | +3 战队城市 | TGame/Config/DefaultUI.ini [TGameGfxUI.GfxMovie_MainCityPray] .PrayInfoArray / ExtraTextString | +3 Clan City |
| 8 | 每5分钟10点 | TGame/Config/DefaultUI.ini [TGameGfxUI.GfxMovie_MainCityPray] .PrayInfoArray / TipTextString | Every 5 minutes, 10 points |
| 9 | +30 战队城市 | TGame/Config/DefaultUI.ini [TGameGfxUI.GfxMovie_MainCityPray] .PrayInfoArray / ExtraTextString | +30 Clan City |
| 10 | 每5分钟100点 | TGame/Config/DefaultUI.ini [TGameGfxUI.GfxMovie_MainCityPray] .PrayInfoArray / TipTextString | Every 5 minutes, 100 points |
| 11 | 0上线了 | TGame/Localization/CHT/TGameGfxUI.cht [GfxMovie_ChatBase] FriendOnlineMessageStringPart2 | — |
| 12 | 0下线了 | TGame/Localization/CHT/TGameGfxUI.cht [GfxMovie_ChatBase] FriendOnlineMessageStringPart3 | — |
| 13 | 0您的好友 | TGame/Localization/CHT/TGameGfxUI.cht [GfxMovie_ChatBase] FriendOnlineMessageStringPart1 | — |
| 14 | 0您的队友 | TGame/Localization/CHT/TGameGfxUI.cht [GfxMovie_ChatBase] TeammateOnlineMessageStringPart1 | — |
| 15 | 中获得冠军 | TGame/Localization/CHT/TGameGfxUI.cht [GfxMovie_ChatBase] HappyMatchNotificationPostText | — |
| 16 | 在欢乐挑战赛 | TGame/Localization/CHT/TGameGfxUI.cht [GfxMovie_ChatBase] HappyMatchNotificationMidText | — |
| 17 | &quot;QT快速链接,不支持大喇叭广播&quot;; | TGame/Localization/CHT/TGameGfxUI.cht [GfxMovie_ChatBase] QTNotSupportString | — |
| 18 | (Flag=20,FlashFrame=17);山海 | TGame/Config/DefaultUI.ini [TGameGfxUI.GfxMovie_ChanelRoomList] .SuitFlagToFlashMaps | — |
| 19 | (Flag=3,FlashFrame=2) ;天启套 | TGame/Config/DefaultUI.ini [TGameGfxUI.GfxMovie_ChanelRoomList] .SuitFlagToFlashMaps | — |
| 20 | (Flag=5,FlashFrame=4) ;陨星套 | TGame/Config/DefaultUI.ini [TGameGfxUI.GfxMovie_ChanelRoomList] .SuitFlagToFlashMaps | — |
| 21 | (Flag=6,FlashFrame=5) ;天帝套 | TGame/Config/DefaultUI.ini [TGameGfxUI.GfxMovie_ChanelRoomList] .SuitFlagToFlashMaps | — |
| 22 | (Flag=7,FlashFrame=6) ;天帝套 | TGame/Config/DefaultUI.ini [TGameGfxUI.GfxMovie_ChanelRoomList] .SuitFlagToFlashMaps | — |
| 23 | (Flag=8,FlashFrame=7);万象坤仪 | TGame/Config/DefaultUI.ini [TGameGfxUI.GfxMovie_ChanelRoomList] .SuitFlagToFlashMaps | — |
| 24 | (Flag=27,FlashFrame=3);伏羲四核 | TGame/Config/DefaultUI.ini [TGameGfxUI.GfxMovie_ChanelRoomList] .RoomListFrameFlagToFlashMaps | — |
| 25 | (Flag=28,FlashFrame=3);伏羲双套 | TGame/Config/DefaultUI.ini [TGameGfxUI.GfxMovie_ChanelRoomList] .RoomListFrameFlagToFlashMaps | — |
| 26 | (Flag=35,FlashFrame=5);神御双套 | TGame/Config/DefaultUI.ini [TGameGfxUI.GfxMovie_ChanelRoomList] .RoomListFrameFlagToFlashMaps | — |
| 27 | (Flag=10,FlashFrame=8);睥睨诸天 | TGame/Config/DefaultUI.ini [TGameGfxUI.GfxMovie_ChanelRoomList] .SuitFlagToFlashMaps | — |
| 28 | (Flag=22,FlashFrame=2);幻海套新增 | TGame/Config/DefaultUI.ini [TGameGfxUI.GfxMovie_ChanelRoomList] .RoomListFrameFlagToFlashMaps | — |
| 29 | (Flag=21,FlashFrame=17);山海终极 | TGame/Config/DefaultUI.ini [TGameGfxUI.GfxMovie_ChanelRoomList] .SuitFlagToFlashMaps | — |
| 30 | (Flag=22,FlashFrame=17);山海四核 | TGame/Config/DefaultUI.ini [TGameGfxUI.GfxMovie_ChanelRoomList] .SuitFlagToFlashMaps | — |
| 31 | (Flag=25,FlashFrame=20);伏羲高级 | TGame/Config/DefaultUI.ini [TGameGfxUI.GfxMovie_ChanelRoomList] .SuitFlagToFlashMaps | — |
| 32 | (Flag=26,FlashFrame=20);伏羲终极 | TGame/Config/DefaultUI.ini [TGameGfxUI.GfxMovie_ChanelRoomList] .SuitFlagToFlashMaps | — |
| 33 | (Flag=27,FlashFrame=20);伏羲四核 | TGame/Config/DefaultUI.ini [TGameGfxUI.GfxMovie_ChanelRoomList] .SuitFlagToFlashMaps | — |
| 34 | (Flag=28,FlashFrame=20);伏羲双套 | TGame/Config/DefaultUI.ini [TGameGfxUI.GfxMovie_ChanelRoomList] .SuitFlagToFlashMaps | — |
| 35 | (Flag=35,FlashFrame=22);神御双套 | TGame/Config/DefaultUI.ini [TGameGfxUI.GfxMovie_ChanelRoomList] .SuitFlagToFlashMaps | — |
| 36 | (Flag=4,FlashFrame=3) ;至尊天启套 | TGame/Config/DefaultUI.ini [TGameGfxUI.GfxMovie_ChanelRoomList] .SuitFlagToFlashMaps | — |
| 37 | (Flag=19,FlashFrame=1);幻海套新增 | TGame/Config/DefaultUI.ini [TGameGfxUI.GfxMovie_ChanelRoomList] RoomListFrameFlagToFlashMaps | — |
| 38 | (Flag=17,FlashFrame=14);幻海套高级 | TGame/Config/DefaultUI.ini [TGameGfxUI.GfxMovie_ChanelRoomList] .SuitFlagToFlashMaps | — |
| 39 | (Flag=18,FlashFrame=15);幻海套终极 | TGame/Config/DefaultUI.ini [TGameGfxUI.GfxMovie_ChanelRoomList] .SuitFlagToFlashMaps | — |
| 40 | (Flag=19,FlashFrame=16);幻海套新增 | TGame/Config/DefaultUI.ini [TGameGfxUI.GfxMovie_ChanelRoomList] .SuitFlagToFlashMaps | — |
| 41 | (Flag=32,FlashFrame=22);神御史诗套 | TGame/Config/DefaultUI.ini [TGameGfxUI.GfxMovie_ChanelRoomList] .SuitFlagToFlashMaps | — |
| 42 | (Flag=36,FlashFrame=24);圣冕史诗套 | TGame/Config/DefaultUI.ini [TGameGfxUI.GfxMovie_ChanelRoomList] .SuitFlagToFlashMaps | — |
| 43 | (Flag=38,FlashFrame=6);五核圣冕史诗套 | TGame/Config/DefaultUI.ini [TGameGfxUI.GfxMovie_ChanelRoomList] .RoomListFrameFlagToFlashMaps | — |
| 44 | (Flag=11,FlashFrame=10);异域高级契约 | TGame/Config/DefaultUI.ini [TGameGfxUI.GfxMovie_ChanelRoomList] .SuitFlagToFlashMaps | — |
| 45 | (Flag=12,FlashFrame=11);异域终级契约 | TGame/Config/DefaultUI.ini [TGameGfxUI.GfxMovie_ChanelRoomList] .SuitFlagToFlashMaps | — |
| 46 | (Flag=13,FlashFrame=12);战甲A级契约 | TGame/Config/DefaultUI.ini [TGameGfxUI.GfxMovie_ChanelRoomList] .SuitFlagToFlashMaps | — |
| 47 | (Flag=15,FlashFrame=13);战甲S级契约 | TGame/Config/DefaultUI.ini [TGameGfxUI.GfxMovie_ChanelRoomList] .SuitFlagToFlashMaps | — |
| 48 | (Flag=29,FlashFrame=21);仙女座史诗套 | TGame/Config/DefaultUI.ini [TGameGfxUI.GfxMovie_ChanelRoomList] .SuitFlagToFlashMaps | — |
| 49 | (Flag=34,FlashFrame=5);五核心神御史诗套 | TGame/Config/DefaultUI.ini [TGameGfxUI.GfxMovie_ChanelRoomList] .RoomListFrameFlagToFlashMaps | — |
| 50 | (Flag=33,FlashFrame=22);终极神御史诗套 | TGame/Config/DefaultUI.ini [TGameGfxUI.GfxMovie_ChanelRoomList] .SuitFlagToFlashMaps | — |
| 51 | (Flag=37,FlashFrame=24);终极圣冕史诗套 | TGame/Config/DefaultUI.ini [TGameGfxUI.GfxMovie_ChanelRoomList] .SuitFlagToFlashMaps | — |
| 52 | (Flag=38,FlashFrame=24);五核圣冕史诗套 | TGame/Config/DefaultUI.ini [TGameGfxUI.GfxMovie_ChanelRoomList] .SuitFlagToFlashMaps | — |
| 53 | (Flag=31,FlashFrame=4);五核心仙女座史诗套 | TGame/Config/DefaultUI.ini [TGameGfxUI.GfxMovie_ChanelRoomList] .RoomListFrameFlagToFlashMaps | — |
| 54 | (Flag=23,FlashFrame=18);赤龙战甲契约A级 | TGame/Config/DefaultUI.ini [TGameGfxUI.GfxMovie_ChanelRoomList] .SuitFlagToFlashMaps | — |
| 55 | (Flag=24,FlashFrame=19);赤龙战甲契约S级 | TGame/Config/DefaultUI.ini [TGameGfxUI.GfxMovie_ChanelRoomList] .SuitFlagToFlashMaps | — |
| 56 | (Flag=30,FlashFrame=21);终极仙女座史诗套 | TGame/Config/DefaultUI.ini [TGameGfxUI.GfxMovie_ChanelRoomList] .SuitFlagToFlashMaps | — |
| 57 | (Flag=34,FlashFrame=22);五核心神御史诗套 | TGame/Config/DefaultUI.ini [TGameGfxUI.GfxMovie_ChanelRoomList] .SuitFlagToFlashMaps | — |
| 58 | (Flag=31,FlashFrame=21);五核心仙女座史诗套 | TGame/Config/DefaultUI.ini [TGameGfxUI.GfxMovie_ChanelRoomList] .SuitFlagToFlashMaps | — |
| 59 | (Flag=9,FlashFrame=9);天权神母 这个和睥睨诸天 帧数的图片是对调的，注意下 | TGame/Config/DefaultUI.ini [TGameGfxUI.GfxMovie_ChanelRoomList] .SuitFlagToFlashMaps | — |
| 60 | 中 | CookedPC/UI/TGUI_Movies.upk / SystemSettings / DoAction / AS constant | — |
| 61 | 低 | CookedPC/UI/TGUI_Movies.upk / SystemSettings / DoAction / AS constant | — |
| 62 | 关 | CookedPC/UI/TGUI_Movies_NewUI.upk / SystemSettings / DoAction / AS constant | — |
| 63 | 开 | CookedPC/UI/TGUI_Movies_NewUI.upk / SystemSettings / DoAction / AS constant | — |
| 64 | 全部 | TGame/Config/DefaultUI.ini [TGameGfxUI_New.TGUI_MenuHelp] .ShopMainMenuList / Name | All |
| 65 | 竹町阁 | TGame/Config/DefaultGame.ini [UTGame.UTGameViewportClient] +LoadingTexSettings / NickName | Bamboo Town Pavilion |
| 66 | 冰雪世界 | TGame/Config/DefaultGame.ini [UTGame.UTGameViewportClient] +LoadingTexSettings / NickName | Snow World |
| 67 | 变异地带 | TGame/Config/DefaultGame.ini [UTGame.UTGameViewportClient] +LoadingTexSettings / NickName | Mutation Zone |
| 68 | 寒风车站 | TGame/Config/DefaultGame.ini [UTGame.UTGameViewportClient] +LoadingTexSettings / NickName | Cold Wind Station |
| 69 | 欢乐海岸 | TGame/Config/DefaultGame.ini [UTGame.UTGameViewportClient] +LoadingTexSettings / NickName | Happy Coast |
| 70 | 海滨小镇 | TGame/Config/DefaultGame.ini [UTGame.UTGameViewportClient] +LoadingTexSettings / NickName | Beach town |
| 71 | 缤纷乐园 | TGame/Config/DefaultGame.ini [UTGame.UTGameViewportClient] +LoadingTexSettings / NickName | Colorful Paradise |
| 72 | 考古基地 | TGame/Config/DefaultGame.ini [UTGame.UTGameViewportClient] +LoadingTexSettings / NickName | Archaeological Base |
| 73 | 魔都惊魂 | TGame/Config/DefaultGame.ini [UTGame.UTGameViewportClient] +LoadingTexSettings / NickName | Metropolis Terror |
| 74 | 伦敦 | TGame/Config/DefaultGame.ini [UTGame.UTGameViewportClient] +LoadingTexSettings / NickName | London |
| 75 | 监狱 | TGame/Config/DefaultGame.ini [UTGame.UTGameViewportClient] +LoadingTexSettings / NickName | Prison |
| 76 | 集市 | TGame/Config/DefaultGame.ini [UTGame.UTGameViewportClient] +LoadingTexSettings / NickName | Marketplace |
| 77 | 武器 | TGame/Config/DefaultUI.ini [TGameGfxUI_New.TGUI_MenuHelp] .ShopMainMenuList / Name | Weapons |
| 78 | 角色 | TGame/Config/DefaultUI.ini [TGameGfxUI_New.TGUI_MenuHelp] .ShopMainMenuList / Name | Characters |
| 79 | 道具 | TGame/Config/DefaultUI.ini [TGameGfxUI_New.TGUI_MenuHelp] .ShopMainMenuList / Name | Items |
| 80 | 冰工厂 | TGame/Config/DefaultGame.ini [UTGame.UTGameViewportClient] +LoadingTexSettings / NickName | Ice Factory |
| 81 | 大都会 | TGame/Config/DefaultGame.ini [UTGame.UTGameViewportClient] +LoadingTexSettings / NickName | Metropolis |
| 82 | 樱之城 | TGame/Config/DefaultGame.ini [UTGame.UTGameViewportClient] +LoadingTexSettings / NickName | Sakura City |
| 83 | 游乐园 | TGame/Config/DefaultGame.ini [UTGame.UTGameViewportClient] +LoadingTexSettings / NickName | Amusement Park |
| 84 | 火车站 | TGame/Config/DefaultGame.ini [UTGame.UTGameViewportClient] +LoadingTexSettings / NickName | Train Station |
| 85 | 空间站 | TGame/Config/DefaultGame.ini [UTGame.UTGameViewportClient] +LoadingTexSettings / NickName | Space station |
| 86 | 老城区 | TGame/Config/DefaultGame.ini [UTGame.UTGameViewportClient] +LoadingTexSettings / NickName | Old Town |
| 87 | 训练场 | TGame/Config/DefaultGame.ini [UTGame.UTGameViewportClient] +LoadingTexSettings / NickName | Training Ground |
| 88 | 飞雪谷 | TGame/Config/DefaultGame.ini [UTGame.UTGameViewportClient] +LoadingTexSettings / NickName | Flying Snow Valley |
| 89 | 仓储中心 | TGame/Config/DefaultGame.ini [UTGame.UTGameViewportClient] +LoadingTexSettings / NickName | Armory Center |
| 90 | 客运中心 | TGame/Config/DefaultGame.ini [UTGame.UTGameViewportClient] +LoadingTexSettings / NickName | Passenger Terminal |
| 91 | 暗月荒镇 | TGame/Config/DefaultGame.ini [UTGame.UTGameViewportClient] +LoadingTexSettings / NickName | Dark Moon Deserted Town |
| 92 | 核能电站 | TGame/Config/DefaultGame.ini [UTGame.UTGameViewportClient] +LoadingTexSettings / NickName | Nuclear Power Plant |
| 93 | 沙漠神殿 | TGame/Config/DefaultGame.ini [UTGame.UTGameViewportClient] +LoadingTexSettings / NickName | Desert Temple |
| 94 | 沙漠集市 | TGame/Config/DefaultGame.ini [UTGame.UTGameViewportClient] +LoadingTexSettings / NickName | Desert Bazaar |
| 95 | 活死人城 | TGame/Config/DefaultGame.ini [UTGame.UTGameViewportClient] +LoadingTexSettings / NickName | City of the Living Dead |
| 96 | 浦东小镇 | TGame/Config/DefaultGame.ini [UTGame.UTGameViewportClient] +LoadingTexSettings / NickName | Pudong town |
| 97 | 研究中心 | TGame/Config/DefaultGame.ini [UTGame.UTGameViewportClient] +LoadingTexSettings / NickName | Research Center |
| 98 | 联盟大厦 | TGame/Config/DefaultGame.ini [UTGame.UTGameViewportClient] +LoadingTexSettings / NickName | Alliance Building |
| 99 | 航空母舰 | TGame/Config/DefaultGame.ini [UTGame.UTGameViewportClient] +LoadingTexSettings / NickName | Aircraft Carrier |
| 100 | 血腥突击 | TGame/Config/DefaultGame.ini [UTGame.UTGameViewportClient] +LoadingTexSettings / NickName | Bloody Assault |

## Prioritized next steps and blockers

Score is distinct source strings estimated visible divided by relative effort (1 for wording review through 5 for consumer or art investigation). Counts are candidate unlocks, can overlap across blockers and require the listed verification. Unknown art has zero transcribed strings.

| Blocker | Records | Distinct strings | Visible strings | Effort | Score | Tool work |
| --- | ---: | ---: | ---: | ---: | ---: | --- |
| no translation | 1,456 | 921 | 920 | 1 | 920.00 | Review exact GFX strings in context and add scoped wording with fit checks. |
| unregistered field writer | 3,211 | 3,084 | 2,969 | 4 | 742.25 | Register the exact record and field after validating serialization and consumer use. |
| INI-only | 31,273 | 20,932 | 1,093 | 3 | 364.33 | Add a lossless writer or exact scoped mapping for the uncovered INI scalar or array. |
| map-name key | 854 | 395 | 336 | 5 | 67.20 | Prove lookup behavior and translate only the display field or renderer output. |
| item-ID mismatch or unresolved identity | 190 | 187 | 165 | 4 | 41.25 | Match item ID, original label and field scope before staging. |
| needs_review | 97 | 41 | 41 | 2 | 20.50 | Confirm canonical map wording and regenerate the title texture with read-back checks. |
| fragment/ID | 1,473 | 969 | 53 | 5 | 10.60 | Trace matching and concatenation at the consumer and preserve lookup identifiers. |
| no writer | 113 | 60 | 30 | 3 | 10.00 | Build a quote and markup-aware writer and verify the accepted wording in place. |
| format hold | 44 | 42 | 27 | 3 | 9.00 | Prove token order, delimiters and spacing and exercise a format round trip. |
| unbuildable LoadingWord | 32 | 26 | 26 | 4 | 6.50 | Inspect the exact refusal and validate the affected package or field. |
| replacement retains Chinese | 4 | 2 | 2 | 1 | 2.00 | Review the residual Chinese in existing GFX wording. |
| writer skipped tag | 4 | 1 | 1 | 4 | 0.25 | Parse the skipped placement/action safely and verify record lengths. |
| Chinese package identifier | 142 | 0 | 0 | 4 | 0.00 | Inspect the exact refusal and validate the affected package or field. |
| bitmap or glyph candidate | 6 | 0 | 0 | 5 | 0.00 | Inspect the screen visually and confirm caption-bearing assets or glyph runs. |
| no LoadingWord | 29 | 0 | 0 | 5 | 0.00 | Trace which asset supplies this map title. |
| possible personal handle | 31 | 0 | 0 | 5 | 0.00 | Verify display-name status locally and keep the source private. |

## Reproduce

Use the v155 game root documented by the existing loading tests and the private, manifest-verified F4 plaintext export. Run the current `nzqq_tr.py stage --all` for TGame and Engine into separate scratch directories under a single staging root. Supply those roots to the audit with Pillow available.

```sh
python3 tools/audit_v155_untranslated.py --game "$GAME" --export "$EXPORT" --staging "$STAGING" --report-dir "$REPORTS"
```
