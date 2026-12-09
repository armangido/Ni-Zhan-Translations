# v155 historical review notes

## Batch 4 v155 exact-source review (Windows fallback, 2026-11-27)

The original 19,757-entry source queue now contains **2,100 accepted
Chinese-to-English mappings**, **17,377 still unaccepted**, and **280 strict
formatting holds**, leaving **17,657 entries** for human/source-backed
review. The complete 19,757-entry machine-draft set remains published
separately and is **never counted as accepted English**. See the
reproducible metadata report at reports/v155-review-batch4-coverage.json.

The latest 1,159 added translations are in two active exact-source
glossaries, with complete source-pair provenance:

- glossary/v155-numeric-reviewed.json — **922** numeric gameplay parameter
  values mapped through **144 curated Chinese comment labels** plus exact
  existing glossary labels. Original numerical values, delimiters and
  whitespace are preserved. Corresponding source-phrase evidence is in
  reports/v155-numeric-reviewed-provenance.json.
- glossary/v155-ui-reviewed-batch4.json — **237** reviewed UI, item,
  ability and mission strings, with source/target validation and
  reports/v155-ui-reviewed-batch4-provenance.json.

The review scripts are tools/v155_numeric_comment_review.py,
tools/v155_review_manual_catalog.py and
tools/v155_source_review_coverage.py. The curated input terminology is
overrides/v155_numeric_comment_terminology.json and the manual source
pairs are overrides/v155_ui_manual_batch4.json. No decrypted game
resources were published; all scripts work on the public exact-source
draft queue and do not touch the Windows game client.

The **previous Linux private F4 stage** still contains 137 TGame and
4 Engine files (30,341 and 112 earlier simple-INI replacements). The
Linux device was disconnected during this pass, so **the private stage
has not yet incorporated the 1,159 new source translations**. Rebuild and
verify it after Linux reconnects; do not infer an updated game
translation count from the new glossary entries alone.

## Batch 5 exact gameplay comments — current source acceptance

A further **645** source-exact numeric gameplay-comment translations
were added using 163 curated Chinese technical labels (recoil, attack
speed, projectile range/lifetime, skill cooldown, status effects and
other gameplay parameters). They cover 1,867 additional source
occurrences, preserving all source numbers, the semicolon prefix and
the source's literal `//` comment separators.

- Accepted exact-source mappings:
  glossary/v155-numeric-reviewed-batch5.json
- Reviewed Chinese-to-English technical terminology:
  overrides/v155_numeric_comment_terminology_batch5.json
- Complete per-source provenance:
  reports/v155-numeric-reviewed-batch5-provenance.json
- Reproducible metadata:
  reports/v155-numeric-reviewed-batch5-summary.json

**Batch-5 acceptance snapshot:** reports/v155-review-batch5-coverage.json.
Of the original 19,757 distinct v155 source strings, **2,745** have
validated accepted English, **280** have historic strict-format holds,
and **16,732** remain unaccepted, leaving **17,012 for review**.
Across batches 4 and 5 this adds **1,804** accepted translations
covering **7,759 source occurrences**; the active glossary has
**40,542 keys**. Machine-only previews remain unreviewed and cannot
be installed as finished translations.

Following Linux reconnection, the isolated private F4 stage was **rebuilt**
and checked against the newly accepted mappings:

- `local/v155-f4-staged-batch5-20261127/` — accepted plaintext staging only,
  **188 TGame files with 34,626 reviewed simple-INI substitutions**, plus
  four Engine files with **122** substitutions.
- `local/v155-f4-private-packed-batch5-20261127/` — verified **private**
  F4 re-encoding; 382 original TGame and 23 original Engine F4 files
  round-tripped **byte-for-byte identically**, with exact staged plaintext
  verification of each replacement.
- `reports/v155-f4-batch5-staging.json` — publicly committed, metadata-only
  F4/source SHA verification and revised source-coverage counts.

The isolated package has **NOT** been installed and has not had in-game
visual QA. The source, model and private F4 files remain ignored by Git.
The client installation and original protected resources were untouched.
The stage is safe to audit, not a production-ready translation release.

## Batch 6 — interface and matchmaking messages

Reviewed **237** further source-exact localization messages, primarily for
connection errors, friends, inventory, settings and ranked matchmaking. Each
occurs once in the original v155 review queue. The new mappings and per-source
provenance are in `glossary/v155-ui-reviewed-batch6.json` and
`reports/v155-ui-reviewed-batch6-provenance.json`; machine-only suggestions
remain inactive. The manual review gate also preserves additional bare runtime
substitution names, including `PropName`, with a negative regression test.

The original 19,757-source queue now has **2,982 accepted**, **16,495 without
an accepted translation** and **280 strict-format holds**. See
`reports/v155-review-batch6-coverage.json`. Accepted entries can include
candidate-only compound fields and do not imply complete UI coverage.

The independently checked batch-6 private package is at
`local/v155-f4-private-packed-batch6-20261127/`. It contains **188 TGame**
files with **34,863 simple-INI replacements**, and **4 Engine** files with
**122 replacements**. All **382 TGame and 23 Engine** original containers
were reproduced byte-for-byte. Comparing batch-5 and batch-6 plaintext
stages found exactly **237 changed lines** in two localization files and no
other changes. See `reports/v155-f4-batch6-staging.json`.

No client files were installed or modified, and in-game visual QA is still
required. Some queued dotted values appear to contain UI control identifiers;
their behavior remains unverified, so this pass does not translate them.

## Batch 7 — chat, social and item messages

Reviewed **189** more exact-source messages for chat, friends, inventory,
rewards and purchase prompts. The mappings and source provenance are in
`glossary/v155-ui-reviewed-batch7.json` and
`reports/v155-ui-reviewed-batch7-provenance.json`. Ordered runtime tokens,
markup and escaped newlines are preserved. No machine draft was automatically
accepted.

The original review queue now contains **3,171 accepted**, **16,306 not yet
accepted**, and **280 strict-format holds**, leaving **16,586** to review.
The refreshed private stage in `local/v155-f4-private-packed-batch7-20261127/`
contains **188 TGame files / 35,052** simple-INI replacements and **4 Engine
files / 122** replacements. All **405** valid originals again reproduced
byte-for-byte. Comparing the batch-6 and batch-7 plaintext stages found
exactly **189 changed lines** in `TGameGfxUI.cht`, with no other changes.
See `reports/v155-review-batch7-coverage.json` and
`reports/v155-f4-batch7-staging.json`. Client installation and in-game visual
QA remain separate and were not performed.

## Batch 8 — ranked-match prompts

Reviewed **105** exact-source ranked, matchmaking and clan-match messages,
using the existing glossary's game-mode names where available. Their source
provenance is in `reports/v155-ui-reviewed-batch8-provenance.json`.

The original queue now has **3,276 accepted**, **16,201 unaccepted**, and
**280 strict-format holds**, leaving **16,481** to review. The refreshed private
package at `local/v155-f4-private-packed-batch8-20261127/` contains **188
TGame files / 35,157** simple-INI replacements and **4 Engine files / 122**
replacements. All **405** valid original F4 containers reproduced byte-for-byte.
An independent stage comparison found exactly **105 changed lines** in
`TGMatchUI.cht` and no other changes since batch 7. See
`reports/v155-review-batch8-coverage.json` and
`reports/v155-f4-batch8-staging.json`. The package is not installed and has
not been visually tested in-game.

## Batch 9 — missions and achievements

The **144** previously pending exact-source mission, achievement and account
messages are reviewed and active. The original queue now has **3,420 accepted**,
**16,057 unaccepted**, and **280 format holds**, leaving **16,337** for review.

The rebuilt private package at
`local/v155-f4-private-packed-batch9-recovered-20261127/` has **188 TGame
files / 35,301 replacements** and **4 Engine files / 122 replacements**.
All **405** valid originals round-tripped byte-for-byte; after filesystem sync,
all **192** packed files were reread, hash-checked and decoded, and the copied
private artifacts were independently hash-checked. There is no in-game QA or
client installation. The earlier ENOSPC/writeback failure is documented in
`reports/v155-batch9-quarantine-20261127.md`; its underlying cause remains
unconfirmed. The recovered stage is a separate new directory.

## Batch 10 — review and interface messages

Reviewed 43 additional source-exact messages and clarified one earlier
achievement date while retaining its original numeral sequence. The original
queue now has **3,463 accepted**, **16,014 unaccepted**, and **280 format
holds**: **16,294 remaining**.

The private package at `local/v155-f4-private-packed-batch10-20261127/`
contains **188 TGame files / 35,346 replacements** and **4 Engine files / 122
replacements**. All 405 valid originals round-tripped byte-for-byte. All 192
packed files were reread and decoded after sync; 392 copied artifacts were
hash-checked. The packer now flushes each output and its manifest before
reporting success, and rejects writeback failures. The client was not changed;
in-game visual QA remains outstanding.

## Batch 11 — gameplay parameter comments

The curated exact-comment pass adds **436** reviewed mappings across **730**
occurrences. The private batch-11 package contains **190 TGame files / 36,076
replacements** and **4 Engine files / 122 replacements**. All **405** valid
original containers round-tripped byte-for-byte; all **194** packed files
were decoded and hashed after sync. The original queue has **15,858** entries
remaining. See `reports/v155-review-batch11-coverage.json` and
`reports/v155-f4-batch11-staging.json`. No client installation was changed.

## Batch 12 — high-occurrence gameplay comments

This curated exact-comment pass adds **240** mappings across **1,104**
occurrences. The private batch-12 package contains **190 TGame files / 37,180
replacements** and **4 Engine files / 122 replacements**. All **405** valid
original containers round-tripped byte-for-byte; all **194** packed files
were decoded and hashed after sync. The original queue has **15,618** entries
remaining. See `reports/v155-review-batch12-coverage.json` and
`reports/v155-f4-batch12-staging.json`. No client installation was changed.

## Batch 13 — UI mission and skill text

Reviewed **81** phrases across **411** occurrences. One occurrence is staged
as a simple INI value; the other **410** were compound-record suggestions
not written in the batch-13 package. That package contains
**190 TGame files / 37,181 replacements** and **4 Engine files / 122
replacements**. All **405** valid originals round-tripped and all **194**
packed files were decoded and hashed after sync. **15,537** queue entries
remain. See `reports/v155-f4-batch13-staging.json`. No client files changed.

## Batch 14 — opt-in mission text staging

An opt-in writer handles only the exact 12-field
`.CombatBattleMissonZHDeatilsList` schema in `Config/DefaultUI.ini`. It
replaces reviewed batch-13 values only in `CBMissionZHName` and
`CBMissionZNDetails`, leaving IDs, navigation values and unexpected record
shapes unchanged. All 278 original records matched the observed schema. The
private batch-14 stage contains **162 reviewed mission-field replacements**
in addition to **37,181** simple TGame replacements; Engine has **122** simple
replacements. An independent comparison found 81 changed records and no
other differences. All 405 valid originals round-tripped, and all 194 packed
files were reread and decoded after sync. See
`reports/v155-f4-batch14-mission-staging.json`.

To opt in on a separately exported plaintext tree, add
`--reviewed-mission-fields` to the `stage` command. The resulting stage
manifest records the mode, and the packer independently reproduces both
simple and structured changes. Default staging and plaintext `apply` do not
enable this mode. This is private staging, without in-game visual QA or
client installation.


## v155 status (Linux F4 export, 2026-11-27)

The original v155 installation remains protected: 390 TGame F4 resources
and 428 binary UI resources are inventoried in versions/v155/manifest.json.
Using the recovered decoder on the read-only Linux copy, 382 of 390 TGame
F4 inputs and all 23 additional Engine F4 inputs were exported. Eight
very small TGame containers failed decoder integrity checks; two additional
decoded files did not pass strict plaintext classification. The separate
plaintext exports are under ignored local/ and **are not committed**.

Earlier simple INI audit for TGame: 50,185 Chinese-bearing source occurrences,
including 30,341 safe reviewed-glossary matches, 19,528 missing, and 316
strict-format reviews. The read-only structured-field inventory has 83,074
more occurrences, of which 63,738 match current glossary suggestions,
52 have reviewed numeric-equivalence suggestions, and 19,284 are missing.
Most compound records are candidate-only; the opt-in mission-field writer
described above covers one narrow schema. Engine has another 4,632 parsed rows,
mostly editor localization.

The original exact-source queue had 19,757 distinct missing/review phrases.
The new 1,099 accepted mappings reduce it to 18,816, as detailed above.
Read-only, encrypted staging from the reviewed glossary produced 30,341
replacements in 137 TGame files and 112 replacements in four Engine files.
Original source hashes still match. See reports/v155-f4-coverage.json for
metadata-only extraction and staging results.

The Linux game copy, installed Windows client and original F4 inputs were
not patched. Private F4 re-encoding passed byte-for-byte source roundtrip
and decoded-output verification; 134 TGame and four Engine files were
prepared in isolated, ignored staging only. No client installation or
gameplay test was attempted. In-game UI QA, binary UI extraction, remaining
translations and a v155 release tag are still outstanding.

Do not commit game files, decrypted resource contents, plaintext exports,
backups, private review queues or staged data. Commit only reviewed
exact-source mappings, audit utilities/tests and hash-only metadata.

Batch 15 adds 143 reviewed source translations across 479 occurrences. The
private uninstalled package is `local/v155-f4-private-packed-batch15-20261127/`;
see `reports/v155-f4-batch15-staging.json` for verification and limits.

Batch 16 reviews 115 UI sources across 239 occurrences; 2 are staged by the
current writer. See `reports/v155-f4-batch16-staging.json` for limitations.
The uninstalled package is `local/v155-f4-private-packed-batch16-20261127/`.

Batch 17 stages 108 more reviewed mission fields with the restricted writer;
see `reports/v155-f4-batch17-mission-staging.json`. The uninstalled package is
`local/v155-f4-private-packed-batch17-20261127/`.

Batch 18 reviews 95 rank labels; their records are not yet written by the
current staging tools. See `reports/v155-batch18-rank-staging.json`.

Batch 19 stages 95 reviewed rank names using an opt-in schema-restricted writer.
See `reports/v155-f4-batch19-rank-staging.json`; the uninstalled package is
`local/v155-f4-private-packed-batch19-20261127/`.

Batch 20 adds 107 reviewed gameplay translations across 321 occurrences.
See `reports/v155-f4-batch20-staging.json`; the uninstalled package is
`local/v155-f4-private-packed-batch20-20261127/`.

Batch 21 adds 179 reviewed gameplay translations across 372 occurrences.
See `reports/v155-f4-batch21-staging.json`; the uninstalled package is
`local/v155-f4-private-packed-batch21-20261127/`.

Batch 22 adds 148 reviewed gameplay translations across 285 occurrences.
See `reports/v155-f4-batch22-staging.json`; the uninstalled package is
`local/v155-f4-private-packed-batch22-20261127/`.

Batch 23 adds 40 reviewed gameplay translations across 84 occurrences.
See `reports/v155-f4-batch23-staging.json`; the uninstalled package is
`local/v155-f4-private-packed-batch23-20261127/`.

Batch 24 adds 130 reviewed combat translations across 260 occurrences.
See `reports/v155-f4-batch24-staging.json`; the uninstalled package is
`local/v155-f4-private-packed-batch24-20261127/`.

Batch 25 adds 118 reviewed gameplay translations across 236 occurrences.
See `reports/v155-f4-batch25-staging.json`; the uninstalled package is
`local/v155-f4-private-packed-batch25-20261127/`.

Batch 26 corrects a damage-count description; see
`reports/v155-f4-batch26-correction.json`. The uninstalled package is
`local/v155-f4-private-packed-batch26-20261127/`.

Batch 27 adds 102 reviewed gameplay translations across 204 occurrences.
See `reports/v155-f4-batch27-staging.json`; the uninstalled package is
`local/v155-f4-private-packed-batch27-20261127/`.

Batch 28 reviews 86 wing and character descriptions; their records are not yet
written by the current staging tools. See `reports/v155-batch28-ui-staging.json`.

Batch 29 stages 347 reviewed skill descriptions using an opt-in restricted
writer; see `reports/v155-f4-batch29-skill-staging.json`. The uninstalled
package is `local/v155-f4-private-packed-batch29-20261127/`.

Batch 30 reviews 27 UI sources; their mission fields are not yet included in
the staging allowlist. See `reports/v155-batch30-ui-staging.json`.

Batch 31 stages 36 additional reviewed mission fields; see
`reports/v155-f4-batch31-mission-staging.json`. The uninstalled package is
`local/v155-f4-private-packed-batch31-20261127/`.

Batch 32 adds 105 reviewed gameplay translations across 210 occurrences.
See `reports/v155-f4-batch32-staging.json`; the uninstalled package is
`local/v155-f4-private-packed-batch32-20261127/`.

Batch 33 reviews 66 UI sources; two occurrences are staged by the current
writer. See `reports/v155-f4-batch33-staging.json`. The uninstalled package is
`local/v155-f4-private-packed-batch33-20261127/`.

Batch 34 stages 34 reviewed pet descriptions; see
`reports/v155-f4-batch34-pet-staging.json`. The uninstalled package is
`local/v155-f4-private-packed-batch34-20261127/`.

Batch 35 adds 105 reviewed gameplay translations across 210 occurrences.
See `reports/v155-f4-batch35-staging.json`; the uninstalled package is
`local/v155-f4-private-packed-batch35-20261127/`.

Batch 36 resolves 89 format-held translations and preserves their previous
wording in provenance. See `reports/v155-f4-batch36-staging.json`; the
uninstalled package is `local/v155-f4-private-packed-batch36-20261127/`.

Batch 37 resolves 48 format-held translations and preserves previous wording
in provenance. See `reports/v155-f4-batch37-staging.json`; the uninstalled
package is `local/v155-f4-private-packed-batch37-20261127/`.

Batch 38 resolves 46 format-held translations and preserves prior wording
in provenance. See `reports/v155-f4-batch38-staging.json`; the uninstalled
package is `local/v155-f4-private-packed-batch38-20261127/`.
