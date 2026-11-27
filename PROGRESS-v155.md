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
- 26 synthetic and historical-data regression tests pass.
- Plain JSON exchange translation supports exact source mappings, reviewed overrides, content validation and an untranslated/review-only report. 37,325 glossary entries pass strict content checks; 295 exact pairs have reviewed numeric equivalences; 19 remain flagged. Of the strict content passes, 1,362 still fail strict INI serialization checks.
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

- All 37,639 historical mapping keys passed through one synthetic JSON exchange: 37,620 covered and 19 correctly withheld. Output identifiers, source text, exact English values and numeric-review markers were checked individually.
- Recovered and hash-verified historical mapping-file provenance for all 19 holds. The v143 HUD audit identifies one as Localization/CHT/utgame.cht, TGHUD.KickHelpString, but the historical record is explicitly pending client visual QA.
- Rechecked the Linux translation workspace and Windows translation-output directories. No newly available v155 plaintext localization export was found.
- The offline regression suite is complete for the current supported exchange scope. Actual v155 extraction remains dependent on a supported source export.

## Not complete

- A supported plaintext export from the actual v155 client is not available in the checked translation workspace or the inspected Windows translation-output directories.
- No v155 source strings were extracted from F4 containers or binary UI assets.
- The 141 supplemental localization selectors all target F4 containers. They remain historical candidates, not active overrides.
- Structured compound records and binary UI assets are not processed by the simple plaintext parser; unsupported records are reported.
- No in-game validation, live-client patch, v155 release tag or merge to main.

## Resume

Supply a supported plaintext localization export or JSON exchange catalog from v155, outside the live game installation. Scan it using a separate manifest, run the exact-match candidate audit, then use the diff to review untranslated phrases. Keep the actual client unchanged until an appropriate supported installation method and the owner's explicit apply approval are available.

The original handoff is unchanged. This progress report records completed work and outstanding limitations rather than marking the translation itself complete.
