# Old TGame (Win32) English translation — v1

Target: the **old TGame client**, not the newer WeGame/x64 build.

## Source verification

The initial extraction is based on the user's October 22, 2026 old-client archives. The original files are F3-encrypted and identified by the exact SHA-256 values in [v1.json](v1.json):

| Original game path | Bytes | State |
| --- | ---: | --- |
| `Config/DefaultUIControlsName.ini` | 2,900 | F3; text snapshot inspected |
| `Localization/CHT/TGameGfxUI.cht` | 25,732 | F3; text snapshot inspected |
| `Localization/CHT/TGameGfxUI_New.cht` | 1,908 | F3; text snapshot inspected |
| `Localization/CHT/TGMatchUI.cht` | 10,180 | F3; text snapshot inspected |

**v1 contains 112 button-label mappings plus 182 exact localization mappings.** It is a first translation pass, not an assertion that all text or UI has been translated.

## Source-only workflow

The [v1 translation tool](../../tools/old-tgame/translate_old_tgame_v1.py) stages an English copy of **already decoded plaintext files** without changing the live game, original archives, executable, INI structure, identifiers, macro placeholders, or rich-text tags.

1. Use a verified F3 decode workflow to obtain text files in the same relative directories (`Config/...` and `Localization/CHT/...`).
2. Read-only check: `py -3.12 tools/old-tgame/translate_old_tgame_v1.py --source-dir decoded --game-dir "D:\QQNZ\逆战" --scan`
3. Export: `py -3.12 tools/old-tgame/translate_old_tgame_v1.py --source-dir decoded --output-dir old-tgame-english-staging`
4. Review `old-tgame-english-staging/old_tgame_v1_report.json` for original and replacement texts.

Single-file snapshots named like `TGameGfxUI.cht.decoded.txt` can also be supplied directly in `--source-dir`.

The script refuses to decode F3-encrypted files without a separately verified decoder. **The staged plaintext is not installable into the F3 client as-is.** A future safe installer must reproduce the old client's F3 encryption and compression exactly, verify lossless decrypt/re-encrypt, create backups, and support restoration before any automatic in-place edits. This is intentionally separate from the newer client's F4 installers.

## Coverage priorities

- Menu navigation: home, shop, inventory, armory, clan, ranked match, PvE, room management and settings.
- Lobby and chat: invite, online/offline, room entry, chat restrictions, player list and complaints.
- Room list: room status, private rooms, clan rooms, search and invitation notices.
- Ranked matches: queue status, active status, skill ratings, notifications and matchmaking errors.

Translation replacements are exact values, never uncontrolled substring replacements. Placeholder and markup checks reject cases where replacements change `{PlayerName}`, `$Score$`, `%lev%`, `<font>` tags or other matched tokens.

## Remaining work

- Validate the old F3 cipher and byte-perfect re-encryption, then implement guarded local install/restore.
- Expand coverage beyond the first four files: equipment and item descriptions, gameplay alerts, achievements, missions and additional UI packages.
- Review translated text, overflow and fonts in the old game client. No in-game verification has been performed yet.
- Preserve original game assets outside this source-only repository.

Do not apply any modern WeGame/x64 v39–v97 installers to this old client.
