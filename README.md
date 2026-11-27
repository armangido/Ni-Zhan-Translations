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

## Archived F4 INI export utility

`tools/nzqq_decrypt_f4_ini.py` is a byte-for-byte copy of the existing local read-only export utility from `af decrypt`. The script contains the game-specific fixed F4 key and uses Windows CNG or the OpenSSL command on Linux. It only reads source files and creates separate output files; it does not re-encrypt or patch source assets.

    python tools/nzqq_decrypt_f4_ini.py --help

Always supply `--output` pointing to a **directory outside this Git repository**. Do not commit exported/decrypted INIs, even as test fixtures. The standalone exporter is not integrated with the translation staging/apply workflow; verify output format and version before translation.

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

## v155 status

The actual Windows client inventory is in versions/v155/manifest.json: 390 F4 containers and 428 binary UI resources. No ordinary plaintext INI/localization resources were found within the inventory scope. Extraction and translation coverage of these formats are not established. Use supported plaintext localization exports for further translation work. No v155 game resource has been modified, and no v155 release tag has been created. reports/v155-translation-readiness.json records glossary and selector eligibility; this is not a count of v155 translations actually applied.

Do not commit game files, extracted resource contents, plaintext exports, backups, or staged files. Commit only mappings, reviewed selectors, hash-only manifests, synthetic tests and documentation. Keep local output in ignored directories.
