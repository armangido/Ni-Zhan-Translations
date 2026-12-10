# v155 untranslated client audit

Translation main audited at `fb12026c0a99694bd268cc89f7125742464c5d30`. This is a static read-only audit of the documented v155 local client, repository catalogs and private plaintext staging.

The original 19,757-source F4 queue has **952** sources without strict active acceptance on main. The draft PR #47 head has **952** under the same acceptance tooling, including 53 report-only English pairs without a validated writer. PR #51 merged the review into main.

## Counts by category

| Group | Records | Occurrences |
| --- | ---: | ---: |
| F4 catalog | 952 | 1,329 |
| GFX writer misses | 5,073 | 8,980 |
| GFX outside writer coverage | 146 | 146 |
| Bitmap or glyph candidates | 6 | 6 |
| Config and localization | 41,542 | 57,061 |
| Loading screens | 158 | 158 |

## Counts by estimated visibility

| Group | Records | Occurrences |
| --- | ---: | ---: |
| lobby | 115 | 138 |
| menus | 13,103 | 29,162 |
| in-match | 630 | 677 |
| tooltip | 316 | 373 |
| rare | 31,400 | 34,814 |
| internal | 2,313 | 2,516 |

Catalog counts use the original queue’s occurrence definition. Config records group exact Chinese values by part, file, section and key. GFX records group values by package, movie and tag/type. The same source can occur at multiple locations or in multiple categories. Art entries count candidate movies and loading entries count skipped exports or map-level gaps. Visibility is inferred from context names. The audit did not run the client. The top 100 uses one location per distinct source so duplicate labels do not crowd out other findings.

## Coverage details

- UI inventory covered 428 packages and 646 writer-style embedded movies. The UI manifest lists 49 packages. 20 outside it had Han in parsed movie strings, bounded script candidates or UE3 names. The JSON includes per-package observations. GFX types distinguish literal labelID assignments from other strings in clips that mention labelID.
- Config and localization included 380 TGame and 23 Engine files. Staging changed 107,846 Chinese occurrences. Category 5 reports leftover compound or unsupported scalar contexts with no observed write in the same section, key, field and syntax. An unchanged context can still have a specialized writer that requires a different source, record or approved binding. Simple INI locations already have a generic writer.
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
| DefineEditText | 1,777 |
| AS constant | 1,487 |
| HTML text node | 1,044 |
| AS push | 331 |
| labelID / AS constant | 293 |
| labelID / AS push | 135 |
| clip action / AS constant | 6 |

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
| 1 | 返回上级 | CookedPC/UI/TGUI_Movies_NewUI_Two.upk / RoomList_New / DefineEditText | Back |
| 2 | 开启专家模式 | CookedPC/UI/TGUI_Movies_NewUI.upk / findRoomList / DefineEditText | Enable Expert Mode |
| 3 | 地图 | CookedPC/UI/TGUI_Movies.upk / findRoomList / PlaceObject2 / labelID / AS push | Map |
| 4 | 房间名 | CookedPC/UI/TGUI_Movies.upk / findRoomList / PlaceObject2 / labelID / AS push | Room Name |
| 5 | 地图名称 | CookedPC/UI/TGUI_Movies.upk / RoomList / DefineEditText | Map Name |
| 6 | 爆破模式 | CookedPC/UI/TGUI_Movies_NewUI_Two.upk / RoomList_New / DefineEditText | Demolition |
| 7 | 开启死亡回放 | CookedPC/UI/TGUI_Movies.upk / findRoomList / PlaceObject2 / labelID / AS constant | Enable Killcam |
| 8 | 禁用投掷武器 | CookedPC/UI/TGUI_Movies.upk / findRoomList / PlaceObject2 / labelID / AS constant | Disable Throwables |
| 9 | 允许友军伤害 | CookedPC/UI/TGUI_Movies.upk / RoomList / DefineEditText | Allow Friendly Fire |
| 10 | 生存模式 | CookedPC/UI/TGUI_Movies.upk / RoomList / DoAction / AS constant | Survival |
| 11 | 主城 | TGame/Config/DefaultSystemUpdateLabelTips.ini [TGameGfxUI.TGLobbyMoviesManager] SystemUpdateLabelTip / UpdateLabelName | Main City |
| 12 | 仓库 | TGame/Config/DefaultSystemUpdateLabelTips.ini [TGameGfxUI.TGLobbyMoviesManager] SystemUpdateLabelTip / UpdateLabelName | Armory |
| 13 | 任务 | TGame/Config/DefaultSystemUpdateLabelTips.ini [TGameGfxUI.TGLobbyMoviesManager] SystemUpdateLabelTip / UpdateLabelName | Missions |
| 14 | 商城 | TGame/Config/DefaultSystemUpdateLabelTips.ini [TGameGfxUI.TGLobbyMoviesManager] SystemUpdateLabelTip / UpdateLabelName | Store |
| 15 | 成长 | TGame/Config/DefaultSystemUpdateLabelTips.ini [TGameGfxUI.TGLobbyMoviesManager] SystemUpdateLabelTip / UpdateLabelName | Growth |
| 16 | 战队 | TGame/Config/DefaultSystemUpdateLabelTips.ini [TGameGfxUI.TGLobbyMoviesManager] SystemUpdateLabelTip / UpdateLabelName | Clan |
| 17 | 碎片 | TGame/Config/DefaultSystemUpdateLabelTips.ini [TGameGfxUI.TGLobbyMoviesManager] SystemUpdateLabelTip / UpdateLabelName | Shards |
| 18 | 伞姬 | TGame/Config/DefaultUI.ini [TGameGfxUI.GfxMovie_MainCityAvatar] .CityBossUITable / BossName | Umbrella Maiden |
| 19 | 扇姬 | TGame/Config/DefaultUI.ini [TGameGfxUI.GfxMovie_MainCityAvatar] .CityBossUITable / BossName | Fan Maiden |
| 20 | 蝎虎 | TGame/Config/DefaultUI.ini [TGameGfxUI.GfxMovie_MainCityAvatar] .CityBossUITable / BossName | Scorpion Lizard |
| 21 | 地狱使者 | TGame/Config/DefaultUI.ini [TGameGfxUI.GfxMovie_MainCityAvatar] .CityBossUITable / BossName | Hell&#x27;s Messenger |
| 22 | 死亡骑士 | TGame/Config/DefaultUI.ini [TGameGfxUI.GfxMovie_MainCityAvatar] CityBossUITable / BossName | Death Knight |
| 23 | 全民排位赛 | TGame/Config/DefaultSystemUpdateLabelTips.ini [TGameGfxUI.TGLobbyMoviesManager] SystemUpdateLabelTip / UpdateDetailDescription | Ranked Match |
| 24 | 每5分钟5点 | TGame/Config/DefaultUI.ini [TGameGfxUI.GfxMovie_MainCityPray] .PrayInfoArray / TipTextString | Every 5 minutes, 5 points |
| 25 | +2 战队城市 | TGame/Config/DefaultUI.ini [TGameGfxUI.GfxMovie_MainCityPray] .PrayInfoArray / ExtraTextString | +2 Clan City |
| 26 | +3 战队城市 | TGame/Config/DefaultUI.ini [TGameGfxUI.GfxMovie_MainCityPray] .PrayInfoArray / ExtraTextString | +3 Clan City |
| 27 | 每5分钟10点 | TGame/Config/DefaultUI.ini [TGameGfxUI.GfxMovie_MainCityPray] .PrayInfoArray / TipTextString | Every 5 minutes, 10 points |
| 28 | +30 战队城市 | TGame/Config/DefaultUI.ini [TGameGfxUI.GfxMovie_MainCityPray] .PrayInfoArray / ExtraTextString | +30 Clan City |
| 29 | 每5分钟100点 | TGame/Config/DefaultUI.ini [TGameGfxUI.GfxMovie_MainCityPray] .PrayInfoArray / TipTextString | Every 5 minutes, 100 points |
| 30 | 1000点/5分钟 | TGame/Config/DefaultUI.ini [TGameGfxUI.GfxMovie_MainCityPray] PrayInfoArray / TipTextString | 1000 points per 5 minutes |
| 31 | 0上线了 | TGame/Localization/CHT/TGameGfxUI.cht [GfxMovie_ChatBase] FriendOnlineMessageStringPart2 | — |
| 32 | 0下线了 | TGame/Localization/CHT/TGameGfxUI.cht [GfxMovie_ChatBase] FriendOnlineMessageStringPart3 | — |
| 33 | 0您的好友 | TGame/Localization/CHT/TGameGfxUI.cht [GfxMovie_ChatBase] FriendOnlineMessageStringPart1 | — |
| 34 | 0您的队友 | TGame/Localization/CHT/TGameGfxUI.cht [GfxMovie_ChatBase] TeammateOnlineMessageStringPart1 | — |
| 35 | 中获得冠军 | TGame/Localization/CHT/TGameGfxUI.cht [GfxMovie_ChatBase] HappyMatchNotificationPostText | — |
| 36 | 在欢乐挑战赛 | TGame/Localization/CHT/TGameGfxUI.cht [GfxMovie_ChatBase] HappyMatchNotificationMidText | — |
| 37 | &quot;QT快速链接,不支持大喇叭广播&quot;; | TGame/Localization/CHT/TGameGfxUI.cht [GfxMovie_ChatBase] QTNotSupportString | — |
| 38 | (Flag=20,FlashFrame=17);山海 | TGame/Config/DefaultUI.ini [TGameGfxUI.GfxMovie_ChanelRoomList] .SuitFlagToFlashMaps | — |
| 39 | (Flag=3,FlashFrame=2) ;天启套 | TGame/Config/DefaultUI.ini [TGameGfxUI.GfxMovie_ChanelRoomList] .SuitFlagToFlashMaps | — |
| 40 | (Flag=5,FlashFrame=4) ;陨星套 | TGame/Config/DefaultUI.ini [TGameGfxUI.GfxMovie_ChanelRoomList] .SuitFlagToFlashMaps | — |
| 41 | (Flag=6,FlashFrame=5) ;天帝套 | TGame/Config/DefaultUI.ini [TGameGfxUI.GfxMovie_ChanelRoomList] .SuitFlagToFlashMaps | — |
| 42 | (Flag=7,FlashFrame=6) ;天帝套 | TGame/Config/DefaultUI.ini [TGameGfxUI.GfxMovie_ChanelRoomList] .SuitFlagToFlashMaps | — |
| 43 | (Flag=8,FlashFrame=7);万象坤仪 | TGame/Config/DefaultUI.ini [TGameGfxUI.GfxMovie_ChanelRoomList] .SuitFlagToFlashMaps | — |
| 44 | (Flag=27,FlashFrame=3);伏羲四核 | TGame/Config/DefaultUI.ini [TGameGfxUI.GfxMovie_ChanelRoomList] .RoomListFrameFlagToFlashMaps | — |
| 45 | (Flag=28,FlashFrame=3);伏羲双套 | TGame/Config/DefaultUI.ini [TGameGfxUI.GfxMovie_ChanelRoomList] .RoomListFrameFlagToFlashMaps | — |
| 46 | (Flag=35,FlashFrame=5);神御双套 | TGame/Config/DefaultUI.ini [TGameGfxUI.GfxMovie_ChanelRoomList] .RoomListFrameFlagToFlashMaps | — |
| 47 | (Flag=10,FlashFrame=8);睥睨诸天 | TGame/Config/DefaultUI.ini [TGameGfxUI.GfxMovie_ChanelRoomList] .SuitFlagToFlashMaps | — |
| 48 | (Flag=22,FlashFrame=2);幻海套新增 | TGame/Config/DefaultUI.ini [TGameGfxUI.GfxMovie_ChanelRoomList] .RoomListFrameFlagToFlashMaps | — |
| 49 | (Flag=21,FlashFrame=17);山海终极 | TGame/Config/DefaultUI.ini [TGameGfxUI.GfxMovie_ChanelRoomList] .SuitFlagToFlashMaps | — |
| 50 | (Flag=22,FlashFrame=17);山海四核 | TGame/Config/DefaultUI.ini [TGameGfxUI.GfxMovie_ChanelRoomList] .SuitFlagToFlashMaps | — |
| 51 | (Flag=25,FlashFrame=20);伏羲高级 | TGame/Config/DefaultUI.ini [TGameGfxUI.GfxMovie_ChanelRoomList] .SuitFlagToFlashMaps | — |
| 52 | (Flag=26,FlashFrame=20);伏羲终极 | TGame/Config/DefaultUI.ini [TGameGfxUI.GfxMovie_ChanelRoomList] .SuitFlagToFlashMaps | — |
| 53 | (Flag=27,FlashFrame=20);伏羲四核 | TGame/Config/DefaultUI.ini [TGameGfxUI.GfxMovie_ChanelRoomList] .SuitFlagToFlashMaps | — |
| 54 | (Flag=28,FlashFrame=20);伏羲双套 | TGame/Config/DefaultUI.ini [TGameGfxUI.GfxMovie_ChanelRoomList] .SuitFlagToFlashMaps | — |
| 55 | (Flag=35,FlashFrame=22);神御双套 | TGame/Config/DefaultUI.ini [TGameGfxUI.GfxMovie_ChanelRoomList] .SuitFlagToFlashMaps | — |
| 56 | (Flag=4,FlashFrame=3) ;至尊天启套 | TGame/Config/DefaultUI.ini [TGameGfxUI.GfxMovie_ChanelRoomList] .SuitFlagToFlashMaps | — |
| 57 | (Flag=19,FlashFrame=1);幻海套新增 | TGame/Config/DefaultUI.ini [TGameGfxUI.GfxMovie_ChanelRoomList] RoomListFrameFlagToFlashMaps | — |
| 58 | (Flag=17,FlashFrame=14);幻海套高级 | TGame/Config/DefaultUI.ini [TGameGfxUI.GfxMovie_ChanelRoomList] .SuitFlagToFlashMaps | — |
| 59 | (Flag=18,FlashFrame=15);幻海套终极 | TGame/Config/DefaultUI.ini [TGameGfxUI.GfxMovie_ChanelRoomList] .SuitFlagToFlashMaps | — |
| 60 | (Flag=19,FlashFrame=16);幻海套新增 | TGame/Config/DefaultUI.ini [TGameGfxUI.GfxMovie_ChanelRoomList] .SuitFlagToFlashMaps | — |
| 61 | (Flag=32,FlashFrame=22);神御史诗套 | TGame/Config/DefaultUI.ini [TGameGfxUI.GfxMovie_ChanelRoomList] .SuitFlagToFlashMaps | — |
| 62 | (Flag=36,FlashFrame=24);圣冕史诗套 | TGame/Config/DefaultUI.ini [TGameGfxUI.GfxMovie_ChanelRoomList] .SuitFlagToFlashMaps | — |
| 63 | (Flag=38,FlashFrame=6);五核圣冕史诗套 | TGame/Config/DefaultUI.ini [TGameGfxUI.GfxMovie_ChanelRoomList] .RoomListFrameFlagToFlashMaps | — |
| 64 | (Flag=11,FlashFrame=10);异域高级契约 | TGame/Config/DefaultUI.ini [TGameGfxUI.GfxMovie_ChanelRoomList] .SuitFlagToFlashMaps | — |
| 65 | (Flag=12,FlashFrame=11);异域终级契约 | TGame/Config/DefaultUI.ini [TGameGfxUI.GfxMovie_ChanelRoomList] .SuitFlagToFlashMaps | — |
| 66 | (Flag=13,FlashFrame=12);战甲A级契约 | TGame/Config/DefaultUI.ini [TGameGfxUI.GfxMovie_ChanelRoomList] .SuitFlagToFlashMaps | — |
| 67 | (Flag=15,FlashFrame=13);战甲S级契约 | TGame/Config/DefaultUI.ini [TGameGfxUI.GfxMovie_ChanelRoomList] .SuitFlagToFlashMaps | — |
| 68 | (Flag=29,FlashFrame=21);仙女座史诗套 | TGame/Config/DefaultUI.ini [TGameGfxUI.GfxMovie_ChanelRoomList] .SuitFlagToFlashMaps | — |
| 69 | (Flag=34,FlashFrame=5);五核心神御史诗套 | TGame/Config/DefaultUI.ini [TGameGfxUI.GfxMovie_ChanelRoomList] .RoomListFrameFlagToFlashMaps | — |
| 70 | (Flag=33,FlashFrame=22);终极神御史诗套 | TGame/Config/DefaultUI.ini [TGameGfxUI.GfxMovie_ChanelRoomList] .SuitFlagToFlashMaps | — |
| 71 | (Flag=37,FlashFrame=24);终极圣冕史诗套 | TGame/Config/DefaultUI.ini [TGameGfxUI.GfxMovie_ChanelRoomList] .SuitFlagToFlashMaps | — |
| 72 | (Flag=38,FlashFrame=24);五核圣冕史诗套 | TGame/Config/DefaultUI.ini [TGameGfxUI.GfxMovie_ChanelRoomList] .SuitFlagToFlashMaps | — |
| 73 | (Flag=31,FlashFrame=4);五核心仙女座史诗套 | TGame/Config/DefaultUI.ini [TGameGfxUI.GfxMovie_ChanelRoomList] .RoomListFrameFlagToFlashMaps | — |
| 74 | (Flag=23,FlashFrame=18);赤龙战甲契约A级 | TGame/Config/DefaultUI.ini [TGameGfxUI.GfxMovie_ChanelRoomList] .SuitFlagToFlashMaps | — |
| 75 | (Flag=24,FlashFrame=19);赤龙战甲契约S级 | TGame/Config/DefaultUI.ini [TGameGfxUI.GfxMovie_ChanelRoomList] .SuitFlagToFlashMaps | — |
| 76 | (Flag=30,FlashFrame=21);终极仙女座史诗套 | TGame/Config/DefaultUI.ini [TGameGfxUI.GfxMovie_ChanelRoomList] .SuitFlagToFlashMaps | — |
| 77 | (Flag=34,FlashFrame=22);五核心神御史诗套 | TGame/Config/DefaultUI.ini [TGameGfxUI.GfxMovie_ChanelRoomList] .SuitFlagToFlashMaps | — |
| 78 | (Flag=31,FlashFrame=21);五核心仙女座史诗套 | TGame/Config/DefaultUI.ini [TGameGfxUI.GfxMovie_ChanelRoomList] .SuitFlagToFlashMaps | — |
| 79 | (Flag=9,FlashFrame=9);天权神母 这个和睥睨诸天 帧数的图片是对调的，注意下 | TGame/Config/DefaultUI.ini [TGameGfxUI.GfxMovie_ChanelRoomList] .SuitFlagToFlashMaps | — |
| 80 | 上一步 | CookedPC/UI/TGUI_Movies.upk / SystemSettings / PlaceObject2 / labelID / AS push | Back |
| 81 | 关 | CookedPC/UI/TGUI_Movies.upk / SystemSettings / PlaceObject2 / labelID / AS constant | — |
| 82 | 开 | CookedPC/UI/TGUI_Movies.upk / SystemSettings / PlaceObject2 / labelID / AS constant | — |
| 83 | 否 | CookedPC/UI/TGUI_Movies.upk / SystemSettings / PlaceObject2 / labelID / AS constant | — |
| 84 | 是 | CookedPC/UI/TGUI_Movies.upk / SystemSettings / PlaceObject2 / labelID / AS constant | — |
| 85 | 客服 | CookedPC/UI/TGUI_Movies_NewUI.upk / SystemSettings / DefineEditText | — |
| 86 | 增加 | CookedPC/UI/TGUI_Movies.upk / SystemSettings / DefineEditText | — |
| 87 | 衰减 | CookedPC/UI/TGUI_Movies.upk / SystemSettings / DefineEditText | — |
| 88 | 队友识别 | CookedPC/UI/TGUI_Movies_NewUI.upk / SystemSettings / DefineEditText | — |
| 89 | 3、账号无未完成状态订单：包括充值点券、钻石、金币，购买和消费英雄、皮肤、道具、周边商品等； | CookedPC/UI/TGUI_Movies.upk / SystemSettings / DefineEditText / HTML text node | — |
| 90 | 1、账号处于安全状态：最近两周内无开启二级密码、免密操作等敏感操作，账号为正常使用中且无被封、被盗等风险； | CookedPC/UI/TGUI_Movies.upk / SystemSettings / DefineEditText / HTML text node | — |
| 91 | 2、游戏收益已结清或得到妥善处理：包括但不限于点券、钻石、金币、道具、会员权益等收益。请您妥善处理，若未处理，视为您自愿放弃该等收益。 | CookedPC/UI/TGUI_Movies.upk / SystemSettings / DefineEditText / HTML text node | — |
| 92 | 右 | CookedPC/UI/TGUI_Movies.upk / SystemSettings / PlaceObject2 / labelID / AS constant | — |
| 93 | 左 | CookedPC/UI/TGUI_Movies.upk / SystemSettings / PlaceObject2 / labelID / AS constant | — |
| 94 | 慢走 | CookedPC/UI/TGUI_Movies.upk / SystemSettings / DefineEditText | — |
| 95 | 中文 | CookedPC/UI/TGUI_Movies.upk / SystemSettings / PlaceObject2 / labelID / AS constant | — |
| 96 | 显示 | CookedPC/UI/TGUI_Movies.upk / SystemSettings / PlaceObject2 / labelID / AS constant | — |
| 97 | 英文 | CookedPC/UI/TGUI_Movies.upk / SystemSettings / PlaceObject2 / labelID / AS constant | — |
| 98 | 换弹夹 | CookedPC/UI/TGUI_Movies.upk / SystemSettings / DefineEditText | — |
| 99 | 不显示 | CookedPC/UI/TGUI_Movies.upk / SystemSettings / PlaceObject2 / labelID / AS constant | — |
| 100 | 已适配 | CookedPC/UI/TGUI_Movies_NewUI_Two.upk / SystemSettings / PlaceObject2 / labelID / AS constant | — |

## Prioritized next steps and blockers

Score is distinct source strings estimated visible divided by relative effort (1 for wording review through 5 for consumer or art investigation). Counts are candidate unlocks, can overlap across blockers and require the listed verification. Unknown art has zero transcribed strings.

| Blocker | Records | Distinct strings | Visible strings | Effort | Score | Tool work |
| --- | ---: | ---: | ---: | ---: | ---: | --- |
| no translation | 5,069 | 2,823 | 2,822 | 1 | 2822.00 | Review exact GFX strings in context and add scoped wording with fit checks. |
| unregistered field writer | 8,437 | 7,455 | 6,159 | 4 | 1539.75 | Register the exact record and field after validating serialization and consumer use. |
| INI-only | 31,273 | 20,932 | 1,093 | 3 | 364.33 | Add a lossless writer or exact scoped mapping for the uncovered INI scalar or array. |
| map-name key | 858 | 395 | 336 | 5 | 67.20 | Prove lookup behavior and translate only the display field or renderer output. |
| item-ID mismatch or unresolved identity | 246 | 187 | 169 | 4 | 42.25 | Match item ID, original label and field scope before staging. |
| needs_review | 97 | 41 | 41 | 2 | 20.50 | Confirm canonical map wording and regenerate the title texture with read-back checks. |
| fragment/ID | 1,491 | 969 | 71 | 5 | 14.20 | Trace matching and concatenation at the consumer and preserve lookup identifiers. |
| no writer | 113 | 60 | 30 | 3 | 10.00 | Build a quote and markup-aware writer and verify the accepted wording in place. |
| format hold | 45 | 42 | 27 | 3 | 9.00 | Prove token order, delimiters and spacing and exercise a format round trip. |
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
