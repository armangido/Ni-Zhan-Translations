# Prep and Gifts — live binding and offline candidate

**Status:** the Gift-only candidate has been compiled and packaged as an isolated, hash-checked offline copy. The active `NewUI_Two/AvatarRoom` route and Gift click bindings were observed earlier, but the live caption producer and exact setter invocation were not logged. The candidate is **not installed or visually tested**; Prep remains outside this batch.

## What the synchronized checks established

- In the Armory view, the parent observed the client file opener report `TGUI_Movies_NewUI_Two/AvatarRoom`. The same coordinated Gifts check reported the user's root targets `_level0.AvatarRoom.RightTag.Menu6.textField` and `_level0.AvatarRoom.RightTag.SubMenuMC.SubMenu2.textField`: the first had BindType/Tag1Value **4** and SubType/Tag2Value **0**; the second had BindType **4** and SubType **1**. The previous tab had BindType 10 and SubType -1. These observations identify the displayed Armory movie path and root click binding; they did **not** log the text, the array setter, or the producer.
- For Prep → Skills, the separate checks reported `_level0.Background.TopBar.prepareList_Panel.ModeBtn_0.textField`, `GoToAnyTagInResearchRoom` / `OpenCurSystemMovies`, and `OnOpenMovie GfxMovie_AvatarRoom_0`. They also reported `TGameGfxUI.TGUI_TalentSkill:OnInitialized`, `SetEvolutionDetailInfo`, `UpdateNaturalSkillUI`, and skill-record updates. That supports a TopBar entry leading through the shared AvatarRoom controller to an active Skills component. It does **not** establish the exact movie or caption setter for the Prep category tabs or every Skills label.
- No private log or capture is included here. These are the parent's reported observations from the coordinated local check, not a claim that this audit read or independently reproduced the log.

## Static Gift data trace

The installed `TGame/CookedPC/UI/TGUI_Movies_NewUI_Two.upk` and its embedded AvatarRoom movie retain the [v140 fingerprints](v140-postmerge-active-movie-readonly-audit.md): package SHA-256 `60844e6b097d4fae676a03a123fbb670f6224e8e7a8588673630cee406af87f8`, embedded movie offset 795,421, size 935,647 and SHA-256 `f10e5b021b2426765d774aa2f9258f3557827b55d2956449d54dd1b386608172`. The root `RightTag` is Sprite 2232 in that export; its script SHA-256 is `95a1ef9a450c43b5f7d8a8cf73790381f506cfeb82d91917cdeeeedce0c8b0f8`. The two nested `RightTag` instances use Sprite 2675 inside `PrePropPanel` and `RecyclePanel`, not the observed root path.

In Sprite 2232, `GiftBindType = 4` matches the observed BindType. `UpdateMainMenuName` splits `SubMenuNameArrayStr[i]` and `SubMenuTypeArrayStr[i]` on underscores into name/type arrays. `UpdateSubButtons` sets the Gift flag when `_root.AvatarRoom.BindType == GiftBindType`, uses the Gift-button branch, and assigns the submenu label from `SubMenuNameArray[CurMainIndex][i]`. The baseline movie's default Gift array already contains `Received Gifts_Sent Gifts`; the fresh screenshot nevertheless shows `收到的礼物` and `发送的礼物`, suggesting a runtime override. These are statically identified display operations; the log did not prove that this setter ran or reveal its live array contents.

Two installed configuration sources provide consistent **English** candidates for the observed IDs:

- `DefaultUI.ini`, SHA-256 `919944ad07abdc623d72ae4bf9c70db5cf1c2774a9f2110ccd345ed61da2d0d7`, has `AvatarMainMenuList` Type 4 with subtype 0 `Received` and subtype 1 `Sent`.
- `DefaultCommonDataLibrary.ini`, SHA-256 `15e370015eaf0f4c189221885eb51234118de86cd88bffe1a51da3388cf05ae7`, has `TGAvatarSubMenuArray` nBindType 5 with values 0/1 and names `Received`/`Sent`. The movie's main selection comparison uses BindType + 1, so 5 is compatible with BindType 4; this is a static consistency check, not proof that this configuration populated the live array.

The installed `UTGame.u` declares `TGAvatarSubMenuArray` as config data in `TGOnlineLocalPlayerData`. It also contains adjacent serialized UTF-16 Gift strings corresponding to the historical Chinese captions, but their ownership and runtime use are not established. The separately inspected `TGameGfxUI_New.TGUI_MenuHelp` source creates `SubName_*` from `AvatarMainMenuList` and calls `InitMenuData` from `GfxMovie_AvatarRoom_New`; the observed runtime class was `GfxMovie_AvatarRoom`, so that sibling path cannot be promoted to the active producer without more evidence. The [v140 audit](v140-postmerge-active-movie-readonly-audit.md) records the historical Chinese screenshot despite prior translated menu entries.

**Baseline change:** the current on-disk `UTGame.u` is 103,963,014 bytes with SHA-256 `9ec4dcdf75e45bb4efeb4f0838ae9ff7fa6c2bef6a0a3759d2780e7f0401cb5a`, rather than the earlier v140/v138 recorded custom hash `313ad7e65ee871f177d74efb63de360775a4b049025fd26205d15b0dfb2535a1`. This work did not modify it and does not establish when or why it changed, nor what the running process loaded. Any future native-dependent guard must re-evaluate its baseline and preserve the user's files.

## Gift-only offline candidate

The fresh screenshot reported by the parent shows the English main Gifts tab and the Chinese subtabs `收到的礼物` and `发送的礼物`. The [source stager](../../tools/prep-gifts/stage_gifts_source.py) now proposes **Received Gifts** and **Sent Gifts**. Its exact Chinese-value and subtype guards apply only when the root control is in the Gift tab; other inputs pass through. The source candidate SHA-256 is `0c2bf4e9edb3f0436ecdbfd67fd6f1e7b4ae386ae0d58ad4e6b536c19a95f0d4`.

The [P-code stager](../../tools/prep-gifts/stage_gifts_pcode.py) reproduces the equivalent compiled-action input with SHA-256 `dfc96a213bd2d941a880489d9b21d0f0071dd16afaa6fc8a7411dfe3e809740b`. FFDec 26.3.0 imported it into a separate movie. Its P-code no-op import reproduced the original movie byte for byte. The candidate movie remains 935,647 bytes and has SHA-256 `696a9ff77dc10fa22b87d681fd5fa9dc29bdcd8feebaa09437af14eb7f5c32de`. Keeping the action's original byte length required shortening four non-Gift debug log prefixes for Collection, Mecha, MutationSkill and Massacre, reclaiming 233 bytes; their logging calls and arguments remain. The Gift debug prefix and menu handlers are unchanged.

FFDec XML comparison found 57,790 nodes and exactly one changed `DoActionTag.actionBytes`: Sprite 2232, 22,430 bytes at movie offset 454,826. The second identical baseline action, belonging to the separate nested control, is unchanged. All bytes outside that one action are identical. Re-exported ActionScript contains the two guarded labels; after removing that branch and restoring the four debug prefixes, it matches the original exported source exactly.

The [package stager](../../tools/prep-gifts/stage_gifts_package.py) produced an isolated 105,570,169-byte UPK with SHA-256 `bd4e04a0ee5b719def3e48acb41ff481421ec55ed9cf61d672439a42901beaf5`. An independent comparison found every byte outside the same action at package offset 1,250,247 unchanged. The Windows P-code and package CLI entry points reproduced the pinned hashes; bad P-code, wrong movie and outputs inside a test Git checkout were refused. No binary package or extracted asset is committed.

The static Gift buttons are set to 123×31 pixels. Their initial text-field definitions use 18-pixel font height and roughly 81-pixel bounds, though runtime layout may resize them. **Fit is not established:** the requested full labels could clip. No code changes the button geometry or font. The fresh screenshot is evidence of the visible Chinese captions, not proof of the runtime array producer or that this specific setter ran. A separate in-game test would be required to establish rendering and navigation.

The earlier combined six-Prep/two-Gift source experiment remains local for reference with SHA-256 `3d324e12bebcb9341ec67703335ddf8fb092d72a19d712d8ca594846b06b06ef`; it is not evidence that the Prep setter was reached.

## Notification checkbox

The screenshot's clipped English wording matches the suffix of the installed `Localization/CHT/UTGameUI.cht` `[TGAvatarRoomTips] ReceiveGiftContent` entry (source SHA-256 `e28d47b69ccdb094c57b121e3b387161d62de0e3c0576c20993b48c02a575f93`). That entry combines a gift notification message and the suffix with `@@`; the root movie separately shows `RightTag.bNtfNext_btn` for Gift and sends its click to `AvatarRoom:OnNtfGiftNextBtnClicked`. Its construction has an empty `labelID`. No inspected binding proves the entry supplies this particular checkbox rather than a separate notification. Consequently **“Don't show again” has no staged candidate**, and neither the localization file nor the checkbox was changed.

## Reproduction and remaining evidence

From the repository root, use the hash-matched original movie and FFDec 26.3.0 exports in private folders. Create the output directories before running; substitute local paths:

```powershell
py -3.12 -B .\tools\prep-gifts\stage_gifts_source.py --self-test
py -3.12 -B .\tools\prep-gifts\stage_gifts_pcode.py --stage --package "<game>\TGame\CookedPC\UI\TGUI_Movies_NewUI_Two.upk" --source "<export>\scripts\DefineSprite_2232\frame_1\DoAction.as" --pcode "<pcode-export>\scripts\DefineSprite_2232\frame_1\DoAction.pcode" --output "<private-import>\scripts\DefineSprite_2232\frame_1\DoAction.pcode"
java -jar "<ffdec.jar>" -onerror abort -importScript "<original-movie.gfx>" "<private-candidate.gfx>" "<private-import>"
py -3.12 -B .\tools\prep-gifts\stage_gifts_package.py --check --package "<game>\TGame\CookedPC\UI\TGUI_Movies_NewUI_Two.upk" --source "<export>\scripts\DefineSprite_2232\frame_1\DoAction.as" --movie "<private-candidate.gfx>"
py -3.12 -B .\tools\prep-gifts\stage_gifts_package.py --stage --package "<game>\TGame\CookedPC\UI\TGUI_Movies_NewUI_Two.upk" --source "<export>\scripts\DefineSprite_2232\frame_1\DoAction.as" --movie "<private-candidate.gfx>" --output "<private-folder>\gift-candidate.upk"
```

Export the original root P-code with FFDec `-selectid 2232 -format script:pcode -onerror abort -export script <pcode-export> <original-movie.gfx>`. The exact package, original movie, source and P-code fingerprints are checked; outputs are refused in the source game tree or a Git checkout.

For the existing local log window, useful source-derived filters are `UpdateSubButtons`, `CorrectSelectMenu case GiftBindType`, and `_root.AvatarRoom.BindType` together with `SubType`. The script's `UpdateSubButtons` log records main-menu name/index context, not the Gift caption array itself; these lines may not appear if Flash logging is not routed to the plaintext log. Absence is not proof the code did not run. Do not upload logs or extracted game assets.

The runtime array producer and actual setter invocation remain unproven, as do the full labels' fit and the two click routes after compilation. No further live test is authorized in this Work pass. Any future installation requires separate approval, a closed client, exact baseline and candidate hash checks, and a hash-verified backup outside the game; restore that backup with the client closed if needed. Do not change security features.
