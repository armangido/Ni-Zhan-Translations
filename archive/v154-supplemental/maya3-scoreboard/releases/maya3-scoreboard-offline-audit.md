# Maya 3 Hero — scoreboard texture investigation

**Status:** an experimental, structurally checked package copy and standalone DDS remain local only. Neither is installed or visually approved; game-loader compatibility and in-game behavior remain unverified. The Spectators caption's source remains unproven.

## Runtime and source

The parent reported the live map `SV-Maya_3_Main` and scoreboard scene `SVHud.UIScene.TabScore` during the user's session. This audit did not interact with the client and does not contain or upload the private log or screenshot.

The installed `TGame/CookedPC/PVE/SVHUD.upk` has 761,521 bytes and SHA-256 `076d574be736cdb564b65e044ac4c2e10f0b19402491c3036da4719c19078052`. The v88 uncompressed-package parser validated its directory. The target is **`Textures.TabScoreBG`**, Texture2D export 116 at byte 358,475, length 23,364, SHA-256 `13b388137f89bf5bf7c7fbfef7dc0a03003732249d11178cd6bdd5fbea436ee9`. It is separate from `UIScene.TabScore.TabScore_Preview` at 451,519, length 11,383.

The pinned package's serialized object properties give this chain: scoreboard `TabScoreBG` UIImage → `ImageComponentTemplate` draw component → `UITexture_12` → Texture2D export 116. The source is a **512×768 PF_DXT5/BC3 texture with one mip**. Its bulk stream is three independent 131,072-byte expanded LZO blocks.

Local QuickBMS extraction and Windows Chinese OCR on the decoded image identified ten of the screenshot's captions in the texture pixels: 排名, 昵称, 战队, 本局得分, 当前时长, 当前个人分数, 我的最高得分, 我的最高杀敌, 当前关卡奖励 and 掉落列表. The [manifest](../ui-maya3-scoreboard-work.json) records their exact OCR-derived pixel boxes and proposed English. The image itself remained on the Windows device.

`BestScore`, `BestKill`, `CurrentRound`, `CurrentScore`, player data and spectator entries are separate scene widgets. Their live values are not rewritten by this candidate. The screenshot's `观察者` was **not found by OCR in this background**; the scene has a separate Spectators component. A read-only native-package parse located `观察者` in `UTGame.u` as the serialized `Default__TGHUD.SpectatorString` property. Static `TGTabScoreBoard.DrawItemText_Common` source draws that localized string in its spectator branch. The installed `Localization/CHT/utgame.cht`, decoded in memory, contains `[TGHUD] SpectatorString="Observer"`; this does not establish which value the Maya scene resolves. The Maya `SVHUD` scene has not been shown to execute that generic canvas path; the shared property may affect other screens. Do not patch native code or claim the screenshot source is proven without further evidence. The role badge and blank ranking hotkey are outside this batch.

## Local-only candidate and checks

The [staging tool](../../tools/maya3-scoreboard/stage_scoreboard.py) verifies the whole package, texture export, property values, single mip, and image-reference chain. It uses the companion [read-only LZO script](../../tools/maya3-scoreboard/extract_tabscore_lzo.bms), locally reconstructs the ten caption boxes, fits short English labels within those boxes, and uses ImageMagick to encode DXT5. It then substitutes only 4×4 BC3 blocks intersecting the caption boxes into the original decoded stream. Output is refused inside the game tree or a Git checkout, and the output folder must be empty.

The resulting standalone DDS is 512×768, DXT5, one mip, SHA-256 `78f9582f3a2ec70e2a85075b8a18a9f8e6568dc0340c968b106c0e7132a19954`. An independent comparison found **929 changed 4×4 blocks**, all within the caption regions; original compressed blocks, decoded pixels and alpha outside them are identical. Alpha can and does change inside those blocks because the glyphs change. Local English OCR recognized all ten replacement labels after BC3 encoding against both dark and light backgrounds. OCR confirms text recognition, **not visual polish, legibility at game scale, or absence of in-game clipping**.

The actual Windows DDS `--check` and `--stage` entry points reproduced the candidate hash. The separate [package stager](../../tools/maya3-scoreboard/stage_scoreboard_package.py) was then run through its Windows `--check` and `--stage` entry points. It creates a hash-verified baseline copy and a separate experimental package copy, never writes to the source package, and refuses an output inside the source game tree, a Git checkout, or a nonempty directory. Tests also refused a synthetic wrong package and an incorrect DDS.

The offline package has SHA-256 `76cb27d7a9d91ff649505bea850816fb89b1c090eb24010824753e751f6e2da2`; its exact baseline copy retains the source hash above. QuickBMS compressed the candidate as three unpadded LZO blocks of 6,758, 11,671, and 814 bytes; extracting both the original and rebuilt texture reproduced their expected BC3 payloads, and the candidate payload exactly equals the checked DDS. All 1,577 other exports' directory entries and payloads match the baseline byte for byte; an independent full-file comparison found changes only in the target export allocation and its four-byte serialized-size field. Mip count, dimensions, texture tail, package length, and all other export offsets are preserved.

The target export becomes 19,752 bytes instead of 23,364. The unused 3,612-byte gap retains its original bytes; the original had no inter-export gaps, whereas the candidate has one. This preserves other export offsets but leaves a real loader-compatibility question. The repository's manual package parser accepts the directory, but an independent UE viewer could not decode even the untouched original baseline, so it did not validate the candidate or the game's loader. No claim is made about actual game behavior.

Local Windows OCR on images decoded from the **packaged** candidate recognized all ten English labels on both dark and light backgrounds. The images stayed on the Windows PC. OCR is not human visual review, game-scale legibility, or in-game clipping validation.

### Bounded original-size and independent-reader check

The baseline target's three compressed blocks total 22,855 bytes; the checked English payload recompresses to 19,243 bytes with the installed QuickBMS `lzo1x_compress`. Keeping the original export layout would require an exact-size valid compressed representation or another independently verified serialization rule. The installed QuickBMS rejected the tested `lzo1x_1_compress`, `lzo1x_1_11_compress`, `lzo1x_1_12_compress`, `lzo1x_1_15_compress`, and `lzo1x_999_compress` names (exit 8). This bounded test does not prove that an exact-size encoding is impossible. The existing v89/v90 loading-screen installers contain a different, single-block replacement of exactly the original 16,713-byte length, but their repository code does not provide a generator that establishes an equivalent encoding for this three-block texture. No padding was added.

The existing UE Viewer was run read-only against the unchanged baseline and the candidate directly. Both were rejected at the custom `0x3E27A8FF` package wrapper with “Wrong package tag,” before the tool could assess either layout. The prior converted baseline also failed while decoding the texture. Consequently, there is no independent format-aware acceptance of this gap, and the game-loader gate remains open.

The review PNGs, DDS, decoded original texture, compression blocks, baseline copy, and candidate package remain in private local Windows folders. Do not commit or upload them. No live game asset, executable, backup, log, or security feature was changed.

## Reproduce privately

Requires the existing QuickBMS executable, ImageMagick, Python 3.12 with Pillow, NumPy and OpenCV, and the exact pinned package. Substitute actual local paths and use an **empty** folder outside the game and all Git checkouts:

```powershell
py -3.12 -B .\tools\maya3-scoreboard\stage_scoreboard.py --check --package "<game>\TGame\CookedPC\PVE\SVHUD.upk"
py -3.12 -B .\tools\maya3-scoreboard\stage_scoreboard.py --stage --package "<game>\TGame\CookedPC\PVE\SVHUD.upk" --quickbms "<quickbms.exe>" --magick "<magick.exe>" --output-dir "<empty-private-dds-folder>"
py -3.12 -B .\tools\maya3-scoreboard\stage_scoreboard_package.py --check --package "<game>\TGame\CookedPC\PVE\SVHUD.upk" --dds "<private-dds-folder>\TabScoreBG_English_machine_checked.dds"
py -3.12 -B .\tools\maya3-scoreboard\stage_scoreboard_package.py --stage --package "<game>\TGame\CookedPC\PVE\SVHUD.upk" --dds "<private-dds-folder>\TabScoreBG_English_machine_checked.dds" --quickbms "<quickbms.exe>" --output-dir "<empty-private-package-folder>"
```

The tools pin the machine-checked DDS and LZO block sizes; different local font, Pillow, OpenCV, ImageMagick, or compression behavior is refused rather than silently producing a different candidate. Before any in-game test, review the local package-decoded PNGs on the Windows PC, establish or explicitly accept the shortened-export and gap compatibility risk through a suitable loader or a separately approved controlled experiment, and prepare an exact-hash, closed-game backup/install/restore plan. Any change to live files requires separate authorization. If the loader rejects the package, stop; do not change protective controls. In-game QA remains outstanding.
