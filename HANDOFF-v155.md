# HANDOFF — Ni Zhan v155 translation rework (for ChatGPT)

## Current checkpoint — 30 November 2026

The current branch is `translation/v155-remaining-1176`; the latest checkpoint is
batch 841 (partial review; offline test validates later reviewed batch provenance). The design and step list below are the original
27 November handoff, not the current progress. Read `PROGRESS-v155.md` from
its end and the current-status section of `README.md` before continuing.

- The original review queue has 18,591 accepted sources and 1,166 remaining,
  including 72 strict-format holds. Batches 834–841 examined 320 sources: 10 accepted and 310 held; 856 sources remain unreviewed, including the strict-format holds. Context-specific structured-field reviews
  are additional work and do not necessarily change that queue count.
- The latest verified private, uninstalled package is
  `local/v155-f4-private-packed-batch833-20261130/`. It contains 229 TGame and
  four Engine outputs. Batch 833 verified 382 TGame original roundtrips and
  all 229 TGame packed outputs; the four Engine outputs were copied and hash-checked against batch 813. The reviewed UI messages in batches 206, 208, 209
  214 and 229 are not staged by the current writers. No in-game validation is recorded.
- Continue reviewing exact source text and its context, preserving runtime
  identifiers, format tokens and numeric meaning. Review the 72 format holds
  individually; do not degrade correct English merely to pass a mechanical
  check. Stage only through validated field writers, then independently verify
  and pack to a new private directory. Review the 26 existing map-name differences between the glossary and first-win field overrides, and the Loading/Thirst/Domain Collapse terminology across ability descriptions, with context before changing either. Binary UI research has decoded top-level DefineEditText tags in a five-package sample; complete extraction and a safe writer remain open. See PROGRESS-v155.md.
- Do not install to the real client without owner approval. In-game checking
  and the v155 release tag remain outstanding. Never commit game assets,
  decrypted files or private working data.

## Original design handoff — 27 November 2026

Date: 2026-11-27. Owner approved this design in chat with Claude.

## Goal

1. Translate the **v155** client (Chinese → English).
2. **Preserve all v154 translations** (nothing deleted from history; data kept in-tree).
3. Replace the cluttered repo (~100 one-off per-version `.py` scripts) with a
   **clean, version-independent layout** so v156+ only needs a re-scan.

## Where things are

| What | Location |
| --- | --- |
| Translations repo | `github.com/armangido/Ni-Zhan-Translations` (main = v154 state, commit `4334931`) |
| v155 client (Windows) | `D:\WeGameApps\逆战\TGame` on DESKTOP-BTFD6M9 (`Config`, `CookedPC`, `Localization`, `Data`, `Movies`, …) |
| v154 mappings | `translations/English-Translations-v72-part-01..05.json` (21,083 exact-phrase mappings), `translations/item-name-glossary-v72.json` (18,694), `translations/armory-store-menu-v39.json`, `translations/ui-*.json` (v107–v139 reviewed UI data), `translations/patches/` (per-target-file records) |
| v154 F4 INI codec | inside `tools/legacy-installers/v72/nzqq_chatgpt_catalog_translation_v72.py` (port the codec, not the script) |

## Working mode — DO NOT STOP BETWEEN STEPS (owner request)

The owner is tired of typing "continue". Rules for the agent:

- Work through Steps 1→5 **in one go**. After finishing a step, start the next
  one immediately. Do not end your turn to report progress or ask "shall I continue?".
- Batch large work yourself (e.g. glossary split, extraction of many files);
  do not stop after each batch.
- Only stop when: (a) everything in Steps 1–5 that can be done offline is done,
  (b) you need the owner to run something on the Windows PC or check in-game,
  or (c) a hard rule below would be broken (e.g. `apply` on the real client
  needs owner approval). Then give ONE short summary with exactly what you need.
- If output gets long, write it to files and keep going instead of pausing.
- Commit + push after each finished step so progress is saved, then continue.

## Hard rules

- **Never commit game files**: no UPK/GFX/EXE, no decrypted INIs, no whole config files. Only mappings + hashes.
- Read-only on the client until the owner approves `apply`. Always back up before patching; restore must be verified.
- Key translations by **Chinese source text**, never by byte offset or version.
- Keep spaces, punctuation, markup, `%s`/`{0}` variables and escapes exactly.
- Do not guess file formats — inspect the real v155 file first.

## Step 1 — Preserve v154 (do first)

```bash
git tag -a v154-final -m "Last v154 state before v155 restructure" && git push origin v154-final
```
Then move v154 **data** (JSON/CSV only, no `.py`) verbatim into `archive/v154/`
with `git mv` (keeps history). The tag also keeps every old script.

## Step 2 — New layout on main

```
Ni-Zhan-Translations/
├─ README.md               short: what, how to apply, how to add a version
├─ glossary/               hand-edited, version-independent  ("取消": "Cancel")
│  ├─ ui.json  items.json  skills.json  loading-tips.json  …
├─ overrides/              context-specific English (file + selector), e.g. short button labels
├─ versions/               GENERATED, never hand-edited
│  └─ v155/manifest.json   file → sha256, size, format
├─ archive/v154/           preserved v154 data, read-only
├─ tools/
│  ├─ nzqq_tr.py           single CLI: scan · extract · diff · apply · restore · verify
│  └─ formats/             one module per format: f4ini.py, ini.py, upk.py, gfx.py
└─ tests/                  round-trip tests on synthetic samples only
```

Delete `tools/legacy-installers/`, `tools/v130..v139/`, `tools/loading-screens/`,
`tools/old-tgame/` from main (they remain in tag `v154-final`).

JSON style: UTF-8, `ensure_ascii=False`, sorted keys, indent 2, one entry per line
(clean diffs). Overrides win over glossary.

## Step 3 — Build glossary from v154

Merge in priority order (later wins): v31 archive drafts → v72 parts 01–05 →
item glossary v72 → v39 menus → `ui-*.json` reviewed entries (v107→v139 in order)
→ `armory-reviewed-v24.json` / `ui-reviewed-overrides.json`.
Entries that depend on context (same Chinese, different English per screen, or
length-limited GFX captions) go to `overrides/`, not `glossary/`.
Split glossary by topic; record conflicts in a report instead of silently dropping.
Expected total: ≥ 21,083 distinct phrases.

## Step 4 — `nzqq_tr.py`

- `scan --game-dir D:\...\TGame --version v155` → `versions/v155/manifest.json`
  (sha256 + detected format of Config/*.ini, Localization/*, UI UPKs in CookedPC).
- `extract` → all Chinese strings per file (local output, not committed).
- `diff` → strings not covered by glossary/overrides = the **todo list**.
- `apply` / `restore` / `verify` → hash-checked against the manifest, backups + restore manifest.
  UPK/GFX edits must handle length changes properly (or fit the original length);
  start with F4 INI + plain INI/Localization, UPK/GFX later.

## Step 5 — v155 translation

Run scan/extract/diff on v155, translate only the todo list into `glossary/`,
owner checks in-game, then tag `v155`.

## Open questions for the owner

- Which UI areas matter most for v155 (Armory, prep, friends, battle pass…)?
- Is v155 F4 INI encryption the same key/format as v154? (verify by decrypting one file).
