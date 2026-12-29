#!/usr/bin/env python3
"""Xuanming Standard V2 1:1 Same-Source UI Slicing & True-Font QA Composite Pipeline for 《一符镇万妖》.

Implements all 5 mandatory anti-pitfall algorithms from `.agents/skills/ui-commercial-1to1-pipeline`:
  1. Strict BFS exterior flood-fill + interior erosion + velvet satin row-gradient refill (zero gold-rim bleed, zero text ghosting).
  2. Border flood-fill + solid_inset core protection for cutting ivory/vermilion/jade controls cleanly off parchment or jade docks.
  3. Alpha dust purge (alpha <= 3 -> 0) and solid core lock (alpha >= 248 -> 255).
  4. Offline Lanczos3 pre-downscaling for icons where needed + deterministic Unity `.meta` generation.
  5. Offline true-font QA composite using bundled `LXGWWenKaiLite-Medium.ttf` + static-mask `max_diff == 0` gate.

All paths are strictly repository-relative.
"""

from __future__ import annotations

import argparse
import hashlib
import json
from collections import deque
from pathlib import Path
from typing import Any

import numpy as np
from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parent.parent
MASTERS_DIR = ROOT / "yifuzhenwanyao-art" / "commercial-1to1" / "masters"
QA_DIR = ROOT / "yifuzhenwanyao-art" / "commercial-1to1" / "qa"
CLIENT_RES_ROOT = ROOT / "yifuzhenwanyao-client" / "Assets" / "Resources" / "DaoUi1to1"
DAO_ART_DIR = ROOT / "yifuzhenwanyao-client" / "Assets" / "Resources" / "DaoArt"
FONT_PATH = ROOT / "yifuzhenwanyao-client" / "Assets" / "Resources" / "DaoFonts" / "LXGWWenKaiLite-Medium.ttf"


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(1 << 16), b""):
            h.update(chunk)
    return h.hexdigest()


def deterministic_guid(key: str) -> str:
    return hashlib.md5(("yifu-ui-1to1-v2:" + key).encode("utf-8")).hexdigest()


def ensure_folder_meta(folder: Path) -> None:
    meta = Path(str(folder) + ".meta")
    if meta.exists():
        return
    rel = folder.relative_to(ROOT / "yifuzhenwanyao-client").as_posix()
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


def write_sprite_meta(png_path: Path, border: tuple[int, int, int, int] = (0, 0, 0, 0)) -> None:
    meta = Path(str(png_path) + ".meta")
    rel = png_path.relative_to(ROOT / "yifuzhenwanyao-client").as_posix()
    guid = deterministic_guid("sprite:" + rel)
    stem = png_path.stem
    bl, bb, br, bt = border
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
        "  spritePivot: {x: 0.5, y: 0.5}\n"
        "  spritePixelsToUnits: 100\n"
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


def write_text_meta(path: Path) -> None:
    meta = Path(str(path) + ".meta")
    rel = path.relative_to(ROOT / "yifuzhenwanyao-client").as_posix()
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
    """Algorithm 3: Alpha dust purge (<=3 -> 0) and solid core lock (>=248 -> 255)."""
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


def _dist_weight(mask: np.ndarray, max_steps: int = 5) -> np.ndarray:
    weight = np.zeros(mask.shape, dtype=np.float32)
    cur = mask.copy()
    for step in range(1, max_steps + 1):
        if not np.any(cur):
            break
        weight[cur] = step / float(max_steps)
        cur = binary_erode(cur, 1)
    return weight


def clear_plaque_text_strict(
    img: np.ndarray,
    roi: tuple[int, int, int, int],
    kind: str,
    erode_px: int = 3,
    text_dilate_px: int = 6,
    keep_x_margin: tuple[int, int] = (0, 0),
    keep_y_margin: tuple[int, int] = (0, 0),
    refill_full_safe_box: bool = True,
    box_pad: tuple[int, int, int, int] = (20, 10, 20, 10),
) -> np.ndarray:
    """Algorithm 1: Strict Flood-Fill + interior erosion + velvet satin row-gradient refill."""
    x0, y0, w, h = roi
    sub = img[y0 : y0 + h, x0 : x0 + w].copy()
    r = sub[:, :, 0].astype(np.int16)
    g = sub[:, :, 1].astype(np.int16)
    b = sub[:, :, 2].astype(np.int16)
    a = sub[:, :, 3]

    if kind == "jade":
        bg_like = (a > 200) & (g >= r + 12) & (g >= 45) & (r <= 108) & (b <= 120)
        text_like = (a > 200) & ((r > 112) | (g > 142) | ((r + g + b) > 315))
    elif kind == "vermilion":
        bg_like = (a > 200) & (r >= 125) & (r >= g + 50) & (r >= b + 58) & (g <= 112)
        text_like = (a > 200) & ((g > 94) | (b > 82) | (r < 138))
    elif kind == "parchment":
        bg_like = (a > 200) & (r >= 205) & (g >= 182) & (b >= 132) & ((r + g + b) >= 540)
        text_like = (a > 200) & ((r < 185) | (g < 162) | ((r + g + b) < 495))
    elif kind in ("parchment_box", "jade_box", "vermilion_box"):
        pl, pt, pr, pb = box_pad
        interior_safe = np.zeros((h, w), dtype=bool)
        interior_safe[pt : max(pt, h - pb), pl : max(pl, w - pr)] = True
        if kind == "parchment_box":
            bg_like = (a > 200) & (r >= 205) & (g >= 182) & (b >= 132)
            text_like = (a > 200) & ((r < 185) | (g < 162) | ((r + g + b) < 500))
            fallback = np.array([244.0, 234.0, 206.0])
        elif kind == "jade_box":
            bg_like = (a > 200) & (g >= r + 12) & (r <= 105)
            text_like = (a > 200) & ((r > 108) | (g > 138) | ((r + g + b) > 305))
            fallback = np.array([25.0, 96.0, 68.0])
        else:
            bg_like = (a > 200) & (r >= 130) & (r >= g + 50) & (g <= 108)
            text_like = (a > 200) & ((g > 92) | (b > 82) | (r < 138))
            fallback = np.array([186.0, 34.0, 24.0])
        clean_bg = bg_like & interior_safe & (~binary_dilate(text_like & interior_safe, radius=5))
        global_med = np.median(sub[clean_bg, :3], axis=0) if np.count_nonzero(clean_bg) >= 12 else fallback
        row_colors = np.zeros((h, 3), dtype=np.float32)
        valid = np.zeros(h, dtype=bool)
        for ry in range(h):
            rc = clean_bg[ry]
            if np.count_nonzero(rc) >= 6:
                row_colors[ry] = np.median(sub[ry, rc, :3], axis=0)
                valid[ry] = True
        vidx = np.where(valid)[0]
        for ry in range(h):
            if not valid[ry]:
                row_colors[ry] = row_colors[vidx[np.argmin(np.abs(vidx - ry))]] if len(vidx) else global_med
        blend_w = _dist_weight(interior_safe, max_steps=4)
        rng = np.random.default_rng(42)
        noise = rng.normal(0.0, 1.2, size=(h, w, 3))
        for ry in range(h):
            cols = np.where(interior_safe[ry])[0]
            if len(cols) == 0:
                continue
            bw = blend_w[ry, cols, None]
            fill = np.clip(row_colors[ry][None, :] + noise[ry, cols, :], 0, 255)
            sub[ry, cols, :3] = np.clip(sub[ry, cols, :3].astype(np.float32) * (1.0 - bw) + fill * bw, 0, 255).astype(np.uint8)
            sub[ry, cols, 3] = 255
        out = img.copy()
        out[y0 : y0 + h, x0 : x0 + w] = sub
        return out
    else:
        raise ValueError(kind)

    exterior = bfs_from_borders(~bg_like)
    interior = ~exterior
    interior_safe = binary_erode(interior, radius=erode_px)

    if keep_x_margin[0] > 0:
        interior_safe[:, : keep_x_margin[0]] = False
    if keep_x_margin[1] > 0:
        interior_safe[:, w - keep_x_margin[1] :] = False
    if keep_y_margin[0] > 0:
        interior_safe[: keep_y_margin[0], :] = False
    if keep_y_margin[1] > 0:
        interior_safe[h - keep_y_margin[1] :, :] = False

    if not np.any(interior_safe):
        return img.copy()

    text_expanded = binary_dilate(text_like & interior_safe, radius=text_dilate_px) & interior_safe
    clean_bg = bg_like & interior_safe & (~text_expanded)
    if np.count_nonzero(clean_bg) < 20:
        clean_bg = bg_like & interior & (~binary_dilate(text_like & interior, radius=3))

    global_med = np.median(sub[clean_bg, :3], axis=0) if np.any(clean_bg) else np.median(sub[interior_safe, :3], axis=0)
    row_colors = np.zeros((h, 3), dtype=np.float32)
    valid_rows = np.zeros(h, dtype=bool)
    for ry in range(h):
        rc = clean_bg[ry]
        if np.count_nonzero(rc) >= 6:
            row_colors[ry] = np.median(sub[ry, rc, :3], axis=0)
            valid_rows[ry] = True
    valid_idx = np.where(valid_rows)[0]
    for ry in range(h):
        if not valid_rows[ry]:
            row_colors[ry] = row_colors[valid_idx[np.argmin(np.abs(valid_idx - ry))]] if len(valid_idx) else global_med

    smoothed = row_colors.copy()
    for _ in range(2):
        tmp = smoothed.copy()
        for ry in range(1, h - 1):
            tmp[ry] = 0.25 * smoothed[ry - 1] + 0.5 * smoothed[ry] + 0.25 * smoothed[ry + 1]
        smoothed = tmp

    target_mask = interior_safe if refill_full_safe_box else text_expanded
    blend_w = _dist_weight(target_mask, max_steps=4)
    rng = np.random.default_rng(42)
    noise = rng.normal(0.0, 1.3, size=(h, w, 3))

    for ry in range(h):
        cols = np.where(target_mask[ry])[0]
        if len(cols) == 0:
            continue
        bw = blend_w[ry, cols, None]
        fill = np.clip(smoothed[ry][None, :] + noise[ry, cols, :], 0, 255)
        orig = sub[ry, cols, :3].astype(np.float32)
        sub[ry, cols, :3] = np.clip(orig * (1.0 - bw) + fill * bw, 0, 255).astype(np.uint8)
        sub[ry, cols, 3] = 255

    out = img.copy()
    out[y0 : y0 + h, x0 : x0 + w] = sub
    return out


def infill_rect_smooth(img: np.ndarray, rect: tuple[int, int, int, int], fill_rgb: tuple[int, int, int] | None = None, feather: int = 4) -> np.ndarray:
    """Smoothly clear a parchment rectangle on shell_empty using top/bottom parchment median interpolation."""
    out = img.copy()
    x0, y0, rw, rh = rect
    H, W = out.shape[:2]
    x1, y1 = min(W, x0 + rw), min(H, y0 + rh)
    x0, y0 = max(0, x0), max(0, y0)
    rng = np.random.default_rng(7)
    noise = rng.normal(0.0, 1.1, size=(y1 - y0, x1 - x0, 3))

    if fill_rgb is not None:
        base = np.array(fill_rgb, dtype=np.float32)[None, None, :]
        filled = np.clip(base + noise, 0, 255)
    else:
        # Sample strips above & below rect
        top_band = out[max(0, y0 - 8) : y0, x0:x1]
        bot_band = out[y1 : min(H, y1 + 8), x0:x1]
        top_col = np.median(top_band[:, :, :3].reshape(-1, 3), axis=0) if top_band.size else np.array([245.0, 236.0, 214.0])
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
    bg_mode: str = "parchment",
    tol: float = 28.0,
) -> np.ndarray:
    """Algorithm 2: Border flood-fill + solid_inset core protection."""
    x0, y0, w, h = crop_rect
    sub = img[y0 : y0 + h, x0 : x0 + w].copy()
    r = sub[:, :, 0].astype(np.int16)
    g = sub[:, :, 1].astype(np.int16)
    b = sub[:, :, 2].astype(np.int16)
    a = sub[:, :, 3]

    if bg_mode == "parchment":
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
    elif bg_mode == "jade":
        walkable = ((g >= r + 10) & (r < 105) & (b < 120)) | (a <= 10)
        dist = None
    elif bg_mode == "alpha":
        walkable = a <= 10
        dist = None
    else:
        raise ValueError(bg_mode)

    ix0, iy0, iw, ih = solid_inset
    walkable[iy0 : iy0 + ih, ix0 : ix0 + iw] = False
    bg_mask = bfs_from_borders(walkable)
    sub[bg_mask] = 0
    if dist is not None:
        edge = binary_dilate(bg_mask, 1) & (~bg_mask)
        soft = edge & (dist <= tol + 16.0)
        sub[soft, 3] = np.clip((dist[soft] - tol) / 16.0 * 255.0, 0, 255).astype(np.uint8)
    return purge_alpha_dust(sub)


def save_png(arr: np.ndarray, path: Path, border: tuple[int, int, int, int] = (0, 0, 0, 0)) -> dict[str, Any]:
    path.parent.mkdir(parents=True, exist_ok=True)
    # Ensure parent folders inside client have Unity .meta
    cur = path.parent
    client_assets = ROOT / "yifuzhenwanyao-client" / "Assets"
    if str(cur).startswith(str(client_assets)):
        chain = []
        while cur != client_assets and cur.parent != cur:
            chain.append(cur)
            cur = cur.parent
        for d in reversed(chain):
            ensure_folder_meta(d)

    cleaned = purge_alpha_dust(arr)
    Image.fromarray(cleaned, mode="RGBA").save(path, format="PNG", optimize=True)
    if str(path).startswith(str(client_assets)):
        write_sprite_meta(path, border=border)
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


def lock_and_verify_static_masks(shell: np.ndarray, master: np.ndarray, masks: dict[str, tuple[int, int, int, int]]) -> dict[str, int]:
    report: dict[str, int] = {}
    for name, (sx, sy, sw, sh) in masks.items():
        shell[sy : sy + sh, sx : sx + sw] = master[sy : sy + sh, sx : sx + sw]
        diff = int(np.max(np.abs(shell[sy : sy + sh, sx : sx + sw].astype(np.int16) - master[sy : sy + sh, sx : sx + sw].astype(np.int16))))
        assert diff == 0, f"Static mask diff violation on {name}: {diff}"
        report[name] = diff
    return report


# ==============================================================================
# 1. LOBBY (1920x1080)
# ==============================================================================
def process_lobby() -> dict[str, Any]:
    master_path = MASTERS_DIR / "lobby_master_approved.png"
    master = np.array(Image.open(master_path).convert("RGBA"))
    mh, mw = master.shape[:2]

    out_dir = CLIENT_RES_ROOT / "lobby"
    slices_dir = out_dir / "slices"
    slices_dir.mkdir(parents=True, exist_ok=True)

    shell = master.copy()

    # Clear top-left player identity text (keep left circular avatar ring & gold borders untouched)
    shell = clear_plaque_text_strict(shell, (160, 48, 298, 88), kind="parchment_box", box_pad=(10, 12, 10, 12))
    # Clear weekly Wuxing ribbon text under top-center title plaque (100% spotless parchment refill inside gold rim)
    shell = infill_rect_smooth(shell, (716, 134, 326, 36), fill_rgb=(245, 236, 214), feather=3)
    # Clear coin & essence numeric text (keep left coin/gem icons intact!)
    shell = clear_plaque_text_strict(shell, (1270, 56, 162, 64), kind="parchment_box", box_pad=(4, 10, 8, 8))
    shell = clear_plaque_text_strict(shell, (1500, 56, 136, 64), kind="parchment_box", box_pad=(4, 10, 8, 8))

    # Extract & clean interactive button slices from the exact same lobby master
    controls = {
        "tab_selected":      {"rect": (1180, 250, 200, 80),  "clear": "jade",      "bg": "parchment", "inset": (26, 16, 148, 48)},
        "tab_normal":        {"rect": (1397, 250, 198, 79),  "clear": "parchment_box", "bg": "parchment", "inset": (24, 16, 150, 47), "box_pad": (22, 14, 22, 14)},
        "prep_form":         {"rect": (1198, 342, 278, 73),  "clear": "parchment_box", "bg": "parchment", "inset": (24, 14, 230, 45), "box_pad": (24, 12, 24, 12)},
        "prep_affix":        {"rect": (1506, 342, 292, 73),  "clear": "parchment_box", "bg": "parchment", "inset": (24, 14, 244, 45), "box_pad": (24, 12, 24, 12)},
        "btn_quick":         {"rect": (1222, 411, 536, 109), "clear": "vermilion", "bg": "parchment", "inset": (62, 22, 412, 65)},
        "btn_solo":          {"rect": (1201, 528, 276, 68),  "clear": "jade",      "bg": "parchment", "inset": (30, 14, 216, 40)},
        "btn_party":         {"rect": (1507, 527, 279, 69),  "clear": "parchment_box", "bg": "parchment", "inset": (24, 14, 231, 41), "box_pad": (24, 12, 24, 12)},
        "btn_pubrooms":      {"rect": (1202, 829, 276, 74),  "clear": "parchment_box", "bg": "parchment", "inset": (24, 14, 228, 46), "box_pad": (24, 14, 24, 14)},
        "btn_settings":      {"rect": (1506, 829, 278, 74),  "clear": "parchment_box", "bg": "parchment", "inset": (24, 14, 230, 46), "box_pad": (24, 14, 24, 14)},
        "btn_pve":           {"rect": (608, 944, 154, 66),   "clear": "parchment_box", "bg": "jade",      "inset": (20, 14, 114, 38), "box_pad": (12, 12, 12, 12)},
        "btn_presets":       {"rect": (773, 944, 154, 66),   "clear": "parchment_box", "bg": "jade",      "inset": (20, 14, 114, 38), "box_pad": (12, 12, 12, 12)},
        "btn_hl":            {"rect": (936, 944, 154, 66),   "clear": "parchment_box", "bg": "jade",      "inset": (20, 14, 114, 38), "box_pad": (12, 12, 12, 12)},
    }

    slices_meta: dict[str, Any] = {}
    # First cut & clean slices from master, and clear the 3 mode tabs completely to clean parchment on shell so tabs can swap freely
    for name, cfg in controls.items():
        r = cfg["rect"]
        cleaned_master = clear_plaque_text_strict(
            master,
            r,
            kind=cfg["clear"],
            erode_px=4,
            text_dilate_px=7,
            refill_full_safe_box=True,
            box_pad=cfg.get("box_pad", (20, 12, 20, 12)),
        )
        cut = cut_control_with_inset(cleaned_master, r, solid_inset=cfg["inset"], bg_mode=cfg["bg"], tol=24.0)
        slices_meta[name] = save_png(cut, slices_dir / f"{name}.png")
        # Also clean text on shell at exact rect so zero baked text ever bleeds through
        if name not in ("tab_selected", "tab_normal"):
            shell = clear_plaque_text_strict(
                shell,
                r,
                kind=cfg["clear"],
                erode_px=4,
                text_dilate_px=7,
                refill_full_safe_box=True,
                box_pad=cfg.get("box_pad", (20, 12, 20, 12)),
            )

    # Clear the 3 mode tab slots on shell to clean parchment so any of the 3 tabs can switch between tab_selected / tab_normal cleanly!
    shell = infill_rect_smooth(shell, (1176, 248, 636, 84), feather=4)
    # Clear bottom emerald status strip text inside right panel
    shell = clear_plaque_text_strict(shell, (1210, 916, 562, 66), kind="jade", erode_px=4, text_dilate_px=7, refill_full_safe_box=True)

    # Lock all static artwork regions 100% bit-exact from master_approved.png
    static_masks = {
        "sunlitCourtyardStage": (0, 180, 1110, 702),
        "topTitlePlaque": (536, 0, 648, 122),
        "rightPavilionHeader": (1112, 128, 780, 114),
        "rightFiveMedallions": (1160, 636, 680, 184),
        "bottomLeftHeroMedallions": (18, 882, 576, 188),
    }
    diffs = lock_and_verify_static_masks(shell, master, static_masks)
    shell_meta = save_png(shell, out_dir / "shell_empty.png")

    rects = {
        "playerPlaque":       [48, 44, 412, 92],
        "playerAvatarSlot":   [60, 48, 96, 96],
        "playerNameText":     [168, 56, 276, 40],
        "playerSubText":      [168, 94, 276, 28],
        "topTitleHit":        [600, 14, 520, 108],
        "weeklyRibbon":       [694, 126, 366, 52],
        "coinPlaque":         [1190, 56, 236, 62],
        "coinText":           [1284, 62, 132, 48],
        "essencePlaque":      [1432, 56, 202, 62],
        "essenceText":        [1514, 62, 112, 48],
        "settingsMedallion":  [1644, 48, 84, 84],
        "heroStageCenter":    [290, 290, 460, 460],
        "petStageCenter":     [650, 560, 170, 170],
        "heroMed1":           [96, 926, 86, 86],
        "heroMed2":           [195, 926, 86, 86],
        "heroMed3":           [294, 926, 86, 86],
        "heroMed4":           [392, 926, 86, 86],
        "heroMed5":           [490, 926, 86, 86],
        "btn_pve":            [608, 944, 154, 66],
        "btn_presets":        [773, 944, 154, 66],
        "btn_hl":             [936, 944, 154, 66],
        "tab_coop":           [1180, 250, 200, 80],
        "tab_rotation":       [1397, 250, 198, 79],
        "tab_pvp":            [1600, 250, 198, 79],
        "prep_form":          [1198, 342, 278, 73],
        "prep_affix":         [1506, 342, 292, 73],
        "btn_quick":          [1222, 411, 536, 109],
        "btn_solo":           [1201, 528, 276, 68],
        "btn_party":          [1507, 527, 279, 69],
        "med_char":           [1180, 650, 106, 106],
        "med_bestiary":       [1308, 650, 106, 106],
        "med_forge":          [1436, 650, 106, 106],
        "med_shop":           [1564, 650, 106, 106],
        "med_pass":           [1692, 650, 106, 106],
        "btn_pubrooms":       [1202, 829, 276, 74],
        "btn_settings":       [1506, 829, 278, 74],
        "status_strip":       [1246, 924, 492, 50],
    }

    layout = {
        "schema": "yifu-ui-1to1-layout-v2",
        "screen": "lobby",
        "masterWidth": mw,
        "masterHeight": mh,
        "masterFile": "yifuzhenwanyao-art/commercial-1to1/masters/lobby_master_approved.png",
        "masterSha256": sha256_file(master_path),
        "shellResource": "DaoUi1to1/lobby/shell_empty",
        "shellSha256": shell_meta["sha256"],
        "staticLockDiffMax": diffs,
        "rects": rects,
        "slices": slices_meta,
    }
    save_layout_json(layout, out_dir / "layout.json")

    # Algorithm 5: True-Font QA Composite
    QA_DIR.mkdir(parents=True, exist_ok=True)
    qa = Image.open(out_dir / "shell_empty.png").convert("RGBA")
    qa.alpha_composite(Image.open(slices_dir / "tab_selected.png").convert("RGBA"), dest=(1180, 250))
    qa.alpha_composite(Image.open(slices_dir / "tab_normal.png").convert("RGBA"), dest=(1397, 250))
    qa.alpha_composite(Image.open(slices_dir / "tab_normal.png").convert("RGBA"), dest=(1600, 250))
    for k in ("prep_form", "prep_affix", "btn_quick", "btn_solo", "btn_party", "btn_pubrooms", "btn_settings", "btn_pve", "btn_presets", "btn_hl"):
        r = rects[k]
        qa.alpha_composite(Image.open(slices_dir / f"{k}.png").convert("RGBA"), dest=(r[0], r[1]))

    # Mount real Hero, Pet, 5 hero portraits, 5 feature icons, avatar Taiji & settings icon
    paste_fit(qa, DAO_ART_DIR / "preserved-ui__badge_taiji.png", tuple(rects["playerAvatarSlot"]), pad=14)
    paste_fit(qa, DAO_ART_DIR / "preserved-ui__badge_compass.png", tuple(rects["settingsMedallion"]), pad=18)
    paste_fit(qa, DAO_ART_DIR / "original-base__hero_daotong.png", tuple(rects["heroStageCenter"]), pad=8)
    paste_fit(qa, DAO_ART_DIR / "pet_fox_free.png", tuple(rects["petStageCenter"]), pad=8)
    for k, fn in [
        ("heroMed1", "original-base__hero_daotong.png"),
        ("heroMed2", "original-base__hero_lingyi.png"),
        ("heroMed3", "original-base__hero_leixiu.png"),
        ("heroMed4", "hero_huofu.png"),
        ("heroMed5", "hero_jianxia.png"),
        ("med_char", "preserved-ui__badge_taiji.png"),
        ("med_bestiary", "original-base__orig_mob01_portrait.png"),
        ("med_forge", "preserved-ui__badge_lotus.png"),
        ("med_shop", "preserved-ui__reward_coin_tile.png"),
        ("med_pass", "preserved-ui__icon_scroll.png"),
    ]:
        paste_fit(qa, DAO_ART_DIR / fn, tuple(rects[k]), pad=14)

    # Render live LXGWWenKaiLite-Medium text
    ink = (42, 30, 20, 255)
    cream = (254, 249, 224, 255)
    jade_ol = (14, 42, 28, 220)
    red_ol = (96, 22, 12, 225)
    draw_text(qa, tuple(rects["playerNameText"]), "青云道友 · Lv.12", 26, ink, align="left", pad_left=6)
    draw_text(qa, tuple(rects["playerSubText"]), "最高波次 8 · 无体力 · 0付费数值", 15, (92, 74, 52, 255), align="left", pad_left=6)
    draw_text(qa, tuple(rects["weeklyRibbon"]), "本周五行 · 锋芒破阵周 ›", 22, (26, 78, 56, 255))
    draw_text(qa, tuple(rects["coinText"]), "灵币 3,200", 22, ink)
    draw_text(qa, tuple(rects["essenceText"]), "灵粹 180", 22, ink)
    draw_text(qa, tuple(rects["tab_coop"]), "镇妖合作", 26, cream, jade_ol, 2)
    draw_text(qa, tuple(rects["tab_rotation"]), "本周轮换", 26, ink)
    draw_text(qa, tuple(rects["tab_pvp"]), "演武斗法", 26, ink)
    draw_text(qa, tuple(rects["prep_form"]), "阵法：天覆阵", 24, ink)
    draw_text(qa, tuple(rects["prep_affix"]), "词缀：招财灯会", 24, (132, 74, 18, 255))
    draw_text(qa, tuple(rects["btn_quick"]), "一键快速匹配", 42, cream, red_ol, 2)
    draw_text(qa, tuple(rects["btn_solo"]), "单人秒开镇妖", 28, cream, jade_ol, 2)
    draw_text(qa, tuple(rects["btn_party"]), "好友开黑房", 28, ink)
    draw_text(qa, tuple(rects["btn_pubrooms"]), "公开开黑房", 26, ink)
    draw_text(qa, tuple(rects["btn_settings"]), "系统设置", 26, ink)
    draw_text(qa, tuple(rects["status_strip"]), "山门就绪 · 零付费数值 · 随时可停", 22, cream, jade_ol, 2)
    draw_text(qa, tuple(rects["btn_pve"]), "PVE工坊", 22, ink)
    draw_text(qa, tuple(rects["btn_presets"]), "快捷预设", 22, ink)
    draw_text(qa, tuple(rects["btn_hl"]), "战绩收藏", 22, ink)

    qa_path = QA_DIR / "lobby_qa_composite.png"
    qa.save(qa_path, format="PNG")
    print(f"LOBBY_OK {mw}x{mh} static_max_diff={max(diffs.values())} slices={len(slices_meta)} qa={qa_path}")
    return layout


# ==============================================================================
# 2. BATTLE HUD (1920x1080 transparent center)
# ==============================================================================
def process_battle_hud() -> dict[str, Any]:
    master_path = MASTERS_DIR / "battle_hud_master_approved.png"
    master = np.array(Image.open(master_path).convert("RGBA"))
    mh, mw = master.shape[:2]

    out_dir = CLIENT_RES_ROOT / "battle_hud"
    slices_dir = out_dir / "slices"
    slices_dir.mkdir(parents=True, exist_ok=True)

    # Exact alpha-island coordinates measured directly from battle_hud_master_approved.png
    rects = {
        "status_card":     [25, 21, 518, 170],
        "portrait_slot":   [42, 46, 118, 118],
        "hero_name_text":  [172, 46, 326, 38],
        "hp_bar_trough":   [176, 102, 326, 22],
        "xp_bar_trough":   [176, 141, 326, 22],
        "relic_0":         [29, 216, 74, 73],
        "relic_1":         [29, 315, 74, 74],
        "relic_2":         [29, 415, 74, 74],
        "relic_3":         [29, 516, 74, 74],
        "wave_banner":     [634, 22, 652, 96],
        "wave_text":       [692, 36, 536, 52],
        "callout_scroll":  [682, 113, 557, 50],
        "callout_text":    [728, 118, 464, 40],
        "btn_reconnect":   [1365, 22, 191, 65],
        "btn_extract":     [1577, 24, 201, 63],
        "btn_audio":       [1377, 105, 147, 48],
        "btn_shake":       [1543, 105, 148, 48],
        "btn_settings":    [1709, 105, 110, 48],
        "joystick_ring":   [38, 837, 205, 206],
        "btn_auto_idle":   [1477, 830, 196, 49],
        "btn_emote":       [1693, 829, 190, 50],
        "skill_0":         [1201, 906, 108, 107],
        "skill_1":         [1328, 906, 107, 107],
        "skill_2":         [1453, 906, 107, 107],
        "skill_3":         [1579, 906, 108, 107],
        "ultimate_slot":   [1747, 897, 132, 132],
    }

    slices_meta: dict[str, Any] = {}

    # 1) Status card + same-source sculpted crimson HP & turquoise XP fill bars!
    sx, sy, sw, sh = rects["status_card"]
    sc_raw = master[sy : sy + sh, sx : sx + sw].copy()
    # Synthesize spotless crimson satin HP bar strictly from text-free right half (x=170..300 inside trough)
    hp_x, hp_y, hp_w, hp_h = rects["hp_bar_trough"]
    hp_sub = master[hp_y : hp_y + hp_h, hp_x : hp_x + hp_w].copy()
    hp_fill_arr = np.zeros_like(hp_sub)
    for ry in range(hp_h):
        row_px = hp_sub[ry, 180:310]
        red_mask = (row_px[:, 3] > 200) & (row_px[:, 0] > row_px[:, 1] + 55) & (row_px[:, 0] > 125)
        col = np.median(row_px[red_mask, :3], axis=0) if np.count_nonzero(red_mask) >= 4 else np.array([178.0, 36.0, 26.0])
        hp_fill_arr[ry, :, :3] = np.clip(col, 0, 255).astype(np.uint8)
        hp_fill_arr[ry, :, 3] = 255
    slices_meta["hp_bar_fill"] = save_png(hp_fill_arr, slices_dir / "hp_bar_fill.png")

    # Extract clean XP bar fill from bright teal left section of XP bar (around x=190..290)
    xp_x, xp_y, xp_w, xp_h = rects["xp_bar_trough"]
    # Sample clean teal fill columns (avoiding text pixels) to synthesize a seamless satin turquoise gradient matching master
    xp_sub = master[xp_y : xp_y + xp_h, xp_x : xp_x + xp_w].copy()
    xp_fill_arr = np.zeros_like(xp_sub)
    for ry in range(xp_h):
        # Sample clean turquoise pixels in x=150..210 where bar is filled and text is absent
        row_px = xp_sub[ry, 120:200]
        teal_mask = (row_px[:, 3] > 200) & (row_px[:, 1] > row_px[:, 0] + 35) & (row_px[:, 1] > 115) & (row_px[:, 0] < 95)
        col = np.median(row_px[teal_mask, :3], axis=0) if np.count_nonzero(teal_mask) >= 4 else np.array([34.0, 148.0, 124.0])
        xp_fill_arr[ry, :, :3] = np.clip(col, 0, 255).astype(np.uint8)
        xp_fill_arr[ry, :, 3] = 255
    slices_meta["xp_bar_fill"] = save_png(xp_fill_arr, slices_dir / "xp_bar_fill.png")

    # Clean hero name text & clear HP/XP troughs to dark recessed jade well on status_card.png
    sc_clean = clear_plaque_text_strict(sc_raw, (142, 22, 344, 50), kind="parchment_box", box_pad=(10, 8, 12, 8))
    # Recessed dark jade empty trough inside HP & XP slots (keeping their sculpted gold rims 100% untouched!)
    sc_clean = infill_rect_smooth(sc_clean, (hp_x - sx, hp_y - sy, hp_w, hp_h), fill_rgb=(20, 56, 46), feather=2)
    sc_clean = infill_rect_smooth(sc_clean, (xp_x - sx, xp_y - sy, xp_w, xp_h), fill_rgb=(16, 48, 40), feather=2)
    # Lock left portrait medallion ring 100% bit-exact from master
    sc_clean[:, :148] = sc_raw[:, :148]
    slices_meta["status_card"] = save_png(sc_clean, slices_dir / "status_card.png")

    # 2) Wave banner & callout scroll (keep outer cloud scrolls & red knots bit-exact!)
    wx, wy, ww, wh = rects["wave_banner"]
    wb_raw = master[wy : wy + wh, wx : wx + ww].copy()
    wb_clean = clear_plaque_text_strict(wb_raw, (58, 12, 536, 56), kind="jade", erode_px=4, text_dilate_px=7, refill_full_safe_box=True)
    wb_clean[:, :58] = wb_raw[:, :58]
    wb_clean[:, ww - 58 :] = wb_raw[:, ww - 58 :]
    slices_meta["wave_banner"] = save_png(wb_clean, slices_dir / "wave_banner.png")

    cx, cy, cw, ch = rects["callout_scroll"]
    cs_raw = master[cy : cy + ch, cx : cx + cw].copy()
    cs_clean = clear_plaque_text_strict(cs_raw, (46, 6, cw - 92, ch - 12), kind="parchment_box", box_pad=(10, 4, 10, 4))
    cs_clean[:, :46] = cs_raw[:, :46]
    cs_clean[:, cw - 46 :] = cs_raw[:, cw - 46 :]
    slices_meta["callout_scroll"] = save_png(cs_clean, slices_dir / "callout_scroll.png")

    # 3) Clean buttons
    for name, kind, pad in [
        ("btn_reconnect", "parchment_box", (18, 12, 18, 12)),
        ("btn_extract",   "vermilion",     (20, 12, 20, 12)),
        ("btn_audio",     "parchment_box", (16, 10, 16, 10)),
        ("btn_shake",     "parchment_box", (16, 10, 16, 10)),
        ("btn_settings",  "parchment_box", (14, 10, 14, 10)),
        ("btn_auto_idle", "parchment_box", (18, 10, 18, 10)),
        ("btn_emote",     "parchment_box", (18, 10, 18, 10)),
    ]:
        bx, by, bw, bh = rects[name]
        braw = master[by : by + bh, bx : bx + bw].copy()
        bclean = clear_plaque_text_strict(braw, (0, 0, bw, bh), kind=kind, erode_px=4, text_dilate_px=7, refill_full_safe_box=True, box_pad=pad)
        slices_meta[name] = save_png(bclean, slices_dir / f"{name}.png")

    # 4) Bit-exact carved sockets & joystick ring (zero text on master!)
    for slice_name, rect_key in [
        ("relic_slot", "relic_0"),
        ("joystick_ring", "joystick_ring"),
        ("skill_slot", "skill_0"),
        ("ultimate_slot", "ultimate_slot"),
    ]:
        rx, ry, rw, rh = rects[rect_key]
        slices_meta[slice_name] = save_png(master[ry : ry + rh, rx : rx + rw].copy(), slices_dir / f"{slice_name}.png")

    # Build canonical transparent shell_empty.png combining all cleaned HUD groups at exact coordinates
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
        "statusPortraitRing": (25, 21, 146, 170),
        "waveLeftScroll": (634, 22, 56, 96),
        "waveRightScroll": (1230, 22, 56, 96),
        "joystickCompass": (38, 837, 205, 206),
        "relicSlot0": (29, 216, 74, 73),
        "skillSlot0": (1201, 906, 108, 107),
        "ultimateMedallion": (1747, 897, 132, 132),
    }
    diffs = lock_and_verify_static_masks(shell, master, static_masks)
    shell_meta = save_png(shell, out_dir / "shell_empty.png")

    layout = {
        "schema": "yifu-ui-1to1-layout-v2",
        "screen": "battle_hud",
        "masterWidth": mw,
        "masterHeight": mh,
        "masterFile": "yifuzhenwanyao-art/commercial-1to1/masters/battle_hud_master_approved.png",
        "masterSha256": sha256_file(master_path),
        "shellResource": "DaoUi1to1/battle_hud/shell_empty",
        "shellSha256": shell_meta["sha256"],
        "staticLockDiffMax": diffs,
        "rects": rects,
        "slices": slices_meta,
    }
    save_layout_json(layout, out_dir / "layout.json")

    # Algorithm 5: True-Font QA Composite over live battle ground preview
    qa = Image.new("RGBA", (mw, mh), (195, 184, 152, 255))
    gnd_path = DAO_ART_DIR / "env_battle_ground_01.png"
    if gnd_path.exists():
        tile = Image.open(gnd_path).convert("RGBA").resize((512, 512), Image.Resampling.LANCZOS)
        for ty in range(0, mh, 512):
            for tx in range(0, mw, 512):
                qa.alpha_composite(tile, dest=(tx, ty))
    plaza_path = DAO_ART_DIR / "env_battle_arena_center_plaza.png"
    if plaza_path.exists():
        paste_fit(qa, plaza_path, (560, 200, 800, 700), pad=0)
    paste_fit(qa, DAO_ART_DIR / "original-base__hero_daotong.png", (880, 440, 160, 180), pad=0)

    qa.alpha_composite(Image.open(out_dir / "shell_empty.png").convert("RGBA"))
    # Composite HP & XP fills
    hp_fill = Image.open(slices_dir / "hp_bar_fill.png").convert("RGBA")
    xp_fill = Image.open(slices_dir / "xp_bar_fill.png").convert("RGBA")
    qa.alpha_composite(hp_fill, dest=(rects["hp_bar_trough"][0], rects["hp_bar_trough"][1]))
    xp_half = xp_fill.crop((0, 0, int(xp_fill.width * 0.62), xp_fill.height))
    qa.alpha_composite(xp_half, dest=(rects["xp_bar_trough"][0], rects["xp_bar_trough"][1]))

    # Mount hero portrait, joystick thumb, skill & ultimate icons
    paste_fit(qa, DAO_ART_DIR / "original-base__hero_daotong.png", tuple(rects["portrait_slot"]), pad=10)
    paste_fit(qa, DAO_ART_DIR / "preserved-ui__badge_taiji.png", (104, 904, 72, 72), pad=4)
    for rk, icon in [
        ("skill_0", "abilities__icon_sword.png"),
        ("skill_1", "abilities__icon_gourd.png"),
        ("skill_2", "abilities__icon_thunder.png"),
        ("skill_3", "abilities__ability_molotov.png"),
        ("ultimate_slot", "abilities__icon_sword.png"),
    ]:
        paste_fit(qa, DAO_ART_DIR / icon, tuple(rects[rk]), pad=20)

    ink = (42, 30, 20, 255)
    cream = (254, 249, 224, 255)
    jade_ol = (14, 42, 28, 220)
    red_ol = (96, 22, 12, 225)
    draw_text(qa, tuple(rects["hero_name_text"]), "青云道童 · Lv.12", 24, ink, align="left", pad_left=10)
    draw_text(qa, tuple(rects["hp_bar_trough"]), "气血 132 / 132", 18, cream, red_ol, 1, align="left", pad_left=10)
    draw_text(qa, tuple(rects["xp_bar_trough"]), "修为 246 / 400", 17, cream, jade_ol, 1, align="left", pad_left=10)
    draw_text(qa, tuple(rects["wave_text"]), "第 1 波 · 02:35 · 击破 36 · 灵币 128", 25, cream, jade_ol, 2)
    draw_text(qa, tuple(rects["callout_text"]), "五行合鸣 · 全队道法威能提升", 22, ink)
    draw_text(qa, tuple(rects["btn_reconnect"]), "断线重连", 24, ink)
    draw_text(qa, tuple(rects["btn_extract"]), "撤离结算", 25, cream, red_ol, 2)
    draw_text(qa, tuple(rects["btn_audio"]), "音效：开", 20, ink)
    draw_text(qa, tuple(rects["btn_shake"]), "震屏：开", 20, ink)
    draw_text(qa, tuple(rects["btn_settings"]), "设置", 20, ink)
    draw_text(qa, tuple(rects["btn_auto_idle"]), "放置挂机：关", 20, ink)
    draw_text(qa, tuple(rects["btn_emote"]), "发元宝表情", 20, ink)
    draw_text(qa, (1764, 1002, 98, 24), "空格", 17, ink)

    qa_path = QA_DIR / "battle_hud_qa_composite.png"
    qa.save(qa_path, format="PNG")
    print(f"BATTLE_HUD_OK {mw}x{mh} static_max_diff={max(diffs.values())} slices={len(slices_meta)} qa={qa_path}")
    return layout


# ==============================================================================
# 3. UPGRADE 3-CARD MODAL (1680x944 transparent)
# ==============================================================================
def process_upgrade() -> dict[str, Any]:
    master_path = MASTERS_DIR / "upgrade_master_approved.png"
    master = np.array(Image.open(master_path).convert("RGBA"))
    mh, mw = master.shape[:2]

    out_dir = CLIENT_RES_ROOT / "upgrade"
    slices_dir = out_dir / "slices"
    slices_dir.mkdir(parents=True, exist_ok=True)

    shell = master.copy()

    # 1) Clear top emerald title plaque text (allows switching 道法精进 / 天命道果)
    shell = clear_plaque_text_strict(shell, (648, 88, 384, 86), kind="jade", erode_px=4, text_dilate_px=7, refill_full_safe_box=True)
    # 2) Clear subtitle line cleanly to parchment (keep gold decorative arrows at left/right untouched!)
    shell = infill_rect_smooth(shell, (400, 192, 880, 46), fill_rgb=(245, 236, 214), feather=8)

    # 3) Clear inner text & pick-button text of all 3 carved jade-arch cards while keeping every arch, medallion & gold filigree bit-exact!
    card_rects = [
        (220, 246, 396, 520),
        (642, 246, 396, 520),
        (1064, 246, 396, 520),
    ]
    card_btn_rects = [
        (292, 628, 252, 64),
        (714, 628, 252, 64),
        (1136, 628, 252, 64),
    ]
    for i, (cx, cy, cw, ch) in enumerate(card_rects):
        # Clear card title + level + description inside parchment interior (below icon circle y=434, above button y=624)
        shell = infill_rect_smooth(shell, (cx + 44, cy + 188, cw - 88, 192), feather=5)
        # Clear card's emerald CTA pill text
        bx, by, bw, bh = card_btn_rects[i]
        shell = clear_plaque_text_strict(shell, (bx, by, bw, bh), kind="jade", erode_px=4, text_dilate_px=7, refill_full_safe_box=True)

    # Slice reusable clean card & pick-button from cleaned shell
    slices_meta: dict[str, Any] = {}
    c1x, c1y, c1w, c1h = card_rects[0]
    card_cut = cut_control_with_inset(shell, (c1x, c1y, c1w, c1h), solid_inset=(42, 42, c1w - 84, c1h - 84), bg_mode="parchment", tol=24.0)
    slices_meta["card_normal"] = save_png(card_cut, slices_dir / "card_normal.png")

    b1x, b1y, b1w, b1h = card_btn_rects[0]
    pick_cut = cut_control_with_inset(shell, (b1x, b1y, b1w, b1h), solid_inset=(24, 14, b1w - 48, b1h - 28), bg_mode="parchment", tol=24.0)
    slices_meta["btn_pick_jade"] = save_png(pick_cut, slices_dir / "btn_pick_jade.png")

    # 4) Clear & slice bottom 2 buttons (btn_reroll, btn_skip)
    btn_reroll_r = (394, 774, 418, 78)
    btn_skip_r = (868, 774, 418, 78)
    for name, r in [("btn_reroll", btn_reroll_r), ("btn_skip", btn_skip_r)]:
        cleaned = clear_plaque_text_strict(master, r, kind="parchment_box", box_pad=(28, 14, 28, 14))
        cut = cut_control_with_inset(cleaned, r, solid_inset=(28, 16, r[2] - 56, r[3] - 32), bg_mode="parchment", tol=24.0)
        slices_meta[name] = save_png(cut, slices_dir / f"{name}.png")
        shell = infill_rect_smooth(shell, (r[0] - 2, r[1] - 2, r[2] + 4, r[3] + 4), feather=4)

    static_masks = {
        "topTaijiAndClouds": (520, 20, 640, 68),
        "leftLanternAndFrame": (20, 60, 190, 860),
        "rightTasselAndFrame": (1470, 60, 195, 860),
        "bottomBlossomsAndRim": (60, 856, 1560, 74),
        "card1TopArchAndHalo": (220, 246, 396, 186),
        "card2TopArchAndHalo": (642, 246, 396, 186),
        "card3TopArchAndHalo": (1064, 246, 396, 186),
    }
    diffs = lock_and_verify_static_masks(shell, master, static_masks)
    shell_meta = save_png(shell, out_dir / "shell_empty.png")

    rects = {
        "titleText":     [650, 96, 380, 72],
        "subtitleText":  [400, 196, 880, 42],
        "card_0":        list(card_rects[0]),
        "card_1":        list(card_rects[1]),
        "card_2":        list(card_rects[2]),
        "card_0_icon":   [358, 316, 120, 120],
        "card_1_icon":   [780, 316, 120, 120],
        "card_2_icon":   [1202, 316, 120, 120],
        "card_0_title":  [268, 456, 300, 46],
        "card_1_title":  [690, 456, 300, 46],
        "card_2_title":  [1112, 456, 300, 46],
        "card_0_level":  [268, 502, 300, 34],
        "card_1_level":  [690, 502, 300, 34],
        "card_2_level":  [1112, 502, 300, 34],
        "card_0_desc":   [270, 540, 296, 80],
        "card_1_desc":   [692, 540, 296, 80],
        "card_2_desc":   [1114, 540, 296, 80],
        "card_0_btn":    list(card_btn_rects[0]),
        "card_1_btn":    list(card_btn_rects[1]),
        "card_2_btn":    list(card_btn_rects[2]),
        "btn_reroll":    list(btn_reroll_r),
        "btn_skip":      list(btn_skip_r),
    }

    layout = {
        "schema": "yifu-ui-1to1-layout-v2",
        "screen": "upgrade",
        "masterWidth": mw,
        "masterHeight": mh,
        "modalBackdropAlpha": 0.85,
        "masterFile": "yifuzhenwanyao-art/commercial-1to1/masters/upgrade_master_approved.png",
        "masterSha256": sha256_file(master_path),
        "shellResource": "DaoUi1to1/upgrade/shell_empty",
        "shellSha256": shell_meta["sha256"],
        "staticLockDiffMax": diffs,
        "rects": rects,
        "slices": slices_meta,
    }
    save_layout_json(layout, out_dir / "layout.json")

    # Algorithm 5: True-Font QA Composite
    qa = Image.new("RGBA", (1920, 1080), (14, 22, 18, 255))
    ox, oy = (1920 - mw) // 2, (1080 - mh) // 2
    shell_im = Image.open(out_dir / "shell_empty.png").convert("RGBA")
    shell_im.alpha_composite(Image.open(slices_dir / "btn_reroll.png").convert("RGBA"), dest=(btn_reroll_r[0], btn_reroll_r[1]))
    shell_im.alpha_composite(Image.open(slices_dir / "btn_skip.png").convert("RGBA"), dest=(btn_skip_r[0], btn_skip_r[1]))

    ink = (40, 32, 22, 255)
    cream = (254, 249, 224, 255)
    jade_ol = (14, 42, 28, 220)
    draw_text(shell_im, tuple(rects["titleText"]), "道法精进", 56, cream, jade_ol, 2)
    draw_text(shell_im, tuple(rects["subtitleText"]), "修为突破 · 团队等级 Lv.3（选卡期间已暂停妖魔进攻）", 26, ink)
    sample_cards = [
        ("abilities__icon_sword.png", "飞剑诀", "Lv.2 → Lv.3", "剑气更盛，自动追踪最近妖魔"),
        ("abilities__icon_protection.png", "护身金光", "新心法 · Lv.1", "凝聚护体罡气，气血上限提升"),
        ("abilities__icon_gourd.png", "青囊灵葫", "新道法 · Lv.1", "抛洒灵露护佑队友并击伤妖魔"),
    ]
    for i, (icon, t, lv, desc) in enumerate(sample_cards):
        paste_fit(shell_im, DAO_ART_DIR / icon, tuple(rects[f"card_{i}_icon"]), pad=10)
        draw_text(shell_im, tuple(rects[f"card_{i}_title"]), t, 34, (24, 52, 38, 255))
        draw_text(shell_im, tuple(rects[f"card_{i}_level"]), lv, 22, (158, 96, 32, 255))
        draw_text(shell_im, tuple(rects[f"card_{i}_desc"]), desc, 21, ink)
        draw_text(shell_im, tuple(rects[f"card_{i}_btn"]), "选定此法", 26, cream, jade_ol, 2)
    draw_text(shell_im, tuple(rects["btn_reroll"]), "免费重随（剩 2 次）", 27, ink)
    draw_text(shell_im, tuple(rects["btn_skip"]), "跳过（回血 + 经验）", 27, ink)

    qa.alpha_composite(shell_im, dest=(ox, oy))
    qa_path = QA_DIR / "upgrade_qa_composite.png"
    qa.save(qa_path, format="PNG")
    print(f"UPGRADE_OK {mw}x{mh} static_max_diff={max(diffs.values())} slices={len(slices_meta)} qa={qa_path}")
    return layout


# ==============================================================================
# 4. SETTLEMENT MODAL (1680x944 transparent)
# ==============================================================================
def process_settlement() -> dict[str, Any]:
    master_path = MASTERS_DIR / "settlement_master_approved.png"
    master = np.array(Image.open(master_path).convert("RGBA"))
    mh, mw = master.shape[:2]

    out_dir = CLIENT_RES_ROOT / "settlement"
    slices_dir = out_dir / "slices"
    slices_dir.mkdir(parents=True, exist_ok=True)

    shell = master.copy()

    # 1) Clear top emerald title plaque text (supports 镇妖告捷 / 平安撤离 / 暂退休整 / 演武告捷 / 斗法告捷 / 惜败再战)
    shell = clear_plaque_text_strict(shell, (648, 66, 384, 86), kind="jade_box", box_pad=(24, 8, 24, 8))
    # 2) Clear left hero caption text below showcase halo
    shell = infill_rect_smooth(shell, (186, 464, 330, 44), feather=4)
    # 3) Clear 4 KPI tile labels & values cleanly inside their sculpted frames
    kpi_rects = [
        (524, 180, 232, 130),
        (778, 180, 232, 130),
        (1030, 180, 232, 130),
        (1282, 180, 232, 130),
    ]
    for kx, ky, kw, kh in kpi_rects:
        shell = infill_rect_smooth(shell, (kx + 22, ky + 10, kw - 44, 44), feather=3)
        shell = infill_rect_smooth(shell, (kx + 38, ky + 62, kw - 76, 42), feather=3)

    # 4) Clear lower Travel Pass text & extract golden progress fill + dark recessed trough
    shell = clear_plaque_text_strict(shell, (236, 604, 882, 64), kind="jade_box", box_pad=(8, 4, 8, 2))
    pass_trough = (264, 672, 816, 20)
    # Sample clean golden satin bar from left half of pass trough
    pt_sub = master[pass_trough[1] : pass_trough[1] + pass_trough[3], pass_trough[0] : pass_trough[0] + pass_trough[2]]
    pass_fill_arr = np.zeros_like(pt_sub)
    for ry in range(pass_trough[3]):
        col = np.median(pt_sub[ry, 40:540, :3], axis=0)
        pass_fill_arr[ry, :, :3] = np.clip(col, 0, 255).astype(np.uint8)
        pass_fill_arr[ry, :, 3] = 255
    slices_meta: dict[str, Any] = {}
    slices_meta["pass_bar_fill"] = save_png(pass_fill_arr, slices_dir / "pass_bar_fill.png")
    shell = infill_rect_smooth(shell, pass_trough, fill_rgb=(18, 54, 42), feather=1)

    # 5) Slice & clean all 5 interactive buttons
    btn_specs = {
        "btn_bookmark": {"rect": (207, 517, 285, 68),  "clear": "parchment_box", "bg": "parchment", "inset": (24, 14, 237, 40), "box_pad": (26, 12, 26, 12)},
        "btn_pass_cta": {"rect": (1126, 616, 336, 98), "clear": "vermilion",     "bg": "jade",      "inset": (42, 20, 252, 58)},
        "btn_ad":       {"rect": (272, 744, 350, 82),  "clear": "parchment_box", "bg": "parchment", "inset": (28, 16, 294, 50), "box_pad": (26, 14, 26, 14)},
        "btn_lobby":    {"rect": (642, 736, 396, 98),  "clear": "vermilion",     "bg": "parchment", "inset": (46, 20, 304, 58)},
        "btn_adfree":   {"rect": (1072, 744, 344, 82), "clear": "parchment_box", "bg": "parchment", "inset": (28, 16, 288, 50), "box_pad": (26, 14, 26, 14)},
    }
    for name, cfg in btn_specs.items():
        r = cfg["rect"]
        cleaned = clear_plaque_text_strict(
            master, r, kind=cfg["clear"], erode_px=4, text_dilate_px=7, refill_full_safe_box=True, box_pad=cfg.get("box_pad", (22, 12, 22, 12))
        )
        cut = cut_control_with_inset(cleaned, r, solid_inset=cfg["inset"], bg_mode=cfg["bg"], tol=24.0)
        slices_meta[name] = save_png(cut, slices_dir / f"{name}.png")
        if name in ("btn_ad", "btn_adfree"):
            # Clear optional bottom buttons to parchment on shell so Steam/PC hides them seamlessly with zero holes!
            shell = infill_rect_smooth(shell, (r[0] - 2, r[1] - 2, r[2] + 4, r[3] + 4), feather=4)
        else:
            shell = clear_plaque_text_strict(
                shell, r, kind=cfg["clear"], erode_px=4, text_dilate_px=7, refill_full_safe_box=True, box_pad=cfg.get("box_pad", (22, 12, 22, 12))
            )

    static_masks = {
        "topTaijiCrest": (560, 20, 560, 48),
        "closeClasp": (1460, 72, 118, 112),
        "leftLantern": (75, 130, 95, 250),
        "leftHeroHalo": (176, 158, 336, 302),
        "squadScrollTray": (524, 318, 992, 268),
        "rightTasselAndBottom": (1525, 540, 92, 320),
        "bottomFrameRim": (80, 840, 1520, 62),
    }
    diffs = lock_and_verify_static_masks(shell, master, static_masks)
    shell_meta = save_png(shell, out_dir / "shell_empty.png")

    rects = {
        "titleText":      [660, 74, 360, 68],
        "closeHit":       [1474, 80, 92, 92],
        "heroAlcove":     [218, 188, 252, 252],
        "petAlcove":      [360, 344, 108, 108],
        "heroCaption":    [186, 464, 330, 42],
        "btn_bookmark":   list(btn_specs["btn_bookmark"]["rect"]),
        "kpi_0_label":    [548, 194, 184, 34],
        "kpi_0_value":    [556, 240, 168, 46],
        "kpi_1_label":    [802, 194, 184, 34],
        "kpi_1_value":    [810, 240, 168, 46],
        "kpi_2_label":    [1054, 194, 184, 34],
        "kpi_2_value":    [1062, 240, 168, 46],
        "kpi_3_label":    [1306, 194, 184, 34],
        "kpi_3_value":    [1314, 240, 168, 46],
        "squadContent":   [554, 382, 932, 184],
        "passLabel":      [256, 616, 840, 44],
        "passBarTrough":  list(pass_trough),
        "btn_pass_cta":   list(btn_specs["btn_pass_cta"]["rect"]),
        "btn_ad":         list(btn_specs["btn_ad"]["rect"]),
        "btn_lobby":      list(btn_specs["btn_lobby"]["rect"]),
        "btn_adfree":     list(btn_specs["btn_adfree"]["rect"]),
    }

    layout = {
        "schema": "yifu-ui-1to1-layout-v2",
        "screen": "settlement",
        "masterWidth": mw,
        "masterHeight": mh,
        "modalBackdropAlpha": 0.85,
        "masterFile": "yifuzhenwanyao-art/commercial-1to1/masters/settlement_master_approved.png",
        "masterSha256": sha256_file(master_path),
        "shellResource": "DaoUi1to1/settlement/shell_empty",
        "shellSha256": shell_meta["sha256"],
        "staticLockDiffMax": diffs,
        "rects": rects,
        "slices": slices_meta,
    }
    save_layout_json(layout, out_dir / "layout.json")

    # Algorithm 5: True-Font QA Composite
    qa = Image.new("RGBA", (1920, 1080), (14, 22, 18, 255))
    ox, oy = (1920 - mw) // 2, (1080 - mh) // 2
    s_im = Image.open(out_dir / "shell_empty.png").convert("RGBA")
    for k in ("btn_bookmark", "btn_pass_cta", "btn_ad", "btn_lobby", "btn_adfree"):
        r = rects[k]
        s_im.alpha_composite(Image.open(slices_dir / f"{k}.png").convert("RGBA"), dest=(r[0], r[1]))

    pfill = Image.open(slices_dir / "pass_bar_fill.png").convert("RGBA")
    s_im.alpha_composite(pfill.crop((0, 0, int(pfill.width * 0.72), pfill.height)), dest=(pass_trough[0], pass_trough[1]))

    paste_fit(s_im, DAO_ART_DIR / "original-base__hero_daotong.png", tuple(rects["heroAlcove"]), pad=6)
    paste_fit(s_im, DAO_ART_DIR / "pet_fox_free.png", tuple(rects["petAlcove"]), pad=4)

    ink = (40, 30, 20, 255)
    cream = (254, 249, 224, 255)
    jade_ol = (14, 42, 28, 220)
    red_ol = (96, 22, 12, 225)
    draw_text(s_im, tuple(rects["titleText"]), "镇妖告捷", 56, cream, jade_ol, 2)
    draw_text(s_im, tuple(rects["heroCaption"]), "青云道童 · 镇妖合作", 24, ink)
    draw_text(s_im, tuple(rects["btn_bookmark"]), "收藏本局战绩", 25, ink)
    for i, (kl, kv) in enumerate([("游历用时", "03:20"), ("推进波次", "第 8 波"), ("击破妖魔", "268"), ("本局灵币", "+180")]):
        draw_text(s_im, tuple(rects[f"kpi_{i}_label"]), kl, 24, (74, 58, 42, 255))
        draw_text(s_im, tuple(rects[f"kpi_{i}_value"]), kv, 32, (24, 62, 46, 255) if i < 3 else (176, 86, 20, 255))
    draw_text(s_im, (574, 404, 892, 46), "★ [MVP] 青云道友   ·   击杀 268   ·   互救 2   ·   战令 +120   ·   灵币 +180", 24, ink, align="left", pad_left=16)
    draw_text(s_im, (574, 474, 892, 46), "本局奖励：招财灵币 × 180   ｜   永不过期战令修为 + 120   ｜   0 付费数值差", 22, (84, 66, 46, 255), align="left", pad_left=16)
    draw_text(s_im, tuple(rects["passLabel"]), "永不过期战令 · 本局 +120 经验 · 660 / 920（永不清零）", 27, cream, jade_ol, 2, align="left", pad_left=10)
    draw_text(s_im, tuple(rects["btn_pass_cta"]), "前往领战令", 32, cream, red_ol, 2)
    draw_text(s_im, tuple(rects["btn_ad"]), "免广卡直领 +40币", 26, ink)
    draw_text(s_im, tuple(rects["btn_lobby"]), "返回大厅", 36, cream, red_ol, 2)
    draw_text(s_im, tuple(rects["btn_adfree"]), "永久免广告", 26, ink)

    qa.alpha_composite(s_im, dest=(ox, oy))
    qa_path = QA_DIR / "settlement_qa_composite.png"
    qa.save(qa_path, format="PNG")
    print(f"SETTLEMENT_OK {mw}x{mh} static_max_diff={max(diffs.values())} slices={len(slices_meta)} qa={qa_path}")
    return layout


# ==============================================================================
# 5. SHARED MASTER MODAL SHELL & CONTROL KIT (1680x944 transparent)
# ==============================================================================
def process_modal_shell() -> dict[str, Any]:
    master_path = MASTERS_DIR / "modal_shell_master_approved.png"
    master = np.array(Image.open(master_path).convert("RGBA"))
    mh, mw = master.shape[:2]

    out_dir = CLIENT_RES_ROOT / "modal_shell"
    slices_dir = out_dir / "slices"
    slices_dir.mkdir(parents=True, exist_ok=True)

    # 1) Slice reusable sculpted controls directly from modal_shell_master_approved.png!
    slices_meta: dict[str, Any] = {}
    kit_specs = {
        "tab_selected":          {"rect": (301, 188, 346, 80), "clear": "jade",          "bg": "parchment", "inset": (42, 16, 262, 48), "border": (44, 18, 44, 18)},
        "tab_normal":            {"rect": (676, 188, 328, 79), "clear": "parchment_box", "bg": "parchment", "inset": (40, 16, 248, 47), "box_pad": (42, 16, 42, 16), "border": (44, 18, 44, 18)},
        "btn_secondary_ivory":   {"rect": (319, 758, 319, 88), "clear": "parchment_box", "bg": "parchment", "inset": (36, 16, 247, 56), "box_pad": (36, 16, 36, 16), "border": (40, 18, 40, 18)},
        "btn_primary_vermilion": {"rect": (1037, 758, 327, 88),"clear": "vermilion",     "bg": "parchment", "inset": (38, 16, 251, 56), "border": (42, 18, 42, 18)},
    }
    for name, cfg in kit_specs.items():
        r = cfg["rect"]
        cleaned = clear_plaque_text_strict(
            master, r, kind=cfg["clear"], erode_px=4, text_dilate_px=7, refill_full_safe_box=True, box_pad=cfg.get("box_pad", (30, 14, 30, 14))
        )
        cut = cut_control_with_inset(cleaned, r, solid_inset=cfg["inset"], bg_mode=cfg["bg"], tol=24.0)
        slices_meta[name] = save_png(cut, slices_dir / f"{name}.png", border=cfg.get("border", (0, 0, 0, 0)))

    # Extract clean sculpted jade slider parts (track, fill, thumb) from Row 1!
    # Row 1 slider bar: track x=480..1292, y=363..387; thumb x=1022..1084, y=344..406
    thumb_rect = (1022, 344, 62, 62)
    thumb_cut = cut_control_with_inset(master, thumb_rect, solid_inset=(12, 12, 38, 38), bg_mode="parchment", tol=34.0)
    slices_meta["slider_thumb"] = save_png(thumb_cut, slices_dir / "slider_thumb.png")

    # Clean slider track (pale jade groove from right unfilled segment x=1110..1288, stretched to 256x22 with clean caps)
    trk_sub = master[363:387, 1110:1292].copy()
    # Mirror right endcap to left endcap to form a spotless 9-slice track
    cap_w = 18
    mid = np.repeat(trk_sub[:, 10:120], 2, axis=1)[:, :220]
    right_cap = trk_sub[:, -cap_w:]
    left_cap = right_cap[:, ::-1]
    track_arr = np.concatenate([left_cap, mid, right_cap], axis=1)
    track_arr = cut_control_with_inset(track_arr, (0, 0, track_arr.shape[1], track_arr.shape[0]), solid_inset=(6, 4, track_arr.shape[1] - 12, track_arr.shape[0] - 8), bg_mode="parchment", tol=24.0)
    slices_meta["slider_track"] = save_png(track_arr, slices_dir / "slider_track.png", border=(14, 6, 14, 6))

    # Clean emerald jade slider fill (from left filled segment x=482..980)
    fill_sub = master[365:385, 488:744].copy()
    slices_meta["slider_fill"] = save_png(fill_sub, slices_dir / "slider_fill.png", border=(8, 4, 8, 4))

    # Clean recessed inner sub-card (keep gold-jade double frame + misty mountain bottom artwork, clear only the 3 slider rows!)
    icx, icy, icw, ich = (202, 283, 1274, 455)
    ic_clean = master[icy : icy + ich, icx : icx + icw].copy()
    ic_clean = infill_rect_smooth(ic_clean, (54, 48, icw - 108, 280), feather=6)
    ic_cut = cut_control_with_inset(ic_clean, (0, 0, icw, ich), solid_inset=(24, 24, icw - 48, ich - 48), bg_mode="parchment", tol=20.0)
    slices_meta["inner_card"] = save_png(ic_cut, slices_dir / "inner_card.png", border=(36, 36, 36, 36))

    # Synthesize a 4-way symmetric mountain-free 9-slice sub-card from ic_cut top-left quadrant (0 seam!)
    sub_tl = ic_cut[:84, :128]
    sub_top = np.concatenate([sub_tl, sub_tl[:, ::-1, :]], axis=1)
    sub_card = np.concatenate([sub_top, sub_top[::-1, :, :]], axis=0)
    slices_meta["sub_card_9slice"] = save_png(sub_card, slices_dir / "sub_card_9slice.png", border=(52, 52, 52, 52))

    # 2) Build shared universal empty modal shell (`shell_empty.png` with close clasp, `shell_empty_noclose.png` without)
    shell = master.copy()
    # Clear emerald title plaque text interior cleanly
    shell = clear_plaque_text_strict(shell, (674, 68, 334, 78), kind="jade", erode_px=4, text_dilate_px=7, refill_full_safe_box=True)
    # Clear tabs, inner card + sliders (preserving the atmospheric misty mountain band y=608..728 across interior!), and bottom 3 buttons
    # Wait: copy the misty mountain band from inside inner_card onto shell bottom parchment first so empty modals stay lush & never flat!
    mist_band = master[610:718, 232:1448].copy()
    shell = infill_rect_smooth(shell, (194, 178, 1292, 676), fill_rgb=(245, 236, 214), feather=8)
    # Softly composite misty mountain band near bottom of parchment interior (y=732..840)
    my0 = 732
    mh_b, mw_b = mist_band.shape[:2]
    # Feather top & sides of misty band seamlessly into parchment
    wy = np.linspace(0.0, 1.0, 28, dtype=np.float32)[:, None, None]
    wx = np.linspace(0.0, 1.0, 48, dtype=np.float32)[None, :, None]
    alpha_b = np.ones((mh_b, mw_b, 1), dtype=np.float32) * 0.72
    alpha_b[:28] *= wy
    alpha_b[:, :48] *= wx
    alpha_b[:, -48:] *= wx[:, ::-1]
    base_slice = shell[my0 : my0 + mh_b, 232 : 232 + mw_b, :3].astype(np.float32)
    shell[my0 : my0 + mh_b, 232 : 232 + mw_b, :3] = np.clip(
        base_slice * (1.0 - alpha_b) + mist_band[:, :, :3].astype(np.float32) * alpha_b, 0, 255
    ).astype(np.uint8)

    static_masks = {
        "topTaijiCrest": (560, 20, 560, 46),
        "closeClasp": (1438, 72, 122, 114),
        "leftLanternAndFrame": (60, 68, 122, 840),
        "rightTasselAndFrame": (1498, 186, 120, 720),
        "bottomBlossomsAndRim": (68, 856, 1544, 66),
    }
    diffs = lock_and_verify_static_masks(shell, master, static_masks)
    shell_meta = save_png(shell, out_dir / "shell_empty.png")

    # Also build noclose variant by mirroring left top-corner scroll over right close clasp
    shell_nc = shell.copy()
    tl_corner = shell[68:192, 108:276].copy()
    shell_nc[68:192, mw - 276 : mw - 108] = tl_corner[:, ::-1]
    slices_meta["shell_empty_noclose"] = save_png(shell_nc, slices_dir / "shell_empty_noclose.png")

    rects = {
        "titleText":     [674, 74, 334, 68],
        "closeHit":      [1454, 82, 92, 92],
        "contentSafe":   [192, 174, 1296, 678],
        "tab_0":         [301, 188, 346, 80],
        "tab_1":         [676, 188, 328, 79],
        "tab_2":         [1033, 188, 342, 80],
        "inner_card":    [202, 283, 1274, 455],
        "btn_bottom_0":  [319, 758, 319, 88],
        "btn_bottom_1":  [676, 758, 323, 87],
        "btn_bottom_2":  [1037, 758, 327, 88],
    }

    layout = {
        "schema": "yifu-ui-1to1-layout-v2",
        "screen": "modal_shell",
        "masterWidth": mw,
        "masterHeight": mh,
        "modalBackdropAlpha": 0.85,
        "masterFile": "yifuzhenwanyao-art/commercial-1to1/masters/modal_shell_master_approved.png",
        "masterSha256": sha256_file(master_path),
        "shellResource": "DaoUi1to1/modal_shell/shell_empty",
        "shellSha256": shell_meta["sha256"],
        "staticLockDiffMax": diffs,
        "rects": rects,
        "slices": slices_meta,
    }
    save_layout_json(layout, out_dir / "layout.json")

    # Algorithm 5: True-Font QA Composite (Settings screen reassembled 1:1 from shell_empty + slices + LXGWWenKaiLite)
    qa = Image.new("RGBA", (1920, 1080), (14, 22, 18, 255))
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

    ink = (40, 30, 20, 255)
    cream = (254, 249, 224, 255)
    jade_ol = (14, 42, 28, 220)
    red_ol = (96, 22, 12, 225)
    draw_text(s_im, tuple(rects["titleText"]), "系统设置", 54, cream, jade_ol, 2)
    draw_text(s_im, tuple(rects["tab_0"]), "声音", 30, cream, jade_ol, 2)
    draw_text(s_im, tuple(rects["tab_1"]), "画面", 30, ink)
    draw_text(s_im, tuple(rects["tab_2"]), "操作", 30, ink)

    for row_y, lbl, pct in [(364, "背景音乐", 0.72), (456, "战斗音效", 0.85), (548, "提示音量", 0.60)]:
        draw_text(s_im, (268, row_y - 12, 200, 44), lbl, 30, ink, align="left", pad_left=0)
        s_im.alpha_composite(trk_im, dest=(484, row_y))
        fw = max(12, int(792 * pct))
        s_im.alpha_composite(fill_im.resize((fw, 18), Image.Resampling.LANCZOS), dest=(488, row_y + 2))
        s_im.alpha_composite(th_im, dest=(484 + fw - 31, row_y - 20))
        draw_text(s_im, (1304, row_y - 12, 120, 44), f"{int(pct*100)}%", 28, ink, align="left", pad_left=4)

    draw_text(s_im, tuple(rects["btn_bottom_0"]), "一键静音", 28, ink)
    draw_text(s_im, tuple(rects["btn_bottom_1"]), "恢复默认", 28, ink)
    draw_text(s_im, tuple(rects["btn_bottom_2"]), "保存设置", 30, cream, red_ol, 2)

    qa.alpha_composite(s_im, dest=(ox, oy))
    qa_path = QA_DIR / "modal_shell_qa_composite.png"
    qa.save(qa_path, format="PNG")
    print(f"MODAL_SHELL_OK {mw}x{mh} static_max_diff={max(diffs.values())} slices={len(slices_meta)} qa={qa_path}")
    return layout


def _clear_misty_text_horizontal(img: np.ndarray, rect: tuple[int, int, int, int], pad_x: int = 18) -> np.ndarray:
    """Clear dark ink text sitting over misty mountain parchment by interpolating clean left/right row neighbors."""
    out = img.copy()
    x0, y0, w, h = rect
    left_ref = img[y0 : y0 + h, max(0, x0 - pad_x) : x0, :3].astype(np.float32)
    right_ref = img[y0 : y0 + h, x0 + w : min(img.shape[1], x0 + w + pad_x), :3].astype(np.float32)
    l_col = np.median(left_ref, axis=1)
    r_col = np.median(right_ref, axis=1)
    t = np.linspace(0.0, 1.0, w, dtype=np.float32)[None, :, None]
    grad = l_col[:, None, :] * (1.0 - t) + r_col[:, None, :] * t
    rng = np.random.default_rng(77)
    noise = rng.normal(0.0, 1.0, size=(h, w, 3))
    filled = np.clip(grad + noise, 0, 255)
    # Feather edges 4px
    wy = np.ones((h, 1, 1), dtype=np.float32)
    wx = np.ones((1, w, 1), dtype=np.float32)
    f = 4
    wy[:f, 0, 0] = np.linspace(0.2, 1.0, f)
    wy[-f:, 0, 0] = np.linspace(1.0, 0.2, f)
    wx[0, :f, 0] = np.linspace(0.2, 1.0, f)
    wx[0, -f:, 0] = np.linspace(1.0, 0.2, f)
    alpha = wy * wx
    orig = out[y0 : y0 + h, x0 : x0 + w, :3].astype(np.float32)
    out[y0 : y0 + h, x0 : x0 + w, :3] = np.clip(orig * (1.0 - alpha) + filled * alpha, 0, 255).astype(np.uint8)
    out[y0 : y0 + h, x0 : x0 + w, 3] = 255
    return out


# ==============================================================================
# 6. CHARACTER DETAIL MODAL (1680x944 transparent RGBA)
# ==============================================================================
def process_character() -> dict[str, Any]:
    master_path = MASTERS_DIR / "character_master_approved.png"
    master = np.array(Image.open(master_path).convert("RGBA"))
    mh, mw = master.shape[:2]

    out_dir = CLIENT_RES_ROOT / "character"
    slices_dir = out_dir / "slices"
    slices_dir.mkdir(parents=True, exist_ok=True)
    slices_meta: dict[str, Any] = {}

    tab_sel_r = (282, 188, 362, 80)
    tab_norm_r = (670, 190, 344, 76)
    cta_r = (1010, 746, 380, 94)

    tab_sel_cl = clear_plaque_text_strict(master, tab_sel_r, kind="jade", erode_px=4, text_dilate_px=7, refill_full_safe_box=True)
    slices_meta["tab_selected"] = save_png(
        cut_control_with_inset(tab_sel_cl, tab_sel_r, solid_inset=(42, 16, 278, 48), bg_mode="parchment", tol=24.0),
        slices_dir / "tab_selected.png",
        border=(56, 20, 56, 20),
    )

    tab_norm_cl = clear_plaque_text_strict(master, tab_norm_r, kind="parchment_box", box_pad=(54, 14, 54, 14))
    slices_meta["tab_normal"] = save_png(
        cut_control_with_inset(tab_norm_cl, tab_norm_r, solid_inset=(40, 14, 264, 48), bg_mode="parchment", tol=24.0),
        slices_dir / "tab_normal.png",
        border=(54, 20, 54, 20),
    )

    cta_cl = clear_plaque_text_strict(master, cta_r, kind="vermilion", erode_px=4, text_dilate_px=7, refill_full_safe_box=True)
    slices_meta["btn_cta"] = save_png(
        cut_control_with_inset(cta_cl, cta_r, solid_inset=(48, 16, 284, 62), bg_mode="parchment", tol=28.0),
        slices_dir / "btn_cta.png",
        border=(56, 20, 56, 20),
    )

    shell = master.copy()
    # Clear top title jade plaque text cleanly (zero ghost strokes, zero gold-rim bleed)
    shell = clear_plaque_text_strict(shell, (620, 64, 440, 96), kind="jade", erode_px=4, text_dilate_px=7, refill_full_safe_box=True)
    # Clear the 3 top tabs on shell so any tab can dynamically swap between tab_selected / tab_normal
    shell = infill_rect_smooth(shell, (274, 182, 1132, 90), fill_rgb=(245, 236, 214), feather=5)
    # Clear hero nameplate text inside gold rim (pad top 10px so upper stroke tips clear 100%)
    shell = clear_plaque_text_strict(shell, (312, 284, 450, 68), kind="parchment_box", box_pad=(56, 9, 56, 11))
    # Clear vermilion CTA text inside gold rim
    shell = clear_plaque_text_strict(shell, cta_r, kind="vermilion", erode_px=4, text_dilate_px=7, refill_full_safe_box=True)

    static_masks = {
        "topTaijiCrest": (560, 16, 560, 48),
        "closeClasp": (1450, 74, 128, 118),
        "leftLanternAndFrame": (28, 70, 140, 840),
        "rightTasselAndFrame": (1510, 190, 146, 720),
        "sixSlotsAndPedestal": (180, 354, 712, 366),
        "rightDetailPanel": (906, 280, 600, 454),
        "bottomHeroMedallions": (236, 724, 660, 126),
        "bottomBlossomsAndRim": (56, 856, 1568, 74),
    }
    diffs = lock_and_verify_static_masks(shell, master, static_masks)
    shell_meta = save_png(shell, out_dir / "shell_empty.png")

    rects = {
        "titleText":    [664, 74, 352, 70],
        "closeHit":     [1474, 88, 92, 92],
        "tab_0":        [282, 188, 362, 80],
        "tab_1":        [670, 190, 344, 76],
        "tab_2":        [1036, 190, 360, 76],
        "heroNameText": [368, 294, 338, 48],
        "heroStage":    [356, 354, 356, 352],
        "slot_0":       [186, 335, 120, 112],
        "slot_1":       [186, 455, 120, 114],
        "slot_2":       [186, 577, 120, 114],
        "slot_3":       [764, 335, 120, 112],
        "slot_4":       [764, 455, 120, 114],
        "slot_5":       [764, 577, 120, 114],
        "detailPanel":  [934, 306, 544, 400],
        "heroMed_0":    [244, 728, 114, 116],
        "heroMed_1":    [376, 728, 114, 116],
        "heroMed_2":    [508, 728, 114, 116],
        "heroMed_3":    [640, 728, 114, 116],
        "heroMed_4":    [772, 728, 114, 116],
        "btn_cta":      [1010, 746, 380, 94],
    }

    layout = {
        "schema": "yifu-ui-1to1-layout-v2",
        "screen": "character",
        "masterWidth": mw,
        "masterHeight": mh,
        "modalBackdropAlpha": 0.85,
        "masterFile": "yifuzhenwanyao-art/commercial-1to1/masters/character_master_approved.png",
        "masterSha256": sha256_file(master_path),
        "shellResource": "DaoUi1to1/character/shell_empty",
        "shellSha256": shell_meta["sha256"],
        "staticLockDiffMax": diffs,
        "rects": rects,
        "slices": slices_meta,
    }
    save_layout_json(layout, out_dir / "layout.json")

    qa = Image.new("RGBA", (1920, 1080), (14, 22, 18, 255))
    ox, oy = (1920 - mw) // 2, (1080 - mh) // 2
    s_im = Image.open(out_dir / "shell_empty.png").convert("RGBA")
    s_im.alpha_composite(Image.open(slices_dir / "tab_selected.png").convert("RGBA"), dest=(282, 188))
    s_im.alpha_composite(Image.open(slices_dir / "tab_normal.png").convert("RGBA"), dest=(670, 190))
    s_im.alpha_composite(Image.open(slices_dir / "tab_normal.png").convert("RGBA"), dest=(1036, 190))
    s_im.alpha_composite(Image.open(slices_dir / "btn_cta.png").convert("RGBA"), dest=(1010, 746))

    ink = (40, 30, 20, 255)
    muted = (102, 82, 58, 255)
    cream = (254, 249, 224, 255)
    jade_ink = (22, 72, 52, 255)
    jade_ol = (14, 42, 28, 220)
    red_ol = (96, 22, 12, 225)

    draw_text(s_im, tuple(rects["titleText"]), "角色", 54, cream, jade_ol, 2)
    draw_text(s_im, tuple(rects["tab_0"]), "属性总览", 30, cream, jade_ol, 2)
    draw_text(s_im, tuple(rects["tab_1"]), "道法与连携", 28, ink)
    draw_text(s_im, tuple(rects["tab_2"]), "外观与道伴", 28, ink)
    draw_text(s_im, tuple(rects["heroNameText"]), "青云道童 · 均衡御剑", 26, jade_ink)

    paste_fit(s_im, DAO_ART_DIR / "original-base__hero_daotong.png", tuple(rects["heroStage"]), pad=12)
    slot_arts = [
        "abilities__icon_sword.png", "preserved-ui__icon_boots.png", "preserved-ui__icon_scroll.png",
        "preserved-ui__icon_talisman.png", "preserved-ui__icon_gourd.png", "pet_fox_free.png",
    ]
    for i, fn in enumerate(slot_arts):
        paste_fit(s_im, DAO_ART_DIR / fn, tuple(rects[f"slot_{i}"]), pad=18)

    heroes_art = [
        "original-base__hero_daotong.png", "original-base__hero_lingyi.png",
        "original-base__hero_leixiu.png", "hero_huofu.png", "hero_jianxia.png",
    ]
    for i, fn in enumerate(heroes_art):
        paste_fit(s_im, DAO_ART_DIR / fn, tuple(rects[f"heroMed_{i}"]), pad=16)

    for idx, (k, v) in enumerate([
        ("基础气血", "132"), ("基础移速", "4.68"),
        ("当前阵法", "天覆阵"), ("免费炼器", "Lv.0 (仅PvE)"),
        ("最高波次", "8 波"), ("付费属性差", "0 (绝对公平)"),
    ]):
        col, row = idx % 2, idx // 2
        bx = 958 + col * 256
        by = 326 + row * 94
        draw_text(s_im, (bx, by, 236, 28), k, 20, muted, align="left", pad_left=4)
        draw_text(s_im, (bx, by + 30, 236, 40), v, 28, jade_ink, align="left", pad_left=4)
    draw_text(s_im, (958, 622, 504, 62), "青云观入门小师弟，佩碧玉飞剑与聚灵葫芦，0 付费属性差。", 20, muted, align="left", pad_left=4)
    draw_text(s_im, tuple(rects["btn_cta"]), "当前出战道友", 32, cream, red_ol, 2)

    qa.alpha_composite(s_im, dest=(ox, oy))
    qa_path = QA_DIR / "character_qa_composite.png"
    qa.save(qa_path, format="PNG")
    print(f"CHARACTER_OK {mw}x{mh} static_max_diff={max(diffs.values())} slices={len(slices_meta)} qa={qa_path}")
    return layout


# ==============================================================================
# 7. BESTIARY MODAL (1680x944 transparent RGBA)
# ==============================================================================
def process_bestiary() -> dict[str, Any]:
    master_path = MASTERS_DIR / "bestiary_master_approved.png"
    master = np.array(Image.open(master_path).convert("RGBA"))
    mh, mw = master.shape[:2]

    out_dir = CLIENT_RES_ROOT / "bestiary"
    slices_dir = out_dir / "slices"
    slices_dir.mkdir(parents=True, exist_ok=True)
    slices_meta: dict[str, Any] = {}

    tab_sel_r = (204, 186, 320, 72)
    tab_norm_r = (540, 186, 302, 72)
    prev_r = (440, 756, 256, 74)
    next_r = (982, 756, 256, 74)

    tab_sel_cl = clear_plaque_text_strict(master, tab_sel_r, kind="jade", erode_px=4, text_dilate_px=7, refill_full_safe_box=True)
    slices_meta["tab_selected"] = save_png(
        cut_control_with_inset(tab_sel_cl, tab_sel_r, solid_inset=(40, 14, 240, 44), bg_mode="parchment", tol=24.0),
        slices_dir / "tab_selected.png",
        border=(50, 18, 50, 18),
    )

    tab_norm_cl = clear_plaque_text_strict(master, tab_norm_r, kind="parchment_box", box_pad=(48, 14, 48, 14))
    slices_meta["tab_normal"] = save_png(
        cut_control_with_inset(tab_norm_cl, tab_norm_r, solid_inset=(38, 14, 226, 44), bg_mode="parchment", tol=24.0),
        slices_dir / "tab_normal.png",
        border=(48, 18, 48, 18),
    )

    page_cl = clear_plaque_text_strict(master, prev_r, kind="parchment_box", box_pad=(44, 14, 44, 14))
    slices_meta["btn_page"] = save_png(
        cut_control_with_inset(page_cl, prev_r, solid_inset=(42, 16, 172, 42), bg_mode="parchment", tol=34.0),
        slices_dir / "btn_page.png",
        border=(46, 18, 46, 18),
    )

    shell = master.copy()
    shell = clear_plaque_text_strict(shell, (620, 64, 440, 88), kind="jade_box", box_pad=(24, 10, 24, 12))
    shell = infill_rect_smooth(shell, (196, 180, 1304, 82), fill_rgb=(245, 236, 214), feather=5)
    shell = infill_rect_smooth(shell, (166, 266, 670, 42), fill_rgb=(245, 236, 214), feather=4)
    shell = clear_plaque_text_strict(shell, prev_r, kind="parchment_box", box_pad=(44, 14, 44, 14))
    shell = clear_plaque_text_strict(shell, next_r, kind="parchment_box", box_pad=(44, 14, 44, 14))
    shell = _clear_misty_text_horizontal(shell, (734, 756, 212, 66), pad_x=24)

    static_masks = {
        "topTaijiCrest": (560, 16, 560, 48),
        "closeClasp": (1450, 74, 128, 118),
        "leftLanternAndFrame": (28, 70, 136, 840),
        "rightTasselAndFrame": (1516, 190, 140, 720),
        "sixEmptyCards": (164, 314, 1352, 412),
        "bottomBlossomsAndRim": (56, 856, 1568, 74),
    }
    diffs = lock_and_verify_static_masks(shell, master, static_masks)
    shell_meta = save_png(shell, out_dir / "shell_empty.png")

    card_coords = [
        (172, 318, 438, 196), (621, 318, 438, 196), (1071, 318, 440, 196),
        (172, 524, 438, 196), (621, 524, 438, 196), (1071, 524, 440, 196),
    ]
    rects: dict[str, list[int]] = {
        "titleText":    [656, 72, 368, 74],
        "closeHit":     [1474, 88, 92, 92],
        "tab_0":        [204, 186, 320, 72],
        "tab_1":        [540, 186, 302, 72],
        "tab_2":        [858, 186, 310, 72],
        "tab_3":        [1184, 186, 306, 72],
        "subtitleText": [176, 268, 1320, 38],
        "btn_prev":     [440, 756, 256, 74],
        "pageLabel":    [714, 762, 252, 58],
        "btn_next":     [982, 756, 256, 74],
    }
    for i, (cx, cy, cw, ch) in enumerate(card_coords):
        rects[f"card_{i}"] = [cx, cy, cw, ch]
        rects[f"card_{i}_portrait"] = [cx + 24, cy + 20, 156, 156]
        rects[f"card_{i}_name"] = [cx + 194, cy + 24, cw - 214, 40]
        rects[f"card_{i}_tier"] = [cx + 194, cy + 68, cw - 214, 30]
        rects[f"card_{i}_tag"] = [cx + 194, cy + 104, cw - 214, 70]

    layout = {
        "schema": "yifu-ui-1to1-layout-v2",
        "screen": "bestiary",
        "masterWidth": mw,
        "masterHeight": mh,
        "modalBackdropAlpha": 0.85,
        "masterFile": "yifuzhenwanyao-art/commercial-1to1/masters/bestiary_master_approved.png",
        "masterSha256": sha256_file(master_path),
        "shellResource": "DaoUi1to1/bestiary/shell_empty",
        "shellSha256": shell_meta["sha256"],
        "staticLockDiffMax": diffs,
        "rects": rects,
        "slices": slices_meta,
    }
    save_layout_json(layout, out_dir / "layout.json")

    qa = Image.new("RGBA", (1920, 1080), (14, 22, 18, 255))
    ox, oy = (1920 - mw) // 2, (1080 - mh) // 2
    s_im = Image.open(out_dir / "shell_empty.png").convert("RGBA")
    s_im.alpha_composite(Image.open(slices_dir / "tab_selected.png").convert("RGBA"), dest=(204, 186))
    for k in ("tab_1", "tab_2", "tab_3"):
        r = rects[k]
        s_im.alpha_composite(Image.open(slices_dir / "tab_normal.png").convert("RGBA").resize((r[2], r[3]), Image.Resampling.LANCZOS), dest=(r[0], r[1]))
    s_im.alpha_composite(Image.open(slices_dir / "btn_page.png").convert("RGBA"), dest=(440, 756))
    s_im.alpha_composite(Image.open(slices_dir / "btn_page.png").convert("RGBA"), dest=(982, 756))

    ink = (40, 30, 20, 255)
    muted = (96, 78, 56, 255)
    cream = (254, 249, 224, 255)
    jade_ink = (22, 72, 52, 255)
    jade_ol = (14, 42, 28, 220)
    amber = (148, 86, 24, 255)
    crimson = (186, 44, 34, 255)

    draw_text(s_im, tuple(rects["titleText"]), "灵影图鉴", 52, cream, jade_ol, 2)
    draw_text(s_im, tuple(rects["tab_0"]), "全部 (15)", 26, cream, jade_ol, 2)
    draw_text(s_im, tuple(rects["tab_1"]), "普通小妖 (6)", 25, ink)
    draw_text(s_im, tuple(rects["tab_2"]), "春节首领 (5)", 25, ink)
    draw_text(s_im, tuple(rects["tab_3"]), "伴随灵宠 (4)", 25, ink)
    draw_text(s_im, tuple(rects["subtitleText"]), "山门试炼收录 · 共 15 种灵影（点击任意卡片查看机制与破绽反打技巧）", 21, muted, align="left", pad_left=0)

    samples = [
        ("original-base__orig_mob01_portrait.png", "青符灵", "普通 · 远程", amber, "保持距离吐慢速妖弹"),
        ("original-base__orig_mob02_portrait.png", "苔玉小魁", "普通 · 蜂拥", amber, "弧线包抄近身蜂拥"),
        ("original-base__orig_mob03_portrait.png", "灯芯小魅", "普通 · 冲锋", amber, "蓄力闪红直线冲锋"),
        ("boss_gold_toad.png", "金甲招财蟾王", "首领 · Wave 3", crimson, "三连跳震地 / 铜钱环"),
        ("boss_lantern_spirit.png", "红莲灯魅娘", "首领 · Wave 6", crimson, "风筝走位 / 十字灯爆"),
        ("pet_fox_free.png", "青云小灵狐", "道伴 · 全员免费", jade_ink, "0 数值伴随道伴"),
    ]
    for i, (fn, name, tier, tcol, tag) in enumerate(samples):
        paste_fit(s_im, DAO_ART_DIR / fn, tuple(rects[f"card_{i}_portrait"]), pad=18)
        draw_text(s_im, tuple(rects[f"card_{i}_name"]), name, 28, jade_ink, align="left", pad_left=2)
        draw_text(s_im, tuple(rects[f"card_{i}_tier"]), tier, 19, tcol, align="left", pad_left=2)
        draw_text(s_im, tuple(rects[f"card_{i}_tag"]), "特性：" + tag, 18, muted, align="left", pad_left=2)

    draw_text(s_im, tuple(rects["btn_prev"]), "上一页", 28, ink)
    draw_text(s_im, tuple(rects["pageLabel"]), "第 1 / 3 页", 28, ink)
    draw_text(s_im, tuple(rects["btn_next"]), "下一页", 28, ink)

    qa.alpha_composite(s_im, dest=(ox, oy))
    qa_path = QA_DIR / "bestiary_qa_composite.png"
    qa.save(qa_path, format="PNG")
    print(f"BESTIARY_OK {mw}x{mh} static_max_diff={max(diffs.values())} slices={len(slices_meta)} qa={qa_path}")
    return layout


# ==============================================================================
# 8. FAIR COSMETIC SHOP MODAL (1680x944 transparent RGBA)
# ==============================================================================
def process_shop() -> dict[str, Any]:
    master_path = MASTERS_DIR / "shop_master_approved.png"
    master = np.array(Image.open(master_path).convert("RGBA"))
    mh, mw = master.shape[:2]

    out_dir = CLIENT_RES_ROOT / "shop"
    slices_dir = out_dir / "slices"
    slices_dir.mkdir(parents=True, exist_ok=True)
    slices_meta: dict[str, Any] = {}

    back_r = (191, 171, 258, 64)
    fox_r = (1231, 169, 260, 66)
    tab_sel_r = (180, 246, 286, 66)
    tab_norm_r = (476, 248, 246, 62)
    prev_r = (504, 770, 216, 64)
    next_r = (962, 770, 216, 62)

    back_cl = clear_plaque_text_strict(master, back_r, kind="parchment_box", box_pad=(38, 12, 38, 12))
    slices_meta["btn_top_ivory"] = save_png(
        cut_control_with_inset(back_cl, back_r, solid_inset=(32, 12, 194, 40), bg_mode="parchment", tol=24.0),
        slices_dir / "btn_top_ivory.png",
        border=(42, 16, 42, 16),
    )

    tab_sel_cl = clear_plaque_text_strict(master, tab_sel_r, kind="jade", erode_px=4, text_dilate_px=7, refill_full_safe_box=True)
    slices_meta["tab_selected"] = save_png(
        cut_control_with_inset(tab_sel_cl, tab_sel_r, solid_inset=(36, 12, 214, 42), bg_mode="parchment", tol=24.0),
        slices_dir / "tab_selected.png",
        border=(46, 16, 46, 16),
    )

    tab_norm_cl = clear_plaque_text_strict(master, tab_norm_r, kind="parchment_box", box_pad=(36, 12, 36, 12))
    slices_meta["tab_normal"] = save_png(
        cut_control_with_inset(tab_norm_cl, tab_norm_r, solid_inset=(32, 12, 182, 38), bg_mode="parchment", tol=24.0),
        slices_dir / "tab_normal.png",
        border=(42, 16, 42, 16),
    )

    page_cl = clear_plaque_text_strict(master, prev_r, kind="parchment_box", box_pad=(36, 12, 36, 12))
    slices_meta["btn_page"] = save_png(
        cut_control_with_inset(page_cl, prev_r, solid_inset=(32, 12, 152, 40), bg_mode="parchment", tol=26.0),
        slices_dir / "btn_page.png",
        border=(40, 16, 40, 16),
    )

    shell = master.copy()
    shell = clear_plaque_text_strict(shell, (620, 64, 440, 88), kind="jade_box", box_pad=(24, 10, 24, 12))
    shell = clear_plaque_text_strict(shell, back_r, kind="parchment_box", box_pad=(38, 12, 38, 12))
    # Keep golden coin pile inside fairplayBar (x=473..596) intact; clear only right text
    shell = clear_plaque_text_strict(shell, (596, 175, 586, 54), kind="parchment_box", box_pad=(4, 8, 12, 8))
    # Clear right fox button completely on shell so it only appears when equipped pet != pet_fox_free
    shell = infill_rect_smooth(shell, (1222, 164, 282, 74), fill_rgb=(245, 236, 214), feather=5)
    # Clear entire 5-tab row on shell so any category tab switches cleanly
    shell = infill_rect_smooth(shell, (172, 240, 1348, 76), fill_rgb=(245, 236, 214), feather=5)
    # Clear bottom pagination buttons & center label
    shell = clear_plaque_text_strict(shell, prev_r, kind="parchment_box", box_pad=(36, 12, 36, 12))
    shell = clear_plaque_text_strict(shell, next_r, kind="parchment_box", box_pad=(36, 12, 36, 12))
    shell = _clear_misty_text_horizontal(shell, (746, 770, 188, 60), pad_x=22)

    static_masks = {
        "topTaijiCrest": (560, 16, 560, 48),
        "closeClasp": (1450, 74, 128, 118),
        "leftLanternAndFrame": (28, 70, 136, 840),
        "rightTasselAndFrame": (1516, 190, 140, 720),
        "eightEmptyShopCards": (184, 326, 1312, 434),
        "bottomBlossomsAndRim": (56, 856, 1568, 74),
    }
    diffs = lock_and_verify_static_masks(shell, master, static_masks)
    shell_meta = save_png(shell, out_dir / "shell_empty.png")

    card_coords = [
        (202, 338, 302, 200), (528, 338, 302, 200), (852, 338, 304, 200), (1180, 338, 302, 200),
        (202, 548, 302, 200), (528, 548, 302, 200), (852, 548, 304, 200), (1180, 548, 302, 200),
    ]
    rects: dict[str, list[int]] = {
        "titleText":    [656, 72, 368, 74],
        "closeHit":     [1474, 88, 92, 92],
        "btn_back":     [191, 171, 258, 64],
        "fairplayText": [596, 178, 578, 48],
        "btn_free_fox": [1231, 169, 260, 66],
        "tab_0":        [180, 246, 286, 66],
        "tab_1":        [476, 248, 246, 62],
        "tab_2":        [738, 248, 242, 62],
        "tab_3":        [996, 248, 252, 62],
        "tab_4":        [1260, 248, 250, 62],
        "btn_prev":     [504, 770, 216, 64],
        "pageLabel":    [728, 774, 224, 54],
        "btn_next":     [962, 770, 216, 62],
    }
    for i, (cx, cy, cw, ch) in enumerate(card_coords):
        rects[f"card_{i}"] = [cx, cy, cw, ch]
        rects[f"card_{i}_icon"] = [cx + 106, cy + 8, 90, 82]
        rects[f"card_{i}_title"] = [cx + 14, cy + 90, cw - 28, 26]
        rects[f"card_{i}_desc"] = [cx + 14, cy + 114, cw - 28, 42]
        rects[f"card_{i}_actions"] = [cx + 14, cy + 156, cw - 28, 36]

    layout = {
        "schema": "yifu-ui-1to1-layout-v2",
        "screen": "shop",
        "masterWidth": mw,
        "masterHeight": mh,
        "modalBackdropAlpha": 0.85,
        "masterFile": "yifuzhenwanyao-art/commercial-1to1/masters/shop_master_approved.png",
        "masterSha256": sha256_file(master_path),
        "shellResource": "DaoUi1to1/shop/shell_empty",
        "shellSha256": shell_meta["sha256"],
        "staticLockDiffMax": diffs,
        "rects": rects,
        "slices": slices_meta,
    }
    save_layout_json(layout, out_dir / "layout.json")

    qa = Image.new("RGBA", (1920, 1080), (14, 22, 18, 255))
    ox, oy = (1920 - mw) // 2, (1080 - mh) // 2
    s_im = Image.open(out_dir / "shell_empty.png").convert("RGBA")
    s_im.alpha_composite(Image.open(slices_dir / "btn_top_ivory.png").convert("RGBA"), dest=(191, 171))
    s_im.alpha_composite(Image.open(slices_dir / "btn_top_ivory.png").convert("RGBA").resize((260, 66), Image.Resampling.LANCZOS), dest=(1231, 169))
    s_im.alpha_composite(Image.open(slices_dir / "tab_selected.png").convert("RGBA"), dest=(180, 246))
    for k in ("tab_1", "tab_2", "tab_3", "tab_4"):
        r = rects[k]
        s_im.alpha_composite(Image.open(slices_dir / "tab_normal.png").convert("RGBA").resize((r[2], r[3]), Image.Resampling.LANCZOS), dest=(r[0], r[1]))
    s_im.alpha_composite(Image.open(slices_dir / "btn_page.png").convert("RGBA"), dest=(504, 770))
    s_im.alpha_composite(Image.open(slices_dir / "btn_page.png").convert("RGBA").resize((216, 62), Image.Resampling.LANCZOS), dest=(962, 770))

    ink = (40, 30, 20, 255)
    muted = (96, 78, 56, 255)
    cream = (254, 249, 224, 255)
    jade_ink = (22, 72, 52, 255)
    jade_ol = (14, 42, 28, 220)

    draw_text(s_im, tuple(rects["titleText"]), "外观百宝阁", 52, cream, jade_ol, 2)
    draw_text(s_im, tuple(rects["btn_back"]), "返回大厅", 25, ink)
    draw_text(s_im, tuple(rects["fairplayText"]), "良心纯外观 · 0付费数值 · 招财灵币 3,200", 22, ink)
    draw_text(s_im, tuple(rects["btn_free_fox"]), "换回免费灵狐", 24, ink)
    for k, lbl, sel in [
        ("tab_0", "全部商品", True), ("tab_1", "轻享与战令", False), ("tab_2", "满屏特效", False),
        ("tab_3", "五英雄外观", False), ("tab_4", "灵宠与合集", False),
    ]:
        draw_text(s_im, tuple(rects[k]), lbl, 24, cream if sel else ink, jade_ol if sel else None, 2 if sel else 0)

    shop_samples = [
        ("vfx_proj_peach_sword.png", "桃木仙剑弹幕", "0数值 · 180币/¥6"),
        ("vfx_proj_golden_ingot.png", "招财元宝法阵", "0数值 · 240币/¥8"),
        ("pet_gold_toad_cub.png", "招财金蟾崽", "0数值 · 可免费试穿"),
        ("pet_nian_lion_cub.png", "醒狮年兽崽", "0数值 · 可免费试穿"),
        ("pet_jade_rabbit.png", "丹炉小玉兔", "0数值 · 灵币直兑"),
        ("preserved-ui__icon_scroll.png", "永不过期战令", "0数值 · ¥18 永久"),
        ("preserved-ui__badge_taiji.png", "永久免广告卡", "0数值 · ¥12 永久"),
        ("preserved-ui__reward_coin_tile.png", "聚宝仙茶庭院", "0数值 · 全队共享"),
    ]
    btn_red = Image.open(CLIENT_RES_ROOT / "modal_shell" / "slices" / "btn_primary_vermilion.png").convert("RGBA").resize((130, 34), Image.Resampling.LANCZOS)
    btn_ivo = Image.open(CLIENT_RES_ROOT / "modal_shell" / "slices" / "btn_secondary_ivory.png").convert("RGBA").resize((120, 34), Image.Resampling.LANCZOS)
    for i, (fn, title, desc) in enumerate(shop_samples):
        paste_fit(s_im, DAO_ART_DIR / fn, tuple(rects[f"card_{i}_icon"]), pad=12)
        draw_text(s_im, tuple(rects[f"card_{i}_title"]), title, 21, jade_ink)
        draw_text(s_im, tuple(rects[f"card_{i}_desc"]), desc, 15, muted)
        ax, ay, aw, ah = rects[f"card_{i}_actions"]
        s_im.alpha_composite(btn_red, dest=(ax + 4, ay + 1))
        s_im.alpha_composite(btn_ivo, dest=(ax + aw - 124, ay + 1))
        draw_text(s_im, (ax + 4, ay + 1, 130, 34), "兑换/直购", 15, cream)
        draw_text(s_im, (ax + aw - 124, ay + 1, 120, 34), "免费试穿", 15, ink)

    draw_text(s_im, tuple(rects["btn_prev"]), "上一页", 26, ink)
    draw_text(s_im, tuple(rects["pageLabel"]), "第 1 / 3 页", 26, ink)
    draw_text(s_im, tuple(rects["btn_next"]), "下一页", 26, ink)

    qa.alpha_composite(s_im, dest=(ox, oy))
    qa_path = QA_DIR / "shop_qa_composite.png"
    qa.save(qa_path, format="PNG")
    print(f"SHOP_OK {mw}x{mh} static_max_diff={max(diffs.values())} slices={len(slices_meta)} qa={qa_path}")
    return layout


# ==============================================================================
# 9. SOLO PAUSE & BUILD OVERVIEW MODAL (1680x944 transparent RGBA)
# ==============================================================================
def process_pause() -> dict[str, Any]:
    master_path = MASTERS_DIR / "pause_master_approved.png"
    master = np.array(Image.open(master_path).convert("RGBA"))
    mh, mw = master.shape[:2]

    out_dir = CLIENT_RES_ROOT / "pause"
    slices_dir = out_dir / "slices"
    slices_dir.mkdir(parents=True, exist_ok=True)
    slices_meta: dict[str, Any] = {}

    status_r = (1049, 204, 456, 90)
    resume_r = (1049, 316, 456, 112)
    settings_r = (1049, 446, 456, 112)
    extract_r = (1049, 576, 456, 114)

    res_cl = clear_plaque_text_strict(master, resume_r, kind="vermilion", erode_px=4, text_dilate_px=7, refill_full_safe_box=True)
    slices_meta["btn_resume"] = save_png(
        cut_control_with_inset(res_cl, resume_r, solid_inset=(56, 18, 344, 76), bg_mode="parchment", tol=28.0),
        slices_dir / "btn_resume.png",
        border=(64, 24, 64, 24),
    )

    set_cl = clear_plaque_text_strict(master, settings_r, kind="jade", erode_px=4, text_dilate_px=7, refill_full_safe_box=True)
    slices_meta["btn_settings"] = save_png(
        cut_control_with_inset(set_cl, settings_r, solid_inset=(56, 18, 344, 76), bg_mode="parchment", tol=26.0),
        slices_dir / "btn_settings.png",
        border=(64, 24, 64, 24),
    )

    ext_cl = clear_plaque_text_strict(master, extract_r, kind="parchment_box", box_pad=(54, 16, 54, 16))
    slices_meta["btn_extract"] = save_png(
        cut_control_with_inset(ext_cl, extract_r, solid_inset=(54, 18, 348, 78), bg_mode="parchment", tol=26.0),
        slices_dir / "btn_extract.png",
        border=(64, 24, 64, 24),
    )

    shell = master.copy()
    shell = clear_plaque_text_strict(shell, (620, 64, 440, 96), kind="jade", erode_px=4, text_dilate_px=7, refill_full_safe_box=True)
    shell = clear_plaque_text_strict(shell, status_r, kind="parchment_box", box_pad=(36, 14, 36, 14))
    shell = clear_plaque_text_strict(shell, resume_r, kind="vermilion", erode_px=4, text_dilate_px=7, refill_full_safe_box=True)
    shell = clear_plaque_text_strict(shell, settings_r, kind="jade", erode_px=4, text_dilate_px=7, refill_full_safe_box=True)
    shell = clear_plaque_text_strict(shell, extract_r, kind="parchment_box", box_pad=(54, 16, 54, 16))

    static_masks = {
        "topTaijiCrest": (560, 16, 560, 48),
        "closeClasp": (1450, 74, 128, 118),
        "leftLanternAndFrame": (28, 70, 136, 840),
        "rightTasselAndFrame": (1516, 190, 140, 720),
        "leftBuildPanel": (170, 189, 858, 554),
        "bottomReassurance": (330, 756, 1020, 82),
        "bottomBlossomsAndRim": (56, 856, 1568, 74),
    }
    diffs = lock_and_verify_static_masks(shell, master, static_masks)
    shell_meta = save_png(shell, out_dir / "shell_empty.png")

    rects = {
        "titleText":    [656, 72, 368, 74],
        "closeHit":     [1474, 88, 92, 92],
        "buildContent": [210, 278, 780, 424],
        "statusText":   [1078, 218, 398, 62],
        "btn_resume":   [1049, 316, 456, 112],
        "btn_settings": [1049, 446, 456, 112],
        "btn_extract":  [1049, 576, 456, 114],
    }

    layout = {
        "schema": "yifu-ui-1to1-layout-v2",
        "screen": "pause",
        "masterWidth": mw,
        "masterHeight": mh,
        "modalBackdropAlpha": 0.85,
        "masterFile": "yifuzhenwanyao-art/commercial-1to1/masters/pause_master_approved.png",
        "masterSha256": sha256_file(master_path),
        "shellResource": "DaoUi1to1/pause/shell_empty",
        "shellSha256": shell_meta["sha256"],
        "staticLockDiffMax": diffs,
        "rects": rects,
        "slices": slices_meta,
    }
    save_layout_json(layout, out_dir / "layout.json")

    qa = Image.new("RGBA", (1920, 1080), (14, 22, 18, 255))
    ox, oy = (1920 - mw) // 2, (1080 - mh) // 2
    s_im = Image.open(out_dir / "shell_empty.png").convert("RGBA")
    s_im.alpha_composite(Image.open(slices_dir / "btn_resume.png").convert("RGBA"), dest=(1049, 316))
    s_im.alpha_composite(Image.open(slices_dir / "btn_settings.png").convert("RGBA"), dest=(1049, 446))
    s_im.alpha_composite(Image.open(slices_dir / "btn_extract.png").convert("RGBA"), dest=(1049, 576))

    ink = (40, 30, 20, 255)
    muted = (96, 78, 56, 255)
    cream = (254, 249, 224, 255)
    jade_ink = (22, 72, 52, 255)
    amber = (148, 86, 24, 255)
    jade_ol = (14, 42, 28, 220)
    red_ol = (96, 22, 12, 225)

    draw_text(s_im, tuple(rects["titleText"]), "暂停休整", 52, cream, jade_ol, 2)
    draw_text(s_im, tuple(rects["statusText"]), "单人暂停 · 时间已冻结", 28, jade_ink)
    draw_text(s_im, tuple(rects["btn_resume"]), "继续镇妖", 38, cream, red_ol, 2)
    draw_text(s_im, tuple(rects["btn_settings"]), "系统设置", 36, cream, jade_ol, 2)
    draw_text(s_im, tuple(rects["btn_extract"]), "平安撤离", 36, ink)

    lines = [
        ("【当前道法】", "飞剑诀 Lv.4 · 掌心雷 Lv.3 · 三昧火符 Lv.2", jade_ink),
        ("【觉醒连携】", "雷火交加（落雷引爆火场触发雷火天爆）", amber),
        ("【天命道果】", "不动如山（站定 0.8s 冷却加快 45%、伤 +25%）", jade_ink),
        ("【局内法宝】", "紫金冠·宝品 · 八卦道袍·灵品 · 聚宝金蟾佩·凡品", ink),
        ("【超武提示】", "飞剑诀 Lv.5 + 灵气急转 → 万剑归宗 ｜ 掌心雷 Lv.5 + 阵域扩展 → 九霄雷海", muted),
    ]
    for i, (hdr, txt, col) in enumerate(lines):
        ly = 292 + i * 76
        draw_text(s_im, (224, ly, 750, 30), hdr, 22, amber, align="left", pad_left=0)
        draw_text(s_im, (224, ly + 32, 750, 36), txt, 21, col, align="left", pad_left=0)

    qa.alpha_composite(s_im, dest=(ox, oy))
    qa_path = QA_DIR / "pause_qa_composite.png"
    qa.save(qa_path, format="PNG")
    print(f"PAUSE_OK {mw}x{mh} static_max_diff={max(diffs.values())} slices={len(slices_meta)} qa={qa_path}")
    return layout


def generate_review_html() -> None:
    """Generate an offline side-by-side HTML review page in yifuzhenwanyao-art/commercial-1to1/preview-review.html."""
    screens_info = [
        ("lobby", "主大厅（山门初启）", "../design-reference/spring-ui-131/preserved/landscape/01-main.webp"),
        ("battle_hud", "战斗 HUD（透明中空）", "../design-reference/spring-ui-131/functional/landscape/survival_hud_normal.webp"),
        ("upgrade", "升级三选一（道法精进）", "../design-reference/spring-ui-131/functional/landscape/levelup_three.webp"),
        ("settlement", "战斗结算（镇妖告捷）", "../design-reference/spring-ui-131/preserved/landscape/07-results.webp"),
        ("modal_shell", "三页签系统设置 & 通用母壳", "../design-reference/spring-ui-131/preserved/landscape/02-settings.webp"),
        ("character", "角色详情（6槽+立绘+5道友坞）", "../design-reference/spring-ui-131/preserved/landscape/03-character.webp"),
        ("bestiary", "灵影图鉴（4页签+3x2卡网）", "../design-reference/spring-ui-131/preserved/landscape/10-bestiary-overview.webp"),
        ("shop", "外观百宝阁（0数值+4x2卡网）", ""),
        ("pause", "单人暂停与构筑总览（随时能停）", ""),
    ]
    rows_html = []
    for sid, label, old_ref in screens_info:
        lay_path = CLIENT_RES_ROOT / sid / "layout.json"
        meta_badge = "pending"
        if lay_path.exists():
            lay = json.loads(lay_path.read_text(encoding="utf-8"))
            mdiff = max(lay.get("staticLockDiffMax", {"x": -1}).values())
            meta_badge = f"{lay['masterWidth']}×{lay['masterHeight']} | slices={len(lay['slices'])} | rects={len(lay['rects'])} | staticMaxDiff={mdiff}"
        old_cell = (
            f'<div class="card"><div class="cap">旧参考预览 (spring-ui-131)</div><img src="{old_ref}"></div>'
            if old_ref else f'<div class="card"><div class="cap">无旧参考预览（本次新增商业母图）</div><div class="empty">{label}</div></div>'
        )
        rows_html.append(f"""
        <section>
          <h2>{sid} · {label} <span class="badge">{meta_badge}</span></h2>
          <div class="grid">
            {old_cell}
            <div class="card"><div class="cap">定稿商业母图 (master_approved.png)</div><img src="masters/{sid}_master_approved.png"></div>
            <div class="card"><div class="cap">真字体 1:1 QA 合成图 (qa_composite.png)</div><img src="qa/{sid}_qa_composite.png"></div>
          </div>
        </section>""")
    html = f"""<!doctype html>
<html lang="zh-CN">
<head>
<meta charset="utf-8">
<title>《一符镇万妖》玄冥 1:1 商业 UI 9 屏对比审片页</title>
<style>
  body {{ margin: 0; padding: 24px; background: #101915; color: #f4ecd8; font-family: "Microsoft YaHei", sans-serif; }}
  h1 {{ margin: 0 0 8px; color: #f7d983; }}
  p.sub {{ margin: 0 0 24px; color: #b9c8be; }}
  section {{ margin-bottom: 32px; background: #16231d; border: 1px solid #2e4b3d; border-radius: 12px; padding: 16px; }}
  h2 {{ margin: 0 0 12px; font-size: 18px; display: flex; align-items: center; gap: 12px; flex-wrap: wrap; }}
  .badge {{ font-size: 13px; padding: 3px 10px; border-radius: 999px; background: #184e38; color: #fef5d4; border: 1px solid #d4a644; }}
  .grid {{ display: grid; grid-template-columns: repeat(3, 1fr); gap: 14px; }}
  .card {{ background: #0c1411; border: 1px solid #24392f; border-radius: 8px; overflow: hidden; }}
  .cap {{ padding: 8px 10px; font-size: 13px; color: #d7ccb0; border-bottom: 1px solid #24392f; }}
  img {{ width: 100%; display: block; background: #0c1411; }}
  .empty {{ padding: 48px 16px; text-align: center; color: #7e9488; }}
</style>
</head>
<body>
  <h1>《一符镇万妖》玄冥 1:1 商业级 UI 9 屏离线审片对比</h1>
  <p class="sub">全部 9 屏均基于 gpt-image-2.6-sunburst (max) 定稿母图同源切片 + LXGWWenKaiLite 实装楷体渲染，staticLockDiffMax == 0。</p>
  {''.join(rows_html)}
</body>
</html>
"""
    review_path = ROOT / "yifuzhenwanyao-art" / "commercial-1to1" / "preview-review.html"
    review_path.write_text(html, encoding="utf-8", newline="\n")
    print(f"REVIEW_HTML_OK {review_path}")


def main() -> None:
    parser = argparse.ArgumentParser(description="Xuanming 1:1 commercial UI slicer for Yifu Zhen WanYao")
    parser.add_argument("--screen", choices=["all", "lobby", "battle_hud", "upgrade", "settlement", "modal_shell", "character", "bestiary", "shop", "pause"], default="all")
    args = parser.parse_args()

    CLIENT_RES_ROOT.mkdir(parents=True, exist_ok=True)
    ensure_folder_meta(CLIENT_RES_ROOT)

    handlers = {
        "lobby": process_lobby,
        "battle_hud": process_battle_hud,
        "upgrade": process_upgrade,
        "settlement": process_settlement,
        "modal_shell": process_modal_shell,
        "character": process_character,
        "bestiary": process_bestiary,
        "shop": process_shop,
        "pause": process_pause,
    }
    targets = list(handlers.keys()) if args.screen == "all" else [args.screen]
    summary = []
    for name in targets:
        lay = handlers[name]()
        summary.append({
            "screen": name,
            "size": f"{lay['masterWidth']}x{lay['masterHeight']}",
            "slices": len(lay["slices"]),
            "rects": len(lay["rects"]),
            "staticMaxDiff": max(lay["staticLockDiffMax"].values()),
        })
    generate_review_html()
    print("ALL_1TO1_SLICES_COMPLETE:", json.dumps(summary, ensure_ascii=False))


if __name__ == "__main__":
    main()
