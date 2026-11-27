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
- 34 synthetic, encryption-fixture, and historical-data regression tests pass.
- Plain JSON exchange translation supports exact source mappings, reviewed overrides, content validation and an untranslated/review-only report. 37,483 glossary entries pass strict content checks; 295 exact pairs have reviewed numeric equivalences; 19 remain flagged. The 158 newly reviewed v155 mappings all pass strict INI validation.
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

## Not complete

- 19,757 unique TGame review entries still lack complete, accepted English mappings or fail strict format requirements. This is the actual new localization queue, not an inferred historical glossary percentage.
- Eight original F4 containers fail decoder integrity checks; two decoded files are not strict plaintext. No guesses or lossy rewrites are used for them.
- Structured compound records and 428 binary UI assets are not rewritten; safe support needs format-specific handling and tests.
- Isolated F4 re-encoding works for validated, simple INI replacements only; no Windows client deployment or gameplay test is approved. No in-game visual verification, Windows client patch, v155 release tag or merge to main.

## Resume

Continue translating source strings in the private deduplicated
local/v155-f4-plaintext-complete/TGame-ui-review-queue-final.json,
then the gameplay/item queue. Preserve exact Chinese source keys and formatting;
validate each reviewed translation against the original exported value. Use
tools/nzqq_tr.py diff and read-only staging for checks.

The private encrypted staging set is available for a future controlled
integration test, but not installed. Only after explicit owner approval and a
verified backup/restore plan should any live client files be changed.
Never bypass client integrity or anti-cheat protections.

The original handoff remains the scope and safety reference.
