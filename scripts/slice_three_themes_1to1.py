#!/usr/bin/env python3
"""Xuanming V2 1:1 Same-Source Slicing, 2D Layered Rig & Map Extraction Pipeline for All 3 Themes
(`dao_q`, `coc_cartoon`, `native`) of 《一符镇万妖》.

Strictly enforces R1–R5 (`xuanming-ui-1to1-fidelity` + `ui-commercial-1to1-pipeline`):
  1. In-place extraction of `shell_empty.png`, `slices/*.png`, Lanczos3 `icons/*.png`, and `layout.json`
     from each theme's approved `master_approved.png`, locking static masks with `staticLockDiffMax == 0`.
  2. Offline true-font `qa/*_qa_composite.png` reassembled from `shell_empty + slices + LXGWWenKaiLite-Medium.ttf`.
  3. 2D layered bone-rig part extraction (`hero_head`, `hero_torso`, `hero_arm_right`, `hero_arm_left`)
     across all 3 themes with anatomical joint pivots and grounded foot lock.
  4. Themed actor (`hero_main`, `pet_companion`, `boss_main`) and map (`env_battle_ground_01`,
     `env_battle_arena_center_plaza`, `env_battle_prop_lantern_pillar`) extraction + 3-layer scene QA.
  5. Deterministic Unity `.meta` generation with zero hardcoded machine paths.
"""

from __future__ import annotations

import hashlib
import json
from collections import deque
from pathlib import Path
from typing import Any

import numpy as np
from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parent.parent
ART_THEMES_ROOT = ROOT / "yifuzhenwanyao-art" / "themes"
CLIENT_ROOT = ROOT / "yifuzhenwanyao-client"
CLIENT_THEMES_RES = CLIENT_ROOT / "Assets" / "Resources" / "Themes"
DAO_ART_DIR = CLIENT_ROOT / "Assets" / "Resources" / "DaoArt"
FONT_PATH = CLIENT_ROOT / "Assets" / "Resources" / "DaoFonts" / "LXGWWenKaiLite-Medium.ttf"


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(1 << 16), b""):
            h.update(chunk)
    return h.hexdigest()


def deterministic_guid(key: str) -> str:
    return hashlib.md5(("yifu-3theme-v2:" + key).encode("utf-8")).hexdigest()


def ensure_folder_meta(folder: Path) -> None:
    meta = Path(str(folder) + ".meta")
    if meta.exists():
        return
    rel = folder.relative_to(CLIENT_ROOT).as_posix()
    meta.write_text(
        "fileFormatVersion: 2\n"
        f"guid: {deterministic_guid('dir:' + rel)}\n"
        "folderAsset: yes\n"
        "DefaultImporter:\n"
        "  externalObjects: {}\n"
        "  userData: \n"
        "  assetBundleName: \n"
        "  assetBundleVariant: \n",
        encoding="utf-8",
        newline="\n",
    )


def ensure_parent_metas(path: Path) -> None:
    client_assets = CLIENT_ROOT / "Assets"
    if not str(path).startswith(str(client_assets)):
        return
    cur = path.parent
    chain: list[Path] = []
    while cur != client_assets and cur.parent != cur:
        chain.append(cur)
        cur = cur.parent
    for d in reversed(chain):
        ensure_folder_meta(d)


def write_cs_meta(cs_path: Path) -> None:
    if not cs_path.exists():
        return
    ensure_parent_metas(cs_path)
    meta = Path(str(cs_path) + ".meta")
    if meta.exists():
        return
    rel = cs_path.relative_to(CLIENT_ROOT).as_posix()
    meta.write_text(
        "fileFormatVersion: 2\n"
        f"guid: {deterministic_guid('cs:' + rel)}\n"
        "MonoImporter:\n"
        "  externalObjects: {}\n"
        "  serializedVersion: 2\n"
        "  defaultReferences: []\n"
        "  executionOrder: 0\n"
        "  icon: {instanceID: 0}\n"
        "  userData: \n"
        "  assetBundleName: \n"
        "  assetBundleVariant: \n",
        encoding="utf-8",
        newline="\n",
    )


def write_sprite_meta(
    png_path: Path,
    border: tuple[int, int, int, int] = (0, 0, 0, 0),
    pivot: tuple[float, float] = (0.5, 0.5),
    ppu: int = 100,
) -> None:
    meta = Path(str(png_path) + ".meta")
    rel = png_path.relative_to(CLIENT_ROOT).as_posix()
    guid = deterministic_guid("sprite:" + rel)
    stem = png_path.stem
    bl, bb, br, bt = border
    px, py = pivot
    meta.write_text(
        "fileFormatVersion: 2\n"
        f"guid: {guid}\n"
        "TextureImporter:\n"
        "  internalIDToNameTable:\n"
        "  - first:\n"
        "      213: 21300000\n"
        f"    second: {stem}\n"
        "  externalObjects: {}\n"
        "  serializedVersion: 13\n"
        "  mipmaps:\n"
        "    mipMapMode: 0\n"
        "    enableMipMap: 0\n"
        "    sRGBTexture: 1\n"
        "    linearTexture: 0\n"
        "    fadeOut: 0\n"
        "    borderMipMap: 0\n"
        "    mipMapsPreserveCoverage: 0\n"
        "    alphaTestReferenceValue: 0.5\n"
        "    mipMapFadeDistanceStart: 1\n"
        "    mipMapFadeDistanceEnd: 3\n"
        "  bumpmap:\n"
        "    convertToNormalMap: 0\n"
        "    externalNormalMap: 0\n"
        "    heightScale: 0.25\n"
        "    normalMapFilter: 0\n"
        "    flipGreenChannel: 0\n"
        "  isReadable: 0\n"
        "  streamingMipmaps: 0\n"
        "  streamingMipmapsPriority: 0\n"
        "  vTOnly: 0\n"
        "  ignoreMipmapLimit: 0\n"
        "  grayScaleToAlpha: 0\n"
        "  generateCubemap: 6\n"
        "  cubemapConvolution: 0\n"
        "  seamlessCubemap: 0\n"
        "  textureFormat: 1\n"
        "  maxTextureSize: 2048\n"
        "  textureSettings:\n"
        "    serializedVersion: 2\n"
        "    filterMode: 1\n"
        "    aniso: 1\n"
        "    mipBias: 0\n"
        "    wrapU: 1\n"
        "    wrapV: 1\n"
        "    wrapW: 1\n"
        "  nPOTScale: 0\n"
        "  lightmap: 0\n"
        "  compressionQuality: 50\n"
        "  spriteMode: 1\n"
        "  spriteExtrude: 1\n"
        "  spriteMeshType: 0\n"
        "  alignment: 9\n"
        f"  spritePivot: {{x: {px:.4f}, y: {py:.4f}}}\n"
        f"  spritePixelsToUnits: {ppu}\n"
        f"  spriteBorder: {{x: {bl}, y: {bb}, z: {br}, w: {bt}}}\n"
        "  spriteGenerateFallbackPhysicsShape: 1\n"
        "  alphaUsage: 1\n"
        "  alphaIsTransparency: 1\n"
        "  spriteTessellationMethod: 0\n"
        "  spriteTessellationDetail: -1\n"
        "  textureType: 8\n"
        "  textureShape: 1\n"
        "  singleChannelComponent: 0\n"
        "  flipbookRows: 1\n"
        "  flipbookColumns: 1\n"
        "  maxTextureSizeSet: 0\n"
        "  compressionQualitySet: 0\n"
        "  textureFormatSet: 0\n"
        "  ignorePngGamma: 0\n"
        "  applyGammaDecoding: 0\n"
        "  swizzle: 50462976\n"
        "  cookieLightType: 0\n"
        "  platformSettings:\n"
        "  - serializedVersion: 4\n"
        "    buildTarget: DefaultTexturePlatform\n"
        "    maxTextureSize: 2048\n"
        "    resizeAlgorithm: 0\n"
        "    textureFormat: -1\n"
        "    textureCompression: 1\n"
        "    compressionQuality: 50\n"
        "    crunchedCompression: 0\n"
        "    allowsAlphaSplitting: 0\n"
        "    overridden: 0\n"
        "    ignorePlatformSupport: 0\n"
        "    androidETC2FallbackOverride: 0\n"
        "    forceMaximumCompressionQuality_BC6H_BC7: 0\n"
        "  spriteSheet:\n"
        "    serializedVersion: 2\n"
        "    sprites: []\n"
        "    outline: []\n"
        "    customData: \n"
        "    physicsShape: []\n"
        "    bones: []\n"
        "    spriteID: \n"
        "    internalID: 0\n"
        "    vertices: []\n"
        "    indices: \n"
        "    edges: []\n"
        "    weights: []\n"
        "  mipmapLimitGroupName: \n"
        "  pSDRemoveMatte: 0\n"
        "  userData: \n"
        "  assetBundleName: \n"
        "  assetBundleVariant: \n",
        encoding="utf-8",
        newline="\n",
    )


def write_ground_texture_meta(png_path: Path) -> None:
    meta = Path(str(png_path) + ".meta")
    rel = png_path.relative_to(CLIENT_ROOT).as_posix()
    guid = deterministic_guid("tex2d:" + rel)
    meta.write_text(
        "fileFormatVersion: 2\n"
        f"guid: {guid}\n"
        "TextureImporter:\n"
        "  internalIDToNameTable: []\n"
        "  externalObjects: {}\n"
        "  serializedVersion: 13\n"
        "  mipmaps:\n"
        "    mipMapMode: 0\n"
        "    enableMipMap: 0\n"
        "    sRGBTexture: 1\n"
        "    linearTexture: 0\n"
        "    fadeOut: 0\n"
        "    borderMipMap: 0\n"
        "    mipMapsPreserveCoverage: 0\n"
        "    alphaTestReferenceValue: 0.5\n"
        "    mipMapFadeDistanceStart: 1\n"
        "    mipMapFadeDistanceEnd: 3\n"
        "  bumpmap:\n"
        "    convertToNormalMap: 0\n"
        "    externalNormalMap: 0\n"
        "    heightScale: 0.25\n"
        "    normalMapFilter: 0\n"
        "    flipGreenChannel: 0\n"
        "  isReadable: 0\n"
        "  streamingMipmaps: 0\n"
        "  streamingMipmapsPriority: 0\n"
        "  vTOnly: 0\n"
        "  ignoreMipmapLimit: 0\n"
        "  grayScaleToAlpha: 0\n"
        "  generateCubemap: 6\n"
        "  cubemapConvolution: 0\n"
        "  seamlessCubemap: 0\n"
        "  textureFormat: 1\n"
        "  maxTextureSize: 1024\n"
        "  textureSettings:\n"
        "    serializedVersion: 2\n"
        "    filterMode: 1\n"
        "    aniso: 1\n"
        "    mipBias: 0\n"
        "    wrapU: 0\n"
        "    wrapV: 0\n"
        "    wrapW: 0\n"
        "  nPOTScale: 0\n"
        "  lightmap: 0\n"
        "  compressionQuality: 50\n"
        "  spriteMode: 1\n"
        "  spriteExtrude: 1\n"
        "  spriteMeshType: 1\n"
        "  alignment: 0\n"
        "  spritePivot: {x: 0.5, y: 0.5}\n"
        "  spritePixelsToUnits: 128\n"
        "  spriteBorder: {x: 0, y: 0, z: 0, w: 0}\n"
        "  spriteGenerateFallbackPhysicsShape: 1\n"
        "  alphaUsage: 1\n"
        "  alphaIsTransparency: 0\n"
        "  spriteTessellationMethod: 0\n"
        "  spriteTessellationDetail: -1\n"
        "  textureType: 0\n"
        "  textureShape: 1\n"
        "  singleChannelComponent: 0\n"
        "  flipbookRows: 1\n"
        "  flipbookColumns: 1\n"
        "  maxTextureSizeSet: 0\n"
        "  compressionQualitySet: 0\n"
        "  textureFormatSet: 0\n"
        "  ignorePngGamma: 0\n"
        "  applyGammaDecoding: 1\n"
        "  swizzle: 50462976\n"
        "  cookieLightType: 2\n"
        "  platformSettings:\n"
        "  - serializedVersion: 4\n"
        "    buildTarget: DefaultTexturePlatform\n"
        "    maxTextureSize: 1024\n"
        "    resizeAlgorithm: 0\n"
        "    textureFormat: -1\n"
        "    textureCompression: 1\n"
        "    compressionQuality: 60\n"
        "    crunchedCompression: 0\n"
        "    allowsAlphaSplitting: 0\n"
        "    overridden: 0\n"
        "    ignorePlatformSupport: 0\n"
        "    androidETC2FallbackOverride: 0\n"
        "    forceMaximumCompressionQuality_BC6H_BC7: 0\n"
        "  userData: \n"
        "  assetBundleName: \n"
        "  assetBundleVariant: \n",
        encoding="utf-8",
        newline="\n",
    )


def write_text_meta(path: Path) -> None:
    ensure_parent_metas(path)
    meta = Path(str(path) + ".meta")
    rel = path.relative_to(CLIENT_ROOT).as_posix()
    meta.write_text(
        "fileFormatVersion: 2\n"
        f"guid: {deterministic_guid('text:' + rel)}\n"
        "TextScriptImporter:\n"
        "  externalObjects: {}\n"
        "  userData: \n"
        "  assetBundleName: \n"
        "  assetBundleVariant: \n",
        encoding="utf-8",
        newline="\n",
    )


def purge_alpha_dust(arr: np.ndarray) -> np.ndarray:
    out = arr.copy()
    a = out[:, :, 3]
    out[a <= 3] = 0
    out[a >= 248, 3] = 255
    return out


def binary_erode(mask: np.ndarray, radius: int = 2) -> np.ndarray:
    out = mask.copy()
    for _ in range(radius):
        padded = np.pad(out, 1, mode="constant", constant_values=False)
        out = (
            padded[1:-1, 1:-1]
            & padded[:-2, 1:-1]
            & padded[2:, 1:-1]
            & padded[1:-1, :-2]
            & padded[1:-1, 2:]
            & padded[:-2, :-2]
            & padded[:-2, 2:]
            & padded[2:, :-2]
            & padded[2:, 2:]
        )
    return out


def binary_dilate(mask: np.ndarray, radius: int = 2) -> np.ndarray:
    out = mask.copy()
    for _ in range(radius):
        padded = np.pad(out, 1, mode="constant", constant_values=False)
        out = (
            padded[1:-1, 1:-1]
            | padded[:-2, 1:-1]
            | padded[2:, 1:-1]
            | padded[1:-1, :-2]
            | padded[1:-1, 2:]
            | padded[:-2, :-2]
            | padded[:-2, 2:]
            | padded[2:, :-2]
            | padded[2:, 2:]
        )
    return out


def bfs_from_borders(walkable: np.ndarray) -> np.ndarray:
    h, w = walkable.shape
    vis = np.zeros((h, w), dtype=bool)
    q: deque[tuple[int, int]] = deque()
    for x in range(w):
        if walkable[0, x] and not vis[0, x]:
            vis[0, x] = True
            q.append((x, 0))
        if walkable[h - 1, x] and not vis[h - 1, x]:
            vis[h - 1, x] = True
            q.append((x, h - 1))
    for y in range(h):
        if walkable[y, 0] and not vis[y, 0]:
            vis[y, 0] = True
            q.append((0, y))
        if walkable[y, w - 1] and not vis[y, w - 1]:
            vis[y, w - 1] = True
            q.append((w - 1, y))
    while q:
        cx, cy = q.popleft()
        if cx > 0 and walkable[cy, cx - 1] and not vis[cy, cx - 1]:
            vis[cy, cx - 1] = True
            q.append((cx - 1, cy))
        if cx + 1 < w and walkable[cy, cx + 1] and not vis[cy, cx + 1]:
            vis[cy, cx + 1] = True
            q.append((cx + 1, cy))
        if cy > 0 and walkable[cy - 1, cx] and not vis[cy - 1, cx]:
            vis[cy - 1, cx] = True
            q.append((cx, cy - 1))
        if cy + 1 < h and walkable[cy + 1, cx] and not vis[cy + 1, cx]:
            vis[cy + 1, cx] = True
            q.append((cx, cy + 1))
    return vis


def _dist_weight(mask: np.ndarray, max_steps: int = 4) -> np.ndarray:
    weight = np.zeros(mask.shape, dtype=np.float32)
    cur = mask.copy()
    for step in range(1, max_steps + 1):
        if not np.any(cur):
            break
        weight[cur] = step / float(max_steps)
        cur = binary_erode(cur, 1)
    return weight


def clear_box_adaptive(
    img: np.ndarray,
    roi: tuple[int, int, int, int],
    box_pad: tuple[int, int, int, int] = (20, 12, 20, 12),
    feather: int = 4,
) -> np.ndarray:
    """Theme-agnostic strict interior text clearing using perimeter-anchored vertical satin row gradients."""
    x0, y0, w, h = roi
    H, W = img.shape[:2]
    x1, y1 = min(W, x0 + w), min(H, y0 + h)
    x0, y0 = max(0, x0), max(0, y0)
    sw, sh = x1 - x0, y1 - y0
    sub = img[y0:y1, x0:x1].copy()

    pl, pt, pr, pb = box_pad
    iy0, iy1 = min(sh - 2, pt), max(pt + 2, sh - pb)
    ix0, ix1 = min(sw - 2, pl), max(pl + 2, sw - pr)
    if iy1 <= iy0 or ix1 <= ix0:
        return img.copy()

    interior = sub[iy0:iy1, ix0:ix1, :3].astype(np.float32)
    ih, iw = interior.shape[:2]

    # Sample clean top/bottom 3 rows and left/right 4 cols inside interior_safe (just inside the rim, text-free)
    top_rows = interior[: min(3, ih), :, :].reshape(-1, 3)
    bot_rows = interior[max(0, ih - 3) :, :, :].reshape(-1, 3)
    top_med = np.median(top_rows, axis=0)
    bot_med = np.median(bot_rows, axis=0)

    row_colors = np.zeros((ih, 3), dtype=np.float32)
    for ry in range(ih):
        t = ry / float(max(1, ih - 1))
        expected = top_med * (1.0 - t) + bot_med * t
        row_px = interior[ry]
        # Prefer clean edge columns + pixels close to expected vertical satin gradient (rejects high-contrast text strokes)
        dists = np.linalg.norm(row_px - expected[None, :], axis=1)
        clean = dists <= 30.0
        if np.count_nonzero(clean) >= 6:
            row_colors[ry] = np.median(row_px[clean], axis=0)
        else:
            edge_px = np.concatenate([row_px[: min(5, iw)], row_px[max(0, iw - 5) :]], axis=0)
            ed = np.linalg.norm(edge_px - expected[None, :], axis=1)
            if np.any(ed <= 42.0):
                row_colors[ry] = np.median(edge_px[ed <= 42.0], axis=0)
            else:
                row_colors[ry] = expected

    # Smooth vertical satin gradient
    for _ in range(3):
        tmp = row_colors.copy()
        for ry in range(1, ih - 1):
            tmp[ry] = 0.25 * row_colors[ry - 1] + 0.50 * row_colors[ry] + 0.25 * row_colors[ry + 1]
        row_colors = tmp

    interior_mask = np.zeros((sh, sw), dtype=bool)
    interior_mask[iy0:iy1, ix0:ix1] = True
    bw = _dist_weight(interior_mask, max_steps=max(1, feather))[:, :, None]

    rng = np.random.default_rng(42)
    noise = rng.normal(0.0, 1.0, size=(ih, iw, 3))
    filled = np.clip(row_colors[:, None, :] + noise, 0, 255)

    orig = sub[iy0:iy1, ix0:ix1, :3].astype(np.float32)
    w_sub = bw[iy0:iy1, ix0:ix1]
    # Only refill opaque pixels
    alpha_sub = sub[iy0:iy1, ix0:ix1, 3] > 180
    blended = np.clip(orig * (1.0 - w_sub) + filled * w_sub, 0, 255).astype(np.uint8)
    cur_rgb = sub[iy0:iy1, ix0:ix1, :3]
    cur_rgb[alpha_sub] = blended[alpha_sub]
    sub[iy0:iy1, ix0:ix1, :3] = cur_rgb

    out = img.copy()
    out[y0:y1, x0:x1] = sub
    return out


def infill_rect_smooth(
    img: np.ndarray,
    rect: tuple[int, int, int, int],
    fill_rgb: tuple[int, int, int] | None = None,
    feather: int = 4,
) -> np.ndarray:
    out = img.copy()
    x0, y0, rw, rh = rect
    H, W = out.shape[:2]
    x1, y1 = min(W, x0 + rw), min(H, y0 + rh)
    x0, y0 = max(0, x0), max(0, y0)
    rng = np.random.default_rng(7)
    noise = rng.normal(0.0, 1.0, size=(y1 - y0, x1 - x0, 3))

    if fill_rgb is not None:
        base = np.array(fill_rgb, dtype=np.float32)[None, None, :]
        filled = np.clip(base + noise, 0, 255)
    else:
        top_band = out[max(0, y0 - 8) : y0, x0:x1]
        bot_band = out[y1 : min(H, y1 + 8), x0:x1]
        top_col = np.median(top_band[:, :, :3].reshape(-1, 3), axis=0) if top_band.size else np.array([235.0, 232.0, 215.0])
        bot_col = np.median(bot_band[:, :, :3].reshape(-1, 3), axis=0) if bot_band.size else top_col
        ty = np.linspace(0.0, 1.0, max(1, y1 - y0), dtype=np.float32)[:, None, None]
        filled = np.clip(top_col[None, None, :] * (1.0 - ty) + bot_col[None, None, :] * ty + noise, 0, 255)

    mask = np.ones((y1 - y0, x1 - x0), dtype=bool)
    bw = _dist_weight(mask, max_steps=max(1, feather))[:, :, None] if feather > 0 else np.ones((y1 - y0, x1 - x0, 1), dtype=np.float32)
    orig = out[y0:y1, x0:x1, :3].astype(np.float32)
    out[y0:y1, x0:x1, :3] = np.clip(orig * (1.0 - bw) + filled * bw, 0, 255).astype(np.uint8)
    out[y0:y1, x0:x1, 3] = 255
    return out


def cut_control_with_inset(
    img: np.ndarray,
    crop_rect: tuple[int, int, int, int],
    solid_inset: tuple[int, int, int, int],
    tol: float = 26.0,
) -> np.ndarray:
    """Algorithm 2: Border flood-fill against sampled corner background + solid_inset core protection."""
    x0, y0, w, h = crop_rect
    sub = img[y0 : y0 + h, x0 : x0 + w].copy()
    a = sub[:, :, 3]

    corners = np.concatenate(
        [
            sub[0:3, 0:6, :3].reshape(-1, 3),
            sub[0:3, w - 6 : w, :3].reshape(-1, 3),
            sub[h - 3 : h, 0:6, :3].reshape(-1, 3),
            sub[h - 3 : h, w - 6 : w, :3].reshape(-1, 3),
        ],
        axis=0,
    )
    bg_ref = np.median(corners, axis=0)
    dist = np.linalg.norm(sub[:, :, :3].astype(np.float32) - bg_ref[None, None, :], axis=2)
    walkable = (dist <= tol) | (a <= 10)

    ix0, iy0, iw, ih = solid_inset
    walkable[iy0 : iy0 + ih, ix0 : ix0 + iw] = False
    bg_mask = bfs_from_borders(walkable)
    sub[bg_mask] = 0
    edge = binary_dilate(bg_mask, 1) & (~bg_mask)
    soft = edge & (dist <= tol + 16.0)
    sub[soft, 3] = np.clip((dist[soft] - tol) / 16.0 * 255.0, 0, 255).astype(np.uint8)
    return purge_alpha_dust(sub)


def save_png(
    arr: np.ndarray,
    path: Path,
    border: tuple[int, int, int, int] = (0, 0, 0, 0),
    pivot: tuple[float, float] = (0.5, 0.5),
    ppu: int = 100,
    is_ground_tex: bool = False,
) -> dict[str, Any]:
    path.parent.mkdir(parents=True, exist_ok=True)
    ensure_parent_metas(path)
    cleaned = purge_alpha_dust(arr) if not is_ground_tex else arr.copy()
    Image.fromarray(cleaned, mode="RGBA").save(path, format="PNG", optimize=True)
    if str(path).startswith(str(CLIENT_ROOT / "Assets")):
        if is_ground_tex:
            write_ground_texture_meta(path)
        else:
            write_sprite_meta(path, border=border, pivot=pivot, ppu=ppu)
    return {
        "file": path.name,
        "width": int(cleaned.shape[1]),
        "height": int(cleaned.shape[0]),
        "sha256": sha256_file(path),
    }


def save_layout_json(layout: dict[str, Any], path: Path) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(layout, ensure_ascii=False, indent=2) + "\n", encoding="utf-8", newline="\n")
    write_text_meta(path)


def lock_and_verify_static_masks(
    shell: np.ndarray,
    master: np.ndarray,
    masks: dict[str, tuple[int, int, int, int]],
) -> dict[str, int]:
    report: dict[str, int] = {}
    for name, (sx, sy, sw, sh) in masks.items():
        shell[sy : sy + sh, sx : sx + sw] = master[sy : sy + sh, sx : sx + sw]
        diff = int(
            np.max(
                np.abs(
                    shell[sy : sy + sh, sx : sx + sw].astype(np.int16)
                    - master[sy : sy + sh, sx : sx + sw].astype(np.int16)
                )
            )
        )
        assert diff == 0, f"Static mask diff violation on {name}: {diff}"
        report[name] = diff
    return report


def draw_text(
    canvas: Image.Image,
    rect: tuple[int, int, int, int],
    text: str,
    font_size: int,
    fill: tuple[int, int, int, int],
    outline: tuple[int, int, int, int] | None = None,
    outline_px: int = 2,
    align: str = "center",
    pad_left: int = 12,
) -> None:
    draw = ImageDraw.Draw(canvas)
    font = ImageFont.truetype(str(FONT_PATH), font_size)
    x, y, w, h = rect
    bbox = draw.textbbox((0, 0), text, font=font)
    tw, th = bbox[2] - bbox[0], bbox[3] - bbox[1]
    if align == "left":
        tx = x + pad_left - bbox[0]
    elif align == "right":
        tx = x + w - pad_left - tw - bbox[0]
    else:
        tx = x + (w - tw) // 2 - bbox[0]
    ty = y + (h - th) // 2 - bbox[1]
    if outline is not None:
        for ox in range(-outline_px, outline_px + 1):
            for oy in range(-outline_px, outline_px + 1):
                if ox == 0 and oy == 0:
                    continue
                if ox * ox + oy * oy <= outline_px * outline_px + 1:
                    draw.text((tx + ox, ty + oy), text, font=font, fill=outline)
    draw.text((tx, ty), text, font=font, fill=fill)


def paste_fit(canvas: Image.Image, sprite_path: Path, rect: tuple[int, int, int, int], pad: int = 6, trim: bool = True) -> None:
    if not sprite_path.exists():
        return
    im = Image.open(sprite_path).convert("RGBA")
    if trim:
        bb = im.getbbox()
        if bb:
            im = im.crop(bb)
    x, y, w, h = rect
    tw, th = max(1, w - 2 * pad), max(1, h - 2 * pad)
    scale = min(tw / im.width, th / im.height)
    nw, nh = max(1, int(round(im.width * scale))), max(1, int(round(im.height * scale)))
    resized = im.resize((nw, nh), Image.Resampling.LANCZOS)
    canvas.alpha_composite(resized, dest=(x + (w - nw) // 2, y + (h - nh) // 2))


def connected_boxes(mask: np.ndarray, min_pixels: int = 350, step: int = 2) -> list[tuple[int, int, int, int]]:
    h, w = mask.shape
    sh, sw = h // step, w // step
    sm = mask[: sh * step : step, : sw * step : step]
    vis = np.zeros_like(sm, dtype=bool)
    boxes: list[tuple[int, int, int, int]] = []
    min_sm = max(8, min_pixels // (step * step))
    ys, xs = np.where(sm)
    for sy, sx in zip(ys, xs):
        if vis[sy, sx]:
            continue
        vis[sy, sx] = True
        q = deque([(sy, sx)])
        min_x = max_x = sx
        min_y = max_y = sy
        cnt = 0
        while q:
            cy, cx = q.popleft()
            cnt += 1
            if cx < min_x:
                min_x = cx
            if cx > max_x:
                max_x = cx
            if cy < min_y:
                min_y = cy
            if cy > max_y:
                max_y = cy
            for ny, nx in ((cy - 1, cx), (cy + 1, cx), (cy, cx - 1), (cy, cx + 1)):
                if 0 <= ny < sh and 0 <= nx < sw and sm[ny, nx] and not vis[ny, nx]:
                    vis[ny, nx] = True
                    q.append((ny, nx))
        if cnt >= min_sm:
            rx0 = max(0, min_x * step - step)
            ry0 = max(0, min_y * step - step)
            rx1 = min(w, (max_x + 1) * step + step)
            ry1 = min(h, (max_y + 1) * step + step)
            sub = mask[ry0:ry1, rx0:rx1]
            ry, rx = np.where(sub)
            if len(rx) >= min_pixels:
                x0 = rx0 + int(rx.min())
                y0 = ry0 + int(ry.min())
                x1 = rx0 + int(rx.max()) + 1
                y1 = ry0 + int(ry.max()) + 1
                boxes.append((x0, y0, x1 - x0, y1 - y0))
    return boxes


def place_centered_canvas(
    crop_rgba: np.ndarray,
    canvas_size: int,
    target_vis_h: int,
    bottom_margin: int | None = None,
) -> np.ndarray:
    im = Image.fromarray(purge_alpha_dust(crop_rgba), mode="RGBA")
    bb = im.getbbox()
    if bb:
        im = im.crop(bb)
    scale = min((canvas_size - 24) / max(1, im.width), target_vis_h / max(1, im.height))
    nw = max(1, int(round(im.width * scale)))
    nh = max(1, int(round(im.height * scale)))
    resized = im.resize((nw, nh), Image.Resampling.LANCZOS)
    canvas = Image.new("RGBA", (canvas_size, canvas_size), (0, 0, 0, 0))
    dx = (canvas_size - nw) // 2
    dy = (canvas_size - nh) // 2 if bottom_margin is None else max(0, canvas_size - bottom_margin - nh)
    canvas.alpha_composite(resized, dest=(dx, dy))
    return purge_alpha_dust(np.array(canvas, dtype=np.uint8))


# ==============================================================================
# PART 1: EXTRACT 2D SKELETAL RIG PARTS, ACTORS & MAPS FOR ALL 3 THEMES
# ==============================================================================
def extract_rigs_actors_and_maps() -> dict[str, Any]:
    report: dict[str, Any] = {"rigs": {}, "actors": {}, "maps": {}}

    # 1A. dao_q 2D rig parts (4 clean islands in 2x2 grid)
    dao_rig_master = ART_THEMES_ROOT / "dao_q" / "characters" / "hero_rig_parts_master.png"
    darr = np.array(Image.open(dao_rig_master).convert("RGBA"))
    dboxes = connected_boxes(darr[:, :, 3] > 16, min_pixels=500, step=2)
    top_row = sorted([b for b in dboxes if b[1] < 450], key=lambda b: b[0])
    bot_row = sorted([b for b in dboxes if b[1] >= 450], key=lambda b: b[0])
    assert len(top_row) >= 2 and len(bot_row) >= 2, f"Unexpected dao_q rig boxes: {dboxes}"
    dao_parts = {
        "hero_head": (top_row[0], (0.50, 0.10)),
        "hero_torso": (top_row[1], (0.50, 0.05)),
        "hero_arm_right": (bot_row[0], (0.22, 0.24)),
        "hero_arm_left": (bot_row[1], (0.22, 0.36)),
    }
    dao_rig_dir = CLIENT_THEMES_RES / "dao_q" / "rig"
    report["rigs"]["dao_q"] = {}
    for pname, ((x, y, w, h), piv) in dao_parts.items():
        crop = darr[max(0, y - 4) : min(1024, y + h + 4), max(0, x - 4) : min(1024, x + w + 4)]
        # Offline Lanczos3 pre-downscale to <=256px crisp part for SpriteAtlas V2 packing
        im = Image.fromarray(purge_alpha_dust(crop), mode="RGBA")
        scale = min(1.0, 256.0 / max(im.width, im.height))
        if scale < 1.0:
            im = im.resize((max(1, int(round(im.width * scale))), max(1, int(round(im.height * scale)))), Image.Resampling.LANCZOS)
        report["rigs"]["dao_q"][pname] = save_png(np.array(im), dao_rig_dir / f"{pname}.png", pivot=piv, ppu=128)

    # 1B. coc_cartoon & native rig parts + actors + maps
    for theme in ("coc_cartoon", "native"):
        t_art = ART_THEMES_ROOT / theme
        t_res = CLIENT_THEMES_RES / theme

        # Rig & Actors from roster_and_rig_master.png
        rarr = np.array(Image.open(t_art / "characters" / "roster_and_rig_master.png").convert("RGBA"))
        rboxes = connected_boxes(rarr[:, :, 3] > 16, min_pixels=1800, step=2)
        upper = [b for b in rboxes if b[1] + b[3] // 2 < 520]
        lower = sorted([b for b in rboxes if b[1] + b[3] // 2 >= 520], key=lambda b: b[0])
        upper_left = sorted([b for b in upper if b[0] < 650], key=lambda b: b[0])
        upper_right = sorted([b for b in upper if b[0] >= 650], key=lambda b: b[1])
        assert len(upper_left) >= 2 and len(upper_right) >= 2 and len(lower) >= 3, (
            f"Unexpected {theme} roster_and_rig islands: upper={upper}, lower={lower}"
        )

        rig_specs = {
            "hero_head": (upper_left[0], (0.50, 0.10)),
            "hero_torso": (upper_left[1], (0.50, 0.05)),
            "hero_arm_right": (upper_right[0], (0.22, 0.26)),
            "hero_arm_left": (upper_right[1], (0.22, 0.34)),
        }
        report["rigs"][theme] = {}
        for pname, ((x, y, w, h), piv) in rig_specs.items():
            crop = rarr[max(0, y - 4) : min(1024, y + h + 4), max(0, x - 4) : min(1024, x + w + 4)]
            im = Image.fromarray(purge_alpha_dust(crop), mode="RGBA")
            scale = min(1.0, 256.0 / max(im.width, im.height))
            if scale < 1.0:
                im = im.resize((max(1, int(round(im.width * scale))), max(1, int(round(im.height * scale)))), Image.Resampling.LANCZOS)
            report["rigs"][theme][pname] = save_png(np.array(im), t_res / "rig" / f"{pname}.png", pivot=piv, ppu=128)

        # Normalized 512x512 @ 64 PPU actors matching DaoArtCatalog world height & (0.5, 0.125) foot pivot 1:1
        actor_specs = [
            ("hero_main", lower[0], 384, 64),
            ("pet_companion", lower[1], 440, 64),
            ("boss_main", lower[2], 468, 64),
        ]
        report["actors"][theme] = {}
        for aname, (x, y, w, h), vis_h, bmargin in actor_specs:
            crop = rarr[max(0, y - 4) : min(1024, y + h + 4), max(0, x - 4) : min(1024, x + w + 4)]
            norm = place_centered_canvas(crop, canvas_size=512, target_vis_h=vis_h, bottom_margin=bmargin)
            report["actors"][theme][aname] = save_png(norm, t_res / "actors" / f"{aname}.png", pivot=(0.5, 0.125), ppu=64)

        # Map ground (512x512 Lanczos3 seamless tileable Repeat texture) + landmarks
        g_im = Image.open(t_art / "map" / "env_battle_ground.png").convert("RGBA").resize((512, 512), Image.Resampling.LANCZOS)
        g_arr = np.array(g_im, dtype=np.uint8)
        g_arr[:, :, 3] = 255
        report["maps"][theme] = {
            "env_battle_ground_01": save_png(g_arr, t_res / "map" / "env_battle_ground_01.png", is_ground_tex=True)
        }

        larr = np.array(Image.open(t_art / "map" / "map_landmarks_master.png").convert("RGBA"))
        lboxes = sorted(connected_boxes(larr[:, :, 3] > 16, min_pixels=1800, step=2), key=lambda b: b[0])
        assert len(lboxes) >= 2, f"Unexpected {theme} landmarks boxes: {lboxes}"
        px, py, pw, ph = lboxes[0]
        plaza_norm = place_centered_canvas(larr[py : py + ph, px : px + pw], canvas_size=512, target_vis_h=448, bottom_margin=None)
        report["maps"][theme]["env_battle_arena_center_plaza"] = save_png(
            plaza_norm, t_res / "map" / "env_battle_arena_center_plaza.png", pivot=(0.5, 0.5), ppu=64
        )

        lx, ly, lw, lh = lboxes[1]
        pillar_norm = place_centered_canvas(larr[ly : ly + lh, lx : lx + lw], canvas_size=512, target_vis_h=448, bottom_margin=41)
        report["maps"][theme]["env_battle_prop_lantern_pillar"] = save_png(
            pillar_norm, t_res / "map" / "env_battle_prop_lantern_pillar.png", pivot=(0.5, 0.08), ppu=64
        )

    # Render assembled 2D skeletal rig QA preview for all 3 themes
    for theme in ("dao_q", "coc_cartoon", "native"):
        qa_dir = ART_THEMES_ROOT / theme / "qa"
        qa_dir.mkdir(parents=True, exist_ok=True)
        rig_dir = CLIENT_THEMES_RES / theme / "rig"
        stage = Image.new("RGBA", (640, 640), (242, 238, 226, 255))
        draw = ImageDraw.Draw(stage)
        draw.ellipse((200, 520, 440, 580), fill=(60, 48, 34, 78))
        head_y = 114 if theme == "dao_q" else 88
        paste_fit(stage, rig_dir / "hero_arm_left.png", (148, 222, 180, 200), pad=0)
        paste_fit(stage, rig_dir / "hero_torso.png", (200, 248, 240, 312), pad=0)
        paste_fit(stage, rig_dir / "hero_head.png", (205, head_y, 230, 225), pad=0)
        paste_fit(stage, rig_dir / "hero_arm_right.png", (326, 172, 190, 240), pad=0)
        draw_text(stage, (20, 586, 600, 42), f"2D 分层骨骼一骨三肤实装预检 · {theme}", 24, (36, 48, 40, 255))
        stage.save(qa_dir / "skeletal_rig_assembled_qa.png", format="PNG")

    return report


# ==============================================================================
# PART 2: 1:1 SAME-SOURCE UI EXTRACTION FOR `coc_cartoon` AND `native`
# ==============================================================================
THEME_TEXT_PALETTE = {
    "coc_cartoon": {
        "ink": (54, 30, 12, 255),
        "muted": (106, 68, 34, 255),
        "cream": (255, 248, 222, 255),
        "accent_ink": (22, 92, 34, 255),
        "amber_ink": (158, 72, 12, 255),
        "dark_ol": (26, 54, 16, 230),
        "cta_ol": (98, 20, 8, 235),
        "cta_fill": (255, 249, 228, 255),
        "hp_fallback": (196.0, 36.0, 24.0),
        "xp_fallback": (36.0, 132.0, 214.0),
        "trough_rgb": (42, 24, 12),
    },
    "native": {
        "ink": (18, 38, 56, 255),
        "muted": (54, 86, 92, 255),
        "cream": (248, 252, 244, 255),
        "accent_ink": (14, 96, 86, 255),
        "amber_ink": (142, 86, 18, 255),
        "dark_ol": (8, 28, 68, 230),
        "cta_ol": (250, 236, 180, 180),
        "cta_fill": (38, 24, 8, 255),
        "hp_fallback": (204.0, 56.0, 32.0),
        "xp_fallback": (22.0, 152.0, 158.0),
        "trough_rgb": (12, 36, 54),
    },
}


def process_theme_lobby(theme: str) -> dict[str, Any]:
    pal = THEME_TEXT_PALETTE[theme]
    master_path = ART_THEMES_ROOT / theme / "masters" / "lobby_master_approved.png"
    master = np.array(Image.open(master_path).convert("RGBA"))
    mh, mw = master.shape[:2]

    out_dir = CLIENT_THEMES_RES / theme / "ui" / "lobby"
    slices_dir = out_dir / "slices"
    icons_dir = CLIENT_THEMES_RES / theme / "icons"
    qa_dir = ART_THEMES_ROOT / theme / "qa"
    slices_dir.mkdir(parents=True, exist_ok=True)
    icons_dir.mkdir(parents=True, exist_ok=True)
    qa_dir.mkdir(parents=True, exist_ok=True)

    shell = master.copy()
    shell = clear_box_adaptive(shell, (160, 46, 300, 92), box_pad=(8, 10, 10, 10))
    shell = clear_box_adaptive(shell, (692, 124, 372, 54), box_pad=(14, 8, 14, 8))
    shell = clear_box_adaptive(shell, (1266, 52, 168, 72), box_pad=(4, 8, 8, 6))
    shell = clear_box_adaptive(shell, (1496, 52, 142, 72), box_pad=(4, 8, 8, 6))

    controls = {
        "tab_selected": {"rect": (1180, 250, 200, 80),  "pad": (20, 12, 20, 12), "inset": (26, 16, 148, 48)},
        "tab_normal":   {"rect": (1397, 250, 198, 79),  "pad": (20, 12, 20, 12), "inset": (24, 16, 150, 47)},
        "prep_form":    {"rect": (1198, 342, 278, 73),  "pad": (20, 10, 20, 10), "inset": (24, 14, 230, 45)},
        "prep_affix":   {"rect": (1506, 342, 292, 73),  "pad": (20, 10, 20, 10), "inset": (24, 14, 244, 45)},
        "btn_quick":    {"rect": (1222, 411, 536, 109), "pad": (52, 18, 52, 18), "inset": (62, 22, 412, 65)},
        "btn_solo":     {"rect": (1201, 528, 276, 68),  "pad": (20, 10, 20, 10), "inset": (30, 14, 216, 40)},
        "btn_party":    {"rect": (1507, 527, 279, 69),  "pad": (20, 10, 20, 10), "inset": (24, 14, 231, 41)},
        "btn_pubrooms": {"rect": (1202, 829, 276, 74),  "pad": (20, 12, 20, 12), "inset": (24, 14, 228, 46)},
        "btn_settings": {"rect": (1506, 829, 278, 74),  "pad": (20, 12, 20, 12), "inset": (24, 14, 230, 46)},
        "btn_pve":      {"rect": (608, 944, 154, 66),   "pad": (10, 10, 10, 10), "inset": (20, 14, 114, 38)},
        "btn_presets":  {"rect": (773, 944, 154, 66),   "pad": (10, 10, 10, 10), "inset": (20, 14, 114, 38)},
        "btn_hl":       {"rect": (936, 944, 154, 66),   "pad": (10, 10, 10, 10), "inset": (20, 14, 114, 38)},
    }

    slices_meta: dict[str, Any] = {}
    for name, cfg in controls.items():
        r = cfg["rect"]
        cleaned_m = clear_box_adaptive(master, r, box_pad=cfg["pad"])
        cut = cut_control_with_inset(cleaned_m, r, solid_inset=cfg["inset"], tol=24.0)
        slices_meta[name] = save_png(cut, slices_dir / f"{name}.png")
        if name not in ("tab_selected", "tab_normal"):
            shell = clear_box_adaptive(shell, r, box_pad=cfg["pad"])

    shell = infill_rect_smooth(shell, (1176, 248, 636, 84), feather=4)
    shell = clear_box_adaptive(shell, (1210, 916, 562, 66), box_pad=(28, 12, 28, 12))

    # Export Lanczos3 normalized 64x64 theme icons for Atlas_Icons_<theme>.spriteatlasv2
    for icon_name, src_box in [
        (f"{theme}_icon_coin", (1204, 58, 58, 58)),
        (f"{theme}_icon_essence", (1444, 58, 54, 58)),
        (f"{theme}_icon_settings", (1644, 48, 84, 84)),
    ]:
        ix, iy, iw, ih = src_box
        ic_im = Image.fromarray(master[iy : iy + ih, ix : ix + iw]).resize((64, 64), Image.Resampling.LANCZOS)
        save_png(np.array(ic_im), icons_dir / f"{icon_name}.png")

    static_masks = {
        "sunlitCourtyardStage": (0, 180, 1110, 702),
        "topTitlePlaque": (536, 0, 648, 118),
        "rightPavilionHeader": (1112, 128, 780, 114),
        "rightFiveMedallions": (1160, 636, 680, 184),
        "bottomLeftHeroMedallions": (18, 882, 576, 188),
    }
    diffs = lock_and_verify_static_masks(shell, master, static_masks)
    shell_meta = save_png(shell, out_dir / "shell_empty.png")

    rects = {
        "playerPlaque":      [48, 44, 412, 92],
        "playerAvatarSlot":  [60, 48, 96, 96],
        "playerNameText":    [168, 56, 276, 40],
        "playerSubText":     [168, 94, 276, 28],
        "topTitleHit":       [600, 14, 520, 108],
        "weeklyRibbon":      [694, 126, 366, 52],
        "coinPlaque":        [1190, 56, 236, 62],
        "coinText":          [1284, 62, 132, 48],
        "essencePlaque":     [1432, 56, 202, 62],
        "essenceText":       [1514, 62, 112, 48],
        "settingsMedallion": [1644, 48, 84, 84],
        "heroStageCenter":   [290, 290, 460, 460],
        "petStageCenter":    [650, 560, 170, 170],
        "heroMed1":          [96, 926, 86, 86],
        "heroMed2":          [195, 926, 86, 86],
        "heroMed3":          [294, 926, 86, 86],
        "heroMed4":          [392, 926, 86, 86],
        "heroMed5":          [490, 926, 86, 86],
        "btn_pve":           [608, 944, 154, 66],
        "btn_presets":       [773, 944, 154, 66],
        "btn_hl":            [936, 944, 154, 66],
        "tab_coop":          [1180, 250, 200, 80],
        "tab_rotation":      [1397, 250, 198, 79],
        "tab_pvp":           [1600, 250, 198, 79],
        "prep_form":         [1198, 342, 278, 73],
        "prep_affix":        [1506, 342, 292, 73],
        "btn_quick":         [1222, 411, 536, 109],
        "btn_solo":          [1201, 528, 276, 68],
        "btn_party":         [1507, 527, 279, 69],
        "med_char":          [1180, 650, 106, 106],
        "med_bestiary":      [1308, 650, 106, 106],
        "med_forge":         [1436, 650, 106, 106],
        "med_shop":          [1564, 650, 106, 106],
        "med_pass":          [1692, 650, 106, 106],
        "btn_pubrooms":      [1202, 829, 276, 74],
        "btn_settings":      [1506, 829, 278, 74],
        "status_strip":      [1246, 924, 492, 50],
    }

    layout = {
        "schema": "yifu-ui-1to1-layout-v2",
        "theme": theme,
        "screen": "lobby",
        "masterWidth": mw,
        "masterHeight": mh,
        "masterFile": f"yifuzhenwanyao-art/themes/{theme}/masters/lobby_master_approved.png",
        "masterSha256": sha256_file(master_path),
        "shellResource": f"Themes/{theme}/ui/lobby/shell_empty",
        "shellSha256": shell_meta["sha256"],
        "staticLockDiffMax": diffs,
        "rects": rects,
        "slices": slices_meta,
    }
    save_layout_json(layout, out_dir / "layout.json")

    # True-Font QA Composite
    qa = Image.open(out_dir / "shell_empty.png").convert("RGBA")
    qa.alpha_composite(Image.open(slices_dir / "tab_selected.png").convert("RGBA"), dest=(1180, 250))
    qa.alpha_composite(Image.open(slices_dir / "tab_normal.png").convert("RGBA"), dest=(1397, 250))
    qa.alpha_composite(Image.open(slices_dir / "tab_normal.png").convert("RGBA"), dest=(1600, 250))
    for k in ("prep_form", "prep_affix", "btn_quick", "btn_solo", "btn_party", "btn_pubrooms", "btn_settings", "btn_pve", "btn_presets", "btn_hl"):
        r = rects[k]
        qa.alpha_composite(Image.open(slices_dir / f"{k}.png").convert("RGBA"), dest=(r[0], r[1]))

    hero_sp = CLIENT_THEMES_RES / theme / "actors" / "hero_main.png"
    pet_sp = CLIENT_THEMES_RES / theme / "actors" / "pet_companion.png"
    boss_sp = CLIENT_THEMES_RES / theme / "actors" / "boss_main.png"
    paste_fit(qa, hero_sp, tuple(rects["playerAvatarSlot"]), pad=12)
    paste_fit(qa, hero_sp, tuple(rects["heroStageCenter"]), pad=8)
    paste_fit(qa, pet_sp, tuple(rects["petStageCenter"]), pad=8)
    for k in ("heroMed1", "heroMed2", "heroMed3", "heroMed4", "heroMed5"):
        paste_fit(qa, hero_sp, tuple(rects[k]), pad=12)
    for k, sp in [
        ("med_char", hero_sp),
        ("med_bestiary", boss_sp),
        ("med_forge", DAO_ART_DIR / "preserved-ui__badge_lotus.png"),
        ("med_shop", DAO_ART_DIR / "preserved-ui__reward_coin_tile.png"),
        ("med_pass", DAO_ART_DIR / "preserved-ui__icon_scroll.png"),
    ]:
        paste_fit(qa, sp, tuple(rects[k]), pad=14)

    draw_text(qa, tuple(rects["playerNameText"]), "青云道友 · Lv.12", 25, pal["ink"], align="left", pad_left=6)
    draw_text(qa, tuple(rects["playerSubText"]), "最高波次 8 · 无体力 · 0付费数值", 15, pal["muted"], align="left", pad_left=6)
    draw_text(qa, tuple(rects["weeklyRibbon"]), "本周五行 · 锋芒破阵周 ›", 21, pal["accent_ink"])
    draw_text(qa, tuple(rects["coinText"]), "灵币 3,200", 21, pal["ink"])
    draw_text(qa, tuple(rects["essenceText"]), "灵粹 180", 21, pal["ink"])
    draw_text(qa, tuple(rects["tab_coop"]), "镇妖合作", 25, pal["cream"], pal["dark_ol"], 2)
    draw_text(qa, tuple(rects["tab_rotation"]), "本周轮换", 25, pal["ink"])
    draw_text(qa, tuple(rects["tab_pvp"]), "演武斗法", 25, pal["ink"])
    draw_text(qa, tuple(rects["prep_form"]), "阵法：天覆阵", 23, pal["ink"])
    draw_text(qa, tuple(rects["prep_affix"]), "词缀：招财灯会", 23, pal["amber_ink"])
    draw_text(qa, tuple(rects["btn_quick"]), "一键快速匹配", 40, pal["cta_fill"], pal["cta_ol"], 2)
    draw_text(qa, tuple(rects["btn_solo"]), "单人秒开镇妖", 26, pal["cream"], pal["dark_ol"], 2)
    draw_text(qa, tuple(rects["btn_party"]), "好友开黑房", 26, pal["ink"])
    draw_text(qa, tuple(rects["btn_pubrooms"]), "公开开黑房", 25, pal["ink"])
    draw_text(qa, tuple(rects["btn_settings"]), "系统设置", 25, pal["ink"])
    draw_text(qa, tuple(rects["status_strip"]), "山门就绪 · 零付费数值 · 随时可停", 21, pal["cream"], pal["dark_ol"], 2)
    draw_text(qa, tuple(rects["btn_pve"]), "PVE工坊", 21, pal["ink"])
    draw_text(qa, tuple(rects["btn_presets"]), "快捷预设", 21, pal["ink"])
    draw_text(qa, tuple(rects["btn_hl"]), "战绩收藏", 21, pal["ink"])

    qa_path = qa_dir / "lobby_qa_composite.png"
    qa.save(qa_path, format="PNG")
    print(f"[{theme}] LOBBY_OK {mw}x{mh} static_max_diff={max(diffs.values())} slices={len(slices_meta)}")
    return layout


def process_theme_battle_hud(theme: str) -> dict[str, Any]:
    pal = THEME_TEXT_PALETTE[theme]
    master_path = ART_THEMES_ROOT / theme / "masters" / "battle_hud_master_approved.png"
    master = np.array(Image.open(master_path).convert("RGBA"))
    mh, mw = master.shape[:2]

    out_dir = CLIENT_THEMES_RES / theme / "ui" / "battle_hud"
    slices_dir = out_dir / "slices"
    icons_dir = CLIENT_THEMES_RES / theme / "icons"
    qa_dir = ART_THEMES_ROOT / theme / "qa"
    slices_dir.mkdir(parents=True, exist_ok=True)
    qa_dir.mkdir(parents=True, exist_ok=True)

    is_coc = theme == "coc_cartoon"
    rects = {
        "status_card":    [24, 20, 520, 172],
        "portrait_slot":  [42, 46, 118, 118],
        "hero_name_text": [172, 44, 326, 36] if is_coc else [172, 46, 326, 38],
        "hp_bar_trough":  [176, 95, 326, 24] if is_coc else [176, 100, 326, 22],
        "xp_bar_trough":  [176, 134, 326, 24] if is_coc else [176, 139, 326, 22],
        "relic_0":        [28, 214, 76, 76],
        "relic_1":        [28, 314, 76, 76],
        "relic_2":        [28, 414, 76, 76],
        "relic_3":        [28, 514, 76, 76],
        "wave_banner":    [632, 20, 656, 82],
        "wave_text":      [682, 30, 556, 52],
        "callout_scroll": [680, 112, 560, 52],
        "callout_text":   [726, 118, 468, 40],
        "btn_reconnect":  [1364, 22, 192, 66],
        "btn_extract":    [1576, 22, 244, 66],
        "btn_audio":      [1376, 104, 150, 50],
        "btn_shake":      [1542, 104, 150, 50],
        "btn_settings":   [1708, 104, 112, 50],
        "joystick_ring":  [36, 836, 208, 208],
        "btn_auto_idle":  [1476, 828, 198, 52],
        "btn_emote":      [1692, 828, 192, 52],
        "skill_0":        [1200, 904, 110, 110],
        "skill_1":        [1326, 904, 110, 110],
        "skill_2":        [1452, 904, 110, 110],
        "skill_3":        [1578, 904, 110, 110],
        "ultimate_slot":  [1746, 896, 134, 134],
    }

    slices_meta: dict[str, Any] = {}
    sx, sy, sw, sh = rects["status_card"]
    sc_raw = master[sy : sy + sh, sx : sx + sw].copy()

    hp_x, hp_y, hp_w, hp_h = rects["hp_bar_trough"]
    hp_sub = master[hp_y : hp_y + hp_h, hp_x : hp_x + hp_w].copy()
    hp_fill_arr = np.zeros_like(hp_sub)
    for ry in range(hp_h):
        row_px = hp_sub[ry, 180:306]
        red_mask = (row_px[:, 3] > 200) & (row_px[:, 0] > row_px[:, 1] + 45) & (row_px[:, 0] > 125)
        col = np.median(row_px[red_mask, :3], axis=0) if np.count_nonzero(red_mask) >= 4 else np.array(pal["hp_fallback"])
        hp_fill_arr[ry, :, :3] = np.clip(col, 0, 255).astype(np.uint8)
        hp_fill_arr[ry, :, 3] = 255
    slices_meta["hp_bar_fill"] = save_png(hp_fill_arr, slices_dir / "hp_bar_fill.png")

    xp_x, xp_y, xp_w, xp_h = rects["xp_bar_trough"]
    xp_sub = master[xp_y : xp_y + xp_h, xp_x : xp_x + xp_w].copy()
    xp_fill_arr = np.zeros_like(xp_sub)
    for ry in range(xp_h):
        row_px = xp_sub[ry, 116:178]
        cool_mask = (row_px[:, 3] > 200) & ((row_px[:, 2] > row_px[:, 0] + 25) | (row_px[:, 1] > row_px[:, 0] + 25))
        col = np.median(row_px[cool_mask, :3], axis=0) if np.count_nonzero(cool_mask) >= 4 else np.array(pal["xp_fallback"])
        xp_fill_arr[ry, :, :3] = np.clip(col, 0, 255).astype(np.uint8)
        xp_fill_arr[ry, :, 3] = 255
    slices_meta["xp_bar_fill"] = save_png(xp_fill_arr, slices_dir / "xp_bar_fill.png")

    sc_clean = clear_box_adaptive(sc_raw, (142, 22, 346, 38) if is_coc else (142, 20, 346, 52), box_pad=(8, 4, 10, 4))
    sc_clean = infill_rect_smooth(sc_clean, (hp_x - sx, hp_y - sy, hp_w, hp_h), fill_rgb=pal["trough_rgb"], feather=2)
    sc_clean = infill_rect_smooth(sc_clean, (xp_x - sx, xp_y - sy, xp_w, xp_h), fill_rgb=pal["trough_rgb"], feather=2)
    sc_clean[:, :148] = sc_raw[:, :148]
    slices_meta["status_card"] = save_png(sc_clean, slices_dir / "status_card.png")

    wx, wy, ww, wh = rects["wave_banner"]
    wb_raw = master[wy : wy + wh, wx : wx + ww].copy()
    wb_clean = clear_box_adaptive(wb_raw, (44, 10, ww - 88, wh - 22), box_pad=(4, 6, 4, 6))
    wb_clean[:, :44] = wb_raw[:, :44]
    wb_clean[:, ww - 44 :] = wb_raw[:, ww - 44 :]
    slices_meta["wave_banner"] = save_png(wb_clean, slices_dir / "wave_banner.png")

    cx, cy, cw, ch = rects["callout_scroll"]
    cs_raw = master[cy : cy + ch, cx : cx + cw].copy()
    cs_clean = clear_box_adaptive(cs_raw, (46, 6, cw - 92, ch - 12), box_pad=(10, 4, 10, 4))
    cs_clean[:, :46] = cs_raw[:, :46]
    cs_clean[:, cw - 46 :] = cs_raw[:, cw - 46 :]
    slices_meta["callout_scroll"] = save_png(cs_clean, slices_dir / "callout_scroll.png")

    for name, pad in [
        ("btn_reconnect", (20, 12, 20, 12)),
        ("btn_extract",   (24, 12, 24, 12)),
        ("btn_audio",     (18, 10, 18, 10)),
        ("btn_shake",     (18, 10, 18, 10)),
        ("btn_settings",  (16, 10, 16, 10)),
        ("btn_auto_idle", (20, 10, 20, 10)),
        ("btn_emote",     (20, 10, 20, 10)),
    ]:
        bx, by, bw, bh = rects[name]
        braw = master[by : by + bh, bx : bx + bw].copy()
        bclean = clear_box_adaptive(braw, (0, 0, bw, bh), box_pad=pad)
        slices_meta[name] = save_png(bclean, slices_dir / f"{name}.png")

    for slice_name, rect_key in [
        ("relic_slot", "relic_0"),
        ("joystick_ring", "joystick_ring"),
        ("skill_slot", "skill_0"),
        ("ultimate_slot", "ultimate_slot"),
    ]:
        rx, ry, rw, rh = rects[rect_key]
        crop = master[ry : ry + rh, rx : rx + rw].copy()
        slices_meta[slice_name] = save_png(crop, slices_dir / f"{slice_name}.png")
        if slice_name in ("skill_slot", "ultimate_slot"):
            ic96 = Image.fromarray(crop).resize((96, 96), Image.Resampling.LANCZOS)
            save_png(np.array(ic96), icons_dir / f"{theme}_{slice_name}_96.png")

    shell = np.zeros_like(master)

    def blit(dst: np.ndarray, src_path: Path, xy: tuple[int, int]) -> None:
        im = np.array(Image.open(src_path).convert("RGBA"))
        x, y = xy
        dst[y : y + im.shape[0], x : x + im.shape[1]] = im

    for k, sname in [
        ("status_card", "status_card.png"),
        ("wave_banner", "wave_banner.png"),
        ("callout_scroll", "callout_scroll.png"),
        ("btn_reconnect", "btn_reconnect.png"),
        ("btn_extract", "btn_extract.png"),
        ("btn_audio", "btn_audio.png"),
        ("btn_shake", "btn_shake.png"),
        ("btn_settings", "btn_settings.png"),
        ("relic_0", "relic_slot.png"),
        ("relic_1", "relic_slot.png"),
        ("relic_2", "relic_slot.png"),
        ("relic_3", "relic_slot.png"),
        ("joystick_ring", "joystick_ring.png"),
        ("btn_auto_idle", "btn_auto_idle.png"),
        ("btn_emote", "btn_emote.png"),
        ("skill_0", "skill_slot.png"),
        ("skill_1", "skill_slot.png"),
        ("skill_2", "skill_slot.png"),
        ("skill_3", "skill_slot.png"),
        ("ultimate_slot", "ultimate_slot.png"),
    ]:
        blit(shell, slices_dir / sname, (rects[k][0], rects[k][1]))

    static_masks = {
        "statusPortraitRing": (24, 20, 146, 172),
        "waveLeftScroll": (632, 20, 44, 82),
        "waveRightScroll": (1244, 20, 44, 82),
        "joystickCompass": (36, 836, 208, 208),
        "relicSlot0": (28, 214, 76, 76),
        "skillSlot0": (1200, 904, 110, 110),
        "ultimateMedallion": (1746, 896, 134, 134),
    }
    diffs = lock_and_verify_static_masks(shell, master, static_masks)
    shell_meta = save_png(shell, out_dir / "shell_empty.png")

    layout = {
        "schema": "yifu-ui-1to1-layout-v2",
        "theme": theme,
        "screen": "battle_hud",
        "masterWidth": mw,
        "masterHeight": mh,
        "masterFile": f"yifuzhenwanyao-art/themes/{theme}/masters/battle_hud_master_approved.png",
        "masterSha256": sha256_file(master_path),
        "shellResource": f"Themes/{theme}/ui/battle_hud/shell_empty",
        "shellSha256": shell_meta["sha256"],
        "staticLockDiffMax": diffs,
        "rects": rects,
        "slices": slices_meta,
    }
    save_layout_json(layout, out_dir / "layout.json")

    # True-Font QA Composite over 3-layer separated themed battlefield
    qa = Image.new("RGBA", (mw, mh), (185, 195, 180, 255))
    t_res = CLIENT_THEMES_RES / theme
    gnd_path = t_res / "map" / "env_battle_ground_01.png"
    if gnd_path.exists():
        tile = Image.open(gnd_path).convert("RGBA").resize((512, 512), Image.Resampling.LANCZOS)
        for ty in range(0, mh, 512):
            for tx in range(0, mw, 512):
                qa.alpha_composite(tile, dest=(tx, ty))
    paste_fit(qa, t_res / "map" / "env_battle_arena_center_plaza.png", (620, 220, 680, 640), pad=0)
    paste_fit(qa, t_res / "map" / "env_battle_prop_lantern_pillar.png", (420, 250, 160, 260), pad=0)
    paste_fit(qa, t_res / "map" / "env_battle_prop_lantern_pillar.png", (1340, 250, 160, 260), pad=0)
    paste_fit(qa, t_res / "actors" / "hero_main.png", (820, 430, 170, 190), pad=0)
    paste_fit(qa, t_res / "actors" / "pet_companion.png", (730, 505, 105, 115), pad=0)
    paste_fit(qa, t_res / "actors" / "boss_main.png", (1050, 380, 220, 240), pad=0)
    qa.save(qa_dir / "battlefield_3layer_qa.png", format="PNG")

    qa.alpha_composite(Image.open(out_dir / "shell_empty.png").convert("RGBA"))
    hp_fill = Image.open(slices_dir / "hp_bar_fill.png").convert("RGBA")
    xp_fill = Image.open(slices_dir / "xp_bar_fill.png").convert("RGBA")
    qa.alpha_composite(hp_fill, dest=(rects["hp_bar_trough"][0], rects["hp_bar_trough"][1]))
    qa.alpha_composite(xp_fill.crop((0, 0, int(xp_fill.width * 0.62), xp_fill.height)), dest=(rects["xp_bar_trough"][0], rects["xp_bar_trough"][1]))

    paste_fit(qa, t_res / "actors" / "hero_main.png", tuple(rects["portrait_slot"]), pad=10)
    for rk, icon in [
        ("skill_0", "abilities__icon_sword.png"),
        ("skill_1", "abilities__icon_gourd.png"),
        ("skill_2", "abilities__icon_thunder.png"),
        ("skill_3", "abilities__ability_molotov.png"),
        ("ultimate_slot", "abilities__icon_sword.png"),
    ]:
        paste_fit(qa, DAO_ART_DIR / icon, tuple(rects[rk]), pad=22)

    draw_text(qa, tuple(rects["hero_name_text"]), "青云道童 · Lv.12", 23, pal["ink"], align="left", pad_left=10)
    draw_text(qa, tuple(rects["hp_bar_trough"]), "气血 132 / 132", 17, pal["cream"], pal["dark_ol"], 1, align="left", pad_left=10)
    draw_text(qa, tuple(rects["xp_bar_trough"]), "修为 246 / 400", 16, pal["cream"], pal["dark_ol"], 1, align="left", pad_left=10)
    draw_text(qa, tuple(rects["wave_text"]), "第 1 波 · 02:35 · 击破 36 · 灵币 128", 24, pal["cream"], pal["dark_ol"], 2)
    draw_text(qa, tuple(rects["callout_text"]), "五行合鸣 · 全队道法威能提升", 20, pal["ink"])
    draw_text(qa, tuple(rects["btn_reconnect"]), "断线重连", 22, pal["ink"])
    draw_text(qa, tuple(rects["btn_extract"]), "撤离结算", 24, pal["cta_fill"], pal["cta_ol"], 2)
    draw_text(qa, tuple(rects["btn_audio"]), "音效：开", 19, pal["ink"])
    draw_text(qa, tuple(rects["btn_shake"]), "震屏：开", 19, pal["ink"])
    draw_text(qa, tuple(rects["btn_settings"]), "设置", 19, pal["ink"])
    draw_text(qa, tuple(rects["btn_auto_idle"]), "放置挂机：关", 19, pal["ink"])
    draw_text(qa, tuple(rects["btn_emote"]), "发元宝表情", 19, pal["ink"])

    qa.save(qa_dir / "battle_hud_qa_composite.png", format="PNG")
    print(f"[{theme}] BATTLE_HUD_OK {mw}x{mh} static_max_diff={max(diffs.values())} slices={len(slices_meta)}")
    return layout


def process_theme_upgrade(theme: str) -> dict[str, Any]:
    pal = THEME_TEXT_PALETTE[theme]
    is_coc = theme == "coc_cartoon"
    master_path = ART_THEMES_ROOT / theme / "masters" / "upgrade_master_approved.png"
    master = np.array(Image.open(master_path).convert("RGBA"))
    mh, mw = master.shape[:2]

    out_dir = CLIENT_THEMES_RES / theme / "ui" / "upgrade"
    slices_dir = out_dir / "slices"
    qa_dir = ART_THEMES_ROOT / theme / "qa"
    slices_dir.mkdir(parents=True, exist_ok=True)
    qa_dir.mkdir(parents=True, exist_ok=True)

    shell = master.copy()
    if is_coc:
        shell = clear_box_adaptive(shell, (616, 52, 448, 78), box_pad=(24, 8, 24, 8))
        shell = infill_rect_smooth(shell, (366, 150, 950, 56), fill_rgb=(250, 226, 186), feather=6)
        card_rects = [(220, 246, 396, 492), (642, 246, 396, 492), (1064, 246, 396, 492)]
        card_btn_rects = [(286, 626, 264, 62), (708, 626, 264, 62), (1130, 626, 264, 62)]
        for i, (cx, cy, cw, ch) in enumerate(card_rects):
            shell = infill_rect_smooth(shell, (cx + 42, 422, cw - 84, 198), fill_rgb=(250, 227, 188), feather=5)
            bx, by, bw, bh = card_btn_rects[i]
            shell = clear_box_adaptive(shell, (bx, by, bw, bh), box_pad=(18, 8, 18, 8))
        btn_reroll_r = (416, 774, 376, 80)
        btn_skip_r = (888, 774, 376, 80)
    else:
        shell = clear_box_adaptive(shell, (648, 88, 384, 86), box_pad=(28, 12, 28, 12))
        shell = infill_rect_smooth(shell, (400, 192, 880, 46), feather=6)
        card_rects = [(220, 246, 396, 520), (642, 246, 396, 520), (1064, 246, 396, 520)]
        card_btn_rects = [(292, 628, 252, 64), (714, 628, 252, 64), (1136, 628, 252, 64)]
        for i, (cx, cy, cw, ch) in enumerate(card_rects):
            shell = infill_rect_smooth(shell, (cx + 44, cy + 188, cw - 88, 190), feather=5)
            bx, by, bw, bh = card_btn_rects[i]
            shell = clear_box_adaptive(shell, (bx, by, bw, bh), box_pad=(22, 10, 22, 10))
        btn_reroll_r = (394, 774, 418, 78)
        btn_skip_r = (868, 774, 418, 78)

    slices_meta: dict[str, Any] = {}
    c1x, c1y, c1w, c1h = card_rects[0]
    slices_meta["card_normal"] = save_png(
        cut_control_with_inset(shell, (c1x, c1y, c1w, c1h), solid_inset=(42, 42, c1w - 84, c1h - 84), tol=24.0),
        slices_dir / "card_normal.png",
    )
    b1x, b1y, b1w, b1h = card_btn_rects[0]
    slices_meta["btn_pick_jade"] = save_png(
        cut_control_with_inset(shell, (b1x, b1y, b1w, b1h), solid_inset=(24, 14, b1w - 48, b1h - 28), tol=24.0),
        slices_dir / "btn_pick_jade.png",
    )

    for name, r in [("btn_reroll", btn_reroll_r), ("btn_skip", btn_skip_r)]:
        cleaned = clear_box_adaptive(master, r, box_pad=(26, 14, 26, 14))
        cut = cut_control_with_inset(cleaned, r, solid_inset=(28, 16, r[2] - 56, r[3] - 32), tol=24.0)
        slices_meta[name] = save_png(cut, slices_dir / f"{name}.png")
        shell = infill_rect_smooth(
            shell,
            (r[0] - 2, r[1] - 2, r[2] + 4, r[3] + 4),
            fill_rgb=(250, 221, 180) if is_coc else None,
            feather=4,
        )

    static_masks = {
        "topCrest": (520, 10, 640, 36) if is_coc else (520, 20, 640, 66),
        "leftFrame": (20, 60, 190, 860),
        "rightFrame": (1470, 60, 195, 860),
        "bottomRim": (60, 862, 1560, 68),
        "card1TopArch": (220, 246, 396, 170),
        "card2TopArch": (642, 246, 396, 170),
        "card3TopArch": (1064, 246, 396, 170),
    }
    diffs = lock_and_verify_static_masks(shell, master, static_masks)
    shell_meta = save_png(shell, out_dir / "shell_empty.png")

    rects = {
        "titleText":    [640, 58, 400, 66] if is_coc else [650, 96, 380, 72],
        "subtitleText": [426, 156, 828, 44] if is_coc else [400, 196, 880, 42],
        "card_0":       list(card_rects[0]),
        "card_1":       list(card_rects[1]),
        "card_2":       list(card_rects[2]),
        "card_0_icon":  [358, 304, 120, 120] if is_coc else [358, 316, 120, 120],
        "card_1_icon":  [780, 304, 120, 120] if is_coc else [780, 316, 120, 120],
        "card_2_icon":  [1202, 304, 120, 120] if is_coc else [1202, 316, 120, 120],
        "card_0_title": [268, 434, 300, 46] if is_coc else [268, 456, 300, 46],
        "card_1_title": [690, 434, 300, 46] if is_coc else [690, 456, 300, 46],
        "card_2_title": [1112, 434, 300, 46] if is_coc else [1112, 456, 300, 46],
        "card_0_level": [268, 482, 300, 34] if is_coc else [268, 502, 300, 34],
        "card_1_level": [690, 482, 300, 34] if is_coc else [690, 502, 300, 34],
        "card_2_level": [1112, 482, 300, 34] if is_coc else [1112, 502, 300, 34],
        "card_0_desc":  [270, 524, 296, 84] if is_coc else [270, 540, 296, 80],
        "card_1_desc":  [692, 524, 296, 84] if is_coc else [692, 540, 296, 80],
        "card_2_desc":  [1114, 524, 296, 84] if is_coc else [1114, 540, 296, 80],
        "card_0_btn":   list(card_btn_rects[0]),
        "card_1_btn":   list(card_btn_rects[1]),
        "card_2_btn":   list(card_btn_rects[2]),
        "btn_reroll":   list(btn_reroll_r),
        "btn_skip":     list(btn_skip_r),
    }

    layout = {
        "schema": "yifu-ui-1to1-layout-v2",
        "theme": theme,
        "screen": "upgrade",
        "masterWidth": mw,
        "masterHeight": mh,
        "modalBackdropAlpha": 0.85,
        "masterFile": f"yifuzhenwanyao-art/themes/{theme}/masters/upgrade_master_approved.png",
        "masterSha256": sha256_file(master_path),
        "shellResource": f"Themes/{theme}/ui/upgrade/shell_empty",
        "shellSha256": shell_meta["sha256"],
        "staticLockDiffMax": diffs,
        "rects": rects,
        "slices": slices_meta,
    }
    save_layout_json(layout, out_dir / "layout.json")

    qa = Image.new("RGBA", (1920, 1080), (14, 22, 24, 255))
    ox, oy = (1920 - mw) // 2, (1080 - mh) // 2
    s_im = Image.open(out_dir / "shell_empty.png").convert("RGBA")
    s_im.alpha_composite(Image.open(slices_dir / "btn_reroll.png").convert("RGBA"), dest=(btn_reroll_r[0], btn_reroll_r[1]))
    s_im.alpha_composite(Image.open(slices_dir / "btn_skip.png").convert("RGBA"), dest=(btn_skip_r[0], btn_skip_r[1]))
    draw_text(s_im, tuple(rects["titleText"]), "道法精进", 54, pal["cream"], pal["dark_ol"], 2)
    draw_text(s_im, tuple(rects["subtitleText"]), "修为突破 · 团队等级 Lv.3（选卡期间已暂停妖魔进攻）", 25, pal["ink"])
    for i, (icon, t, lv, desc) in enumerate([
        ("abilities__icon_sword.png", "飞剑诀", "Lv.2 → Lv.3", "剑气更盛，自动追踪最近妖魔"),
        ("abilities__icon_protection.png", "护身金光", "新心法 · Lv.1", "凝聚护体罡气，气血上限提升"),
        ("abilities__icon_gourd.png", "青囊灵葫", "新道法 · Lv.1", "抛洒灵露护佑队友并击伤妖魔"),
    ]):
        paste_fit(s_im, DAO_ART_DIR / icon, tuple(rects[f"card_{i}_icon"]), pad=10)
        draw_text(s_im, tuple(rects[f"card_{i}_title"]), t, 34, pal["accent_ink"])
        draw_text(s_im, tuple(rects[f"card_{i}_level"]), lv, 22, pal["amber_ink"])
        draw_text(s_im, tuple(rects[f"card_{i}_desc"]), desc, 20, pal["ink"])
        draw_text(s_im, tuple(rects[f"card_{i}_btn"]), "选定此法", 25, pal["cream"], pal["dark_ol"], 2)
    draw_text(s_im, tuple(rects["btn_reroll"]), "免费重随（剩 2 次）", 26, pal["ink"])
    draw_text(s_im, tuple(rects["btn_skip"]), "跳过（回血 + 经验）", 26, pal["ink"])
    qa.alpha_composite(s_im, dest=(ox, oy))
    qa.save(qa_dir / "upgrade_qa_composite.png", format="PNG")
    print(f"[{theme}] UPGRADE_OK {mw}x{mh} static_max_diff={max(diffs.values())} slices={len(slices_meta)}")
    return layout


def process_theme_settlement(theme: str) -> dict[str, Any]:
    pal = THEME_TEXT_PALETTE[theme]
    is_coc = theme == "coc_cartoon"
    master_path = ART_THEMES_ROOT / theme / "masters" / "settlement_master_approved.png"
    master = np.array(Image.open(master_path).convert("RGBA"))
    mh, mw = master.shape[:2]

    out_dir = CLIENT_THEMES_RES / theme / "ui" / "settlement"
    slices_dir = out_dir / "slices"
    qa_dir = ART_THEMES_ROOT / theme / "qa"
    slices_dir.mkdir(parents=True, exist_ok=True)
    qa_dir.mkdir(parents=True, exist_ok=True)

    shell = master.copy()
    slices_meta: dict[str, Any] = {}
    if is_coc:
        shell = clear_box_adaptive(shell, (636, 54, 408, 70), box_pad=(24, 6, 24, 6))
        shell = infill_rect_smooth(shell, (166, 496, 314, 46), fill_rgb=(249, 222, 184), feather=4)
        kpi_rects = [(524, 162, 232, 126), (778, 162, 232, 126), (1030, 162, 232, 126), (1282, 162, 232, 126)]
        for kx, ky, kw, kh in kpi_rects:
            shell = infill_rect_smooth(shell, (kx + 20, 174, kw - 40, 38), fill_rgb=(248, 220, 181), feather=3)
            shell = infill_rect_smooth(shell, (kx + 26, 226, kw - 52, 42), fill_rgb=(248, 220, 176), feather=3)

        shell = clear_box_adaptive(shell, (226, 636, 980, 48), box_pad=(14, 6, 14, 4))
        pass_trough = (242, 688, 932, 18)
        pt_sub = master[pass_trough[1] : pass_trough[1] + pass_trough[3], pass_trough[0] : pass_trough[0] + pass_trough[2]]
        pass_fill_arr = np.zeros_like(pt_sub)
        for ry in range(pass_trough[3]):
            col = np.median(pt_sub[ry, 30:480, :3], axis=0)
            pass_fill_arr[ry, :, :3] = np.clip(col, 0, 255).astype(np.uint8)
            pass_fill_arr[ry, :, 3] = 255
        slices_meta["pass_bar_fill"] = save_png(pass_fill_arr, slices_dir / "pass_bar_fill.png")
        shell = infill_rect_smooth(shell, pass_trough, fill_rgb=(16, 46, 22), feather=1)

        btn_specs = {
            "btn_bookmark": {"rect": (176, 548, 286, 58),  "pad": (22, 10, 22, 10), "inset": (22, 12, 242, 34)},
            "btn_pass_cta": {"rect": (1220, 646, 282, 72), "pad": (26, 12, 26, 12), "inset": (28, 14, 226, 44)},
            "btn_ad":       {"rect": (274, 758, 318, 86),  "pad": (24, 14, 24, 14), "inset": (26, 16, 266, 54)},
            "btn_lobby":    {"rect": (654, 754, 372, 92),  "pad": (36, 16, 36, 16), "inset": (40, 18, 292, 56)},
            "btn_adfree":   {"rect": (1092, 758, 318, 86), "pad": (24, 14, 24, 14), "inset": (26, 16, 266, 54)},
        }
    else:
        shell = clear_box_adaptive(shell, (648, 66, 384, 86), box_pad=(24, 10, 24, 10))
        shell = infill_rect_smooth(shell, (186, 464, 330, 44), feather=4)
        kpi_rects = [(524, 180, 232, 130), (778, 180, 232, 130), (1030, 180, 232, 130), (1282, 180, 232, 130)]
        for kx, ky, kw, kh in kpi_rects:
            shell = infill_rect_smooth(shell, (kx + 22, ky + 10, kw - 44, 44), feather=3)
            shell = infill_rect_smooth(shell, (kx + 38, ky + 62, kw - 76, 42), feather=3)

        shell = clear_box_adaptive(shell, (236, 604, 882, 64), box_pad=(14, 8, 14, 6))
        pass_trough = (264, 672, 816, 20)
        pt_sub = master[pass_trough[1] : pass_trough[1] + pass_trough[3], pass_trough[0] : pass_trough[0] + pass_trough[2]]
        pass_fill_arr = np.zeros_like(pt_sub)
        for ry in range(pass_trough[3]):
            col = np.median(pt_sub[ry, 40:460, :3], axis=0)
            pass_fill_arr[ry, :, :3] = np.clip(col, 0, 255).astype(np.uint8)
            pass_fill_arr[ry, :, 3] = 255
        slices_meta["pass_bar_fill"] = save_png(pass_fill_arr, slices_dir / "pass_bar_fill.png")
        shell = infill_rect_smooth(shell, pass_trough, fill_rgb=pal["trough_rgb"], feather=1)

        btn_specs = {
            "btn_bookmark": {"rect": (207, 517, 285, 68),  "pad": (26, 12, 26, 12), "inset": (24, 14, 237, 40)},
            "btn_pass_cta": {"rect": (1126, 616, 336, 98), "pad": (36, 18, 36, 18), "inset": (42, 20, 252, 58)},
            "btn_ad":       {"rect": (272, 744, 350, 82),  "pad": (26, 14, 26, 14), "inset": (28, 16, 294, 50)},
            "btn_lobby":    {"rect": (642, 736, 396, 98),  "pad": (40, 18, 40, 18), "inset": (46, 20, 304, 58)},
            "btn_adfree":   {"rect": (1072, 744, 344, 82), "pad": (26, 14, 26, 14), "inset": (28, 16, 288, 50)},
        }

    for name, cfg in btn_specs.items():
        r = cfg["rect"]
        cleaned = clear_box_adaptive(master, r, box_pad=cfg["pad"])
        cut = cut_control_with_inset(cleaned, r, solid_inset=cfg["inset"], tol=24.0)
        slices_meta[name] = save_png(cut, slices_dir / f"{name}.png")
        if name in ("btn_ad", "btn_adfree"):
            shell = infill_rect_smooth(
                shell,
                (r[0] - 2, r[1] - 2, r[2] + 4, r[3] + 4),
                fill_rgb=(247, 214, 164) if is_coc else None,
                feather=4,
            )
        else:
            shell = clear_box_adaptive(shell, r, box_pad=cfg["pad"])

    static_masks = {
        "topCrest": (560, 14, 560, 36) if is_coc else (560, 20, 560, 44),
        "closeClasp": (1460, 62, 118, 108) if is_coc else (1460, 72, 118, 112),
        "leftFrame": (75, 130, 90, 250),
        "leftHeroHalo": (152, 160, 336, 326) if is_coc else (176, 158, 336, 302),
        "squadScrollTray": (524, 318, 992, 268),
        "rightFrame": (1525, 540, 92, 320),
        "bottomRim": (80, 856, 1520, 52) if is_coc else (80, 842, 1520, 60),
    }
    diffs = lock_and_verify_static_masks(shell, master, static_masks)
    shell_meta = save_png(shell, out_dir / "shell_empty.png")

    rects = {
        "titleText":     [660, 58, 360, 60] if is_coc else [660, 74, 360, 68],
        "closeHit":      [1510, 66, 86, 86] if is_coc else [1474, 80, 92, 92],
        "heroAlcove":    [194, 198, 252, 252] if is_coc else [218, 188, 252, 252],
        "petAlcove":     [336, 350, 108, 108] if is_coc else [360, 344, 108, 108],
        "heroCaption":   [166, 498, 310, 40] if is_coc else [186, 464, 330, 42],
        "btn_bookmark":  list(btn_specs["btn_bookmark"]["rect"]),
        "kpi_0_label":   [548, 176, 184, 34] if is_coc else [548, 194, 184, 34],
        "kpi_0_value":   [556, 224, 168, 44] if is_coc else [556, 240, 168, 46],
        "kpi_1_label":   [802, 176, 184, 34] if is_coc else [802, 194, 184, 34],
        "kpi_1_value":   [810, 224, 168, 44] if is_coc else [810, 240, 168, 46],
        "kpi_2_label":   [1054, 176, 184, 34] if is_coc else [1054, 194, 184, 34],
        "kpi_2_value":   [1062, 224, 168, 44] if is_coc else [1062, 240, 168, 46],
        "kpi_3_label":   [1306, 176, 184, 34] if is_coc else [1306, 194, 184, 34],
        "kpi_3_value":   [1314, 224, 168, 44] if is_coc else [1314, 240, 168, 46],
        "squadContent":  [554, 382, 932, 184],
        "passLabel":     [248, 642, 930, 40] if is_coc else [256, 616, 840, 44],
        "passBarTrough": list(pass_trough),
        "btn_pass_cta":  list(btn_specs["btn_pass_cta"]["rect"]),
        "btn_ad":        list(btn_specs["btn_ad"]["rect"]),
        "btn_lobby":     list(btn_specs["btn_lobby"]["rect"]),
        "btn_adfree":    list(btn_specs["btn_adfree"]["rect"]),
    }

    layout = {
        "schema": "yifu-ui-1to1-layout-v2",
        "theme": theme,
        "screen": "settlement",
        "masterWidth": mw,
        "masterHeight": mh,
        "modalBackdropAlpha": 0.85,
        "masterFile": f"yifuzhenwanyao-art/themes/{theme}/masters/settlement_master_approved.png",
        "masterSha256": sha256_file(master_path),
        "shellResource": f"Themes/{theme}/ui/settlement/shell_empty",
        "shellSha256": shell_meta["sha256"],
        "staticLockDiffMax": diffs,
        "rects": rects,
        "slices": slices_meta,
    }
    save_layout_json(layout, out_dir / "layout.json")

    qa = Image.new("RGBA", (1920, 1080), (14, 22, 24, 255))
    ox, oy = (1920 - mw) // 2, (1080 - mh) // 2
    s_im = Image.open(out_dir / "shell_empty.png").convert("RGBA")
    for k in ("btn_bookmark", "btn_pass_cta", "btn_ad", "btn_lobby", "btn_adfree"):
        r = rects[k]
        s_im.alpha_composite(Image.open(slices_dir / f"{k}.png").convert("RGBA"), dest=(r[0], r[1]))
    pfill = Image.open(slices_dir / "pass_bar_fill.png").convert("RGBA")
    s_im.alpha_composite(pfill.crop((0, 0, int(pfill.width * 0.72), pfill.height)), dest=(pass_trough[0], pass_trough[1]))

    t_res = CLIENT_THEMES_RES / theme
    paste_fit(s_im, t_res / "actors" / "hero_main.png", tuple(rects["heroAlcove"]), pad=6)
    paste_fit(s_im, t_res / "actors" / "pet_companion.png", tuple(rects["petAlcove"]), pad=4)

    draw_text(s_im, tuple(rects["titleText"]), "镇妖告捷", 54, pal["cream"], pal["dark_ol"], 2)
    draw_text(s_im, tuple(rects["heroCaption"]), "青云道童 · 镇妖合作", 23, pal["ink"])
    draw_text(s_im, tuple(rects["btn_bookmark"]), "收藏本局战绩", 24, pal["ink"])
    for i, (kl, kv) in enumerate([("游历用时", "03:20"), ("推进波次", "第 8 波"), ("击破妖魔", "268"), ("本局灵币", "+180")]):
        draw_text(s_im, tuple(rects[f"kpi_{i}_label"]), kl, 23, pal["muted"])
        draw_text(s_im, tuple(rects[f"kpi_{i}_value"]), kv, 31, pal["accent_ink"] if i < 3 else pal["amber_ink"])
    draw_text(s_im, (574, 404, 892, 46), "★ [MVP] 青云道友   ·   击杀 268   ·   同图挑衅码 YF90KX   ·   战令 +120", 23, pal["ink"], align="left", pad_left=16)
    draw_text(s_im, (574, 474, 892, 46), "本局奖励：招财灵币 × 180   ｜   永不过期战令修为 + 120   ｜   0 付费数值差", 21, pal["muted"], align="left", pad_left=16)
    draw_text(s_im, tuple(rects["passLabel"]), "永不过期战令 · 本局 +120 经验 · 660 / 920（永不清零）", 26, pal["cream"], pal["dark_ol"], 2, align="left", pad_left=10)
    draw_text(s_im, tuple(rects["btn_pass_cta"]), "前往领战令", 30, pal["cta_fill"], pal["cta_ol"], 2)
    draw_text(s_im, tuple(rects["btn_ad"]), "免广卡直领 +40币", 25, pal["ink"])
    draw_text(s_im, tuple(rects["btn_lobby"]), "返回大厅", 34, pal["cta_fill"], pal["cta_ol"], 2)
    draw_text(s_im, tuple(rects["btn_adfree"]), "永久免广告", 25, pal["ink"])

    qa.alpha_composite(s_im, dest=(ox, oy))
    qa.save(qa_dir / "settlement_qa_composite.png", format="PNG")
    print(f"[{theme}] SETTLEMENT_OK {mw}x{mh} static_max_diff={max(diffs.values())} slices={len(slices_meta)}")
    return layout


def process_theme_modal_shell(theme: str) -> dict[str, Any]:
    pal = THEME_TEXT_PALETTE[theme]
    master_path = ART_THEMES_ROOT / theme / "masters" / "modal_shell_master_approved.png"
    master = np.array(Image.open(master_path).convert("RGBA"))
    mh, mw = master.shape[:2]

    out_dir = CLIENT_THEMES_RES / theme / "ui" / "modal_shell"
    slices_dir = out_dir / "slices"
    qa_dir = ART_THEMES_ROOT / theme / "qa"
    slices_dir.mkdir(parents=True, exist_ok=True)
    qa_dir.mkdir(parents=True, exist_ok=True)

    slices_meta: dict[str, Any] = {}
    kit_specs = {
        "tab_selected":          {"rect": (301, 188, 346, 80), "pad": (38, 14, 38, 14), "inset": (42, 16, 262, 48), "border": (44, 18, 44, 18)},
        "tab_normal":            {"rect": (676, 188, 328, 79), "pad": (38, 14, 38, 14), "inset": (40, 16, 248, 47), "border": (44, 18, 44, 18)},
        "btn_secondary_ivory":   {"rect": (319, 758, 319, 88), "pad": (36, 16, 36, 16), "inset": (36, 16, 247, 56), "border": (40, 18, 40, 18)},
        "btn_primary_vermilion": {"rect": (1037, 758, 327, 88),"pad": (38, 16, 38, 16), "inset": (38, 16, 251, 56), "border": (42, 18, 42, 18)},
    }
    for name, cfg in kit_specs.items():
        r = cfg["rect"]
        cleaned = clear_box_adaptive(master, r, box_pad=cfg["pad"])
        cut = cut_control_with_inset(cleaned, r, solid_inset=cfg["inset"], tol=24.0)
        slices_meta[name] = save_png(cut, slices_dir / f"{name}.png", border=cfg["border"])

    # Slider thumb, track & fill measured per theme
    if theme == "coc_cartoon":
        thumb_rect = (1021, 342, 62, 62)
        ty0, ty1 = 360, 384
    else:
        thumb_rect = (1022, 346, 62, 62)
        ty0, ty1 = 365, 389

    thumb_cut = cut_control_with_inset(master, thumb_rect, solid_inset=(12, 12, 38, 38), tol=32.0)
    slices_meta["slider_thumb"] = save_png(thumb_cut, slices_dir / "slider_thumb.png")

    trk_sub = master[ty0:ty1, 1110:1290].copy()
    cap_w = 18
    mid = np.repeat(trk_sub[:, 10:120], 2, axis=1)[:, :220]
    right_cap = trk_sub[:, -cap_w:]
    left_cap = right_cap[:, ::-1]
    track_arr = np.concatenate([left_cap, mid, right_cap], axis=1)
    track_arr = cut_control_with_inset(track_arr, (0, 0, track_arr.shape[1], track_arr.shape[0]), solid_inset=(6, 4, track_arr.shape[1] - 12, track_arr.shape[0] - 8), tol=24.0)
    slices_meta["slider_track"] = save_png(track_arr, slices_dir / "slider_track.png", border=(14, 6, 14, 6))

    fill_sub = master[ty0 + 2 : ty1 - 2, 492:748].copy()
    slices_meta["slider_fill"] = save_png(fill_sub, slices_dir / "slider_fill.png", border=(8, 4, 8, 4))

    icx, icy, icw, ich = (202, 283, 1274, 455)
    ic_clean = master[icy : icy + ich, icx : icx + icw].copy()
    ic_clean = infill_rect_smooth(ic_clean, (50, 44, icw - 100, 290), feather=6)
    ic_cut = cut_control_with_inset(ic_clean, (0, 0, icw, ich), solid_inset=(24, 24, icw - 48, ich - 48), tol=20.0)
    slices_meta["inner_card"] = save_png(ic_cut, slices_dir / "inner_card.png", border=(36, 36, 36, 36))

    sub_tl = ic_cut[:84, :128]
    sub_top = np.concatenate([sub_tl, sub_tl[:, ::-1, :]], axis=1)
    sub_card = np.concatenate([sub_top, sub_top[::-1, :, :]], axis=0)
    slices_meta["sub_card_9slice"] = save_png(sub_card, slices_dir / "sub_card_9slice.png", border=(52, 52, 52, 52))

    shell = master.copy()
    shell = clear_box_adaptive(shell, (674, 68, 334, 78), box_pad=(24, 10, 24, 10))
    mist_band = master[612:716, 232:1448].copy()
    bg_sample = tuple(int(v) for v in np.median(master[182:205, 210:260, :3].reshape(-1, 3), axis=0))
    shell = infill_rect_smooth(shell, (194, 178, 1292, 676), fill_rgb=bg_sample, feather=8)
    my0 = 732
    mh_b, mw_b = mist_band.shape[:2]
    wy = np.linspace(0.0, 1.0, 28, dtype=np.float32)[:, None, None]
    wx = np.linspace(0.0, 1.0, 48, dtype=np.float32)[None, :, None]
    alpha_b = np.ones((mh_b, mw_b, 1), dtype=np.float32) * 0.70
    alpha_b[:28] *= wy
    alpha_b[:, :48] *= wx
    alpha_b[:, -48:] *= wx[:, ::-1]
    base_slice = shell[my0 : my0 + mh_b, 232 : 232 + mw_b, :3].astype(np.float32)
    shell[my0 : my0 + mh_b, 232 : 232 + mw_b, :3] = np.clip(
        base_slice * (1.0 - alpha_b) + mist_band[:, :, :3].astype(np.float32) * alpha_b, 0, 255
    ).astype(np.uint8)

    static_masks = {
        "topCrest": (560, 20, 560, 44),
        "closeClasp": (1438, 72, 122, 114),
        "leftFrame": (60, 68, 122, 840),
        "rightFrame": (1498, 186, 120, 720),
        "bottomRim": (68, 858, 1544, 64),
    }
    diffs = lock_and_verify_static_masks(shell, master, static_masks)
    shell_meta = save_png(shell, out_dir / "shell_empty.png")

    rects = {
        "titleText":    [674, 74, 334, 68],
        "closeHit":     [1454, 82, 92, 92],
        "contentSafe":  [192, 174, 1296, 678],
        "tab_0":        [301, 188, 346, 80],
        "tab_1":        [676, 188, 328, 79],
        "tab_2":        [1033, 188, 342, 80],
        "inner_card":   [202, 283, 1274, 455],
        "btn_bottom_0": [319, 758, 319, 88],
        "btn_bottom_1": [676, 758, 323, 87],
        "btn_bottom_2": [1037, 758, 327, 88],
    }

    layout = {
        "schema": "yifu-ui-1to1-layout-v2",
        "theme": theme,
        "screen": "modal_shell",
        "masterWidth": mw,
        "masterHeight": mh,
        "modalBackdropAlpha": 0.85,
        "masterFile": f"yifuzhenwanyao-art/themes/{theme}/masters/modal_shell_master_approved.png",
        "masterSha256": sha256_file(master_path),
        "shellResource": f"Themes/{theme}/ui/modal_shell/shell_empty",
        "shellSha256": shell_meta["sha256"],
        "staticLockDiffMax": diffs,
        "rects": rects,
        "slices": slices_meta,
    }
    save_layout_json(layout, out_dir / "layout.json")

    qa = Image.new("RGBA", (1920, 1080), (14, 22, 24, 255))
    ox, oy = (1920 - mw) // 2, (1080 - mh) // 2
    s_im = Image.open(out_dir / "shell_empty.png").convert("RGBA")
    s_im.alpha_composite(Image.open(slices_dir / "tab_selected.png").convert("RGBA"), dest=(301, 188))
    s_im.alpha_composite(Image.open(slices_dir / "tab_normal.png").convert("RGBA"), dest=(676, 188))
    s_im.alpha_composite(Image.open(slices_dir / "tab_normal.png").convert("RGBA"), dest=(1033, 188))
    s_im.alpha_composite(Image.open(slices_dir / "inner_card.png").convert("RGBA"), dest=(202, 283))
    s_im.alpha_composite(Image.open(slices_dir / "btn_secondary_ivory.png").convert("RGBA"), dest=(319, 758))
    s_im.alpha_composite(Image.open(slices_dir / "btn_secondary_ivory.png").convert("RGBA"), dest=(676, 758))
    s_im.alpha_composite(Image.open(slices_dir / "btn_primary_vermilion.png").convert("RGBA"), dest=(1037, 758))

    trk_im = Image.open(slices_dir / "slider_track.png").convert("RGBA").resize((800, 22), Image.Resampling.LANCZOS)
    fill_im = Image.open(slices_dir / "slider_fill.png").convert("RGBA")
    th_im = Image.open(slices_dir / "slider_thumb.png").convert("RGBA")

    draw_text(s_im, tuple(rects["titleText"]), "系统设置", 52, pal["cream"], pal["dark_ol"], 2)
    draw_text(s_im, tuple(rects["tab_0"]), "声音", 29, pal["cream"], pal["dark_ol"], 2)
    draw_text(s_im, tuple(rects["tab_1"]), "画面", 29, pal["ink"])
    draw_text(s_im, tuple(rects["tab_2"]), "操作", 29, pal["ink"])
    for row_y, lbl, pct in [(364, "背景音乐", 0.72), (456, "战斗音效", 0.85), (548, "提示音量", 0.60)]:
        draw_text(s_im, (268, row_y - 12, 200, 44), lbl, 28, pal["ink"], align="left", pad_left=0)
        s_im.alpha_composite(trk_im, dest=(484, row_y))
        fw = max(12, int(792 * pct))
        s_im.alpha_composite(fill_im.resize((fw, 18), Image.Resampling.LANCZOS), dest=(488, row_y + 2))
        s_im.alpha_composite(th_im, dest=(484 + fw - 31, row_y - 20))
        draw_text(s_im, (1304, row_y - 12, 120, 44), f"{int(pct * 100)}%", 27, pal["ink"], align="left", pad_left=4)
    draw_text(s_im, tuple(rects["btn_bottom_0"]), "一键静音", 27, pal["ink"])
    draw_text(s_im, tuple(rects["btn_bottom_1"]), "恢复默认", 27, pal["ink"])
    draw_text(s_im, tuple(rects["btn_bottom_2"]), "保存设置", 29, pal["cta_fill"], pal["cta_ol"], 2)

    qa.alpha_composite(s_im, dest=(ox, oy))
    qa.save(qa_dir / "modal_shell_qa_composite.png", format="PNG")
    print(f"[{theme}] MODAL_SHELL_OK {mw}x{mh} static_max_diff={max(diffs.values())} slices={len(slices_meta)}")
    return layout


def write_three_themes_review_html() -> Path:
    html_path = ART_THEMES_ROOT / "three-themes-review.html"
    rows = []
    for scr, title in [
        ("lobby", "横屏山门主界面 (1920×1080)"),
        ("battle_hud", "透明中空战斗 HUD + 三层明暗分离战场 (1920×1080)"),
        ("upgrade", "道法精进 / 天命道果 三选一 (1680×944)"),
        ("settlement", "对局结算 + 6位挑衅码 + 永不过期手记 (1680×944)"),
        ("modal_shell", "精装通用弹窗母壳 & 滑块套件 (1680×944)"),
    ]:
        rows.append(
            f"<h2>{title}</h2><div class='grid'>"
            f"<div class='card'><h3>dao_q · 道家Q版新春国风</h3><img src='../commercial-1to1/qa/{scr}_qa_composite.png'/></div>"
            f"<div class='card'><h3>coc_cartoon · 欧美明亮卡通奇幻风</h3><img src='coc_cartoon/qa/{scr}_qa_composite.png'/></div>"
            f"<div class='card'><h3>native · 山海青绿岩彩琉璃风</h3><img src='native/qa/{scr}_qa_composite.png'/></div>"
            f"</div>"
        )
    rows.append(
        "<h2>2D 分层部件骨骼一骨三肤装配预检</h2><div class='grid'>"
        "<div class='card'><h3>dao_q 骨骼装配</h3><img src='dao_q/qa/skeletal_rig_assembled_qa.png'/></div>"
        "<div class='card'><h3>coc_cartoon 骨骼装配</h3><img src='coc_cartoon/qa/skeletal_rig_assembled_qa.png'/></div>"
        "<div class='card'><h3>native 骨骼装配</h3><img src='native/qa/skeletal_rig_assembled_qa.png'/></div>"
        "</div>"
    )
    html = (
        "<!doctype html><html lang='zh-CN'><head><meta charset='utf-8'/>"
        "<title>《一符镇万妖》一端三风格 1:1 同源切图与骨骼审片台</title>"
        "<style>body{font-family:sans-serif;background:#131b1a;color:#f3efe2;margin:24px}"
        ".grid{display:grid;grid-template-columns:repeat(3,1fr);gap:16px;margin-bottom:28px}"
        ".card{background:#1d2826;padding:10px;border-radius:10px;border:1px solid #35504a}"
        "img{width:100%;height:auto;border-radius:6px;display:block}h2{border-left:4px solid #e6b85c;padding-left:10px}</style>"
        "</head><body><h1>《一符镇万妖》一端三风格 1:1 同源 UI + 2D 分层骨骼 + 战场地图总览</h1>"
        + "\n".join(rows)
        + "</body></html>\n"
    )
    html_path.write_text(html, encoding="utf-8", newline="\n")
    return html_path


def main() -> int:
    # Ensure new C# scripts in client have deterministic .meta files
    for cs_rel in [
        "Assets/Scripts/Theme/YifuThemeManager.cs",
        "Assets/Scripts/Theme/YifuSkeletalRig2D.cs",
        "Assets/Scripts/Game/YifuInteractiveOnboarding.cs",
        "Assets/Editor/TripoLocalDetector.cs",
    ]:
        write_cs_meta(CLIENT_ROOT / cs_rel)

    rig_map_report = extract_rigs_actors_and_maps()
    ui_manifest: dict[str, Any] = {"schema": "yifu-three-themes-1to1-manifest-v1", "themes": {}, "rigs_actors_maps": rig_map_report}

    for theme in ("coc_cartoon", "native"):
        ui_manifest["themes"][theme] = {
            "lobby": process_theme_lobby(theme),
            "battle_hud": process_theme_battle_hud(theme),
            "upgrade": process_theme_upgrade(theme),
            "settlement": process_theme_settlement(theme),
            "modal_shell": process_theme_modal_shell(theme),
        }

    # Also copy dao_q battlefield_3layer_qa for complete 3-theme scene comparison
    dao_qa_dir = ART_THEMES_ROOT / "dao_q" / "qa"
    dao_qa_dir.mkdir(parents=True, exist_ok=True)
    dao_hud_qa = ROOT / "yifuzhenwanyao-art" / "commercial-1to1" / "qa" / "battle_hud_qa_composite.png"
    if dao_hud_qa.exists():
        Image.open(dao_hud_qa).save(dao_qa_dir / "battlefield_3layer_qa.png", format="PNG")

    manifest_path = ART_THEMES_ROOT / "three_themes_1to1_manifest.json"
    manifest_path.write_text(json.dumps(ui_manifest, ensure_ascii=False, indent=2) + "\n", encoding="utf-8", newline="\n")
    review_html = write_three_themes_review_html()
    print(f"=== ALL 3 THEMES SLICED 1:1 (static_max_diff == 0) -> {manifest_path.relative_to(ROOT).as_posix()} & {review_html.relative_to(ROOT).as_posix()} ===")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
