---
name: ui-commercial-1to1-pipeline
description: "Xuanming 1:1 commercial game UI pipeline: gpt-image-2.6-sunburst (max) master generation, same-source shell/slice extraction, layout.json, and scale=1.000 engine assembly."
---

# Commercial Game UI 1:1 Same-Source Pipeline (Xuanming Standard V2)

Solves the two root causes of broken game UI:
1. Flat "web form" reference art (85% plain paper + thin lines), and
2. In-game UI looking completely different from approved previews (R1–R5).

## 5 Root Causes to Eliminate (R1–R5)

- **R1 (Fatal #1): Detached slices** — Never draw separate generic `window_frame` / `panel_main` / `title_plate` assets after approving a screen mockup. Extract `shell_empty.png` and `slices/*.png` strictly from the exact same approved master image (`master_approved.png`) at identical pixel coordinates.
- **R2: Hardcoded guess coordinates** — Never assemble UI with guessed C# `RectTransform` anchor percentages or `new Color(...)` boxes. Drive layout directly from `layout.json` (top-left pixel rects `[x, y, w, h]`).
- **R3: Non-integer scaling & raw downscale aliasing** — Use a height-locked `1920x1080` canvas (`matchWidthOrHeight = 1f`) so shells render at exact `scale = 1.000`. Lock native 16-multiple master dimensions (`1680x944` for floating modals, `1920x1080` for full-bleed HUD/hall). Pre-downscale 30–64px icons offline with Lanczos3 (`1x`/`2x`).
- **R4: Split typography & dirty alpha** — Never use built-in `LegacyRuntime.ttf` (Arial) or override `.font =` directly in feature scripts. Ship a bundled commercial CJK `.ttf` (e.g., `NotoSansSC` / `LXGWWenKaiLite`) for both offline QA preview rendering and runtime rendering. Never mix baked raster text with dynamic text in the same tab/button row.
- **R5: Missing 1:1 QA diff gate** — Always composite `shell_empty.png` + `slices/*.png` + real bundled `.ttf` via `layout.json` offline (`qa_composite.png`), verify `max_diff == 0` on static frame/ornament mask against `master_approved.png`, and capture 1:1 engine screenshots before declaring done.

## Stage A: Commercial Master Generation (`gpt-image-2.6-sunburst`, `quality: "max"`)

1. Use the 2-tier script (`tools/Invoke-ImageApi.ps1` or `%LOCALAPPDATA%\DaoGameImageApi\Invoke-ImageApi.ps1`): Tier 1 OpenAI API Key -> Tier 2 local logged-in `codex exec` (`local_codex_cli`, `gpt-image-2.6-sunburst` / `max`). Never silently downgrade quality.
2. Dimensions: multiples of 16 (`1680x944` transparent PNG for modals; `1920x1080` opaque/layered for full-screen hall/battle HUD).
3. Prompt structure (6 required blocks via UTF-8 `-PromptFile`):
   - Canvas & transparent safe margins (no cropped lanterns/tassels/eaves).
   - `REFERENCE USAGE RULE`: preserve functional controls & IP characters, elevate architectural frame depth, material contrast, contact shadows, and reject flat white-paper web-form aesthetics.
   - Bright soft daylight hand-painted matte/satin finish; zero neon bloom/HDR glow/plastic CGI.
   - Clear material hierarchy (outer frame -> title plaque -> info strip -> carved tabs -> inset card panels -> bottom status bar) + low-contrast atmospheric ink/landscape backing on empty areas.
   - Real Chinese business labels with explicit radical disambiguation on error-prone characters.
   - Slice-friendly separation: crisp button/tab/card boundaries with clean contact shadows; no ornaments crossing clickable text areas.
4. Validate RGBA exact size, transparent corners (`alpha == 0` on modals), no cropped edges, zero typos, and archive `.generation.json`. Always report: actual route, model/quality, input references, and output + `.generation.json` paths.

## Stage B: Same-Source Slicing & 5 Anti-Pitfall Algorithms

Deliver strict same-coordinate triplet per screen:
- `master_approved.png`
- `shell_empty.png` (exact same dimensions; static outer frame/ornaments/landscape pixels losslessly pasted back from `master_approved.png` so static mask `max_diff == 0`)
- `slices/*.png` + `layout.json` (`masterWidth`, `masterHeight`, `masterSha256`, `shellSha256`, every element's `[x, y, w, h]` from top-left `(0, 0)`, `sprite`, `typographyRole`, `fontSize`, `colorHex`, `alignment`)

5 Mandatory Slicing Algorithms:
1. **Strict Flood-Fill + 2px Interior Erosion**: When clearing text from jade/vermilion plaques, BFS-flood non-background from ROI borders to find `exterior`, invert to `interior`, erode by `2px` (`interior_safe`), and only infill inside `interior_safe` using row-wise background median gradients. Zero gold-border color bleed.
2. **Border Flood-Fill + `solid_inset` Core Protection**: When cutting light-colored controls off cream paper, BFS-flood paper color from borders only while locking an inner `solid_inset` core + expanding crop 2–4px to keep double gold borders intact.
3. **Alpha Dust Purge & Solidify**: Force `alpha <= 3 -> (0,0,0,0)` and `alpha >= 248 -> alpha = 255`.
4. **Offline Lanczos3 Pre-Downscale**: Pre-scale 30–64px icons offline to `1x`/`2x` Lanczos3.
5. **Offline True-Font QA Composite**: Reassemble `shell_empty.png` + `slices/*.png` + dynamic text rendered with the exact bundled `.ttf` from `layout.json` into `qa_composite.png`; assert static mask `max_diff == 0` before importing into Unity.

## Stage C: Engine 1:1 Assembly & 4 Hard Delivery Gates

1. Dedicated `1920x1080` `ScaleWithScreenSize` canvas with `matchWidthOrHeight = 1f` (`scale = 1.000`). Top-left anchored children (`anchorMin=anchorMax=(0,1), pivot=(0,1)` -> `anchoredPosition = (x, -y)`, `sizeDelta = (w, h)`).
2. Never non-uniformly stretch ornate non-9-slice shells; modal dim backdrop `alpha = 0.84~0.86`.
3. Unified bundled CJK typography helper; zero `LegacyRuntime.ttf`, zero `.font =` material clobbering, zero mixed raster/dynamic text in one row. Respect `Screen.safeArea` and WeChat/Douyin top-right capsule inset.
4. Hard gates: (1) zero-error compile + layout manifest unit assertions, (2) complete `.meta` & import settings, (3) 1:1 offscreen fidelity capture & static-mask diff check, (4) repo-relative paths only, zero plaintext secrets, fair-play compliance.
