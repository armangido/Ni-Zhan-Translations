# v122 — Verified item catalog source for the overflowing Standard Heroine Skills name

**Status: exact source verified; installer and tests prepared. Not applied in the running game.**

## Live in-game regression observed after v121

After the user installed v119 and v120 and launched Ni Zhan, a new screenshot of **Prep → Skills → page 3/6** showed the same long overflowing fourth-row right card label, `Transform into Female Hero (Standard...)`, still overlapping `Slots:` and slot indicators. Most other Skills names (e.g. `Evil Returns`, `Dragon Empress`, `Heroine Sarah`, `Heroine Rita`) remain shortened and the green instruction fits. The category tabs remain Chinese, a separate outstanding issue.

**v120 is installed and its localization file hash matches its expected patched output, but v120 did not fix the visible card.** It changed the `ChangeToFemaleHeroLowVersionBuffTips` string in `TGATD4Game.cht`, which is not sufficient to alter the Skills card's item-name display.

## Corrected source tracing

An earlier source probe searched for the *incomplete* string ending at `(Standard)`, incorrectly concluding the label did not exist in `Config/DefaultItemLibrary.ini`. A more complete exact-string scan for `Transform into Female Hero (Standard Edition)` now confirms **one `ItemChineseName` occurrence in `DefaultItemLibrary.ini`**, as well as a separate `sItemName` occurrence in `DefaultCommodityLibrary.ini` and the pre-v120 localization tip.

The item catalog record is:

- `TGame/Config/DefaultItemLibrary.ini`
- `ItemDatas`: `nItemID = 101870`, `nItemIconID = 3001511`
- Exact `ItemChineseName = "Transform into Female Hero (Standard Edition)"`
- Proposed compact name: **`Heroine (Std.)`**

This is the *same `ItemChineseName` field type* that v112 successfully shortened for the other Skills cards, making it the strongest candidate for the remaining card. The corresponding commodity entry, `nCommodityID = 201324`, is a distinct shop-facing name and is **not modified**. This is source-backed but still must be confirmed by a future in-game screenshot.

## Exact installed source and patch scope

| Source | Value |
| --- | --- |
| Required baseline | **Already v112-patched** `DefaultItemLibrary.ini` |
| Installed pre-v122 source file size | **1,333,492 bytes** |
| Pre-v122 SHA-256 | `77ce61b735ab9bf40b18839efae8e466fa6dd42567cefd0e781dae3a809366dc` |
| Decompressed catalog size | **18,978,551 bytes** |
| Matching full item-name fields | **1** |
| Unpacked byte offset of exact field | **1,780,566** (approximately; script independently locates it by exact field and item IDs) |
| Expected encrypted output SHA-256 | `1aef0282207a7219ae1ac69879b46f3fa5e84085e01d468ef6ffad124b222da0` |

The script is [nzqq_skills_standard_hero_item_v122.py](../../tools/legacy-installers/v122/nzqq_skills_standard_hero_item_v122.py). It requires Python 3.10+ and `cryptography`. It decrypts the F4 AES/zlib catalog in memory, checks the exact source file hash, full `ItemChineseName` field, `nItemID`, `nItemIconID`, and the record's `ItemDatas` type, then re-encrypts and verifies exact plaintext roundtrip. It changes **one name value**, not item mechanics, buffs, IDs, icons or descriptions.

**Scope warning:** Like v112, this modifies a shared item-name catalog, so the short label can also appear wherever this particular item name is used (including inventory/item details). No game geometry, Skills category tabs, v120 localized buff tip or shop-facing commodity name is changed.

## Applying later without repeated logins

On the authorized Windows PC, the installer, menu and synthetic tests are in `C:\Users\Admin\Downloads`. The default command is scan-only:

~~~powershell
python "C:\Users\Admin\Downloads\nzqq_skills_standard_hero_item_v122.py" --scan
~~~

The read-only scan passed on the running post-v112 client. **Do not apply while TGame.exe is running.** For the next planned batch, fully close the game first and run:

~~~powershell
python "C:\Users\Admin\Downloads\nzqq_skills_standard_hero_item_v122.py" --apply
~~~

Or double-click `Run_NZQQ_v122.cmd` and choose Apply. A byte-for-byte pre-v122 backup plus SHA-256 recovery manifest is created in `C:\Users\Admin\Downloads\NZQQ_v122_Backups` (outside TGame).

To undo, exit the game and run:

~~~powershell
python "C:\Users\Admin\Downloads\nzqq_skills_standard_hero_item_v122.py" --restore
~~~

**Dependency:** Restore **v122 before v112**, because they target the same catalog; otherwise v112's manifest will not recognize the post-v122 hash. The existing v108, v111, v119, v120 patches live in different source files and remain untouched.

## Verification

- On installed live client: post-v112 original SHA-256 and exact item/field identifiers matched; `--scan` read-only passed.
- Eight isolated synthetic tests passed: source-scope/roundtrip verification, no-write scanning, apply–restore–reapply, unknown SHA rejection, wrong item-ID rejection, TGame.exe process guard, corrupt backup refusal, unrelated modification refusal.
- A deliberate `--apply` while TGame.exe remained running **refused immediately**. No v122 backup folder/manifest was created and no installed game file changed.
- **No game screenshot has yet verified the shortened `Heroine (Std.)` card text after applying v122.** Keep this experimental label-fix distinct from confirmed visual results.

## Other ongoing UI work

Untranslated six Skills category tabs, Character Info vertical clipped navigation, Mutation card names/ability strings, Imprint instructions and artwork, Armory `射R`, Rank Chart dynamic names and layout are tracked in v114–v119 reports. Do not pretend v122 addresses those unrelated resources. To reduce game startups, combine *future confirmed safe patch candidates* and apply them in one closed-game session.
