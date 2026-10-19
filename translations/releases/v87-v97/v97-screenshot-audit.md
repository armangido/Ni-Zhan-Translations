# NZQQ UI v97 — Clan, Store and Armory screenshot audit

Reviewed the ten 2026-10-19 screenshots after the earlier Clan and Shard translation patches.

**Important distinction:** Some untranslated labels can be corrected with same-length UTF-8 replacements. Clipped text fields, long catalog item names and combined text layers require GFX/TextField or runtime formatting fixes; a raw string patch alone cannot make a control wider.

## Clan > Clan Card — `image(20261019-080244).png`

| Chinese | Proposed English |
|---|---|
| 青铜级 | Bronze |
| 贫瘠之地 | Barren Land |
| 战队名会在排行榜中显示，方便其他人更好地了解并加入您的战队。 | Your clan appears in rankings so others can find and join. |
| 无 | None |

**Clipped/overlapping:** `Clan announcement (up`, `Reputation Li`.

- Bronze, Barren Land and None may be server-supplied; do not replace globally.
- Use shorter full-field strings for text-field clipping.

## Clan > Rankings — `image(20261019-080249).png`

| Chinese | Proposed English |
|---|---|
| 主战区 | Region |
| 搜索战队 | Find Clan |
| 查看本队排名 | My Rank |
| 搜索结果 | Results |
| 积分排行榜每小时更新一次 | Rankings update hourly |

**Clipped/overlapping:** `800–1000Pl`, `500–799Pla`, `300–499Pla`, `100–299Pla`, `50–99Playe`, `0–49Players`, `Reputation Li`.

- Tab values are partly English but their containers truncate them; needs Flash text-field width/scale.

## Clan > Events — `image(20261019-080254).png`

**Clipped/overlapping:** `Clan signature file (up to 50`, `Clan history (up to 50`, `Clan personnel (up to 50`, `Establishment history: overlaps Clan history title`.

- Replace complete source phrase, not just visible clipped substring.
- History overlap likely involves two separate text fields.

## Clan > Manage — `image(20261019-080257).png`

| Chinese | Proposed English |
|---|---|
| 无需审批 | Open Join |
| 需要审批 | Approval Req |
| 不招募成员 | Recruit Off |

**Clipped/overlapping:** `Clan announcement (up`, `Edit Verify E`, `Clan Messag`, `Rename Clan`, `Reputation Li`.

- Clipping is within adjacent management buttons; safe words alone may not suffice.

## Store > Home — `image(20261019-080359).png`

| Chinese | Proposed English |
|---|---|
| 热门活动 | Hot Deals |
| 已持有 | Owned |

**Clipped/overlapping:** `Not for S`, `Battle Pa`, `(1Items)`, `Long promotional product names`.

- Top category tabs overlap; runtime price and count formatting requires UI or catalog formatting.

## Store > Weapons — `image(20261019-080417).png`

| Chinese | Proposed English |
|---|---|
| 已持有 | Owned |

**Clipped/overlapping:** `Weapon`, `Character`, `Not for S`, `Battle Pa`, `Primary / Sidearm / Melee / Throwables / Ring / Weapon Internet...`.

- Category bar needs spacing/short labels or controlled horizontal scrolling, not global translations.

## Store > Characters — `image(20261019-080432-1).png`

**Clipped/overlapping:** `Character`, `Double Agent Character`, `Nano Agent Character Pack`, `Future Soldier Character`, `Angel of Good and Evil`, `Sakura Ninja Character`.

- Item names are long and overlap portraits. Determine whether they come from server item catalog or client GFX before editing.

## Store > Items — `image(20261019-080432).png`

| Chinese | Proposed English |
|---|---|
| 已持有 | Owned |

**Clipped/overlapping:** `Spray Item / PvP Cat / PvE Cat / Magazine`, `Pharaoh’s Judgment Bur...`, `Visitor from Beyond Bun...`, `Golden Crow – 1543 Bur...`, `100(1Items)`.

- Do not truncate source item names in a shared catalog; prefer TextField shrink-to-fit or ellipsis.

## Store > Not for Sale — `image(20261019-080435).png`

| Chinese | Proposed English |
|---|---|
| 非卖品 | Not for Sale |

**Clipped/overlapping:** `Not for S`, `Long non-sale item names`.

- If a 9-byte fixed slot is verified, use Unlisted as a byte-length-safe short label.

## Store > Monthly — `image(20261019-080435-1).png`

| Chinese | Proposed English |
|---|---|
| 月券可以通过日常签到/日常任务获得 | Earn vouchers from daily logins and tasks |
| 月券商城中的道具会不定期进行更新 | Monthly Shop items change periodically |

**Clipped/overlapping:** `Battle Pa`, `(1Items)`, `(3Day)`, `1 purchases`, `Long monthly-shop item names`.

- Purchase count grammar should use plural-aware client/server formatter (1 purchase).
- Currency abbreviation Vchr. is readable but could use consistent Vouchers tooltip.

## What the v97 Python script does

1. Runs read-only by default and creates `NZQQ_UI_v97_Plan.json` plus per-package JSON manifests.
2. Checks exact file sizes and known v94 Clan anchor offsets, plus groups of distinctive Store/Shard text. Only these verified regions qualify for binary edits.
3. Proposes byte-length-preserving UTF-8 replacements and records unmatched strings. It preserves v94–v96 edits.
4. `--apply` uses a small recovery receipt and has `--restore` support; first run `--plan` and inspect the operation count.
5. It does **not** modify Flash/GFX TextField width, x/y, font size, autoSize, word wrapping, client rendering, server catalog item names, or F4-encrypted configs.

## No directly shown Armory screen

The screenshots show Store categories. The `Armory` top navigation is visible but was not opened. To fix Armory equip/renew/socket buttons with exact offsets, inspect the Armory panel itself.

## Suggested immediate next step

Run the read-only v97 plan and upload its JSON. Where edits are verified, run `--apply` with TGame closed. For everything not found or still clipped, extract/inspect the actual GFX movie and correct text-field dimensions or runtime text formatting. Do not invent offsets.
