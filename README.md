# Ni Zhan English translations

A version-independent, exact-source Chinese-to-English translation repository. Original v154 mappings, patch records and historical documentation are preserved in archive/v154; the annotated v154-final tag preserves the original tools and entire repository state.

## Data layout

- glossary/: reusable exact-source translations, separated into catalog, items and UI.
- overrides/bindings.json: explicit file/section/key/occurrence/source selectors. Overrides take precedence.
- overrides/review-candidates.json: historical context-dependent UI proposals; not automatically applied.
- overrides/localization-candidates.json: supplemental v141-v151 CHT candidates, keyed by exact file, section, key and original phrase; never activated automatically.
- versions/vNNN/manifest.json: generated resource inventories containing only paths, sizes, format labels and SHA-256 hashes.
- reports/: migration conflicts, format review and inventory summaries.
- tools/nzqq_tr.py: unified CLI, using the Python standard library (Python 3.10+).
- tools/nzqq_decrypt_f4_ini.py: preserved standalone read-only F4 INI exporter; not invoked automatically by nzqq_tr.py.
- archive/v154/: immutable historical data and documentation. Do not edit or regenerate from this directory in everyday workflows.
- archive/v154-supplemental/: mapping-only records from unmerged historical translation branches; pinned source commits and hashes in reports/supplemental-history.json.

## Inventory a version

Run the scanner on the machine holding the installed client. This is read-only:

    python tools/nzqq_tr.py scan --game-dir "<TGame directory>" --version v155
    python tools/nzqq_tr.py verify --game-dir "<TGame directory>" --version v155

The manifest covers Config, Localization and CookedPC/UI resources matching supported inventory extensions. Binary UI labels are based on extensions; inventory is not a structural parser. F4 container identification uses its observed header. Never infer codec compatibility from a header.

## Translate a plaintext JSON localization exchange

If the localization exporter provides text separately from the installed assets, convert it to an exchange document:

    {"version":"v155","entries":[{"id":"ui.cancel","source":"取消"}]}

An entry can optionally supply all four context fields: file, section, key and occurrence. Entry IDs must be unique. Historical candidates that differ from the general glossary are reported for review, never silently adopted.

    python tools/nzqq_tr.py catalog --input local/v155-source.json --version v155 --output local/v155-translated.json
    python tools/nzqq_tr.py catalog --input local/v155-source.json --version v155 --output local/v155-todo.json --todo-only

The results distinguish covered, missing, review, review_historical_context and not_chinese rows. The JSON exchange recognizes exact reviewed numeric equivalences in overrides/content-reviewed-numbers.json (for example, translated dates and Chinese numerals); approval is limited to the exact source and English pair and does not relax the INI writer. Literal percent signs and named and positional format tokens are checked. A recognized ItemText-only JSON list may be accepted only when every non-label field and its original serialized structure remain unchanged. Only covered rows receive an English value; flagged rows carry suggestions for review. Reviewed numeric equivalences carry an explicit validation marker. Unresolved context-dependent strings are documented in reports/catalog-context-holds.json, with the evidence required before acceptance. These are not automatically translated. Input SHA-256 is recorded. No resource container is rewritten. Keep exchanged source strings and resulting working documents outside Git.

## Verified F4 exporter (read-only v155 Linux copy)

The preserved tools/nzqq_decrypt_f4_ini.py is a byte-for-byte copy of the
prior local utility from af decrypt. Its F4 reader uses a fixed game key,
AES-128 and zlib: removing the four F4 header bytes alone does **not** produce
text. The original utility exports individual .ini files only. A separate
tools/export_f4_localizations.py wrapper also handles .cht, .int, and .loc
inside Config/ and Localization/. It verifies the original TGame hashes
against versions/v155/manifest.json, decodes to a separate directory,
verifies written bytes and records malformed F4 inputs. **Neither tool
writes to the client installation.**

For a fresh export on the Linux server, choose a *new empty* private
destination; /local/ is Git-ignored:

    SRC="/mnt/media/NiZhan155Version/逆战"
    OUT="local/v155-export-new"
    python tools/export_f4_localizations.py --source "$SRC/TGame" --output "$OUT/TGame" --reference-manifest versions/v155/manifest.json
    python tools/export_f4_localizations.py --source "$SRC/Engine" --output "$OUT/Engine" --reference-manifest versions/v155/engine-f4-source-manifest.json

The standalone exporter writes beside the script unless --output is given.
Always specify a private destination and never commit decrypted contents.

Scan the **separate plaintext export** instead of the protected source:

    python tools/nzqq_tr.py scan --game-dir "$OUT/TGame" --version v155 --manifest "$OUT/TGame-manifest.json"
    python tools/nzqq_tr.py verify --game-dir "$OUT/TGame" --version v155 --manifest "$OUT/TGame-manifest.json"
    python tools/nzqq_tr.py extract --game-dir "$OUT/TGame" --version v155 --manifest "$OUT/TGame-manifest.json" --output "$OUT/TGame-extracted.json"
    python tools/nzqq_tr.py diff --game-dir "$OUT/TGame" --version v155 --manifest "$OUT/TGame-manifest.json" --output "$OUT/TGame-diff.json"

To find Chinese text inside compound item and gameplay records without
guessing at a writer, build a **read-only field inventory** and
deduplicated review queue:

    python tools/audit_structured_strings.py --export-root "$OUT/TGame" --extracted "$OUT/TGame-extracted.json" --output "$OUT/TGame-structured-candidates.json"
    python tools/build_v155_review_queue.py --simple "$OUT/TGame-extracted.json" --structured "$OUT/TGame-structured-candidates.json" --output "$OUT/TGame-review-queue.json" --ui-output "$OUT/TGame-ui-review-queue.json"

An eligible subset of simple INI values can be staged separately. An opt-in
writer also handles two reviewed text fields in one exact mission-record
schema; all other compound structures, unknown encodings and binary UI assets
remain untouched. A candidate-only suggestion is not approval to replace it.

Use `stage --reviewed-all` to enable every currently reviewed structured field
scope with one switch. The explicit switches remain available to reproduce
older staged modes. This affects private staging only.

## Verified private F4 re-encoding (not installed)

The separate tools/nzqq_f4_codec.py implements deterministic F4 encoding
with the original size prefix, zlib level 6, zero block padding, and AES-128.
All **405 successfully decoded source files** (382 TGame, 23 Engine)
re-encoded byte-for-byte identically. The original preserved decoder remains
unchanged.

Reviewed simple INI replacements and the explicitly enabled mission-field
stage can be packed by
tools/pack_private_f4.py. It verifies all source/export/staging hashes,
recomputes each plaintext edit from the accepted glossary, confirms the
unchanged source F4 roundtrip, and reopens each private encrypted output.
The output must be a *new empty directory*, not the game installation. The
private encoding command currently requires OpenSSL on Linux/macOS.

The opt-in `--reviewed-talent-fields` stage additionally translates only the
approved `nTalentDescription` values in the observed `TGMassacreTalentList`
schema. It requires the preceding mission, rank, skill, extra mission, and pet
options. The packer reproduces this as structured mode `reviewed_ui_fields_v7`;
the default stage and prior structured modes remain unchanged.
The additional `--reviewed-more-talent-fields` option selects the separately
reviewed batch 50 allowlist and structured mode `reviewed_ui_fields_v8`.
`--reviewed-trap-fields` adds approved trap upgrade descriptions in the two
observed `TGATDGrowSystemDataArray` layouts as structured mode
`reviewed_ui_fields_v9`.
`--reviewed-more-trap-fields` adds separately approved descriptions and names
for those layouts under structured mode `reviewed_ui_fields_v10`.
`--reviewed-extra-mission-fields` adds the batch 53 mission allowlist as
structured mode `reviewed_ui_fields_v11`.
`--reviewed-season-fields` adds approved season task descriptions as mode
`reviewed_ui_fields_v12`, preserving their `valueN` substitution identifiers.
`--reviewed-more-season-fields` adds a separate allowlist of existing reviewed
season descriptions as mode `reviewed_ui_fields_v13`.
`--reviewed-extra-talent-fields` adds further approved talent descriptions as
mode `reviewed_ui_fields_v14`.
`--reviewed-extra-trap-fields` adds existing reviewed trap names and
descriptions as mode `reviewed_ui_fields_v15`.
`--reviewed-latest-mission-fields` adds existing reviewed mission text as mode
`reviewed_ui_fields_v16`.
`--reviewed-extra-skill-fields` adds existing reviewed skill and pet descriptions
as mode `reviewed_ui_fields_v17`.
`--reviewed-latest-skill-fields` adds the batch 60 description allowlist as mode
`reviewed_ui_fields_v18`.
`--reviewed-item-fields` adds exact v154-reviewed item names and descriptions
in recognized `ItemDatas` layouts as mode `reviewed_ui_fields_v19`. It changes
only `ItemChineseName` and `Description`; identifiers and other fields remain
intact. `--reviewed-all` selects this mode as well.
`--reviewed-more-item-fields` adds reviewed v155 item names as mode
`reviewed_ui_fields_v20` and is included in `--reviewed-all`.
`--reviewed-context-item-fields` adds exact v154 item-specific names that differ
from general glossary meanings as mode `reviewed_ui_fields_v21`.
`--reviewed-extra-item-fields` adds further matching reviewed item names and
descriptions as mode `reviewed_ui_fields_v22`.
`--reviewed-latest-item-fields` adds reviewed v155 item descriptions as mode
`reviewed_ui_fields_v23`.
`--reviewed-next-item-fields` adds batch 66 descriptions as mode
`reviewed_ui_fields_v24`.
`--reviewed-next-item-names` adds batch 67 names as mode
`reviewed_ui_fields_v25`.
`--reviewed-more-item-names` adds batch 68 names as mode
`reviewed_ui_fields_v26`.
`--reviewed-more-item-descriptions` adds batch 69 descriptions as mode
`reviewed_ui_fields_v27`.
`--reviewed-latest-item-descriptions` adds batch 70 descriptions as mode
`reviewed_ui_fields_v28`.
`--reviewed-rank-reward-fields` adds the reviewed rank reward messages as
`reviewed_ui_fields_v29`.
`--reviewed-extra-item-descriptions` adds batch 73 descriptions as mode
`reviewed_ui_fields_v30`.
`--reviewed-final-item-descriptions` adds batch 74 descriptions as mode
`reviewed_ui_fields_v31`.
`--reviewed-shield-help-fields` adds reviewed elemental shield help as mode
`reviewed_ui_fields_v32`.
`--reviewed-additional-item-descriptions` adds batch 77 descriptions as mode
`reviewed_ui_fields_v33`.
`--reviewed-later-item-descriptions` adds batch 78 descriptions as mode
`reviewed_ui_fields_v34`.
`--reviewed-next-item-descriptions` adds batch 79 descriptions as mode
`reviewed_ui_fields_v35`.
`--reviewed-supplemental-item-descriptions` adds batch 80 descriptions as mode
`reviewed_ui_fields_v36`.
`--reviewed-further-item-descriptions` adds batch 81 descriptions as mode
`reviewed_ui_fields_v37`.
`--reviewed-card-display-fields` adds reviewed main-city card text as mode
`reviewed_ui_fields_v38`.
`--reviewed-season-store-fields` adds reviewed season-store descriptions as
`reviewed_ui_fields_v39`.
`--reviewed-commodity-descriptions` adds reviewed commodity descriptions as
`reviewed_ui_fields_v40`.
`--reviewed-item-labels` adds reviewed mode and experience labels as
`reviewed_ui_fields_v41`.
`--reviewed-commodity-names` adds reviewed commodity names as
`reviewed_ui_fields_v42`.
`--reviewed-ranked-core-text` adds reviewed ranked mission and core stat text
as `reviewed_ui_fields_v43`.
`--reviewed-pet-skill-descriptions` adds reviewed pet skills as
`reviewed_ui_fields_v44`.
`--reviewed-favor-descriptions` adds reviewed favor-reward descriptions as
`reviewed_ui_fields_v45`.
`--reviewed-hero-skill-descriptions` adds reviewed hero and device skills as
`reviewed_ui_fields_v46`.

Once the plaintext staging tree has been generated separately:

    python tools/pack_private_f4.py --source-root "$SRC/TGame" --export-root "$OUT/TGame" --staged-root local/v155-staged/TGame --reference-manifest versions/v155/manifest.json --output-root local/v155-private-F4/TGame --verify-all-originals

The actual verified private output on the Linux server is under
local/v155-f4-private-packed-reviewed-full-20261127/, with 137 TGame files and four
Engine files. These files have **NOT** been installed or gameplay-tested.
The packer neither writes nor attempts to apply to a Windows client.
Do not treat this test package as a release or as proof that an updated
live client will accept modified localization files.

## v155 source-to-English drafts: all 19,757 queued entries

**Complete first-pass drafts, not complete production-quality translation.**
The 2026-11-27 v155 source audit produced 19,757 distinct Chinese source
strings needing new translations or existing-mapping reviews. All 19,757
have a Chinese-to-English **machine-draft candidate** in:

- drafts/v155-offline-mt-candidates.json — **all 19,757 source/draft pairs**,
  with a state for each. This is mapping-only, not a decrypted game file.
- drafts/v155-machine-structural-preview.json — 17,904 exact phrase pairs
  that pass placeholder, value, and basic INI formatting checks, **not**
  semantic translation QA. **This file is deliberately outside glossary/**,
  so the game staging commands cannot adopt unreviewed machine English.
- drafts/v155-mt-anomalies.json — 303 machine-draft source/target pairs with
  additional semantic-risk signals, such as several distinct Chinese sources
  collapsing to the same English text.
- reports/v155-offline-mt-status.json and reports/v155-mt-quality.json —
  machine/model fingerprints, counts, structural review failures and other
  metadata without game asset dumps.

The first pass used an **offline Argos Chinese-English v1.9 model** and
CTranslate2, with a second pass to preserve numeric values and ASCII
identifiers. The model binaries and intermediate source segments live in
ignored local/ and are **not published**. Reproducible scripts:
tools/v155_offline_draft.py, tools/reassemble_v155_offline.py,
tools/v155_mt_fallback.py, tools/promote_v155_machine_draft.py, and
tools/audit_v155_machine_quality.py. These tools do not contact a remote
translation API or modify the installed game.

The *latest* source review has 941 entries covered by accepted glossary
mappings, 17,904 additional **structurally valid machine drafts**, and 912
held for formatting or existing-mapping review. Importantly, **a structurally
valid translation may still be nonsense or mistranslate a proper name**.
For example, the model confused some game terms and item names in spot
checks. The 17,904 preview values are **not human reviewed and not
approved for game installation**.

As an additional **machine-draft-only** refinement,
tools/v155_domain_terms.py uses exact Chinese source terms to revise 1,879
candidates involving such game words as damage, fragments, Apocalypse,
Hunting Grounds and Clan. The mapping-only delta is in
drafts/v155-domain-terms-deltas.json and its metadata is in
reports/v155-domain-terms.json. This does **not** change active glossary
translations or claim that those 1,879 candidates have passed semantic QA.
The complete adjusted draft remains private in
local/v155-offline-mt/candidates-domain-normalized.json.

A separate private NLLB-200 Distilled 600M model (INT8 CTranslate2) was
used to independently cross-check **2,772 UI/localization source strings**.
It is a noncommercial-licensed model (CC-BY-NC-4.0), and neither its weights
nor its generated candidate translations are committed to this repository.
The comparison script tools/v155_dual_draft_review.py found **2,087 pairs
where both models preserve strict text structure**, but only 99 identical
English outputs and 644 cases with low wording similarity. Model agreement
is not human validation; these outputs remain private in
local/v155-offline-nllb/. See reports/v155-dual-mt-ui-audit.json for aggregate
source-hash and difference counts. To repeat the process, use the
tools/v155_nllb_private_draft.py checkpointed offline runner with a separately
obtained compatible model, then tools/reassemble_v155_offline.py with
--model-name and tools/v155_dual_draft_review.py.

Accepted, source-exact reviewed mappings remain in glossary/v155-reviewed.json
and glossary/v155-composed-*.json. There are 343 directly reviewed new
phrases and 756 conservative rules generated from already-reviewed item
names (durations, levels, skin cards, fragments). Those additions reduce
the outstanding **accepted-translation review queue to 18,816 unique**
entries, including 280 existing historical translations that fail strict
INI checks. This is distinct from the first-pass machine-draft count.

The **earlier** reviewed-only, isolated F4 stage was stored at:
local/v155-f4-private-packed-reviewed-full-20261127/. It contains 137
TGame files with 30,341 safe simple INI replacements, plus four Engine
files with 112 replacements. The original protected game installation and
source files remain unchanged. No binary UI or compound record patching.

To review source phrases by UI priority, start with the private
local/v155-reviewed-full-20261127/TGame-ui-review-queue.json.
Do not move machine draft files into glossary/ or distribute them as a
finished English client without semantic and in-game visual verification.

Earlier batch notes are preserved in [v155 review history](docs/v155-review-history.md);
current work and verification are recorded in [PROGRESS-v155.md](PROGRESS-v155.md).

## Translate authorized plaintext exports

For a separate tree of legitimately exported plaintext localization resources:

    python tools/nzqq_tr.py scan --game-dir "<export tree>" --version v155 --manifest local/export-manifest.json
    python tools/nzqq_tr.py extract --game-dir "<export tree>" --version v155 --manifest local/export-manifest.json --output local/extracted.json
    python tools/nzqq_tr.py diff --game-dir "<export tree>" --version v155 --manifest local/export-manifest.json --output local/todo.json
    python tools/nzqq_tr.py stage --game-dir "<export tree>" --version v155 --manifest local/export-manifest.json --output local/staged

Simple INI and localization values are processed losslessly, preserving encoding/BOM, line endings, key syntax, and surrounding whitespace. Ambiguous compound fields are not changed. Format tokens and number sequences must match exactly. Uncovered or flagged phrases require review. The diff includes an explicit skipped-resource list; an empty todo list is not evidence of complete coverage if files were skipped.

To audit historical localization candidates against a newer plaintext export (this writes a review report, not active overrides):

    python tools/bind_candidates.py --export-dir "<export tree>" --version v155 --manifest local/export-manifest.json --output local/candidate-bindings.json

Candidates must match exactly one record and retain the formatting tokens. Review proposed bindings before adding any to overrides/bindings.json. Historical records were not necessarily accepted in-game.

For an explicitly approved plaintext-only export tree, apply/restore support verified backups and hash checks. Do not use these operations to alter a live game client:

    python tools/nzqq_tr.py apply --game-dir "<export tree>" --version v155 --manifest local/export-manifest.json --backup-dir backups/export-v155 --approve-plaintext-export
    python tools/nzqq_tr.py verify --game-dir "<export tree>" --version v155 --manifest local/export-manifest.json --backup-dir backups/export-v155
    python tools/nzqq_tr.py restore --game-dir "<export tree>" --version v155 --backup-dir backups/export-v155 --approve-plaintext-export

Test the workflow with synthetic fixtures:

    python -m unittest discover -s tests -v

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
