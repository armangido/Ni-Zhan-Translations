# v155 migration status — 2026-11-27

## Completed

- The existing annotated v154-final tag resolves to 4334931 locally and on origin.
- All 175 original translation-tree files retained byte-for-byte.
- 110 historical Python scripts retired from the migration branch, preserved in the tag.
- 37,639 unique phrases consolidated. 2,867 historical conflicts recorded.
- 313 contextual candidates recovered from the original main tree.
- 18 supplemental mapping/audit files recovered from unmerged Git branches. 142 additional CHT records, 141 unique file/section/key/source selectors, zero conflicting target translations for those selectors.
- 127 outer-whitespace-only fixes applied with provenance. Latest structural validation flags 1,676 glossary phrases; 35,963 pass. Passing structural validation does not prove translation accuracy.
- 818 v155 files inventoried and verified by SHA-256: 390 F4 containers, 428 binary UI resources, zero plain INI/localization files in scope. No hash mismatches during the independent Windows recheck.
- Standard-library scanner, simple plaintext INI extraction, exact phrase diff, staging, backup/apply/restore for plaintext-only export trees, candidate binding review.
- 50 synthetic, extraction, machine-draft, encryption-fixture and historical-data regression tests pass.
- Plain JSON exchange translation supports exact source mappings, reviewed overrides, content validation and untranslated/review-only reports. The earlier historical glossary had 37,325 strict content passes, 295 reviewed numeric equivalents, and 19 held context entries. The additional 1,099 v155 source-exact mappings all pass strict INI and JSON content checks.
- Migration branch published to origin; main remains unchanged pending full format coverage and QA.

## Subsequent historical content review

- Corrected 88 historical mappings, recording original and corrected English in reports/20261127-placeholder-repairs.json.
- Protected named percent placeholders, positional format arguments, literal percentage signs, named game substitution markers, and existing escaped text. Content checks distinguish full-width percentage and digit notation from runtime serialization.
- Reviewed 207 exact numeric-equivalent source/English pairs (including dates, rank labels, and coupon thresholds). The JSON exchange accepts only those exact pairs, with a separate validation marker; strict INI checks are unchanged by these approvals.
- Reduced the unresolved JSON content review queue from 505 to 173: 157 numeric, 14 format-token, and 2 Chinese-residual cases. The two residual cases intentionally preserve original recording-directory names and remain flagged. Reports/catalog-strict-review.json also retains every strict mismatch, including reviewed pairs.
- These are historical glossary QA results, not proof of v155 source-string coverage or in-game rendering.

## Final offline historical review

- Reviewed all 173 outstanding historical content flags. Corrected 89 further mappings and recorded the old and new English in reports/20261127-content-review-pass2.json. Added 88 exact numeric-equivalence reviews.
- 37,620 of 37,639 entries now pass strict JSON content checks or have an exact reviewed numeric equivalence. This is a validation status, not a full semantic translation or in-game coverage guarantee.
- The remaining 19 have documented context holds: seven discount captions, four angle-delimited labels, two ranking titles, two map-list delimiters, two literal recording paths, one partial markup fragment and one suspicious icon string. All are excluded from automatic English output and need the appropriate source/display context.
- The historical content queue is now triaged. Do not reinterpret or automatically approve these holds merely to raise the percentage.

## Full-catalog offline verification

- All 37,797 current mapping keys passed through one synthetic JSON exchange: 37,778 covered and 19 correctly withheld. Output identifiers, source text, exact English values and numeric-review markers were checked individually.
- Recovered and hash-verified historical mapping-file provenance for all 19 holds. The v143 HUD audit identifies one as Localization/CHT/utgame.cht, TGHUD.KickHelpString, but the historical record is explicitly pending client visual QA.
- The workspace originally lacked a plaintext export. A subsequent audit located the original F4 utility and a v155 Linux copy at /mnt/media/NiZhan155Version.
- The read-only F4 export utility has now been recovered and tested on actual v155 containers. See the source-backed extraction section below.

## Source-backed v155 extraction and translation QA

- Recovered the previously used nzqq_decrypt_f4_ini.py with identical SHA-256, and copied it byte-for-byte into tools/. The F4 format uses AES-128 and zlib after the header, not a header-only strip.
- Used the Linux backup /mnt/media/NiZhan155Version/逆战/ read-only. Exported 382/390 TGame F4 files and 23/23 Engine F4 files to private, Git-ignored local/ paths. Eight tiny TGame F4 containers failed decoder integrity checks. Two other decoded files could not be classified as strict plaintext.
- Verified all 390 original TGame F4 source hashes against the pre-existing inventory (including the eight invalid payloads). Recorded Engine source hashes in versions/v155/engine-f4-source-manifest.json.
- Simple INI extraction: TGame **50,185** occurrences (**29,943 covered**, **19,926 missing**, **316 format reviews**); Engine **4,632** occurrences (**112 covered**, **4,520 missing**).
- Read-only compound field inventory: 83,074 Chinese-bearing occurrences, including 61,994 with existing translation suggestions, 52 numeric-review suggestions and 21,028 missing. These are **not** safely rewritable by the simple INI parser.
- Reviewed **158 additional exact-source mappings** for UI texts, messages, game terms and model-duration labels. Provenance is in reports/v155-new-mapping-provenance.json.
- Prepared private deduplicated TGame review queue: **19,757 distinct** missing/review entries, including **2,772** localization/UI priority phrases. Engine editor-only text remains a separate workstream.
- Read-only staging of the separate plaintext **export only**: 134 TGame files with 29,943 validated replacements; four Engine files with 112 replacements. All unmodified plaintext-export source hashes revalidated.
- Verified private F4 encoder: all 382 decoded TGame F4 sources and 23 decoded Engine F4 sources re-encode byte-for-byte to the original encrypted files (405/405 exact matches).
- Re-encoded the 134 TGame plaintext replacements and four Engine plaintext replacements into an isolated, Git-ignored private F4 staging tree under local/v155-f4-private-packed-verified/. Every candidate was reopened and verified against the accepted plaintext glossary. **No game installation files were written.**
- Historical context audit against actual plaintext proposes **22** supplemental v141-v151 mappings; **119** remain unresolved. Proposals are inactive pending QA.
- Full extraction and candidate counts are in metadata-only reports/v155-f4-coverage.json. Source/translation working files remain ignored under local/.

## v155 19,757-entry offline source draft and reviewed staging

- All **19,757** originally queued Chinese source phrases have an English **machine-translation draft**, stored as mapping-only rows in drafts/v155-offline-mt-candidates.json (not decrypted game assets). Original source queue remains private under local/.
- Offline Argos zh→en v1.9 produced 20,485 unique segment translations (original and fallback checkpointed privately). Each source phrase has one assembled machine candidate; none is automatically activated.
- The final independent structural audit marks **17,904 machine drafts** as placeholder/number/INI-valid, **912 held** for format or historical review, and **941** original queue keys as now covered by accepted glossary mappings. Semantic review is NOT complete: at least 303 syntax-valid machine drafts also have additional suspicious output-collision or hallucination signals. See reports/v155-offline-mt-status.json and reports/v155-mt-quality.json.
- Existing Argos NMT output produced material mistakes on item names, ranks and UI copy. Thus a structural pass is **not** an accurate or release-ready translation. All drafts are under drafts/, never in production glossary/.
- A separate, source-anchored terminology cleanup improves wording in **1,879 unreviewed drafts** (e.g. damage, fragments, Apocalypse and Clan), with exact mapping deltas in drafts/v155-domain-terms-deltas.json. This is machine text normalization only, not human review or automatic patching.
- An independent, **private NLLB-200 Distilled 600M** cross-check generated alternate machine drafts for **2,772 UI/localization strings**. Both models were structurally valid on 2,087 not-already-reviewed strings; 644 source entries had low wording similarity between models. The models agreed exactly on only 99 English outputs. See reports/v155-dual-mt-ui-audit.json. **These alternate outputs are not human reviewed, and neither the non-commercially licensed weights nor the alternate text corpus were uploaded.**
- Added **343 new directly reviewed** v155 exact-source phrases and **756** source-exact rule compositions from already reviewed item names (durations, levels, skin cards, fragments), all validated for source tokens and original numeric values.
- Source-backed accepted-translation queue is now **18,816 distinct** outstanding entries (18,536 missing and 280 previously translated but strict-format flagged), including 2,684 localization/UI-priority strings. This is the number awaiting accepted English, not the number lacking a machine draft.
- Reviewed-only simple-INI coverage is now **30,341 of 50,185** TGame source occurrences; 19,528 are still missing and 316 require strict-format review. Read-only compound-field inventory has 19,284 unmatched Chinese strings among 83,074 occurrences.
- Current verified private F4 staged outputs: **137 TGame F4 files**, 30,341 reviewed simple INI substitutions, and **4 Engine F4 files**, 112 substitutions. The 405 original valid F4 files still reproduce exactly and source hash checks passed; the live client was not modified.
- This earlier Linux pass had 46 regression tests for source preservation, F4 coding and offline draft checks. The newer Windows fallback suite is reported below; three tests are platform-dependent and skipped there.
- The model binaries and private decoded resource text are not committed to GitHub; only mapping-only datasets, Python tools, metadata, and synthetic tests are tracked.

## Additional exact-source review — Windows fallback, 2026-11-27

- The Linux NiZhanTest connector was disconnected during this pass; the GitHub repository was checked out to a separate Windows review workspace. No decrypted Linux resource or game installation was accessed or changed.
- Added **922** safely reconstructed numeric gameplay-comment translations using 144 curated Chinese parameter terms plus 48 exact existing-glossary labels. Each new English pair retains its original number and entire semicolon/comment prefix exactly, with 2,317 source occurrences covered. See overrides/v155_numeric_comment_terminology.json, glossary/v155-numeric-reviewed.json, and reports/v155-numeric-reviewed-provenance.json.
- Independently checked **237** exact Chinese UI/item/mission/ability phrases, 3,575 source occurrences. Two drafted candidates were excluded because their source strings were not in the original 19,757-entry queue. All accepted texts preserve numeric signatures, dynamic identifiers and markup. See overrides/v155_ui_manual_batch4.json and glossary/v155-ui-reviewed-batch4.json.
- **1,159 new accepted source pairs** in this pass, covering **5,892 occurrences**. Original machine translations were not promoted automatically.
- Current active glossary total is **39,897 keys** (historical mappings plus all validated v155 additions).
- On the fixed original 19,757-source queue: **2,100 accepted**, **280 strict-format review holds** and **17,377 not yet accepted**, giving **17,657 remaining**. This exact-source acceptance count excludes machine-only suggestions; see reports/v155-review-batch4-coverage.json.
- The original Linux-only **137 TGame + 4 Engine private F4 staging package is not yet rebuilt** with these 1,159 additional translations. Its earlier 30,341 / 112 simple-INI substitution counts are historical, not new coverage claims. Re-run Linux extraction/diff/stage/pack with verified source hashes when the server reconnects; no installed client changes.
- Batch-4 suite: **56 regression cases, 3 platform-dependent skips on Windows**; verified original Git blob byte-for-byte integrity to avoid Windows CRLF conversion affecting checksums. The batch-5 suite adds independent source/number/provenance checks.

## Additional exact gameplay parameter review — batch 5

- Examined the highest-frequency remaining numeric gameplay comments after batch 4. A second curated terminology table of **163 source-exact Chinese labels** generated **645 further validated English translations**, covering **1,867 source occurrences**. Original numeric strings and comment prefixes were retained byte-for-byte.
- Added glossary/v155-numeric-reviewed-batch5.json, overrides/v155_numeric_comment_terminology_batch5.json and reports/v155-numeric-reviewed-batch5-provenance.json. All 645 replacements passed exact source, number, INI, and content validation; machine translations were not automatically promoted.
- Across this Windows fallback session: **1,804 additional accepted source pairs**, totaling **7,759 source occurrences**. The active glossary now has **40,542 keys**.
- The fixed original v155 queue now contains **2,745 accepted**, **16,732 not accepted** and **280 strict-format review holds**, leaving **17,012** for review. See reports/v155-review-batch5-coverage.json; reports/v155-review-batch4-coverage.json is retained as an earlier audit snapshot.
- At the time of the Windows-only batch-5 review, the old Linux F4 stage remained untouched; the separate, later section below documents the successfully rebuilt private F4 stage after reconnection.
- **59 regression cases, with 3 Windows-only skips** passed after both new review batches, including exact-source prefix/number preservation, glossary integrity, provenance hashes and historical-to-current coverage comparison.

## Linux reconnected — verified batch-5 private F4 staging

- Synced the same GitHub translation branch to the Linux NiZhanTest workspace; **all 61 regression tests now pass on Linux**, including new private F4 staging metadata checks (no Windows-only skips).
- Reverified the exported source manifests with **382 TGame and 23 Engine files**, zero SHA-256 mismatches.
- Rebuilt the accepted-only plaintext stage under local/v155-f4-staged-batch5-20261127: **188 TGame files with 34,626 simple-INI replacements**, and **4 Engine files with 122 replacements**. This is a gain of **4,285 TGame and 10 Engine replacement occurrences** over the earlier verified stage.
- Re-encoded the reviewed plaintext stage to private F4 under local/v155-f4-private-packed-batch5-20261127; validated **382/382 TGame and 23/23 Engine byte-for-byte original container round-trips**, reopened each private F4 output and verified its staged English against the active glossary.
- Regenerated the source-backed review queue under local/v155-f4-reviewed-batch5-20261127. It independently matches the public acceptance audit: **17,012 distinct pending**, comprising 16,732 unaccepted source strings and 280 strict-format holds. The simple-INI TGame audit now has **34,626 covered**, **15,243 missing** and **316 format reviews**, while the Engine simple INI has 122 covered.
- Published only the metadata report **reports/v155-f4-batch5-staging.json**. All decrypted/packed resource bytes, game assets, machine models and private source inventories remain Git-ignored; no Windows client files, game binaries or original F4 resources were modified or installed.
- This is a **validated private staging package, not a release**. Compound record fields, binary UI resources and visual QA still require further work.

## Batch 6 — reviewed interface messages, 2026-11-27

- Independently reviewed **237** exact-source interface messages covering connection failures, friends, inventory, settings and ranked matchmaking. All have source/number/format validation and provenance in `reports/v155-ui-reviewed-batch6-provenance.json`.
- Added a fail-closed manual-review check for additional bare substitution identifiers. A regression demonstrated the old gate accepted a missing `PropName`; it now rejects missing or changed tokens. A scan of the prior active glossary found no mismatches for the newly recognized names.
- The fixed original queue now has **2,982 accepted**, **16,495 unaccepted**, and **280 strict-format holds**: **16,775 remaining**. The active glossary has **40,779 keys**. The fresh extraction and structured inventory reproduce these queue totals.
- The private batch-6 plaintext stage has **188 TGame files / 34,863 replacements** and **4 Engine files / 122 replacements**. The packed stage reproduces all **405/405** valid originals byte-for-byte and verifies every staged replacement. Comparison with batch 5 found exactly **237 changed lines**, in `TGMatchUI.cht` (30) and `UTGameUI.cht` (207), with no other line changes. Metadata: `reports/v155-f4-batch6-staging.json`.
- The **65-test Linux regression suite passes**. Private stages are under `local/v155-f4-staged-batch6-20261127/` and `local/v155-f4-private-packed-batch6-20261127/`; the refreshed private review queue is under `local/v155-f4-reviewed-batch6-20261127/`. The client and original protected resources were not modified or installed.
- Several queued dotted values appear to be UI control identifiers. Their runtime use is not established, so they were left unchanged rather than translating their apparent labels.

## Batch 7 — reviewed chat, social and item messages, 2026-11-27

- Reviewed **189** exact-source player-facing messages for chat, social features, rewards, inventory and purchase prompts. Source evidence is in `reports/v155-ui-reviewed-batch7-provenance.json`. The review gate rejected one reordered dynamic token and skipped one source with an incorrectly escaped newline; both were corrected before acceptance.
- The fixed original queue now has **3,171 accepted**, **16,306 unaccepted**, and **280 strict-format holds**: **16,586 remaining**. The active glossary has **40,968 keys**; the freshly rebuilt source queue independently matches these counts.
- Rebuilt private stage: **188 TGame files / 35,052 replacements**, **4 Engine files / 122 replacements**, and **405/405 byte-identical original F4 round-trips**. A line-by-line comparison with batch 6 identified exactly **189 changed lines** in `TGameGfxUI.cht` and no other changes. Metadata: `reports/v155-f4-batch7-staging.json`.
- **68/68 Linux regression tests pass**. The private package, plaintext stage and refreshed queue are under `local/v155-f4-private-packed-batch7-20261127/`, `local/v155-f4-staged-batch7-20261127/` and `local/v155-f4-reviewed-batch7-20261127/`. No live client files were changed or installed.

## Batch 8 — ranked and clan-match messages, 2026-11-27

- Reviewed **105** exact-source ranked, matchmaking and clan-match messages, with existing game-mode terminology and source provenance in `reports/v155-ui-reviewed-batch8-provenance.json`.
- The original queue now has **3,276 accepted**, **16,201 unaccepted**, and **280 strict-format holds**: **16,481 remaining**. The active glossary has **41,073 keys**; the rebuilt source queue independently matches these counts.
- Rebuilt private stage: **188 TGame files / 35,157 replacements**, **4 Engine files / 122 replacements**, and **405/405 byte-identical original F4 round-trips**. A comparison with batch 7 found exactly **105 changed lines** in `TGMatchUI.cht` and no other changes. Metadata: `reports/v155-f4-batch8-staging.json`.
- **70/70 Linux regression tests pass**. The private package, plaintext stage and refreshed queue are under `local/v155-f4-private-packed-batch8-20261127/`, `local/v155-f4-staged-batch8-20261127/` and `local/v155-f4-reviewed-batch8-20261127/`. No client files were changed or installed.

## Batch 9 — recovered mission and achievement review, 2026-11-27

- The **144 reviewed exact-source mission, achievement and account pairs** are active in `glossary/v155-ui-reviewed-batch9.json`; bare `SurveyName` and `Num` substitutions now have negative regression tests.
- During the batch-9 rebuild, the packer initially reported success, but later reads found **62/188** TGame plaintext-stage hash mismatches, **187/188** packed TGame files all zero, one other packed file failing to decode, and an all-zero packed manifest. A forced flush later returned **ENOSPC** even though `df` showed about **1.4 GiB** available; the underlying cause is not established. A modified test helper also became all zero, and the later test run failed to import six modules. Treat all batch-9 temporary artifacts as quarantined.
- The original exported TGame files were rechecked **382/382** and the batch-8 private package **192/192** against hashes. A fresh batch-9 workspace and stage were created after disk space recovered. The new package reproduced **405/405** original containers, and all **192** packed files were reread, hash-checked and decoded after a successful filesystem sync; **394** copied artifact files were independently hash-checked. A line comparison found precisely **144** new changes and no others. **73/73 tests pass.** The earlier error remains unexplained; do not use the original quarantined batch-9 output.
- Current private package: `local/v155-f4-private-packed-batch9-recovered-20261127/`, **188 TGame / 35,301 replacements** and **4 Engine / 122 replacements**. Current original queue: **3,420 accepted**, **16,057 unaccepted**, **280 format holds**, **16,337 remaining**. Metadata: `reports/v155-f4-batch9-recovered-staging.json`.

## Batch 10 — review and interface messages, 2026-11-27

- Reviewed **43** more exact-source interface messages covering **45** source occurrences and corrected one previous date translation; correction evidence is in `reports/v155-review10-corrections.json`.
- The packer now fsyncs output files and its manifest, rereads them, and propagates writeback failures before reporting success. A synthetic ENOSPC regression failed before the fix and passes afterward. **75/75 Linux tests pass.**
- The refreshed private stage has **188 TGame files / 35,346 replacements** and **4 Engine files / 122 replacements**. All **405/405** valid original containers round-tripped byte-for-byte; **192** packed files were decoded and hashed after sync and **392** copied artifacts were hash-verified. Against batch 9, exactly **45** newly translated lines and **1** corrected line changed. See `reports/v155-f4-batch10-staging.json`.
- The original queue has **3,463 accepted**, **16,014 unaccepted** and **280 strict-format holds**: **16,294 remaining**. Current private package: `local/v155-f4-private-packed-batch10-20261127/`. No client files were changed or installed.

## Batch 11 — exact gameplay comments, 2026-11-27

- Reviewed 160 exact comment labels; 156 apply to **436** new source mappings covering **730** occurrences. `--curated-only` prevents reuse of unrelated historical glossary terms. See `reports/v155-numeric-reviewed-batch11-provenance.json`.
- **77/77 tests pass.** The new private stage contains **190 TGame files / 36,076 replacements** and **4 Engine files / 122 replacements**. The 405 valid originals round-tripped; 194 packed files were decoded and hashed after sync, and 397 copied artifacts matched. The batch-10 comparison found exactly 730 new lines and no other changes. See `reports/v155-f4-batch11-staging.json`.
- Original queue: **3,899 accepted**, **15,578 unaccepted**, **280 holds**, **15,858 remaining**. Current private package: `local/v155-f4-private-packed-batch11-20261127/`. No live client files were changed.

## Batch 12 — high-occurrence gameplay comments, 2026-11-27

- Reviewed **168** exact comment labels, producing **240** new source mappings across **1,104** occurrences. Only the explicit curated lexicon was used; see `reports/v155-numeric-reviewed-batch12-provenance.json`.
- **78/78 tests pass.** The private stage contains **190 TGame files / 37,180 replacements** and **4 Engine files / 122 replacements**. The 405 valid originals round-tripped; 194 packed files were decoded and hashed after sync, and 397 copied artifacts matched. Against batch 11, exactly 1,104 lines changed. See `reports/v155-f4-batch12-staging.json`.
- Original queue: **4,139 accepted**, **15,338 unaccepted**, **280 holds**, **15,618 remaining**. Current private package: `local/v155-f4-private-packed-batch12-20261127/`. No live client files were changed.

## Batch 13 — UI missions and skills, 2026-11-27

- Reviewed **81** exact-source UI phrases across **411** occurrences. Only **1** occurrence was staged as a simple INI value in batch 13; the other **410** occur in compound records. No machine drafts were promoted. See `reports/v155-ui-reviewed-batch13-provenance.json`.
- **79/79 tests pass.** The private stage contains **190 TGame files / 37,181 replacements** and **4 Engine files / 122 replacements**. The 405 valid originals round-tripped; 194 packed files were decoded and hashed after sync, and 397 copied artifacts matched. Exactly one simple INI line changed against batch 12. See `reports/v155-f4-batch13-staging.json`.
- Original queue: **4,220 accepted**, **15,257 unaccepted**, **280 holds**, **15,537 remaining**. Current private package: `local/v155-f4-private-packed-batch13-20261127/`. No live client files were changed.

## Batch 14 — opt-in mission-field staging, 2026-11-27

- Added an opt-in writer for the exact observed 12-field mission record in `Config/DefaultUI.ini`, limited to batch-13 reviewed `CBMissionZHName` and `CBMissionZNDetails` strings. All **278/278** original records matched the schema. Default staging and plaintext apply do not enable it.
- **162 reviewed fields in 81 records** are staged; an independent comparison found no other changes. TGame has **37,181 simple + 162 structured** replacements in 190 files; Engine has **122 simple** replacements in four files. All **405** valid originals round-tripped, and all **194** packed files were reread and decoded after sync. **82/82 synthetic/regression tests pass.** See `reports/v155-f4-batch14-mission-staging.json`.
- Current package: `local/v155-f4-private-packed-batch14-final-20261127/`. This is uninstalled private staging; actual client parsing and visual QA remain open. The original queue remains **15,537** entries needing review.

## Not complete

- The **latest** acceptance audit has **15,537 TGame entries** needing review (15,257 not accepted and 280 strict-format holds); every entry retains an offline candidate, but machine text is not considered finished or release-ready.
- Eight original F4 containers fail decoder integrity checks; two decoded files are not strict plaintext. No guesses or lossy rewrites are used for them.
- Other compound record schemas and 428 binary UI assets are not rewritten; safe support needs format-specific handling and tests.
- Isolated F4 re-encoding works for validated, simple INI replacements only; no Windows client deployment or gameplay test is approved. No in-game visual verification, Windows client patch, v155 release tag or merge to main.

## Resume

Continue semantic checks using the **latest** reproducible acceptance report
reports/v155-review-batch13-coverage.json and the source/draft queue at
drafts/v155-offline-mt-candidates.json. Continue exact-source reviews in UI,
item and gameplay groups, without promoting machine-generated entries.
The batch-14 private staging is verified. Rebuild again after any further accepted source-map changes, and keep it isolated until approved QA.
Prioritize 303 collision/hallucination alerts, 912 strict-format holds, and
game-specific item names. Preserve exact Chinese source keys, literal
identifiers, placeholders, punctuation and numeric values. Only promote
individually reviewed source-English pairs into active glossary mappings.
Re-run extract, stage, pack, roundtrip and in-game visual QA before release.

The private encrypted staging set is available for a future controlled
integration test, but not installed. Only after explicit owner approval and a
verified backup/restore plan should any live client files be changed.
Never bypass client integrity or anti-cheat protections.

The original handoff remains the scope and safety reference.

## Batch 15 — reviewed gameplay parameter comments

- Added **143** exact-source translations across **479** source occurrences from 117 curated comment labels. The original queue has **4,363 accepted** and **15,394 remaining** (including 280 format holds). See `reports/v155-review-batch15-coverage.json`.
- The private package contains **190 TGame files / 37,822 replacements** (including 162 structured mission fields) and **4 Engine files / 122 replacements**. The 405 valid originals round-tripped byte-for-byte, all 194 packed files were decoded and hash-checked after sync, and 392 copied artifacts matched. An independent comparison found exactly 479 added substitutions and no unrelated changes. **82/82 tests pass.** See `reports/v155-f4-batch15-staging.json`.
- Current uninstalled package: `local/v155-f4-private-packed-batch15-20261127/`. Client testing remains outstanding.

## Batch 16 — reviewed player-facing text

- Reviewed **115** exact UI sources across **239** occurrences. Only **2** occurrences are written by the current staging paths; the other **237** remain unstaged. The original queue has **4,478 accepted** and **15,279 remaining**, including 280 format holds. See `reports/v155-review-batch16-coverage.json`.
- The private package contains **190 TGame files / 37,824 replacements** (including 162 reviewed mission fields) and **4 Engine files / 122 replacements**. All 405 valid originals round-tripped, all 194 packed files were decoded and hash-checked after sync, and 392 copied artifacts matched. Independent comparison found 2 new simple replacements and no unrelated changes. **82/82 tests pass.** See `reports/v155-f4-batch16-staging.json`.
- Current uninstalled package: `local/v155-f4-private-packed-batch16-20261127/`. In-game testing remains outstanding.

## Batch 17 — additional reviewed mission fields

- The opt-in mission writer now includes the separately reviewed batch 16 allowlist, while retaining the earlier v1 mode for historical packages. The exact 12-field record schema and two text-field restriction are unchanged. **108** additional reviewed mission fields across **53** sources are staged.
- TGame contains **37,662 simple + 270 structured = 37,932 replacements** in 190 files; Engine contains 122 replacements in four files. All 405 valid originals round-tripped; all 194 packed files were decoded and hash-checked after sync, and 392 copied artifacts matched. Independent comparison found exactly 108 mission field substitutions and no other changes. **83/83 tests pass.** See `reports/v155-f4-batch17-mission-staging.json`.
- The original queue remains **4,478 accepted / 15,279 remaining**, including 280 format holds. Current uninstalled package: `local/v155-f4-private-packed-batch17-20261127/`. In-game testing remains outstanding.

## Batch 18 — rank labels

- Reviewed **95** rank and grade labels across **190** occurrences. The original queue has **4,573 accepted** and **15,184 remaining**, including 280 format holds. See `reports/v155-review-batch18-coverage.json`.
- Rebuilt private stage content and both manifests match batch 17 byte-for-byte; the rank labels are not yet staged by the supported writers. The previously verified package remains `local/v155-f4-private-packed-batch17-20261127/`. **83/83 tests pass.** See `reports/v155-batch18-rank-staging.json`.

## Batch 19 — reviewed rank field staging

- Added a separate opt-in rank writer for the `Name` field of the exact observed five-field `.RankInfo` schema. All 100 source records matched; **95 reviewed rank fields** were staged. The earlier structured modes remain reproducible.
- TGame has **37,662 simple + 270 mission + 95 rank = 38,027 replacements** in 190 files; Engine has 122 in four files. All 405 valid originals round-tripped; all 194 packed files were decoded and hash-checked after sync, and 392 copied artifacts matched. Independent comparison found exactly 95 name changes and no other changes. **84/84 tests pass.** See `reports/v155-f4-batch19-rank-staging.json`.
- The original review queue remains **4,573 accepted / 15,184 remaining**, including 280 format holds. Current uninstalled package: `local/v155-f4-private-packed-batch19-20261127/`. In-game testing remains outstanding.

## Batch 20 — gameplay descriptions

- Added **107** exact-source translations covering **321** occurrences. The original queue has **4,680 accepted** and **15,077 remaining**, including 280 format holds. See `reports/v155-review-batch20-coverage.json`.
- The private package contains **190 TGame files / 38,348 replacements** (including 270 mission and 95 rank fields) and **4 Engine files / 122 replacements**. All 405 valid originals round-tripped; all 194 packed files were decoded and hash-checked after sync, and 392 copied artifacts matched. Independent comparison found exactly 321 new simple replacements and no unrelated changes. **84/84 tests pass.** See `reports/v155-f4-batch20-staging.json`.
- Current uninstalled package: `local/v155-f4-private-packed-batch20-20261127/`. In-game testing remains outstanding.

## Batch 21 — gameplay descriptions

- Added **179** exact-source translations covering **372** occurrences. The original queue has **4,859 accepted** and **14,898 remaining**, including 280 format holds. See `reports/v155-review-batch21-coverage.json`.
- The private package contains **190 TGame files / 38,720 replacements** (including 270 mission and 95 rank fields) and **4 Engine files / 122 replacements**. All 405 valid originals round-tripped; all 194 packed files were decoded and hash-checked after sync, and 392 copied artifacts matched. Independent comparison found exactly 372 new simple replacements and no unrelated changes. **84/84 tests pass.** See `reports/v155-f4-batch21-staging.json`.
- Current uninstalled package: `local/v155-f4-private-packed-batch21-20261127/`. In-game testing remains outstanding.

## Batch 22 — gameplay descriptions

- Added **148** exact-source translations covering **285** occurrences. The original queue has **5,007 accepted** and **14,750 remaining**, including 280 format holds. See `reports/v155-review-batch22-coverage.json`.
- The private package contains **191 TGame files / 39,005 replacements** (including 270 mission and 95 rank fields) and **4 Engine files / 122 replacements**. All 405 valid originals round-tripped; all 195 packed files were decoded and hash-checked after sync, and 394 copied artifacts matched. Independent comparison found exactly 285 new simple replacements and no unrelated changes. **84/84 tests pass.** See `reports/v155-f4-batch22-staging.json`.
- Current uninstalled package: `local/v155-f4-private-packed-batch22-20261127/`. In-game testing remains outstanding.

## Batch 23 — gameplay descriptions

- Added **40** exact-source translations covering **84** occurrences. The original queue has **5,047 accepted** and **14,710 remaining**, including 280 format holds. See `reports/v155-review-batch23-coverage.json`.
- The private package contains **191 TGame files / 39,089 replacements** (including 270 mission and 95 rank fields) and **4 Engine files / 122 replacements**. All 405 valid originals round-tripped; all 195 packed files were decoded and hash-checked after sync, and 394 copied artifacts matched. Independent comparison found exactly 84 new simple replacements and no unrelated changes. **84/84 tests pass.** See `reports/v155-f4-batch23-staging.json`.
- Current uninstalled package: `local/v155-f4-private-packed-batch23-20261127/`. In-game testing remains outstanding.

## Batch 24 — combat and skill descriptions

- Added **130** exact-source translations covering **260** occurrences. The original queue has **5,177 accepted** and **14,580 remaining**, including 280 format holds. See `reports/v155-review-batch24-coverage.json`.
- The private package contains **193 TGame files / 39,349 replacements** (including 270 mission and 95 rank fields) and **4 Engine files / 122 replacements**. All 405 valid originals round-tripped; all 197 packed files were decoded and hash-checked after sync, and 398 copied artifacts matched. Independent comparison found exactly 260 new simple replacements and no unrelated changes. **84/84 tests pass.** See `reports/v155-f4-batch24-staging.json`.
- Current uninstalled package: `local/v155-f4-private-packed-batch24-20261127/`. In-game testing remains outstanding.

## Batch 25 — gameplay descriptions

- Added **118** exact-source translations covering **236** occurrences. The original queue has **5,295 accepted** and **14,462 remaining**, including 280 format holds. See `reports/v155-review-batch25-coverage.json`.
- The private package contains **193 TGame files / 39,585 replacements** (including 270 mission and 95 rank fields) and **4 Engine files / 122 replacements**. All 405 valid originals round-tripped; all 197 packed files were decoded and hash-checked after sync, and 398 copied artifacts matched. Independent comparison found exactly 236 new simple replacements and no unrelated changes. **84/84 tests pass.** See `reports/v155-f4-batch25-staging.json`.
- Current uninstalled package: `local/v155-f4-private-packed-batch25-20261127/`. In-game testing remains outstanding.

## Batch 26 — source wording correction

- Corrected one gameplay parameter description: it specifies how many times a unit can deal damage, not how many times it can receive damage. Both staged occurrences were updated; the acceptance count is unchanged.
- All 405 valid originals round-tripped, 197 packed files were decoded and hash-checked after sync, and 398 copied artifacts matched. Independent comparison found precisely two corrected occurrences and no other changes. **84/84 tests pass.** See `reports/v155-f4-batch26-correction.json`.
- Current uninstalled package: `local/v155-f4-private-packed-batch26-20261127/`; the original queue remains **5,295 accepted / 14,462 remaining**, including 280 format holds.

## Batch 27 — gameplay descriptions

- Added **102** exact-source translations covering **204** occurrences. The original queue has **5,397 accepted** and **14,360 remaining**, including 280 format holds. See `reports/v155-review-batch27-coverage.json`.
- The private package contains **194 TGame files / 39,789 replacements** (including 270 mission and 95 rank fields) and **4 Engine files / 122 replacements**. All 405 valid originals round-tripped; all 198 packed files were decoded and hash-checked after sync, and 400 copied artifacts matched. Independent comparison found exactly 204 new simple replacements and no unrelated changes. **84/84 tests pass.** See `reports/v155-f4-batch27-staging.json`.
- Current uninstalled package: `local/v155-f4-private-packed-batch27-20261127/`. In-game testing remains outstanding.

## Batch 28 — wing and character descriptions

- Reviewed **86** exact UI sources across **323** occurrences, retaining existing exact item and character names. The original queue has **5,483 accepted** and **14,274 remaining**, including 280 format holds. See `reports/v155-review-batch28-coverage.json`.
- Rebuilt private stage content and both manifests match batch 27 byte-for-byte; these descriptions are not yet staged by the supported writers. The previously verified package remains `local/v155-f4-private-packed-batch27-20261127/`. **84/84 tests pass.** See `reports/v155-batch28-ui-staging.json`.

## Batch 29 — reviewed skill description staging

- Added an opt-in writer restricted to the `Description` field in three observed exact UI record schemas. All **936** observed records matched their respective schema. **347** reviewed fields are staged: **322** from batch 28 and **25** from batch 16. Earlier structured staging modes remain reproducible.
- TGame contains **39,424 simple + 270 mission + 95 rank + 347 skill = 40,136 replacements** in 194 files; Engine contains 122 in four files. All 405 valid originals round-tripped; all 198 packed files were decoded and hash-checked after sync, and 400 copied artifacts matched. Independent comparison found exactly 347 description changes and no other changes. **85/85 tests pass.** See `reports/v155-f4-batch29-skill-staging.json`.
- The original queue remains **5,483 accepted / 14,274 remaining**, including 280 format holds. Current uninstalled package: `local/v155-f4-private-packed-batch29-20261127/`. In-game testing remains outstanding.

## Batch 30 — UI mission text

- Reviewed **27** exact UI sources across **54** occurrences. The original queue has **5,510 accepted** and **14,247 remaining**, including 280 format holds. See `reports/v155-review-batch30-coverage.json`.
- Rebuilt private stage content and both manifests match batch 29 byte-for-byte; the new mission text is not yet in the structured allowlist. The verified package remains `local/v155-f4-private-packed-batch29-20261127/`. **85/85 tests pass.** See `reports/v155-batch30-ui-staging.json`.

## Batch 31 — additional reviewed mission fields

- Added batch 30 to the explicitly opted-in mission allowlist, retaining earlier structured modes. **36** mission fields across **18** reviewed sources are newly staged.
- TGame contains **39,424 simple + 306 mission + 95 rank + 347 skill = 40,172 replacements** in 194 files; Engine contains 122 in four files. All 405 valid originals round-tripped; all 198 packed files were decoded and hash-checked after sync, and 400 copied artifacts matched. Independent comparison found exactly 36 mission field changes and no other changes. **85/85 tests pass.** See `reports/v155-f4-batch31-mission-staging.json`.
- The original queue remains **5,510 accepted / 14,247 remaining**, including 280 format holds. Current uninstalled package: `local/v155-f4-private-packed-batch31-20261127/`. In-game testing remains outstanding.

## Batch 32 — gameplay descriptions

- Added **105** exact-source translations covering **210** occurrences. The original queue has **5,615 accepted** and **14,142 remaining**, including 280 format holds. See `reports/v155-review-batch32-coverage.json`.
- The private package contains **196 TGame files / 40,382 replacements** (including 306 mission, 95 rank and 347 skill fields) and **4 Engine files / 122 replacements**. All 405 valid originals round-tripped; all 200 packed files were decoded and hash-checked after sync, and 404 copied artifacts matched. Independent comparison found exactly 210 new simple replacements and no unrelated changes. **85/85 tests pass.** See `reports/v155-f4-batch32-staging.json`.
- Current uninstalled package: `local/v155-f4-private-packed-batch32-20261127/`. In-game testing remains outstanding.

## Batch 33 — UI labels and skill text

- Reviewed **66** exact-source translations covering **88** occurrences. Two are staged by the simple writer; 86 remain outside the current staging scope. The original queue has **5,681 accepted** and **14,076 remaining**, including 280 format holds. See `reports/v155-review-batch33-coverage.json`.
- The private package contains **196 TGame files / 40,384 replacements** (including 306 mission, 95 rank and 347 skill fields) and **4 Engine files / 122 replacements**. All 405 valid originals round-tripped; all 200 packed files were decoded and hash-checked after sync, and 404 copied artifacts matched. Independent comparison found exactly two new simple replacements and no unrelated changes. **85/85 tests pass.** See `reports/v155-f4-batch33-staging.json`.
- Current uninstalled package: `local/v155-f4-private-packed-batch33-20261127/`. In-game testing remains outstanding.

## Batch 34 — reviewed pet description staging

- Added an opt-in writer for the `Description` field of the observed pet record schema. All **413** source records matched, including their integer item-ID arrays; **34** reviewed fields were staged. Earlier structured modes remain reproducible.
- TGame contains **39,636 simple + 306 mission + 95 rank + 381 skill/pet = 40,418 replacements** in 196 files; Engine contains 122 in four files. All 405 valid originals round-tripped; all 200 packed files were decoded and hash-checked after sync, and 404 copied artifacts matched. Independent comparison found exactly 34 pet description changes and no other changes. **85/85 tests pass.** See `reports/v155-f4-batch34-pet-staging.json`.
- The original queue remains **5,681 accepted / 14,076 remaining**, including 280 format holds. Current uninstalled package: `local/v155-f4-private-packed-batch34-20261127/`. In-game testing remains outstanding.

## Batch 35 — gameplay descriptions

- Added **105** exact-source translations covering **210** occurrences. The original queue has **5,786 accepted** and **13,971 remaining**, including 280 format holds. See `reports/v155-review-batch35-coverage.json`.
- The private package contains **196 TGame files / 40,628 replacements** (including 306 mission, 95 rank and 381 skill/pet fields) and **4 Engine files / 122 replacements**. All 405 valid originals round-tripped; all 200 packed files were decoded and hash-checked after sync, and 404 copied artifacts matched. Independent comparison found exactly 210 new simple replacements and no unrelated changes. **85/85 tests pass.** See `reports/v155-f4-batch35-staging.json`.
- Current uninstalled package: `local/v155-f4-private-packed-batch35-20261127/`. In-game testing remains outstanding.

## Batch 36 — formatting holds

- Corrected **89** previously held exact-source translations across **118** occurrences, preserving their prior English in the review provenance. The original queue has **5,875 accepted** and **13,882 remaining**, including **191** format holds. Historical snapshot tests reconstruct the earlier wording, and the catalog command handles superseded numeric approvals safely. See `reports/v155-review-batch36-coverage.json`.
- The private package contains **196 TGame files / 40,746 replacements** (including 306 mission, 95 rank and 381 skill/pet fields) and **4 Engine files / 122 replacements**. All 405 valid originals round-tripped; all 200 packed files were decoded and hash-checked after sync, and 404 copied artifacts matched. Independent comparison found exactly 118 new simple replacements and no unrelated changes. **87/87 tests pass**, and a synthetic catalog CLI smoke check passed. See `reports/v155-f4-batch36-staging.json`.
- Current uninstalled package: `local/v155-f4-private-packed-batch36-20261127/`. In-game testing remains outstanding.

## Batch 37 — formatting holds

- Corrected **48** previously held exact-source translations across **50** occurrences, preserving their prior English in the review provenance. The original queue has **5,923 accepted** and **13,834 remaining**, including **143** format holds. Historical snapshot tests reconstruct the earlier wording, and the catalog command handles superseded numeric approvals safely. See `reports/v155-review-batch37-coverage.json`.
- The private package contains **196 TGame files / 40,796 replacements** (including 306 mission, 95 rank and 381 skill/pet fields) and **4 Engine files / 122 replacements**. All 405 valid originals round-tripped; all 200 packed files were decoded and hash-checked after sync, and 404 copied artifacts matched. Independent comparison found exactly 50 new simple replacements and no unrelated changes. **88/88 tests pass**, and a corrected-entry catalog CLI smoke check passed. See `reports/v155-f4-batch37-staging.json`.
- Current uninstalled package: `local/v155-f4-private-packed-batch37-20261127/`. In-game testing remains outstanding.

## Batch 38 — formatting holds

- Corrected **46** previously held exact-source translations across **48** occurrences, preserving prior English in provenance. The original queue has **5,969 accepted** and **13,788 remaining**, including **97** format holds. Historical snapshot tests reconstruct earlier wording. See `reports/v155-review-batch38-coverage.json`.
- The private package contains **196 TGame files / 40,844 replacements** (including 306 mission, 95 rank and 381 skill/pet fields) and **4 Engine files / 122 replacements**. All 405 valid originals round-tripped; all 200 packed files were decoded and hash-checked after sync, and 404 copied artifacts matched. Independent comparison found exactly 48 new simple replacements and no unrelated changes. **89/89 tests pass.** See `reports/v155-f4-batch38-staging.json`.
- Current uninstalled package: `local/v155-f4-private-packed-batch38-20261127/`. In-game testing remains outstanding.

## Batch 39 — gameplay text review (28 November 2026)

- Reviewed **12** exact-source gameplay strings across **136** occurrences. The original queue now has **5,981 accepted** and **13,776 remaining**, including 97 format holds. See `reports/v155-review-batch39-coverage.json`.
- This is a glossary-only checkpoint. Batch 39 has not been staged or packed; the latest verified uninstalled package remains `local/v155-f4-private-packed-batch38-20261127/`. In-game testing remains outstanding.

## Batches 40–41 — gameplay configuration review (28 November 2026)

- Batch 40 reviewed **36** exact sources across **361** occurrences; batch 41 reviewed **10** numeric variants across **15** occurrences. The original queue has **6,027 accepted / 13,730 remaining**, including 97 format holds. See `reports/v155-review-batch41-coverage.json`.
- Batch 39 staged identically to batch 38. Batch 40 staged 361 replacements across 18 files, with an independent line comparison finding no unrelated changes. Batch 41 added 15 replacements across five files, again with no unrelated line changes. The packer round-tripped all 382 original TGame F4 files and verified 197 TGame outputs; Engine was unchanged and its 23 originals and four outputs were verified separately. The copied private package matches the verified output and is at `local/v155-f4-private-packed-batch41-20261128/`; it has not been installed or gameplay tested.
- **89/89 tests pass.** Continue manual review, verify and preserve the latest private package, then obtain owner-led in-game acceptance; machine drafts are not reviewed translations.

## Batch 42 — player-visible localization (28 November 2026)

- Reviewed **18** exact localization strings. The original queue has **6,045 accepted / 13,712 remaining**, including 97 format holds. See `reports/v155-review-batch42-coverage.json`.
- Staging adds all 18 replacements across three files, with an independent comparison finding no other changes. The packer verified 197 TGame outputs and round-tripped all 382 originals; the four unchanged Engine outputs and their 23 originals were previously verified. The copied package matches the verified output at `local/v155-f4-private-packed-batch42-20261128/`. It has not been installed or gameplay tested. **89/89 tests pass.**

## Batch 43 — weapon awakening messages (28 November 2026)

- Reviewed **15** additional localization strings using existing weapon names. Corrected batch 42's name for Time-Gilded Memories to match the existing glossary, retaining the previous wording in provenance. The original queue has **6,060 accepted / 13,697 remaining**, including 97 format holds; see `reports/v155-review-batch43-coverage.json`.
- The stage adds 15 replacements and the one wording correction across two files, with no other line changes. All 382 original TGame F4 files round-tripped; 197 packed outputs were verified. The four unchanged Engine outputs and their 23 originals were previously verified. The copied package matches at `local/v155-f4-private-packed-batch43-20261128/`; it is not installed or gameplay tested. **89/89 tests pass.**

## Batch 44 — ranked and gameplay messages (28 November 2026)

- Reviewed **16** additional localization strings and corrected the batch 42 artifact ticket name to match the existing glossary; prior wording remains in provenance. The original queue has **6,076 accepted / 13,681 remaining**, including 97 format holds; see `reports/v155-review-batch44-coverage.json`.
- The stage adds 16 replacements and the one correction across five files, with no other line changes. All 382 original TGame F4 files round-tripped; 197 packed outputs were verified. The four unchanged Engine outputs and their 23 originals were previously verified. The copied package matches at `local/v155-f4-private-packed-batch44-20261128/`; it is not installed or gameplay tested. **89/89 tests pass.**

## Batch 45 — localization review (28 November 2026)

- Reviewed **5** additional localization strings and corrected the batch 44 Knife Fight name to match the existing glossary, preserving the prior wording in provenance. The original queue has **6,081 accepted / 13,676 remaining**, including 97 format holds; see `reports/v155-review-batch45-coverage.json`.
- The stage adds five replacements and the one correction across two files, with no other line changes. All 382 original TGame F4 files round-tripped; 197 packed outputs were verified. The four unchanged Engine outputs and their 23 originals were previously verified. The copied package matches at `local/v155-f4-private-packed-batch45-20261128/`; it is not installed or gameplay tested. **89/89 tests pass.**

## Batch 46 — repeated gameplay configuration descriptions (28 November 2026)

- Manually reviewed repeated descriptions and applied them to **85** exact value/source pairs across **92** occurrences, preserving numeric values. The original queue has **6,166 accepted / 13,591 remaining**, including 97 format holds; see `reports/v155-review-batch46-coverage.json`.
- The stage adds 92 replacements across 14 files, with no other line changes. All 382 original TGame F4 files round-tripped; 197 packed outputs were verified. The four unchanged Engine outputs and their 23 originals were previously verified. The copied package matches at `local/v155-f4-private-packed-batch46-20261128/`; it is not installed or gameplay tested. **89/89 tests pass.**

## Batch 47 — repeated gameplay configuration descriptions (28 November 2026)

- Manually reviewed repeated descriptions and applied them to **170** exact value/source pairs, preserving numeric values. The original queue has **6,336 accepted / 13,421 remaining**, including 97 format holds; see `reports/v155-review-batch47-coverage.json`.
- The stage adds 170 replacements across 26 files, with no other line changes. All 382 original TGame F4 files round-tripped; 198 packed outputs were verified. The four unchanged Engine outputs and their 23 originals were previously verified. The copied package matches at `local/v155-f4-private-packed-batch47-20261128/`; it is not installed or gameplay tested. **89/89 tests pass.**

## Batch 48 — repeated gameplay configuration descriptions (28 November 2026)

- Manually reviewed repeated descriptions and applied them to **150** exact value/source pairs, preserving numeric values. The original queue has **6,486 accepted / 13,271 remaining**, including 97 format holds; see `reports/v155-review-batch48-coverage.json`.
- The stage adds 150 replacements across 29 files, with no other line changes. All 382 original TGame F4 files round-tripped; 198 packed outputs were verified. The four unchanged Engine outputs and their 23 originals were previously verified. The copied package matches at `local/v155-f4-private-packed-batch48-20261128/`; it is not installed or gameplay tested. **89/89 tests pass.**

## Batch 49 — reviewed talent descriptions (28 November 2026)

- Reviewed **30** exact UI talent descriptions. The original queue has **6,516 accepted / 13,241 remaining**, including 97 format holds; see `reports/v155-review-batch49-coverage.json`.
- Added opt-in structured mode `reviewed_ui_fields_v7` for only `nTalentDescription` in the observed `TGMassacreTalentList` layout. All **180/180** original records matched the guarded schema; older stage modes remain unchanged. Synthetic tests cover schema rejection, text safety, opt-in staging and F4 packer reproduction.
- Independent stage comparison found exactly 30 description changes in one file and no other line changes. All 382 TGame originals round-tripped and 198 packed outputs were verified. The unchanged four Engine outputs and 23 originals were verified earlier. The copied package matches at `local/v155-f4-private-packed-batch49-20261128/`; it is not installed or gameplay tested. **90/90 tests pass.**

## Batch 50 — additional talent descriptions (28 November 2026)

- Reviewed **120** exact UI talent descriptions; ambiguous variants remain held. The original queue has **6,636 accepted / 13,121 remaining**, including 97 format holds; see `reports/v155-review-batch50-coverage.json`.
- Opt-in structured mode `reviewed_ui_fields_v8` adds the separately reviewed batch 50 allowlist, retaining v7's original mappings. Synthetic staging and F4 tests verify both modes independently.
- Independent stage comparison found exactly 120 description changes in one file and no other line changes. All 382 TGame originals round-tripped and 198 packed outputs were verified. The unchanged four Engine outputs and 23 originals were verified earlier. The copied package matches at `local/v155-f4-private-packed-batch50-20261128/`; it is not installed or gameplay tested. **90/90 tests pass.**

## Batch 51 — trap upgrade descriptions (28 November 2026)

- Reviewed **62** player-visible trap descriptions. The original queue has **6,698 accepted / 13,059 remaining**, including 97 format holds; see `reports/v155-review-batch51-coverage.json`.
- Added opt-in structured mode `reviewed_ui_fields_v9` for `ToolDescription` in two guarded trap-upgrade record layouts. All **74/74** observed records matched; tests cover malformed shapes, unsafe text, older mode behavior and F4 reproduction.
- Independent stage comparison found exactly 62 description changes in one file and no other line changes. All 382 TGame originals round-tripped and 198 packed outputs were verified. The unchanged four Engine outputs and 23 originals were verified earlier. The copied package matches at `local/v155-f4-private-packed-batch51-20261128/`; it is not installed or gameplay tested. **91/91 tests pass.**

## Batch 52 — additional trap descriptions and names (28 November 2026)

- Reviewed **16** additional trap descriptions and names. The original queue has **6,714 accepted / 13,043 remaining**, including 97 format holds; see `reports/v155-review-batch52-coverage.json`.
- Opt-in structured mode `reviewed_ui_fields_v10` uses separate approved name and description mappings, preserving earlier modes. Tests cover the separate name opt-in and synthetic F4 reproduction.
- Independent stage comparison found exactly 16 approved field changes in one file and no other line changes. All 382 TGame originals round-tripped and 198 packed outputs were verified. The unchanged four Engine outputs and 23 originals were verified earlier. The copied package matches at `local/v155-f4-private-packed-batch52-20261128/`; it is not installed or gameplay tested. **92/92 tests pass.**

## Batch 53 — mission upgrade objectives (28 November 2026)

- Reviewed **27** exact mission objectives across **54** occurrences, using established item names. Conflicting map names remain held. The original queue has **6,741 accepted / 13,016 remaining**, including 97 format holds; see `reports/v155-review-batch53-coverage.json`.
- Opt-in structured mode `reviewed_ui_fields_v11` adds this mission allowlist and preserves prior modes. Independent stage comparison found exactly 54 approved field changes in one file and no other line changes. All 382 TGame originals round-tripped and 198 packed outputs were verified. The unchanged four Engine outputs and 23 originals were verified earlier. The copied package matches at `local/v155-f4-private-packed-batch53-20261128/`; it is not installed or gameplay tested. **92/92 tests pass.**

## Batch 54 — season task descriptions (28 November 2026)

- Reviewed **14** exact season task descriptions. The original queue has **6,755 accepted / 13,002 remaining**, including 97 format holds; see `reports/v155-review-batch54-coverage.json`.
- Opt-in structured mode `reviewed_ui_fields_v12` adds only `TaskDescription` in the observed season task schema, with explicit preservation of `valueN` identifiers. All **110/110** observed records matched. Tests cover malformed shapes, missing identifiers, earlier modes and F4 reproduction.
- Independent stage comparison found exactly 14 approved field changes in one file and no other line changes. All 382 TGame originals round-tripped and 198 packed outputs were verified. The unchanged four Engine outputs and 23 originals were verified earlier. The copied package matches at `local/v155-f4-private-packed-batch54-20261128/`; it is not installed or gameplay tested. **93/93 tests pass.**

## Batch 55 — existing reviewed season descriptions (28 November 2026)

- Applied **10** existing reviewed glossary phrases to the remaining **96** season-task records. Together with batch 54, all **110/110** observed season task descriptions are staged. This does not change the original review queue counts.
- Opt-in structured mode `reviewed_ui_fields_v13` preserves the earlier mode. Independent comparison found exactly 96 approved field changes in one file and no other line changes. All 382 TGame originals round-tripped and 198 packed outputs were verified. The unchanged four Engine outputs and 23 originals were verified earlier. The copied package matches at `local/v155-f4-private-packed-batch55-20261128/`; it is not installed or gameplay tested. **93/93 tests pass.**

## Batch 56 — additional reviewed talent descriptions (28 November 2026)

- Reviewed **4** new exact descriptions and used **11** existing reviewed phrases for another **16** records. The original queue has **6,759 accepted / 12,998 remaining**, including 97 format holds; see `reports/v155-review-batch56-coverage.json`. Ten ambiguous talent records remain unstaged.
- Opt-in structured mode `reviewed_ui_fields_v14` preserves earlier modes. Independent comparison found exactly 20 approved field changes in one file and no other line changes. All 382 TGame originals round-tripped and 198 packed outputs were verified. The unchanged four Engine outputs and 23 originals were verified earlier. The copied package matches at `local/v155-f4-private-packed-batch56-20261128/`; it is not installed or gameplay tested. **93/93 tests pass.**

## Batch 57 — existing reviewed trap text (28 November 2026)

- Applied existing reviewed mappings to **59** trap names and **5** description occurrences. All **74/74** observed trap descriptions and **68/74** names are now staged; six names remain unreviewed. This does not change the original review queue counts.
- Opt-in structured mode `reviewed_ui_fields_v15` preserves earlier modes. Independent comparison found exactly 64 approved field changes in one file and no other line changes. All 382 TGame originals round-tripped and 198 packed outputs were verified. The unchanged four Engine outputs and 23 originals were verified earlier. The copied package matches at `local/v155-f4-private-packed-batch57-20261128/`; it is not installed or gameplay tested. **93/93 tests pass.**

## Batch 58 — existing reviewed mission text (28 November 2026)

- Applied **25** existing reviewed glossary phrases to **180** mission fields. This does not change the original review queue counts.
- Opt-in structured mode `reviewed_ui_fields_v16` preserves earlier modes. Independent comparison found exactly 180 approved field changes in one file and no other line changes. All 382 TGame originals round-tripped and 198 packed outputs were verified. The unchanged four Engine outputs and 23 originals were verified earlier. The copied package matches at `local/v155-f4-private-packed-batch58-20261128/`; it is not installed or gameplay tested. **93/93 tests pass.**

## Batch 59 — existing reviewed skill and pet descriptions (28 November 2026)

- Applied **41** existing reviewed glossary phrases to **943** skill and pet description fields. This does not change the original review queue counts.
- Opt-in structured mode `reviewed_ui_fields_v17` preserves earlier modes. Independent comparison found exactly 943 approved field changes in one file and no other line changes. All 382 TGame originals round-tripped and 198 packed outputs were verified. The unchanged four Engine outputs and 23 originals were verified earlier. The copied package matches at `local/v155-f4-private-packed-batch59-20261128/`; it is not installed or gameplay tested. **93/93 tests pass.**

## Batch 60 — additional skill and pet descriptions (28 November 2026)

- Reviewed **18** exact descriptions across **19** occurrences, using existing names where available. The original queue has **6,777 accepted / 12,980 remaining**, including 97 format holds; see `reports/v155-review-batch60-coverage.json`.
- Opt-in structured mode `reviewed_ui_fields_v18` preserves earlier modes. Independent comparison found exactly 19 approved field changes in one file and no other line changes. All 382 TGame originals round-tripped and 198 packed outputs were verified. The unchanged four Engine outputs and 23 originals were verified earlier. The copied package matches at `local/v155-f4-private-packed-batch60-20261128/`; it is not installed or gameplay tested. **93/93 tests pass.**

## Staging CLI shortcut (28 November 2026)

- Added opt-in `stage --reviewed-all` to select all current reviewed structured scopes without listing every flag; explicit older modes are unchanged. The actual CLI stage matched batch 60's staged tree and manifest byte-for-byte, and **93/93 tests pass**. No package or client file changed.

## Batch 61 — preserved v154 item-library mappings (28 November 2026)

- Added opt-in item staging for exactly `ItemChineseName` and `Description` in six guarded `ItemDatas` layouts. The previous v154 installer identified both as text fields. All **15,808/15,808** observed records match, including 491 with an empty `ThrowRage` value which is preserved; other unknown shapes and invalid field types fail closed. Mappings are restricted to exact matching preserved v154 and current glossary entries that pass format checks.
- Independent comparison found **15,325 name** and **14,620 description** changes in one file, and no other changes. All 382 TGame originals round-tripped and 199 packed outputs were verified. The unchanged four Engine outputs and 23 originals were verified earlier. The copied package matches at `local/v155-f4-private-packed-batch61-20261128/`; it is not installed or gameplay tested. **95/95 tests pass.** See `reports/v155-item-reviewed-batch61-staging.json`. The original review queue count is unchanged.

## Batch 62 — reviewed v155 item names (28 November 2026)

- Applied **89** previously reviewed v155 names to **149** additional item fields. Opt-in mode `reviewed_ui_fields_v20` retains the v19 mappings and is selected by `--reviewed-all`; the original review queue count is unchanged.
- Independent comparison found exactly 149 approved name changes in one file and no other changes. All 382 TGame originals round-tripped and 199 packed outputs were verified. The unchanged four Engine outputs and 23 originals were verified earlier. The copied package matches at `local/v155-f4-private-packed-batch62-20261128/`; it is not installed or gameplay tested. **95/95 tests pass.**

## Batch 63 — context-specific item names (28 November 2026)

- Added **8** exact names from the preserved v154 item glossary where the general glossary has a different meaning, such as Backpack versus Loadout. They are applied only to `ItemChineseName` and do not change general translations. Opt-in mode `reviewed_ui_fields_v21` pins and validates the original item glossary; the original review queue count is unchanged.
- Independent comparison found exactly 8 approved name changes in one file and no other changes. All 382 TGame originals round-tripped and 199 packed outputs were verified. The unchanged four Engine outputs and 23 originals were verified earlier. The copied package matches at `local/v155-f4-private-packed-batch63-20261128/`; it is not installed or gameplay tested. **95/95 tests pass.**

## Batch 64 — further existing reviewed item text (28 November 2026)

- Applied **14** existing reviewed names and **85** existing reviewed descriptions to **19** name and **118** description fields. Context-sensitive `背包` was held rather than applying the general UI meaning. The original review queue count is unchanged.
- Opt-in structured mode `reviewed_ui_fields_v22` preserves earlier modes. Independent comparison found exactly 137 approved field changes in one file and no other changes. All 382 TGame originals round-tripped and 199 packed outputs were verified. The unchanged four Engine outputs and 23 originals were verified earlier. The copied package matches at `local/v155-f4-private-packed-batch64-20261128/`; it is not installed or gameplay tested. **95/95 tests pass.**

## Batch 65 — v155 item descriptions (28 November 2026)

- Reviewed **17** exact item descriptions across **68** original queue occurrences. The original queue has **6,794 accepted / 12,963 remaining**, including 97 format holds; see `reports/v155-review-batch65-coverage.json`.
- Opt-in structured mode `reviewed_ui_fields_v23` stages **51** item-description fields from these mappings. Independent comparison found no other changes. All 382 TGame originals round-tripped and 199 packed outputs were verified. The unchanged four Engine outputs and 23 originals were verified earlier. The copied package matches at `local/v155-f4-private-packed-batch65-20261128/`; it is not installed or gameplay tested. **95/95 tests pass.**

## Batch 66 — v155 item descriptions (28 November 2026)

- Reviewed **14** exact item descriptions across **56** original queue occurrences. The original queue has **6,808 accepted / 12,949 remaining**, including 97 format holds; see `reports/v155-review-batch66-coverage.json`.
- Opt-in structured mode `reviewed_ui_fields_v24` stages **42** item-description fields from these mappings. Independent comparison found no other changes. All 382 TGame originals round-tripped and 199 packed outputs were verified. The unchanged four Engine outputs and 23 originals were verified earlier. The copied package matches at `local/v155-f4-private-packed-batch66-20261128/`; it is not installed or gameplay tested. **95/95 tests pass.**

## Batch 67 — v155 item names (28 November 2026)

- Reviewed **41** exact item names across **60** original queue occurrences. The original queue has **6,849 accepted / 12,908 remaining**, including 97 format holds; see `reports/v155-review-batch67-coverage.json`.
- Opt-in structured mode `reviewed_ui_fields_v25` stages **54** item-name fields from these mappings. Independent comparison found no other changes. All 382 TGame originals round-tripped and 199 packed outputs were verified. The unchanged four Engine outputs and 23 originals were verified earlier. The copied package matches at `local/v155-f4-private-packed-batch67-20261128/`; it is not installed or gameplay tested. **95/95 tests pass.**

## Batch 68 — v155 item names (28 November 2026)

- Reviewed **20** exact item names across **32** original queue occurrences. The original queue has **6,869 accepted / 12,888 remaining**, including 97 format holds; see `reports/v155-review-batch68-coverage.json`.
- Opt-in structured mode `reviewed_ui_fields_v26` stages **25** item-name fields from these mappings. Independent comparison found no other changes. All 382 TGame originals round-tripped and 199 packed outputs were verified. The unchanged four Engine outputs and 23 originals were verified earlier. The copied package matches at `local/v155-f4-private-packed-batch68-20261128/`; it is not installed or gameplay tested. **95/95 tests pass.**

## Batch 69 — v155 item descriptions (28 November 2026)

- Reviewed **13** exact item descriptions across **31** original queue occurrences. The original queue has **6,882 accepted / 12,875 remaining**, including 97 format holds; see `reports/v155-review-batch69-coverage.json`.
- Opt-in structured mode `reviewed_ui_fields_v27` stages **28** item-description fields from these mappings. Independent comparison found no other changes. All 382 TGame originals round-tripped and 199 packed outputs were verified. The unchanged four Engine outputs and 23 originals were verified earlier. The copied package matches at `local/v155-f4-private-packed-batch69-20261128/`; it is not installed or gameplay tested. **95/95 tests pass.**

## Batch 70 — v155 item descriptions (28 November 2026)

- Reviewed **15** exact item descriptions across **30** original queue occurrences. The original queue has **6,897 accepted / 12,860 remaining**, including 97 format holds; see `reports/v155-review-batch70-coverage.json`.
- Opt-in structured mode `reviewed_ui_fields_v28` stages **30** item-description fields from these mappings. Independent comparison found no other changes. All 382 TGame originals round-tripped and 199 packed outputs were verified. The unchanged four Engine outputs and 23 originals were verified earlier. The copied package matches at `local/v155-f4-private-packed-batch70-20261128/`; it is not installed or gameplay tested. **95/95 tests pass.**

## Batch 71 — v155 localization review (28 November 2026)

- Reviewed **3** rank reward messages. The original queue has **6,900 accepted / 12,857 remaining**, including 97 format holds; see `reports/v155-review-batch71-coverage.json`. Their containing compound localization values remain outside the currently approved structured writers, so these entries do not yet change the private package.
- A fresh TGame staging comparison found no file changes against batch 70. All 382 TGame originals round-tripped and 199 packed outputs were verified. **95/95 tests pass.** Embedded-quote and markup candidates remain on hold under the existing syntax checks.

## Batch 72 — rank reward localization fields (28 November 2026)

- Added a fail-closed writer for the observed `GiftContentArray=(LevelLimit=...,GiftContent="...")` record, staging the three reviewed batch 71 messages while preserving levels and comments. Opt-in mode `reviewed_ui_fields_v29` keeps prior modes available. The original review queue remains **6,900 accepted / 12,857 remaining**, including 97 format holds.
- Independent comparison found exactly **3** changes in `Localization/CHT/TGameGfxUI.cht` and no other changes. All 382 TGame originals round-tripped and 199 packed outputs were verified. The unchanged four Engine outputs and 23 originals were verified earlier. The copied package matches at `local/v155-f4-private-packed-batch72-20261128/`; it is not installed or gameplay tested. **97/97 tests pass.**

## Batch 73 — v155 item descriptions (28 November 2026)

- Reviewed **9** exact item descriptions across **18** original queue occurrences. The original queue has **6,909 accepted / 12,848 remaining**, including 97 format holds; see `reports/v155-review-batch73-coverage.json`.
- Opt-in structured mode `reviewed_ui_fields_v30` stages **18** item-description fields from these mappings. Independent comparison found no other changes. All 382 TGame originals round-tripped and 199 packed outputs were verified. The unchanged four Engine outputs and 23 originals were verified earlier. The copied package matches at `local/v155-f4-private-packed-batch73-20261128/`; it is not installed or gameplay tested. **97/97 tests pass.**

## Batch 74 — v155 item descriptions (28 November 2026)

- Reviewed **11** exact item descriptions across **22** original queue occurrences. The original queue has **6,920 accepted / 12,837 remaining**, including 97 format holds; see `reports/v155-review-batch74-coverage.json`.
- Opt-in structured mode `reviewed_ui_fields_v31` stages **21** item-description fields from these mappings. Independent comparison found no other changes. All 382 TGame originals round-tripped and 199 packed outputs were verified. The unchanged four Engine outputs and 23 originals were verified earlier. The copied package matches at `local/v155-f4-private-packed-batch74-20261128/`; it is not installed or gameplay tested. **97/97 tests pass.**

## Batch 75 — high-frequency gameplay terms (28 November 2026)

- Reviewed **11** exact terms across **447** original queue occurrences. The original queue has **6,931 accepted / 12,826 remaining**, including 97 format holds; see `reports/v155-review-batch75-coverage.json`. These occurrences do not match currently approved staged fields; for example, trading-center `TC_ItemType` may have a behavioral role and is not modified without proof.
- A fresh TGame staging comparison found no file changes against batch 74. All 382 TGame originals round-tripped and 199 packed outputs were verified. **97/97 tests pass.**

## Batch 76 — elemental shield help (28 November 2026)

- Reviewed **10** elemental shield help strings across **162** original queue occurrences. The original queue has **6,941 accepted / 12,816 remaining**, including 97 format holds; see `reports/v155-review-batch76-coverage.json`. Two additional shield help strings were already reviewed.
- Added a fail-closed writer for the one observed `RougeMapElementa` schema, translating only four help-text fields and leaving game data intact. Opt-in mode `reviewed_ui_fields_v32` stages **324** reviewed fields across **81** records. Independent comparison found no other changes. All 382 TGame originals round-tripped and 200 packed outputs were verified. The unchanged four Engine outputs and 23 originals were verified earlier. The copied package matches at `local/v155-f4-private-packed-batch76-20261128/`; it is not installed or gameplay tested. **98/98 tests pass.**

## Batch 77 — v155 item descriptions (28 November 2026)

- Reviewed **25** exact item descriptions across **25** original queue occurrences. The original queue has **6,966 accepted / 12,791 remaining**, including 97 format holds; see `reports/v155-review-batch77-coverage.json`.
- Opt-in structured mode `reviewed_ui_fields_v33` stages **25** item-description fields from these mappings. Independent comparison found no other changes. All 382 TGame originals round-tripped and 200 packed outputs were verified. The unchanged four Engine outputs and 23 originals were verified earlier. The copied package matches at `local/v155-f4-private-packed-batch77-20261128/`; it is not installed or gameplay tested. **98/98 tests pass.**

## Batch 78 — v155 item descriptions (28 November 2026)

- Reviewed **12** exact item descriptions across **17** original queue occurrences. The original queue has **6,978 accepted / 12,779 remaining**, including 97 format holds; see `reports/v155-review-batch78-coverage.json`.
- Opt-in structured mode `reviewed_ui_fields_v34` stages **16** item-description fields from these mappings. Independent comparison found no other changes. All 382 TGame originals round-tripped and 200 packed outputs were verified. The unchanged four Engine outputs and 23 originals were verified earlier. The copied package matches at `local/v155-f4-private-packed-batch78-20261128/`; it is not installed or gameplay tested. **98/98 tests pass.**

## Batch 79 — v155 item ability descriptions (28 November 2026)

- Reviewed **5** exact item descriptions across **10** original queue occurrences. The original queue has **6,983 accepted / 12,774 remaining**, including 97 format holds; see `reports/v155-review-batch79-coverage.json`.
- Opt-in structured mode `reviewed_ui_fields_v35` stages **10** item-description fields from these mappings. Independent comparison found no other changes. All 382 TGame originals round-tripped and 200 packed outputs were verified. The unchanged four Engine outputs and 23 originals were verified earlier. The copied package matches at `local/v155-f4-private-packed-batch79-20261128/`; it is not installed or gameplay tested. **98/98 tests pass.**

## Batch 80 — v155 companion and transformation descriptions (28 November 2026)

- Reviewed **5** exact item descriptions across **10** original queue occurrences. The original queue has **6,988 accepted / 12,769 remaining**, including 97 format holds; see `reports/v155-review-batch80-coverage.json`.
- Opt-in structured mode `reviewed_ui_fields_v36` stages **10** item-description fields from these mappings. Independent comparison found no other changes. All 382 TGame originals round-tripped and 200 packed outputs were verified. The unchanged four Engine outputs and 23 originals were verified earlier. The copied package matches at `local/v155-f4-private-packed-batch80-20261128/`; it is not installed or gameplay tested. **98/98 tests pass.**

## Batch 81 — v155 companion transformation description (28 November 2026)

- Reviewed **1** exact companion transformation description across **2** original queue occurrences. The original queue has **6,989 accepted / 12,768 remaining**, including 97 format holds; see `reports/v155-review-batch81-coverage.json`.
- Opt-in structured mode `reviewed_ui_fields_v37` stages **2** item-description fields from this mapping. Independent comparison found no other changes. All 382 TGame originals round-tripped and 200 packed outputs were verified. The unchanged four Engine outputs and 23 originals were verified earlier. The copied package matches at `local/v155-f4-private-packed-batch81-20261128/`; it is not installed or gameplay tested. **98/98 tests pass.**

## Batch 82 — main-city card display fields (28 November 2026)

- Reviewed **21** exact card terms across **65** original queue occurrences. The original queue has **7,010 accepted / 12,747 remaining**, including 97 format holds; see `reports/v155-review-batch82-coverage.json`. Existing reviewed card names and categories were reused where valid.
- Added a fail-closed writer for the observed `CommonCardInfoArray` schema. Opt-in mode `reviewed_ui_fields_v38` stages **158** reviewed names and descriptions across **68** records without changing card data. Independent comparison found no other changes. All 382 TGame originals round-tripped and 201 packed outputs were verified. The unchanged four Engine outputs and 23 originals were verified earlier. The copied package matches at `local/v155-f4-private-packed-batch82-20261128/`; it is not installed or gameplay tested. **99/99 tests pass.**

## Batch 83 — season-store descriptions (28 November 2026)

- Reviewed **9** exact descriptions across **63** original queue occurrences. The original queue has **7,019 accepted / 12,738 remaining**, including 97 format holds; see `reports/v155-review-batch83-coverage.json`. Existing reviewed descriptions were also reused where valid.
- Added a fail-closed writer for both observed `LiZhanStoreConfig` record shapes. Opt-in mode `reviewed_ui_fields_v39` stages **191** reviewed descriptions on **191** records without changing other fields. Independent comparison found no other changes. All 382 TGame originals round-tripped and 202 packed outputs were verified. The unchanged four Engine outputs and 23 originals were verified earlier. The copied package matches at `local/v155-f4-private-packed-batch83-20261128/`; it is not installed or gameplay tested. **100/100 tests pass.**

## Batch 84 — commodity descriptions (28 November 2026)

- Added a fail-closed writer for the observed 50-field `RawCommodityDatas` schema, matching all 2,202 source records and changing only `sItemDescription`. The approved list contains **1,411** exact translations already approved for item descriptions, with glossary and format validation. The original review queue remains **7,019 accepted / 12,738 remaining**, including 97 format holds.
- Opt-in mode `reviewed_ui_fields_v40` stages **1,675** reviewed descriptions across **1,675** records. Independent comparison found no other changes. All 382 TGame originals round-tripped and 203 packed outputs were verified. The unchanged four Engine outputs and 23 originals were verified earlier. The copied package matches at `local/v155-f4-private-packed-batch84-20261128/`; it is not installed or gameplay tested. **101/101 tests pass.**

## Batch 85 — item mode and bonus labels (28 November 2026)

- Added a fail-closed writer using the previously validated item schemas, limited to **7** reviewed exact mode and experience-bonus labels in `RecModeDescr` and `AdditionDescr`. The original review queue remains **7,019 accepted / 12,738 remaining**, including 97 format holds.
- Opt-in mode `reviewed_ui_fields_v41` stages **2,915** reviewed labels across **2,373** item records. Independent comparison found no other changes. All 382 TGame originals round-tripped and 203 packed outputs were verified. The unchanged four Engine outputs and 23 originals were verified earlier. The copied package matches at `local/v155-f4-private-packed-batch85-20261128/`; it is not installed or gameplay tested. **102/102 tests pass.**

## Batch 86 — commodity names (28 November 2026)

- Extended the validated commodity writer to translate `sItemName`, using **1,519** exact names already approved for item records and matching the active glossary. The original review queue remains **7,019 accepted / 12,738 remaining**, including 97 format holds.
- Opt-in mode `reviewed_ui_fields_v42` stages **1,765** reviewed names across **1,765** records. Independent comparison found no other changes. All 382 TGame originals round-tripped and 203 packed outputs were verified. The unchanged four Engine outputs and 23 originals were verified earlier. The copied package matches at `local/v155-f4-private-packed-batch86-20261128/`; it is not installed or gameplay tested. **102/102 tests pass.**

## Batch 87 — ranked missions and core stat labels (28 November 2026)

- Added schema-checked writers for ranked mission descriptions and three-attribute companion-core records, using **12** previously reviewed exact translations. The original review queue remains **7,019 accepted / 12,738 remaining**, including 97 format holds.
- Opt-in mode `reviewed_ui_fields_v43` stages **147** mission descriptions and **270** stat labels. Independent comparison found no other changes. All 382 TGame originals round-tripped and 204 packed outputs were verified. The unchanged four Engine outputs and 23 originals were verified earlier. The copied package matches at `local/v155-f4-private-packed-batch87-20261128/`; it is not installed or gameplay tested. **104/104 tests pass.**

## Batch 88 — pet skill descriptions (28 November 2026)

- Added a fail-closed writer for both observed pet-awakening skill schemas, using **67** previously reviewed exact descriptions. The original review queue remains **7,019 accepted / 12,738 remaining**, including 97 format holds.
- Opt-in mode `reviewed_ui_fields_v44` stages **159** pet skill descriptions. Independent comparison found no other changes. All 382 TGame originals round-tripped and 204 packed outputs were verified. The unchanged four Engine outputs and 23 originals were verified earlier. The copied package matches at `local/v155-f4-private-packed-batch88-20261128/`; it is not installed or gameplay tested. **105/105 tests pass.**

## Batch 89 — structured mode maintenance (28 November 2026)

- Replaced repeated enumerations of historical structured modes with a bounded, centrally versioned range check. Unknown and malformed modes still fail closed, including leading-zero and future versions. Existing mode selection and flags are unchanged.
- **107/107 tests pass**, including exhaustive checks of all released range boundaries and invalid modes. Independently repacked modes v43 and v44 from the original source; all **382** originals round-tripped in each run, and both packed TGame trees and manifests match their prior batch 87 and 88 outputs byte-for-byte. No package or review-queue content changed.

## Batch 90 — favor reward descriptions (28 November 2026)

- Added a fail-closed writer for the observed nested favor reward schema, using **5** previously reviewed exact descriptions. Three descriptions with inconsistent established proper names remain held. The original review queue remains **7,019 accepted / 12,738 remaining**, including 97 format holds.
- Opt-in mode `reviewed_ui_fields_v45` stages **144** favor reward descriptions. Independent comparison found no other changes. All 382 TGame originals round-tripped and 205 packed outputs were verified. The unchanged four Engine outputs and 23 originals were verified earlier. The copied package matches at `local/v155-f4-private-packed-batch90-20261128/`; it is not installed or gameplay tested. **108/108 tests pass.**

## Batch 91 — hero and device skill descriptions (28 November 2026)

- Added a fail-closed writer for two observed hero and device skill schemas, using **49** previously reviewed exact descriptions. The original review queue remains **7,019 accepted / 12,738 remaining**, including 97 format holds.
- Opt-in mode `reviewed_ui_fields_v46` stages **67** skill descriptions. Independent comparison found no other changes. All 382 TGame originals round-tripped and 205 packed outputs were verified. The unchanged four Engine outputs and 23 originals were verified earlier. The copied package matches at `local/v155-f4-private-packed-batch91-20261128/`; it is not installed or gameplay tested. **109/109 tests pass.**

## Batch 92 — documentation organization (28 November 2026)

- Moved the README's batch 4–14 historical narrative verbatim to `docs/v155-review-history.md` and linked it from the README. Operational instructions and the current progress record remain in place. No translation or package changed.

## Batch 93 — current README status (28 November 2026)

- Preserved the historical 27 November status and batch 15–38 notes verbatim in `docs/v155-review-history.md`. Replaced their former README tail with the current review count, verification limits and links to the authoritative progress record. No translation or package changed.

## Batch 94 — battle-pass commodity descriptions (28 November 2026)

- Added **11** previously reviewed battle-pass, voucher and reward descriptions to the validated commodity writer. The original review queue remains **7,019 accepted / 12,738 remaining**, including 97 format holds.
- Opt-in mode `reviewed_ui_fields_v47` stages **117** additional commodity descriptions. Independent comparison found no other changes. All 382 TGame originals round-tripped and 205 packed outputs were verified. The unchanged four Engine outputs and 23 originals were verified earlier. The copied package matches at `local/v155-f4-private-packed-batch94-20261128/`; it is not installed or gameplay tested. **109/109 tests pass.**

## Batch 95 — binary UI header inventory (28 November 2026)

- Added a read-only, metadata-only UI prefix audit. All **428** inventoried binary UI files were present and matched recorded sizes; all had four-byte prefix `ffa8273e`. This is not a hash verification, format identification, text extraction or evidence of editability. See `reports/v155-binary-ui-header-inventory.json`.
- The audit rejects paths outside the source tree and never writes into it. **111/111 tests pass.** No binary UI resource or private package was modified.

## Batch 96 — guard skill descriptions (28 November 2026)

- Added a fail-closed writer for the observed guard-skill schema, using **16** previously reviewed exact descriptions. The original review queue remains **7,019 accepted / 12,738 remaining**, including 97 format holds.
- Opt-in mode `reviewed_ui_fields_v48` stages **56** descriptions across **28** guard records. Independent comparison found no other changes. All 382 TGame originals round-tripped and 205 packed outputs were verified. The unchanged four Engine outputs and 23 originals were verified earlier. The copied package matches at `local/v155-f4-private-packed-batch96-20261128/`; it is not installed or gameplay tested. **112/112 tests pass.**

## Batch 97 — additional core stat labels (28 November 2026)

- Reviewed **5** exact core stat labels across **135** original queue occurrences, preserving `$num$` placeholders. The original queue has **7,024 accepted / 12,733 remaining**, including 97 format holds; see `reports/v155-review-batch97-coverage.json`.
- Opt-in mode `reviewed_ui_fields_v49` stages **135** core stat labels. Independent comparison found no other changes. All 382 TGame originals round-tripped and 205 packed outputs were verified. The unchanged four Engine outputs and 23 originals were verified earlier. The copied package matches at `local/v155-f4-private-packed-batch97-20261128/`; it is not installed or gameplay tested. **112/112 tests pass.**

## Batch 98 — season-store descriptions (28 November 2026)

- Reviewed **25** exact descriptions across **35** original queue occurrences. The original queue has **7,049 accepted / 12,708 remaining**, including 97 format holds; see `reports/v155-review-batch98-coverage.json`.
- Opt-in mode `reviewed_ui_fields_v50` stages **25** additional season-store descriptions. Independent comparison found no other changes. All 382 TGame originals round-tripped and 205 packed outputs were verified. The unchanged four Engine outputs and 23 originals were verified earlier. The copied package matches at `local/v155-f4-private-packed-batch98-20261128/`; it is not installed or gameplay tested. **112/112 tests pass.**

## Batch 99 — season weapon skill descriptions (28 November 2026)

- Reviewed **18** exact descriptions across **18** original queue occurrences. Cuicui Qilin is transliterated consistently across this group. The original queue has **7,067 accepted / 12,690 remaining**, including 97 format holds; see `reports/v155-review-batch99-coverage.json`.
- Opt-in mode `reviewed_ui_fields_v51` stages **18** additional season-store descriptions. Independent comparison found no other changes. All 382 TGame originals round-tripped and 205 packed outputs were verified. The unchanged four Engine outputs and 23 originals were verified earlier. The copied package matches at `local/v155-f4-private-packed-batch99-20261128/`; it is not installed or gameplay tested. **112/112 tests pass.**

## Batch 100 — season weapon and appearance descriptions (28 November 2026)

- Reviewed **20** exact descriptions across **30** original queue occurrences. The original queue has **7,087 accepted / 12,670 remaining**, including 97 format holds; see `reports/v155-review-batch100-coverage.json`.
- Opt-in mode `reviewed_ui_fields_v52` stages **20** additional season-store descriptions. Independent comparison found no other changes. All 382 TGame originals round-tripped and 205 packed outputs were verified. The unchanged four Engine outputs and 23 originals were verified earlier. The copied package matches at `local/v155-f4-private-packed-batch100-20261128/`; it is not installed or gameplay tested. **112/112 tests pass.**

## Batch 101 — season weapon skill descriptions (28 November 2026)

- Reviewed **15** exact descriptions across **55** original queue occurrences. The original queue has **7,102 accepted / 12,655 remaining**, including 97 format holds; see `reports/v155-review-batch101-coverage.json`.
- Opt-in mode `reviewed_ui_fields_v53` stages **15** additional season-store descriptions. All **269** records matching the validated `LiZhanStoreConfig` schemas now have no Han characters in their staged descriptions; this does not establish translation completeness elsewhere or in-game quality. Independent comparison found no other changes. All 382 TGame originals round-tripped and 205 packed outputs were verified. The unchanged four Engine outputs and 23 originals were verified earlier. The copied package matches at `local/v155-f4-private-packed-batch101-20261128/`; it is not installed or gameplay tested. **112/112 tests pass.**

## Batch 102 — item names and escaped descriptions (28 November 2026)

- Reviewed **10** exact names and descriptions across **35** original queue occurrences, preserving escaped quotes and special characters. The original queue has **7,112 accepted / 12,645 remaining**, including 97 format holds; see `reports/v155-review-batch102-coverage.json`.
- Opt-in mode `reviewed_ui_fields_v54` adds these item mappings; three exact names also appear in simple localization values. Independent comparison found **29** changed lines across four files, all matching the reviewed mappings and no other changes. All 382 TGame originals round-tripped and 205 packed outputs were verified. The unchanged four Engine outputs and 23 originals were verified earlier. The copied package matches at `local/v155-f4-private-packed-batch102-20261128/`; it is not installed or gameplay tested. **112/112 tests pass.**

## Batch 103 — contextual item descriptions (28 November 2026)

- Added **35** context-specific description rewrites whose previous general glossary targets either failed strict number ordering or used an unsuitable context. Each override records the expected prior glossary value and is rejected if it changes; new targets pass strict token and number checks. The original review queue remains **7,112 accepted / 12,645 remaining**, including 97 format holds.
- Opt-in mode `reviewed_ui_fields_v55` stages **43** additional item descriptions. All **15,808** records matching the validated item schemas now have no Han characters in their staged `Description` fields; this is not a claim about other fields or in-game quality. Independent comparison found no other changes. All 382 TGame originals round-tripped and 205 packed outputs were verified. The unchanged four Engine outputs and 23 originals were verified earlier. The copied package matches at `local/v155-f4-private-packed-batch103-20261128/`; it is not installed or gameplay tested. **112/112 tests pass.**

## Batch 104 — remaining item display names (28 November 2026)

- Reviewed **15** exact item names across **39** original queue occurrences. The original queue has **7,127 accepted / 12,630 remaining**, including 97 format holds; see `reports/v155-review-batch104-coverage.json`.
- Opt-in mode `reviewed_ui_fields_v56` stages the remaining names in the validated item schemas. All **15,808** matching item records now have no Han characters in their staged `ItemChineseName` or `Description` fields; this does not establish semantic quality, other field coverage or in-game appearance. Independent comparison found **30** changed lines across three files, all matching reviewed names and no other changes. All 382 TGame originals round-tripped and 205 packed outputs were verified. The unchanged four Engine outputs and 23 originals were verified earlier. The copied package matches at `local/v155-f4-private-packed-batch104-20261128/`; it is not installed or gameplay tested. **112/112 tests pass.**

## Batch 105 — additional commodity names (28 November 2026)

- Reviewed and reused **57** existing exact commodity-name translations, including badge labels and battle-pass bundles. The original review queue remains **7,127 accepted / 12,630 remaining**, including 97 format holds.
- Opt-in mode `reviewed_ui_fields_v57` stages **116** additional names. Independent comparison found no other changes. All 382 TGame originals round-tripped and 205 packed outputs were verified. The unchanged four Engine outputs and 23 originals were verified earlier. The copied package matches at `local/v155-f4-private-packed-batch105-20261128/`; it is not installed or gameplay tested. **112/112 tests pass.**

## Batch 106 — additional commodity descriptions (28 November 2026)

- Reviewed and reused **48** existing exact commodity-description translations, including clan emblem labels and weapon descriptions. The original review queue remains **7,127 accepted / 12,630 remaining**, including 97 format holds.
- Opt-in mode `reviewed_ui_fields_v58` stages **55** additional descriptions. Independent comparison found no other changes. All 382 TGame originals round-tripped and 205 packed outputs were verified. The unchanged four Engine outputs and 23 originals were verified earlier. The copied package matches at `local/v155-f4-private-packed-batch106-20261128/`; it is not installed or gameplay tested. **112/112 tests pass.**

## Batch 107 — additional commodity names (28 November 2026)

- Reviewed and reused **78** existing exact commodity-name translations. The original review queue remains **7,127 accepted / 12,630 remaining**, including 97 format holds.
- Opt-in mode `reviewed_ui_fields_v59` stages **80** additional names. Independent comparison found no other changes. All 382 TGame originals round-tripped and 205 packed outputs were verified. The unchanged four Engine outputs and 23 originals were verified earlier. The copied package matches at `local/v155-f4-private-packed-batch107-20261128/`; it is not installed or gameplay tested. **112/112 tests pass.**

## Batch 108 — additional commodity names (28 November 2026)

- Reviewed and reused **103** existing exact commodity-name translations, holding seven terms with unclear or conflicting context. The original review queue remains **7,127 accepted / 12,630 remaining**, including 97 format holds.
- Opt-in mode `reviewed_ui_fields_v60` stages **103** additional names. Independent comparison found no other changes. All 382 TGame originals round-tripped and 205 packed outputs were verified. The unchanged four Engine outputs and 23 originals were verified earlier. The copied package matches at `local/v155-f4-private-packed-batch108-20261128/`; it is not installed or gameplay tested. **112/112 tests pass.**

## Batch 109 — contextual commodity names (28 November 2026)

- Resolved **7** commodity names with context-specific wording; each override records and checks its prior glossary value. The original review queue remains **7,127 accepted / 12,630 remaining**, including 97 format holds.
- Opt-in mode `reviewed_ui_fields_v61` stages the **7** remaining names. All **2,202** records matching the validated commodity schema now have no Han characters in their staged `sItemName` fields; this does not establish description coverage or in-game quality. Independent comparison found no other changes. All 382 TGame originals round-tripped and 205 packed outputs were verified. The unchanged four Engine outputs and 23 originals were verified earlier. The copied package matches at `local/v155-f4-private-packed-batch109-20261128/`; it is not installed or gameplay tested. **112/112 tests pass.**

## Batch 110 — reviewed commodity descriptions (28 November 2026)

- Reviewed and reused **46** existing exact commodity-description translations. Nine others were held for wording or context. The original review queue remains **7,127 accepted / 12,630 remaining**, including 97 format holds.
- Opt-in mode `reviewed_ui_fields_v62` stages **46** additional descriptions. Independent comparison found no other changes. All 382 TGame originals round-tripped and 205 packed outputs were verified. The unchanged four Engine outputs and 23 originals were verified earlier. The copied package matches at `local/v155-f4-private-packed-batch110-20261128/`; it is not installed or gameplay tested. **112/112 tests pass.**

## Batch 111 — reviewed commodity descriptions (28 November 2026)

- Reviewed and reused **42** existing exact commodity-description translations; **18** candidates were held for context or wording. The original review queue remains **7,127 accepted / 12,630 remaining**, including 97 format holds.
- Opt-in mode `reviewed_ui_fields_v63` stages **42** additional descriptions. Independent comparison found no other changes. All 382 TGame originals round-tripped and 205 packed outputs were verified. The unchanged four Engine outputs and 23 originals were verified earlier. The copied package matches at `local/v155-f4-private-packed-batch111-20261128/`; it is not installed or gameplay tested. **112/112 tests pass.**

## Batch 112 — reviewed commodity descriptions (28 November 2026)

- Reviewed and reused **38** existing exact commodity-description translations; **12** candidates were held for context or omitted details. The original review queue remains **7,127 accepted / 12,630 remaining**, including 97 format holds.
- Opt-in mode `reviewed_ui_fields_v64` stages **38** additional descriptions. Independent comparison found no other changes. All 382 TGame originals round-tripped and 205 packed outputs were verified. The unchanged four Engine outputs and 23 originals were verified earlier. The copied package matches at `local/v155-f4-private-packed-batch112-20261128/`; it is not installed or gameplay tested. **112/112 tests pass.**

## Batch 113 — reviewed commodity descriptions (29 November 2026)

- Reviewed and reused **37** existing exact commodity-description translations; **13** candidates were held for context or omitted details. The original review queue remains **7,127 accepted / 12,630 remaining**, including 97 format holds.
- Opt-in mode `reviewed_ui_fields_v65` stages **37** additional descriptions. Independent comparison found no other changes. All 382 TGame originals round-tripped and 205 packed outputs were verified. The unchanged four Engine outputs and 23 originals were verified earlier. The copied package matches at `local/v155-f4-private-packed-batch113-20261129/`; it is not installed or gameplay tested. **112/112 tests pass.**

## Batch 114 — reviewed commodity descriptions (29 November 2026)

- Reviewed and reused **36** existing exact commodity-description translations; **14** candidates were held for context or omitted details. The original review queue remains **7,127 accepted / 12,630 remaining**, including 97 format holds.
- Opt-in mode `reviewed_ui_fields_v66` stages **36** additional descriptions. Independent comparison found no other changes. All 382 TGame originals round-tripped and 205 packed outputs were verified. The unchanged four Engine outputs and 23 originals were verified earlier. The copied package matches at `local/v155-f4-private-packed-batch114-20261129/`; it is not installed or gameplay tested. **112/112 tests pass.**

## Batch 115 — reviewed commodity descriptions (29 November 2026)

- Reviewed and reused **37** existing exact commodity-description translations; **13** candidates were held for context or omitted details. The original review queue remains **7,127 accepted / 12,630 remaining**, including 97 format holds.
- Opt-in mode `reviewed_ui_fields_v67` stages **37** additional descriptions. Independent comparison found no other changes. All 382 TGame originals round-tripped and 205 packed outputs were verified. The unchanged four Engine outputs and 23 originals were verified earlier. The copied package matches at `local/v155-f4-private-packed-batch115-20261129/`; it is not installed or gameplay tested. **112/112 tests pass.**

## Batch 116 — reviewed commodity descriptions (29 November 2026)

- Reviewed and reused **20** existing exact commodity-description translations; remaining candidates were held for context or omitted details. The original review queue remains **7,127 accepted / 12,630 remaining**, including 97 format holds.
- Opt-in mode `reviewed_ui_fields_v68` stages **20** additional descriptions. Independent comparison found no other changes. All 382 TGame originals round-tripped and 205 packed outputs were verified. The unchanged four Engine outputs and 23 originals were verified earlier. The copied package matches at `local/v155-f4-private-packed-batch116-20261129/`; it is not installed or gameplay tested. **112/112 tests pass.**

## Batch 117 — corrected commodity descriptions (29 November 2026)

- Corrected **11** existing commodity translations for context, names, grammar, or gameplay details; every override pins the previous glossary value. The original review queue remains **7,127 accepted / 12,630 remaining**, including 97 format holds.
- Opt-in mode `reviewed_ui_fields_v69` stages **11** additional descriptions. Independent comparison found no other changes. All 382 TGame originals round-tripped and 205 packed outputs were verified. The unchanged four Engine outputs and 23 originals were verified earlier. The copied package matches at `local/v155-f4-private-packed-batch117-20261129/`; it is not installed or gameplay tested. **112/112 tests pass.**

## Batch 118 — consistent commodity descriptions (29 November 2026)

- Reviewed **22** commodity descriptions and aligned their pass, currency, and item names with the v155 display names; every override pins the previous glossary value. The original review queue remains **7,127 accepted / 12,630 remaining**, including 97 format holds.
- Opt-in mode `reviewed_ui_fields_v70` stages **22** additional descriptions. Independent comparison found no other changes. All 382 TGame originals round-tripped and 205 packed outputs were verified. The unchanged four Engine outputs and 23 originals were verified earlier. The copied package matches at `local/v155-f4-private-packed-batch118-20261129/`; it is not installed or gameplay tested. **112/112 tests pass.**

## Batch 119 — refined commodity descriptions (29 November 2026)

- Corrected **22** commodity descriptions for names, missing details and wording; every override pins the previous glossary value. The original review queue remains **7,127 accepted / 12,630 remaining**, including 97 format holds.
- Opt-in mode `reviewed_ui_fields_v71` stages **23** additional description occurrences. Independent comparison found no other changes. All 382 TGame originals round-tripped and 205 packed outputs were verified. The unchanged four Engine outputs and 23 originals were verified earlier. The copied package matches at `local/v155-f4-private-packed-batch119-20261129/`; it is not installed or gameplay tested. **112/112 tests pass.**

## Batch 120 — commodity numeric-format corrections (29 November 2026)

- Corrected all **6** remaining commodity descriptions whose prior glossary values failed the numeric-order checks. Every override pins the previous glossary value, and the replacements preserve the original numbers and conditions. The original review queue remains **7,127 accepted / 12,630 remaining**, including 97 format holds.
- Opt-in mode `reviewed_ui_fields_v72` stages **6** additional description occurrences. Independent comparison found no other changes. All 382 TGame originals round-tripped and 205 packed outputs were verified. The unchanged four Engine outputs and 23 originals were verified earlier. The copied package matches at `local/v155-f4-private-packed-batch120-20261129/`; it is not installed or gameplay tested. **112/112 tests pass.**

## Batch 121 — restored commodity descriptions (29 November 2026)

- Reviewed **16** commodity descriptions, restoring omitted gameplay and other details; every override pins the previous glossary value. The original review queue remains **7,127 accepted / 12,630 remaining**, including 97 format holds.
- Opt-in mode `reviewed_ui_fields_v73` stages **16** additional description occurrences. Independent comparison found no other changes. All 382 TGame originals round-tripped and 205 packed outputs were verified. The unchanged four Engine outputs and 23 originals were verified earlier. The copied package matches at `local/v155-f4-private-packed-batch121-20261129/`; it is not installed or gameplay tested. **112/112 tests pass.**

## Batch 122 — commodity descriptions (29 November 2026)

- Reviewed the final **14** distinct commodity descriptions, restoring omitted details and aligning names; every override pins the previous glossary value. All **2,202** records matching the validated commodity schema now have no Han characters in their staged `sItemName` or `sItemDescription` fields. This does not establish in-game quality or coverage of other files. The original review queue remains **7,127 accepted / 12,630 remaining**, including 97 format holds.
- Opt-in mode `reviewed_ui_fields_v74` stages **14** additional description occurrences. Independent comparison found no other changes. All 382 TGame originals round-tripped and 205 packed outputs were verified. The unchanged four Engine outputs and 23 originals were verified earlier. The copied package matches at `local/v155-f4-private-packed-batch122-20261129/`; it is not installed or gameplay tested. **112/112 tests pass.**

## Batch 123 — weapon-skin display fields (29 November 2026)

- Added a fail-closed writer for the observed 16-field weapon-skin schema and reused previously reviewed item translations. Of **931** validated records, **894** names and **899** descriptions changed; **37** names and **32** descriptions still contain Han. An independent field-level comparison found no changes to identifiers, paths, attributes, or other files. The original review queue remains **7,127 accepted / 12,630 remaining**, including 97 format holds.
- Opt-in mode `reviewed_ui_fields_v75` adds **1,793** replacements. All 382 TGame originals round-tripped and 205 packed outputs were verified. The unchanged four Engine outputs and 23 originals were verified earlier. The copied package matches at `local/v155-f4-private-packed-batch123-20261129/`; it is not installed or gameplay tested. **113/113 tests pass.**

## Batch 124 — additional weapon-skin text (29 November 2026)

- Reviewed **33** distinct skin names and **17** descriptions, with each override pinned to its existing glossary value. All **931** validated weapon-skin records now have no Han in `ItemChineseName`; **15** description occurrences remain. Independent comparison found only those display fields changed. The original review queue remains **7,127 accepted / 12,630 remaining**, including 97 format holds.
- Opt-in mode `reviewed_ui_fields_v76` adds **54** replacements. All 382 TGame originals round-tripped and 205 packed outputs were verified. The unchanged four Engine outputs and 23 originals were verified earlier. The copied package matches at `local/v155-f4-private-packed-batch124-20261129/`; it is not installed or gameplay tested. **113/113 tests pass.**

## Batch 125 — weapon-skin descriptions (29 November 2026)

- Reviewed the final **15** distinct weapon-skin descriptions, pinning each previous glossary value. All **931** records matching the validated schema now have no Han in `ItemChineseName` or `Description`; this is not proof of in-game quality or coverage of other fields. Independent comparison found only the intended descriptions changed. The original review queue remains **7,127 accepted / 12,630 remaining**, including 97 format holds.
- Opt-in mode `reviewed_ui_fields_v77` adds **15** replacements. All 382 TGame originals round-tripped and 205 packed outputs were verified. The unchanged four Engine outputs and 23 originals were verified earlier. The copied package matches at `local/v155-f4-private-packed-batch125-20261129/`; it is not installed or gameplay tested. **113/113 tests pass.**

## Batch 126 — commodity acquisition instructions (29 November 2026)

- Reviewed **53** distinct acquisition instructions, including consistent fragment and item names, and pinned each prior glossary value. Added a strict writer limited to `sItemGetPath`. Independent comparison found **434** changed occurrences and no other changes. The original review queue remains **7,127 accepted / 12,630 remaining**, including 97 format holds.
- Opt-in mode `reviewed_ui_fields_v78` adds **434** replacements. All 382 TGame originals round-tripped and 205 packed outputs were verified. The unchanged four Engine outputs and 23 originals were verified earlier. The copied package matches at `local/v155-f4-private-packed-batch126-20261129/`; it is not installed or gameplay tested. **113/113 tests pass.**

## Batch 127 — more commodity acquisition instructions (29 November 2026)

- Reviewed **50** distinct acquisition instructions, including a newly translated map name, and pinned each previous glossary value. Independent comparison found **171** changed occurrences and no other changes. The original review queue remains **7,127 accepted / 12,630 remaining**, including 97 format holds.
- Opt-in mode `reviewed_ui_fields_v79` adds **171** replacements. All 382 TGame originals round-tripped and 205 packed outputs were verified. The unchanged four Engine outputs and 23 originals were verified earlier. The copied package matches at `local/v155-f4-private-packed-batch127-20261129/`; it is not installed or gameplay tested. **113/113 tests pass.**

## Batch 128 — more commodity acquisition instructions (29 November 2026)

- Reviewed **55** distinct acquisition instructions, with contextual corrections and pinned prior glossary values. Independent comparison found **94** changed occurrences and no other changes. The original review queue remains **7,127 accepted / 12,630 remaining**, including 97 format holds.
- Opt-in mode `reviewed_ui_fields_v80` adds **94** replacements. All 382 TGame originals round-tripped and 205 packed outputs were verified. The unchanged four Engine outputs and 23 originals were verified earlier. The copied package matches at `local/v155-f4-private-packed-batch128-20261129/`; it is not installed or gameplay tested. **113/113 tests pass.**

## Batch 129 — final commodity acquisition instructions (29 November 2026)

- Reviewed the final **94** distinct acquisition instructions, with contextual corrections and pinned prior glossary values. All **2,202** validated commodity records now have no Han in `sItemName`, `sItemDescription` or `sItemGetPath`. Independent comparison found **94** changed occurrences and no other changes. This is not proof of in-game quality or coverage of other files. The original review queue remains **7,127 accepted / 12,630 remaining**, including 97 format holds.
- Opt-in mode `reviewed_ui_fields_v81` adds **94** replacements. All 382 TGame originals round-tripped and 205 packed outputs were verified. The unchanged four Engine outputs and 23 originals were verified earlier. The copied package matches at `local/v155-f4-private-packed-batch129-20261129/`; it is not installed or gameplay tested. **113/113 tests pass.**

## Batch 130 — season-entry descriptions (29 November 2026)

- Added a fail-closed writer for the observed five-field season-entry schema and translated **32** distinct descriptions. Independent comparison found **151** changed occurrences and no other changes; placeholder order and numeric tokens are preserved. Entry names and remaining descriptions are still open. The original review queue remains **7,127 accepted / 12,630 remaining**, including 97 format holds.
- Opt-in mode `reviewed_ui_fields_v82` adds **151** replacements. All 382 TGame originals round-tripped and 205 packed outputs were verified. The unchanged four Engine outputs and 23 originals were verified earlier. The copied package matches at `local/v155-f4-private-packed-batch130-20261129/`; it is not installed or gameplay tested. **114/114 tests pass.**

## Batch 131 — remaining season-entry descriptions (29 November 2026)

- Reviewed **35** distinct season-entry descriptions, preserving placeholder order and numeric tokens. All **354** records matching the validated schema now have no Han in `EntryDesc`; entry names remain untouched pending clarity on their role. Independent comparison found **203** changed occurrences and no other changes. The original review queue remains **7,127 accepted / 12,630 remaining**, including 97 format holds.
- Opt-in mode `reviewed_ui_fields_v83` adds **203** replacements. All 382 TGame originals round-tripped and 205 packed outputs were verified. The unchanged four Engine outputs and 23 originals were verified earlier. The copied package matches at `local/v155-f4-private-packed-batch131-20261129/`; it is not installed or gameplay tested. **114/114 tests pass.**

## Batch 132 — collection hints (29 November 2026)

- Added a fail-closed writer for the nested collection schema and reused **2** reviewed phrases across **2,612** hints. All **2,653** validated records now have no Han in `TipsMessage`; independent comparison found no other changes. The original review queue remains **7,127 accepted / 12,630 remaining**, including 97 format holds.
- Opt-in mode `reviewed_ui_fields_v84` adds **2,612** replacements. All 382 TGame originals round-tripped and 206 packed outputs were verified. The unchanged four Engine outputs and 23 originals were verified earlier. The copied package matches at `local/v155-f4-private-packed-batch132-20261129/`; it is not installed or gameplay tested. **115/115 tests pass.**

## Batch 133 — fragment-reward hints (29 November 2026)

- Added a fail-closed writer for fragment-reward records and translated **5** distinct hints. All **527** validated records now have no Han in `FragmentTips`; independent comparison found no changes to identifiers, reward names, or other fields. The original review queue remains **7,127 accepted / 12,630 remaining**, including 97 format holds.
- Opt-in mode `reviewed_ui_fields_v85` adds **527** replacements. All 382 TGame originals round-tripped and 207 packed outputs were verified. The unchanged four Engine outputs and 23 originals were verified earlier. The copied package matches at `local/v155-f4-private-packed-batch133-20261129/`; it is not installed or gameplay tested. **116/116 tests pass.**

## Batch 134 — armor-chip descriptions (29 November 2026)

- Added a fail-closed writer for the observed armor-chip schema and translated **25** distinct descriptions. Independent comparison found **166** changed occurrences and no changes to chip IDs, categories, paths, or other fields. **154** validated records still have Chinese descriptions. The original review queue remains **7,127 accepted / 12,630 remaining**, including 97 format holds.
- Opt-in mode `reviewed_ui_fields_v86` adds **166** replacements. All 382 TGame originals round-tripped and 207 packed outputs were verified. The unchanged four Engine outputs and 23 originals were verified earlier. The copied package matches at `local/v155-f4-private-packed-batch134-20261129/`; it is not installed or gameplay tested. **117/117 tests pass.**

## Batch 135 — remaining armor-chip descriptions (29 November 2026)

- Reviewed **39** distinct armor-chip descriptions. All **320** validated records now have no Han in `ChipDisInfosStr`; independent comparison found **154** changed occurrences and no other changes. Chip names, categories, stat strings and icon paths are separate fields. The original review queue remains **7,127 accepted / 12,630 remaining**, including 97 format holds.
- Opt-in mode `reviewed_ui_fields_v87` adds **154** replacements. All 382 TGame originals round-tripped and 207 packed outputs were verified. The unchanged four Engine outputs and 23 originals were verified earlier. The copied package matches at `local/v155-f4-private-packed-batch135-20261129/`; it is not installed or gameplay tested. **117/117 tests pass.**

## Batch 136 — armor-chip stat labels (29 November 2026)

- Reviewed **117** distinct stat strings and translated their labels while retaining numeric ranges, punctuation and escaped line breaks. Independent comparison found **236** changed occurrences and no other changes; **84** records retain Chinese stat text, including two occurrences with an unbalanced source value. The original review queue remains **7,127 accepted / 12,630 remaining**, including 97 format holds.
- Opt-in mode `reviewed_ui_fields_v88` adds **236** replacements. All 382 TGame originals round-tripped and 207 packed outputs were verified. The unchanged four Engine outputs and 23 originals were verified earlier. The copied package matches at `local/v155-f4-private-packed-batch136-20261129/`; it is not installed or gameplay tested. **117/117 tests pass.**

## Batch 137 — additional armor-chip stat labels (29 November 2026)

- Reviewed **64** distinct named-stat strings, retaining numeric ranges, punctuation and escaped line breaks. Independent comparison found **82** changed occurrences and no other changes; only **2** occurrences retain Chinese stat text, both sharing an unbalanced original value held for inspection. The original review queue remains **7,127 accepted / 12,630 remaining**, including 97 format holds.
- Opt-in mode `reviewed_ui_fields_v89` adds **82** replacements. All 382 TGame originals round-tripped and 207 packed outputs were verified. The unchanged four Engine outputs and 23 originals were verified earlier. The copied package matches at `local/v155-f4-private-packed-batch137-20261129/`; it is not installed or gameplay tested. **117/117 tests pass.**

## Batch 138 — armor-chip names (29 November 2026)

- Reused reviewed item translations for **320** armor-chip names. All validated records now have no Han in `MecaChipsName` or `ChipDisInfosStr`. Independent comparison found no changes to IDs, categories, colors, paths or other fields. Two occurrences of a malformed original stat string remain held. The original review queue remains **7,127 accepted / 12,630 remaining**, including 97 format holds.
- Opt-in mode `reviewed_ui_fields_v90` adds **320** replacements. All 382 TGame originals round-tripped and 207 packed outputs were verified. The unchanged four Engine outputs and 23 originals were verified earlier. The copied package matches at `local/v155-f4-private-packed-batch138-20261129/`; it is not installed or gameplay tested. **117/117 tests pass.**

## Batch 139 — season-book descriptions (29 November 2026)

- Added a fail-closed parser for the complete nested season-book record and translated **27** distinct descriptions. All **270** validated season-book items now have no Han in `MapItemDesc`; independent comparison found no changes to IDs, names, maps or list structure. The original review queue remains **7,127 accepted / 12,630 remaining**, including 97 format holds.
- Opt-in mode `reviewed_ui_fields_v91` adds **270** replacements. All 382 TGame originals round-tripped and 207 packed outputs were verified. The unchanged four Engine outputs and 23 originals were verified earlier. The copied package matches at `local/v155-f4-private-packed-batch139-20261129/`; it is not installed or gameplay tested. **118/118 tests pass.**

## Batch 140 — season-book display names (29 November 2026)

- Reviewed **27** distinct season-book names. All **270** validated nested items now have no Han in `SeasonBookItemName` or `MapItemDesc`; independent comparison found no changes to IDs, map names or list structure. The original review queue remains **7,127 accepted / 12,630 remaining**, including 97 format holds.
- Opt-in mode `reviewed_ui_fields_v92` adds **270** replacements. All 382 TGame originals round-tripped and 207 packed outputs were verified. The unchanged four Engine outputs and 23 originals were verified earlier. The copied package matches at `local/v155-f4-private-packed-batch140-20261129/`; it is not installed or gameplay tested. **118/118 tests pass.**

## Batch 141 — armor-chip reference labels (29 November 2026)

- Added a fail-closed writer for the observed armor-chip stat-reference schema and translated **71** distinct labels. All **291** validated records now have no Han in `MecaChipWordDiscibtion`; independent comparison found no changes to IDs, types, skill slots or explanations. The original review queue remains **7,127 accepted / 12,630 remaining**, including 97 format holds.
- Opt-in mode `reviewed_ui_fields_v93` adds **291** replacements. All 382 TGame originals round-tripped and 207 packed outputs were verified. The unchanged four Engine outputs and 23 originals were verified earlier. The copied package matches at `local/v155-f4-private-packed-batch141-20261129/`; it is not installed or gameplay tested. **119/119 tests pass.**

## Batch 142 — armor-chip reference explanations (29 November 2026)

- Reviewed **85** distinct armor-chip reference explanations. All **291** validated records now have no Han in either `MecaChipWordDiscibtion` or `MecaSkillChipWordDiscib`; independent comparison found no changes to IDs, types or skill slots. The original review queue remains **7,127 accepted / 12,630 remaining**, including 97 format holds.
- Opt-in mode `reviewed_ui_fields_v94` adds **291** replacements. All 382 TGame originals round-tripped and 207 packed outputs were verified. The unchanged four Engine outputs and 23 originals were verified earlier. The copied package matches at `local/v155-f4-private-packed-batch142-20261129/`; it is not installed or gameplay tested. **119/119 tests pass.**

## Batch 143 — tactical-card descriptions (29 November 2026)

- Added a fail-closed tactical-card writer and translated **90** distinct descriptions with their original numbers and conditions. All **245** validated records now have no Han in `TacticsCardDescribe`; independent comparison found **166** changed occurrences and no changes to card IDs, attributes or names. The original review queue remains **7,127 accepted / 12,630 remaining**, including 97 format holds.
- Opt-in mode `reviewed_ui_fields_v95` adds **166** replacements. All 382 TGame originals round-tripped and 207 packed outputs were verified. The unchanged four Engine outputs and 23 originals were verified earlier. The copied package matches at `local/v155-f4-private-packed-batch143-20261129/`; it is not installed or gameplay tested. **120/120 tests pass.**

## Batch 144 — tactical-card names (29 November 2026)

- Reviewed **50** distinct tactical-card names. All **245** validated records now have no Han in `TacticsCardName` or `TacticsCardDescribe`; independent comparison found no changes to card IDs or attributes. The original review queue remains **7,127 accepted / 12,630 remaining**, including 97 format holds.
- Opt-in mode `reviewed_ui_fields_v96` adds **245** replacements. All 382 TGame originals round-tripped and 207 packed outputs were verified. The unchanged four Engine outputs and 23 originals were verified earlier. The copied package matches at `local/v155-f4-private-packed-batch144-20261129/`; it is not installed or gameplay tested. **120/120 tests pass.**

## Batch 145 — equipment-set descriptions (29 November 2026)

- Added a fail-closed parser for the nested shop-set schema and reviewed **36** distinct descriptions. Independent comparison found **82** changed occurrences and no changes to set IDs, commodity IDs, list structure or formatting tags. **72** description occurrences remain for review. The original review queue remains **7,127 accepted / 12,630 remaining**, including 97 format holds.
- Opt-in mode `reviewed_ui_fields_v97` adds **82** replacements. All 382 TGame originals round-tripped and 207 packed outputs were verified. The unchanged four Engine outputs and 23 originals were verified earlier. The copied package matches at `local/v155-f4-private-packed-batch145-20261129/`; it is not installed or gameplay tested. **121/121 tests pass.**

## Batch 146 — remaining equipment-set descriptions (29 November 2026)

- Reviewed **25** distinct equipment-set descriptions and aligned selected weapon names. All **154** validated nested additions now have no Han in `AddDescription`; independent comparison found no changes to set IDs, commodity IDs, list structure or formatting tags. The original review queue remains **7,127 accepted / 12,630 remaining**, including 97 format holds.
- Opt-in mode `reviewed_ui_fields_v98` adds **72** replacements. All 382 TGame originals round-tripped and 207 packed outputs were verified. The unchanged four Engine outputs and 23 originals were verified earlier. The copied package matches at `local/v155-f4-private-packed-batch146-20261129/`; it is not installed or gameplay tested. **121/121 tests pass.**

## Batch 147 — Endless upgrade text (29 November 2026)

- Added a fail-closed writer for Endless upgrade records and reviewed **7** distinct names and **8** descriptions. All **89** validated records now have no Han in the name or description; independent comparison found **178** changed fields and no changes to IDs, values, costs, tags or placeholders. The original review queue remains **7,127 accepted / 12,630 remaining**, including 97 format holds.
- Opt-in mode `reviewed_ui_fields_v99` adds **178** replacements. All 382 TGame originals round-tripped and 207 packed outputs were verified. The unchanged four Engine outputs and 23 originals were verified earlier. The copied package matches at `local/v155-f4-private-packed-batch147-20261129/`; it is not installed or gameplay tested. **122/122 tests pass.**

## Batch 148 — weapon-damage descriptions (29 November 2026)

- Added a fail-closed weapon-damage writer and reviewed **30** distinct descriptions. All **65** validated records now have no Han in `DmgDscrib`; independent comparison found no changes to weapon types, levels, IDs, costs or damage scales. The original review queue remains **7,127 accepted / 12,630 remaining**, including 97 format holds.
- Opt-in mode `reviewed_ui_fields_v100` adds **65** replacements. All 382 TGame originals round-tripped and 207 packed outputs were verified. The unchanged four Engine outputs and 23 originals were verified earlier. The copied package matches at `local/v155-f4-private-packed-batch148-20261129/`; it is not installed or gameplay tested. **123/123 tests pass.**

## Batch 149 — legendary weapon names and sources (29 November 2026)

- Added a fail-closed legendary-weapon writer, translated all **262** source labels, and reused **246** previously reviewed item names. Independent comparison found no changes to IDs, quality, stars or attribute fields; **16** weapon names remain Chinese. The original review queue remains **7,127 accepted / 12,630 remaining**, including 97 format holds.
- Opt-in mode `reviewed_ui_fields_v101` adds **508** replacements. All 382 TGame originals round-tripped and 208 packed outputs were verified. The unchanged four Engine outputs and 23 originals were verified earlier. The copied package matches at `local/v155-f4-private-packed-batch149-20261129/`; it is not installed or gameplay tested. **124/124 tests pass.**

## Batch 150 — remaining legendary weapon names (29 November 2026)

- Reviewed the final **16** distinct legendary-weapon names. All **262** validated records now have no Han in `WeaponName` or `WeaponSource`; independent comparison found no changes to IDs, quality, stars or attribute fields. The original review queue remains **7,127 accepted / 12,630 remaining**, including 97 format holds.
- Opt-in mode `reviewed_ui_fields_v102` adds **16** replacements. All 382 TGame originals round-tripped and 208 packed outputs were verified. The unchanged four Engine outputs and 23 originals were verified earlier. The copied package matches at `local/v155-f4-private-packed-batch150-20261129/`; it is not installed or gameplay tested. **124/124 tests pass.**

## Batch 151 — legendary-set elemental attributes (29 November 2026)

- Added a fail-closed parser for all **34** observed nested legendary-set records and reviewed **58** elemental-attack descriptions. Independent comparison found no changes to set IDs, weapon lists, star requirements or attribute groups. Other set-effect descriptions remain open. The original review queue remains **7,127 accepted / 12,630 remaining**, including 97 format holds.
- Opt-in mode `reviewed_ui_fields_v103` adds **58** replacements. All 382 TGame originals round-tripped and 208 packed outputs were verified. The unchanged four Engine outputs and 23 originals were verified earlier. The copied package matches at `local/v155-f4-private-packed-batch151-20261129/`; it is not installed or gameplay tested. **125/125 tests pass.**

## Batch 152 — additional legendary-set effects (29 November 2026)

- Reviewed **40** distinct set-effect descriptions, preserving the original numbers, conditions and mode restrictions. Independent comparison found **41** changed occurrences and no changes to set IDs, weapon lists, star requirements or attribute groups. Other set-effect descriptions remain open. The original review queue remains **7,127 accepted / 12,630 remaining**, including 97 format holds.
- Opt-in mode `reviewed_ui_fields_v104` adds **41** replacements. All 382 TGame originals round-tripped and 208 packed outputs were verified. The unchanged four Engine outputs and 23 originals were verified earlier. The copied package matches at `local/v155-f4-private-packed-batch152-20261129/`; it is not installed or gameplay tested. **125/125 tests pass.**

## Batch 153 — fire and lightning legendary-set effects (29 November 2026)

- Reviewed **20** fire and lightning set effects, preserving the original numeric order, timing and mode restrictions. Independent comparison found no changes to set IDs, weapon lists, star requirements or attribute groups. Other set effects remain open. The original review queue remains **7,127 accepted / 12,630 remaining**, including 97 format holds.
- Opt-in mode `reviewed_ui_fields_v105` adds **20** replacements. All 382 TGame originals round-tripped and 208 packed outputs were verified. The unchanged four Engine outputs and 23 originals were verified earlier. The copied package matches at `local/v155-f4-private-packed-batch153-20261129/`; it is not installed or gameplay tested. **125/125 tests pass.**

## Batch 154 — light and ice legendary-set effects (29 November 2026)

- Reviewed **19** light and ice set effects, preserving the original numeric order, timing and mode restrictions. Independent comparison found no changes to set IDs, weapon lists, star requirements or attribute groups. Other set effects remain open. The original review queue remains **7,127 accepted / 12,630 remaining**, including 97 format holds.
- Opt-in mode `reviewed_ui_fields_v106` adds **19** replacements. All 382 TGame originals round-tripped and 208 packed outputs were verified. The unchanged four Engine outputs and 23 originals were verified earlier. The copied package matches at `local/v155-f4-private-packed-batch154-20261129/`; it is not installed or gameplay tested. **125/125 tests pass.**

## Batch 155 — remaining legendary-set effects (29 November 2026)

- Reviewed **20** wind and special set effects, including escaped line breaks and numeric conditions. All **159** validated nested attributes now have no Han in `AttrDesc`; independent comparison found no changes to set IDs, weapon lists, star requirements or attribute groups. The original review queue remains **7,127 accepted / 12,630 remaining**, including 97 format holds.
- Opt-in mode `reviewed_ui_fields_v107` adds **21** replacements. All 382 TGame originals round-tripped and 208 packed outputs were verified. The unchanged four Engine outputs and 23 originals were verified earlier. The copied package matches at `local/v155-f4-private-packed-batch155-20261129/`; it is not installed or gameplay tested. **125/125 tests pass.**

## Batch 156 — legendary-set names (29 November 2026)

- Reviewed **33** distinct legendary-set names. All **34** validated records now have no Han in `SuitName`, and all **159** validated nested attributes have no Han in `AttrDesc`; independent comparison found no changes to IDs, weapon lists, star requirements or attribute groups. The original review queue remains **7,127 accepted / 12,630 remaining**, including 97 format holds.
- Opt-in mode `reviewed_ui_fields_v108` adds **33** replacements. All 382 TGame originals round-tripped and 208 packed outputs were verified. The unchanged four Engine outputs and 23 originals were verified earlier. The copied package matches at `local/v155-f4-private-packed-batch156-20261129/`; it is not installed or gameplay tested. **125/125 tests pass.**

## Batch 157 — talent names (29 November 2026)

- Reviewed **36** distinct talent names. All **180** validated records now have no Han in `nTalentName`; independent comparison found no changes to descriptions, IDs or levels. The original review queue remains **7,127 accepted / 12,630 remaining**, including 97 format holds.
- Opt-in mode `reviewed_ui_fields_v109` adds **180** replacements. All 382 TGame originals round-tripped and 208 packed outputs were verified. The unchanged four Engine outputs and 23 originals were verified earlier. The copied package matches at `local/v155-f4-private-packed-batch157-20261129/`; it is not installed or gameplay tested. **126/126 tests pass.**

## Batch 158 — pet awakening skill names (29 November 2026)

- Reviewed **36** distinct pet awakening skill names. All **162** validated awake and inlaid skill records now have no Han in `PetSkillName`; independent comparison found no changes to descriptions, IDs, levels or costs. The original review queue remains **7,127 accepted / 12,630 remaining**, including 97 format holds.
- Opt-in mode `reviewed_ui_fields_v110` adds **162** replacements. All 382 TGame originals round-tripped and 208 packed outputs were verified. The unchanged four Engine outputs and 23 originals were verified earlier. The copied package matches at `local/v155-f4-private-packed-batch158-20261129/`; it is not installed or gameplay tested. **127/127 tests pass.**

## Batch 159 — affection stages and rewards (29 November 2026)

- Added a fail-closed writer for the nested affection-level schema and reviewed **10** stage names and **45** reward names. All **200** validated records now have no Han in `FavorStageName` or `ItemName`; independent comparison found no changes to IDs, requirements, costs or descriptions. The original review queue remains **7,127 accepted / 12,630 remaining**, including 97 format holds.
- Opt-in mode `reviewed_ui_fields_v111` adds **400** replacements. All 382 TGame originals round-tripped and 208 packed outputs were verified. The unchanged four Engine outputs and 23 originals were verified earlier. The copied package matches at `local/v155-f4-private-packed-batch159-20261129/`; it is not installed or gameplay tested. **128/128 tests pass.**

## Batch 160 — affection reward descriptions (29 November 2026)

- Reviewed **31** distinct affection reward descriptions. All **200** validated records now have no Han in `FavorStageName`, `ItemName` or `ItemDescribe`; independent comparison found **56** changed descriptions and no changes to IDs, requirements, costs or names. The original review queue remains **7,127 accepted / 12,630 remaining**, including 97 format holds.
- Opt-in mode `reviewed_ui_fields_v112` adds **56** replacements. All 382 TGame originals round-tripped and 208 packed outputs were verified. The unchanged four Engine outputs and 23 originals were verified earlier. The copied package matches at `local/v155-f4-private-packed-batch160-20261129/`; it is not installed or gameplay tested. **128/128 tests pass.**

## Batch 161 — season-store names (29 November 2026)

- Reviewed **107** distinct season-store names. All **269** validated records now have no Han in `StoreName` or `Description`; independent comparison found no changes to IDs, skill lists, core types or descriptions. The original review queue remains **7,127 accepted / 12,630 remaining**, including 97 format holds.
- Opt-in mode `reviewed_ui_fields_v113` adds **269** replacements. All 382 TGame originals round-tripped and 208 packed outputs were verified. The unchanged four Engine outputs and 23 originals were verified earlier. The copied package matches at `local/v155-f4-private-packed-batch161-20261129/`; it is not installed or gameplay tested. **129/129 tests pass.**

## Batch 162 — terminology consistency (29 November 2026)

- Corrected **14** exact previously staged English strings to align creature and item names with reviewed catalog terminology. Independent comparison found **9** commodity descriptions and **24** season-entry descriptions changed; numbers and placeholders are preserved. Earlier opt-in modes retain their historical outputs. The original review queue remains **7,127 accepted / 12,630 remaining**, including 97 format holds.
- Opt-in mode `reviewed_ui_fields_v114` adds **33** staged corrections. All 382 TGame originals round-tripped and 208 packed outputs were verified. The unchanged four Engine outputs and 23 originals were verified earlier. The copied package matches at `local/v155-f4-private-packed-batch162-20261129/`; it is not installed or gameplay tested. **129/129 tests pass.**

## Batch 163 — additional skill descriptions (29 November 2026)

- Reviewed **5** talent descriptions and **1** pet skill description. The pet description covers **3** records; **5** talent descriptions with ambiguous source wording remain held. Independent comparison found no changes beyond those **8** descriptions, and the pet placeholder remains intact. The original review queue remains **7,127 accepted / 12,630 remaining**, including 97 format holds.
- Opt-in mode `reviewed_ui_fields_v115` adds **8** replacements. All 382 TGame originals round-tripped and 208 packed outputs were verified. The unchanged four Engine outputs and 23 originals were verified earlier. The copied package matches at `local/v155-f4-private-packed-batch163-20261129/`; it is not installed or gameplay tested. **129/129 tests pass.**

## Batch 164 — Abyss elemental labels (29 November 2026)

- Added a fail-closed writer for the observed elemental-map schema and reviewed **5** shield names and **5** effect labels. All **81** validated records now have no Han in those two fields; independent comparison found no changes to map IDs, boss IDs, damage or defense values. The original review queue remains **7,127 accepted / 12,630 remaining**, including 97 format holds.
- Opt-in mode `reviewed_ui_fields_v116` adds **162** replacements. All 382 TGame originals round-tripped and 208 packed outputs were verified. The unchanged four Engine outputs and 23 originals were verified earlier. The copied package matches at `local/v155-f4-private-packed-batch164-20261129/`; it is not installed or gameplay tested. **130/130 tests pass.**

## Batch 165 — epic-collection item descriptions (29 November 2026)

- Added a fail-closed parser for all **15** observed nested epic-collection records and reviewed **41** distinct item descriptions. Independent comparison found **67** changed occurrences and no changes to suit IDs, item IDs, links or list structure. Other epic-item descriptions remain open. The original review queue remains **7,127 accepted / 12,630 remaining**, including 97 format holds.
- Opt-in mode `reviewed_ui_fields_v117` adds **67** replacements. All 382 TGame originals round-tripped and 208 packed outputs were verified. The unchanged four Engine outputs and 23 originals were verified earlier. The copied package matches at `local/v155-f4-private-packed-batch165-20261129/`; it is not installed or gameplay tested. **131/131 tests pass.**

## Batch 166 — remaining epic-collection descriptions (29 November 2026)

- Reviewed **31** distinct epic-collection item descriptions. All **105** validated nested items now have no Han in `EpicItemAddDescriptio`; independent comparison found no changes to suit IDs, item IDs, links or list structure. The original review queue remains **7,127 accepted / 12,630 remaining**, including 97 format holds.
- Opt-in mode `reviewed_ui_fields_v118` adds **38** replacements. All 382 TGame originals round-tripped and 208 packed outputs were verified. The unchanged four Engine outputs and 23 originals were verified earlier. The copied package matches at `local/v155-f4-private-packed-batch166-20261129/`; it is not installed or gameplay tested. **131/131 tests pass.**

## Batch 167 — epic-collection titles and summaries (29 November 2026)

- Reviewed **15** epic-collection names and **13** summaries. All **15** validated records now have no Han in `EpicName` or `EpicDescription`, and all **105** nested item descriptions are translated. Independent comparison found no changes to IDs, links or list structure. The original review queue remains **7,127 accepted / 12,630 remaining**, including 97 format holds.
- Opt-in mode `reviewed_ui_fields_v119` adds **28** replacements. All 382 TGame originals round-tripped and 208 packed outputs were verified. The unchanged four Engine outputs and 23 originals were verified earlier. The copied package matches at `local/v155-f4-private-packed-batch167-20261129/`; it is not installed or gameplay tested. **131/131 tests pass.**

## Batch 168 — dye and shop-set labels (29 November 2026)

- Reviewed **16** dye-set names, **5** dye-part names and **4** shop-set names. All **80** validated dye records have no Han in their two display labels; independent comparison found **164** changed fields and no changes to IDs, slots, quality, weights or nested bonuses. The original review queue remains **7,127 accepted / 12,630 remaining**, including 97 format holds.
- Opt-in mode `reviewed_ui_fields_v120` adds **164** replacements. All 382 TGame originals round-tripped and 209 packed outputs were verified. The unchanged four Engine outputs and 23 originals were verified earlier. The copied package matches at `local/v155-f4-private-packed-batch168-20261129/`; it is not installed or gameplay tested. **132/132 tests pass.**


## Batch 169 — boss and chest display names (29 November 2026)

- Reviewed **33** distinct boss names and **19** chest names in 40 validated nested records. Independent comparison found **38** boss and **19** chest display fields changed; map IDs, boss IDs, reward IDs and other structure were unchanged. Other names remain under review. The original review queue remains **7,127 accepted / 12,630 remaining**, including 97 format holds.
- Opt-in mode `reviewed_ui_fields_v121` adds **57** replacements. All 382 TGame originals round-tripped and 209 packed outputs were verified. The unchanged four Engine outputs and 23 originals were verified earlier. The copied package matches at `local/v155-f4-private-packed-batch169-20261129/`; it is not installed or gameplay tested. **133/133 tests pass.**


## Batch 170 — additional boss and chest display names (29 November 2026)

- Reviewed **49** additional distinct boss names and **26** chest names. Independent comparison found **49** boss and **26** chest display fields changed; map IDs, boss IDs, reward IDs and other structure were unchanged. Other names remain under review. The original review queue remains **7,127 accepted / 12,630 remaining**, including 97 format holds.
- Opt-in mode `reviewed_ui_fields_v122` adds **75** replacements. All 382 TGame originals round-tripped and 209 packed outputs were verified. The unchanged four Engine outputs and 23 originals were verified earlier. The copied package matches at `local/v155-f4-private-packed-batch170-20261129/`; it is not installed or gameplay tested. **133/133 tests pass.**


## Batch 171 — further boss and chest display names (29 November 2026)

- Reviewed **73** additional distinct boss names and **11** chest names. Independent comparison found **76** boss and **11** chest display fields changed; map IDs, boss IDs, reward IDs and other structure were unchanged. Other names remain under review. The original review queue remains **7,127 accepted / 12,630 remaining**, including 97 format holds.
- Opt-in mode `reviewed_ui_fields_v123` adds **87** replacements. All 382 TGame originals round-tripped and 209 packed outputs were verified. The unchanged four Engine outputs and 23 originals were verified earlier. The copied package matches at `local/v155-f4-private-packed-batch171-20261129/`; it is not installed or gameplay tested. **133/133 tests pass.**


## Batch 172 — chest names and additional boss labels (29 November 2026)

- Reviewed **45** additional chest names and **16** boss labels. All **101** validated chest names have no Han; **179 of 182** originally Chinese boss labels have been translated, with three ambiguous labels held. Independent comparison found **45** chest and **16** boss display fields changed; map IDs, boss IDs, reward IDs and other structure were unchanged. The original review queue remains **7,127 accepted / 12,630 remaining**, including 97 format holds.
- Opt-in mode `reviewed_ui_fields_v124` adds **61** replacements. All 382 TGame originals round-tripped and 209 packed outputs were verified. The unchanged four Engine outputs and 23 originals were verified earlier. The copied package matches at `local/v155-f4-private-packed-batch172-20261129/`; it is not installed or gameplay tested. **133/133 tests pass.**


## Batch 173 — key-binding descriptions (29 November 2026)

- Reviewed **56** active key-binding descriptions. All validated active binding descriptions now have no Han; independent comparison found **56** changed descriptions and preserved key names, commands, indices, flags and commented entries. The original review queue remains **7,127 accepted / 12,630 remaining**, including 97 format holds.
- Opt-in mode `reviewed_ui_fields_v125` adds **56** replacements. All 382 TGame originals round-tripped and 209 packed outputs were verified. The unchanged four Engine outputs and 23 originals were verified earlier. The copied package matches at `local/v155-f4-private-packed-batch173-20261129/`; it is not installed or gameplay tested. **134/134 tests pass.**


## Batch 174 — natural and massacre skill names (29 November 2026)

- Reviewed **29** distinct skill names. All **60** validated massacre and **90** natural-skill display names now have no Han; independent comparison found **150** changed names and preserved IDs, levels, positions and visibility flags. The original review queue remains **7,127 accepted / 12,630 remaining**, including 97 format holds.
- Opt-in mode `reviewed_ui_fields_v126` adds **150** replacements. All 382 TGame originals round-tripped and 209 packed outputs were verified. The unchanged four Engine outputs and 23 originals were verified earlier. The copied package matches at `local/v155-f4-private-packed-batch174-20261129/`; it is not installed or gameplay tested. **135/135 tests pass.**


## Batch 175 — talent storage names and effects (29 November 2026)

- Reviewed **70** distinct names and **39** descriptions. All **76** validated storage names have no Han; **39** descriptions were translated and **37** remain for review. Independent comparison found **115** changed display fields and preserved storage, icon and weapon IDs. The original review queue remains **7,127 accepted / 12,630 remaining**, including 97 format holds.
- Opt-in mode `reviewed_ui_fields_v127` adds **115** replacements. All 382 TGame originals round-tripped and 209 packed outputs were verified. The unchanged four Engine outputs and 23 originals were verified earlier. The copied package matches at `local/v155-f4-private-packed-batch175-20261129/`; it is not installed or gameplay tested. **136/136 tests pass.**


## Batch 176 — additional talent storage descriptions (29 November 2026)

- Reviewed **18** additional distinct descriptions, including complete flavor text. **75 of 76** validated storage descriptions now have no Han; one malformed effect description remains held. Independent comparison found **36** changed descriptions and preserved names, IDs and all other fields. The original review queue remains **7,127 accepted / 12,630 remaining**, including 97 format holds.
- Opt-in mode `reviewed_ui_fields_v128` adds **36** replacements. All 382 TGame originals round-tripped and 209 packed outputs were verified. The unchanged four Engine outputs and 23 originals were verified earlier. The copied package matches at `local/v155-f4-private-packed-batch176-20261129/`; it is not installed or gameplay tested. **136/136 tests pass.**


## Batch 177 — rank names (29 November 2026)

- Reviewed **110** distinct rank names. All **200** originally Chinese names across **201** validated rank records now have no Han; independent comparison found **200** changed names and preserved levels, experience, skill strings and reward lists. The original review queue remains **7,127 accepted / 12,630 remaining**, including 97 format holds.
- Opt-in mode `reviewed_ui_fields_v129` adds **200** replacements. All 382 TGame originals round-tripped and 210 packed outputs were verified. The unchanged four Engine outputs and 23 originals were verified earlier. The copied package matches at `local/v155-f4-private-packed-batch177-20261129/`; it is not installed or gameplay tested. **137/137 tests pass.**


## Batch 178 — mech upgrade dialog (29 November 2026)

- Reviewed **48** distinct names and **18** descriptions. All **60** validated records now have no Han in their name, tooltip name or description; independent comparison found **180** changed display fields and preserved item IDs and indices. The original review queue remains **7,127 accepted / 12,630 remaining**, including 97 format holds.
- Opt-in mode `reviewed_ui_fields_v130` adds **180** replacements. All 382 TGame originals round-tripped and 210 packed outputs were verified. The unchanged four Engine outputs and 23 originals were verified earlier. The copied package matches at `local/v155-f4-private-packed-batch178-20261129/`; it is not installed or gameplay tested. **138/138 tests pass.**


## Batch 179 — item-matched suit labels (29 November 2026)

- Reused the existing translated item name for **280** suit labels after verifying both item ID and original label match the item library. Ten labels with source-name mismatches remain held. Independent comparison found **280** changed names and preserved IDs, types and flags. The original review queue remains **7,127 accepted / 12,630 remaining**, including 97 format holds.
- Opt-in mode `reviewed_ui_fields_v131` adds **280** replacements. All 382 TGame originals round-tripped and 210 packed outputs were verified. The unchanged four Engine outputs and 23 originals were verified earlier. The copied package matches at `local/v155-f4-private-packed-batch179-20261129/`; it is not installed or gameplay tested. **139/139 tests pass.**


## Batch 180 — punctuation-matched suit labels (29 November 2026)

- Reused the existing translated item name for **9** additional suit labels after verifying the item ID and original name differ only by separator punctuation. **289 of 290** validated labels are translated; one conflicting source name remains held. Independent comparison found **9** changed names and preserved IDs, types and flags. The original review queue remains **7,127 accepted / 12,630 remaining**, including 97 format holds.
- Opt-in mode `reviewed_ui_fields_v132` adds **9** replacements. All 382 TGame originals round-tripped and 210 packed outputs were verified. The unchanged four Engine outputs and 23 originals were verified earlier. The copied package matches at `local/v155-f4-private-packed-batch180-20261129/`; it is not installed or gameplay tested. **139/139 tests pass.**


## Batch 181 — item-matched upgrade labels (29 November 2026)

- Reused the existing translated item name for **693** upgrade-table labels after verifying both item ID and original label match the item library. Independent comparison found **254** exchange, **205** cost and **234** result names changed; IDs, amounts, upgrade type and acquisition text were preserved. The original review queue remains **7,127 accepted / 12,630 remaining**, including 97 format holds.
- Opt-in mode `reviewed_ui_fields_v133` adds **693** replacements. All 382 TGame originals round-tripped and 211 packed outputs were verified. The unchanged four Engine outputs and 23 originals were verified earlier. The copied package matches at `local/v155-f4-private-packed-batch181-20261129/`; it is not installed or gameplay tested. **140/140 tests pass.**


## Batch 182 — item-matched first-win rewards (29 November 2026)

- Reused translated item names for **307** first-win reward labels after verifying item ID and original label match the item library; **96** names remain for review. Independent comparison confirmed only those names changed; mode, map, IDs, reward flags and skin fields were preserved. The original review queue remains **7,127 accepted / 12,630 remaining**, including 97 format holds.
- Opt-in mode `reviewed_ui_fields_v134` adds **307** replacements. All 382 TGame originals round-tripped and 212 packed outputs were verified. The unchanged four Engine outputs and 23 originals were verified earlier. The copied package matches at `local/v155-f4-private-packed-batch182-20261129/`; it is not installed or gameplay tested. **141/141 tests pass.**


## Batch 183 — whitespace-matched first-win rewards (29 November 2026)

- Reused translated item names for **40** first-win reward labels whose item IDs and source names match the item library after trimming surrounding whitespace. **56** names with other mismatches remain held. Independent comparison confirmed only those names changed; mode, map, IDs, reward flags and skin fields were preserved. The original review queue remains **7,127 accepted / 12,630 remaining**, including 97 format holds.
- Opt-in mode `reviewed_ui_fields_v135` adds **40** replacements. All 382 TGame originals round-tripped and 212 packed outputs were verified. The unchanged four Engine outputs and 23 originals were verified earlier. The copied package matches at `local/v155-f4-private-packed-batch183-20261129/`; it is not installed or gameplay tested. **141/141 tests pass.**


## Batch 184 — item-matched fragment rewards (29 November 2026)

- Reused translated item names for **366** fragment reward labels whose IDs and source names exactly match the item library. **160** Chinese reward labels remain for review; fragment-type strings are untouched. Independent comparison confirmed only reward names changed; fragment types, IDs, chances, quantities and hints were preserved. The original review queue remains **7,127 accepted / 12,630 remaining**, including 97 format holds.
- Opt-in mode `reviewed_ui_fields_v136` adds **366** replacements. All 382 TGame originals round-tripped and 212 packed outputs were verified. The unchanged four Engine outputs and 23 originals were verified earlier. The copied package matches at `local/v155-f4-private-packed-batch184-20261129/`; it is not installed or gameplay tested. **142/142 tests pass.**


## Batch 185 — upgrade acquisition messages (29 November 2026)

- Reviewed **44** distinct missing-item messages using translated catalog names and the original acquisition wording; **48** message occurrences changed and **274** remain in Chinese. Independent comparison confirmed other upgrade fields were preserved. The original review queue remains **7,127 accepted / 12,630 remaining**, including 97 format holds.
- Opt-in mode `reviewed_ui_fields_v137` adds **48** replacements. All 382 TGame originals round-tripped and 212 packed outputs were verified. The unchanged four Engine outputs and 23 originals were verified earlier. The copied package matches at `local/v155-f4-private-packed-batch185-20261129/`; it is not installed or gameplay tested. **143/143 tests pass.**


## Batch 186 — additional upgrade acquisition messages (29 November 2026)

- Reviewed **79** distinct missing-item and upgrade messages using translated catalog names and the original acquisition wording; **99** message occurrences changed and **175** remain in Chinese. Independent comparison confirmed other upgrade fields were preserved. The original review queue remains **7,127 accepted / 12,630 remaining**, including 97 format holds.
- Opt-in mode `reviewed_ui_fields_v138` adds **99** replacements. All 382 TGame originals round-tripped and 212 packed outputs were verified. The unchanged four Engine outputs and 23 originals were verified earlier. The copied package matches at `local/v155-f4-private-packed-batch186-20261129/`; it is not installed or gameplay tested. **143/143 tests pass.**


## Batch 187 — first-win mode and map labels (29 November 2026)

- Reviewed **2** mode and **40** map names. Independent comparison found **403** mode and **215** map labels changed; **188** map labels remain in Chinese. Mode and map IDs, rewards and flags were preserved. These display labels still require in-game verification. The original review queue remains **7,127 accepted / 12,630 remaining**, including 97 format holds.
- Opt-in mode `reviewed_ui_fields_v139` adds **618** replacements. All 382 TGame originals round-tripped and 212 packed outputs were verified. The unchanged four Engine outputs and 23 originals were verified earlier. The copied package matches at `local/v155-f4-private-packed-batch187-20261129/`; it is not installed or gameplay tested. **144/144 tests pass.**


## Batch 188 — additional first-win map labels (29 November 2026)

- Reviewed **39** additional map names. Independent comparison found **184** map labels changed; **4** labels for one proper-name map remain held pending spelling review. Mode and map IDs, rewards and flags were preserved. These display labels still require in-game verification. The original review queue remains **7,127 accepted / 12,630 remaining**, including 97 format holds.
- Opt-in mode `reviewed_ui_fields_v140` adds **184** replacements. All 382 TGame originals round-tripped and 212 packed outputs were verified. The unchanged four Engine outputs and 23 originals were verified earlier. The copied package matches at `local/v155-f4-private-packed-batch188-20261129/`; it is not installed or gameplay tested. **144/144 tests pass.**


## Batch 189 — contextual first-win reward names (29 November 2026)

- Reviewed **46** distinct first-win reward names in context, changing **52** occurrences. **4** labels remain held for unclear wording. Independent comparison confirmed mode, map, item IDs and reward flags were preserved; these labels require in-game verification. The original review queue remains **7,127 accepted / 12,630 remaining**, including 97 format holds.
- Opt-in mode `reviewed_ui_fields_v141` adds **52** replacements. All 382 TGame originals round-tripped and 212 packed outputs were verified. The unchanged four Engine outputs and 23 originals were verified earlier. The copied package matches at `local/v155-f4-private-packed-batch189-20261129/`; it is not installed or gameplay tested. **144/144 tests pass.**


## Batch 190 — battle-pass task descriptions (29 November 2026)

- Reviewed **41** distinct weekly and seasonal task descriptions across **42** validated records. All descriptions have no Han; independent comparison confirmed the `value1` placeholders, task IDs, types and navigation flags were preserved. The original review queue remains **7,127 accepted / 12,630 remaining**, including 97 format holds.
- Opt-in mode `reviewed_ui_fields_v142` adds **42** replacements. All 382 TGame originals round-tripped and 212 packed outputs were verified. The unchanged four Engine outputs and 23 originals were verified earlier. The copied package matches at `local/v155-f4-private-packed-batch190-20261129/`; it is not installed or gameplay tested. **145/145 tests pass.**


## Batch 191 — season talent text (29 November 2026)

- Reviewed **16** season talent names and **16** descriptions. Independent comparison found **32** changed display fields and preserved talent IDs and numeric effects; **25** records remain for review. The original review queue remains **7,127 accepted / 12,630 remaining**, including 97 format holds.
- Opt-in mode `reviewed_ui_fields_v143` adds **32** replacements. All 382 TGame originals round-tripped and 212 packed outputs were verified. The unchanged four Engine outputs and 23 originals were verified earlier. The copied package matches at `local/v155-f4-private-packed-batch191-20261129/`; it is not installed or gameplay tested. **146/146 tests pass.**


## Batch 192 — additional season talent text (29 November 2026)

- Reviewed **21** additional distinct season talent names and **13** descriptions. All **41** validated records have no Han in their name or description. Independent comparison found **25** names and **25** descriptions changed and preserved talent IDs, escapes and numeric effects. The original review queue remains **7,127 accepted / 12,630 remaining**, including 97 format holds.
- Opt-in mode `reviewed_ui_fields_v144` adds **50** replacements. All 382 TGame originals round-tripped and 212 packed outputs were verified. The unchanged four Engine outputs and 23 originals were verified earlier. The copied package matches at `local/v155-f4-private-packed-batch192-20261129/`; it is not installed or gameplay tested. **146/146 tests pass.**


## Batch 193 — weapon-card names and effects (29 November 2026)

- Reviewed **8** card names and **63** distinct descriptions. All **48** validated card records have no Han in their name or either description; independent comparison found **144** changed display fields and preserved IDs, prices, progression and markup sequences. Color rendering and effect wording still require in-game verification. The original review queue remains **7,127 accepted / 12,630 remaining**, including 97 format holds.
- Opt-in mode `reviewed_ui_fields_v145` adds **144** replacements. All 382 TGame originals round-tripped and 212 packed outputs were verified. The unchanged four Engine outputs and 23 originals were verified earlier. The copied package matches at `local/v155-f4-private-packed-batch193-20261129/`; it is not installed or gameplay tested. **147/147 tests pass.**


## Batch 194 — weapon inheritance and Endless labels (29 November 2026)

- Reviewed **7** inheritance descriptions and **8** Endless weapon names. All **56** inheritance and **48** Endless records have no Han in the validated display field; independent comparison found **104** changed labels and preserved item IDs, levels, damage values and progression data. The original review queue remains **7,127 accepted / 12,630 remaining**, including 97 format holds.
- Opt-in mode `reviewed_ui_fields_v146` adds **104** replacements. All 382 TGame originals round-tripped and 212 packed outputs were verified. The unchanged four Engine outputs and 23 originals were verified earlier. The copied package matches at `local/v155-f4-private-packed-batch194-20261129/`; it is not installed or gameplay tested. **148/148 tests pass.**


## Batch 195 — emote menu labels (29 November 2026)

- Reviewed **8** group names and **27** distinct emote names. All **8** validated groups and **50** originally Chinese nested labels now have no Han; independent comparison found **58** changed display fields and preserved group IDs, permanent and timed item IDs and flags. The original review queue remains **7,127 accepted / 12,630 remaining**, including 97 format holds.
- Opt-in mode `reviewed_ui_fields_v147` adds **58** replacements. All 382 TGame originals round-tripped and 212 packed outputs were verified. The unchanged four Engine outputs and 23 originals were verified earlier. The copied package matches at `local/v155-f4-private-packed-batch195-20261129/`; it is not installed or gameplay tested. **149/149 tests pass.**


## Batch 196 — Abyss boss labels (29 November 2026)

- Reviewed **8** Abyss boss names, changing **38** labels in validated records. **7** labels with unclear map-stage wording or spelling remain held. Independent comparison confirmed map IDs, boss IDs, element data and shield text were preserved. The original review queue remains **7,127 accepted / 12,630 remaining**, including 97 format holds.
- Opt-in mode `reviewed_ui_fields_v148` adds **38** replacements. All 382 TGame originals round-tripped and 212 packed outputs were verified. The unchanged four Engine outputs and 23 originals were verified earlier. The copied package matches at `local/v155-f4-private-packed-batch196-20261129/`; it is not installed or gameplay tested. **150/150 tests pass.**


## Batch 197 — help-page headings (29 November 2026)

- Reviewed **21** distinct help-page headings. All **44** validated labels have no Han; independent comparison confirmed content lookup keys, dimensions and type identifiers were preserved. The original review queue remains **7,127 accepted / 12,630 remaining**, including 97 format holds.
- Opt-in mode `reviewed_ui_fields_v149` adds **44** replacements. All 382 TGame originals round-tripped and 212 packed outputs were verified. The unchanged four Engine outputs and 23 originals were verified earlier. The copied package matches at `local/v155-f4-private-packed-batch197-20261129/`; it is not installed or gameplay tested. **151/151 tests pass.**


## Batch 198 — Heaven Gate reward labels (29 November 2026)

- Reviewed **20** distinct reward labels. All **41** originally Chinese labels in **44** validated records now have no Han; independent comparison confirmed percentages, reward IDs, weights, quantities and durations were preserved. The original review queue remains **7,127 accepted / 12,630 remaining**, including 97 format holds.
- Opt-in mode `reviewed_ui_fields_v150` adds **41** replacements. All 382 TGame originals round-tripped and 213 packed outputs were verified. The unchanged four Engine outputs and 23 originals were verified earlier. The copied package matches at `local/v155-f4-private-packed-batch198-20261129/`; it is not installed or gameplay tested. **152/152 tests pass.**


## Batch 199 — shop category labels (29 November 2026)

- Reviewed **35** distinct category names. All **42** originally Chinese labels in **8** validated nested category records now have no Han; independent comparison confirmed numeric category types and hierarchy were preserved. These labels require in-game verification. The original review queue remains **7,127 accepted / 12,630 remaining**, including 97 format holds.
- Opt-in mode `reviewed_ui_fields_v151` adds **42** replacements. All 382 TGame originals round-tripped and 213 packed outputs were verified. The unchanged four Engine outputs and 23 originals were verified earlier. The copied package matches at `local/v155-f4-private-packed-batch199-20261129/`; it is not installed or gameplay tested. **153/153 tests pass.**


## Batch 200 — weapon handbook labels (29 November 2026)

- Reviewed **10** handbook names, **2** source labels and **6** attribute descriptions. All **65** originally Chinese display fields in **10** validated records now have no Han; independent comparison confirmed mode strings, weapon lists, IDs, star levels and bonus values were preserved. The original review queue remains **7,127 accepted / 12,630 remaining**, including 97 format holds.
- Opt-in mode `reviewed_ui_fields_v152` adds **65** replacements. All 382 TGame originals round-tripped and 213 packed outputs were verified. The unchanged four Engine outputs and 23 originals were verified earlier. The copied package matches at `local/v155-f4-private-packed-batch200-20261129/`; it is not installed or gameplay tested. **154/154 tests pass.**

## Batch 201 — gameplay skill labels (30 November 2026)

- Reviewed **18** exact-source skill labels, covering **37** occurrences. Independent comparison against batch 200 found exactly those 37 line changes in five TGame files. The original review queue has **7,145 accepted / 12,612 remaining**, including 97 format holds. See `reports/v155-review-batch201-coverage.json`.
- All 382 TGame originals round-tripped during packing; all 213 TGame and four copied Engine packed outputs were decoded and hash-checked. **154/154 tests pass.** The private package is `local/v155-f4-private-packed-batch201-20261130/`; it is not installed or gameplay tested.

## Batch 202 — boss-action configuration comments (30 November 2026)

- Reviewed **34** exact-source descriptions covering **757** occurrences. Independent comparison with batch 201 found exactly those 757 line changes in ten TGame files and confirmed all class identifiers before the semicolon remain unchanged. The original queue has **7,179 accepted / 12,578 remaining**, including 97 format holds. See `reports/v155-review-batch202-coverage.json`.
- All 382 TGame originals round-tripped during packing; all 213 TGame and four copied Engine packed outputs were decoded and hash-checked. **154/154 tests pass.** The private package is `local/v155-f4-private-packed-batch202-20261130/`; it is not installed or gameplay tested.

## Batch 203 — additional boss-action comments (30 November 2026)

- Reviewed **26** exact-source descriptions covering **327** occurrences. Independent comparison with batch 202 found exactly those 327 line changes in ten TGame files, preserving the class identifiers before the semicolon. The original queue has **7,205 accepted / 12,552 remaining**, including 97 format holds. See `reports/v155-review-batch203-coverage.json`.
- All 382 TGame originals round-tripped during packing; all 213 TGame and four copied Engine packed outputs were decoded and hash-checked. **154/154 tests pass.** The private package is `local/v155-f4-private-packed-batch203-20261130/`; it is not installed or gameplay tested.

## Batches 204–206 — action comments, numeric parameters and UI text (30 November 2026)

- Reviewed **68** exact boss-action comments (522 occurrences), **40** numeric parameter comments (40 occurrences), and **45** player-facing UI messages (45 occurrences). The original queue has **7,358 accepted / 12,399 remaining**, including 97 format holds. See `reports/v155-review-batch206-coverage.json`.
- Independent comparisons found exactly 522 and 40 staged line changes respectively, preserving class identifiers and numeric parameters. All 382 TGame originals round-tripped during packing; all 213 TGame and four copied Engine packed outputs were decoded and hash-checked. **154/154 tests pass.** The latest private package is `local/v155-f4-private-packed-batch205-20261130/`, uninstalled and not gameplay tested.
- The 45 batch 206 UI messages are not staged by the current writers: the resulting staging manifest matches batch 205. Their record schemas require separate validation before writing.

## Batches 207–208 — numeric parameters and UI text (30 November 2026)

- Reviewed **138** exact numeric parameter comments (138 occurrences) and **40** player-facing UI messages (40 occurrences). The original queue has **7,536 accepted / 12,221 remaining**, including 97 format holds. See `reports/v155-review-batch208-coverage.json`.
- Independent comparison found exactly 138 staged line changes, preserving the numeric parameters. All 382 TGame originals round-tripped during packing; all 213 TGame and four copied Engine packed outputs were decoded and hash-checked. **154/154 tests pass.** The private package is `local/v155-f4-private-packed-batch207-20261130/`, uninstalled and not gameplay tested.
- Batch 208's 40 UI messages are not staged by the current writers: its staging manifest matches batch 207. Their record schemas require separate validation before writing.

## Batches 209–211 — UI text and numeric parameters (30 November 2026)

- Reviewed **30** UI messages (30 occurrences) and **143** exact numeric parameter comments (291 occurrences). The original queue has **7,709 accepted / 12,048 remaining**, including 97 format holds. See `reports/v155-review-batch211-coverage.json`.
- The 30 UI messages are not staged by the current writers: batch 209's staging manifest matches batch 208. Independent comparison of the numeric batches found exactly 133 and 158 staged line changes, preserving numeric parameters.
- All 382 TGame originals round-tripped during packing; all 215 TGame and four copied Engine packed outputs were decoded and hash-checked. **154/154 tests pass.** The private package is `local/v155-f4-private-packed-batch211-20261130/`, uninstalled and not gameplay tested.

## Batches 212–215 — numeric parameters and UI text (30 November 2026)

- Reviewed **196** numeric parameter sources (233 occurrences) and **18** UI messages (18 occurrences). The original queue has **7,923 accepted / 11,834 remaining**, including 97 format holds. See `reports/v155-review-batch215-coverage.json`.
- Independent comparisons found exactly 106, 60 and 67 staged line changes in the numeric batches, preserving numeric parameters. Batch 214's 18 UI messages are not staged by current writers; its staging manifest matches batch 213.
- All 382 TGame originals round-tripped during packing; all 217 TGame and four copied Engine packed outputs were decoded and hash-checked. **154/154 tests pass.** The private package is `local/v155-f4-private-packed-batch215-20261130/`, uninstalled and not gameplay tested.

## Batches 216–221 — numeric parameter comments (30 November 2026)

- Reviewed **441** exact numeric parameter sources (441 occurrences). The original queue has **8,364 accepted / 11,393 remaining**, including 97 format holds. See `reports/v155-review-batch221-coverage.json`.
- Independent comparisons found exactly 59, 57, 87, 66, 76 and 96 staged line changes in the six batches, preserving numeric parameters. All 382 TGame originals round-tripped during packing; all 220 TGame and four copied Engine packed outputs were decoded and hash-checked. **154/154 tests pass.** The private package is `local/v155-f4-private-packed-batch221-20261130/`, uninstalled and not gameplay tested.

## Batches 222–229 — numeric parameters and chest labels (30 November 2026)

- Reviewed **594** exact numeric parameter sources (594 occurrences) and **35** chest and item labels (687 occurrences). The original queue has **8,993 accepted / 10,764 remaining**, including 97 format holds. See `reports/v155-review-batch229-coverage.json`.
- Independent comparisons found exactly 76, 77, 82, 84, 86, 94 and 95 staged line changes in the numeric batches, preserving numeric parameters. Batch 229's reviewed labels are not staged by the current writers; its staging manifest matches batch 228.
- All 382 TGame originals round-tripped during packing; all 220 TGame and four copied Engine packed outputs were decoded and hash-checked. **154/154 tests pass.** The private package is `local/v155-f4-private-packed-batch229-20261130/`, uninstalled and not gameplay tested.

## Batches 230–239 — numeric parameter comments (30 November 2026)

- Reviewed **804** exact numeric parameter sources (804 occurrences). The original queue has **9,797 accepted / 9,960 remaining**, including 97 format holds. See `reports/v155-review-batch239-coverage.json`.
- Independent comparisons found exactly 81, 81, 76, 71, 84, 87, 81, 82, 83 and 78 staged line changes in the ten batches, preserving numeric parameters. All 382 TGame originals round-tripped during packing; all 221 TGame and four copied Engine packed outputs were decoded and hash-checked. **154/154 tests pass.** The private package is `local/v155-f4-private-packed-batch239-20261130/`, uninstalled and not gameplay tested.

## Batches 240–244 — numeric parameter comments (30 November 2026)

- Reviewed **425** exact numeric parameter sources (425 occurrences). The original queue has **10,222 accepted / 9,535 remaining**, including 97 format holds. See `reports/v155-review-batch244-coverage.json`.
- Independent comparisons found exactly 88, 85, 87, 79 and 86 staged line changes in the five batches, preserving numeric parameters. All 382 TGame originals round-tripped during packing; all 221 TGame and four copied Engine packed outputs were decoded and hash-checked. **154/154 tests pass.** The private package is `local/v155-f4-private-packed-batch244-20261130/`, uninstalled and not gameplay tested.

## Batches 245–249 — numeric parameter comments (30 November 2026)

- Reviewed **459** exact numeric parameter sources (459 occurrences). The original queue has **10,681 accepted / 9,076 remaining**, including 97 format holds. See `reports/v155-review-batch249-coverage.json`.
- Independent comparisons found exactly 99, 94, 93, 81 and 92 staged line changes in the five batches, preserving numeric parameters. All 382 TGame originals round-tripped during packing; all 222 TGame and four copied Engine packed outputs were decoded and hash-checked. **154/154 tests pass.** The private package is `local/v155-f4-private-packed-batch249-20261130/`, uninstalled and not gameplay tested.

## Batches 250–255 — numeric parameter comments (30 November 2026)

- Reviewed **528** exact numeric parameter sources (528 occurrences). The original queue has **11,209 accepted / 8,548 remaining**, including 97 format holds. See `reports/v155-review-batch255-coverage.json`.
- Independent comparisons found exactly 96, 78, 87, 99, 83 and 85 staged line changes in the six batches, preserving numeric parameters. All 382 TGame originals round-tripped during packing; all 223 TGame and four copied Engine packed outputs were decoded and hash-checked. **154/154 tests pass.** The private package is `local/v155-f4-private-packed-batch255-20261130/`, uninstalled and not gameplay tested.

## Batches 256–259 — numeric parameter comments (30 November 2026)

- Reviewed **333** exact numeric parameter sources (333 occurrences). The original queue has **11,542 accepted / 8,215 remaining**, including 97 format holds. See `reports/v155-review-batch259-coverage.json`.
- Independent comparisons found exactly 80, 84, 81 and 88 staged line changes in the four batches, preserving numeric parameters. All 382 TGame originals round-tripped during packing; all 223 TGame and four copied Engine packed outputs were decoded and hash-checked. **154/154 tests pass.** The private package is `local/v155-f4-private-packed-batch259-20261130/`, uninstalled and not gameplay tested.

## Batches 260–261 — numeric parameter comments (30 November 2026)

- Reviewed **168** exact numeric parameter sources (168 occurrences). The original queue has **11,710 accepted / 8,047 remaining**, including 97 format holds. See `reports/v155-review-batch261-coverage.json`.
- Independent comparisons found exactly 81 and 87 staged line changes in the two batches, preserving numeric parameters. All 382 TGame originals round-tripped during packing; all 223 TGame and four copied Engine packed outputs were decoded and hash-checked. **154/154 tests pass.** The private package is `local/v155-f4-private-packed-batch261-20261130/`, uninstalled and not gameplay tested.

## Batches 262–264 — numeric parameter comments (30 November 2026)

- Reviewed **160** exact numeric parameter sources (160 occurrences). The original queue has **11,870 accepted / 7,887 remaining**, including 97 format holds. See `reports/v155-review-batch264-coverage.json`.
- Independent comparisons found exactly 66, 67 and 27 staged line changes in the three batches, preserving numeric parameters. All 382 TGame originals round-tripped during packing; all 223 TGame and four copied Engine packed outputs were decoded and hash-checked. **154/154 tests pass.** The private package is `local/v155-f4-private-packed-batch264-20261130/`, uninstalled and not gameplay tested.

## Batches 265–267 — numeric parameter comments (30 November 2026)

- Reviewed **109** exact numeric parameter sources. The original queue has **11,979 accepted / 7,778 remaining**, including 97 format holds. See `reports/v155-review-batch267-coverage.json`.
- Independent comparisons found exactly 33, 13 and 63 staged line changes, preserving numeric parameters. All 382 TGame originals round-tripped during packing; all 223 TGame and four Engine packed outputs were decoded and hash-checked. **154/154 tests pass.** The private package is `local/v155-f4-private-packed-batch267-20261130/`, uninstalled and not gameplay tested.

## Batch 268 — numeric parameter comments (30 November 2026)

- Reviewed **60** exact numeric parameter sources covering **120** occurrences. The original queue has **12,039 accepted / 7,718 remaining**, including 97 format holds. See `reports/v155-review-batch268-coverage.json`.
- Independent comparison against batch 267 found **120 changed lines in 14 files**, all matching the batch mappings. All **382 TGame originals** round-tripped; **223 TGame outputs** were packed and verified. Four previously verified Engine outputs and their manifest were copied and hash-matched to batch 267. **154/154 tests pass.** The private package is `local/v155-f4-private-packed-batch268-20261130/`, uninstalled and not gameplay tested.

## Batches 270–273 — numeric comments, format corrections and UI (30 November 2026)

- Reviewed **24 numeric sources** (96 occurrences) and **45 UI sources** (51 occurrences); corrected unsafe quote characters in **25 existing translations** (27 occurrences). The original queue has **12,133 accepted / 7,624 remaining**, including 72 format holds. See `reports/v155-review-batch273-coverage.json`.
- Independent comparison with batch 268 found **127 changed lines**, all matching the reviewed mappings or format corrections. All **382 TGame originals** round-tripped; **223 TGame outputs** were packed and verified. Four Engine outputs and their manifest were copied and hash-matched to batch 268. **157/157 tests pass.** The private package is `local/v155-f4-private-packed-batch273-20261130/`, uninstalled and not gameplay tested. Some reviewed UI phrases remain outside validated writer scopes.

### Binary UI read-only research (30 November 2026)

In five hash-verified v155 UI packages, an on-host research audit found 374 SwfMovie exports. Of these, 370 contained bounded uncompressed GFX movies whose top-level tag streams parsed through End; 20,814 DefineEditText bodies decoded, including 9,673 with Han in initial text. Four exports remain unexplained. `tools/gfx_readonly.py` provides a bounded movie/tag and DefineEditText reader with synthetic tests; the private package extraction audit and text remain local. This five-package sample does not cover nested sprites or other text types, and establishes neither a complete inventory nor a safe binary writer or in-game rendering.

## Batches 280–311 — numeric comments, UI and item labels (30 November 2026)

- Reviewed **647 exact sources** across **976 occurrences**: 279 numeric configuration comments, 300 UI labels, and 68 item labels. The original queue now has **12,780 accepted / 6,977 remaining**, including 72 format holds. See `reports/v155-review-batch311-coverage.json`.
- Independent staged comparison against batch 273 found **624 changed lines in 26 files**, all matching reviewed mappings. All **382 TGame originals** round-tripped; **223 TGame outputs** were packed and verified. Four Engine outputs and their manifest were copied and hash-matched to batch 273. **157/157 tests pass.** The private package is `local/v155-f4-private-packed-batch311-20261130/`, uninstalled and not gameplay tested. Some reviewed sources remain outside validated writer scopes.

## Batches 320–351 — numeric comments, UI and item labels (30 November 2026)

- Reviewed **437 exact sources** across **489 occurrences**: 255 numeric comments, 33 UI sources, and 149 item labels. The original queue now has **13,217 accepted / 6,540 remaining**, including 72 format holds. See `reports/v155-review-batch351-coverage.json`.
- Independent comparison against batch 311 found **260 changed lines in 35 files**, all matching reviewed mappings. All **382 TGame originals** round-tripped; **223 TGame outputs** were packed and verified. Four Engine outputs and their manifest were copied and hash-matched to batch 311. **157/157 tests pass.** The private package is `local/v155-f4-private-packed-batch351-20261130/`, uninstalled and not gameplay tested. Some reviewed sources remain outside validated writer scopes.

## Batches 360–391 — numeric comments and catalog labels (30 November 2026)

- Reviewed **399 exact sources** across **468 occurrences**: 183 numeric comments and 216 item labels. The original queue now has **13,616 accepted / 6,141 remaining**, including 72 format holds. See `reports/v155-review-batch391-coverage.json`.
- Independent comparison against batch 351 found **191 changed lines in 31 files**, all matching reviewed mappings. All **382 TGame originals** round-tripped; **223 TGame outputs** were packed and verified. Four Engine outputs and their manifest were copied and hash-matched to batch 351. **157/157 tests pass.** The private package is `local/v155-f4-private-packed-batch391-20261130/`, uninstalled and not gameplay tested. Some reviewed sources remain outside validated writer scopes.

## Batches 400–430 — numeric comments and catalog labels (30 November 2026)

- Reviewed **383 exact sources** across **985 occurrences**: 164 numeric comments, 198 item labels and 21 gameplay labels. The original queue now has **13,999 accepted / 5,758 remaining**, including 72 format holds. See `reports/v155-review-batch430-coverage.json`.
- Independent comparison against batch 391 found **168 changed lines in 38 files**, all matching reviewed mappings. All **382 TGame originals** round-tripped; **223 TGame outputs** were packed and verified. Four Engine outputs and their manifest were copied and hash-matched to batch 391. **157/157 tests pass.** The private package is `local/v155-f4-private-packed-batch430-20261130/`, uninstalled and not gameplay tested. Some reviewed sources remain outside validated writer scopes.

## Batches 440–471 — numeric comments and catalog labels (30 November 2026)

- Reviewed **272 exact sources** across **553 occurrences**: 146 numeric comments, 96 item labels and 30 gameplay labels. Corrected two previously reviewed hero names to match established terminology. The original queue now has **14,271 accepted / 5,486 remaining**, including 72 format holds. See `reports/v155-review-batch471-coverage.json`.
- Independent comparison against batch 430 found **149 changed lines in 27 files**, all matching reviewed mappings or terminology corrections. All **382 TGame originals** round-tripped; **223 TGame outputs** were packed and verified. Four Engine outputs and their manifest were copied and hash-matched to batch 430. **157/157 tests pass.** The private package is `local/v155-f4-private-packed-batch471-20261130/`, uninstalled and not gameplay tested. Some reviewed sources remain outside validated writer scopes.

## Batches 480–511 — gameplay names and descriptions (30 November 2026)

- Reviewed **221 exact gameplay sources** across **2,067 occurrences**. The original queue now has **14,492 accepted / 5,265 remaining**, including 72 format holds. See `reports/v155-review-batch511-coverage.json`.
- The staged manifest matches batch 471: these reviewed sources are not within current validated writer scopes. All **382 TGame originals** round-tripped; **223 TGame outputs** were packed and verified. Four Engine outputs and their manifest were copied and hash-matched to batch 471. **157/157 tests pass.** The private package is `local/v155-f4-private-packed-batch511-20261130/`, uninstalled and not gameplay tested.

## Batches 520–544 — gameplay review and mecha terminology (30 November 2026)

- Reviewed **327 exact gameplay sources** across **1,162 occurrences**. One candidate already handled by a field-specific acquisition override was excluded to preserve its safety check. Reconciled 16 mecha descriptions with the original text and established field terminology; v153 distinguishes High-Energy Jet from Power Jet while retaining v152 behavior. The original queue has **14,819 accepted / 4,938 remaining**, including 72 format holds. See `reports/v155-review-batch544-coverage.json`.
- Independent comparison against batch 511 found **222 changed lines in 33 files**, all matching reviewed mappings or reconciled field text. All **382 TGame originals** round-tripped; **224 TGame outputs** were packed and verified. Four Engine outputs and their manifest were copied and hash-matched to batch 511. **159/159 tests pass.** The private package is `local/v155-f4-private-packed-batch544-20261130/`, uninstalled and not gameplay tested. Some reviewed sources remain outside validated writer scopes.

## Batches 550–580 — gameplay review and field mapping reuse (30 November 2026)

- Reviewed **527 exact gameplay sources** across **1,024 occurrences**; 325 reuse established field-specific mappings with their origin recorded. The original queue has **15,346 accepted / 4,411 remaining**, including 72 format holds. See `reports/v155-review-batch580-coverage.json`.
- Independent comparison against batch 544 found **172 changed lines in 31 files**, all matching reviewed mappings. All **382 TGame originals** round-tripped; **224 TGame outputs** were packed and verified. Four Engine outputs and their manifest were copied and hash-matched to batch 544. **159/159 tests pass.** The private package is `local/v155-f4-private-packed-batch580-20261130/`, uninstalled and not gameplay tested. Some reviewed sources remain outside validated writer scopes.

## Batches 590–620 — gameplay review and field mapping reuse (30 November 2026)

- Reviewed **811 exact gameplay sources** across **1,291 occurrences**; 721 reuse established field-specific mappings with their origin recorded. The original queue has **16,157 accepted / 3,600 remaining**, including 72 format holds. See `reports/v155-review-batch620-coverage.json`.
- Independent comparison against batch 580 found **104 changed lines in 20 files**, all matching reviewed mappings. All **382 TGame originals** round-tripped; **224 TGame outputs** were packed and verified. Four Engine outputs and their manifest were copied and hash-matched to batch 580. **159/159 tests pass.** The private package is `local/v155-f4-private-packed-batch620-20261130/`, uninstalled and not gameplay tested. Some reviewed sources remain outside validated writer scopes.

## Batches 630–660 — gameplay names and descriptions (30 November 2026)

- Reviewed **249 exact sources** across **826 occurrences**, including reuse of previously reviewed field mappings with source provenance. The original queue has **16,406 accepted / 3,351 remaining**, including 72 format holds. See `reports/v155-review-batch660-coverage.json`.
- Independent comparison against batch 620 found **224 changed lines in 18 files**, all matching reviewed mappings. All **382 TGame originals** round-tripped; **225 TGame outputs** were packed and verified. Four Engine outputs and their manifest were copied and hash-matched to batch 620. **159/159 tests pass.** The private package is `local/v155-f4-private-packed-batch660-20261130/`, uninstalled and not gameplay tested. Some reviewed sources remain outside validated writer scopes.

## Batches 670–701 — gameplay effects and tier labels (30 November 2026)

- Reviewed **804 exact sources** across **1,349 occurrences**, including previously reviewed field-specific mappings with source provenance. The original queue has **17,210 accepted / 2,547 remaining**, including 72 format holds. This completes **5,077 additional accepted sources** from the 12,133-source checkpoint at the start of the requested 5,000-source review. See `reports/v155-review-batch701-coverage.json`.
- Independent comparison against batch 660 found **130 changed lines in 11 files**, all matching reviewed mappings. All **382 TGame originals** round-tripped; **228 TGame outputs** were packed and verified. Four Engine outputs and their manifest were copied and hash-matched to batch 660. **159/159 tests pass.** The private package is `local/v155-f4-private-packed-batch701-20261130/`, uninstalled and not gameplay tested. Some reviewed sources remain outside validated writer scopes.
- Terminology follow-up: 26 existing map names differ between the global glossary and first-win field overrides; Loading, Thirst and Domain Collapse also need context-aware comparison across previously accepted descriptions. No in-game correctness is asserted.


## Batches 710–739 — source review and threshold corrections (30 November 2026)

- Reviewed 787 additional distinct queue sources; the original queue now has **17,997 accepted / 1,760 remaining**, including 72 strict INI format holds. City and province identifiers, ambiguous text and unsupported formats were held. See `reports/v155-review-batch739-coverage.json` and `reports/v155-format-hold-threshold-audit-20261130.md`. Corrected three previously accepted inclusive-threshold translations and their applicable exact numeric approvals. Long ability descriptions received an independent second review and terminology reconciliation.
- Private staging contains **228 TGame files**, with 24 staged hashes changed from batch 701. After reconciling two exact first-win glossary expectations, the packer independently recomputed the edits, verified **382 original TGame roundtrips**, and reopened all **228 packed outputs**. Four Engine outputs and their manifest were copied and hash-checked against batch 701. The private package is `local/v155-f4-private-packed-batch739-20261130/`; it is uninstalled and not tested in game. **163 tests passed.** Some reviewed strings remain outside validated writer scopes.


## Batches 740–760 — further source review (30 November 2026)

- Reviewed **173 additional distinct sources**, including descriptions and names checked by a second reviewer. The original queue now has **18,170 accepted / 1,587 remaining**, including 72 strict INI holds. Reconciled Armament Charge and related names in earlier batches. Quoted array findings are in `reports/v155-ui-quoted-source-audit-20261130.md`; potential routing and unsupported structured fields remain held.
- The independent packer recomputed staged edits, verified **382 original TGame roundtrips**, and reopened **228 outputs**. Seven staged file hashes changed from batch 739. Four Engine outputs and their manifest were copied and hash-checked. The private, uninstalled package is `local/v155-f4-private-packed-batch760-20261130/`. **163 tests passed.** Not all reviewed strings have a validated writer, and no in-game test was performed.


## Batches 770–813 — chest, upgrade and skill display review (30 November 2026)

- Reviewed **331 additional distinct sources**, with independent checks of long descriptions and display-name batches. The original queue now has **18,501 accepted / 1,256 remaining**, including 72 strict INI holds. Potential city, map and FragmentType identifiers remain held. Known map-name inconsistencies still need contextual reconciliation. `reports/v155-review-batch813-coverage.json` records the count. Reviewed UpgradeItemManager labels do not automatically enter its field-specific writer; in particular, batch 800 fields lack matching existing ID+source overrides and seven share IDs with differently named records.
- The independent packer recomputed staged edits, verified **382 original TGame roundtrips**, and reopened **229 packed outputs**. Four staged file hashes changed from batch 760. Four Engine outputs and their manifest were copied and hash-checked. The private package is `local/v155-f4-private-packed-batch813-20261130/`, uninstalled and untested in game. **163 tests passed.** Accepted strings outside validated writer scopes are not staged.


## Batches 820–833 — skills and contextual item labels (30 November 2026)

- Reviewed **80 more exact sources**, including skill titles and chest labels, independently checked for meaning and context. The original queue has **18,581 accepted / 1,176 remaining**, including 72 strict INI holds; see `reports/v155-review-batch833-coverage.json`. Item-library IDs support the contextual Bone-Eater Wakizashi name in batch 833. The remaining queue includes potential location/map/fragment identifiers, unsupported quoted fields and unresolved names; not every remaining entry has been fully investigated.
- The packer recomputed staged edits, verified **382 original TGame roundtrips**, and reopened **229 TGame outputs**. Five staged hashes changed from batch 813. Four Engine outputs and their manifest were copied and hash-checked. Private package: `local/v155-f4-private-packed-batch833-20261130/`; uninstalled and not tested in game. **163 tests passed.** Some accepted strings remain outside validated writer scopes.


## Batch 834 — partial review (9 December 2026)

- Accepted one exact source, `局` → `match`, in the task-unit context; 39 initial entries are held for the reasons in `reports/v155-review-batch834-holds.md`. Coverage is **18,582 accepted / 1,175 remaining**, including 72 strict-format holds. Not all remaining strings have been reviewed.
- Catalog tests passed (15/15). The full suite ran 163 tests with one failure: `test_full_machine_draft_delivered_but_not_active_glossary` enumerates reviewed batches only through 833 and does not recognize batch 834. Resolve this test maintenance issue before claiming a passing suite or pushing the final result. No client files were changed.

The offline test now recognizes later UI review batches only when their provenance and summary agree with the reviewed mappings; the 14 offline tests pass. A complete suite rerun is still required.


## Batches 835–841 — partial review

- Batches 834–841 considered 320 original queue sources: 10 accepted and 310 held. The coverage is **18,591 accepted / 1,166 remaining**; 856 of those remain unreviewed, including all 72 strict-format holds. See `reports/v155-remaining-holds-20261209.md` for reviewed holds. The next unreviewed entry follows the final batch 841 hold in original queue order.
- Nine accepted reward names reuse the existing Holy Light and Holy Punishment item terminology. Map-name differences and Loading/Thirst/Domain Collapse remain unresolved; no overall reconciliation is claimed. No client files were modified. Full suite: **163 tests passed**.


## Further partial review — batches 842–843

- Accepted four additional sources; coverage is **18,595 accepted / 1,162 remaining**. Recorded 37 additional contextual holds and 388 city or FragmentType identifier holds. Overall 735 are reviewed holds and 427 are unreviewed, including all 72 strict-format holds. See `reports/v155-remaining-holds-20261209.md`.
- Full test suite: **163 passed**. Map-name reconciliation and the remaining source review are unfinished. No client files were modified.


## Final source review and remaining safety holds (9 December 2026)

- Reviewed all **1,176** sources outstanding at batch 833. Of these, **214** are active, **53** more are accepted without a validated writer, and **909** are held, including **40 strict-format holds**. Coverage remains **18,795 accepted / 962 remaining** because it counts the 53 report-only pairs as remaining. The 32 cleared strict holds retain exact numeric and token equivalence; their original and revised wording is recorded in `reports/v155-strict-format-resolved-20261209.json`. All remaining sources, locations and needed evidence are in `reports/v155-remaining-holds-20261209.md`; 15 possible player-like handles are hashed to keep them private.
- Across ability titles, colored tiers and descriptions, standardized **Loading**, **Thirst** and **Domain Collapse**. The 26 global/first-win map differences remain blocked on proof that original v155 map-string consumers treat the relevant values as display-only. Preferred terms and field-level evidence are in `reports/v155-map-and-ability-terminology-20261209.md`; no potentially identifying map fields were altered.
- Of 235 newly reviewed source pairs, 161 have no identified validated writer (including all 53 report-only pairs), 54 may have an existing field writer but were not registered with it, and 20 are simple INI sources. `reports/v155-accepted-writer-status-20261209.json` lists each status. No client files were staged, packed or installed. The full test suite passed **166/166**, including the 163 pre-existing tests; no in-game validation is claimed.


## Further held-label review — batch 855

- Accepted seven more exact source labels after checking their original records and catalog context. Coverage is **18,802 accepted / 955 remaining**, including 53 accepted report-only pairs; **902** remain held, including 40 strict-format holds. The original v155 script consumers needed to prove the map-mapping fields display-only were not found in the local translation exports. See the updated holds and terminology reports.
- The new labels are recorded in `reports/v155-accepted-writer-status-20261209.json`; all **166 tests passed**. No client files were staged or modified.


## Catalog evidence follow-up — batch 856

- Accepted three Night Hunter reward names after checking all 12 occurrences against their original item IDs and the established item glossary. Coverage is **18,805 accepted / 952 remaining**, including 53 accepted report-only pairs; **899** remain held. No validated writer was established for these chest fields.
