# v155 GFX UI translation review

The category-2 `no translation` audit falls from **5,069 to 1,456 records** (2,827 to 925 exact source strings). This is reviewed offline coverage, not a claim that every visible client string is now English.

Added **1,760 GFX-only exact mappings** (including **46 complete HTML mappings** covering 28 coherent texts) and **196 labelID captions**. The lookup order is labelID (caption path only), UI-short, UI-GFX, then the existing glossary. Only the lookup extension changes the UI writer; package formats and patch algorithms are unchanged.

## Before and after by visibility

| Visibility | Before records | After records | Before occurrences | After occurrences |
| --- | ---: | ---: | ---: | ---: |
| lobby | 44 | 0 | 53 | 0 |
| in-match | 105 | 8 | 150 | 8 |
| menus | 4,833 | 1,428 | 8,680 | 3,542 |
| tooltip | 81 | 14 | 84 | 14 |
| rare | 0 | 0 | 0 | 0 |
| internal | 6 | 6 | 9 | 9 |

Visibility is the original audit heuristic. Names inferred as menus can be internal symbols, diagnostics, or designer fixtures. Source counts in different groups may overlap.

## Decisions and validation

- Formatting checks cover every shipped GFX and labelID pair: placeholders, numeric tokens, HTML tags and attributes, entities, and CR/LF sequences. Surrounding source whitespace is retained by the existing writer.
- 46 complete HTML overrides preserve each original tag byte-for-byte and translate coherent sentences across broken text nodes. Single-character text objects and unrecoverable truncated sentences remain held.
- 13 proven ActionScript linkage names are excluded globally. `查看信息` and `祈愿` retain caption-only translations. The read-only identifier review covered 639 movies and 279,192 action blocks, with no parser errors.
- Width generation checked 26,694 labels. Existing audit debt decreased from 24,096 to 24,095; there are no new unapproved source/English/location combinations. 80 exact source/English allowances retain reasons. This is a heuristic, not a pixel-fit guarantee.
- Full suite: 265 tests, 0 skipped. The ordinary `--check` width option still fails on historical debt; `--update-existing` refuses new debt and refreshes the baseline without discarding prior locations.
- UI package outputs were rebuilt in memory and re-parsed; source hashes must still match the pinned v155 manifest. No game installation was modified.
- Packed F4 work is independently documented in [v155-f4-translate-20261210.md](v155-f4-translate-20261210.md). Its exact-context and pack/read-back counts are separate from GFX audit coverage.

## Top 50 visible translations for owner review

| Chinese | English | Surface |
| --- | --- | --- |
| 开启专家模式 | Expert Mode | GFX |
| 返回上级 | Back | GFX |
| 允许友军伤害 | Friendly Fire | GFX |
| 地图 | Map | labelID |
| 地图名称 | Map Name | GFX |
| 开启死亡回放 | Killcam | labelID |
| 房间名 | Room | labelID |
| 爆破模式 | Defusal | GFX |
| 生存模式 | Survival | GFX |
| 禁用投掷武器 | No Grenades | labelID |
| 军衔等级 | Rank | GFX |
| 玩家昵称 | Nickname | GFX |
| 本局头衔 | Title | GFX |
| 杀敌 | Kills | GFX |
| 观看者 | Spect. | GFX |
| xx小时 | xx hr | GFX |
| 合作特权加成： | Partner bonus: | GFX |
| 本局排名 | Rank | GFX |
| 阵营昵称1 | Side 1 | GFX |
| 111分钟 | 111 min | GFX |
| A级：红色核心受损 | A: Red core damaged | GFX |
| SSS级: 获得三个炼狱专属宝箱 | SSS: Earn three Inferno chests | GFX |
| SSS级：没有核心受到损伤 | SSS: No cores damaged | GFX |
| SSS级：获得三个炼狱专属宝箱 | SSS: Earn three Inferno chests | GFX |
| SS级 : 获得两个炼狱专属宝箱 | SS: Earn two Inferno chests | GFX |
| SS级：获得二个炼狱专属宝箱 | SS: Earn two Inferno chests | GFX |
| SS级：黄色核心没有损坏 | SS: Yellow core intact | GFX |
| S级 &nbsp;: 获得一个炼狱专属宝箱 | S &nbsp;: Earn one Inferno chest | GFX |
| S级：红色核心没有受损 | S: Red core intact | GFX |
| S级：获得一个炼狱专属宝箱 | S: Earn one Inferno chest | GFX |
| 任务提示：获取失败 | Mission hint: Could not load | GFX |
| 其他加成： | Other bonuses: | GFX |
| 其他特殊加成： | Other special bonuses: | GFX |
| 其它科技点加成： | Other tech point bonuses: | GFX |
| 其它进化点加成： | Other evolution point bonuses: | GFX |
| 功绩战力： | Merit power: | GFX |
| 基础GP： | Base GP: | GFX |
| 基础科技点： | Base tech points: | GFX |
| 基础经验： | Base EXP: | GFX |
| 基础进化点： | Base evolution points: | GFX |
| 天梯赛每日阵营首胜 | Daily Ladder Faction First Win | GFX |
| 录像控制面板 | Replay Panel | GFX |
| 恭喜112！！ | Congrats, 112!! | GFX |
| 您今天还没有任何游戏战绩哦！赶快去战斗吧，亲 | No matches played today. Join a battle! | GFX |
| 您的下一个目标 | Your Next Goal | GFX |
| 战队基础GP加成： | Clan base GP bonus: | GFX |
| 战队基础经验加成： | Clan base EXP bonus: | GFX |
| 战队组队经验加成： | Clan party EXP bonus: | GFX |
| 时光流金无积分 | Gilded: No Score | GFX |
| 时光流金无评价 | Gilded: Unrated | GFX |

## Remaining sources and reasons

The following list is complete for the after-audit category-2 `no translation` set, grouped by stripped source. Personal-looking, trace, path, and long fixture values are identified by SHA-256 rather than repeated literally. The JSON companion retains record/occurrence counts and relative movie locations for every row.

| Source or SHA-256 | Reason | Remaining records |
| --- | --- | ---: |
| ---- 政实容究精调技投半众语形往具际议标算近注识候非织深具原书消构影调半千记断具写技研影界离除切育办低何参影千织投调极书究千传议消影理证调究影记织近消技证标往众界究影育半众低调具际近众半投非具织何往参育低书 | Nonsensical randomized developer text. | 1 |
| 1.首胜奖励首胜奖励1 ⏎ 2.首胜奖励2 ⏎ 3.首胜奖励3 ⏎ 4.首胜奖励4 | Repeated designer placeholder rewards. | 2 |
| 1M呵 | Nonsensical developer test token. | 1 |
| SHA-256 150705c9a59bc2cdb941317dca145ec1f9d27e91b1923575f286f46eb8aee772 | Internal designer fixture or ActionScript symbol/trace | 4 |
| 4. 排行榜每日结算？ | Unconfirmed designer question about daily leaderboard settlement. | 2 |
| 4. 武器的 | fragmented HTML node; requires enclosing text translation | 2 |
| SHA-256 e247cc49366b87a2d7bd68099114e875f7c6e5b4cbb5c9393d140ee9ca07fe83 | Internal debug trace. | 1 |
| SHA-256 9c866900119cc8aae7f962dd2641963fb294475e669db2f23224daa1bf2f3a66 | Internal debug trace. | 1 |
| SHA-256 0e873348ff21bfd0ac89e9f3f09382b68c61204776aea3f569ff5b7af82957cf | Internal debug trace. | 1 |
| SHA-256 839c59e8c02bbc7077cd699b70e004074f8347c60394c06a2377ad4875d905e3 | Internal debug trace. | 1 |
| SHA-256 bd9713c2d10aa24a6a2e846b334ea10d4bcc815bb1ca3948cd1cecdf1f2c3b1b | Internal debug trace. | 1 |
| SHA-256 7d039a56e19e8acb0ee516f9410b2e557d036dede473ff91e0780b325c3619bc | Internal debug trace. | 1 |
| Anim_蜉灵1 | ActionScript animation identifier. | 2 |
| Anim_蜉灵2 | ActionScript animation identifier. | 2 |
| Anim_蜉灵3 | ActionScript animation identifier. | 2 |
| Anim_蜉灵4 | ActionScript animation identifier. | 2 |
| Anim_蜉灵5 | ActionScript animation identifier. | 2 |
| SHA-256 9bab1647f87d26b344729fa449b2171c9c93b84207257c0d7abf1d363f0dd56e | Internal designer fixture or ActionScript symbol/trace | 5 |
| SHA-256 8ae53118dc326878679bd32974ad18989aa3cafe946b65ba6c28086a31879c34 | Internal designer fixture or ActionScript symbol/trace | 3 |
| SHA-256 97fbfdbe5a325cff110ebda52c87f32d612ec626598f0c27cc2b63622f15247a | Internal designer fixture or ActionScript symbol/trace | 13 |
| ButtonCloseX 新版 | ActionScript button instance name. | 1 |
| ButtonCloseX 经典 | ActionScript button instance name. | 1 |
| ButtonFadeIn 副本 | ActionScript button instance name. | 1 |
| SHA-256 1679c4e5ad888ce28a8eb6e1c6d1c1c7992b29b732dc60b71a351038b0db5043 | Internal designer fixture or ActionScript symbol/trace | 3 |
| SHA-256 b1ff2750d82c13c3191a4d70aa7da230779a11e0ce06e6343a15a6613b98f98e | Internal designer fixture or ActionScript symbol/trace | 3 |
| SHA-256 d81b755837f03a8c6d01ffd51d228afdd2f1cddb99be2e614b88bb6583733e3d | Internal designer fixture or ActionScript symbol/trace | 3 |
| SHA-256 e6e075b3bfaaacd78bffe4757eb2824495ebe2617b1ef266ea54755b0950ca6d | Internal designer fixture or ActionScript symbol/trace | 9 |
| ButtonNormal 地图选择 | ActionScript button instance name. | 2 |
| ButtonNormal4 副本 | ActionScript button instance name. | 2 |
| SHA-256 829a5df2dff758a3e243a4f0dfabbfa148e316ff234b71adf17f83bff6d225c7 | Internal designer fixture or ActionScript symbol/trace | 9 |
| SHA-256 8429ac79cfde59df5a840db7effe6620c448ab45b782dde1687701dca0f6b4c1 | Internal designer fixture or ActionScript symbol/trace | 5 |
| SHA-256 97bae7e3f6c340e033c3909c34a6edd0f1510d8b613bf626394a6c0826144e5d | Internal designer fixture or ActionScript symbol/trace | 4 |
| SHA-256 d193deeb6b3f9e27b997183263224ca95d142a183338cef19b66fa899efb439e | Internal designer fixture or ActionScript symbol/trace | 5 |
| ButtonNormal_2 副本 | ActionScript button instance name. | 2 |
| ButtonNormal_Fearless 副本 | ActionScript button instance name. | 2 |
| ButtonNormal_Record 副本 | ActionScript button instance name. | 2 |
| ButtonNormal_Record 副本 2 | ActionScript button instance name. | 1 |
| ButtonNormal_透明 | ActionScript button instance name. | 1 |
| ButtonNormal兑换 | ActionScript button instance name. | 1 |
| ButtonNormal礼包 | ActionScript button instance name. | 1 |
| ButtonPageLeft 副本 | ActionScript button instance name. | 2 |
| SHA-256 5586e12d04a41959d7cbb91b8b542fb2271562421f68f2e5f550f9c78bb759e2 | Internal designer fixture or ActionScript symbol/trace | 5 |
| SHA-256 e0eff6d8f1da7e433dead46c71ca30ad31caa8eff241fa93a189504b13492cda | Internal designer fixture or ActionScript symbol/trace | 5 |
| SHA-256 e64929010c3248a165503da60d093bec524157feb4dff2197bf3e0cf7c3313cf | Internal designer fixture or ActionScript symbol/trace | 5 |
| ButtonTeamBig1 副本 | ActionScript button instance name. | 1 |
| SHA-256 6a647e27d5aeea2f0215842cd94bd138990b847ca487a66f09b5352146c7f4b0 | Internal designer fixture or ActionScript symbol/trace | 8 |
| SHA-256 129f90fe4f861398524ebe7b5241c64be3f971f0de91bfb8ed059b9a024d51dc | Internal designer fixture or ActionScript symbol/trace | 5 |
| Button_Common_DisbandTeam 副本 | ActionScript button instance name. | 2 |
| Button_Common_DisbandTeam 副本 2 | ActionScript button instance name. | 2 |
| Button_新版 副本 | ActionScript button instance name. | 2 |
| Button_经典 | ActionScript button instance name. | 2 |
| SHA-256 9009e157ad7ed6e9d8e394bd9b26a7dc94399888cab2e7cac53fa8a9739b7048 | Internal designer fixture or ActionScript symbol/trace | 5 |
| Button僚机 | ActionScript button instance name. | 2 |
| Button共创 | ActionScript button instance name. | 1 |
| Button加号 | ActionScript button instance name. | 1 |
| Button卡牌 副本 | ActionScript button instance name. | 1 |
| Button卸下蜉灵 | ActionScript button instance name. | 2 |
| Button图鉴 | ActionScript button instance name. | 1 |
| Button好感度 | ActionScript button instance name. | 2 |
| Button好感度无字 | ActionScript button instance name. | 1 |
| Button宠物按钮 | ActionScript button instance name. | 2 |
| Button展开按钮 | ActionScript button instance name. | 1 |
| Button往期轮回 | ActionScript button instance name. | 1 |
| Button技能仓库按钮 | ActionScript button instance name. | 1 |
| Button换肤 | ActionScript button instance name. | 2 |
| Button换肤Tips | ActionScript button instance name. | 1 |
| Button收起按钮 | ActionScript UI instance name. | 1 |
| Button染色 | ActionScript button instance name. | 2 |
| Button染色无字 | ActionScript UI instance name. | 1 |
| Button树按钮 | ActionScript button instance name. | 2 |
| SHA-256 05a4d5270e2270db4e437dae9c1f76f98008647eeb454d25b60f746706a60a58 | Internal designer fixture or ActionScript symbol/trace | 6 |
| Button获取记忆 | ActionScript button instance name. | 2 |
| Button蜉灵培养 | ActionScript button instance name. | 2 |
| Button裂口按钮 | ActionScript button instance name. | 2 |
| SHA-256 1679c0c79890b70047d33e0fddcd6573cd0fbf3c1d905b4c8802f2d1504f9644 | Internal designer fixture or ActionScript symbol/trace | 3 |
| Button解锁 | ActionScript button instance name. | 2 |
| SHA-256 60dda0d5bfb4afc513a3adae75738daa9badfee0374cf3f0d83b71d682bdd2d9 | Internal designer fixture or ActionScript symbol/trace | 4 |
| Button详情展示 | ActionScript UI instance name. | 1 |
| Button详情收起 | ActionScript UI instance name. | 1 |
| SHA-256 501b8f8aa902b2dc3abf60d3fcfa33136d79fb5f1e253020c1b2639bb7ef5840 | Internal designer fixture or ActionScript symbol/trace | 8 |
| Button问号 | ActionScript UI instance name. | 1 |
| Button领取僚机 | ActionScript UI instance name. | 1 |
| Button默认 | ActionScript UI instance name. | 1 |
| ChipListItemRenderer 副本 | ActionScript UI instance name. | 1 |
| ChipRanderItem 副本 | ActionScript UI instance name. | 1 |
| SHA-256 c445e7a53a029166e90d6ca29a8c21307bb5e80f09617ad7def03cb4242b0869 | Internal designer fixture or ActionScript symbol/trace | 3 |
| ElementalBoostName名字 | Internal ElementalBoostName developer placeholder. | 1 |
| SHA-256 89537661b29058e5de8cebfd0cc6abd899f8fee4853e3d9be336ec3a4085bf19 | Internal debug trace containing code-state diagnostics or a developer handle. | 1 |
| SHA-256 f1cbf3551b38ac49c5bdf17c18f9f677d19ce5b04e24e8b38440b034e58e0d10 | Internal debug trace containing code-state diagnostics or a developer handle. | 1 |
| SHA-256 eaf4364c93d3ab96ef44b0c370d5c5a298f877cab474f9169f982fd358da6642 | Internal debug trace containing code-state diagnostics or a developer handle. | 1 |
| SHA-256 c152fca87c7f12dc3e3b28e9701cba57f31379db9822496f70449161f55b6a55 | Internal debug trace containing code-state diagnostics or a developer handle. | 1 |
| SHA-256 04b994adedd5aa873a434a05fa4af3ac4f74a8a7688916dc06074ae035e9f43a | Internal debug trace containing code-state diagnostics or a developer handle. | 1 |
| SHA-256 7a3a595a05fae97d6310a57e5054a265bf30fbdc639b3b7761fea30ec0c5ecc9 | Internal designer fixture or ActionScript symbol/trace | 3 |
| Item_浮游2 | ActionScript item instance name. | 2 |
| Item_蜉灵培养 | ActionScript item instance name. | 2 |
| Item_裂隙漫游 | ActionScript item instance name. | 2 |
| SHA-256 59bf0aa02846fe2ebf5c0be8788fe55cb8cfef9c934ce97daf0d77782da856a7 | Internal debug trace containing code-state diagnostics or a developer handle. | 1 |
| SHA-256 4c7277a7ddd688eb21d71b183238566fe0b37ac456c6f6147e6dcc21fbb52000 | Internal debug trace containing code-state diagnostics or a developer handle. | 1 |
| SHA-256 40fa7098e9f639a18ed572d064d2446d97b915cec8274c9d752e91e514eedc58 | Internal debug trace containing code-state diagnostics or a developer handle. | 1 |
| SHA-256 05fe4f850b7fa58a481d064d7e7e9c12276ac36718d8f611a8582b7f5ab6c0f1 | Internal debug trace containing code-state diagnostics or a developer handle. | 1 |
| LockMc_1 副本 | ActionScript UI instance name. | 1 |
| LockMc_2 副本 | ActionScript UI instance name. | 1 |
| MainListButton 副本 | ActionScript UI instance name. | 1 |
| SHA-256 de97c51e17d54ebf6d0808d5681a1d50d8a3d36cef26afb74b991706fdf810cb | Internal designer fixture or ActionScript symbol/trace | 3 |
| MarkSystemTabBtn 副本 | ActionScript UI instance name. | 1 |
| OKBtn 副本 | ActionScript button instance name. | 2 |
| RadioButtonSkinned 副本 | ActionScript UI instance name. | 1 |
| RadioButtonTabNew方案 | ActionScript UI instance name. | 1 |
| RadioButtonTab_均衡 | ActionScript UI instance name. | 1 |
| RadioButtonTab_爆发 | ActionScript UI instance name. | 1 |
| RadioButtonTab_续航 | ActionScript UI instance name. | 1 |
| RadioButton_A 副本 | ActionScript UI instance name. | 1 |
| SHA-256 14c6ff15090947c946a54c4f81c538df6d6757c50b62e5847ef26105f2d02f9c | Personal-looking source withheld by audit; retain SHA-256 identity only. | 1 |
| SHA-256 1dfdceaeb1c888efbbe78006df0535959dce4b9ca6546fb7f3fcff4ff06b9566 | Personal-looking source withheld by audit; retain SHA-256 identity only. | 1 |
| SHA-256 47a041514aef4ad22003bfebcd0c3efcd89d8b819d961adc678f12383603d78c | Personal-looking source withheld by audit; retain SHA-256 identity only. | 1 |
| SHA-256 db4799c54bee84fa9df76e6ae3bbe1283b88e1bbaaf21cb0d2521250126c2b1b | Personal-looking source withheld by audit; retain SHA-256 identity only. | 1 |
| SHA-256 9c26dca44cd0bad68a39db52bf3cdd1807b8baa2ad7c4967f9a0adcbf2a70098 | Internal developer test trace. | 1 |
| SHA-256 7166bae2543c2c3254f61c280fc5776d1b240f065630a0725e6b08af4ea09bbe | Repeated designer placeholder skill description. | 1 |
| SHA-256 ca4b124737cf5af959d26b2ae5f3ad51f805c46de0d562abb7f9b4a51f99d9ac | Internal designer fixture or ActionScript symbol/trace | 3 |
| Title大家记得记得大家大家大家大家的大家的的大家大家的的的的的的的大家的 | Repeated designer placeholder title. | 2 |
| UILoader 副本 | ActionScript loader instance name. | 2 |
| UILoader 购买广告 | ActionScript loader instance name. | 1 |
| SHA-256 d5da4ebef0e106112ee5a96e199e98c6e36b67d37f8193e36e0502384608da19 | Internal designer fixture or ActionScript symbol/trace | 3 |
| SHA-256 a4ca351531f5b5d8ada044fcb27d791ffb5e26f154787a6e9058c827d27fd673 | Internal designer fixture or ActionScript symbol/trace | 3 |
| SHA-256 37d2138c510811d00e5e8222d2ae17d3664d6951f37ccaa3996e5afd8d058cfd | Internal debug trace containing code-state diagnostics or a developer handle. | 1 |
| SHA-256 c9c3639a959f34f2e1d1934768c38ee3116a2c533dfc84e65f2400729624e277 | Internal debug trace containing code-state diagnostics or a developer handle. | 1 |
| SHA-256 c5442eb42491fdfa0216e89c969560905a4c7b1b3ca20e8cfa51c4bd4b38b4a8 | Internal debug trace containing code-state diagnostics or a developer handle. | 1 |
| SHA-256 80c0038d88dc21d5d41360e77eb7a4fec4904893269f4f35e6aee93274db5efb | Internal debug trace containing code-state diagnostics or a developer handle. | 1 |
| SHA-256 31b0a3bbc84684e56e42080bd7fe01def6587fdd9f80fded324fcb9710b95e20 | Internal debug trace containing code-state diagnostics or a developer handle. | 1 |
| SHA-256 df7c01c5f10f71e6d3e3943c391e443a0e10b9576da53bcc37defbb5485e1a31 | Internal debug trace containing code-state diagnostics or a developer handle. | 1 |
| SHA-256 af7f1027061e50bbac188be7f312dc22c3d22d505fe2695b3885cf1226664c13 | Internal debug trace containing code-state diagnostics or a developer handle. | 1 |
| SHA-256 6ae9a8a5e69e43cbfaae99e6bf8cc1abd351691e45276590805ff41c933f04a1 | Internal debug trace containing code-state diagnostics or a developer handle. | 1 |
| SHA-256 c0077b1310882be23336a49bda0c1cb684bae1f18c8268c7198fb24674c6eb80 | Internal debug trace containing code-state diagnostics or a developer handle. | 1 |
| SHA-256 ef02c51d0d14d1fdc2130bd4ab5b50425df0a7199b16bcedd7d331617771e167 | Internal debug trace containing code-state diagnostics or a developer handle. | 1 |
| SHA-256 19c330f5b6392afeae18caa5ce2796ae3900d004b990d46c31e6c55b33fd1cba | Internal debug trace containing code-state diagnostics or a developer handle. | 1 |
| SHA-256 1cf429a9c0a02a47fed44b526ecf8489695a048d9272e063c0a6ce556718ebd7 | Internal debug trace containing code-state diagnostics or a developer handle. | 1 |
| SHA-256 8259d070e3842966621a0a50d74c1281313a16d1578b8f294e4a4f9327ffc59d | Internal debug trace containing code-state diagnostics or a developer handle. | 1 |
| SHA-256 26051e3e7dd2fbc5422eb74c026f57037ae03587169da1aa980067d887fe590e | Internal debug trace containing code-state diagnostics or a developer handle. | 1 |
| SHA-256 067555cc06c2bbb56ed15c6444bbec8b9c4d3eb5cd08ad95d1ab04921b21c966 | Internal debug trace containing code-state diagnostics or a developer handle. | 1 |
| SHA-256 92ece2bf481b0fa15f549b1fbb2cdbf790e56a81bb14317a2dd3c34ed21755a5 | Internal debug trace containing code-state diagnostics or a developer handle. | 1 |
| SHA-256 c519bcf90ce019bd3aa4103a072f7315dbf9c5e123daf919a024801d05daf377 | Internal debug trace containing code-state diagnostics or a developer handle. | 1 |
| SHA-256 30751b329959bf72e286f34365dce9f2eedcc486fa2aadd9471fae7c4231b580 | Internal debug trace containing code-state diagnostics or a developer handle. | 1 |
| SHA-256 4efdf34ed19b1c6498bb2bbb51475d863cf644e0d90cf01eb21de69b2d7fd1b7 | Internal debug trace containing code-state diagnostics or a developer handle. | 1 |
| SHA-256 a40b2cefaa9917cc40dfb88acc4ef5d17d349416f20147dc6140f8720b840ba9 | Internal debug trace containing code-state diagnostics or a developer handle. | 1 |
| SHA-256 0e65207c49cc5d28f32f5f77ec4076729611eb855275d1491595e3347a264369 | Internal debug trace containing code-state diagnostics or a developer handle. | 1 |
| SHA-256 832965833aabdbe3c0d3fe474557f0d2c25b56533ac9a5f1043567c4ddb01682 | Internal debug trace containing code-state diagnostics or a developer handle. | 1 |
| SHA-256 331bada400327c00fac1397d81e47b4fcc3979526ef23b5599e281a7fa93990d | Internal debug trace containing code-state diagnostics or a developer handle. | 1 |
| SHA-256 be47485bdaa22a91778cd1d49f3dcb090d55d8e25b5c53a3b37088b591469a83 | Internal debug trace containing code-state diagnostics or a developer handle. | 1 |
| SHA-256 d68879b53151d467ce16fa1933899e29fddb6c783a3273596ccd89fbb4989bb1 | Internal debug trace containing code-state diagnostics or a developer handle. | 1 |
| SHA-256 6b70a6b8dd55411d51e0f5c6bd91f4842273f0da7432f2c2490bba9f4aec214c | Internal debug trace containing code-state diagnostics or a developer handle. | 1 |
| SHA-256 4122456b75bc54998a7b899e1a90d51fe83cd86827c8869f387b4eba89da22e2 | Internal debug trace containing code-state diagnostics or a developer handle. | 1 |
| SHA-256 02cf55500c982f645adcc9a13cb6e9999c4882bf32b7697ce3d3bdfe67089ee9 | Internal debug trace containing code-state diagnostics or a developer handle. | 1 |
| SHA-256 776cb9966152364015946a387bd6c6a12d67180fb843c787a654187da85d1bd2 | Internal debug trace containing code-state diagnostics or a developer handle. | 1 |
| SHA-256 41f39f239b295d7ced324b5f2589fe29755f223f656cff28f13b6f5db0059413 | Internal debug trace containing code-state diagnostics or a developer handle. | 1 |
| SHA-256 c9cf72d3d06774185242289e76afa6af3fbf784f59b6e7ea3ef221a5166f49d4 | Internal debug trace containing code-state diagnostics or a developer handle. | 1 |
| SHA-256 066d60320a41321091e7e5b1cd2fa2aeccb0fe28c1a64dd7a93dd569d19fbea4 | Internal debug trace containing code-state diagnostics or a developer handle. | 1 |
| SHA-256 de503a13b0e90c00767359841e7836e27d63da0c06d631246f0edb3105012f49 | Internal debug trace containing code-state diagnostics or a developer handle. | 1 |
| SHA-256 effb238d850aad63cda99234bcb9dc1b540722536c990118e93217cfbe1eb0fa | Internal debug trace containing code-state diagnostics or a developer handle. | 1 |
| SHA-256 c0b71dbca8e8ce6773f7ea6e12664361c4cd32c84e6ada3b33cf40f1bb5bedc2 | Internal debug trace containing code-state diagnostics or a developer handle. | 1 |
| SHA-256 9407888b8d66cb88f32e062cb727d34457f752fdb494cf3e9661c99e53e97260 | Internal debug trace containing code-state diagnostics or a developer handle. | 1 |
| SHA-256 baded20dfb7fe1df881e733fba71fa1515272740a2fac39016fb74d2f0fb9606 | Internal debug trace containing code-state diagnostics or a developer handle. | 1 |
| SHA-256 9f9464988397f77607fb6427a5c1be99bf11c88bd173666142ac0d27075d1e46 | Internal debug trace containing code-state diagnostics or a developer handle. | 1 |
| SHA-256 167adff17c33e98b817a3a44136a5cfdbc24b7328f065c3948a3b73b08c14a56 | Internal debug trace containing code-state diagnostics or a developer handle. | 1 |
| SHA-256 f0b0b28538031995e6fbaf08985a637f25a27ab2f4e3ffdc838100efa6aac267 | Internal debug trace containing code-state diagnostics or a developer handle. | 1 |
| SHA-256 fc30c501ffded1381b37178babdabe0a7d65a164dad8b04a352f56abde7b3ba9 | Internal debug trace containing code-state diagnostics or a developer handle. | 1 |
| SHA-256 93146a7ddd734bc7c6f3e23bff0c65d4163b29522beda8bc7fd063e25e91302d | Internal debug trace containing code-state diagnostics or a developer handle. | 1 |
| SHA-256 2f19c29553974ab5acf69d12e2097bf549568584ff8dc4cbe84fbe21bb28fc2d | Internal debug trace containing code-state diagnostics or a developer handle. | 1 |
| SHA-256 158fef537e2e77abdc75437579b7ed78a49b05943a92990a215f8c88a129ba41 | Internal debug trace containing code-state diagnostics or a developer handle. | 1 |
| SHA-256 05eeb58c3903882cb2477f4210e8b6a95fa86ff516f050104da410d9309cee5e | Embedded development fixture containing personal-looking player handles and IDs. | 2 |
| SHA-256 ecd88663dabacd4dd9213dda5981a7703698af3f9579bd899cda7916ae48f255 | Embedded development fixture containing personal-looking player handles and IDs. | 2 |
| SHA-256 cd0795ab7d0ee3a6009174225277b957e25df405fcd9c538397cf154e7dbb3e9 | Internal designer fixture or ActionScript symbol/trace | 4 |
| SHA-256 c06ce8fab90e07f78feb62a258ee843bbbe7042c48bbd08d9165ecc44deb1c49 | Internal numeric-panel debug marker. | 2 |
| SHA-256 0b93a912fb18df3469c53641ebb7840de4492d5ed425fa463d391bc3e01c542f | Internal numeric-panel debug marker. | 2 |
| SHA-256 1c6a0a8860c7a030845ae083110008adb9bacb8d9b5cd9d01fb344a3334ea4fd | Internal numeric-panel debug marker. | 2 |
| SHA-256 c96bf5828775b85f929b59ec8c8aa44c474b64ca4fbc01fda701c1954ef568d8 | Internal numeric-panel debug marker. | 2 |
| SHA-256 584b811abc9a25d2de28e6f01c28a1789ce51953dcd9fdbfd5448c457296bef7 | Internal debug trace containing code-state diagnostics or a developer handle. | 1 |
| SHA-256 bb6ce3d3b715f9e11063da1f9c0e8de7b52545e0b08fa5c62444d184a17353ce | Internal debug trace containing code-state diagnostics or a developer handle. | 1 |
| SHA-256 7d483c8a24c1d7454eef02d3580294010d2c87c6079a6c7dead850b683a3d931 | Internal debug trace containing code-state diagnostics or a developer handle. | 1 |
| SHA-256 9e0065285dd4559b0242f6a8d7572503ae8c52587ab37a5c00dfc20e78b4c437 | Internal debug trace containing code-state diagnostics or a developer handle. | 1 |
| SHA-256 1ecef4436acf58707eaf501fa964091466fbf4f7a10262ba8d97dde8c9f99d43 | Internal debug trace containing code-state diagnostics or a developer handle. | 1 |
| SHA-256 4e3aed22c4494a1fa25b30b7f76f1f81e7ff7ab03e970e41d305812f8720e2bf | Internal debug trace containing code-state diagnostics or a developer handle. | 1 |
| SHA-256 ee556b1e4536090a4643cca046a7255587c716cbfc906327a371b60d19349c37 | Internal debug trace containing code-state diagnostics or a developer handle. | 1 |
| SHA-256 e49e4872a71f7316fc655baf1b02d66d22c7a8ddc532e1e6bdd26a8a7e02f20e | Internal debug trace containing code-state diagnostics or a developer handle. | 1 |
| SHA-256 19e177929555f2cafecf641f2c7cf7a36e82b8149c8393caf8a0d343fa149fa1 | Internal debug trace containing code-state diagnostics or a developer handle. | 1 |
| SHA-256 d47cfc47a04d7cbcaa59d995f777f7b0c0b50cd5a2b4046e7d3672896845c472 | Internal debug trace containing code-state diagnostics or a developer handle. | 1 |
| SHA-256 7f13a4327e5f90050faff427aeca8a71a4d5222b501aec2db77d73a586b7a74d | Internal debug trace containing code-state diagnostics or a developer handle. | 1 |
| SHA-256 fabd5afc8c50f0b133b5f1ea21e529857c7568e884334d433f217da6e5a9879a | Internal debug trace containing code-state diagnostics or a developer handle. | 1 |
| SHA-256 f7e7fbf2fe3790dbda979712ff260b14e216cbba6d84e38e943103ce4ac75673 | Internal debug trace containing code-state diagnostics or a developer handle. | 1 |
| SHA-256 713cb30ea00ebb466a0c0ffd264fce8cb054f520cdf851c9575f83caa6d7c569 | Internal debug trace containing code-state diagnostics or a developer handle. | 1 |
| SHA-256 a4bb0f2185bc6da19611337fa4bb7388a16fe9cfc16ff4688be8e73b5bd51ab6 | Internal debug trace containing code-state diagnostics or a developer handle. | 1 |
| SHA-256 fd2b708537b4785eb910d5e6aef33548e870f54b70cba1e0247dcbf9894e8c57 | Internal debug trace. | 2 |
| SHA-256 53b181a40bbd1bf0efa6adc45a65c316ba19bb31f1e97cea70188edd96fee3bc | Internal debug trace containing code-state diagnostics or a developer handle. | 1 |
| SHA-256 18fc0d75d32e013c266b1aef390c5f39bf7e67c2c9edd63f2a56f3223744f792 | Internal debug trace containing code-state diagnostics or a developer handle. | 1 |
| SHA-256 48f54347f26be6ee4612adbe28099d4df3541b9a1d222daf0e6c0e40c46fdf05 | Internal debug trace containing code-state diagnostics or a developer handle. | 1 |
| SHA-256 e809d0a7846faebc12e99a34940356fd67e62898d55cd0be15b9a9c6ff9bf619 | Internal debug trace containing code-state diagnostics or a developer handle. | 1 |
| SHA-256 61deeff2d25a62103c1ed39ab2d9e5cc814ee4ab860936d3b46e51f9baccb4af | Internal debug trace. | 2 |
| SHA-256 a997fa0f1ea606286209eb3cd1bbd4ccbb22e9647860727ce82b5a0f10cd413a | Internal debug trace containing code-state diagnostics or a developer handle. | 1 |
| SHA-256 2b5894689e340555be49af9eaaceb4322ca48cc03fc9b25e9b572ad7a118c858 | Internal debug trace containing code-state diagnostics or a developer handle. | 1 |
| SHA-256 32f269565533c1d3b6b9db4f5b20886544c28159c834ec444fd7e6582148c8ce | Internal debug trace containing code-state diagnostics or a developer handle. | 1 |
| SHA-256 cef2a2868e50476c5c871c667b925158efe023a1ea6f2743532c64040f76d5b6 | Internal debug trace containing code-state diagnostics or a developer handle. | 1 |
| SHA-256 d71e8ac0c9c6a9b517413ff893ebaac9ebc08913dde74baae16de320717bd0bc | Internal debug trace containing code-state diagnostics or a developer handle. | 1 |
| SHA-256 7ac56233b13b8e061de91590f42b59fd0c9a9d31f8a68d7d424ebf8c8089c5b0 | Internal debug trace containing code-state diagnostics or a developer handle. | 1 |
| SHA-256 e83f0be04c6c86668772ecb81dd2cec71d04fbd71e4028532365b8fcb3ca9059 | Internal debug trace containing code-state diagnostics or a developer handle. | 1 |
| SHA-256 270493c76ab68b5809e058efefe958e3fc982f691b28387e5b67a427b6a108d4 | Internal debug trace containing code-state diagnostics or a developer handle. | 1 |
| SHA-256 cc5fe7268729881edca5190c01c66b9d9ddc98ce32b81e865cf3c71660655c9b | Internal debug trace containing code-state diagnostics or a developer handle. | 1 |
| SHA-256 41d8d8306e18c4a5110e3023e7c6e94b3c5d5ee2efd7717e9b38bd110bc92270 | Internal debug trace containing code-state diagnostics or a developer handle. | 1 |
| SHA-256 12cdc6d8a0372b482219608fee34cda4cb4689180d4d1e4a3999032e01b4c6df | Internal debug trace containing code-state diagnostics or a developer handle. | 1 |
| SHA-256 e2cef38b52127e4277eb9020039c43faa318fc6ffbdd62eaefc25993ad5379ae | Internal debug trace containing code-state diagnostics or a developer handle. | 1 |
| SHA-256 334e0781e87a01d6483b3b02750365faeea9a5c9e967aaa50064e0e48231b415 | Internal debug trace containing code-state diagnostics or a developer handle. | 1 |
| SHA-256 ec3b3e6878f0a5ab496fe87a8c7813b8ef52cb1753703d74cdb91caac838c7c6 | Internal debug trace containing code-state diagnostics or a developer handle. | 1 |
| SHA-256 6c7f305987b8444f5436ba79db19fbce8948bbc6bd3f4bac2e9390a49e599506 | Internal debug trace containing code-state diagnostics or a developer handle. | 1 |
| SHA-256 9dce7e896fa572ed0a7981845cf108e712cbf75f8c15daa419938749428ced64 | Internal designer fixture or ActionScript symbol/trace | 5 |
| SHA-256 f741a400edae8c0b062a42208d237c59a2e131bbcaa40fedbf9bbefa70d7098c | Internal designer fixture or ActionScript symbol/trace | 5 |
| SHA-256 d5b48d4a4d71d20e13e2a6f2356a92f9af6e5b0b2e06fe51e8f77ad91269c74b | Internal debug trace containing code-state diagnostics or a developer handle. | 1 |
| SHA-256 4ecc27987d7b4d450ba3ec8e6813a36a1654da177e607a027ec82d6a0fcf943e | Internal debug trace containing code-state diagnostics or a developer handle. | 1 |
| SHA-256 d772fa62d3e55dd52e7dc1acd70bc26a51e6ffe05f35e33ad3a685e30c5a55fa | Internal debug trace containing code-state diagnostics or a developer handle. | 1 |
| SHA-256 01fed3f652e9b3297d918e7cb4587fb94b5e37acaf9585fbe9c5650d56a9a384 | Internal debug trace containing code-state diagnostics or a developer handle. | 1 |
| SHA-256 048b484ef9405da92f614b67d9bfac08159d8d00001bb12b1d9cb20096acf55e | Internal debug trace containing code-state diagnostics or a developer handle. | 1 |
| SHA-256 219aa6e3f7b4e297f908b90d11abd12a940132d790ed826a99845a164cfb6012 | Internal debug trace containing code-state diagnostics or a developer handle. | 1 |
| SHA-256 7421212cadfa5d76b1ee7521cad4749ad01b6a5cca0160162d888eaaed3a6a86 | Internal debug trace containing code-state diagnostics or a developer handle. | 1 |
| SHA-256 33a39365968874aa02aae93b49f9eb59385a64c67c7959fc5a587fff851eaca9 | Internal debug trace containing code-state diagnostics or a developer handle. | 1 |
| SHA-256 5273c03e0e54ad5deb435b8e0c12952ea6622f068c061541f53e53a5a831d864 | Internal debug trace containing code-state diagnostics or a developer handle. | 1 |
| SHA-256 3d914b4d6491639e8ed5e88de300c365bc73aa1eb959ba1fddb4b48687dafe5c | Internal debug trace containing code-state diagnostics or a developer handle. | 1 |
| SHA-256 ccce1640e626fb6cad5cedfb1b3a8a8153a3eaa9fb24837ac2a72f47c6244152 | Internal debug trace containing code-state diagnostics or a developer handle. | 1 |
| SHA-256 8c6ee5d0d30e4fea2fbde750982a1c4ad438e5a9f3fd96eabfdb0e23cde47b0e | Internal debug trace containing code-state diagnostics or a developer handle. | 1 |
| SHA-256 2acfa39e441cb0440d5f65632a1e3fa6c4735380b832b1e908c0fb7c3773446f | Internal debug trace containing code-state diagnostics or a developer handle. | 1 |
| SHA-256 ab91da148de1c86487f94ff58e9647ab1bb69be362446c93e56bd2f78d314b8b | Internal debug trace containing code-state diagnostics or a developer handle. | 1 |
| SHA-256 595891113a4dd48175e4e69f967eac241e843a38017d5a63d3eb5e4335d6c52b | Internal debug trace containing code-state diagnostics or a developer handle. | 1 |
| SHA-256 406606fad7af4aca76ec71741dcd0cb6571132cf5d8027ce5d755cdd80fc6df7 | Internal debug trace containing code-state diagnostics or a developer handle. | 1 |
| SHA-256 156f57ad4fc3f8f19c24b500df6755b3d09f68cb37a1ed27613efd75c85d69ff | Internal debug trace containing code-state diagnostics or a developer handle. | 1 |
| SHA-256 74a79f9ebaf1a575c27c7023763ffa5ce67c80096a6516f8400a8d3cdf697d77 | Internal debug trace containing code-state diagnostics or a developer handle. | 1 |
| SHA-256 b4897c6de22bdf70d6ffd5d7621be9a51d12731c27dfc0bfe1a1a688b54fd662 | Internal debug trace containing code-state diagnostics or a developer handle. | 1 |
| SHA-256 0c0e1cea2b01fd4d627719aacd4ed61e31c45d3f0a5d01864745ae6f975f48f6 | Internal debug trace containing code-state diagnostics or a developer handle. | 1 |
| SHA-256 9bb0de0790a317474bc4b0438801d043c41ae99c267f0ce195d6ed5ec1500ae3 | Internal debug trace containing code-state diagnostics or a developer handle. | 1 |
| SHA-256 76229a34cdfb4f9c0f03f371741f613c02bd79831e839c015dfb5e5d450af3b2 | Internal debug trace containing code-state diagnostics or a developer handle. | 1 |
| textField我 | Developer textField test label. | 1 |
| SHA-256 60d81dc71c5b43336dd1ade0a3c0883fb59e30060d1f6f7c25a08cf3e9b26f0a | Internal debug trace containing a developer handle. | 1 |
| SHA-256 b3cd06f8a3b87306be69a11ffb85bbfefadc677445a215387eccf7a624caab45 | Internal debug trace containing a developer handle. | 1 |
| SHA-256 6f890b41d468812962cda5f881952ea84e2ca653c066f745bcf0855a1d150ce0 | Internal debug trace containing code-state diagnostics or a developer handle. | 1 |
| SHA-256 0427473add18589e28e6ae41d5df714ab8d9f3ea1edd58bb0fb6bcb6fd8f5bc3 | Internal debug trace containing code-state diagnostics or a developer handle. | 1 |
| tips区域 | ActionScript tooltip-region instance name. | 1 |
| xxxxxT+6技能持续时间内玩家造成的伤害增加。生效模式：全猎场(含赛季) | Designer placeholder skill description prefixed xxxxx. | 1 |
| xxx时间后重置 | Designer placeholder for an unspecified xxx reset time. | 2 |
| xx碎片*9 | Designer placeholder for an unspecified xx shard name. | 2 |
| SHA-256 fe2ff8e50b4f8735b383a491b347826932a0f05c071fc2e8560351c5709cc67b | ActionScript instance name containing a developer handle. | 2 |
| 一 | fragmented HTML node; requires enclosing text translation | 1 |
| SHA-256 4fc9d8955b6155d931b24a583a6ad872f7d77fd4e4562cf8f619faa9c1a2cdc7 | Internal designer fixture or ActionScript symbol/trace | 2 |
| SHA-256 df4f59a3b419832de4f2f458d268222a9dc94ea6a032bf257a0f26cc408b9629 | Internal designer fixture or ActionScript symbol/trace | 2 |
| 一二三四五六 | Designer placeholder Chinese numerals. | 1 |
| 一二三四五六七八... | Designer numeric-sequence placeholder, possibly a mock player name. | 2 |
| SHA-256 c3c377ab78a968b1c417802c5d703356788951a84376639168beda68973b8bd1 | Internal designer fixture or ActionScript symbol/trace | 1 |
| 一二三四五六七八九十一二三四 | Designer placeholder of repeated Chinese numerals. | 2 |
| 一二三四五六七八九十一二三四五六七八九十一二三四五六七八九十一二三四五六七八九十一二三四五六七八九十一二三四五六七八九十一二三四五六七八九十一二三四五六七八九十一二三四五六七八九十一二三四五六七八九十一二三四五六七八九十一二三四五六七八九十一二三四五六 | Repeated designer placeholder Chinese numerals. | 1 |
| 一二三四五六七八赠送 | Designer placeholder gift label of repeated Chinese numerals. | 2 |
| 一二三四五六八九 | Designer placeholder of repeated Chinese numerals. | 1 |
| SHA-256 0c0068dee11edc24fd95b0d1bc9cb957afd166bd0e9939efd8d5808cada5ac2c | Internal designer fixture or ActionScript symbol/trace | 4 |
| SHA-256 febba7611483156b6735426069c2f0dd96cb2755b75754d91c7d1d5282503d63 | Internal designer fixture or ActionScript symbol/trace | 3 |
| SHA-256 1ff19ac1319db750cf6ddf4293a3dab122cd0879c3363afe37edc0b4995c9f30 | Internal designer fixture or ActionScript symbol/trace | 1 |
| 一，二，三， ⏎ 四，五，六， ⏎ 四，五，六， ⏎ 四，五，六， ⏎ 四，五，六， ⏎ 四，五，六 | Designer placeholder of repeated Chinese numerals. | 2 |
| 不 | Fragmented text; requires enclosing text or layout context | 3 |
| SHA-256 f29d2b12b42e1fb26d24328c2954f12f8823c6471e4499695b62d70b5e39a79d | Personal-looking clan/player name in a sample scoreboard. | 2 |
| SHA-256 61f9422a33821378824fcce4b6f41e6fcf20104ec0a99765d7924cd395fdc992 | Internal designer fixture or ActionScript symbol/trace | 3 |
| 世 | Fragmented text; requires enclosing text or layout context | 2 |
| 两 | Fragmented text; requires enclosing text or layout context | 1 |
| 中 | Context-dependent single glyph occurs in narrative/help layouts and settings; requires location-aware mapping | 5 |
| 中级任务：一二三四五六八九十一二三四五六八九十 ⏎ 完成进度：44/55 | Designer placeholder mission text. | 2 |
| 中级任务：一二三四五六八九十一二三四五六八九十 ⏎ 完成进度：44/55 ⏎  ⏎ 高级任务：一二三四五六八九十一二三四五六八九十 ⏎ 完成进度：44/100 | Designer placeholder mission text. | 2 |
| 为 | Fragmented text; requires enclosing text or layout context | 2 |
| 乌列尔 | Confirmed ActionScript identifier collision; exclude from the global GFX exact-string table. Retain a labelID-only mapping only where that caption usage is proven. | 1 |
| 了 | Fragmented text; requires enclosing text or layout context | 4 |
| 云 | fragmented HTML node; requires enclosing text translation | 1 |
| 些 | fragmented HTML node; requires enclosing text translation | 1 |
| 产 | fragmented HTML node; requires enclosing text translation | 1 |
| SHA-256 179f12c5d691bfdab8e7a0ca713f76984c83472b10cad15b176bd7daacf85dde | Internal designer fixture or ActionScript symbol/trace | 4 |
| 什么什么什么什么什 | Repeated designer placeholder text. | 1 |
| SHA-256 309e5bbc35aac934decde9fff4bcae1f038a1a1480cddbda1d1b420507af78f6 | Internal designer fixture or ActionScript symbol/trace | 6 |
| 什么什么什么什么什么什么什么什的 | Repeated designer placeholder text. | 1 |
| 今 | fragmented HTML node; requires enclosing text translation | 1 |
| SHA-256 a8a8e1a07bd964b86db5ceeea680ef741298947859945235ba931c2278db5ee7 | Internal Depot appearance debug trace. | 1 |
| 以 | Fragmented text; requires enclosing text or layout context | 3 |
| 们 | fragmented HTML node; requires enclosing text translation | 1 |
| 任务描述任务描述任务描述 | Repeated designer placeholder mission description. | 1 |
| 众 | fragmented HTML node; requires enclosing text translation | 1 |
| 会 | Fragmented text; requires enclosing text or layout context | 2 |
| 会有不同。 | fragmented HTML node; requires enclosing text translation | 2 |
| 伦 | fragmented HTML node; requires enclosing text translation | 1 |
| 但 | Fragmented text; requires enclosing text or layout context | 3 |
| 低 | Context-dependent single glyph occurs in narrative/help layouts and settings; requires location-aware mapping | 5 |
| 住 | Fragmented text; requires enclosing text or layout context | 2 |
| 作 | fragmented HTML node; requires enclosing text translation | 1 |
| 使 | Fragmented text; requires enclosing text or layout context | 1 |
| 侵略如火，动如 | fragmented HTML node; requires enclosing text translation | 1 |
| 候 | fragmented HTML node; requires enclosing text translation | 1 |
| 僵 | Fragmented text; requires enclosing text or layout context | 7 |
| 元件 16 | ActionScript symbol name. | 1 |
| 元件 2 | ActionScript symbol name. | 2 |
| 元件 24 | ActionScript symbol name. | 1 |
| 元件 数字显示 | ActionScript symbol name. | 2 |
| 元件 玩家信息 | ActionScript symbol name. | 2 |
| 元件 结算动画管理 | ActionScript symbol name. | 2 |
| 先 | fragmented HTML node; requires enclosing text translation | 1 |
| 先驱者：名字可以显示九个字，所有人可领取武装能量200 | Designer placeholder describing player-name length. | 1 |
| 光明并非仁慈，而是秩序的宣告双枪齐鸣之时，天令降临，光能在敌群中层层扩散，降混乱抹平成应有的形态。这是神意允许的火力，也是裁决开始前的警示 ⏎ 降混乱抹平成应有的形态。这是神意允许的火力，也是裁决开始前的警示。 | Repeated designer placeholder weapon flavor description. | 1 |
| 光环名称七个字 | Designer placeholder describing aura-name length. | 1 |
| 光环描述光环描述光环描述光环描述光环描述光环描述光环描述 | Repeated designer placeholder aura description. | 1 |
| 光环描述光环描述光环描述光环描述光环描述光环描述光环描述光环描述 | Repeated designer placeholder aura description. | 1 |
| 入 | fragmented HTML node; requires enclosing text translation | 1 |
| 全 | fragmented HTML node; requires enclosing text translation | 1 |
| SHA-256 24e2311ee1406bc847be20e9017630739f7b904839f5d6a7ebee5d9660dfefba | Internal scroll selection debug trace. | 1 |
| 八个名字八个字名 | Designer placeholder player name. | 2 |
| 六七八 | Designer placeholder of Chinese numerals. | 2 |
| 关 | Single-glyph help/narrative layouts require location-aware translation; only proven labelID captions translated | 6 |
| SHA-256 ade228e9b4f7cb9571730267b77ffb2f17ed2f22f190acd3dc5d0d292c0eab71 | Internal stage-value debug trace. | 1 |
| 内 | Fragmented text; requires enclosing text or layout context | 2 |
| SHA-256 82d1a68de677c7d9349a2304a8200332c9f9a0b9d52386358c32fe833836d521 | Internal ice-scroll selection debug trace. | 1 |
| 减 | Fragmented text; requires enclosing text or layout context | 2 |
| SHA-256 c98ce9e3c61d203153a4592fc9c9bc8ff02f0090596f221b82bc88b59344608e | Internal current-value debug trace. | 1 |
| 出 | Fragmented text; requires enclosing text or layout context | 2 |
| 击 | Fragmented text; requires enclosing text or layout context | 3 |
| 分解芯片种类六字获得材料： | Designer placeholder describing text length. | 2 |
| 切 | Fragmented text; requires enclosing text or layout context | 2 |
| SHA-256 1cada39c81617b873cb18bc2584b824d3297ea5b51a1b21b8ec90bc5e142a184 | Internal designer fixture or ActionScript symbol/trace | 2 |
| SHA-256 78bd4908848976b3fc1337b8d2bbce29bb037ffd96d214fa565e6142a1a2c06d | Internal weapon-switch debug trace. | 1 |
| SHA-256 bb143f535412728e103b6c6a64060a57bdd0b9dfdb006181d90beca1f424d3e0 | Internal weapon-tab debug trace. | 1 |
| SHA-256 f14bf5abd34fc87d4d4daec7eede71bfc2ca154608d7b404b60cdb321d400f79 | Internal designer fixture or ActionScript symbol/trace | 4 |
| 删除技能 | ActionScript instance name for skill deletion. | 2 |
| SHA-256 77233278c6a11de7185d30e58c287e1244092e199daf5f9a17544a41a6891c4a | Internal data-deletion action trace. | 1 |
| 利 | Fragmented text; requires enclosing text or layout context | 1 |
| 到 | Fragmented text; requires enclosing text or layout context | 2 |
| 制 | fragmented HTML node; requires enclosing text translation | 1 |
| 剂 | Fragmented text; requires enclosing text or layout context | 3 |
| 前礼 | fragmented HTML node; requires enclosing text translation | 1 |
| SHA-256 2e79604068fbbf5efb20a86df12933ad26442d5666d161c051e5c156fa2d98f4 | Internal remaining-EXP debug trace. | 1 |
| 功能描述功能描述功能描述功能描述功能描述功能描 ⏎ 述功能描述功能描述功能描述功能描述功能描述功能 ⏎ 描述功能描述功能描述功能描述功能描述功能描述功能描述功能描述功能描功能描功能描功能描功能描功能描功能描功能描功能描功能描功能描功能描功能 | Repeated designer placeholder function description. | 1 |
| 加 | fragmented HTML node; requires enclosing text translation | 1 |
| 加百列 | Confirmed ActionScript identifier collision; exclude from the global GFX exact-string table. Retain a labelID-only mapping only where that caption usage is proven. | 1 |
| 动 | Fragmented text; requires enclosing text or layout context | 2 |
| SHA-256 01da569b286802d890a7b5b5c34bf0d51062c75452be5b123b8bca306de70c01 | Internal animation-completion debug event. | 2 |
| 动画测试按钮 | Developer-only animation test button. | 1 |
| 助 | fragmented HTML node; requires enclosing text translation | 1 |
| 包 | Fragmented text; requires enclosing text or layout context | 2 |
| SHA-256 acfe3d1d9e6fa6647ac781ddd359bdc929b2ac7f796b1e10c0658df299cd6909 | Internal old-stage checkbox event trace. | 1 |
| 医 | fragmented HTML node; requires enclosing text translation | 1 |
| SHA-256 a11da7249df58379f2f38cf6fa378854b4ea21cb96968eb3021644600cc91d35 | Internal designer fixture or ActionScript symbol/trace | 4 |
| SHA-256 3155d937d92706ec1606e1c83c5e5bd60b74d070a08d88b0238a92c33a5f0a88 | Internal upgrade-material hover event trace. | 1 |
| 升级石 111 | Developer test upgrade-stone label. | 1 |
| 升级石 222 | Developer test upgrade-stone label. | 1 |
| 升级石 333 | Developer test upgrade-stone label. | 1 |
| 博 | Fragmented text; requires enclosing text or layout context | 1 |
| 占 | fragmented HTML node; requires enclosing text translation | 1 |
| 卸载成功动画 | Internal unequip-animation event name. | 1 |
| 厂 | fragmented HTML node; requires enclosing text translation | 1 |
| 又 | fragmented HTML node; requires enclosing text translation | 1 |
| 发 | Fragmented text; requires enclosing text or layout context | 2 |
| 变 | Fragmented text; requires enclosing text or layout context | 2 |
| SHA-256 d792e6ba24f47987492f03daef66789a56572b712518e73710a91fbd1a74cb45 | Internal length debug trace. | 2 |
| 只 | Fragmented text; requires enclosing text or layout context | 1 |
| 可 | Fragmented text; requires enclosing text or layout context | 2 |
| 史诗套预留十个字武器 | Designer placeholder describing weapon-name length. | 1 |
| 右边武器还是材料的名字 | Designer placeholder for the right-side weapon/material name. | 1 |
| 合 | fragmented HTML node; requires enclosing text translation | 1 |
| 同 | Fragmented text; requires enclosing text or layout context | 2 |
| 名 | Fragmented text; requires enclosing text or layout context | 4 |
| SHA-256 c0a6d941e9b7c0ebd86cad74c8558e3fb3d04534af9b105a464e01b68af3fdb5 | Internal name debug trace. | 1 |
| SHA-256 832c1c9d46c8a76685dcea38bc1a477b28e801b2115817eb79696859d0ddbb7c | Internal name debug trace. | 1 |
| 名称七个字 | Designer placeholder describing name length. | 2 |
| 名称名称 | Repeated designer placeholder name. | 1 |
| 后 | Fragmented text; requires enclosing text or layout context | 3 |
| 吗！ | fragmented HTML node; requires enclosing text translation | 1 |
| 告 | fragmented HTML node; requires enclosing text translation | 1 |
| 员 | Fragmented text; requires enclosing text or layout context | 2 |
| SHA-256 799a40ce8b0b2e07c2e7b7657ff087087edff7dc4fb2ce3266e3b33744d6736c | Internal designer fixture or ActionScript symbol/trace | 5 |
| SHA-256 1867be7a3e082948ed6290bdfd2f1d2896d10e9f635d060dde2a3cded239a838 | Internal designer fixture or ActionScript symbol/trace | 1 |
| SHA-256 865d75155bd26b29db93d5a5ada281812c3bb70b9a6f87bd82881646f3859055 | Internal debug value trace (quality=). | 1 |
| 哇哈哈哈哈哈哈哈哈哈哈哈哈哈哈哈哈哈哈哈哈哈哈哈哈哈哈哈哈哈哈哈哈哈哈 | Designer test string consisting of an excessive repeated laugh in comic text. | 1 |
| 哪 | fragmented HTML node; requires enclosing text translation | 1 |
| 商品名称最多八字 | Designer placeholder describing item-name length. | 1 |
| 商品描述商品描述商品描述商品描述商品描述 | Designer placeholder repeating the item-description label. | 1 |
| 商品栏_btn | ActionScript button instance name. | 2 |
| SHA-256 1d9f09fea3b0e06267fefa7858fde80565ee893a38f6522f2e21774cb1cc9d30 | Internal designer fixture or ActionScript symbol/trace | 10 |
| 器 | Fragmented text; requires enclosing text or layout context | 1 |
| SHA-256 adcd02d7ce11fac60726573ba20c221de60ae6e8a30289fce701a9337e7b93cb | Internal designer fixture or ActionScript symbol/trace | 4 |
| 回 | fragmented HTML node; requires enclosing text translation | 1 |
| 围 | Fragmented text; requires enclosing text or layout context | 2 |
| 图纸.大家大家大家 | Repeated designer placeholder blueprint text. | 2 |
| SHA-256 c9c64a06b8f20cb6984eb7ec680f324d41d93c8a602341aad3fc6351e79421fe | Internal Codex value trace with equals-sign suffix. | 1 |
| 圣佑光dd | Designer placeholder with stray Latin test suffix. | 1 |
| 在 | Fragmented text; requires enclosing text or layout context | 3 |
| 地 | fragmented HTML node; requires enclosing text translation | 1 |
| 场 | Fragmented text; requires enclosing text or layout context | 7 |
| 垃圾桶按钮 | Internal control description for the trash-bin button. | 1 |
| 城 | fragmented HTML node; requires enclosing text translation | 1 |
| 基 | fragmented HTML node; requires enclosing text translation | 1 |
| SHA-256 a2a5a77004f599ed119a3ea2c203901461f5def73e2fa3eae5edf78abf9b3f04 | Internal debug trace exposing curNum. | 1 |
| 士 | fragmented HTML node; requires enclosing text translation | 1 |
| 声 | Fragmented text; requires enclosing text or layout context | 2 |
| 复原复原复原 | Designer placeholder repeating Restore. | 1 |
| 多 | Fragmented text; requires enclosing text or layout context | 2 |
| SHA-256 ee33f3f9e313faeae3d68a24a69ff75cb2cb07b24d0bd717e1fd2ce436e8ad4a | Internal designer fixture or ActionScript symbol/trace | 3 |
| SHA-256 278bf261f8a427a59fd36ccec7ca8bdc81e1fffe5531e53d1bd2494ee32e610f | Internal designer fixture or ActionScript symbol/trace | 3 |
| SHA-256 4706eb377e900f87bac1dc726f2341437b3ff20c822332d338d59949d011b79b | Internal designer fixture or ActionScript symbol/trace | 9 |
| 天赋Item | Internal talent item identifier. | 1 |
| SHA-256 2a98047b942b4a69656565513496aa3c7b4296c1006128947b9349cb1f65b4a5 | Internal talent-preset debug trace. | 1 |
| 夹 | Fragmented text; requires enclosing text or layout context | 2 |
| 奖励Mc | ActionScript movie clip instance name. | 2 |
| 套装描述套装描述 | Designer placeholder repeating Set Description. | 1 |
| 如 | Fragmented text; requires enclosing text or layout context | 2 |
| 子 | Fragmented text; requires enclosing text or layout context | 2 |
| 安 | Fragmented text; requires enclosing text or layout context | 2 |
| 完 | fragmented HTML node; requires enclosing text translation | 1 |
| 定 | Fragmented text; requires enclosing text or layout context | 1 |
| 定性描述文案，定性描述文案，定性描述文案，定性描述文案，定性描述文案。 ⏎ 战甲受到伤害时增加70%持续衰减的移速，定量描述文件，根据配置显示。定量描述文件，根据配置显示。 | Designer placeholder explicitly describing configurable qualitative and quantitative copy. | 1 |
| 家 | Fragmented text; requires enclosing text or layout context | 1 |
| SHA-256 a53f632b4022403c7d76763bdb436c994351267b9e60ee888e7459e67ae1dd2a | Internal designer fixture or ActionScript symbol/trace | 6 |
| 小 | fragmented HTML node; requires enclosing text translation | 1 |
| 尸 | Fragmented text; requires enclosing text or layout context | 7 |
| SHA-256 95866f4ca2ed290348f5f47f93cf0893479751f77dc2c63c363d195b3072cac0 | Internal slot-click debug trace. | 2 |
| SHA-256 190fde0a974b784e5154c0e2c70f61399ba3249dca02fe4c48897af2fa80b263 | Internal talent-slot debug trace. | 2 |
| 展开界面按钮 | Internal control description for the expand-screen button. | 1 |
| SHA-256 a623bdd71c1406c3dfe73aed7cac63ebad54f60b800b2ce31868e007b2e6807f | Internal display-ID debug trace. | 1 |
| SHA-256 1809b8691e283790fe12bad7e5b695e1eb7cff5bd1e5e41f1cd466b72dd5a64b | Internal tab-selection debug trace. | 1 |
| SHA-256 59fdc50c2af25c7522ccb274061cae6675aa4ece15654bd5a67b42402936c9d3 | Internal talent-list length trace. | 1 |
| SHA-256 8763053d2b5935816da53d0d1bd7f6b2ac46b3566999a05bce24f641ebe03079 | Internal skill-list length trace. | 1 |
| SHA-256 076b0c9a29e560d7454af446ec939ef27643c99a079cffcdecd1623c8fdebcef | Internal affix-list length trace. | 1 |
| 属性描述属性描述属性描述属性描述属性描述属性描述属性描述属性描述属性描述属性描述属性描述属性描述属性描述属性描述属性描述属性描述属性描述属性描述属性描述属性描述属性描述属性描述属性描述属性描述属性描述属性描述 | Repeated designer placeholder stat description. | 2 |
| 工 | fragmented HTML node; requires enclosing text translation | 1 |
| 左边武器的名字! | Designer placeholder describing the left weapon's name. | 1 |
| 已 | Fragmented text; requires enclosing text or layout context | 3 |
| 已持有【M4A1-便携型】1斤 | Designer placeholder with an invalid weapon quantity. | 2 |
| SHA-256 434a437f65267edb276edb6daadbd210f8f273c928fd4c96872854371c703510 | Internal upgrade debug trace exposing WeaponId. | 1 |
| SHA-256 4f0c3d8f94838962e291df5a68c54392bf34644e582b93dafd20ebfcab231d1a | Internal advancement debug trace exposing WeaponId. | 1 |
| 巴巴羊 babayang ⏎ 脚盆鸡 jiaopenji | Internal test text mixing country nicknames and transliterations. | 2 |
| 市 | Fragmented text; requires enclosing text or layout context | 3 |
| 布 | fragmented HTML node; requires enclosing text translation | 1 |
| 希 | fragmented HTML node; requires enclosing text translation | 1 |
| 带 | fragmented HTML node; requires enclosing text translation | 1 |
| 并 | Fragmented text; requires enclosing text or layout context | 2 |
| 广 | fragmented HTML node; requires enclosing text translation | 1 |
| SHA-256 67b6cf6c04713f181734b6abbad1b5df0185c36f9b38212c7bb2d4fa3fc8a85b | Internal sequence-ID debug trace. | 1 |
| 度 | Fragmented text; requires enclosing text or layout context | 3 |
| 延 | fragmented HTML node; requires enclosing text translation | 1 |
| 建 | fragmented HTML node; requires enclosing text translation | 1 |
| 开 | Single-glyph help/narrative layouts require location-aware translation; only proven labelID captions translated | 4 |
| SHA-256 e18c723054f40de0a8d01fe8fe420b5362aeaa8aef8202fab39cb4f1725e0cf4 | Internal skill-unload operation trace. | 1 |
| SHA-256 e7b37b6ac7b5aab2e7d794140c692cb89bd5ac34367cc4ffe80a54dd59d10ab4 | Internal data-processing trace exposing EntryId. | 1 |
| SHA-256 f8023d32ff954e079213a64aec6112ca4f87ca8a3a72a3ca8447ffcf18595ed8 | Internal skill-replacement operation trace. | 1 |
| SHA-256 3f379613ada3f63766cc980cf3d686ede16b39524049bb88e67097d0b63a2cc7 | Internal click/selection index debug trace. | 1 |
| SHA-256 9a9790cf174108976e2f5545d7e12ca7f9043afa2b5085faa1616955ceea722a | Internal skill-equip operation trace. | 1 |
| SHA-256 c4b239a22e8275ebffc4ab305489e2f774f23225882d3d5716e8e9837138e7f0 | Internal armament-energy calculation trace. | 1 |
| SHA-256 e3c10c0c0c796a30c9995a94a24a46f98e1e0b40ec95d5dc23b8016c755ca2d0 | Internal first-operand calculation trace. | 1 |
| SHA-256 e23c9e94aa6f6fcfb3926727154fd3b9a9bfec6af519c7ecbe86691dfc850d41 | Internal second-operand calculation trace. | 1 |
| 异 | fragmented HTML node; requires enclosing text translation | 1 |
| 张 | Fragmented text; requires enclosing text or layout context | 3 |
| 弹 | Fragmented text; requires enclosing text or layout context | 2 |
| 强化材料 111 | Designer material placeholder with repeated test digits. | 1 |
| 强化材料 333 | Designer material placeholder with repeated test digits. | 1 |
| 强化材料 444 | Designer material placeholder with repeated test digits. | 1 |
| 归墟柱子 | Confirmed ActionScript identifier collision; exclude from the global GFX exact-string table. Retain a labelID-only mapping only where that caption usage is proven. | 1 |
| 当 | Fragmented text; requires enclosing text or layout context | 2 |
| SHA-256 93e6ec5b3f36c8ad4a6c1e1adf7e009f7de3bb07b8c25e57c7c787d61b9a3311 | Internal selection debug trace. | 1 |
| SHA-256 b7d906a233e6ea56e2bc4d78bdb858402320971c24695c6abf63685d604fe5f1 | Internal trace identifying the open armor-training screen. | 1 |
| SHA-256 fd826bb8f2818b9b0994fc17b940f7b31aeceac1717a2a7ce1dd7ee50bda865d | Internal trace identifying the open skill-training screen. | 1 |
| SHA-256 1bc0386a3e08e6f2d66b409d290ffb085662db2e5c82323d7eecb9da5934a353 | Internal numeric-value trace exposing curNum. | 1 |
| SHA-256 765fd14c194cf08d7fc6f5e35a1f76275914a21e506d9db2e582c89e4eee1192 | Internal affix-list count trace. | 1 |
| SHA-256 1f87b40e18972a9fa874e6162c0847fc70e214fa1ccc15c662eb1b5cb07d333c | Internal active-preset trace. | 1 |
| SHA-256 a32fead18ef3d55267901419e8d07f49ec5e14ab95af97688fbf2e8e18ee34ab | Internal talent-ID trace. | 1 |
| SHA-256 a3695f42f1691bfe872d6c6ccd598fa4eb17dca8547145252800de295e051b6e | Internal experience-value trace. | 1 |
| SHA-256 9e40214ea6d370d3e287e2aa3996c634b7261ed6fa3668b5c2de9cfc4cde66a8 | Internal current-level debug trace. | 1 |
| SHA-256 7ac149488626f46575dcf9b6196b6b616082ca66df684b5e5592dbf0a1c60bc4 | Internal current-page debug trace. | 1 |
| 往往往往让人日6666 | Nonsensical designer test text. | 2 |
| 得 | fragmented HTML node; requires enclosing text translation | 1 |
| 快 | fragmented HTML node; requires enclosing text translation | 1 |
| 恭喜,您完成了于硒于硒, 于硒于硒， 提供作物 任务 死亡游戏,有新任务 于硒于硒, 于硒于硒， 提供作物有可接受 | Corrupted developer mission notification fixture. | 2 |
| 您可以在此修改您的战队安全码，战队安全码是您对战队行使战队队长权限的特殊保护，如果您不慎遗忘了安全码，您可以在《火力突击》官方网站内的战队专区通过【安全码找回】功能来找回回】功能来找回回】功能来找回回】功能来找回回】功能来找回 | Corrupted designer text with repeated trailing fragments. | 2 |
| 您已持有【M4A1-便携型】1件斤斤计较 | Designer placeholder with nonsensical weapon quantity suffix. | 2 |
| SHA-256 b70c4e8a2e1d27ad06477ef5deb00a5ec648f2399f0747f0a5f88daff819f191 | Internal mouse-hover event trace. | 1 |
| 慢 | Fragmented text; requires enclosing text or layout context | 2 |
| 成 | Fragmented text; requires enclosing text or layout context | 4 |
| 成就由妈妈说明一定要特别长在2010年10月10日达 ⏎ 成就内容简述 | Designer achievement text placeholder containing a sample date. | 1 |
| 我 ⏎ 我 | Repeated designer placeholder pronoun. | 1 |
| SHA-256 31778c2ec7f1ef054de0fc75fe1adc7e0c6587982b76e096b11789e4294d0871 | Internal dialog-close event trace. | 1 |
| SHA-256 9293ae228afaa0af082cbea8676a00f1241e041a02ea62ee85b96aeef68a8763 | Internal designer fixture or ActionScript symbol/trace | 3 |
| 我我我我我我我我我我我我我我我我我我我我 | Designer placeholder repeating a single pronoun. | 1 |
| SHA-256 840e664faa6928c1a9f1237867d59e18f585f8cc1aa71c732bb08dea7c422408 | Internal close-button click trace. | 1 |
| 战令文本介绍战令文本介绍介绍介绍战令文本介绍战令文本介绍介绍介绍战令文本介绍战令文本介绍介绍介绍 | Designer placeholder repeating Battle Pass introduction. | 1 |
| SHA-256 f32591e1a7fcb88e8c7182b33c096685326bb33bf30c56c2df5122f16269c521 | Internal designer fixture or ActionScript symbol/trace | 2 |
| 所 | Fragmented text; requires enclosing text or layout context | 2 |
| 扩 | fragmented HTML node; requires enclosing text translation | 1 |
| 技能Tab | Internal skill-tab identifier. | 1 |
| 技能名称x技能名称 | Designer placeholder skill name. | 2 |
| 技能名称啊q | Designer skill-name placeholder with test suffix. | 1 |
| 技能展开按钮 | Internal description of skill-expand control. | 1 |
| 技能描述aaaaaa这么老长呢这 | Designer skill-description length-test placeholder. | 1 |
| 技能描述aaaaaa这么老长呢这么老长呢这么老长呢这么老长呢这么老技能描 | Designer skill-description length-test placeholder. | 1 |
| 技能描述aaaaaa这么老长呢这么老长呢这么老长呢这么老长呢这么老技能描述aaaaaa这么老长呢这么老长呢这么老长呢这么老长呢这么老技能描述aaaaaa这么老长呢这么老长呢这么老长呢这么老长呢这么老 | Repeated designer placeholder long skill description. | 2 |
| 技能描述aaaaaa这么老长呢这么老长呢这么老长呢这么老长呢这么老长 | Designer skill-description length-test placeholder. | 1 |
| SHA-256 d443fa0d883a930a8f1d988d98ac9628018abc54b25f0fee1c6672a947570b95 | Designer skill-description length-test placeholder. | 1 |
| 技能描述啊啊啊 | Designer skill-description placeholder with repeated test syllables. | 1 |
| 技能描述技能描述技能描述技能描述技能描述技能描述技能描述技能描述技能描述技能描述技能描述技能描述技 ⏎ 能描述技能描述技能描述技能描述技能描述技能描述技能描述技能描述技能描述技能描述技能描述技能描述 | Designer placeholder repeating Skill Description. | 1 |
| 技能框 | Internal skill-frame identifier. | 1 |
| 技能框小 | Internal small skill-frame identifier. | 1 |
| 技能详情 | Confirmed ActionScript identifier collision; exclude from the global GFX exact-string table. Retain a labelID-only mapping only where that caption usage is proven. | 1 |
| 技能详情按钮 | Internal description of skill-detail control. | 1 |
| 投 | fragmented HTML node; requires enclosing text translation | 1 |
| 抢 | fragmented HTML node; requires enclosing text translation | 1 |
| 拆 | fragmented HTML node; requires enclosing text translation | 2 |
| 择 | Fragmented text; requires enclosing text or layout context | 2 |
| 指 | Fragmented text; requires enclosing text or layout context | 1 |
| 按下 | fragmented HTML node; requires enclosing text translation | 1 |
| SHA-256 e9c8866b1f87a0639c473b15af3c662b90ae7b6bd84dfdb4f3dfd77d258cc599 | Internal button debug value trace. | 1 |
| 换 | Fragmented text; requires enclosing text or layout context | 2 |
| 换肤晶石Tips | Internal skin-crystal tooltip identifier. | 1 |
| 接 | fragmented HTML node; requires enclosing text translation | 2 |
| 掩 | fragmented HTML node; requires enclosing text translation | 1 |
| 描述  1 | Designer numbered description placeholder. | 1 |
| 描述  2 | Designer numbered description placeholder. | 1 |
| 描述  3 | Designer numbered description placeholder. | 1 |
| 描述  4 | Designer numbered description placeholder. | 1 |
| 描述会所诶的的男的女的艾尔 | Nonsensical designer placeholder description. | 2 |
| SHA-256 5be5de9d5ad9e007794fcdb980c4f404d22caf600e57a4554e42638319097225 | Internal designer fixture or ActionScript symbol/trace | 3 |
| 提 | Fragmented text; requires enclosing text or layout context | 2 |
| SHA-256 3bebdffa6b0c4d1f795383fe4e2ef9b37b3e741bd19eb8eb9ebf346f098c0c58 | Internal layout trace exposing EpicHandBookSkillView.Bg._height. | 1 |
| SHA-256 2986b1112b695d942ee5e0907b9be3ab1fee1b2a52c173af73abac189bf80035 | Internal final-height layout trace. | 1 |
| SHA-256 04a832f27f196d9dbdd2504fe26d134aab1014f5cd447be5706b57d5bb72251e | Internal data-insertion trace. | 1 |
| SHA-256 fcefc6704b59e85485d6593e8b42d900a1d3b913444e2c3ef7108e10e6de2608 | Internal polarity-scaling debug trace exposing API and variable names. | 1 |
| SHA-256 7c37f8a8f4f6e53473a8f01d1983cd2aaa1e9846c47b0e7962fcaab42597a43f | Internal polarity-scaling debug trace exposing API and variable names. | 1 |
| SHA-256 361cf1b10d8d1a8f4e807d76750cfbd897c28d2a04b0f7c947158fe49ceb55ea | Internal success-animation trace. | 1 |
| SHA-256 c206f2eaf66afeda321e5af689b9222b9545a8d4974e22b536213e133e7d8646 | Internal effect-play trace. | 1 |
| 攘 | Fragmented text; requires enclosing text or layout context | 1 |
| 收集道具和史诗套可领取印记经验，不同品质及不同类型的道具有不同的印记经验值，前往【图鉴总 | fragmented HTML node; requires enclosing text translation | 1 |
| SHA-256 cd25a5c1ab764b263bc279c30f50e3278f9f68304f49a26a1603bc41ef011c5f | Internal inserted-experience debug trace. | 1 |
| 效 | fragmented HTML node; requires enclosing text translation | 1 |
| 效率Tab | Internal efficiency-tab identifier. | 1 |
| 敌 | fragmented HTML node; requires enclosing text translation | 1 |
| 敏 | Fragmented text; requires enclosing text or layout context | 2 |
| 救 | fragmented HTML node; requires enclosing text translation | 1 |
| 救世音cc | Designer label placeholder with test suffix. | 1 |
| 教学指引按钮 | Internal tutorial-button identifier. | 1 |
| 敦 | fragmented HTML node; requires enclosing text translation | 1 |
| 数 | Fragmented text; requires enclosing text or layout context | 1 |
| SHA-256 f290384574c8561bf89363ab2af5b61450d6c187c2b330cc1663293f2680e92e | Internal missing skill-data diagnostic with skill ID. | 1 |
| SHA-256 55ee07636b825c8fd7482836cba284398e152a455d2e94788cac8445cef90146 | Internal count debug value trace. | 1 |
| 文本描述文本描述文本描述 | Designer placeholder repeating Text Description. | 1 |
| SHA-256 ed4d2261d1d708c64aea89d6278d1cd7603054406a61c1a5c340acb55e31b6db | Internal designer fixture or ActionScript symbol/trace | 3 |
| 文本文本文本文本文本 | Designer placeholder repeating Text. | 1 |
| 斗 | Fragmented text; requires enclosing text or layout context | 1 |
| SHA-256 1d8e8b6c9639e49485dc63a144e08a4c06845275216435d19f3553d2bdb11460 | Internal preset mouse-hover event trace. | 1 |
| SHA-256 928f6dd34c6c93ef14ee67218623e4f6e3b877229fe06b9f317d76673cd71058 | Internal preset mouse-out event trace. | 1 |
| 日 | Fragmented text; requires enclosing text or layout context | 5 |
| 时，获得持续30秒的护盾 | Conditional clause tail; the triggering condition is absent, so an enclosing translation is required. | 1 |
| 昆仑柱子 | Confirmed ActionScript identifier collision; exclude from the global GFX exact-string table. Retain a labelID-only mapping only where that caption usage is proven. | 1 |
| 明 | fragmented HTML node; requires enclosing text translation | 1 |
| 昔 | fragmented HTML node; requires enclosing text translation | 1 |
| 是 | Single-glyph help/narrative layouts require location-aware translation; only proven labelID captions translated | 6 |
| SHA-256 0d0bd41e4c0f2e6f0de1abe8b5a8fbd9b1fe7b59edf251683e503724b6c4ef46 | Internal flag trace for element-scroll priority. | 1 |
| SHA-256 1e5d1ad850632a4c880a9f8faf641f1d35238b4a47efee728b994c2522ff0669 | Internal visibility-flag trace. | 1 |
| 显 | Fragmented text; requires enclosing text or layout context | 2 |
| 显示下方c区域选中的英雄 ⏎ 相关信息。 | Designer screen-layout instruction referring to area c. | 1 |
| 普通普通 | Designer placeholder repeating Normal. | 1 |
| SHA-256 6c9961fbabdb123583898b28fc65b311de890756e31fe44d03cef737b226527e | Internal stage selection trace exposing selectedIndex. | 1 |
| 暗部 | Confirmed ActionScript identifier collision; exclude from the global GFX exact-string table. Retain a labelID-only mapping only where that caption usage is proven. | 1 |
| 更 | Fragmented text; requires enclosing text or layout context | 2 |
| SHA-256 5076a4eb5e552b0b732972c233f285359e967caa485c978462b06085185309e2 | Internal tab-button state trace. | 1 |
| SHA-256 a01bf7716d8cdd4e5b0605117d67b0620b8a547e02177f2d7e4dc234ea61df45 | Internal secondary-index trace exposing _Index. | 1 |
| SHA-256 39206221797727fe56bc5ff847ea48b532c6d2e8757468338d2280410bbcc6a8 | Internal list-selection refresh trace. | 1 |
| SHA-256 383bf8ce9ad794ac36098049ca92b9636bd0308dd507b7fb9aa4abdb64f5fbae | Internal button refresh trace exposing SelectTalentId. | 1 |
| SHA-256 c250e2f8e89cd9f30aa8c7d03d93f901b6bc2c0cdf1e46315b86e2bd26605f4a | Internal data refresh debug trace. | 1 |
| 最 | fragmented HTML node; requires enclosing text translation | 1 |
| SHA-256 d44178fa24d2123e4efed689cf2668da2475bd4b3f66235de380361f3da9c328 | Internal maximum-XP trace. | 1 |
| SHA-256 20d7eea2156918bec5dadb5ef6b1c7bf5a1180cc27bcb6d8e17807fbfdb7a828 | Internal maximum-affix-count trace. | 1 |
| SHA-256 3d7b11a3a9266f505a059380f59ce00c2c2141b81bfa9796820049eb8d21291b | Internal maximum-page trace. | 1 |
| SHA-256 0f9ad7c48f06d5f21fe6d91da2ab4fb1e9e794914449846f439b9609f44f23e5 | Internal selected-EntryId trace. | 1 |
| 服 | fragmented HTML node; requires enclosing text translation | 1 |
| 望 | fragmented HTML node; requires enclosing text translation | 1 |
| 杀 | Fragmented text; requires enclosing text or layout context | 1 |
| 来 | Fragmented text; requires enclosing text or layout context | 2 |
| 果 | fragmented HTML node; requires enclosing text translation | 1 |
| 枪 | fragmented HTML node; requires enclosing text translation | 1 |
| SHA-256 410d528ba76eccaba9c09c37831c44da34a32c575ab1eeacdc22122df77ca3bf | Internal weapon-ID debug trace. | 2 |
| 染料名称名称名 | Designer dye-name placeholder. | 1 |
| 染料染料染料 | Designer placeholder repeating Dye. | 1 |
| 查看信息 | Confirmed ActionScript identifier collision; exclude from the global GFX exact-string table. Retain a labelID-only mapping only where that caption usage is proven. | 16 |
| 查看奖池 | Confirmed ActionScript identifier collision; exclude from the global GFX exact-string table. Retain a labelID-only mapping only where that caption usage is proven. | 3 |
| 查看进度 | ActionScript instance name for progress view. | 2 |
| 标 | Fragmented text; requires enclosing text or layout context | 4 |
| 标题预留七个字 | Designer placeholder specifying a seven-character title. | 1 |
| 欧 | fragmented HTML node; requires enclosing text translation | 1 |
| 止 | fragmented HTML node; requires enclosing text translation | 1 |
| 此 | fragmented HTML node; requires enclosing text translation | 1 |
| 武 | Fragmented text; requires enclosing text or layout context | 1 |
| SHA-256 ebcfda2a7897f29788c57104f0e0d2231f2479c7974fead2d03907f8a3aeedea | Internal weapon level-cap trace exposing bIsMaxLevel. | 1 |
| SHA-256 59ed8786d4302e24d4694752b680440b35084f5b5ad2d15b72798df344f3a936 | Internal designer fixture or ActionScript symbol/trace | 6 |
| 武器名字名字名字 | Designer placeholder repeating Weapon Name. | 1 |
| SHA-256 44a865c2c57be055c4ebf369edf8ff764fc724fef19871221f4f2d7e7da00b5c | Internal designer fixture or ActionScript symbol/trace | 6 |
| 武器名称啊q | Designer weapon-name placeholder with test suffix. | 1 |
| 武器描述aaaaaa这么老长呢这么老长呢这么老长呢这么老长武器描述aaaaaa这么老长呢这么老长呢这么老长呢这么老长呢这么老长呢武器描述aaaaaa这么老长呢这么老长呢这么老长呢这么老长呢这么老长呢武器描述aaaaaa这么老长呢这么老长呢这么老长呢这么老长呢这么老长呢呢这么老长呢 | Designer weapon-description length-test placeholder. | 1 |
| 武器描述啊啊啊 啊啊 | Designer weapon-description placeholder with test syllables. | 1 |
| 毁 | fragmented HTML node; requires enclosing text translation | 1 |
| 每 | Fragmented text; requires enclosing text or layout context | 2 |
| 每成功添加1名不同成员可以增加个人战 | Fragmented text; requires enclosing text or layout context | 3 |
| 每期赛季的 | fragmented HTML node; requires enclosing text translation | 2 |
| 毒 | fragmented HTML node; requires enclosing text translation | 1 |
| 沦 | Fragmented text; requires enclosing text or layout context | 2 |
| 洗练材料 1111 | Designer reroll-material placeholder with repeated test digits. | 1 |
| 洗练材料 2222 | Designer reroll-material placeholder with repeated test digits. | 1 |
| 洗练石  111 | Designer reroll-stone placeholder with repeated test digits. | 1 |
| 洗练词条描述洗练词条描述洗练词条描述洗练词条描述 | Designer placeholder repeating Reroll Affix Description. | 1 |
| 洲 | fragmented HTML node; requires enclosing text translation | 1 |
| 测试—— | Internal test label. | 1 |
| 测试名 | Internal test-name placeholder. | 1 |
| 测试名称__ | Internal test-name placeholder. | 1 |
| 测试地图 | Internal test-map placeholder. | 1 |
| 测试套装1 | Internal numbered test-set placeholder. | 1 |
| 测试套装2 | Internal numbered test-set placeholder. | 1 |
| 测试套装6件套(总星级30) | Internal test-set configuration placeholder. | 1 |
| 测试套装9件套(总星级50) | Internal test-set configuration placeholder. | 1 |
| 测试宠物啊 | Internal test-pet placeholder. | 1 |
| 测试数据 | Internal test-data placeholder. | 1 |
| 测试数据玩家名 | Internal test player-name placeholder. | 1 |
| 测试方案1 | Internal test-preset placeholder. | 1 |
| 测试方案2 | Internal test-preset placeholder. | 1 |
| 测试武器 | Internal test-weapon placeholder. | 1 |
| 测试武器1- | Internal numbered test-weapon placeholder. | 1 |
| 测试武器2 | Internal numbered test-weapon placeholder. | 1 |
| 测试武器2- | Internal numbered test-weapon placeholder. | 1 |
| 测试武器3- | Internal numbered test-weapon placeholder. | 1 |
| 测试武器4- | Internal numbered test-weapon placeholder. | 1 |
| 测试用武器1 | Internal numbered test-weapon placeholder. | 1 |
| 测试用武器2 | Internal numbered test-weapon placeholder. | 1 |
| 测试用武器3 | Internal numbered test-weapon placeholder. | 1 |
| 测试道具 | Internal test-item placeholder. | 1 |
| 测试道具描述 | Internal test-item-description placeholder. | 1 |
| SHA-256 4b510addafb5347b00b976b7d4e8f316a06a3ef8120f05202520c18a66795eb1 | Internal cost-value debug trace. | 1 |
| SHA-256 25677f0c9782fb13cf9c8d92432c5aa00d98e057cc0e668b8938a1470d757fc6 | Internal mouse-event registration trace. | 1 |
| 清 | fragmented HTML node; requires enclosing text translation | 1 |
| SHA-256 f60375f6e8799127b557855178d7e8d68a3940a5130c29a9bc1a02e1b0593ce2 | Internal debug output with show= marker. | 2 |
| SHA-256 5173be163da78047f06f302ced3877c381e577b452338d6a304d872ffe58bf48 | Internal debug output with show= marker. | 2 |
| 火 | fragmented HTML node; requires enclosing text translation | 1 |
| SHA-256 a8c7008142d81c48a350c5dc931132eff37f10a2973a70c0599796c5fea9e072 | Internal fire-stage selection trace exposing selectedIndex. | 1 |
| 灭 | fragmented HTML node; requires enclosing text translation | 1 |
| 灵 | Fragmented text; requires enclosing text or layout context | 2 |
| 炸 | Fragmented text; requires enclosing text or layout context | 2 |
| 点 | Fragmented text; requires enclosing text or layout context | 3 |
| SHA-256 0474b2438b20ea90d97385e5eb60cc932e3a6a613b5c7c99b7f3d4e9cd01de57 | Internal fixed-damage button click trace. | 1 |
| SHA-256 4e5a8192a0b1059bd4390e87c2df5e93e50b46718decc989e8ddb40e0c237fa5 | Internal inherited-damage button click trace. | 1 |
| SHA-256 7cd0ef3bd63c5b2137f597f6f73f6e2385d9f58fb41636ca5a0b40ad22be5a66 | Internal affix-save click trace. | 1 |
| SHA-256 46962180820d5a37f88ba624206cb8ddeeef13c144e0303e64aeba6c64c2805d | Internal affix-reroll click trace. | 1 |
| SHA-256 37f0188ee30cdee3cd593d86242600daee89b2beff6022218d62a287fce9a45f | Internal affix-selection click trace. | 1 |
| SHA-256 a3fe4220a656709217a60aa379addb28063f02ce802088fc5ed81cfcae36e6f8 | Internal affix-reset click trace. | 1 |
| SHA-256 e6d98145e8b3c2f96baf98624b685d76297530b4e7f2be7f0866fa95c1a4f183 | Internal paid-button click trace. | 1 |
| SHA-256 d419874b4d34ed7d40d83a61d676d3f012df8474067929728601e023b8d56eaf | Internal free-button click trace. | 1 |
| SHA-256 8be70e04dc176c81e797ad3aef6be86fb52638963d16ec8acd981a03a6affc50 | Internal decrement-button click trace. | 1 |
| SHA-256 7bd18f8ad941521d2ae8f5d441a69123cf29d267ae4b6b4c89a672a27d32b159 | Internal upgrade-button click trace exposing WeaponId. | 1 |
| SHA-256 485b0409b06eb79adb5c3f49e1188fe533906970125f113eb01312cd22de8334 | Internal training-button click trace. | 1 |
| SHA-256 c0790d9a5c303f1287e193ebe7e983b61eed963769349e57b65bcb6fef6aaf46 | Internal training-tab click trace. | 1 |
| SHA-256 8291de7899b7500a719fe32d5a12a8f7e46dcdb239227ea75dd1b6d5715888c8 | Internal pet-awakening click trace with test marker. | 1 |
| SHA-256 34f1b21d117f91362383d2c712a5ebed67cf459b384fd409ee4594903bb9268d | Internal pet-awakening click trace. | 1 |
| SHA-256 5b6124e56630d46966dc5f670c80b9123a02696d6e6ac97498251a8874b060d1 | Internal upgrade click trace with XP overflow. | 1 |
| SHA-256 d6aab2159d96f8c7e4d51d815b2ec2c0b521f58ea051932059cbc9feabd1991e | Internal previous-cycle click trace. | 1 |
| SHA-256 7b4800ac97c687ccfc6e69acccdb923161732f0c8439eff45312ffd3bf305c83 | Internal quick-slot click debug trace. | 1 |
| SHA-256 e38f1aeed937307954088c640c1e012fa9c3fb5eae810b6970a873c3a2b0552e | Internal button-state upgrade trace. | 1 |
| SHA-256 8a7d35f1067d86096356c73bf4e586c834f0d88b04c736758bd8d1b772402c11 | Internal skill-click test trace. | 1 |
| SHA-256 c755b3c74bc6eb92709b919b2a1c1973beb25014616760942af2b4ce4d6d9cdd | Internal materials-tab click trace. | 1 |
| SHA-256 ba56ece35299b053dd814af169c35fb319adb2be99b07371a85064832352c435 | Internal tab-click trace. | 1 |
| SHA-256 fa195d63d3468b4a5f27f51b6aed99eeb38cad3b2eaceac180d176c3037f9b50 | Internal weapon-Codex click trace. | 1 |
| SHA-256 66d49bf9e58e732de82b8a959d4d3dcc5385e93050d9d5ab421f29f08d92bfee | Internal weapon-upgrade click trace. | 1 |
| SHA-256 e80f6dfa45fbf1e213809532a20c9f3b94cbe1a3eb5d012d3bd649328f176692 | Internal weapon-refining click trace. | 1 |
| SHA-256 6a6a0db77821b77f287aa0a520c111dc6153d904b30cd678494406d0869b6b76 | Internal weapon-details click trace. | 1 |
| SHA-256 9dd2597a73bee8e6ba7ebdde221f47d5c0bbb046d9a5eae7f92b8977c7b5201a | Internal weapon-inlay click trace. | 1 |
| SHA-256 823738c6e6c9db21154ac408d09b517929148334be11c0c2367e059ce916bee0 | Internal premium-item click debug trace. | 2 |
| SHA-256 7164880508ef1c43d01639e53367b2d15d2898637648956f1e76c6a8138e1386 | Internal gameplay-guide click trace. | 1 |
| SHA-256 2b0a1b3615db513114eae0e1a01b3137a8a523686c8a175e86bd23136a49eac4 | Internal spirit-item click debug trace. | 2 |
| SHA-256 5cd80a74288601142aa052c1a54cf7022a513e18f3cfd0908b7d37a81896fe92 | Internal spirit unequip click debug trace. | 2 |
| SHA-256 773e7fb9454cbf4091ede569371fa5352da9cd7d0008b2f9e0704cd8a526b602 | Internal overlimit click trace. | 1 |
| SHA-256 48936bafe769c07d2afaa8d7e7c2d8f8ad0137f0441ceabb7c0749f9f74ab318 | Internal cycle-reset click trace. | 1 |
| SHA-256 257a023aaaa0a55f71f29fe614a1f5a65cfa4ff24b6b7f4a6bae134d7c3936ee | Internal advancement click trace exposing WeaponId. | 1 |
| SHA-256 d6de887164b7aabf3e562ffe5e93d4ada3f8e7ffb5cd55a8e4aee7db2d66babb | Internal switch-back click trace. | 1 |
| 熙 | Fragmented text; requires enclosing text or layout context | 1 |
| 物 | fragmented HTML node; requires enclosing text translation | 1 |
| 特性：溜溜球，当你的全部技能处于准备就绪状态时，你的移动速度提升200% ⏎ 特性：溜溜球，当你的全部技能处于准备就绪状态时，你的移动速度提升200% ⏎ 特性：溜溜球，当你的全部技能处于准备就绪状态时，你的移动速度提升200% ⏎ 特性：溜溜球，当你的全部技能处于准备就绪状态时，你的移动速度提升200% | Repeated designer placeholder skill description. | 1 |
| SHA-256 a81c1c19b58ca2c7678edf77c671824063050d97546bef328ebf526f4eb9afe3 | Internal designer fixture or ActionScript symbol/trace | 4 |
| SHA-256 6b6dd16ef0651444cba429bae00960a50d46cc76c9abd6f029a6d9d4589006b9 | Internal state-value trace. | 1 |
| 狂 | fragmented HTML node; requires enclosing text translation | 1 |
| 狙 | fragmented HTML node; requires enclosing text translation | 1 |
| 率 | fragmented HTML node; requires enclosing text translation | 1 |
| 玩 | Fragmented text; requires enclosing text or layout context | 1 |
| 玩家姓名七个字 | Designer player-name placeholder specifying seven characters. | 1 |
| 玩家昵称七个字 | Designer placeholder describing player-name length. | 2 |
| 瓶 | fragmented HTML node; requires enclosing text translation | 1 |
| 生 | Fragmented text; requires enclosing text or layout context | 3 |
| SHA-256 ae8ed188f111c64c1718ceb1d0779b7706f5b2e1b648c17e8f6d5c3c367b9cc0 | Internal designer fixture or ActionScript symbol/trace | 1 |
| 生存Tab | Internal survival-tab identifier. | 1 |
| 用 | Fragmented text; requires enclosing text or layout context | 2 |
| 用于史诗套武器强化的基础材料用于史诗套武器强化的基础材料用于史诗套武器强化的基础材料用于史诗套武器强化的基础材料用于史诗套武器强化的基础材料用于史诗套武器强化的基础材料 | Designer placeholder repeating an upgrade-material description. | 1 |
| 用于染色系统给角色染色用于染色 ⏎ 系统给角色染色用于染色系统给角 ⏎ 色染色 | Designer placeholder repeating a character-dye description. | 1 |
| 界 | Fragmented text; requires enclosing text or layout context | 2 |
| 疯 | fragmented HTML node; requires enclosing text translation | 1 |
| 病 | fragmented HTML node; requires enclosing text translation | 1 |
| 痛 | fragmented HTML node; requires enclosing text translation | 1 |
| 的 | Fragmented text; requires enclosing text or layout context | 12 |
| 的名字 | Designer name-placeholder fragment. | 1 |
| 的描述哦 | Designer description-placeholder fragment. | 1 |
| 目 | Fragmented text; requires enclosing text or layout context | 3 |
| 相 | Fragmented text; requires enclosing text or layout context | 2 |
| 真 | Fragmented text; requires enclosing text or layout context | 3 |
| 研 | Fragmented text; requires enclosing text or layout context | 2 |
| SHA-256 dae0c2d4a33549409e8ed2c8ce3f4490c298f8e96f3608e90b741e0e97597157 | Internal chip dismantling diagnostic exposing callback and TotalSilver. | 1 |
| 示 | Fragmented text; requires enclosing text or layout context | 2 |
| 祈愿 | Confirmed ActionScript identifier collision; exclude from the global GFX exact-string table. Retain a labelID-only mapping only where that caption usage is proven. | 2 |
| SHA-256 7cf2f804cea25871991aa8bbbb77e88ba92aecd86303883fab1ec1a99c651f6e | Internal boost-card selection trace exposing selectedIndex. | 1 |
| 移 | Fragmented text; requires enclosing text or layout context | 2 |
| SHA-256 f73ee733ca5264f1e6fd84d2a2b54e37728d978f2df07bd7c4639a350e9ffe16 | Internal removal event trace. | 1 |
| 究 | fragmented HTML node; requires enclosing text translation | 1 |
| 立 | fragmented HTML node; requires enclosing text translation | 1 |
| 站 | fragmented HTML node; requires enclosing text translation | 1 |
| 第 | Fragmented text; requires enclosing text or layout context | 5 |
| SHA-256 48900a6211e8336038e8bc5639c7411720faace4dce47673fe50ea6287708a34 | Internal level debug trace. | 2 |
| SHA-256 5c2d5c477b254821d2e7685f73f1a2101c9feec3e470b8f87bd897840b7104e0 | Internal level-ID trace. | 1 |
| 签 | fragmented label; requires enclosing text or layout context | 1 |
| SHA-256 998c837feee98be4b1d753a4028d865e6ebf70caae89ceb811aa53b053ba4dd7 | Internal designer fixture or ActionScript symbol/trace | 5 |
| 算 | fragmented HTML node; requires enclosing text translation | 1 |
| 类 | Fragmented text; requires enclosing text or layout context | 3 |
| SHA-256 d98de118586bb54e70c1511a9c86edb5efa1678b7842d259bc9508674f2fe6e1 | Internal category-value trace. | 1 |
| SHA-256 f3ad0542e3d42fe082f98efa6d38480c18fd29d9fa644d692e1aa2b224847f48 | Internal refining debug trace. | 1 |
| 级  的描述 | Designer level-description placeholder. | 1 |
| 级  的描述的描述的描述的描述的描述的描述的描述的描述的描述的描述的描述的描述的描述的描述的描述的描述的描述的描述的描述的描述的描述的描述的描述的描述的描述的描述的描述的描述的描述的描述的描述的描述的描述的描述的描述 | Designer level-description length-test placeholder. | 1 |
| SHA-256 e87d687b37c7228335501148f93063fee96030792319e465bd946c22196ca839 | Designer level-description length-test placeholder. | 1 |
| 经 | fragmented HTML node; requires enclosing text translation | 2 |
| SHA-256 e45bf8fe790b9414c9082e92e333b310d75e21ccfadd6650bdd4b697af2bf314 | Internal event-binding trace. | 1 |
| 给 | fragmented HTML node; requires enclosing text translation | 1 |
| 缓 | fragmented HTML node; requires enclosing text translation | 1 |
| 置 | Fragmented text; requires enclosing text or layout context | 2 |
| 群 | fragmented HTML node; requires enclosing text translation | 1 |
| 翠 | Fragmented text; requires enclosing text or layout context | 3 |
| 翡 | Fragmented text; requires enclosing text or layout context | 3 |
| SHA-256 071dfff941e77d0a8462786de6d171726ed4f74ca08c7501deca874b8776203a | Internal legacy-stage maximum selection trace exposing selectedIndex. | 1 |
| SHA-256 f1d34ec2231dfcb56102ece97ed88214910a93f794c835df4ae204e1d3dee5dc | Internal legacy-stage minimum selection trace exposing selectedIndex. | 1 |
| SHA-256 ba54645613f0efee199a7ba1644bceb02c2f9998a7f3f560645d7321e2617966 | Internal Fusion Core fallback flag trace. | 1 |
| 肆 | fragmented HTML node; requires enclosing text translation | 1 |
| 背 | Fragmented text; requires enclosing text or layout context | 2 |
| 胜 | Fragmented text; requires enclosing text or layout context | 1 |
| 能 | fragmented HTML node; requires enclosing text translation | 1 |
| 能量周上限 | Confirmed ActionScript identifier collision; exclude from the global GFX exact-string table. Retain a labelID-only mapping only where that caption usage is proven. | 1 |
| 节 | Fragmented text; requires enclosing text or layout context | 2 |
| 芯片Tips | ActionScript tooltip instance name. | 2 |
| 芯片名称七个字 | Designer placeholder describing chip-name length. | 2 |
| 芯片种类六字 | Designer chip-type placeholder specifying six characters. | 1 |
| 芯片背景 | Internal chip-background identifier. | 1 |
| 苦 | fragmented HTML node; requires enclosing text translation | 1 |
| 范 | Fragmented text; requires enclosing text or layout context | 2 |
| 药 | fragmented HTML node; requires enclosing text translation | 1 |
| 荷兰loworld | Internal hello-world test string. | 3 |
| 获 | fragmented HTML node; requires enclosing text translation | 1 |
| SHA-256 20ae50cc64b8324eb93a9034963fe47bbf9541df10c26251b44145a4288d35ba | Internal chip inventory diagnostic exposing ChipDataMap.length. | 1 |
| SHA-256 db9f5ec8567e89655991697694610f80085f77a833c4fb1cedf9aa07d97ac1fc | Internal chip inventory diagnostic exposing GetPlayerALLWarFrameChipsInfos. | 1 |
| SHA-256 5f4424040abaed6ad9076cf29466bc4285593bd048b06b2ed37955829be4c740 | Internal chip inventory diagnostic exposing WarFrameChipNum. | 1 |
| SHA-256 41c13f9afbe2e15c01ea365aeb74175a9991ddb67acea0ff422fa1695580fcce | Internal chip configuration diagnostic exposing ChipInfoMap.length. | 1 |
| SHA-256 063fe8868ed479d48b7b3342e6d617443d2d0f3a2c42289d0cd2d3fbb3aa3bea | Internal chip configuration diagnostic exposing MecaChipsID. | 1 |
| SHA-256 b05e4fdfd651adfc14efb0e60049cc23e5b8a7172908f583a72fe04cbd4b41bc | Internal chip configuration diagnostic exposing MecaICONSuperURL. | 1 |
| SHA-256 0cb16e9d256512b3b0fdcfe6ba8839db05f7221f1b8ea0f30834e37507d3b25f | Internal chip configuration diagnostic exposing MecaICONTipsURL. | 1 |
| SHA-256 c748a999f00ce2cd3524ad8eb057d105551d727b36de4b62b10c46f7de374b42 | Internal chip configuration diagnostic exposing ChipCnt. | 1 |
| SHA-256 ad28cbe7a0247bd516ce497532f380516ee3b538d6955d19fb6249ae0ecbcf93 | Internal chip configuration diagnostic exposing GetMecaWarFramClientChipsInfoList. | 1 |
| 获取方式： ⏎ xx活动：使用艳后通关xx猎场概率 ⏎ 掉落好感度奖励xx活动：使用艳后 ⏎ 通关xx猎场概率 | Designer acquisition-method placeholder with xx activity and stage markers. | 1 |
| SHA-256 45b881a50f7f09d28942c20d3362a3cd5466f722140cdd7ed385e053be11b2b5 | Internal skill-list diagnostic exposing MecaSkillDiscibtion. | 1 |
| SHA-256 88a4efc0d8652f5de1ec1cb281049756c5b35b78dbc3aaaca55bd1e071a595eb | Internal skill-list diagnostic exposing MecaSkillID. | 1 |
| SHA-256 7f980c5c342772a4002b0217cf90b90994f3f0c20b21b6f1b8169032cfdaa73d | Internal skill-list diagnostic exposing MecaSkillLevel. | 1 |
| SHA-256 d2bfe4c9e274ed44d0a75b549416efbabf26da1b7105699e837b8a098accb176 | Internal skill-list diagnostic exposing MecaSkillName. | 1 |
| SHA-256 046538399d6817f63eddc28119f18a5a63eecfa09b2ba1599cdddbf8cbb3c0f2 | Internal skill-list diagnostic exposing MecaSkillSuperURL. | 1 |
| SHA-256 c953ecfc7c956c3637b57201f9337d2439a539f4518d9b975f909702d79a367b | Internal skill-list diagnostic exposing MecaSkillTreeURL. | 1 |
| SHA-256 ad4a24bae558ec53b76a8b9da0b57c86c13f35150db651bf85ad07a15dc671be | Internal skill-list diagnostic exposing MecaSkillType. | 1 |
| SHA-256 1c0f7fa015b96f8d7895640f98ab9f4610b8c59e457a9f1079fca1e93718e417 | Internal skill-list diagnostic exposing the k iterator. | 1 |
| SHA-256 a9c9cc68b0edad186997b9f8dfd06391f6f2d5c7b3cda990722a14e7e65911ef | Internal affix configuration diagnostic exposing WordCnt. | 1 |
| 获得条件说明说明？二十字左右二 ⏎ 十字左右左右 | Designer acquisition-condition length-test placeholder. | 1 |
| 营 | Fragmented text; requires enclosing text or layout context | 2 |
| 蓝大.png | Asset filename. | 1 |
| 虐 | fragmented HTML node; requires enclosing text translation | 1 |
| SHA-256 222f86452cb6a35e09b47bbbd5e6bdfaa9128f231b70b84a6a9f8c2fe33ae12e | Internal spirit SoulStatus debug trace. | 2 |
| 行 | fragmented HTML node; requires enclosing text translation | 1 |
| 表情组命名八个字 | Designer placeholder describing emoji-group-name length. | 1 |
| 被动技能：此处是技能文字文字中可强调数值部分，如增加40%移动速度 | Designer placeholder describing how to format skill text. | 3 |
| 要 | fragmented HTML node; requires enclosing text translation | 1 |
| 览】界面可查看详情,历史道具的激活以系统上线时仓库内道具为准。 | fragmented HTML node; requires enclosing text translation | 1 |
| 觉得捡道具的觉得 | Nonsensical designer placeholder award label. | 2 |
| 觉得捡道具的觉得捡道具的觉得 | Designer loot-description test string. | 1 |
| SHA-256 ce168429c0d5a486698aab2949a3d41d6603dd6d320be32a692652b0a82968ef | Internal awakening-success trace. | 1 |
| 角色名称-角色名称 | Designer placeholder repeating Character Name. | 1 |
| 解 | fragmented HTML node; requires enclosing text translation | 1 |
| SHA-256 601e5a15eac67f8c8b7980ff5ca8033c41502da6d460f217c086462a161a941c | Internal unlocked-selection trace exposing index. | 1 |
| 触主武器射击 | Truncated shooting-trigger fragment; requires enclosing text or layout context. | 1 |
| 警 | Single-character faction label lacks enough context to distinguish Police from a clipped warning. | 1 |
| SHA-256 d28d0de64efcb65a1ec89d5ff898ea6c27a9b6fa7e4241c4a73521e62e2fc9e3 | Internal max-value calculation trace exposing WeaponEnergyMax. | 1 |
| SHA-256 e2965702e847975a3b141323c343f99befad1d7ee197c61813e6074979db7b64 | Internal slot-ID debug trace. | 2 |
| 评分 | Confirmed ActionScript identifier collision; exclude from the global GFX exact-string table. Retain a labelID-only mapping only where that caption usage is proven. | 2 |
| 词条区间内容 ⏎ 词条区间内容 | Designer affix-range placeholder. | 1 |
| 词条名称__ | Designer affix-name placeholder with test suffix. | 1 |
| 词条描述字段，词条描述字段，词条描述字段，词条描述字段，词条描述字段，词条描述字段，词条描述字段 | Designer placeholder repeating Affix Description Field. | 1 |
| 词条描述字段，词条描述字段，词条描述字段，词条描述字段，词条描述字段，词条描述字段，词条描述字段字段，词条描述字段，词条描述字段字段，词条描述字段，词条描述字段 | Designer placeholder repeating Affix Description Field. | 1 |
| 词条描述字段，词条描述字段，词条描述字段，词条描述字段，词条描述字段，词条描述字段，词条描述字段，词条描述字段，词条描述字段，词条描述字段，词条描述字段，词条描述字段。 | Designer placeholder repeating Affix Description Field. | 1 |
| 词条测试啊啊 | Internal affix test placeholder. | 1 |
| 词条测试啊啊11 | Internal affix test placeholder with test digits. | 1 |
| SHA-256 3d80cb62a4fed6bf423a99df6d447a694b2b23074e608c9730976f84320b7c64 | Internal material-tooltip hover trace. | 1 |
| 请测试鼠标移入移出不同状态的Item，验证over状态效果 | Developer instruction to test Item hover-state effects. | 1 |
| 调 | Fragmented text; requires enclosing text or layout context | 2 |
| 购 | fragmented HTML node; requires enclosing text translation | 1 |
| 资 | fragmented HTML node; requires enclosing text translation | 1 |
| 赎 | fragmented HTML node; requires enclosing text translation | 1 |
| 超 | fragmented HTML node; requires enclosing text translation | 3 |
| SHA-256 c20ff0a06ca6585226a73bc63532151e76701c35f2ceb6716b76eac72b6a9435 | Internal overlimit numeric-value trace. | 1 |
| 超限道具描述啊啊啊啊啊啊 | Designer overlimit-item description test placeholder. | 1 |
| SHA-256 c7da1cf41d3d3d9c0d72aa24d34bba224b3b39989e2308a427143c055c46e803 | Internal designer fixture or ActionScript symbol/trace | 6 |
| SHA-256 e259635f6d5b696cd1eadc89c65f9d26572784068fd69abd86e3f061c7f739f4 | Internal checkbox synchronization trace. | 1 |
| 身 | fragmented HTML node; requires enclosing text translation | 1 |
| 车 | fragmented HTML node; requires enclosing text translation | 1 |
| 轮回石  111 | Designer Rebirth Stone placeholder with test digits. | 1 |
| 轮回石  222 | Designer Rebirth Stone placeholder with test digits. | 1 |
| 轮回石 333 | Designer Rebirth Stone placeholder with test digits. | 1 |
| 轮回石 444 | Designer Rebirth Stone placeholder with test digits. | 1 |
| 辅 | fragmented HTML node; requires enclosing text translation | 1 |
| 达 | fragmented HTML node; requires enclosing text translation | 1 |
| 迅 | fragmented HTML node; requires enclosing text translation | 1 |
| 过 | fragmented HTML node; requires enclosing text translation | 1 |
| 近 | fragmented HTML node; requires enclosing text translation | 2 |
| 还 | fragmented HTML node; requires enclosing text translation | 1 |
| SHA-256 07f6be3a115dbd843e6484dab6adf8b393b280b570ac62e7ce2d97dbce7faf7a | Internal remaining-input-capacity trace. | 1 |
| 这 | Fragmented text; requires enclosing text or layout context | 2 |
| 这是下一个等级的描述哦 | Designer next-level description placeholder. | 1 |
| 这是下一个等级的描述哦这是下一个等级的描述哦 | Designer repeated next-level description placeholder. | 1 |
| SHA-256 d0c2bc46e30175f3d0f28a86d5dda1c5afa451df721fb3d9a0deff798ad71358 | Internal element-auto-install trace. | 1 |
| 这是技能描述啊啊啊 | Designer placeholder skill description. | 2 |
| 这是技能的描述啊 | Designer skill-description placeholder. | 1 |
| SHA-256 d7568fc39dbbc86a6c0911a5bfd2027bd7c89c24a98acfdbb9d536ace8f4b535 | Designer description placeholder with test digits. | 1 |
| SHA-256 203e4f707f22c2751aeba720a9217a40965874ce274ee16239154681f2acfd0a | Internal designer fixture or ActionScript symbol/trace | 1 |
| 这是描述啊啊 | Designer description placeholder with test syllables. | 1 |
| SHA-256 6760973a3e3297608ed5d552411bf488f2823134d6f550b382c4ab1a8de37277 | Designer description length-test placeholder. | 1 |
| SHA-256 add3029b2b07d1d8c77fc589fbfba48b88653963aa2b8b0f1fbd0cf5773b5d8e | Designer description length-test placeholder. | 1 |
| SHA-256 4ecbbed9b3d9a1d4688698f4ee7965c8cd8f890d11a20a7b002ede4273372fed | Designer description length-test placeholder. | 1 |
| 这是核心描述啊特别特别特特特特特特特特 | Designer placeholder core description. | 2 |
| 这是武器描述这是武器描述这是武器描述这是武器描述这是武器描述这是武器描述这是武器描述这 | Designer repeated weapon-description placeholder. | 1 |
| 这是测试啊啊 | Internal test placeholder. | 1 |
| 这是测试啊啊q | Internal test placeholder with suffix. | 1 |
| 这是测试测试测试数据啊啊啊啊 | Internal test-data placeholder. | 1 |
| 这是详细描述啊描述啊描述啊描述啊 | Designer detailed-description placeholder. | 1 |
| SHA-256 5beb5f97f4d2bb32046492aa6ffae10995d0c43480d87aab2a465874de2636e5 | Designer long-description stress-test placeholder. | 1 |
| SHA-256 36328c831d68e99b66a30b2b9947c27292da13373713bac5cbbbbc27a505fb00 | Internal designer fixture or ActionScript symbol/trace | 4 |
| SHA-256 2b164c25d3f347e12bcfae2fab0bde5f1e4741848de81e61d63f28c1a202816e | Designer placeholder containing repeated test digits. | 1 |
| 这里是天赋描述哦啊啊啊啊啊ABUDCfkdjfkajfdskjfadskjfakflafdsa | Designer talent-description placeholder with random Latin suffix. | 1 |
| 这里的描述相当的多呢这里的描述相当的多 | Designer long-description placeholder. | 1 |
| 这里的描述相当的多呢这里的描述相当的多呢 | Designer long-description placeholder. | 1 |
| 进 | fragmented HTML node; requires enclosing text translation | 1 |
| SHA-256 f1ee418efc67a5f18c11c2c2f0ce061c8289b3d0b1690745e296b9e2223412e6 | Internal code-branch entry trace. | 1 |
| SHA-256 7f0cd23c0ba52a356c5a2d31dbb9c1abd0d1a26cd63210406fdcf3f9a01c6390 | Internal code-branch entry trace. | 1 |
| SHA-256 18a8b55a2a1932fc4f1b0eb0e375b18707a4f71b0068db4b28f8657e048e4f8b | Internal code-branch entry trace. | 1 |
| 进度条节点 | ActionScript progress-bar instance name. | 2 |
| 进阶材料 1111 | Designer advancement-material placeholder with test digits. | 1 |
| 进阶材料 2222 | Designer advancement-material placeholder with test digits. | 1 |
| SHA-256 ba6c744873a04af216f91b6d8957627cac26eacfb9d49aa8b305a888a943e2f2 | Internal advancement-material hover trace. | 1 |
| 进阶石  111 | Designer advancement-stone placeholder with test digits. | 1 |
| 进阶石  222 | Designer advancement-stone placeholder with test digits. | 1 |
| 述 | fragmented HTML node; requires enclosing text translation | 1 |
| 逃 | fragmented HTML node; requires enclosing text translation | 1 |
| 选 | Fragmented text; requires enclosing text or layout context | 2 |
| SHA-256 7b1f7f351e85882b544fb2053dba2ab97e35b774120789477474c7b403bc785d | Internal L-sort selection trace. | 1 |
| SHA-256 1b161f3524b42b802d672f6a5b1fc8905cf99165d002337cfa4ab76418f71c0c | Internal R-sort selection trace. | 1 |
| SHA-256 781c77120a045a784dabd13613333c4b0faa8a0ce0eaf2a94a9b6ba60dfcd6dc | Internal V-sort selection trace. | 1 |
| SHA-256 edab4e74a377c6ea1c4887200cc0768fd064a60cd4ee0d0e6a4c7e75711e5e66 | Internal selection event trace. | 1 |
| SHA-256 63e536e25a84d81736a027da1f03ee19c26ca6dbd4256b81799e401b79e111a1 | Internal all-sort selection trace. | 1 |
| SHA-256 e1ee67ef3450da1c7e08bf6835372dff5bfec50b39b28f59d3340fc76b3d5c1d | Internal selected talent-ID trace. | 1 |
| SHA-256 67dcb3a26a28f6dab74254f5e4ef773b43305f6bd6ed4f5c41b82d605d36d08b | Internal sorting selection trace. | 1 |
| 选中的武器名字！ | Designer selected-weapon-name placeholder. | 1 |
| SHA-256 6aca34f57f253f6483bcb7db87bcb292b59d7521e8438ad90942669a47192d26 | Internal same-season selection trace. | 1 |
| SHA-256 e94ff1c388600070ca4f09d84a0aa28cb1c87a8fb9522d4f18fb16c738097cb9 | Internal selected-affix-ID trace. | 1 |
| SHA-256 cea7a0605fe32622f0c8fed5c8917cd098dcb16e8097b3ce3655e2d6cd4bdaa2 | Internal selected-index trace. | 1 |
| 速 | Fragmented text; requires enclosing text or layout context | 4 |
| 遍 | fragmented HTML node; requires enclosing text translation | 1 |
| SHA-256 c4f06178b05bdde5082bf0967230f9144ff36aaaff6f4870acee1affadc460c6 | Internal item-ID debug trace. | 2 |
| 道具名称七个字 | Designer item-name placeholder specifying character count. | 1 |
| 道具名称七个字十个字 | Designer item-name placeholder specifying character counts. | 1 |
| 遮 | fragmented HTML node; requires enclosing text translation | 1 |
| 遮罩按钮 | Internal mask-button identifier. | 1 |
| 遮罩背景 | ActionScript instance name for the background mask. | 3 |
| SHA-256 ae97fcfba1211c46c0558f632912577b42f7a4e60833d82cdbfc565024ae15e8 | Internal designer fixture or ActionScript symbol/trace | 4 |
| 都 | Fragmented text; requires enclosing text or layout context | 2 |
| 配件名字呜哈哈 | Nonsensical designer placeholder attachment name. | 2 |
| 里 | fragmented HTML node; requires enclosing text translation | 1 |
| 重 | fragmented HTML node; requires enclosing text translation | 1 |
| 金色碎片碎片碎片片处 | Designer gold-shard placeholder with repeated text. | 1 |
| SHA-256 bcfb0d0748f435ac2d2d6c6d58544ab912ba37d1bf7f00d7ebeaa43d7839c645 | Internal locked-selection trace exposing index. | 1 |
| 键 | Fragmented text; requires enclosing text or layout context | 2 |
| 镇 | fragmented HTML node; requires enclosing text translation | 1 |
| 镜 | Fragmented text; requires enclosing text or layout context | 2 |
| 镶嵌技能描述啊啊啊啊 | Designer socketed-skill-description placeholder. | 1 |
| 闭 | Fragmented text; requires enclosing text or layout context | 2 |
| 间 | fragmented HTML node; requires enclosing text translation | 1 |
| 阵 | Fragmented text; requires enclosing text or layout context | 2 |
| 阻 | fragmented HTML node; requires enclosing text translation | 1 |
| 降 | Fragmented text; requires enclosing text or layout context | 2 |
| 院 | fragmented HTML node; requires enclosing text translation | 1 |
| 除 | fragmented HTML node; requires enclosing text translation | 2 |
| 陷 | Fragmented text; requires enclosing text or layout context | 2 |
| 隐藏界面按钮 | Internal hide-screen button identifier. | 1 |
| SHA-256 f09c7148fded610f91696ce126358c2550588101275b166d1c4a2d5544725b6e | Internal lightning-stage selection trace exposing selectedIndex. | 1 |
| 雷泽柱子 | Confirmed ActionScript identifier collision; exclude from the global GFX exact-string table. Retain a labelID-only mapping only where that caption usage is proven. | 1 |
| 需要xxxx解锁卡 | Designer placeholder requiring an xxxx unlock card. | 3 |
| 青丘柱子 | Confirmed ActionScript identifier collision; exclude from the global GFX exact-string table. Retain a labelID-only mapping only where that caption usage is proven. | 1 |
| 静 | Fragmented text; requires enclosing text or layout context | 2 |
| 面 | fragmented HTML node; requires enclosing text translation | 2 |
| 音 | Fragmented text; requires enclosing text or layout context | 2 |
| 顶 | fragmented HTML node; requires enclosing text translation | 1 |
| 领 | fragmented HTML node; requires enclosing text translation | 2 |
| 领取印记每日奖励时可获得印记经验,连续登陆天数越多,可领取的印记经验越多,(连续登录1-7天每日1经验，连续登录 | fragmented HTML node; requires enclosing text translation | 1 |
| SHA-256 ec672126ded69def15d21fcfa5ccaed6de2f7f7ddc3326b4cda788d6065debe9 | Internal wind-stage selection trace exposing selectedIndex. | 1 |
| SHA-256 f3ef24685899c2db64cb3449837503d237feccb0ee08173e7b0c79ac18ac366a | Internal wind-scroll selection trace exposing selectedIndex. | 1 |
| 馆 | fragmented HTML node; requires enclosing text translation | 1 |
| 首 | Fragmented text; requires enclosing text or layout context | 3 |
| SHA-256 5481316b1403dc2cb214a7c5d7baf9623e33319e3f46fe2b90a3533033948728 | Internal first-entry trace exposing SelectWeaponId. | 1 |
| SHA-256 39d0ff60db084c4bbaa27c4a8241e5cede0d548e86fd7d65771fed287a369518 | Internal height-value trace. | 1 |
| 麟鸣于野·光耀【词缀名字】 | Designer weapon-name placeholder containing a literal Affix Name marker. | 1 |
| SHA-256 ab77a234ee44095395065b8ca3e59e32a54b4232f131bc0310f05c798617b45b | Internal designer fixture or ActionScript symbol/trace | 6 |
| 鼠 | Fragmented text; requires enclosing text or layout context | 2 |
| SHA-256 2f642d76597dbec54cf6787df31900021a416928a53677245be0514c5f9f9bb4 | Internal mouse-event test trace. | 1 |
| （待确认） | Unconfirmed designer placeholder. | 2 |
| （数值和方式待确认） | Unconfirmed designer placeholder for values and methods. | 2 |
| ，更新赛季不重置 | fragmented HTML node; requires enclosing text translation | 2 |

## Owner check after merge

On the translation checkout, run `git pull` and `.\update.bat`. Check the Create Room dialog, room list, lobby menus, Depot, settings, item tooltips, and the newly translated packed-data text. Review the documented width exceptions, especially named/color variants. This PR is not merged and this run did not execute the Windows client.
