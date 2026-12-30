#!/usr/bin/env python3
"""Xuanming V2 Dual-Orientation (Landscape + Portrait) 1:1 Same-Source Slicing &
Per-UI Explicit Anchor Contract Generator for All 3 Themes (`dao_q`, `coc_cartoon`, `native`).

Responsibilities:
  1. Enhances every Landscape layout (`dao_q` 9 screens + `coc_cartoon` & `native` 5 core + 4 secondary modals)
     and writes `Assets/Resources/Themes/<theme>/ui/landscape/<screen>/layout.landscape.json` with explicit
     `rootAnchor` and per-widget `anchors` (`anchorMin`, `anchorMax`, `pivot`, `safeArea`, `preset`).
  2. Extracts all 15 independent Portrait UI commercial masters (`1080x1920` Lobby & Battle HUD, `960x1568`
     Upgrade / Settlement / Modal Shell across `dao_q`, `coc_cartoon`, `native`) in-place (`staticLockDiffMax == 0`)
     using exact per-theme ruler-calibrated pixel coordinates and quantile-filtered text erasers (zero ghost text,
     zero border bleed), cuts globally uniquely named slices (`portrait_<screen>__<sliceId>.png`) for collision-free
     `SpriteAtlas V2` packing (`Atlas_UI_Common_<theme>.spriteatlasv2`), writes `layout.portrait.json` (plus secondary
     modal `character`/`bestiary`/`shop`/`pause` portrait layouts sharing `modal_shell`), and renders offline true-font
     `qa/<screen>_portrait_qa_composite.png`.
  3. Generates deterministic Unity `.meta` files for every new asset and C# script using repo-relative paths.
"""

from __future__ import annotations

import json
import sys
from pathlib import Path
from typing import Any

import numpy as np
from PIL import Image

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))

from slice_three_themes_1to1 import (  # noqa: E402
    ART_THEMES_ROOT,
    CLIENT_ROOT,
    CLIENT_THEMES_RES,
    DAO_ART_DIR,
    _dist_weight,
    connected_boxes,
    cut_control_with_inset,
    draw_text,
    infill_rect_smooth,
    lock_and_verify_static_masks,
    paste_fit,
    save_layout_json,
    save_png,
    sha256_file,
    write_cs_meta,
)

PALETTES: dict[str, dict[str, Any]] = {
    "dao_q": {
        "ink": (42, 30, 20, 255),
        "muted": (94, 74, 52, 255),
        "cream": (254, 249, 224, 255),
        "accent_ink": (24, 74, 52, 255),
        "amber_ink": (148, 78, 20, 255),
        "dark_ol": (14, 42, 28, 232),
        "cta_ol": (96, 22, 12, 235),
        "cta_fill": (254, 249, 224, 255),
        "hp_fallback": (194.0, 42.0, 32.0),
        "xp_fallback": (36.0, 148.0, 108.0),
        "trough_rgb": (20, 52, 38),
    },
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


def clear_surface_quantile(
    img: np.ndarray,
    roi: tuple[int, int, int, int],
    box_pad: tuple[int, int, int, int] = (16, 8, 16, 8),
    surface: str = "auto",
    feather: int = 3,
) -> np.ndarray:
    """Quantile-filtered satin gradient text eraser:
    - `surface='light'`: keeps bright background pixels (>= 58th luminance percentile), erasing dark ink strokes 100%.
    - `surface='dark'`: keeps dark plaque/button pixels (<= 42nd luminance percentile), erasing bright gold/cream strokes 100%.
    - `surface='auto'`: detects whether perimeter inside `box_pad` is light (mean lum >= 138) or dark.
    """
    x0, y0, w, h = roi
    H, W = img.shape[:2]
    x1, y1 = min(W, x0 + w), min(H, y0 + h)
    x0, y0 = max(0, x0), max(0, y0)
    sw, sh = x1 - x0, y1 - y0
    if sw <= 4 or sh <= 4:
        return img.copy()

    sub = img[y0:y1, x0:x1].copy()
    pl, pt, pr, pb = box_pad
    iy0, iy1 = min(sh - 1, pt), max(pt + 1, sh - pb)
    ix0, ix1 = min(sw - 1, pl), max(pl + 1, sw - pr)
    if iy1 <= iy0 or ix1 <= ix0:
        return img.copy()

    interior = sub[iy0:iy1, ix0:ix1, :3].astype(np.float32)
    ih, iw = interior.shape[:2]
    lum = 0.299 * interior[:, :, 0] + 0.587 * interior[:, :, 1] + 0.114 * interior[:, :, 2]

    mode = surface
    if mode == "auto":
        border_px = np.concatenate(
            [
                lum[0, :],
                lum[-1, :],
                lum[:, 0],
                lum[:, -1],
            ]
        )
        mode = "light" if float(np.median(border_px)) >= 136.0 else "dark"

    if mode == "light":
        q_global = float(np.percentile(lum, 62))
        global_bg = np.median(interior[lum >= q_global], axis=0)
    else:
        q_global = float(np.percentile(lum, 40))
        global_bg = np.median(interior[lum <= q_global], axis=0)

    row_colors = np.zeros((ih, 3), dtype=np.float32)
    for ry in range(ih):
        rlum = lum[ry]
        rpx = interior[ry]
        if mode == "light":
            thr = max(q_global - 16.0, float(np.percentile(rlum, 60)))
            keep = rlum >= thr
        else:
            thr = min(q_global + 18.0, float(np.percentile(rlum, 42)))
            keep = rlum <= thr
        if np.count_nonzero(keep) >= 5:
            cand = np.median(rpx[keep], axis=0)
            # Reject rows where border gold rim accidentally entered
            if np.linalg.norm(cand - global_bg) <= 46.0:
                row_colors[ry] = cand
            else:
                row_colors[ry] = global_bg
        else:
            row_colors[ry] = global_bg

    for _ in range(4):
        tmp = row_colors.copy()
        for ry in range(1, ih - 1):
            tmp[ry] = 0.25 * row_colors[ry - 1] + 0.50 * row_colors[ry] + 0.25 * row_colors[ry + 1]
        row_colors = tmp

    mask = np.ones((ih, iw), dtype=bool)
    bw = _dist_weight(mask, max_steps=max(1, feather))[:, :, None] if feather > 0 else np.ones((ih, iw, 1), dtype=np.float32)
    rng = np.random.default_rng(42)
    noise = rng.normal(0.0, 0.9, size=(ih, iw, 3))
    filled = np.clip(row_colors[:, None, :] + noise, 0, 255)

    orig = sub[iy0:iy1, ix0:ix1, :3].astype(np.float32)
    alpha_sub = sub[iy0:iy1, ix0:ix1, 3] > 170
    blended = np.clip(orig * (1.0 - bw) + filled * bw, 0, 255).astype(np.uint8)
    cur_rgb = sub[iy0:iy1, ix0:ix1, :3]
    cur_rgb[alpha_sub] = blended[alpha_sub]
    sub[iy0:iy1, ix0:ix1, :3] = cur_rgb

    out = img.copy()
    out[y0:y1, x0:x1] = sub
    return out


def make_anchor_spec(preset: str, amin: tuple[float, float], amax: tuple[float, float], piv: tuple[float, float], safe: str) -> dict[str, Any]:
    return {
        "preset": preset,
        "anchorMin": [round(amin[0], 3), round(amin[1], 3)],
        "anchorMax": [round(amax[0], 3), round(amax[1], 3)],
        "pivot": [round(piv[0], 3), round(piv[1], 3)],
        "safeArea": safe,
    }


def classify_widget_anchor(screen: str, key: str, rect: list[int] | tuple[int, int, int, int], mw: int, mh: int) -> dict[str, Any]:
    """Per-UI Explicit Anchor Contract: assign semantic corner/edge/modal anchors per widget."""
    if screen not in ("battle_hud", "lobby"):
        if key == "closeHit":
            return make_anchor_spec("ModalTopRight", (0.0, 1.0), (0.0, 1.0), (0.0, 1.0), "modal_top_right")
        if key.startswith("btn_bottom") or key in ("btn_reroll", "btn_skip", "btn_ad", "btn_lobby", "btn_adfree", "btn_cta", "btn_prev", "btn_next", "pageLabel"):
            return make_anchor_spec("ModalBottomAction", (0.0, 1.0), (0.0, 1.0), (0.0, 1.0), "modal_bottom")
        return make_anchor_spec("ModalTopLeft", (0.0, 1.0), (0.0, 1.0), (0.0, 1.0), "modal_inner")

    x, y, w, h = rect
    cx = x + w * 0.5
    cy = y + h * 0.5
    is_top = cy < mh * 0.42
    is_bot = cy > mh * 0.62
    is_left = cx < mw * 0.34
    is_right = cx > mw * 0.66

    if screen == "battle_hud":
        if key in ("status_card", "portrait_slot", "hero_name_text", "hp_bar_trough", "xp_bar_trough") or key.startswith("relic_"):
            return make_anchor_spec("TopLeft", (0.0, 1.0), (0.0, 1.0), (0.0, 1.0), "top_left")
        if key in ("wave_banner", "wave_text", "callout_scroll", "callout_text"):
            return make_anchor_spec("TopCenter", (0.5, 1.0), (0.5, 1.0), (0.5, 1.0), "top")
        if key in ("btn_reconnect", "btn_extract", "btn_audio", "btn_shake", "btn_settings"):
            return make_anchor_spec("TopRight", (1.0, 1.0), (1.0, 1.0), (1.0, 1.0), "top_right_capsule")
        if key == "joystick_ring":
            return make_anchor_spec("BottomLeft", (0.0, 0.0), (0.0, 0.0), (0.0, 0.0), "bottom_left")
        return make_anchor_spec("BottomRight", (1.0, 0.0), (1.0, 0.0), (1.0, 0.0), "bottom_right")

    if is_top and is_left:
        return make_anchor_spec("TopLeft", (0.0, 1.0), (0.0, 1.0), (0.0, 1.0), "top_left")
    if is_top and is_right:
        return make_anchor_spec("TopRight", (1.0, 1.0), (1.0, 1.0), (1.0, 1.0), "top_right_capsule")
    if is_top:
        return make_anchor_spec("TopCenter", (0.5, 1.0), (0.5, 1.0), (0.5, 1.0), "top")
    if is_bot and is_left:
        return make_anchor_spec("BottomLeft", (0.0, 0.0), (0.0, 0.0), (0.0, 0.0), "bottom_left")
    if is_bot and is_right:
        return make_anchor_spec("BottomRight", (1.0, 0.0), (1.0, 0.0), (1.0, 0.0), "bottom_right")
    if is_bot:
        return make_anchor_spec("BottomCenter", (0.5, 0.0), (0.5, 0.0), (0.5, 0.0), "bottom")
    return make_anchor_spec("MiddleCenter", (0.5, 0.5), (0.5, 0.5), (0.5, 0.5), "center_stage")


def enrich_layout_with_anchors(layout: dict[str, Any], orientation: str) -> dict[str, Any]:
    out = dict(layout)
    screen = out.get("screen", "")
    mw = int(out["masterWidth"])
    mh = int(out["masterHeight"])
    out["schema"] = "yifu-ui-1to1-layout-v2.2-explicit-anchors"
    out["orientation"] = orientation
    if screen == "battle_hud":
        out["rootAnchor"] = make_anchor_spec("StretchFull", (0.0, 0.0), (1.0, 1.0), (0.5, 0.5), "full_safe_area")
    elif screen == "lobby":
        out["rootAnchor"] = make_anchor_spec("MiddleCenter", (0.5, 0.5), (0.5, 0.5), (0.5, 0.5), "center_stage_with_fullbleed_backdrop")
    else:
        out["rootAnchor"] = make_anchor_spec("MiddleCenter", (0.5, 0.5), (0.5, 0.5), (0.5, 0.5), "center_modal")

    anchors: dict[str, Any] = {}
    for k, r in out.get("rects", {}).items():
        anchors[k] = classify_widget_anchor(screen, k, r, mw, mh)
    out["anchors"] = anchors
    return out


# ==============================================================================
# PART 1: UPGRADE ALL LANDSCAPE LAYOUTS WITH PER-UI EXPLICIT ANCHORS
# ==============================================================================
def build_landscape_explicit_anchor_manifests() -> int:
    screens_all = ["lobby", "battle_hud", "upgrade", "settlement", "modal_shell", "character", "bestiary", "shop", "pause"]
    count = 0

    for theme in ("dao_q", "coc_cartoon", "native"):
        for scr in screens_all:
            if theme == "dao_q":
                src_json = CLIENT_ROOT / "Assets" / "Resources" / "DaoUi1to1" / scr / "layout.json"
            else:
                cand = CLIENT_THEMES_RES / theme / "ui" / scr / "layout.json"
                src_json = cand if cand.exists() else (CLIENT_ROOT / "Assets" / "Resources" / "DaoUi1to1" / scr / "layout.json")

            raw = json.loads(src_json.read_text(encoding="utf-8-sig"))
            raw["theme"] = theme
            if theme != "dao_q" and scr in ("character", "bestiary", "shop", "pause"):
                raw["shellResource"] = f"Themes/{theme}/ui/modal_shell/shell_empty"

            enriched = enrich_layout_with_anchors(raw, "landscape")
            if theme == "dao_q":
                save_layout_json(enriched, src_json)
            else:
                cand = CLIENT_THEMES_RES / theme / "ui" / scr / "layout.json"
                if cand.exists():
                    save_layout_json(enriched, cand)

            dst_land = CLIENT_THEMES_RES / theme / "ui" / "landscape" / scr / "layout.landscape.json"
            save_layout_json(enriched, dst_land)

            art_land_json = ART_THEMES_ROOT / theme / "ui" / "landscape" / f"{scr}.layout.landscape.json"
            art_land_json.parent.mkdir(parents=True, exist_ok=True)
            art_land_json.write_text(json.dumps(enriched, ensure_ascii=False, indent=2) + "\n", encoding="utf-8", newline="\n")
            count += 1
    return count


# ==============================================================================
# PART 2: RULER-CALIBRATED PER-THEME PORTRAIT SPECIFICATIONS
# ==============================================================================
PORTRAIT_LOBBY_SPECS: dict[str, dict[str, Any]] = {
    "dao_q": {
        "clears": [
            ((114, 114, 306, 70), (8, 4, 12, 4), "light"),    # player pill text (y=118..180)
            ((528, 118, 170, 66), (4, 2, 6, 2), "light"),     # coin text (y=120..182)
            ((772, 118, 166, 66), (4, 2, 6, 2), "light"),     # essence text (y=120..182)
            ((316, 308, 448, 52), (10, 4, 10, 4), "light"),   # weekly ribbon
            ((146, 1724, 788, 70), (16, 6, 16, 6), "dark"),   # bottom status bar
        ],
        "controls": {
            "tab_selected": ((117, 1077, 275, 70), (22, 10, 22, 10), "dark"),
            "tab_normal":   ((420, 1078, 264, 69), (22, 10, 22, 10), "light"),
            "tab_pvp_only": ((712, 1078, 263, 69), (22, 10, 22, 10), "light"),
            "prep_form":    ((128, 1148, 396, 70), (24, 10, 24, 10), "light"),
            "prep_affix":   ((556, 1148, 400, 70), (24, 10, 24, 10), "light"),
            "btn_quick":    ((182, 1220, 716, 116), (56, 16, 56, 16), "dark"),
            "btn_solo":     ((126, 1337, 388, 70), (24, 10, 24, 10), "dark"),
            "btn_party":    ((562, 1337, 394, 70), (24, 10, 24, 10), "light"),
            "btn_pve":      ((104, 1635, 287, 74), (22, 10, 22, 10), "light"),
            "btn_rooms":    ((404, 1635, 285, 74), (22, 10, 22, 10), "light"),
            "btn_hl":       ((700, 1635, 280, 74), (22, 10, 22, 10), "light"),
        },
        "static_masks": {
            "topTitlePlaque": (230, 198, 620, 100),
            "sunlitCourtyardStage": (40, 380, 1000, 468),
            "middleHeroMedallions": (100, 864, 880, 96),
            "pavilionCrestHeader": (300, 996, 480, 74),
            "fiveFeatureMedallions": (124, 1450, 832, 120),
        },
        "rects": {
            "playerPlaque":      [30, 106, 400, 80],
            "playerAvatarSlot":  [34, 108, 76, 76],
            "playerNameText":    [122, 116, 290, 34],
            "playerSubText":     [122, 148, 290, 24],
            "coinPlaque":        [466, 114, 232, 66],
            "coinText":          [536, 122, 150, 48],
            "essencePlaque":     [714, 114, 226, 66],
            "essenceText":       [780, 122, 146, 48],
            "settingsMedallion": [958, 108, 76, 76],
            "topTitleHit":       [230, 198, 620, 100],
            "weeklyRibbon":      [310, 310, 460, 46],
            "heroStageCenter":   [320, 424, 410, 410],
            "petStageCenter":    [662, 646, 154, 154],
            "heroMed1":          [180, 873, 81, 78],
            "heroMed2":          [339, 873, 82, 78],
            "heroMed3":          [499, 873, 83, 78],
            "heroMed4":          [661, 873, 81, 78],
            "heroMed5":          [820, 873, 82, 78],
            "tab_coop":          [117, 1077, 275, 70],
            "tab_rotation":      [420, 1078, 264, 69],
            "tab_pvp":           [712, 1078, 263, 69],
            "prep_form":         [128, 1148, 396, 70],
            "prep_affix":        [556, 1148, 400, 70],
            "btn_quick":         [182, 1220, 716, 116],
            "btn_solo":          [126, 1337, 388, 70],
            "btn_party":         [562, 1337, 394, 70],
            "feat_char":         [140, 1461, 103, 96],
            "feat_bestiary":     [316, 1461, 102, 96],
            "feat_forge":        [490, 1461, 102, 96],
            "feat_shop":         [665, 1461, 101, 96],
            "feat_pass":         [838, 1461, 103, 96],
            "btn_pve":           [104, 1635, 287, 74],
            "btn_rooms":         [404, 1635, 285, 74],
            "btn_hl":            [700, 1635, 280, 74],
            "statusText":        [156, 1730, 768, 58],
        },
    },
    "coc_cartoon": {
        "clears": [
            ((144, 96, 362, 74), (8, 4, 12, 4), "light"),     # player pill text
            ((586, 108, 146, 58), (4, 4, 8, 4), "light"),     # coin text
            ((800, 116, 142, 56), (4, 4, 8, 4), "light"),     # essence text
            ((322, 302, 436, 48), (10, 4, 10, 4), "light"),   # weekly ribbon
            ((154, 1740, 772, 54), (16, 6, 16, 6), "dark"),   # bottom status bar
        ],
        "controls": {
            "tab_selected": ((86, 1106, 292, 78), (22, 10, 22, 10), "dark"),
            "tab_normal":   ((394, 1106, 292, 78), (22, 10, 22, 10), "light"),
            "tab_pvp_only": ((702, 1106, 292, 78), (22, 10, 22, 10), "light"),
            "prep_form":    ((87, 1192, 434, 76), (24, 10, 24, 10), "light"),
            "prep_affix":   ((559, 1192, 434, 76), (24, 10, 24, 10), "light"),
            "btn_quick":    ((106, 1280, 868, 112), (56, 16, 56, 16), "dark"),
            "btn_solo":     ((88, 1404, 426, 74), (24, 10, 24, 10), "dark"),
            "btn_party":    ((566, 1404, 426, 74), (24, 10, 24, 10), "light"),
            "btn_pve":      ((88, 1650, 290, 74), (22, 10, 22, 10), "light"),
            "btn_rooms":    ((395, 1650, 290, 74), (22, 10, 22, 10), "light"),
            "btn_hl":       ((702, 1650, 290, 74), (22, 10, 22, 10), "light"),
        },
        "static_masks": {
            "topTitlePlaque": (280, 206, 520, 90),
            "sunlitCourtyardStage": (40, 380, 1000, 490),
            "middleHeroMedallions": (100, 892, 880, 92),
            "pavilionCrestHeader": (300, 1018, 480, 74),
            "fiveFeatureMedallions": (104, 1496, 872, 98),
        },
        "rects": {
            "playerPlaque":      [48, 88, 466, 90],
            "playerAvatarSlot":  [54, 92, 82, 82],
            "playerNameText":    [150, 102, 344, 36],
            "playerSubText":     [150, 138, 344, 24],
            "coinPlaque":        [532, 104, 206, 68],
            "coinText":          [592, 114, 134, 48],
            "essencePlaque":     [748, 112, 202, 66],
            "essenceText":       [806, 120, 132, 46],
            "settingsMedallion": [954, 114, 84, 80],
            "topTitleHit":       [280, 206, 520, 90],
            "weeklyRibbon":      [316, 304, 448, 44],
            "heroStageCenter":   [320, 434, 410, 410],
            "petStageCenter":    [662, 654, 154, 154],
            "heroMed1":          [156, 906, 70, 68],
            "heroMed2":          [328, 906, 70, 68],
            "heroMed3":          [505, 906, 70, 68],
            "heroMed4":          [680, 906, 70, 68],
            "heroMed5":          [855, 906, 70, 68],
            "tab_coop":          [86, 1106, 292, 78],
            "tab_rotation":      [394, 1106, 292, 78],
            "tab_pvp":           [702, 1106, 292, 78],
            "prep_form":         [87, 1192, 434, 76],
            "prep_affix":        [559, 1192, 434, 76],
            "btn_quick":         [106, 1280, 868, 112],
            "btn_solo":          [88, 1404, 426, 74],
            "btn_party":         [566, 1404, 426, 74],
            "feat_char":         [123, 1510, 70, 71],
            "feat_bestiary":     [315, 1510, 70, 71],
            "feat_forge":        [504, 1510, 70, 71],
            "feat_shop":         [695, 1510, 69, 71],
            "feat_pass":         [885, 1510, 70, 71],
            "btn_pve":           [88, 1650, 290, 74],
            "btn_rooms":         [395, 1650, 290, 74],
            "btn_hl":            [702, 1650, 290, 74],
            "statusText":        [162, 1744, 756, 46],
        },
    },
    "native": {
        "clears": [
            ((134, 124, 310, 72), (8, 4, 10, 4), "light"),    # player pill text (y=128..192)
            ((528, 128, 172, 66), (4, 2, 6, 2), "light"),     # coin text (y=130..192)
            ((776, 128, 154, 66), (4, 2, 6, 2), "light"),     # essence text (y=130..192)
            ((324, 344, 432, 52), (10, 4, 10, 4), "light"),   # weekly ribbon (y=348..392, strictly below title y=218..330)
            ((168, 1728, 744, 56), (16, 6, 16, 6), "dark"),   # bottom royal-blue status bar
        ],
        "controls": {
            "tab_selected": ((136, 1094, 248, 66), (20, 10, 20, 10), "dark"),
            "tab_normal":   ((416, 1094, 248, 66), (20, 10, 20, 10), "light"),
            "tab_pvp_only": ((696, 1094, 248, 66), (20, 10, 20, 10), "light"),
            "prep_form":    ((136, 1168, 382, 66), (22, 10, 22, 10), "light"),
            "prep_affix":   ((562, 1168, 382, 66), (22, 10, 22, 10), "light"),
            "btn_quick":    ((168, 1244, 744, 118), (56, 16, 56, 16), "light"),  # gold champagne CTA
            "btn_solo":     ((128, 1368, 390, 74), (20, 6, 20, 6), "dark"),
            "btn_party":    ((562, 1368, 390, 74), (20, 6, 20, 6), "light"),
            "btn_pve":      ((124, 1646, 258, 68), (20, 10, 20, 10), "light"),
            "btn_rooms":    ((411, 1646, 258, 68), (20, 10, 20, 10), "light"),
            "btn_hl":       ((698, 1646, 258, 68), (20, 10, 20, 10), "light"),
        },
        "static_masks": {
            "topTitlePlaque": (220, 218, 640, 110),
            "sunlitCourtyardStage": (40, 396, 1000, 444),
            "middleHeroMedallions": (160, 856, 760, 112),
            "pavilionCrestHeader": (300, 1004, 480, 76),
            "fiveFeatureMedallions": (148, 1478, 784, 116),
        },
        "rects": {
            "playerPlaque":      [44, 114, 408, 84],
            "playerAvatarSlot":  [48, 116, 82, 82],
            "playerNameText":    [142, 126, 290, 34],
            "playerSubText":     [142, 158, 290, 24],
            "coinPlaque":        [466, 120, 240, 72],
            "coinText":          [536, 130, 156, 50],
            "essencePlaque":     [718, 120, 214, 72],
            "essenceText":       [782, 130, 138, 50],
            "settingsMedallion": [946, 116, 82, 82],
            "topTitleHit":       [220, 218, 640, 110],
            "weeklyRibbon":      [326, 340, 428, 44],
            "heroStageCenter":   [320, 424, 410, 410],
            "petStageCenter":    [662, 644, 154, 154],
            "heroMed1":          [202, 869, 88, 88],
            "heroMed2":          [350, 868, 84, 89],
            "heroMed3":          [495, 869, 88, 88],
            "heroMed4":          [643, 868, 85, 89],
            "heroMed5":          [788, 869, 89, 88],
            "tab_coop":          [136, 1094, 248, 66],
            "tab_rotation":      [416, 1094, 248, 66],
            "tab_pvp":           [696, 1094, 248, 66],
            "prep_form":         [136, 1168, 382, 66],
            "prep_affix":        [562, 1168, 382, 66],
            "btn_quick":         [168, 1244, 744, 118],
            "btn_solo":          [128, 1372, 390, 68],
            "btn_party":         [562, 1372, 390, 68],
            "feat_char":         [168, 1490, 95, 90],
            "feat_bestiary":     [330, 1490, 96, 90],
            "feat_forge":        [491, 1491, 97, 92],
            "feat_shop":         [654, 1490, 97, 90],
            "feat_pass":         [816, 1490, 97, 93],
            "btn_pve":           [124, 1646, 258, 68],
            "btn_rooms":         [411, 1646, 258, 68],
            "btn_hl":            [698, 1646, 258, 68],
            "statusText":        [176, 1732, 728, 48],
        },
    },
}

PORTRAIT_UPGRADE_SPECS: dict[str, dict[str, Any]] = {
    "dao_q": {
        "title_clear": ((296, 58, 368, 96), (14, 4, 14, 4)),
        "title_rect": [304, 72, 352, 68],
        "sub_clear": (148, 182, 664, 60),
        "sub_rect": [144, 188, 672, 46],
        "cards": [
            {"card": [108, 266, 744, 286], "icon": [170, 358, 126, 134], "txt_clear": (324, 304, 278, 222), "btn": [608, 376, 206, 86]},
            {"card": [108, 574, 744, 286], "icon": [170, 662, 126, 134], "txt_clear": (324, 612, 278, 222), "btn": [608, 680, 206, 86]},
            {"card": [108, 882, 744, 286], "icon": [170, 970, 126, 132], "txt_clear": (324, 920, 278, 222), "btn": [608, 988, 206, 86]},
        ],
        "btn_reroll": [108, 1198, 364, 88],
        "btn_skip":   [488, 1198, 364, 88],
        "top_crest_mask": (380, 10, 200, 40),
        "bottom_rim_mask": (60, 1384, 840, 162),
    },
    "coc_cartoon": {
        "title_clear": ((298, 36, 364, 90), (14, 4, 14, 4)),
        "title_rect": [306, 46, 348, 64],
        "sub_clear": (136, 144, 688, 60),
        "sub_rect": [140, 152, 680, 46],
        "cards": [
            {"card": [96, 224, 768, 318], "icon": [160, 352, 108, 112], "txt_clear": (328, 264, 294, 240), "btn": [620, 342, 214, 90]},
            {"card": [96, 562, 768, 318], "icon": [160, 686, 108, 112], "txt_clear": (328, 600, 294, 240), "btn": [620, 676, 214, 90]},
            {"card": [96, 896, 768, 314], "icon": [160, 1012, 108, 112], "txt_clear": (328, 934, 294, 240), "btn": [620, 1004, 214, 90]},
        ],
        "btn_reroll": [100, 1226, 372, 100],
        "btn_skip":   [488, 1226, 372, 100],
        "top_crest_mask": (430, 8, 100, 22),
        "bottom_rim_mask": (60, 1396, 840, 148),
    },
    "native": {
        "title_clear": ((298, 56, 364, 116), (14, 4, 14, 4)),
        "title_rect": [306, 74, 348, 72],
        "sub_clear": (122, 194, 716, 58),
        "sub_rect": [140, 198, 680, 48],
        "cards": [
            {"card": [102, 268, 756, 304], "icon": [163, 374, 119, 128], "txt_clear": (324, 304, 286, 232), "btn": [618, 394, 210, 82]},
            {"card": [102, 588, 756, 308], "icon": [163, 698, 119, 128], "txt_clear": (324, 626, 286, 232), "btn": [618, 718, 210, 82]},
            {"card": [102, 912, 756, 308], "icon": [164, 1021, 118, 127], "txt_clear": (324, 948, 286, 232), "btn": [618, 1040, 210, 82]},
        ],
        "btn_reroll": [106, 1242, 368, 94],
        "btn_skip":   [486, 1242, 368, 94],
        "top_crest_mask": (410, 6, 140, 42),
        "bottom_rim_mask": (60, 1404, 840, 146),
    },
}

PORTRAIT_SETTLEMENT_SPECS: dict[str, dict[str, Any]] = {
    "dao_q": {
        "title_clear": ((298, 56, 364, 82), (14, 4, 14, 4)),
        "title_rect": [306, 66, 348, 64],
        "close_rect": [824, 72, 84, 84],
        "kpi_xs": [108, 300, 492, 684],
        "kpi_clear_y": (200, 98, 146),
        "kpi_lbl_y": 206,
        "kpi_val_y": 248,
        "kpi_w": 180,
        "hero_alcove": [124, 354, 118, 118],
        "hero_clear": (266, 370, 330, 84),
        "hero_caption": [268, 364, 326, 40],
        "btn_bookmark": [604, 382, 254, 74],
        "squad_content": [116, 580, 728, 456],
        "pass_clear": ((116, 1102, 528, 56), (8, 4, 8, 4)),
        "pass_label": [122, 1106, 516, 44],
        "btn_pass_cta": [646, 1112, 216, 78],
        "btn_ad": [98, 1256, 248, 84],
        "btn_lobby": [354, 1244, 270, 104],
        "btn_adfree": [630, 1256, 246, 84],
        "top_crest_mask": (380, 8, 200, 40),
        "bottom_rim_mask": (60, 1378, 840, 170),
    },
    "coc_cartoon": {
        "title_clear": ((300, 38, 360, 78), (14, 4, 14, 4)),
        "title_rect": [308, 48, 344, 60],
        "close_rect": [842, 54, 78, 78],
        "kpi_xs": [96, 294, 492, 688],
        "kpi_clear_y": (166, 98, 148),
        "kpi_lbl_y": 172,
        "kpi_val_y": 216,
        "kpi_w": 182,
        "hero_alcove": [108, 316, 96, 98],
        "hero_clear": (232, 332, 412, 82),
        "hero_caption": [236, 330, 368, 40],
        "btn_bookmark": [620, 332, 244, 84],
        "squad_content": [116, 548, 728, 486],
        "pass_clear": ((110, 1086, 516, 54), (8, 4, 8, 4)),
        "pass_label": [116, 1090, 500, 44],
        "btn_pass_cta": [630, 1096, 226, 74],
        "btn_ad": [94, 1236, 240, 108],
        "btn_lobby": [338, 1230, 284, 120],
        "btn_adfree": [626, 1236, 240, 108],
        "top_crest_mask": (430, 6, 100, 22),
        "bottom_rim_mask": (60, 1396, 840, 152),
    },
    "native": {
        "title_clear": ((300, 56, 360, 86), (14, 4, 14, 4)),
        "title_rect": [308, 66, 344, 66],
        "close_rect": [846, 68, 84, 84],
        "kpi_xs": [100, 294, 488, 682],
        "kpi_clear_y": (196, 104, 150),
        "kpi_lbl_y": 202,
        "kpi_val_y": 248,
        "kpi_w": 184,
        "hero_alcove": [122, 350, 122, 124],
        "hero_clear": (264, 350, 328, 114),
        "hero_caption": [268, 356, 320, 40],
        "btn_bookmark": [596, 370, 258, 82],
        "squad_content": [116, 566, 728, 468],
        "pass_clear": ((116, 1086, 528, 54), (8, 4, 8, 4)),
        "pass_label": [122, 1090, 516, 44],
        "btn_pass_cta": [650, 1100, 218, 78],
        "btn_ad": [96, 1228, 250, 86],
        "btn_lobby": [348, 1220, 270, 102],
        "btn_adfree": [624, 1228, 250, 86],
        "top_crest_mask": (410, 6, 140, 42),
        "bottom_rim_mask": (60, 1368, 840, 178),
    },
}

PORTRAIT_MODAL_SPECS: dict[str, dict[str, Any]] = {
    "dao_q": {
        "title_clear": ((296, 54, 368, 68), (14, 4, 14, 4)),
        "title_rect": [302, 58, 356, 58],
        "close_rect": [826, 70, 84, 84],
        "tabs": [[82, 160, 256, 82], [352, 160, 256, 82], [624, 160, 256, 82]],
        "inner_card": [74, 256, 812, 962],
        "btns": [[80, 1242, 258, 112], [351, 1242, 258, 112], [624, 1242, 258, 112]],
        "btn2_surface": "dark",
        "top_crest_mask": (380, 8, 200, 38),
    },
    "coc_cartoon": {
        "title_clear": ((298, 48, 364, 62), (14, 4, 14, 4)),
        "title_rect": [306, 52, 348, 52],
        "close_rect": [846, 56, 74, 74],
        "tabs": [[82, 160, 256, 83], [352, 160, 256, 83], [623, 159, 256, 84]],
        "inner_card": [74, 254, 812, 966],
        "btns": [[80, 1242, 258, 112], [348, 1242, 264, 112], [622, 1242, 258, 112]],
        "btn2_surface": "dark",
        "top_crest_mask": (430, 8, 100, 32),
    },
    "native": {
        "title_clear": ((302, 50, 356, 72), (14, 4, 14, 4)),
        "title_rect": [312, 56, 336, 60],
        "close_rect": [852, 62, 78, 78],
        "tabs": [[82, 160, 258, 84], [350, 160, 259, 84], [624, 161, 256, 84]],
        "inner_card": [76, 258, 808, 962],
        "btns": [[74, 1240, 262, 118], [349, 1240, 262, 118], [624, 1240, 262, 118]],
        "btn2_surface": "light",
        "top_crest_mask": (410, 6, 140, 38),
    },
}


# ==============================================================================
# PART 3: SAME-SOURCE 1:1 EXTRACTION FOR ALL 15 PORTRAIT COMMERCIAL MASTERS
# ==============================================================================
def best_box_near(
    boxes: list[tuple[int, int, int, int]],
    exp_cx: float,
    exp_cy: float,
    min_w: int = 36,
    min_h: int = 32,
    max_w: int = 900,
    max_h: int = 500,
    fallback: tuple[int, int, int, int] = (0, 0, 64, 64),
) -> tuple[int, int, int, int]:
    cands = [b for b in boxes if min_w <= b[2] <= max_w and min_h <= b[3] <= max_h]
    if not cands:
        return fallback
    best = min(cands, key=lambda b: (b[0] + b[2] * 0.5 - exp_cx) ** 2 + (b[1] + b[3] * 0.5 - exp_cy) ** 2)
    dist = ((best[0] + best[2] * 0.5 - exp_cx) ** 2 + (best[1] + best[3] * 0.5 - exp_cy) ** 2) ** 0.5
    return (int(best[0]), int(best[1]), int(best[2]), int(best[3])) if dist <= 185.0 else fallback


def slice_portrait_lobby(theme: str) -> dict[str, Any]:
    pal = PALETTES[theme]
    spec = PORTRAIT_LOBBY_SPECS[theme]
    master_path = ART_THEMES_ROOT / theme / "ui" / "portrait" / "masters" / "lobby_master_approved.png"
    master = np.array(Image.open(master_path).convert("RGBA"))
    mh, mw = master.shape[:2]
    assert (mw, mh) == (1080, 1920), f"Expected 1080x1920 portrait lobby, got {mw}x{mh}"

    out_dir = CLIENT_THEMES_RES / theme / "ui" / "portrait" / "lobby"
    slices_dir = out_dir / "slices"
    qa_dir = ART_THEMES_ROOT / theme / "ui" / "portrait" / "qa"
    slices_dir.mkdir(parents=True, exist_ok=True)
    qa_dir.mkdir(parents=True, exist_ok=True)

    shell = master.copy()
    for c_rect, c_pad, c_surf in spec["clears"]:
        shell = clear_surface_quantile(shell, c_rect, box_pad=c_pad, surface=c_surf)

    slices_meta: dict[str, Any] = {}
    for name, (r, pad, surf) in spec["controls"].items():
        cleaned = clear_surface_quantile(master, r, box_pad=pad, surface=surf)
        shell = clear_surface_quantile(shell, r, box_pad=pad, surface=surf)
        if name == "tab_pvp_only":
            continue
        ix, iy = pad[0] + 2, pad[1] + 2
        cut = cut_control_with_inset(cleaned, r, solid_inset=(ix, iy, max(16, r[2] - 2 * ix), max(12, r[3] - 2 * iy)), tol=24.0)
        fname = f"portrait_lobby__{name}.png"
        slices_meta[name] = save_png(cut, slices_dir / fname)

    diffs = lock_and_verify_static_masks(shell, master, spec["static_masks"])
    shell_meta = save_png(shell, out_dir / "shell_empty.png")
    rects = spec["rects"]

    layout = enrich_layout_with_anchors({
        "theme": theme,
        "screen": "lobby",
        "masterWidth": mw,
        "masterHeight": mh,
        "masterFile": f"yifuzhenwanyao-art/themes/{theme}/ui/portrait/masters/lobby_master_approved.png",
        "masterSha256": sha256_file(master_path),
        "shellResource": f"Themes/{theme}/ui/portrait/lobby/shell_empty",
        "shellSha256": shell_meta["sha256"],
        "staticLockDiffMax": diffs,
        "rects": rects,
        "slices": slices_meta,
    }, "portrait")
    save_layout_json(layout, out_dir / "layout.portrait.json")
    (ART_THEMES_ROOT / theme / "ui" / "portrait" / "lobby.layout.portrait.json").write_text(
        json.dumps(layout, ensure_ascii=False, indent=2) + "\n", encoding="utf-8", newline="\n"
    )

    qa = Image.open(out_dir / "shell_empty.png").convert("RGBA")
    hero_sp = (DAO_ART_DIR / "original-base__hero_daotong.png") if theme == "dao_q" else (CLIENT_THEMES_RES / theme / "actors" / "hero_main.png")
    pet_sp = (DAO_ART_DIR / "pet_fox_free.png") if theme == "dao_q" else (CLIENT_THEMES_RES / theme / "actors" / "pet_companion.png")
    paste_fit(qa, hero_sp, tuple(rects["playerAvatarSlot"]), pad=8)
    paste_fit(qa, hero_sp, tuple(rects["heroStageCenter"]), pad=8)
    paste_fit(qa, pet_sp, tuple(rects["petStageCenter"]), pad=6)
    for idx in range(1, 6):
        paste_fit(qa, hero_sp, tuple(rects[f"heroMed{idx}"]), pad=8)
    for fk, ic in [
        ("feat_char", "preserved-ui__badge_taiji.png"),
        ("feat_bestiary", "preserved-ui__icon_scroll.png"),
        ("feat_forge", "preserved-ui__icon_gourd.png"),
        ("feat_shop", "preserved-ui__reward_coin_tile.png"),
        ("feat_pass", "preserved-ui__badge_lotus.png"),
    ]:
        paste_fit(qa, DAO_ART_DIR / ic, tuple(rects[fk]), pad=12)

    draw_text(qa, tuple(rects["playerNameText"]), "青云道友 · Lv.12", 21, pal["ink"], align="left", pad_left=4)
    draw_text(qa, tuple(rects["playerSubText"]), "最高波次 8 · 0付费数值", 13, pal["muted"], align="left", pad_left=4)
    draw_text(qa, tuple(rects["coinText"]), "灵币 3,200", 19, pal["ink"])
    draw_text(qa, tuple(rects["essenceText"]), "灵粹 180", 19, pal["ink"])
    draw_text(qa, tuple(rects["weeklyRibbon"]), "本周五行 · 锋芒破阵周 ›", 18, pal["accent_ink"])
    draw_text(qa, tuple(rects["tab_coop"]), "镇妖合作", 23, pal["cream"], pal["dark_ol"], 2)
    draw_text(qa, tuple(rects["tab_rotation"]), "本周轮换", 23, pal["ink"])
    draw_text(qa, tuple(rects["tab_pvp"]), "演武斗法", 23, pal["ink"])
    draw_text(qa, tuple(rects["prep_form"]), "阵法：天覆阵", 21, pal["ink"])
    draw_text(qa, tuple(rects["prep_affix"]), "词缀：招财灯会", 21, pal["amber_ink"])
    draw_text(qa, tuple(rects["btn_quick"]), "一键快速匹配", 36, pal["cta_fill"], pal["cta_ol"], 2)
    draw_text(qa, tuple(rects["btn_solo"]), "单人秒开镇妖", 24, pal["cream"], pal["dark_ol"], 2)
    draw_text(qa, tuple(rects["btn_party"]), "好友开黑房", 24, pal["ink"])
    draw_text(qa, tuple(rects["btn_pve"]), "PVE 战术工坊", 20, pal["ink"])
    draw_text(qa, tuple(rects["btn_rooms"]), "公开开黑房", 20, pal["ink"])
    draw_text(qa, tuple(rects["btn_hl"]), "战绩与挑衅", 20, pal["ink"])
    draw_text(qa, tuple(rects["statusText"]), "山门就绪 · 零付费数值 · 随时可停", 19, pal["cream"], pal["dark_ol"], 2)
    qa.save(qa_dir / "lobby_portrait_qa_composite.png", format="PNG")
    print(f"[PORTRAIT/{theme}] LOBBY_OK 1080x1920 static_max_diff={max(diffs.values())}")
    return layout


def slice_portrait_battle_hud(theme: str) -> dict[str, Any]:
    pal = PALETTES[theme]
    master_path = ART_THEMES_ROOT / theme / "ui" / "portrait" / "masters" / "battle_hud_master_approved.png"
    master = np.array(Image.open(master_path).convert("RGBA"))
    mh, mw = master.shape[:2]
    assert (mw, mh) == (1080, 1920), f"Expected 1080x1920 portrait HUD, got {mw}x{mh}"

    out_dir = CLIENT_THEMES_RES / theme / "ui" / "portrait" / "battle_hud"
    slices_dir = out_dir / "slices"
    qa_dir = ART_THEMES_ROOT / theme / "ui" / "portrait" / "qa"
    slices_dir.mkdir(parents=True, exist_ok=True)
    qa_dir.mkdir(parents=True, exist_ok=True)

    boxes = connected_boxes(master[:, :, 3] > 16, min_pixels=400, step=1)
    wave_r = best_box_near(boxes, 520, 118, 400, 44, 820, 110, (210, 84, 620, 68))
    call_r = best_box_near(boxes, 520, 188, 400, 36, 820, 96, (190, 160, 660, 54))
    stat_r = best_box_near(boxes, 276, 296, 360, 96, 560, 190, (28, 228, 496, 136))
    rel0_r = best_box_near(boxes, 70, 412, 54, 54, 120, 120, (32, 374, 76, 76))
    rel1_r = best_box_near(boxes, 156, 412, 54, 54, 120, 120, (118, 374, 76, 76))
    rel2_r = best_box_near(boxes, 242, 412, 54, 54, 120, 120, (204, 374, 76, 76))
    rel3_r = best_box_near(boxes, 328, 412, 54, 54, 120, 120, (290, 374, 76, 76))
    rec_r  = best_box_near(boxes, 678, 262, 160, 40, 300, 90, (560, 232, 236, 60))
    ext_r  = best_box_near(boxes, 928, 262, 160, 40, 300, 90, (808, 232, 240, 60))
    aud_r  = best_box_near(boxes, 636, 328, 100, 36, 220, 80, (560, 302, 154, 52))
    shk_r  = best_box_near(boxes, 802, 328, 100, 36, 220, 80, (726, 302, 154, 52))
    set_r  = best_box_near(boxes, 968, 328, 90, 36, 220, 80, (892, 302, 156, 52))
    joy_r  = best_box_near(boxes, 176, 1696, 160, 160, 340, 340, (52, 1572, 248, 248))
    idl_r  = best_box_near(boxes, 704, 1520, 140, 36, 280, 84, (596, 1492, 216, 56))
    fus_r  = best_box_near(boxes, 934, 1520, 140, 36, 280, 84, (826, 1492, 218, 56))
    sk0_r  = best_box_near(boxes, 485, 1748, 76, 76, 150, 150, (432, 1694, 106, 106))
    sk1_r  = best_box_near(boxes, 603, 1748, 76, 76, 150, 150, (550, 1694, 106, 106))
    sk2_r  = best_box_near(boxes, 721, 1748, 76, 76, 150, 150, (668, 1694, 106, 106))
    sk3_r  = best_box_near(boxes, 839, 1748, 76, 76, 150, 150, (786, 1694, 106, 106))
    ult_r  = best_box_near(boxes, 972, 1734, 118, 118, 220, 220, (898, 1660, 148, 148))

    # Exact ruler-calibrated interior sub-rects of status_card (28, 228, 496, 136)
    sx, sy, sw, sh = stat_r
    por_r  = (sx + 18, sy + 18, 92, 92)
    name_r = (sx + 124, sy + 20, sw - 166, 34)
    hp_r   = (sx + 124, sy + 62, sw - 166, 22)
    xp_r   = (sx + 124, sy + 92, sw - 166, 20)

    rects = {
        "wave_banner":    list(wave_r),
        "wave_text":      [wave_r[0] + 44, wave_r[1] + 8, max(80, wave_r[2] - 88), max(24, wave_r[3] - 16)],
        "callout_scroll": list(call_r),
        "callout_text":   [call_r[0] + 44, call_r[1] + 6, max(80, call_r[2] - 88), max(22, call_r[3] - 12)],
        "status_card":    list(stat_r),
        "portrait_slot":  list(por_r),
        "hero_name_text": list(name_r),
        "hp_bar_trough":  list(hp_r),
        "xp_bar_trough":  list(xp_r),
        "relic_0":        list(rel0_r),
        "relic_1":        list(rel1_r),
        "relic_2":        list(rel2_r),
        "relic_3":        list(rel3_r),
        "btn_reconnect":  list(rec_r),
        "btn_extract":    list(ext_r),
        "btn_audio":      list(aud_r),
        "btn_shake":      list(shk_r),
        "btn_settings":   list(set_r),
        "joystick_ring":  list(joy_r),
        "btn_auto_idle":  list(idl_r),
        "btn_fusion":     list(fus_r),
        "skill_0":        list(sk0_r),
        "skill_1":        list(sk1_r),
        "skill_2":        list(sk2_r),
        "skill_3":        list(sk3_r),
        "ultimate_slot":  list(ult_r),
    }

    slices_meta: dict[str, Any] = {}

    def save_hud_slice(slice_id: str, arr: np.ndarray) -> None:
        fname = f"portrait_battle_hud__{slice_id}.png"
        slices_meta[slice_id] = save_png(arr, slices_dir / fname)

    hp_fill = np.zeros((hp_r[3], hp_r[2], 4), dtype=np.uint8)
    hp_fill[:, :, :3] = np.array(pal["hp_fallback"], dtype=np.uint8)
    hp_fill[:, :, 3] = 255
    save_hud_slice("hp_bar_fill", hp_fill)

    xp_fill = np.zeros((xp_r[3], xp_r[2], 4), dtype=np.uint8)
    xp_fill[:, :, :3] = np.array(pal["xp_fallback"], dtype=np.uint8)
    xp_fill[:, :, 3] = 255
    save_hud_slice("xp_bar_fill", xp_fill)

    sc_raw = master[sy : sy + sh, sx : sx + sw].copy()
    # Completely erase name ribbon text (`青云道童 · Lv.12`) using light quantile filter + infill HP/XP troughs
    sc_clean = clear_surface_quantile(sc_raw, (118, 16, sw - 154, 42), box_pad=(6, 4, 8, 4), surface="light")
    sc_clean = infill_rect_smooth(sc_clean, (hp_r[0] - sx, hp_r[1] - sy, hp_r[2], hp_r[3]), fill_rgb=pal["trough_rgb"], feather=2)
    sc_clean = infill_rect_smooth(sc_clean, (xp_r[0] - sx, xp_r[1] - sy, xp_r[2], xp_r[3]), fill_rgb=pal["trough_rgb"], feather=2)
    sc_clean[:, :114] = sc_raw[:, :114]
    save_hud_slice("status_card", sc_clean)

    for sname, r_box, side_lock, surf in [("wave_banner", wave_r, 48, "dark"), ("callout_scroll", call_r, 46, "light")]:
        bx, by, bw, bh = r_box
        braw = master[by : by + bh, bx : bx + bw].copy()
        bcl = clear_surface_quantile(braw, (side_lock, 6, max(20, bw - 2 * side_lock), max(12, bh - 12)), box_pad=(4, 3, 4, 3), surface=surf)
        bcl[:, :side_lock] = braw[:, :side_lock]
        bcl[:, bw - side_lock :] = braw[:, bw - side_lock :]
        save_hud_slice(sname, bcl)

    for sname, r_box, surf in [
        ("btn_reconnect", rec_r, "light"),
        ("btn_extract", ext_r, "dark" if theme != "native" else "light"),
        ("btn_audio", aud_r, "light"),
        ("btn_shake", shk_r, "light"),
        ("btn_settings", set_r, "light"),
        ("btn_auto_idle", idl_r, "auto"),
        ("btn_fusion", fus_r, "auto"),
    ]:
        bx, by, bw, bh = r_box
        braw = master[by : by + bh, bx : bx + bw].copy()
        save_hud_slice(sname, clear_surface_quantile(braw, (0, 0, bw, bh), box_pad=(18, 8, 18, 8), surface=surf))

    for sname, r_box in [
        ("relic_slot", rel0_r),
        ("joystick_ring", joy_r),
        ("skill_slot", sk0_r),
        ("ultimate_slot", ult_r),
    ]:
        bx, by, bw, bh = r_box
        save_hud_slice(sname, master[by : by + bh, bx : bx + bw].copy())

    shell = np.zeros_like(master)
    for rk, sid in [
        ("wave_banner", "wave_banner"),
        ("callout_scroll", "callout_scroll"),
        ("status_card", "status_card"),
        ("relic_0", "relic_slot"),
        ("relic_1", "relic_slot"),
        ("relic_2", "relic_slot"),
        ("relic_3", "relic_slot"),
        ("btn_reconnect", "btn_reconnect"),
        ("btn_extract", "btn_extract"),
        ("btn_audio", "btn_audio"),
        ("btn_shake", "btn_shake"),
        ("btn_settings", "btn_settings"),
        ("joystick_ring", "joystick_ring"),
        ("btn_auto_idle", "btn_auto_idle"),
        ("btn_fusion", "btn_fusion"),
        ("skill_0", "skill_slot"),
        ("skill_1", "skill_slot"),
        ("skill_2", "skill_slot"),
        ("skill_3", "skill_slot"),
        ("ultimate_slot", "ultimate_slot"),
    ]:
        im = np.array(Image.open(slices_dir / f"portrait_battle_hud__{sid}.png").convert("RGBA"))
        rx, ry = rects[rk][0], rects[rk][1]
        shell[ry : ry + im.shape[0], rx : rx + im.shape[1]] = im

    static_masks = {
        "joystickCompass": joy_r,
        "relicSlot0": rel0_r,
        "skillSlot0": sk0_r,
        "ultimateMedallion": ult_r,
        "statusPortraitLeft": (sx, sy, 112, sh),
    }
    diffs = lock_and_verify_static_masks(shell, master, static_masks)
    shell_meta = save_png(shell, out_dir / "shell_empty.png")

    layout = enrich_layout_with_anchors({
        "theme": theme,
        "screen": "battle_hud",
        "masterWidth": mw,
        "masterHeight": mh,
        "masterFile": f"yifuzhenwanyao-art/themes/{theme}/ui/portrait/masters/battle_hud_master_approved.png",
        "masterSha256": sha256_file(master_path),
        "shellResource": f"Themes/{theme}/ui/portrait/battle_hud/shell_empty",
        "shellSha256": shell_meta["sha256"],
        "staticLockDiffMax": diffs,
        "rects": rects,
        "slices": slices_meta,
    }, "portrait")
    save_layout_json(layout, out_dir / "layout.portrait.json")
    (ART_THEMES_ROOT / theme / "ui" / "portrait" / "battle_hud.layout.portrait.json").write_text(
        json.dumps(layout, ensure_ascii=False, indent=2) + "\n", encoding="utf-8", newline="\n"
    )

    qa = Image.new("RGBA", (mw, mh), (186, 196, 182, 255))
    gnd = (DAO_ART_DIR / "env_battle_ground_01.png") if theme == "dao_q" else (CLIENT_THEMES_RES / theme / "map" / "env_battle_ground_01.png")
    if gnd.exists():
        tile = Image.open(gnd).convert("RGBA").resize((540, 540), Image.Resampling.LANCZOS)
        for ty in range(0, mh, 540):
            for tx in range(0, mw, 540):
                qa.alpha_composite(tile, dest=(tx, ty))
    hero_sp = (DAO_ART_DIR / "original-base__hero_daotong.png") if theme == "dao_q" else (CLIENT_THEMES_RES / theme / "actors" / "hero_main.png")
    paste_fit(qa, hero_sp, (440, 860, 200, 220), pad=0)
    qa.alpha_composite(Image.open(out_dir / "shell_empty.png").convert("RGBA"))
    qa.alpha_composite(Image.fromarray(hp_fill), dest=(hp_r[0], hp_r[1]))
    qa.alpha_composite(Image.fromarray(xp_fill[:, : int(xp_r[2] * 0.65)]), dest=(xp_r[0], xp_r[1]))
    paste_fit(qa, hero_sp, tuple(por_r), pad=8)
    for rk, icon in [("skill_0", "abilities__icon_sword.png"), ("skill_1", "abilities__icon_gourd.png"), ("skill_2", "abilities__icon_thunder.png"), ("skill_3", "abilities__ability_molotov.png"), ("ultimate_slot", "abilities__icon_sword.png")]:
        paste_fit(qa, DAO_ART_DIR / icon, tuple(rects[rk]), pad=18)
    draw_text(qa, tuple(rects["wave_text"]), "第 1 波 · 02:35 · 击破 36", 22, pal["cream"], pal["dark_ol"], 2)
    draw_text(qa, tuple(rects["callout_text"]), "五行合鸣 · 全队道法威能提升", 18, pal["ink"])
    draw_text(qa, tuple(name_r), "青云道童 · Lv.12", 19, pal["ink"], align="left", pad_left=4)
    draw_text(qa, tuple(hp_r), "气血 132 / 132", 15, pal["cream"], pal["dark_ol"], 1)
    draw_text(qa, tuple(xp_r), "修为 260 / 400", 14, pal["cream"], pal["dark_ol"], 1)
    draw_text(qa, tuple(rec_r), "断线重连", 20, pal["ink"])
    draw_text(qa, tuple(ext_r), "撤离结算", 21, pal["cta_fill"], pal["cta_ol"], 2)
    draw_text(qa, tuple(aud_r), "音效:开", 17, pal["ink"])
    draw_text(qa, tuple(shk_r), "震屏:开", 17, pal["ink"])
    draw_text(qa, tuple(set_r), "设置", 17, pal["ink"])
    draw_text(qa, tuple(idl_r), "放置挂机:关", 18, pal["ink"])
    draw_text(qa, tuple(fus_r), "★天罡合击(F)", 18, pal["cta_fill"], pal["cta_ol"], 1)
    qa.save(qa_dir / "battle_hud_portrait_qa_composite.png", format="PNG")
    print(f"[PORTRAIT/{theme}] BATTLE_HUD_OK 1080x1920 static_max_diff={max(diffs.values())}")
    return layout


def slice_portrait_upgrade(theme: str) -> dict[str, Any]:
    pal = PALETTES[theme]
    spec = PORTRAIT_UPGRADE_SPECS[theme]
    master_path = ART_THEMES_ROOT / theme / "ui" / "portrait" / "masters" / "upgrade_master_approved.png"
    master = np.array(Image.open(master_path).convert("RGBA"))
    mh, mw = master.shape[:2]
    assert (mw, mh) == (960, 1568), f"Expected 960x1568 portrait upgrade, got {mw}x{mh}"

    out_dir = CLIENT_THEMES_RES / theme / "ui" / "portrait" / "upgrade"
    slices_dir = out_dir / "slices"
    qa_dir = ART_THEMES_ROOT / theme / "ui" / "portrait" / "qa"
    slices_dir.mkdir(parents=True, exist_ok=True)
    qa_dir.mkdir(parents=True, exist_ok=True)

    shell = master.copy()
    t_rect, t_pad = spec["title_clear"]
    shell = clear_surface_quantile(shell, t_rect, box_pad=t_pad, surface="dark")
    shell = clear_surface_quantile(shell, spec["sub_clear"], box_pad=(10, 4, 10, 4), surface="light")

    rects: dict[str, Any] = {
        "titleText":    spec["title_rect"],
        "subtitleText": spec["sub_rect"],
        "btn_reroll":   spec["btn_reroll"],
        "btn_skip":     spec["btn_skip"],
    }

    for i, cspec in enumerate(spec["cards"]):
        tx, ty, tw, th = cspec["txt_clear"]
        # Quantile light-surface clear strictly inside card paper (never samples green/gold card frames!)
        shell = clear_surface_quantile(shell, (tx, ty, tw, th), box_pad=(4, 4, 4, 4), surface="light")
        bx, by, bw, bh = cspec["btn"]
        shell = clear_surface_quantile(shell, (bx, by, bw, bh), box_pad=(18, 12, 18, 12), surface="dark")

        rects[f"card_{i}"] = cspec["card"]
        rects[f"card_{i}_icon"] = cspec["icon"]
        rects[f"card_{i}_title"] = [tx + 6, ty + 6, tw - 12, 48]
        rects[f"card_{i}_level"] = [tx + 6, ty + 60, tw - 12, 36]
        rects[f"card_{i}_desc"] = [tx + 6, ty + 104, tw - 12, th - 110]
        rects[f"card_{i}_btn"] = [bx + 10, by + 10, bw - 20, bh - 20]

    slices_meta: dict[str, Any] = {}
    for bname in ("btn_reroll", "btn_skip"):
        r = tuple(rects[bname])
        cl = clear_surface_quantile(master, r, box_pad=(24, 12, 24, 12), surface="light")
        cut = cut_control_with_inset(cl, r, solid_inset=(24, 14, r[2] - 48, r[3] - 28), tol=24.0)
        slices_meta[bname] = save_png(cut, slices_dir / f"portrait_upgrade__{bname}.png")
        shell = clear_surface_quantile(shell, r, box_pad=(24, 12, 24, 12), surface="light")

    ic0 = spec["cards"][0]["icon"]
    static_masks = {
        "topCrest": spec["top_crest_mask"],
        "leftOuterBorder": (16, 220, 74, 1080),
        "rightOuterBorder": (870, 220, 74, 1080),
        "card0IconRing": (ic0[0] + 6, ic0[1] + 6, ic0[2] - 12, ic0[3] - 12),
        "bottomArtRim": spec["bottom_rim_mask"],
    }
    diffs = lock_and_verify_static_masks(shell, master, static_masks)
    shell_meta = save_png(shell, out_dir / "shell_empty.png")

    layout = enrich_layout_with_anchors({
        "theme": theme,
        "screen": "upgrade",
        "masterWidth": mw,
        "masterHeight": mh,
        "modalBackdropAlpha": 0.85,
        "masterFile": f"yifuzhenwanyao-art/themes/{theme}/ui/portrait/masters/upgrade_master_approved.png",
        "masterSha256": sha256_file(master_path),
        "shellResource": f"Themes/{theme}/ui/portrait/upgrade/shell_empty",
        "shellSha256": shell_meta["sha256"],
        "staticLockDiffMax": diffs,
        "rects": rects,
        "slices": slices_meta,
    }, "portrait")
    save_layout_json(layout, out_dir / "layout.portrait.json")
    (ART_THEMES_ROOT / theme / "ui" / "portrait" / "upgrade.layout.portrait.json").write_text(
        json.dumps(layout, ensure_ascii=False, indent=2) + "\n", encoding="utf-8", newline="\n"
    )

    qa = Image.new("RGBA", (1080, 1920), (14, 22, 24, 255))
    s_im = Image.open(out_dir / "shell_empty.png").convert("RGBA")
    draw_text(s_im, tuple(rects["titleText"]), "道法精进", 44, pal["cream"], pal["dark_ol"], 2)
    draw_text(s_im, tuple(rects["subtitleText"]), "修为突破 · 团队等级 Lv.3（选卡已暂停妖魔）", 21, pal["ink"])
    for i, (ic, t, lv, d) in enumerate([
        ("abilities__icon_sword.png", "飞剑诀", "Lv.2 → Lv.3", "剑气更盛，自动追踪最近妖魔"),
        ("abilities__icon_protection.png", "护身金光", "新心法 · Lv.1", "凝聚护体罡气，气血上限提升"),
        ("abilities__icon_gourd.png", "青囊灵葫", "新道法 · Lv.1", "抛洒灵露护佑队友并击伤妖魔"),
    ]):
        paste_fit(s_im, DAO_ART_DIR / ic, tuple(rects[f"card_{i}_icon"]), pad=10)
        draw_text(s_im, tuple(rects[f"card_{i}_title"]), t, 31, pal["accent_ink"], align="left", pad_left=4)
        draw_text(s_im, tuple(rects[f"card_{i}_level"]), lv, 20, pal["amber_ink"], align="left", pad_left=4)
        draw_text(s_im, tuple(rects[f"card_{i}_desc"]), d, 19, pal["ink"], align="left", pad_left=4)
        draw_text(s_im, tuple(rects[f"card_{i}_btn"]), "选定此法", 24, pal["cream"], pal["dark_ol"], 2)
    draw_text(s_im, tuple(rects["btn_reroll"]), "免费重随（剩2次）", 23, pal["ink"])
    draw_text(s_im, tuple(rects["btn_skip"]), "跳过（回血+经验）", 23, pal["ink"])
    qa.alpha_composite(s_im, dest=((1080 - mw) // 2, (1920 - mh) // 2))
    qa.save(qa_dir / "upgrade_portrait_qa_composite.png", format="PNG")
    print(f"[PORTRAIT/{theme}] UPGRADE_OK 960x1568 static_max_diff={max(diffs.values())}")
    return layout


def slice_portrait_settlement(theme: str) -> dict[str, Any]:
    pal = PALETTES[theme]
    spec = PORTRAIT_SETTLEMENT_SPECS[theme]
    master_path = ART_THEMES_ROOT / theme / "ui" / "portrait" / "masters" / "settlement_master_approved.png"
    master = np.array(Image.open(master_path).convert("RGBA"))
    mh, mw = master.shape[:2]
    assert (mw, mh) == (960, 1568), f"Expected 960x1568 portrait settlement, got {mw}x{mh}"

    out_dir = CLIENT_THEMES_RES / theme / "ui" / "portrait" / "settlement"
    slices_dir = out_dir / "slices"
    qa_dir = ART_THEMES_ROOT / theme / "ui" / "portrait" / "qa"
    slices_dir.mkdir(parents=True, exist_ok=True)
    qa_dir.mkdir(parents=True, exist_ok=True)

    shell = master.copy()
    t_rect, t_pad = spec["title_clear"]
    shell = clear_surface_quantile(shell, t_rect, box_pad=t_pad, surface="dark")

    ky, kh, kw_in = spec["kpi_clear_y"]
    for kx in spec["kpi_xs"]:
        shell = clear_surface_quantile(shell, (kx + 18, ky, kw_in, kh), box_pad=(4, 4, 4, 4), surface="light")

    shell = clear_surface_quantile(shell, spec["hero_clear"], box_pad=(4, 4, 4, 4), surface="light")
    p_rect, p_pad = spec["pass_clear"]
    shell = clear_surface_quantile(shell, p_rect, box_pad=p_pad, surface="dark")

    rects: dict[str, Any] = {
        "titleText":    spec["title_rect"],
        "closeHit":     spec["close_rect"],
        "heroAlcove":   spec["hero_alcove"],
        "heroCaption":  spec["hero_caption"],
        "btn_bookmark": spec["btn_bookmark"],
        "squadContent": spec["squad_content"],
        "passLabel":    spec["pass_label"],
        "btn_pass_cta": spec["btn_pass_cta"],
        "btn_ad":       spec["btn_ad"],
        "btn_lobby":    spec["btn_lobby"],
        "btn_adfree":   spec["btn_adfree"],
    }
    for i, kx in enumerate(spec["kpi_xs"]):
        rects[f"kpi_{i}_label"] = [kx + 12, spec["kpi_lbl_y"], spec["kpi_w"] - 24, 36]
        rects[f"kpi_{i}_value"] = [kx + 12, spec["kpi_val_y"], spec["kpi_w"] - 24, 44]

    slices_meta: dict[str, Any] = {}
    btn_surfs = {
        "btn_bookmark": "light",
        "btn_pass_cta": "dark" if theme != "native" else "light",
        "btn_ad": "light",
        "btn_lobby": "dark" if theme != "native" else "light",
        "btn_adfree": "light",
    }
    for bname, bsurf in btn_surfs.items():
        r = tuple(rects[bname])
        cl = clear_surface_quantile(master, r, box_pad=(20, 12, 20, 12), surface=bsurf)
        cut = cut_control_with_inset(cl, r, solid_inset=(20, 12, r[2] - 40, r[3] - 24), tol=24.0)
        slices_meta[bname] = save_png(cut, slices_dir / f"portrait_settlement__{bname}.png")
        shell = clear_surface_quantile(shell, r, box_pad=(20, 12, 20, 12), surface=bsurf)

    ha = spec["hero_alcove"]
    cl_r = spec["close_rect"]
    sq = spec["squad_content"]
    static_masks = {
        "topCrest": spec["top_crest_mask"],
        "closeClasp": (cl_r[0], cl_r[1], cl_r[2], cl_r[3]),
        "heroPortraitRing": (ha[0] + 6, ha[1] + 6, ha[2] - 12, ha[3] - 12),
        "squadTrayCenter": (sq[0] + 8, sq[1] + 8, sq[2] - 16, sq[3] - 16),
        "bottomArtRim": spec["bottom_rim_mask"],
    }
    diffs = lock_and_verify_static_masks(shell, master, static_masks)
    shell_meta = save_png(shell, out_dir / "shell_empty.png")

    layout = enrich_layout_with_anchors({
        "theme": theme,
        "screen": "settlement",
        "masterWidth": mw,
        "masterHeight": mh,
        "modalBackdropAlpha": 0.85,
        "masterFile": f"yifuzhenwanyao-art/themes/{theme}/ui/portrait/masters/settlement_master_approved.png",
        "masterSha256": sha256_file(master_path),
        "shellResource": f"Themes/{theme}/ui/portrait/settlement/shell_empty",
        "shellSha256": shell_meta["sha256"],
        "staticLockDiffMax": diffs,
        "rects": rects,
        "slices": slices_meta,
    }, "portrait")
    save_layout_json(layout, out_dir / "layout.portrait.json")
    (ART_THEMES_ROOT / theme / "ui" / "portrait" / "settlement.layout.portrait.json").write_text(
        json.dumps(layout, ensure_ascii=False, indent=2) + "\n", encoding="utf-8", newline="\n"
    )

    qa = Image.new("RGBA", (1080, 1920), (14, 22, 24, 255))
    s_im = Image.open(out_dir / "shell_empty.png").convert("RGBA")
    hero_sp = (DAO_ART_DIR / "original-base__hero_daotong.png") if theme == "dao_q" else (CLIENT_THEMES_RES / theme / "actors" / "hero_main.png")
    paste_fit(s_im, hero_sp, tuple(rects["heroAlcove"]), pad=8)
    draw_text(s_im, tuple(rects["titleText"]), "镇妖告捷", 44, pal["cream"], pal["dark_ol"], 2)
    for i, (kl, kv) in enumerate([("游历用时", "01:28"), ("推进波次", "第8波"), ("击破妖魔", "268"), ("本局灵币", "+180")]):
        draw_text(s_im, tuple(rects[f"kpi_{i}_label"]), kl, 19, pal["muted"])
        draw_text(s_im, tuple(rects[f"kpi_{i}_value"]), kv, 27, pal["accent_ink"] if i < 3 else pal["amber_ink"])
    draw_text(s_im, tuple(rects["heroCaption"]), "青云道童 · 90秒极速高潮", 21, pal["ink"], align="left", pad_left=4)
    draw_text(s_im, (rects["heroCaption"][0], rects["heroCaption"][1] + 42, 320, 36), "挑衅码 YF8K9Q · 同图再战", 18, pal["accent_ink"], align="left", pad_left=4)
    draw_text(s_im, tuple(rects["btn_bookmark"]), "收藏战绩", 21, pal["ink"])
    draw_text(s_im, (sq[0] + 20, sq[1] + 32, sq[2] - 40, 44), "★ [MVP] 青云道友 · 击杀 268 · 战令 +120 · 灵币 +180", 20, pal["ink"], align="left", pad_left=8)
    draw_text(s_im, (sq[0] + 20, sq[1] + 92, sq[2] - 40, 40), "道法伤害占比：万剑归宗 52% ｜ 掌心雷 29% ｜ 天罡合击 19%", 18, pal["accent_ink"], align="left", pad_left=8)
    draw_text(s_im, tuple(rects["passLabel"]), "永不过期战令 · +120 经验 (120/920 · 永不清零)", 19, pal["cream"], pal["dark_ol"], 1, align="left", pad_left=4)
    draw_text(s_im, tuple(rects["btn_pass_cta"]), "前往领战令", 22, pal["cta_fill"], pal["cta_ol"], 2)
    draw_text(s_im, tuple(rects["btn_ad"]), "免广直领+40", 20, pal["ink"])
    draw_text(s_im, tuple(rects["btn_lobby"]), "返回大厅", 28, pal["cta_fill"], pal["cta_ol"], 2)
    draw_text(s_im, tuple(rects["btn_adfree"]), "同码再战", 22, pal["ink"])
    qa.alpha_composite(s_im, dest=((1080 - mw) // 2, (1920 - mh) // 2))
    qa.save(qa_dir / "settlement_portrait_qa_composite.png", format="PNG")
    print(f"[PORTRAIT/{theme}] SETTLEMENT_OK 960x1568 static_max_diff={max(diffs.values())}")
    return layout


def slice_portrait_modal_shell_and_secondary(theme: str) -> dict[str, Any]:
    pal = PALETTES[theme]
    spec = PORTRAIT_MODAL_SPECS[theme]
    master_path = ART_THEMES_ROOT / theme / "ui" / "portrait" / "masters" / "modal_shell_master_approved.png"
    master = np.array(Image.open(master_path).convert("RGBA"))
    mh, mw = master.shape[:2]
    assert (mw, mh) == (960, 1568), f"Expected 960x1568 portrait modal_shell, got {mw}x{mh}"

    out_dir = CLIENT_THEMES_RES / theme / "ui" / "portrait" / "modal_shell"
    slices_dir = out_dir / "slices"
    qa_dir = ART_THEMES_ROOT / theme / "ui" / "portrait" / "qa"
    slices_dir.mkdir(parents=True, exist_ok=True)
    qa_dir.mkdir(parents=True, exist_ok=True)

    rects = {
        "titleText":    spec["title_rect"],
        "closeHit":     spec["close_rect"],
        "tab_0":        spec["tabs"][0],
        "tab_1":        spec["tabs"][1],
        "tab_2":        spec["tabs"][2],
        "inner_card":   spec["inner_card"],
        "btn_bottom_0": spec["btns"][0],
        "btn_bottom_1": spec["btns"][1],
        "btn_bottom_2": spec["btns"][2],
    }

    slices_meta: dict[str, Any] = {}
    for sname, r_key, border, surf in [
        ("tab_selected", "tab_0", (32, 16, 32, 16), "dark"),
        ("tab_normal", "tab_1", (32, 16, 32, 16), "light"),
        ("btn_secondary_ivory", "btn_bottom_0", (32, 18, 32, 18), "light"),
        ("btn_primary_vermilion", "btn_bottom_2", (32, 18, 32, 18), spec["btn2_surface"]),
    ]:
        r = tuple(rects[r_key])
        cl = clear_surface_quantile(master, r, box_pad=(24, 14, 24, 14), surface=surf)
        cut = cut_control_with_inset(cl, r, solid_inset=(24, 14, r[2] - 48, r[3] - 28), tol=24.0)
        slices_meta[sname] = save_png(cut, slices_dir / f"portrait_modal_shell__{sname}.png", border=border)

    icx, icy, icw, ich = rects["inner_card"]
    ic_clean = master[icy : icy + ich, icx : icx + icw].copy()
    card_paper_rgb = tuple(int(v) for v in np.median(ic_clean[520:640, 140 : icw - 140, :3].reshape(-1, 3), axis=0))
    ic_clean = infill_rect_smooth(ic_clean, (30, 36, icw - 60, 500), fill_rgb=card_paper_rgb, feather=8)
    ic_cut = cut_control_with_inset(ic_clean, (0, 0, icw, ich), solid_inset=(20, 20, icw - 40, ich - 40), tol=20.0)
    slices_meta["inner_card"] = save_png(ic_cut, slices_dir / "portrait_modal_shell__inner_card.png", border=(32, 32, 32, 32))

    shell = master.copy()
    t_rect, t_pad = spec["title_clear"]
    shell = clear_surface_quantile(shell, t_rect, box_pad=t_pad, surface="dark")
    bg_sample = tuple(int(v) for v in np.median(master[780:880, 220:740, :3].reshape(-1, 3), axis=0))
    shell = infill_rect_smooth(shell, (70, 150, 820, 1222), fill_rgb=bg_sample, feather=6)

    cl_r = spec["close_rect"]
    static_masks = {
        "topCrest": spec["top_crest_mask"],
        "closeClasp": (cl_r[0], cl_r[1], cl_r[2], cl_r[3]),
        "leftOuterBorder": (16, 180, 50, 1180),
        "rightOuterBorder": (894, 180, 50, 1180),
        "bottomArtRim": (60, 1384, 840, 162),
    }
    diffs = lock_and_verify_static_masks(shell, master, static_masks)
    shell_meta = save_png(shell, out_dir / "shell_empty.png")

    base_layout = enrich_layout_with_anchors({
        "theme": theme,
        "screen": "modal_shell",
        "masterWidth": mw,
        "masterHeight": mh,
        "modalBackdropAlpha": 0.85,
        "masterFile": f"yifuzhenwanyao-art/themes/{theme}/ui/portrait/masters/modal_shell_master_approved.png",
        "masterSha256": sha256_file(master_path),
        "shellResource": f"Themes/{theme}/ui/portrait/modal_shell/shell_empty",
        "shellSha256": shell_meta["sha256"],
        "staticLockDiffMax": diffs,
        "rects": rects,
        "slices": slices_meta,
    }, "portrait")
    save_layout_json(base_layout, out_dir / "layout.portrait.json")
    (ART_THEMES_ROOT / theme / "ui" / "portrait" / "modal_shell.layout.portrait.json").write_text(
        json.dumps(base_layout, ensure_ascii=False, indent=2) + "\n", encoding="utf-8", newline="\n"
    )

    for sec in ("character", "bestiary", "shop", "pause"):
        sec_lay = dict(base_layout)
        sec_lay["screen"] = sec
        sec_lay = enrich_layout_with_anchors(sec_lay, "portrait")
        save_layout_json(sec_lay, CLIENT_THEMES_RES / theme / "ui" / "portrait" / sec / "layout.portrait.json")

    qa = Image.new("RGBA", (1080, 1920), (14, 22, 24, 255))
    s_im = Image.open(out_dir / "shell_empty.png").convert("RGBA")
    s_im.alpha_composite(Image.open(slices_dir / "portrait_modal_shell__tab_selected.png").convert("RGBA"), dest=tuple(rects["tab_0"][:2]))
    s_im.alpha_composite(Image.open(slices_dir / "portrait_modal_shell__tab_normal.png").convert("RGBA"), dest=tuple(rects["tab_1"][:2]))
    s_im.alpha_composite(Image.open(slices_dir / "portrait_modal_shell__tab_normal.png").convert("RGBA"), dest=tuple(rects["tab_2"][:2]))
    s_im.alpha_composite(Image.open(slices_dir / "portrait_modal_shell__inner_card.png").convert("RGBA"), dest=tuple(rects["inner_card"][:2]))
    s_im.alpha_composite(Image.open(slices_dir / "portrait_modal_shell__btn_secondary_ivory.png").convert("RGBA"), dest=tuple(rects["btn_bottom_0"][:2]))
    s_im.alpha_composite(Image.open(slices_dir / "portrait_modal_shell__btn_secondary_ivory.png").convert("RGBA"), dest=tuple(rects["btn_bottom_1"][:2]))
    s_im.alpha_composite(Image.open(slices_dir / "portrait_modal_shell__btn_primary_vermilion.png").convert("RGBA"), dest=tuple(rects["btn_bottom_2"][:2]))
    draw_text(s_im, tuple(rects["titleText"]), "系统设置", 44, pal["cream"], pal["dark_ol"], 2)
    draw_text(s_im, tuple(rects["tab_0"]), "声音", 25, pal["cream"], pal["dark_ol"], 2)
    draw_text(s_im, tuple(rects["tab_1"]), "画面", 25, pal["ink"])
    draw_text(s_im, tuple(rects["tab_2"]), "操作", 25, pal["ink"])
    draw_text(s_im, (124, 340, 712, 54), "一端三风格画风：点击秒切（同服互通 · 0数值加成）", 23, pal["accent_ink"], align="left", pad_left=8)
    draw_text(s_im, (124, 430, 712, 54), "重温 45 秒零说教互动新手引导", 23, pal["amber_ink"], align="left", pad_left=8)
    draw_text(s_im, tuple(rects["btn_bottom_0"]), "一键静音", 24, pal["ink"])
    draw_text(s_im, tuple(rects["btn_bottom_1"]), "恢复默认", 24, pal["ink"])
    draw_text(s_im, tuple(rects["btn_bottom_2"]), "保存设置", 26, pal["cta_fill"], pal["cta_ol"], 2)
    qa.alpha_composite(s_im, dest=((1080 - mw) // 2, (1920 - mh) // 2))
    qa.save(qa_dir / "modal_shell_portrait_qa_composite.png", format="PNG")
    print(f"[PORTRAIT/{theme}] MODAL_SHELL_OK 960x1568 static_max_diff={max(diffs.values())}")
    return base_layout


def update_review_html_with_portrait() -> Path:
    html_path = ART_THEMES_ROOT / "three-themes-review.html"
    rows = []
    for scr, title in [
        ("lobby", "横屏独立版式 · 山门主界面 (1920×1080)"),
        ("battle_hud", "横屏独立版式 · 透明中空战斗 HUD (1920×1080)"),
        ("upgrade", "横屏独立版式 · 道法精进三卡并列 (1680×944)"),
        ("settlement", "横屏独立版式 · 对局结算与挑衅码 (1680×944)"),
        ("modal_shell", "横屏独立版式 · 通用精装弹窗母壳 (1680×944)"),
    ]:
        rows.append(
            f"<h2>{title}</h2><div class='grid'>"
            f"<div class='card'><h3>dao_q · 横屏</h3><img src='../commercial-1to1/qa/{scr}_qa_composite.png'/></div>"
            f"<div class='card'><h3>coc_cartoon · 横屏</h3><img src='coc_cartoon/qa/{scr}_qa_composite.png'/></div>"
            f"<div class='card'><h3>native · 横屏</h3><img src='native/qa/{scr}_qa_composite.png'/></div>"
            f"</div>"
        )
    for scr, title in [
        ("lobby", "竖屏独立版式 · 单手山门主界面 (1080×1920)"),
        ("battle_hud", "竖屏独立版式 · 胶囊避让单手战斗 HUD (1080×1920)"),
        ("upgrade", "竖屏独立版式 · 三层横幅叠栈升级弹窗 (960×1568)"),
        ("settlement", "竖屏独立版式 · 竖向对局结算与挑衅码 (960×1568)"),
        ("modal_shell", "竖屏独立版式 · 竖向通用精装弹窗母壳 (960×1568)"),
    ]:
        rows.append(
            f"<h2>{title}</h2><div class='grid'>"
            f"<div class='card'><h3>dao_q · 竖屏</h3><img src='dao_q/ui/portrait/qa/{scr}_portrait_qa_composite.png'/></div>"
            f"<div class='card'><h3>coc_cartoon · 竖屏</h3><img src='coc_cartoon/ui/portrait/qa/{scr}_portrait_qa_composite.png'/></div>"
            f"<div class='card'><h3>native · 竖屏</h3><img src='native/ui/portrait/qa/{scr}_portrait_qa_composite.png'/></div>"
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
        "<title>《一符镇万妖》一端三风格 × 横竖屏双独立 1:1 同源 UI 与骨骼审片台</title>"
        "<style>body{font-family:sans-serif;background:#131b1a;color:#f3efe2;margin:24px}"
        ".grid{display:grid;grid-template-columns:repeat(3,1fr);gap:16px;margin-bottom:28px}"
        ".card{background:#1d2826;padding:10px;border-radius:10px;border:1px solid #35504a}"
        "img{width:100%;height:auto;border-radius:6px;display:block}h2{border-left:4px solid #e6b85c;padding-left:10px}</style>"
        "</head><body><h1>《一符镇万妖》一端三风格 × 横屏/竖屏两套独立 1:1 同源 UI + Per-UI 显式锚点 + 2D 分层骨骼总览</h1>"
        + "\n".join(rows)
        + "</body></html>\n"
    )
    html_path.write_text(html, encoding="utf-8", newline="\n")
    return html_path


def main() -> int:
    for cs_rel in [
        "Assets/Scripts/Theme/YifuThemeManager.cs",
        "Assets/Scripts/Theme/YifuSkeletalRig2D.cs",
        "Assets/Scripts/Game/YifuInteractiveOnboarding.cs",
        "Assets/Scripts/Game/YifuMultiplayerGameController.DualOrientationAndFeatures.cs",
        "Assets/Editor/TripoLocalDetector.cs",
    ]:
        write_cs_meta(CLIENT_ROOT / cs_rel)

    land_cnt = build_landscape_explicit_anchor_manifests()
    print(f"=== Enriched {land_cnt} Landscape layouts with Per-UI Explicit Anchors ===")

    summary: dict[str, Any] = {"schema": "yifu-dual-orientation-3theme-1to1-v2.3", "portrait": {}}
    for theme in ("dao_q", "coc_cartoon", "native"):
        summary["portrait"][theme] = {
            "lobby": slice_portrait_lobby(theme),
            "battle_hud": slice_portrait_battle_hud(theme),
            "upgrade": slice_portrait_upgrade(theme),
            "settlement": slice_portrait_settlement(theme),
            "modal_shell": slice_portrait_modal_shell_and_secondary(theme),
        }

    out_manifest = ART_THEMES_ROOT / "dual_orientation_1to1_manifest.json"
    out_manifest.write_text(json.dumps(summary, ensure_ascii=False, indent=2) + "\n", encoding="utf-8", newline="\n")
    review_html = update_review_html_with_portrait()
    print(f"=== ALL 3 THEMES × LANDSCAPE & PORTRAIT SLICED 1:1 (static_max_diff == 0) -> {out_manifest.relative_to(ROOT).as_posix()} & {review_html.relative_to(ROOT).as_posix()} ===")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
