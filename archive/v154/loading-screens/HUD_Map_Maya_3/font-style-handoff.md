# Handoff to Sol — NZQQ Altar LoadingWord: faithful English font and style reconstruction

**Project:** Ni Zhan / New NZQQ (WeGame x64) English client translations  
**Date:** 19 October 2026  
**Task:** Create a **reusable Python art-generation script** that recreates the **original game's loading-screen font treatment, shadows, gradient, lens flare and placement**, using the *real* extracted texture as reference. Do not make another freely reimagined illustration or an AI-generated replacement. A separate verified installation step may follow.

## 1. What I want you (Sol) to deliver

1. `nzqq_loadingword_rebuild_style.py` — source-driven, **parameterized** Python script rendering a 512 × 128 transparent PNG, with independently adjustable title, subtitle, font choices, scale, positioning, fill gradient, dark outlines, drop shadows, blue flare and blue line. If feasible, provide a config JSON instead of hardcoding every map.
2. `NZQQ_Altar_English_ExactStyle.png` — its rendered **RGBA** output, with title **`ALTAR`** (all uppercase) and the subtitle **`Survival: Hold your position and survive relentless enemy attacks.`** (sentence case).
3. A clearly labeled enlarged **dark-background preview** for comparing against the genuine original texture; also show original and generated art at identical scales. The preview background must **not** be baked into the output alpha texture.
4. A small report documenting **which font is a match versus an approximation**, styling parameters, size, alpha behavior and remaining differences. The original English typeface is **not identified**. Do not claim an exact font match without evidence.
5. Prefer minimal setup for Windows / Python 3.12, avoid mandatory external applications and font-file redistribution. Pillow is acceptable if necessary, but document any prerequisite honestly. Keep procedural generation separate from game-file patching.

**Priority:** visual fidelity to the original game's image, *not* novel design. The user previously rejected generated mockups with fiery temple backgrounds, red ink strokes, orange effects, changed composition, generic thin lettering or missing shadows. The user eventually approved a shadowed cream/gold serif `ALTAR` mockup, but wants a **Python reconstruction that can reproduce and refine the style consistently**, including on future map textures.

## 2. Authoritative source images (attach these to Sol)

These are actual files in the preceding conversation and are not merely illustrative screenshots:

| File | Purpose | Dimensions / status |
|---|---|---|
| `NZQQ_LoadingWord_v88_preview.png` | **Authoritative original Chinese LoadingWord RGBA texture**, decoded from the user's real package | 512 × 128, RGBA; use as primary pixel/layout reference |
| `NZQQ_LoadingWord_v88_preview_dark.png` | Original texture composited on a dark slate background to make transparency visible | 1024 × 256, RGB preview only |
| `altar_survival_game_hud.png` | Last large stylistic mockup that user approved after requesting stronger font and shadow; **not extracted game artwork** | 2172 × 724, RGBA; style reference only |
| `NZQQ_Altar_v90_Approved_Installed_Preview.png` | The v90 approved mockup encoded to game BC3+LZO and decoded for review | 1024 × 256, RGB; illustrates final-resolution legibility, *not* proof of in-game rendering |
| `NZQQ_Altar_Approved_v90_512x128.png` | 512 × 128 RGBA resize of approved v90 mockup, prior to final game compression | 512 × 128 |

**Important:** Some earlier ChatGPT-generated “original vs English” comparison images invent scenery, typography and decorative effects. **Do not use them as a source of truth.** Only the v88 decoded original is authoritative about the Chinese LoadingWord artwork. The actual `LoadingBG_Maya_3` map background is a separate texture and **must not** be painted into LoadingWord.

### Directly observed original visual design

- Transparent horizontal overlay, not a rectangular dark wallpaper or a giant illustrated banner.
- Original **`祭坛`** title is near the upper-left, large and bold, with a pale ivory/cream top and warmer beige/gold bottom. Sharp calligraphic contours come from the painted Chinese glyphs; no verified English font name is known.
- **Distinct thick, soft, almost black edge/shadow** behind lettering; subtle gold/beige edge in highlights; readable at original 512 × 128 scale.
- A **bright electric-blue/white starburst lens flare** near the lower-left portion of the title, crossing a **thin horizontal blue line** that runs across much of the canvas. Reconstruct this, preferably using the genuine flare/line pixels or close procedural approximation. No orange/red replacement flare.
- Original smaller Chinese sentence is **beneath the blue line**, left aligned. It has the same cream/gold fill and **strong black outline/shadow**.
- Large empty transparent area remains to the right and below. Preserve the original composition/padding as much as the longer English subtitle allows; choose controlled horizontal scaling/tracking rather than spilling outside the canvas.
- The approximate original bounding extent of nontransparent content is x≈0..444, y≈0..96 in 512 × 128. This is an *alpha bounding box*, not a prescription for every glyph position.
- Make **`ALTAR` uppercase** but **do not uppercase the whole subtitle**. English title should feel large and weighty (not light/thin) and imitate the pale-gold/black-shadow character of the original rather than copying its Chinese glyph strokes literally.

**Exact localization:**

- Title from Chinese `祭坛` → **`ALTAR`**.
- Subtitle from Chinese `生存战：坚守阵地，在敌人疯狂的围攻中生存。` → **`Survival: Hold your position and survive relentless enemy attacks.`**

## 3. Why a procedural script is needed

The previous v89 installer already installed an *older* English title in the user's game. They ran:

```powershell
py -3.12 .\nzqq_loadingword_english_v89.py `
  --game-dir "D:\WeGame\逆战(30)\TGame" `
  --apply
```

It printed:

```text
PACKAGE D:\WeGame\逆战(30)\TGame\CookedPC\UI\Maps\HUD_Map_Maya_3.upk
SOURCE SHA-256 786a72dd92959126447304ec896f0076b70ac4d98f8d348080aa5726deec6351
CHUNK OFFSET 458423 BYTES 16713
V89 ALREADY INSTALLED; nothing changed
```

That was **not** an engine error: v89 saw its own installed texture and skipped work. v89 does **not** contain the newer approved mockup. A distinct v90 installer was later built to accept the original or the *verified v89-installed* package; v90 was only tested offline/synthetically and **has not been confirmed to run successfully on the user's client**.

The visual goal is to stop painting each map by hand or asking a generative model to invent inconsistent fonts. We want deterministic **Python-rendered text styles**, adjustable once and reusable for other LoadingWord assets.

## 4. Verified game/texture data (do not silently guess)

| Field | Verified from audit/export or manifests |
|---|---|
| Client | New NZQQ (WeGame x64) |
| Map | Survival: Altar; MapId **47** |
| Package path seen in user's PowerShell output | `D:\WeGame\逆战(30)\TGame\CookedPC\UI\Maps\HUD_Map_Maya_3.upk` |
| Package original size | **511,133 bytes** |
| Original package SHA-256 | `bc2b9f92e50296a1d7c5fe1aec2046019c8bb1f445a238b0847c5a630063c90e` |
| User's v89-installed package SHA-256 | `786a72dd92959126447304ec896f0076b70ac4d98f8d348080aa5726deec6351` |
| Tencent protection marker | `0x3E27A8FF` |
| Correct uncompressed/manual parsing reference | `assault_fire_convert_v8.bms` / v88 audit BMS manual fallback |
| Package table count (original audit) | 34 names, 2 imports, 4 exports |
| Background (preserve unchanged) | `LoadingBG_Maya_3`, `Texture2D`, export #1, 456,655 bytes, offset 1,258 |
| **Title text overlay** | `LoadingWord_Maya_3`, `Texture2D`, export #2, 17,251 bytes, offset **457,913** |
| Original title export SHA-256 | `6cdb2bbf1b2db7f3a5d4da1ee7c3fa743e8406966cdc718ebbcbba018f9fcacc` |
| Texture dimensions | **512 × 128** |
| GPU format | **BC3 / DXT5** (preserve alpha) |
| Decompressed BC3 mip size | **65,536 bytes** |
| Export bulk compression | **LZO-1X** |
| Original in-package LZO byte length | **16,713 bytes** |
| Compressed payload absolute package offset | **458,423** |
| Original bulk-chunk SHA-256 | `e6df237cf694da7e46a4c5b3678a24e02236e4efbd61d2145929c4a2a352cbb0` |
| v89 bulk-chunk SHA-256 | `184db7d2e88697288c9a6663c162d77ed7abd4495cadc4da3b0d00c3d6bbc9e8` |
| v90 bulk-chunk SHA-256 | `251913fa760ac02e9042ddf09be04b8c6d6b7ab12cd890b7dad3b70a08e46338` |
| Existing v90 installer | `nzqq_loadingword_english_v90.py` (has embedded compressed approved art) |

The older v87 audit incorrectly treated the Tencent package as if its AES-unwrapped header were a normal UE3 package, producing nonsensical version `(47696, 935)`. v88 correctly located the original `LoadingWord_Maya_3` using the existing **BMS manual fallback**. For future NZQQ files, first inspect **`assault_fire_convert_v8.bms`** for the `0x3E27A8FF` / `0x3E27A900` package wrappers. `F4 F4 F4 F4` encrypted INI configs use a separate decoder. Do not equate the wrappers or force a synthetic UE3 header to stand in for verified real format data.

## 5. Implementation approach requested from Sol

### A. Construct style as reproducible layers

Build layers on a fully transparent `(512,128)` canvas:

1. **Soft black offset drop shadow** (tunable dx/dy/blur/opacity) for title and subtitle. This was the biggest issue in earlier attempts: the text looked flat without it.
2. **Dark, sufficiently thick glyph outline**, not a diffuse gray halo. Keep black edges and shadows separate so both can be tuned.
3. **Pale-ivory-to-warm-gold vertical gradient inside glyph masks**, with restrained beveled highlight along upper/left edges and warm bronze near bottom. Avoid bright chrome/fiery orange.
4. **Large uppercase title `ALTAR`**, at a similar apparent vertical scale to the original Chinese glyphs. Try available classic sturdy serif/type designs with near-square serifs, or custom-mask tweaks. Record which local font is chosen. **Do not copy or redistribute licensed font files.**
5. **Smaller strong subtitle**, same palette and black shadow, spanning beneath the line; scale text to fit while remaining legible at **1× 512×128**.
6. **Blue-white lens flare and hairline**, either isolate carefully from the original source RGBA (avoiding residual Chinese text) or recreate as masked horizontal glow + bright core + radial streaks in Python. Place around original blue line near y≈55–60; compare against source, do not invent glowing golden ornaments.
7. Composite RGBA layers with consistent alpha and no opaque canvas. Show a separate enlarged dark-slate preview for evaluation.

Prefer Pillow/NumPy or Pillow alone for compositing and morphology; a pure-stdlib fallback is optional. It's better to state one lightweight dependency than produce a low-quality approximation. Use deterministic rendering, no randomness unless explicitly seeded. Allow CLI flags like `--font-title`, `--font-subtitle`, `--font-size`, `--scale-x`, `--shadow-dx`, `--shadow-dy`, `--shadow-blur`, `--outline-width`, `--line-y`, `--flare-x`, `--output` and/or config JSON. Show a small palette and exact parameters in a machine-readable manifest.

### B. Compare against **the original asset**, not AI recreations

Produce a comparison at original 1× and enlarged nearest-neighbor or bilinear versions; inspect:

- Letter silhouette / stroke weight, title height, left edge and baseline.
- Presence and darkness of **actual** outline and drop shadow.
- Top cream / bottom gold gradient.
- Thin blue line position and blue/white flare strength.
- Subtitle legibility at native 512×128; no cropping, clipping, broken punctuation or awkward width.
- Genuine source's transparent right/bottom padding.
- Alpha over several background colors, without halo or opaque black rectangles.

Do not call the font *identical* if the original font is unknown. Document the approximation and offer 1–2 closest font choices rather than returning a dozen wildly different designs.

### C. **Optional separate** game installer, *after* visual approval

Do **not** edit `.upk` just to preview a new font. First deliver the deterministic PNG art generator. If we later wire it into a game installer:

- Validate full original or recognized installed package SHA-256 and the exact `Texture2D` bulk-header/block signatures; refuse unknown client versions.
- Encode RGBA → BC3/DXT5 (**65,536 bytes**) → LZO-1X. The currently verified in-place bulk slot is **16,713 bytes**. It must not grow past that slot or shift other export offsets. If below the slot, **validate** any padding method by decoding the exact final stream; do not assume arbitrary garbage padding is safe.
- Re-decode compressed output and visually inspect it at 1×. The prior v90 payload achieved an exact 16,713-byte stream after optimization, but quality compromises are visible at 1×; Sol should explicitly balance quality and byte budget.
- Preserve `LoadingBG_Maya_3`, the package size, import/export layout, original files/backups; use a new patch identifier (not `v89`).
- `--scan`/dry-run, `--apply`, `--restore`; unique backups (never overwrite), atomic writes, checksum-verifiable output, idempotent reruns.
- Test upgrades **from v89** (the state explicitly confirmed by the user's log) and from original, but **do not assume v90 is actually installed**. Return a specific diagnostic for an unknown hash.
- Never upload original UPKs, extracted original game binary assets, or redistributed font files to the public translation repository.

## 6. Pass/fail criteria

**Visual PASS:** A human comparing `NZQQ_LoadingWord_v88_preview_dark.png` to Sol's preview sees the **same color language, geometry, blue flare, thin blue line, distinctive thick dark shadow/outline and compact game-text quality**, with `祭坛` replaced by uppercase `ALTAR` and the Chinese subtitle replaced by the exact requested English text. Good readability at native resolution; no black box or mismatched fantasy-temple art.

**Engineering PASS:** Running the supplied Python script twice with identical inputs produces identical SHA-256 PNG bytes; output is **512×128 RGBA** and not flattened; source reference is never modified. It should save exact selected parameters to JSON for reuse on other maps.

**Patching (later) PASS:** Entire untouched/recognized package is checksum-validated, replacement is byte-safe and decodable, no unrelated bytes are modified, backups work, repeat-apply is idempotent; finally obtain **real in-game screenshot confirmation**, which is still outstanding.

## 7. Files/scripts already available

- `nzqq_loadingword_audit_v88.py` — read-only scanner using `assault_fire_convert_v8.bms`-style fallback.
- `NZQQ_LoadingWord_v88_Audit.json` — source export locations and checksums.
- `NZQQ_LoadingWord_Maya_3_v88.export.bin` — extracted **original** 17,251-byte Texture2D export (optional private reference; treat as original game asset, not for redistribution).
- `nzqq_loadingword_english_v89.py` — *older* simple English installer; the user's latest console log said **v89 already installed**.
- `nzqq_loadingword_english_v90.py` — newer approved-art installer with source guards and v89-upgrade handling; **not verified live**.
- `NZQQ_Altar_v90_manifest.json` — byte/offset checks and offline test claims for v90.
- `NZQQ_Altar_Approved_v90_512x128.png` — image normalized to game texture dimensions.

**User's immediate request to Sol:** *Please build a Python script that reproduces the original NZQQ Chinese loading-screen lettering and effects in English as faithfully as possible. Match the same cream/gold face, bold font feel, **strong black outline and cast shadow**, bright blue lens flare, thin blue line, proportions and layout. Title must be `ALTAR` in capitals; description must be `Survival: Hold your position and survive relentless enemy attacks.` Do not invent a new design. Give me the source script, 512×128 transparent PNG, and a genuine-original-versus-English dark-background comparison.*
