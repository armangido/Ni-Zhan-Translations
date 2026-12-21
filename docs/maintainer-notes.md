# Maintainer notes (former README)

The detailed tool and pipeline notes that used to live in the README, kept here unchanged for reference. Players do not need any of this; see [PLAYERS.md](../PLAYERS.md).

Mostly AI translated and coded, so there might be inaccuracy in translations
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
`--reviewed-more-commodity-descriptions` adds reviewed battle-pass and voucher
text as `reviewed_ui_fields_v47`.
`--reviewed-guard-skill-descriptions` adds reviewed guard skills as
`reviewed_ui_fields_v48`.
`--reviewed-more-core-stats` adds reviewed core stat labels as
`reviewed_ui_fields_v49`.
`--reviewed-more-season-store-descriptions` adds reviewed season-store text
as `reviewed_ui_fields_v50`.
`--reviewed-extra-season-store-descriptions` adds further season-store text
as `reviewed_ui_fields_v51`.
`--reviewed-latest-season-store-descriptions` adds further reviewed store text
as `reviewed_ui_fields_v52`.
`--reviewed-next-season-store-descriptions` adds further season-store text
as `reviewed_ui_fields_v53`.
`--reviewed-more-item-mappings` adds further reviewed item names and descriptions
as `reviewed_ui_fields_v54`.
`--reviewed-context-item-descriptions` adds context-specific item descriptions
as `reviewed_ui_fields_v55`.
`--reviewed-latest-item-names` adds the remaining reviewed item names as
`reviewed_ui_fields_v56`.
`--reviewed-more-commodity-names` adds reviewed commodity names as
`reviewed_ui_fields_v57`.
`--reviewed-extra-commodity-descriptions` adds reviewed commodity text as
`reviewed_ui_fields_v58`.
`--reviewed-extra-commodity-names` adds reviewed commodity names as
`reviewed_ui_fields_v59`.
`--reviewed-latest-commodity-names` adds reviewed commodity names as
`reviewed_ui_fields_v60`.
`--reviewed-context-commodity-names` adds context-specific commodity names as
`reviewed_ui_fields_v61`.
`--reviewed-commodity-text` adds reviewed commodity descriptions as
`reviewed_ui_fields_v62`.
`--reviewed-next-commodity-text` adds reviewed commodity descriptions as
`reviewed_ui_fields_v63`.
`--reviewed-legacy-commodity-text` adds reviewed commodity descriptions as
`reviewed_ui_fields_v64`.
`--reviewed-further-commodity-text` adds reviewed commodity descriptions as
`reviewed_ui_fields_v65`.
`--reviewed-checked-commodity-text` adds reviewed commodity descriptions as
`reviewed_ui_fields_v66`.
`--reviewed-extra-review-commodity-text` adds reviewed commodity descriptions as
`reviewed_ui_fields_v67`.
`--reviewed-final-review-commodity-text` adds reviewed commodity descriptions as
`reviewed_ui_fields_v68`.
`--reviewed-context-review-commodity-text` adds context-corrected commodity descriptions as
`reviewed_ui_fields_v69`.
`--reviewed-consistent-review-commodity-text` adds consistent commodity descriptions as
`reviewed_ui_fields_v70`.
`--reviewed-refined-review-commodity-text` adds refined commodity descriptions as
`reviewed_ui_fields_v71`.
`--reviewed-format-review-commodity-text` adds format-correct commodity descriptions as
`reviewed_ui_fields_v72`.
`--reviewed-restored-review-commodity-text` adds restored commodity descriptions as
`reviewed_ui_fields_v73`.
`--reviewed-complete-review-commodity-text` adds the remaining reviewed commodity descriptions as
`reviewed_ui_fields_v74`.
`--reviewed-weapon-skin-fields` reuses reviewed item translations for strictly validated weapon-skin display fields as
`reviewed_ui_fields_v75`.
`--reviewed-extra-skin-fields` adds more reviewed skin names and descriptions as
`reviewed_ui_fields_v76`.
`--reviewed-final-skin-fields` adds the remaining reviewed skin descriptions as
`reviewed_ui_fields_v77`.
`--reviewed-commodity-acquisition` adds reviewed acquisition instructions as
`reviewed_ui_fields_v78`.
`--reviewed-more-commodity-acquisition` adds more reviewed acquisition instructions as
`reviewed_ui_fields_v79`.
`--reviewed-further-commodity-acquisition` adds more reviewed acquisition instructions as
`reviewed_ui_fields_v80`.
`--reviewed-final-commodity-acquisition` adds the remaining reviewed acquisition instructions as
`reviewed_ui_fields_v81`.
`--reviewed-season-entries` adds reviewed season-entry descriptions as
`reviewed_ui_fields_v82`.
`--reviewed-more-season-entries` adds remaining reviewed season-entry descriptions as
`reviewed_ui_fields_v83`.
`--reviewed-collection-hints` adds reviewed collection hints as
`reviewed_ui_fields_v84`.
`--reviewed-fragment-hints` adds reviewed fragment-reward hints as
`reviewed_ui_fields_v85`.
`--reviewed-mecha-chip-descriptions` adds reviewed armor-chip descriptions as
`reviewed_ui_fields_v86`.
`--reviewed-more-mecha-chip-descriptions` adds remaining reviewed armor-chip descriptions as
`reviewed_ui_fields_v87`.
`--reviewed-mecha-chip-stats` adds reviewed armor-chip stat labels as
`reviewed_ui_fields_v88`.
`--reviewed-more-mecha-chip-stats` adds more reviewed armor-chip stat labels as
`reviewed_ui_fields_v89`.
`--reviewed-mecha-chip-names` reuses reviewed item names for armor chips as
`reviewed_ui_fields_v90`.
`--reviewed-season-book` adds reviewed nested season-book descriptions as
`reviewed_ui_fields_v91`.
`--reviewed-season-book-names` adds reviewed nested season-book display names as
`reviewed_ui_fields_v92`.
`--reviewed-mecha-word-labels` adds reviewed armor-chip reference labels as
`reviewed_ui_fields_v93`.
`--reviewed-mecha-word-descriptions` adds reviewed armor-chip reference explanations as
`reviewed_ui_fields_v94`.
`--reviewed-tactics-descriptions` adds reviewed tactical-card descriptions as
`reviewed_ui_fields_v95`.
`--reviewed-tactics-names` adds reviewed tactical-card names as
`reviewed_ui_fields_v96`.
`--reviewed-shop-suits` adds reviewed equipment-set descriptions as
`reviewed_ui_fields_v97`.
`--reviewed-more-shop-suits` adds remaining reviewed equipment-set descriptions as
`reviewed_ui_fields_v98`.
`--reviewed-endless-grow` adds reviewed Endless upgrade names and descriptions as
`reviewed_ui_fields_v99`.
`--reviewed-weapon-damage` adds reviewed weapon-damage descriptions as
`reviewed_ui_fields_v100`.
`--reviewed-legend-weapons` adds reviewed legendary-weapon names and source labels as
`reviewed_ui_fields_v101`.
`--reviewed-extra-legend-names` adds remaining reviewed legendary-weapon names as
`reviewed_ui_fields_v102`.
`--reviewed-legend-suits` adds reviewed legendary-set attributes as
`reviewed_ui_fields_v103`.
`--reviewed-more-legend-suits` adds more reviewed legendary-set effects as
`reviewed_ui_fields_v104`.
`--reviewed-further-legend-suits` adds reviewed fire and lightning set effects as
`reviewed_ui_fields_v105`.
`--reviewed-latest-legend-suits` adds reviewed light and ice set effects as
`reviewed_ui_fields_v106`.
`--reviewed-final-legend-suits` adds reviewed wind and special set effects as
`reviewed_ui_fields_v107`.
`--reviewed-legend-suit-names` adds reviewed legendary-set names as
`reviewed_ui_fields_v108`.
`--reviewed-talent-names` adds reviewed talent display names as
`reviewed_ui_fields_v109`.
`--reviewed-pet-skill-names` adds reviewed pet awakening skill names as
`reviewed_ui_fields_v110`.
`--reviewed-favor-levels` adds reviewed affection-stage and reward names as
`reviewed_ui_fields_v111`.
`--reviewed-favor-reward-descriptions` adds reviewed affection reward descriptions as
`reviewed_ui_fields_v112`.
`--reviewed-season-store-names` adds reviewed season-store names as
`reviewed_ui_fields_v113`.
`--reviewed-context-terms` aligns selected item and creature terminology as
`reviewed_ui_fields_v114`.
`--reviewed-final-skill-descriptions` adds reviewed talent and pet skill descriptions as
`reviewed_ui_fields_v115`.
`--reviewed-abyss-elements` adds reviewed Abyss elemental names and effects as
`reviewed_ui_fields_v116`.
`--reviewed-epic-collection` adds reviewed epic-collection item descriptions as
`reviewed_ui_fields_v117`.
`--reviewed-more-epic-collection` adds remaining reviewed epic-collection item descriptions as
`reviewed_ui_fields_v118`.
`--reviewed-epic-collection-headers` adds reviewed epic-collection names and summaries as
`reviewed_ui_fields_v119`.
`--reviewed-cosmetic-labels` adds reviewed dye and shop-set names as
`reviewed_ui_fields_v120`.
`--reviewed-boss-chests` adds reviewed boss and chest names as
`reviewed_ui_fields_v121`.
`--reviewed-more-boss-chests` adds more reviewed boss and chest names as
`reviewed_ui_fields_v122`.
`--reviewed-further-boss-chests` adds further reviewed boss and chest names as
`reviewed_ui_fields_v123`.
`--reviewed-final-boss-chests` adds reviewed remaining chest names and additional boss names as
`reviewed_ui_fields_v124`.
`--reviewed-key-bindings` adds reviewed key-binding descriptions as
`reviewed_ui_fields_v125`.
`--reviewed-skill-names` adds reviewed natural and massacre skill names as
`reviewed_ui_fields_v126`.
`--reviewed-storage` adds reviewed talent-storage names and descriptions as
`reviewed_ui_fields_v127`.
`--reviewed-more-storage` adds further reviewed talent-storage descriptions as
`reviewed_ui_fields_v128`.
`--reviewed-rank-names` adds reviewed rank display names as
`reviewed_ui_fields_v129`.
`--reviewed-upgrade-dialog` adds reviewed mech upgrade-dialog text as
`reviewed_ui_fields_v130`.
`--reviewed-suit-item-names` adds item-matched suit labels as
`reviewed_ui_fields_v131`.
`--reviewed-more-suit-item-names` adds further item-matched suit labels as
`reviewed_ui_fields_v132`.
`--reviewed-upgrade-item-names` adds item-matched upgrade labels as
`reviewed_ui_fields_v133`.
`--reviewed-first-win-names` adds item-matched first-win rewards as
`reviewed_ui_fields_v134`.
`--reviewed-more-first-win-names` adds whitespace-matched first-win rewards as
`reviewed_ui_fields_v135`.
`--reviewed-fragment-reward-names` adds item-matched fragment reward labels as
`reviewed_ui_fields_v136`.
`--reviewed-upgrade-paths` adds reviewed upgrade acquisition messages as
`reviewed_ui_fields_v137`.
`--reviewed-more-upgrade-paths` adds more reviewed upgrade messages as
`reviewed_ui_fields_v138`.
`--reviewed-first-win-labels` adds reviewed first-win mode and map labels as
`reviewed_ui_fields_v139`.
`--reviewed-more-first-win-labels` adds more first-win map labels as
`reviewed_ui_fields_v140`.
`--reviewed-further-first-win-names` adds contextual first-win reward names as
`reviewed_ui_fields_v141`.
`--reviewed-battle-pass-tasks` adds reviewed battle-pass task descriptions as
`reviewed_ui_fields_v142`.
`--reviewed-season-talents` adds reviewed season talent text as
`reviewed_ui_fields_v143`.
`--reviewed-more-season-talents` adds further reviewed season talent text as
`reviewed_ui_fields_v144`.
`--reviewed-weapon-cards` adds reviewed weapon-card names and effects as
`reviewed_ui_fields_v145`.
`--reviewed-weapon-labels` adds inheritance effects and Endless weapon labels as
`reviewed_ui_fields_v146`.
`--reviewed-emotes` adds reviewed emote group and item labels as
`reviewed_ui_fields_v147`.
`--reviewed-abyss-boss-names` adds reviewed Abyss boss labels as
`reviewed_ui_fields_v148`.
`--reviewed-help-labels` adds reviewed help-page headings as
`reviewed_ui_fields_v149`.
`--reviewed-heaven-rewards` adds reviewed Heaven Gate reward labels as
`reviewed_ui_fields_v150`.
`--reviewed-shop-categories` adds reviewed shop category labels as
`reviewed_ui_fields_v151`.
`--reviewed-weapon-handbook` adds reviewed weapon-handbook labels as
`reviewed_ui_fields_v152`.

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

Earlier batch notes are preserved in [v155 review history](v155-review-history.md);
current work and verification are recorded in [PROGRESS-v155.md](../PROGRESS-v155.md).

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

## Current v155 status

The original v154 data is preserved under `archive/v154/` and by the
`v154-final` tag. The v155 work is on `translation/v155-framework`; the
installed client has not been modified.

Of the original 19,757 distinct v155 review sources, 18,581 are accepted and
1,176 remain for review, including 72 strict-format holds. This queue count
is not a measure of visible in-game coverage. See
`reports/v155-review-batch833-coverage.json` for the latest review count and
[PROGRESS-v155.md](../PROGRESS-v155.md) for current verification and package details.

The latest offline package includes 229 TGame outputs and four Engine outputs;
all 382 TGame originals were round-tripped during packing. The package is
private, uninstalled and not tested in game. Binary
UI extraction, remaining translations and in-game QA remain open; no v155
release tag has been created. Historical checkpoints are preserved in
[v155 review history](v155-review-history.md).

## Adding new translations

Copy `tools/new_batch_template.json` to `translations/<version>/incoming/<batch>.json` and fill in entries: file, section, key, occurrence (default 1), the exact Chinese source and the English text, plus an optional note. Add `field` to replace only `Field="source"` inside a structured value. Entries are validated with the same format, numeric and placeholder checks as the glossary (`ini.valid`, `catalog.assess`); duplicates and conflicts with existing overrides are errors. Then run:

    python tools/nzqq_tr.py stage --game-dir <export tree> --version v155 --output <empty dir> --all

`--all` applies every reviewed override and every incoming file; with no incoming files it is byte-identical to `--reviewed-all` (tested). The ~160 `--reviewed-*` flags remain as deprecated aliases. When incoming entries were used, `staged-manifest.json` records their count and a SHA-256 of the exact entries. `tools/pack_private_f4.py` then reloads and validates the same incoming files (`--incoming-dir`, default `translations/<version>/incoming`), refuses to pack if they no longer match the manifest, and recomputes each staged file from overrides plus those entries; any edit not explained by them is rejected. Without incoming files the manifest and packer behave exactly as before.

## Tracking, install and revert

    python tools/nzqq_tr.py status --game-dir D --version v155 [--install-log BACKUPS]
    python tools/nzqq_tr.py source-diff --old v155-extract.json --new v156-extract.json --output queue.json
    python tools/nzqq_tr.py install --game-dir D --version v155 --package local/<packed> --backup-root BACKUPS [--apply]
    python tools/nzqq_tr.py history --backup-root BACKUPS [--game-dir D]
    python tools/nzqq_tr.py uninstall --game-dir D --backup-root BACKUPS [--stamp S] [--apply]

`--package` may point at a whole packed directory holding `TGame/` and `Engine/`. Both parts are
validated before anything is written; the Engine part installs into the client `Engine` folder
(default: sibling of `--game-dir`, override with `--engine-dir`), is checked against
`versions/<version>/engine-f4-source-manifest.json`, and its backups go to `<backup-root>/Engine`
(TGame to `<backup-root>/TGame`). If the Engine part fails, the TGame part is rolled back.
`uninstall` and `history` handle both parts automatically.

Hashing is parallel (`--workers N`) and cached in `local/hash-cache-<version>.json` by size and
modification time, so later runs only re-read changed files. Run once with `--save-baseline` to
record every `.u`/`.upk` hash in `local/packages-baseline-<version>.json`; afterwards packages are
reported as unchanged, changed-by-game, missing or new against that baseline.

`status` is read-only and reports each file as unchanged, changed-by-game, ours-installed, new or missing (`.u`/`.upk` under CookedPC are tracked, never modified; files absent from the scanned manifest show as new, so rescan after a client update). `source-diff` lists added, removed and changed source strings between two extract/catalog exports, so only those enter review. `install` and `uninstall` are dry runs unless `--apply`. Install requires every target to match the manifest original (or an earlier install of ours), keeps originals and `install-log.json` under `BACKUPS/<UTC stamp>/` (outside the game dir), verifies written hashes and rolls back on failure. Uninstall restores a file only if it still has the installed hash and reports files the game has since patched.

## Scanning packages and movies for Chinese text

    python tools/nzqq_tr.py scan-packages --game-dir D --version v155 --output local/package-scan.json [--glob 'CookedPC/**/*.u']

Strictly read-only (output must lie outside the game dir; keep it under `local/`, out of Git). Default globs: `CookedPC/**/*.u`, `CookedPC/**/*.upk`, `**/*.gfx`. Each string row has file/package, export (by byte range), tag type, character ID or tag index, offset, encoding, text and covered/missing against the glossary and overrides (exact match). The summary lists per-file counts and totals.

Honest limits: UE3 headers are parsed best effort; compressed packages, packages without the UE3 tag, and truncated headers are reported `unreadable` with a reason and are not scanned. If the name or export table does not validate the file is `partial` (raw scan only, no export names). Strings inside exports come from a raw UTF-16LE/UTF-8/GB18030 scan, so the heuristics can give false positives or misses and do not decode serialized property structure. Scaleform movies (`.gfx`, or located inside packages by signature, CFX/CWS zlib supported) are read with `gfx_readonly`, including nested sprites: DefineEditText initial text, AS1/2 constant pools and pushes (DoAction/DoInitAction) and AVM2 constant pools (DoABC). DefineText/DefineText2 use glyph indices and are only counted; any other text is found by the raw scan (reported as tag `raw`, with offsets). Tag offsets are not available from the reader, so tag index and sprite path are reported instead.

## English map loading screens

`tools/loading_screens.py` (renderer, DXT5/LZO1X writer, CLI `render`, `build`, `build-all`), `tools/loading_render.py`
(Pillow drawing), `tools/loading_install.py` (manifest + transactional install part "Loading") and
`tools/tune_loading.py` (development tuner against the Assault Fire art, needs ImageMagick; not used on player PCs).
`translations/v155/loading-screens.json` holds the English titles (`needs_review` maps are rejected: never built,
never installed), `translations/v155/loading-style.json` the tuned style, and `versions/v155/loading-manifest.json`
the original sha256 of every package the installer may patch. Players: see PLAYERS.md (`--no-loading` opts out).
`player_install.py update` keeps the installed screens (does not uninstall/redraw the Loading part) when
`loading_install.cache_key()` still matches the `loading_cache` saved in the install state: a hash of the titles,
style, loading manifest, `loading_install.py` plus every tools module `loading_screens.py` imports (followed
transitively), the fonts in use and the Pillow/FreeType version, together with the current hash of every package
in the manifest.
Fonts, art and generated packages are never committed.
