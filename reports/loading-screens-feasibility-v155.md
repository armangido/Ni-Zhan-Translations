# Loading-screen title art ("LoadingWord"): feasibility, v155

Branch `translation/v155-loading-screens` (from `translation/v155-ui-gfx`). Feasibility study only (steps 1-2);
no generator is shipped. All images stay outside Git in `/tmp/claude-1000/s/020916247799/scratchpad/loading/`.

## 1. Package wrapper and texture format

* Assault Fire PH (`/mnt/media/AssaultFirePH/TGame/CookedPC/UI/Maps/HUD_Map_*.upk`, 77 maps) uses the **same Tencent
  protected wrapper** (tag `FF A8 27 3E`) as v155. `tools/upk_protected.py` parses it unchanged. No plain C1 83 2A 9E
  packages among those checked (HUD_Map_*, TG_Fonts, UI_Fonts_Final, TG_Fonts_Org).
* Each HUD_Map package has 4 exports: `LoadingBG_<map>` (2048x512), `LoadingWord_<map>` (512x128), `Radar_<map>`,
  `Radar_<map>_BM`. Capital_1 also has `LoadingWord_Capital_1_IM`. Identical in structure for AF and v155.
* Texture2D export: tagged properties (SizeX/SizeY/Format=PF_DXT5/LODGroup/...; ByteProperty and StructProperty carry an
  extra 8-byte enum/struct name, BoolProperty is 1 byte after the header), then 12 zero bytes, a skip-offset dword,
  (v155 only: one extra zero dword) mip count, then per mip a bulk header (flags, element count, size on disk, offset),
  the payload, then SizeX/SizeY.
* The payload is a UE3 **chunk-compressed bulk block** (`C1 83 2A 9E`, block size 0x20000, totals, per-block
  compressed/uncompressed sizes) with **LZO1X** data. Decompressed 512x128 PF_DXT5 = exactly 65536 bytes.
* New code (stdlib only, no dependency needed): `tools/lzo1x.py` (pure-Python LZO1X), `tools/ue3_texture.py`
  (property reader, chunk decoder, DXT1/DXT5/A8R8G8B8 decoder, PNG writer). Tests: `tests/test_ue3_texture.py`.
* Decoded OK: Maya_3, Factory_1, Seashore_3, Capital_1 (AF and v155), every LoadingBG/LoadingWord.
* AF vs v155: **same dimensions (2048x512 BG, 512x128 Word), same layout** (title top-left ~x14, flare line at y~53 with
  a blue flare at x~75, bullet square at x~22, subtitle from x~48, second subtitle line at y~88). v155 has the Chinese
  text in the same slots. Official English text contains typos baked into the art ("Assmebly Center", "Destory",
  "explored by Ranger"), so English art cannot simply be copied for correct text.
* Images: `af_LoadingWord_*.png`, `cn_LoadingWord_*.png`, `compare_words.png` (AF over v155 pairs), AF `LoadingBG_*`.

## 2. Fonts

* `TG_Fonts.upk`, `TG_Fonts_Org.upk`, `UI_Fonts_Final.upk` contain **UE3 Font objects plus pre-rasterised glyph page
  Texture2Ds (DXT5)**. No TTF/OTF, no Scaleform DefineFont, no outlines (scanned for OTTO/glyf/cmap/FWS/CWS: none).
* Fonts present: FZLTH (Chinese), LGC_Serif_18/24/36 (a Times-style bold serif bitmap), LGC_Sans_*, OldRepublic* and
  Ambex/Positec (wide techno sans, HUD). None is the loading-title face; the titles are baked art, not UE3 font text.
* Glyph match (silhouette IoU incl. outline, best size/offset, 'Neighborhoods'): Liberation Serif Bold 0.82, Nimbus Roman
  Bold 0.82, P052 (Palatino) 0.75, C059 0.72, DejaVu Serif Bold 0.71. Maya_3 'The Altar' with Liberation Serif Bold: 0.85.
  **Title face = a Times New Roman Bold class serif** (best guess: Times New Roman Bold; Liberation Serif Bold is its
  metric clone and is available here). Sizes fit 46-48 px and the fit is not exact, so the original art is probably
  slightly rescaled or hand-kerned.
* Subtitle: Arial-like regular sans, horizontally narrowed (Liberation Sans Narrow 26-28 px IoU 0.79-0.88; Liberation
  Sans 0.74; DejaVu 0.57-0.68). Candidates if exact: Arial / Arial Narrow, or Microsoft YaHei Latin (not available here).

## 3. Measured effects (Seashore_3 'Neighborhoods', also seen on Factory_1, Maya_3)

* Title: cap-height ~32 px, fill from y~13 to ~45. Vertical gradient: #ffffff top, #f6f6ee, #cdc2b4 (mid), #948973,
  #6a5844 (low), thin gold edge #d5be8b on the last ~2 px.
* Outline ~3 px, #181410 (24,20,16), opaque; outer soft dark glow ~3-5 px, ~#080608 at alpha 0.15-0.4.
* Drop shadow: no separate offset shadow found; the dark halo is symmetric with a slight downward bias.
* Flare: horizontal line at y=53 colour ~#7b89bd fading to the right over ~330 px, blue glow centred x~75, y~53 (~26x4 px).
* Subtitle: same style at smaller scale (outline ~2 px, gradient #fffaf6 -> #e8dfd5 -> #cabfb4 -> #8b8378 -> #736552),
  bullet square 14x14 beige gradient with dark outline, line spacing 26 px.

## 4. Prototype and scores

`tools/loading_feasibility.py` (ImageMagick `convert` + stdlib; needs Liberation fonts). Scores against the official
English PNG, 512x128: alpha MAE and RGB MAE (0-255, over a flat #46586a background), SSIM = 8x8-window luminance SSIM
(own stdlib implementation; scikit-image not installed). Placement, size and gradient are fixed global values, not
tuned per image.

| title | alpha MAE | RGB MAE | SSIM |
|---|---|---|---|
| Neighborhoods (Seashore_3) | 15.1 | 20.0 | 0.672 |
| Assmebly Center (Factory_1) | 21.4 | 22.0 | 0.621 |
| The Altar (Maya_3) | 18.6 | 17.4 | 0.686 |

Side-by-side (top real, middle ours, bottom 3x difference) in
`/tmp/claude-1000/s/020916247799/scratchpad/loading/side_Seashore_3.png`, `side_Factory_1.png`, `side_Maya_3.png`
(plus `side_sea.png`, `g_*_bg.png`). Known shortfalls: subtitle gradient and outline too weak, flare shape simplified,
glyph shapes/spacing differ slightly from the (rescaled) original.

## 5. Verdict

**Near match, not 1:1.** The format is fully decodable (wrapper, LZO1X chunk, DXT5, no extra dependency) and v155 has
identical canvas and layout, so a generator can fill the correct slots. The title face is a Times-bold class serif that
exists on this host only as a metric clone; exact outlines of the original are not recoverable from the packages
(bitmap pages only). Current prototype: SSIM ~0.62-0.69, MAE ~15-22 on alpha. Reaching "visually indistinguishable at
game scale" is plausible with more effect tuning (per-line gradient, flare, subtitle outline) and a proper Times New Roman
Bold / Arial Narrow if a licensed copy is allowed; pixel-exact 1:1 is not possible without the original source art.

Dependency needs: none beyond ImageMagick `convert` (already on host) and Liberation fonts; Pillow/numpy/scikit-image
are not installed and not required.

## 6. v155 maps without an Assault Fire counterpart

AF has 77 HUD_Map packages, all present in v155 (0 AF-only). v155 has 322, so **245 v155 maps have no AF art**
(names without the `HUD_Map_` prefix):

    AD43-Europe ATD_Laboratory Abyss Asia_CAT1_PBR Capital_100 Capital_101 Capital_110 Capital_111 Capital_112 
    Capital_114 Capital_115 Capital_116 Capital_118 Capital_119 Capital_120 Capital_121 Capital_122 Capital_130 
    Capital_140 Capital_150 Capital_155 Capital_16 Capital_160 Capital_170 Capital_18 Capital_180 Capital_18_PBR 
    Capital_19 Capital_190 Capital_2 Capital_20 Capital_200 Capital_21 Capital_210 Capital_220 Capital_221 
    Capital_23 Capital_230 Capital_24 Capital_240 Capital_250 Capital_26 Capital_260 Capital_26_PBR Capital_27 
    Capital_270 Capital_28 Capital_280 Capital_290 Capital_30 Capital_301 Capital_31 Capital_310 Capital_32 
    Capital_320 Capital_33 Capital_330 Capital_34 Capital_340 Capital_35 Capital_350 Capital_36 Capital_360 
    Capital_370 Capital_38 Capital_380 Capital_390 Capital_40 Capital_400 Capital_41 Capital_410 Capital_420 
    Capital_43 Capital_44 Capital_45 Capital_46 Capital_47 Capital_48 Capital_4_2 Capital_4_new Capital_4_new32 
    Capital_50 Capital_53 Capital_54 Capital_55 Capital_5_PBR Capital_60 Capital_7 Capital_70 Capital_77 
    Capital_78 Capital_80 Capital_80HJ_H_Main Capital_81 Capital_83 Capital_90 Capital_90HJ Capital_91 Capital_99 
    City_1 City_100_PBR City_11 City_12 City_15 City_17 City_19 City_2 City_20 City_21 City_22 City_3 City_30 
    City_5 City_50 City_52 City_7 City_71 City_72 City_74 City_75 City_75_t City_78 City_8 City_80 City_85 
    City_86 City_87 City_88 City_89 City_9 City_90 City_92 Europe_01 Europe_ATD33_PBR FactoryNew_112_PBR 
    Factory_04 Factory_104 Factory_105 Factory_107 Factory_108 Factory_108_1 Factory_109 Factory_11 Factory_111 
    Factory_113 Factory_119 Factory_130 Factory_13_PBR Factory_15 Factory_200 Factory_201 Factory_202_PBR 
    Factory_204 Factory_22_New Factory_22_New32 Factory_23 Factory_24 Factory_280 Factory_29 Factory_290 
    Factory_300 Factory_31 Factory_310 Factory_31_PBR Factory_320 Factory_33 Factory_330 Factory_340 
    Factory_35_PBR Factory_37_PBR Factory_38 Factory_39 Factory_40 Factory_41 Factory_41_2 Factory_42 Factory_43 
    Factory_44 Factory_45 Factory_46 Factory_50 Factory_51 Factory_52 Factory_55 Factory_56 Factory_57 Factory_73 
    Factory_74 Factory_78 Factory_9 Factory_Frontline Grotto HJ Immortal KZ Laboratory MMC-Community MMC_2 
    Maya_11 Maya_13 Maya_16 Maya_17 Maya_20 Maya_21 Maya_2_PBR Maya_30 Maya_31 Maya_32 Maya_8 Maya_9 Nuke_1 
    Office_1 Outpost_1 Outpost_2 Outpost_3 PEPT-PVPAI ROT SeashoreNew_1_PBR Seashore_1 Seashore_11 Seashore_12 
    Seashore_12_PBR Seashore_13 Seashore_13_2 Seashore_14 Seashore_15 Seashore_18 Seashore_2 Ship_11_PBR Ship_3 
    Ship_4_PBR Shrine_1 SkyCity Slum_1 SnowBerg SteamPunk_1 Tutorial_10 Tutorial_11 Tutorial_8_PBR Universe_10 
    Village WB1 WB_foundry Whitebox_01 World_10

## 7. Generator phase (English LoadingWord, not yet integrated)

* `tools/loading_screens.py render|build|build-all` renders the art, encodes DXT5 + LZO1X chunks
  (`tools/ue3_texture_write.py`, `lzo1x.compress`) and writes a patched COPY of `HUD_Map_<map>.upk` (export size and
  tables kept byte-identical; other exports untouched). Installer files are untouched.
* Renderer tuned by coordinate search against the Assault Fire art (SSIM, 8x8 luminance): Seashore_3 0.672 -> 0.710,
  Factory_1 0.621 -> 0.763, Maya_3 0.686 -> 0.740. Fonts: Liberation Serif Bold / Sans Narrow (Times New Roman Bold
  is used automatically when present at /usr/share/fonts/truetype/msttcorefonts/).
* `translations/v155/loading-screens.json`: 322 maps; 74 titles from AF art with typos fixed, 163 from the reviewed
  v155 glossary, 85 fallbacks from the file name; `needs_review` marks fallbacks and long titles. Regenerate with
  `tools/build_loading_names.py GAME_DIR`. Subtitles come from the game mode (map prefix); unknown modes get none.
