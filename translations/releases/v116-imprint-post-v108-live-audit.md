# v116 — Post-v108 Imprint live UI review (five screens)

**Status:** five live game screenshots reviewed; no v116 installer and no installed game files modified. Screenshots or proprietary assets are not committed.

The user installed v108 and v112 together and captured **Imprint XP, Collection, Epic Gallery, Weapon Dye and Imprint Auras** in a single logged-in session. v108's underlying text replacements are present, but many strings are visually truncated by original Scaleform text fields.

## Working translations confirmed in screenshots

- Growth: `Claim` (two rewards), `Level Up`, `Lv.`, `EXP` and basic English heading/text.
- Collection: `Collection`, `View Details`, `2024`, `Progress:0/20`.
- Epic: `Epic`, `View Details`, `Progress:0/20`.
- Weapon Dye: `Create Dye` and weapon selector `Astral Realm`.
- Auras: `Slots`, `Aura Slots 99/99`, `All Auras`.

## The top navigation needs short, distinct labels

Currently the tabs visibly read **Imprint | Collection | Epic | Weapon | Imprint**, with first and fifth tabs indistinguishable. The actual stored sources are longer: `Imprint XP`, `Collection`, `Epic Gallery`, `Weapon Dye`, `Imprint Aura`. A compact proposed navigation is:

**Growth | Collection | Epic | Dye | Auras**

This is an *unapplied proposal*, not a screenshot-verified layout fix. Before installation, check the active GFX text width and whether shorter fields remain understandable.

## Other residual text issues

| Page | Screenshot | Existing stored text | Proposed fix |
| --- | --- | --- | --- |
| Shared help | `How to F` (clipped) | `How to Play` | `Help` or wider button field |
| Growth heading | `Daily` | `Daily Bonus` | Short `Daily` if intentionally acceptable, or widen |
| Growth stats | `Today's` | `Today's Imprint XP` | `Today XP` or wider field |
| Growth stats | `Login Streak` | `Login Streak Days` | `Streak` or wider field |
| Growth stats | `Tomorrow's` | `Tomorrow's XP` | `Next XP` or wider field |
| Collection placeholder | `敬请期待` | `敬请期待！` | `Coming Soon`, with full-field guard |
| Collection and Epic | `Progress:0/20` | `Progress` label | Add spacing only if field allows |
| Epic gallery | Chinese lettering on planet/orb artwork, including center/orb and footer art | Possibly a graphic layer | Needs asset-specific graphic/text overlay work; plain UTF-8 editing may not affect image |
| Auras bottom-right | `Aura` | `Aura Summary` | `Summary` or widen panel heading |
| Auras counter | `Aura Slots99/99` | `Aura Slots` | Formatting/spacing as layout permits |

**Not assumed to be errors:** the large empty rewards area, seven empty aura slots and empty Auras inventory; these may be normal empty/unclaimed states. The `Astral Realm –` suffix may mean a missing/unspecified selector variant, not a localization bug.

## Live source inspection, read-only

The local Windows read-only script `tools/legacy-installers/v116/nzqq_imprint_post_v108_scan_v116.py` scanned installed Imprint UI packages without modifying the client:

- `CookedPC/UI/TGUI_Movies_NewUI_Mark.upk`: **post-v108 SHA-256 `d08fc7150b64e24872ba14a17f180068d5759bc7686638c082b0b4da8cb94187`**.
- The five tab sources are still found at offsets **469841, 470189, 470538, 470887 and 471236**; the GFX text objects and UI bounds truncate several of them.
- Other confirmed stored strings include `How to Play` at **469735**, `Daily Bonus` at **634080**, `Today's Imprint XP` at **634248**, `Login Streak Days` at **634325**, `Tomorrow's XP` at **634401**, and `Aura Summary` at **392575**.
- `敬请期待` starts at **767728**, followed by a fullwidth exclamation mark and null terminator, forming `敬请期待！`. This was not patched by v108. Verify the active field and replace the *whole* literal rather than a global substring before claiming an on-screen fix.
- Other scanned packages: `TGUI_Movies_NewUI_Dye.upk` and `TGUI_Movies_NewUI_EpicSetSystem.upk`.

Exact packaged candidates and user-visible issues are recorded in `translations/ui-imprint-live-residual-candidates-v116.json`. Source matches establish candidate file locations, **not** verified active runtime text-field binding, sufficient visual width, or the safety of a new in-place edit.

## Next steps

Keep the game **open** and capture the **Military Rank Chart** and **Armory hovered weapon stats**, then batch the outstanding verified replacements in a single new reversible patch that knows the already-installed v108 output hashes. Do not overwrite the installed v108 files with original source hashes, and preserve v108/v111/v112 recovery manifests and original backups.

**Outcome: installed v108 Imprint translation largely works but requires deliberate short display names, layout fixes and separate artwork localization. v116 is audit only.**
