---
name: xuanming-ui-1to1-fidelity
description: "Xuanming V2 1:1 commercial UI pipeline + Unity SpriteAtlas V2 Icon Mode + multi-theme physical stripping: gpt-image-2.6-sunburst (max) via local logged-in Codex CLI, same-source shell_empty/slices/icons/layout.json (static_mask_max_diff==0), SpriteAtlas V2 Padding>=4/NoRotation/NoTightPacking/NoMipmap, scale=1.000 assembly, and 1:1 capture diff gate."
---

# Xuanming UI 1:1 Fidelity + Unity `SpriteAtlas V2` Icon Mode (V2.2)

> Canonical reference: `xuanming-ai-workspace/docs/rules/ui-commercial-generation-and-1to1-pipeline.md` paired with Unity `manage-sprite-atlas` V2.

## 1. Root-Cause Elimination (R1–R5)
- **R1 (Different-source slices)**: NEVER generate generic empty frames separately. `shell_empty.png`, `slices/*.png`, and `icons/*.png` MUST be extracted in-place from the exact approved `master_approved.png`.
- **R2 (Code coordinate guessing)**: NEVER guess coordinates or paint `new Color(...)` flat boxes. Every child node reads integer `[x, y, w, h]` from single-source `layout.json` (top-left origin `(0, 0)`).
- **R3 (Non-integer scaling & runtime downscaling)**: Lock dedicated `CanvasScaler` to `ScaleWithScreenSize`, `referenceResolution = 1920x1080`, `matchWidthOrHeight = 1.0f` (`scale = 1.000`). Pre-downsample small icons offline with **Lanczos3** (`1x`/`2x`), never runtime-shrink 512/1024px textures with Mipmaps off.
- **R4 (Typography drift & alpha dust)**: Route all text through shared typography helper (bundled `.ttf` / SDF preset, zero ad-hoc `.font =` material clobbering, zero image-text mixed with dynamic text in the same row). Purge `alpha <= 3` invisible dust to `(0,0,0,0)` and solidify `alpha >= 248` to `255`.
- **R5 (Missing 1:1 diff gate)**: Assert `static_mask_max_diff == 0` offline (`qa_composite.png`) and capture side-by-side 1:1 native screen renders against `master_approved.png`.

## 2. Three-Stage Zero-Drift Workflow

### Stage A — Commercial Master Generation (`local_codex_cli`, `gpt-image-2.6-sunburst` + `max`)
- Invoke `./tools/Invoke-ImageApi.ps1 -ForceCodexFallback -Model gpt-image-2.6-sunburst -Quality max`.
- Native 16-multiple integer sizes matching `1920x1080` 1:1 pixels:
  - Fullscreen pages / HUD / Maps: `1920x1080` (or native 16:9 full canvas)
  - Floating modals: `1680x944` (`-Background transparent`, all 4 corners `alpha == 0`, preserving `Screen.safeArea` & mini-game top-right capsule inset)
  - Characters / Icons: `1024x1024` (`-Background transparent`, 4 corners `alpha == 0`)
- Bright soft daylight hand-painted finish, zero neon bloom/HDR glare, zero occlusion of interactive zones, zero typos.
- Verify RGBA dimensions, corner alpha, visual quality, and repo-relative `.generation.json` receipt (report route, model/quality, references, output + receipt paths).

### Stage B — Same-Source Extraction (`shell_empty.png` + `slices/` + `icons/` + `layout.json`)
1. **Strict Flood-Fill + 2px Interior Erosion**: Erase dynamic text/list interiors only inside 2px-eroded interior mask, then restore static outer frame/ornaments from `master_approved.png` pixel-for-pixel (`static_mask_max_diff == 0`).
2. **Border Flood-Fill + `solid_inset`**: Protect inner highlight cores when removing light paper backgrounds from secondary tabs/buttons.
3. **Alpha Dust Purge & Lanczos3 Icon Sizing**: Clear `alpha <= 3` to `0`; export normalized `64x64` / `96x96` / `128x128` icon slices via Lanczos3 for `SpriteAtlas V2`.
4. **Offline True-Font `qa_composite.png`**: Re-composite `shell_empty.png` + `slices/*.png` + bundled `.ttf` text slots and assert `static_mask_max_diff == 0`.

### Stage C — Unity `SpriteAtlas V2` Icon Mode & 1:1 Assembly
1. **Mandatory `SpriteAtlas V2` Layering**:
   - Enable `EditorSettings.spritePackerMode = SpritePackerMode.SpriteAtlasV2` via `IPreprocessBuildWithReport` (`SpriteAtlasAsset` + `SpriteAtlasImporter`, never V1 `SpriteAtlas` editor mutations).
   - Pack all UI icons, buttons, tabs, badges, and 9-slice controls by theme into `Atlas_UI_Common_<theme>.spriteatlasv2` and `Atlas_Icons_<theme>.spriteatlasv2`.
   - Keep large `1680x944` / `1920x1080` `shell_empty` backgrounds outside small-icon 2048 atlases so pages never overflow.
   - Importer hard rules: **`padding = 4` (`>= 4px`), `enableRotation = false`, `enableTightPacking = false`, `generateMipMaps = false`, `sRGB = true`**, platform overrides (`ASTC_6x6` / `ASTC_4x4` / WebGL crunch-free crisp format).
   - Runtime reads sprites exclusively via `SpriteAtlas.GetSprite(key)` wrapped by `IThemeAssetResolver` (zero scattered raw icon loads, zero hardcoded theme paths).
2. **Multi-Theme Build-Flag Physical Stripping (`-GameTheme dao_q|coc_cartoon|native|all`)**:
   - Runtime dev builds switch themes seamlessly via `ThemeManifest`; single-theme release builds stage/pack ONLY the target theme's assets & `.spriteatlasv2` so WebGL/mini-game first-pack stays `<= 4 MiB`.
3. **1:1 Top-Left Coordinate Placement**:
   - Parent `anchorMin = anchorMax = pivot = (0, 1)`, `anchoredPosition = (x, -y)`, `sizeDelta = (w, h)`, `localScale = (1, 1, 1)`.
