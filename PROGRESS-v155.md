# v155 migration status — 2026-11-27

## Completed

- The existing annotated v154-final tag resolves to 4334931 locally and on origin.
- All 175 original translation-tree files retained byte-for-byte.
- 110 historical Python scripts retired from the migration branch, preserved in the tag.
- 37,639 unique phrases consolidated. 2,867 historical conflicts recorded.
- 313 contextual candidates recovered from the original main tree.
- 18 supplemental mapping/audit files recovered from unmerged Git branches. 142 additional CHT records, 141 unique file/section/key/source selectors, zero conflicting target translations for those selectors.
- 127 outer-whitespace-only fixes applied with provenance. Latest structural validation flags 1,821 glossary phrases; 35,818 pass. Passing structural validation does not prove translation accuracy.
- 818 v155 files inventoried and verified by SHA-256: 390 F4 containers, 428 binary UI resources, zero plain INI/localization files in scope. No hash mismatches during the independent Windows recheck.
- Standard-library scanner, simple plaintext INI extraction, exact phrase diff, staging, backup/apply/restore for plaintext-only export trees, candidate binding review.
- 19 synthetic and historical-data regression tests pass.
- Plain JSON exchange translation supports exact source mappings, reviewed overrides, content validation and an untranslated/review-only report. 37,134 glossary entries pass content checks; 505 require content review. Of the content-valid entries, 1,316 still fail strict INI serialization checks.
- Migration branch published to origin; main remains unchanged pending full format coverage and QA.

## Not complete

- A supported plaintext export from the actual v155 client is not available in the checked translation workspace or the inspected Windows translation-output directories.
- No v155 source strings were extracted from F4 containers or binary UI assets.
- The 141 supplemental localization selectors all target F4 containers. They remain historical candidates, not active overrides.
- Structured compound records and binary UI assets are not processed by the simple plaintext parser; unsupported records are reported.
- No in-game validation, live-client patch, v155 release tag or merge to main.

## Resume

Supply a supported plaintext localization export or JSON exchange catalog from v155, outside the live game installation. Scan it using a separate manifest, run the exact-match candidate audit, then use the diff to review untranslated phrases. Keep the actual client unchanged until an appropriate supported installation method and the owner's explicit apply approval are available.

The original handoff is unchanged. This progress report records completed work and outstanding limitations rather than marking the translation itself complete.
