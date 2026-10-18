# Translation release v76–v86

Client-side source-only translation manifests collected from the October 2026 Emote, Excellence Shards and Create Room work. No game assets are included.

| Versions | Scope | Evidence |
| --- | --- | --- |
| v76, v79 | Emote System title, list, categories and help formatting | Confirmed by in-game screenshots |
| v80 | Six shared wheel placeholders | Experimental movie-binary patch; no successful live screenshot |
| v78 | Excellence Shards pool, tabs and text | Local source tests; visual coverage incomplete |
| v82 | Create Room modes, player counts and GFX controls | Installed scan plus PvP/PvE/Versus screenshots |
| v85 | Room descriptions, tooltip, seven named maps and five GFX labels | Installed scan plus screenshots |
| v86 | 381 map records; 358 short dropdown labels; 762 game/loading labels | User confirmed working dropdowns; overlays still untranslated |

**Important:** The v82 JSON is a reconstruction of verified installed scan data and records array coverage summaries for 42 difficulty/17 player-count entries. For byte-accurate installation use the original source-guarded installer; this JSON is not an executable patch. The v85 fixed-width GFX manifests include precise source bytes from the user's installed scan. Never blindly patch offsets into another client version.

The loading screen Altar title and Chinese mode-description overlay are a separate texture-layer localization task; see [loading-screens](../../loading-screens/README.md).

**Known UI status:** These are incremental versions, not a sequential installation checklist. Keep v79/v82/v85/v86 local recovery state. The old v81/v83/v84 installers were superseded by their fixed counterparts and should not be used.
