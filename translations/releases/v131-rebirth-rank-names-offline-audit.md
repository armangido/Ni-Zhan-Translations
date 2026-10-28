# v131 — Rebirth medal names, source-only offline candidate

**Status: scanned, stage-verified, not installed.** User-provided v130 in-game screenshot (2026-10-28) confirms all six Rank Chart tabs are now English and the Rebirth medal grid opens. The **ten medal nameplates** remain Chinese. User reports rank pages 1–100 are fine, and the old Character Info header overlap / Rank Info spacing are separate issues.

## Exact data source

The active `TGame/Config/DefaultRankData.ini` is an F4-header, AES-128-ECB, zlib-packed config; its current v127-installed 3,108-byte binary SHA-256 is:

`4023de2a0a517058549c7e4eeffef64eb72306257da770f70e2aa7fd073e37aa`

The byte-verified unpacked source is **29,510 bytes** with **201 sequential `RankDatas`** records (levels 0–200). Levels 1–100 are English names installed in v127. Levels 101–200 are encoded as **GBK** and repeat ten unique rebirth medal names in ten-record blocks. The Rebirth artwork is in the existing v130 GFX and must not be changed to fix these data-field names.

| Rebirth medal | Source name | English name (compact for nameplate) | `RankDatas` levels |
| --- | --- | --- | --- |
| 1 | 黑铁大元帅 | Black Iron Marshal | 101–110 |
| 2 | 钢铁大元帅 | Steel Marshal | 111–120 |
| 3 | 青铜大元帅 | Bronze Marshal | 121–130 |
| 4 | 白银大元帅 | Silver Marshal | 131–140 |
| 5 | 黄金大元帅 | Gold Marshal | 141–150 |
| 6 | 白金大元帅 | Platinum Marshal | 151–160 |
| 7 | 钻石大元帅 | Diamond Marshal | 161–170 |
| 8 | 至尊大元帅 | Supreme Marshal | 171–180 |
| 9 | 巅峰大元帅 | Pinnacle Marshal | 181–190 |
| 10 | 三军大统帅 | Commander-in-Chief | 191–200 |

The source's `大元帅` is literally "Grand Marshal"; the first nine English display names shorten this to "Marshal" to avoid clipping within the approximately 180px medal label area. The final `三军大统帅` title is rendered as the conventional "Commander-in-Chief". These are proposed **display-friendly translations**, not official names. Their in-game fit is untested.

## v131 safety requirements and verified offline result

The tool `tools/v131/nzqq_v131_rebirth_names_offline_stage.py` implements **`--scan`**, **`--self-test`**, and **`--stage-output`** only. There is deliberately **no installation or restore mode**. It refuses Python `-O`, requires the exact source SHA/size, validates all 201 rank IDs and all 100 original Chinese name fields, and replaces **only the captured `RankName` values at levels 101–200**.

A reverse-substitution check proves the unpacked source is exactly recovered and that the previously translated levels 1–100, `ExpValue`, `Node`, `Skill`, currencies and item reward fields are byte-identical. The new F4 payload is roundtrip-decrypted and compared with the modified bytes. Tests confirmed:

| Check | Result |
| --- | --- |
| Read-only scan against installed v127 catalog | Pass |
| 100 replacements at levels 101–200, exactly ten groups | Pass |
| Prior levels 0–100 preserve their existing English values | Pass |
| All other unpacked data bytes preserved via reverse substitution | Pass |
| Re-encryption and decoding roundtrip | Pass |
| Changed input SHA negative case rejected | Pass |
| Python optimized mode `-O` rejected | Pass |
| Game-tree stage destination rejected; no file created | Pass |
| Installed game modification | **None — game was running** |

**Offline candidate:** `C:\Users\Admin\Downloads\NZQQ_v131_Rebirth_Inspection\DefaultRankData_v131_OFFLINE_CANDIDATE.ini`

- Original encrypted file: **3,108 bytes**, SHA-256 `4023de2a0a517058549c7e4eeffef64eb72306257da770f70e2aa7fd073e37aa`.
- Candidate encrypted file: **3,188 bytes**, SHA-256 `1b01d39ba1e86e2bfca1ef0fab9d8c5d1715c06cd1568c2a16881f7e8ad846cc`.
- Unlike fixed-size embedded GFX patching, a resized F4 config is expected after repacking and is **not** in-place patched.

**Next gate:** create a closed-game, SHA-pinned installer with separate `NZQQ_v131_Backups`, preflight and rollback verification, then test the ten medal nameplates in game. Do not touch or overwrite any v127 backup or the v130 UI package. Do not merge as a live fix before screenshot QA. No proprietary encrypted data, binary or extracted assets are committed to this PR.
