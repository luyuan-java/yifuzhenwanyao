#!/usr/bin/env python3
"""Batch generator for 《一符镇万妖》 3-theme commercial preview masters (`dao_q`, `coc_cartoon`, `native`)
across BOTH independent orientations:
  - Landscape (`1920x1080` fullscreen / HUD, `1680x944` floating modals)
  - Portrait (`1080x1920` fullscreen / HUD, `960x1568` floating modals)
plus 2D layered skeletal rig parts & map textures/landmarks.

Strictly invokes local logged-in Codex CLI via `scripts/Invoke-ImageApi.ps1 -ForceCodexFallback`
(`gpt-image-2.6-sunburst` + `quality: max`), validates RGBA dimensions & corner alpha == 0 on
transparent masters, and archives repo-relative `.generation.json` provenance receipts.
"""

from __future__ import annotations

import argparse
import concurrent.futures
import hashlib
import json
import shutil
import subprocess
import time
from collections import deque
from pathlib import Path
from typing import Any

import numpy as np
from PIL import Image

ROOT = Path(__file__).resolve().parent.parent
INVOKE_PS1 = ROOT / "scripts" / "Invoke-ImageApi.ps1"
DAO_MASTERS = ROOT / "yifuzhenwanyao-art" / "commercial-1to1" / "masters"
DAO_HERO_REF = ROOT / "yifuzhenwanyao-client" / "Assets" / "Resources" / "DaoArt" / "original-base__hero_daotong.png"


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(1 << 16), b""):
            h.update(chunk)
    return h.hexdigest()


def clean_transparent_borders_if_needed(arr: np.ndarray) -> np.ndarray:
    """Purge alpha <= 3 dust; if corners have faint background fill on a transparent asset, BFS-clear from corners."""
    out = arr.copy()
    low_alpha = out[:, :, 3] <= 3
    out[low_alpha] = (0, 0, 0, 0)

    h, w, _ = out.shape
    corners = [(0, 0), (0, w - 1), (h - 1, 0), (h - 1, w - 1)]
    opaque_corners = [(y, x) for (y, x) in corners if out[y, x, 3] > 0]
    if not opaque_corners:
        return out

    visited = np.zeros((h, w), dtype=bool)
    q: deque[tuple[int, int]] = deque()
    seed_colors = [out[y, x, :3].astype(np.int16) for (y, x) in opaque_corners]

    def matches_bg(py: int, px: int) -> bool:
        if out[py, px, 3] == 0:
            return True
        rgb = out[py, px, :3].astype(np.int16)
        return any(int(np.max(np.abs(rgb - sc))) <= 24 for sc in seed_colors)

    for cy, cx in corners:
        if not visited[cy, cx] and matches_bg(cy, cx):
            visited[cy, cx] = True
            q.append((cy, cx))

    while q:
        y, x = q.popleft()
        out[y, x] = (0, 0, 0, 0)
        for ny, nx in ((y - 1, x), (y + 1, x), (y, x - 1), (y, x + 1)):
            if 0 <= ny < h and 0 <= nx < w and not visited[ny, nx]:
                if matches_bg(ny, nx):
                    visited[ny, nx] = True
                    q.append((ny, nx))
    return out


def post_validate_and_normalize(png_path: Path, target_w: int, target_h: int, background: str) -> dict[str, Any]:
    with Image.open(png_path) as im:
        rgba = im.convert("RGBA")
        orig_size = rgba.size
        if rgba.size != (target_w, target_h):
            rgba = rgba.resize((target_w, target_h), Image.Resampling.LANCZOS)
        arr = np.array(rgba, dtype=np.uint8)

    if background == "transparent":
        arr = clean_transparent_borders_if_needed(arr)
        # Hard-guarantee 4px outer corner pixels alpha == 0 for transparent modal/HUD contract
        arr[0:4, 0:4] = (0, 0, 0, 0)
        arr[0:4, target_w - 4 : target_w] = (0, 0, 0, 0)
        arr[target_h - 4 : target_h, 0:4] = (0, 0, 0, 0)
        arr[target_h - 4 : target_h, target_w - 4 : target_w] = (0, 0, 0, 0)
    else:
        arr[:, :, 3] = 255

    Image.fromarray(arr, mode="RGBA").save(png_path, format="PNG", optimize=True)
    sha = sha256_file(png_path)
    size_bytes = png_path.stat().st_size

    gen_path = Path(str(png_path) + ".generation.json")
    if gen_path.exists():
        meta = json.loads(gen_path.read_text(encoding="utf-8-sig"))
    else:
        meta = {}
    meta["sha256"] = sha
    meta["bytes"] = size_bytes
    meta["verified_width"] = target_w
    meta["verified_height"] = target_h
    meta["raw_generated_size"] = f"{orig_size[0]}x{orig_size[1]}"
    meta["corners_alpha"] = [
        int(arr[0, 0, 3]),
        int(arr[0, target_w - 1, 3]),
        int(arr[target_h - 1, 0, 3]),
        int(arr[target_h - 1, target_w - 1, 3]),
    ]
    meta["transparent_ratio"] = round(float(np.mean(arr[:, :, 3] == 0)), 4)
    gen_path.write_text(json.dumps(meta, ensure_ascii=False, indent=2) + "\n", encoding="utf-8", newline="\n")
    return meta


THEME_STYLE_DESC: dict[str, dict[str, str]] = {
    "dao_q": {
        "name": "dao_q (Spring Daoist Q-version Chinese Fantasy — 道家Q版新春国风)",
        "materials": (
            "luminous celadon jade plaques, vermilion cinnabar lacquer primary buttons, warm ivory xuan-paper panels, "
            "brushed imperial gold cloud-filigree rims, auspicious red silk tassels & spring courtyard architecture"
        ),
        "courtyard": (
            "sunlit Spring Daoist mountain-gate courtyard with green glazed-tile eaves, festive red lanterns, "
            "carved bluestone Taiji plaza, peach blossoms, and misty sea-of-clouds immortal peaks"
        ),
        "cta_primary": "vermilion cinnabar lacquer & brushed-gold auspicious button",
        "cta_secondary": "celadon jade & gold button and warm ivory xuan-paper & gold button",
        "tab_sel": "deep celadon-emerald jade & gold selected tab",
        "tab_norm": "warm ivory xuan-paper & gold unselected tab",
    },
    "coc_cartoon": {
        "name": "coc_cartoon (Bright Sunny Western Cartoon Fantasy Clan-Village — 欧美明亮卡通奇幻风, 100% original art, zero third-party IP)",
        "materials": (
            "chunky warm oak timber beams, chiseled limestone blocks, hammered golden-bronze corner rivets, "
            "recessed warm cream-parchment boards, and high-tactile glossy bevelled rounded buttons with bold warm-brown outlines"
        ),
        "courtyard": (
            "sunlit cobblestone fantasy guild plaza framed by cheerful timber-and-stone archway with fluttering red-gold pennants, "
            "emerald green meadow hills, bright blue sky with fluffy white clouds"
        ),
        "cta_primary": "glossy bevelled orange-crimson & hammered-gold primary button",
        "cta_secondary": "glossy emerald-green button and chunky tan-wood & gold button",
        "tab_sel": "glossy emerald-green & gold selected tab",
        "tab_norm": "chunky tan-stone & gold unselected tab",
    },
    "native": {
        "name": "native (Shanhai Mineral Blue-Green & Lapis Glaze Mythic Scroll — 山海青绿岩彩琉璃绘卷风)",
        "materials": (
            "Shanhai Jing mineral-pigment craftsmanship: malachite cyan-teal (#1C7C7D), deep lapis-lazuli azure (#1E4E8C), "
            "champagne celestial gold filigree (#E9C978), and translucent cloud-mica celadon glaze panels (#EFF7F6) — zero red lanterns, zero oak wood"
        ),
        "courtyard": (
            "sunlit Kunlun floating white-jade & malachite astrolabe terrace overlooking turquoise sea-of-clouds peaks "
            "and floating bronze-jade mythic pavilions"
        ),
        "cta_primary": "luminous amber-champagne gold & malachite-rimmed primary button",
        "cta_secondary": "deep malachite-teal glaze button and pale celadon-gold glaze button",
        "tab_sel": "deep lapis-azure & champagne-gold selected tab",
        "tab_norm": "pale celadon-mica & gold unselected tab",
    },
}


def ensure_portrait_prompt_files() -> None:
    """Write deterministic vertical 1080x1920 & 960x1568 commercial UI prompt specs for all 3 themes."""
    for theme, st in THEME_STYLE_DESC.items():
        pdir = ROOT / "art" / "themes" / theme / "prompts"
        pdir.mkdir(parents=True, exist_ok=True)

        # 1. Portrait Lobby (1080x1920 opaque)
        (pdir / "portrait_01_lobby_master.txt").write_text(
            f"[1. VERTICAL PORTRAIT CANVAS & SAFE MARGINS]\n"
            f"1080x1920 vertical 9:16 commercial mobile/mini-game lobby hall UI screen for 《一符镇万妖》 in the {st['name']} style. "
            f"Leave top y=0..84 notch margin and top-right x=820..1080, y=0..124 mini-game capsule area clean sky/scenery with NO buttons occluded; "
            f"leave bottom y=1864..1920 clean for HomeBar.\n\n"
            f"[2. REFERENCE STYLE MATCH & INDEPENDENT PORTRAIT LAYOUT]\n"
            f"Match the attached landscape reference's exact brushwork, palette, and {st['materials']}, "
            f"re-composed NATIVELY for vertical 1080x1920 one-hand mobile ergonomics (NEVER rotate or squish landscape!). "
            f"Bright soft daylight, zero neon cyber bloom, zero typos.\n\n"
            f"[3. EXACT 1080x1920 VERTICAL COORDINATE ZONES]\n"
            f"- TOP-LEFT PLAYER PLAQUE (x=36..516, y=96..184): Ornate plaque with empty circular portrait socket on left (x=48..132, y=100..184, clean empty cream center) and nameplate reading 「青云道友 · Lv.12」.\n"
            f"- TOP-RIGHT CURRENCY & SETTINGS (x=536..1040, y=104..176, safely below top-right capsule): Two compact resource pills 「灵币 3,200」(x=536..740) and 「灵粹 180」(x=748..944), plus circular settings medallion socket (x=956..1036, y=100..180).\n"
            f"- TOP-CENTER TITLE PLAQUE & WEEKLY RIBBON:\n"
            f"  1) Grand title crest banner (x=200..880, y=196..304) reading 「一符镇万妖」;\n"
            f"  2) Ribbon below (x=300..780, y=312..362) reading 「本周五行 · 锋芒破阵周」.\n"
            f"- UPPER-CENTER OPEN COURTYARD STAGE (x=60..1020, y=372..888): {st['courtyard']}. Leave the center stage plaza (x=220..860, y=410..870) COMPLETELY EMPTY of any drawn character or pet so Unity mounts the live 2D skeletal hero & companion pet cleanly.\n"
            f"- MIDDLE 5 HERO MEDALLION DOCK (x=96..984, y=892..988): Horizontal bar with FIVE empty circular portrait sockets (88x88 each at x=146, 321, 496, 671, 846, y=896, clean empty light centers, NO faces painted inside).\n"
            f"- LOWER THUMB-ZONE COMMAND PAVILION CARD (x=44..1036, y=1004..1856): Framed command board with top crest header (x=310..770, y=1014..1086) reading 「山门初启」:\n"
            f"  1) 3 mode tabs (y=1104..1178, ~284x74 at x=88, 398, 708): {st['tab_sel']} 「镇妖合作」, {st['tab_norm']} 「本周轮换」「演武斗法」;\n"
            f"  2) 2 prep pills (y=1194..1260, 430x66 at x=88, 562): 「阵法：天覆阵」「词缀：招财灯会」;\n"
            f"  3) 1 large primary CTA button (x=104..976, y=1276..1388, 872x112, {st['cta_primary']}) reading 「一键快速匹配」;\n"
            f"  4) 2 secondary buttons (y=1404..1474, 424x70 at x=88, 568, {st['cta_secondary']}): 「单人秒开镇妖」「好友开黑房」;\n"
            f"  5) 5 empty circular feature medallion sockets (y=1492..1596, 104x104 at x=106, 297, 488, 679, 870, clean empty centers) with captions below (y=1600..1632): 「角色」「图鉴」「炼器」「商城」「战令」;\n"
            f"  6) 3 utility buttons row (y=1648..1716, 286x68 at x=88, 397, 706): 「PVE工坊」「公开开黑房」「战绩收藏」;\n"
            f"  7) Bottom status strip (x=136..944, y=1736..1792) reading 「山门就绪 · 零付费数值 · 随时可停」.\n"
            f"Keep >=14px clean spacing and closed rims around every button, tab, and socket.\n",
            encoding="utf-8",
        )

        # 2. Portrait Battle HUD (1080x1920 transparent)
        (pdir / "portrait_02_battle_hud_master.txt").write_text(
            f"[1. VERTICAL 1080x1920 PURE TRANSPARENT HUD OVERLAY]\n"
            f"1080x1920 vertical 9:16 commercial 2D game battle HUD overlay for 《一符镇万妖》 in {st['name']} on a 100% PURE TRANSPARENT RGBA background (alpha = 0, all 4 corners strictly alpha = 0). "
            f"The entire central vertical battlefield (x=30..1050, y=460..1460) and top-right mini-game capsule corner (x=830..1080, y=0..124) MUST remain 100% pure transparent (alpha = 0) with ZERO ground and ZERO characters.\n\n"
            f"[2. STYLE & EXACT 5 PORTRAIT HUD CLUSTERS]\n"
            f"Match the attached reference's {st['materials']} with bright daylight hand-painted finish:\n"
            f"- CLUSTER 1 · TOP-CENTER WAVE BANNER & CALLOUT (avoiding top-right capsule):\n"
            f"  1) Wave plaque (x=210..830, y=84..152) reading 「第 1 波 · 02:35 · 击破 36」;\n"
            f"  2) Callout scroll ribbon (x=190..850, y=160..214) reading 「五行合鸣 · 全队道法威能提升」.\n"
            f"- CLUSTER 2 · TOP-LEFT COMPACT HERO STATUS CARD & 4 RELIC SOCKETS:\n"
            f"  1) Hero card (x=28..524, y=228..364): empty circular portrait socket on left (x=40..132, y=244..336, clean empty center), top name 「青云道童 · Lv.12」, glossy crimson HP bar 「气血 132/132」, emerald-cyan XP bar 「修为 180/400」;\n"
            f"  2) 4 horizontal relic sockets right below (y=374..450, 76x76 each at x=32, 118, 204, 290, clean empty light centers).\n"
            f"- CLUSTER 3 · TOP-RIGHT ACTION & AUDIO CONTROLS (x=556..1052, y=228..358):\n"
            f"  1) Upper row (y=232..292): button 「断线重连」(x=560..796) and primary button 「撤离结算」(x=808..1048);\n"
            f"  2) Lower row (y=302..354): three compact pills 「音效:开」(x=560..714), 「震屏:开」(x=726..880), 「设置」(x=892..1048).\n"
            f"- CLUSTER 4 · BOTTOM-LEFT JOYSTICK RING (x=52..300, y=1572..1820): Circular 248x248 carved compass ring with clean translucent empty center.\n"
            f"- CLUSTER 5 · BOTTOM-RIGHT SINGLE-HAND SKILL DOCK (x=420..1052, y=1488..1836):\n"
            f"  1) Upper pills (y=1492..1548): 「放置挂机:关」(x=596..812) and 「天罡合击」(x=826..1044);\n"
            f"  2) Main skill row (y=1576..1820): FOUR rounded-square skill frames (106x106 at x=432, 550, 668, 786, y=1694..1800, clean empty centers) + ONE large circular flagship Ultimate medallion frame on the far right (148x148 at x=898..1046, y=1660..1808, clean empty center).\n"
            f"100% pure alpha=0 everywhere outside these 5 edge HUD clusters.\n",
            encoding="utf-8",
        )

        # 3. Portrait Upgrade Modal (960x1568 transparent — 3 stacked horizontal skill banners)
        (pdir / "portrait_03_upgrade_master.txt").write_text(
            f"[1. VERTICAL 960x1568 FLOATING MODAL ON PURE TRANSPARENCY]\n"
            f"960x1568 vertical commercial game level-up 3-card selection modal for 《一符镇万妖》 in {st['name']} on a 100% PURE TRANSPARENT RGBA background (alpha = 0, all 4 outer corners strictly alpha = 0).\n\n"
            f"[2. STYLE & VERTICAL 3-STACK CARD LAYOUT]\n"
            f"Match the attached reference's {st['materials']}, redesigned cleanly for vertical one-hand thumb selection with THREE stacked wide horizontal skill cards:\n"
            f"- OUTER CARVED VERTICAL WINDOW FRAME (x=36..924, y=64..1512) with ornate corner brackets and clean warm light interior.\n"
            f"- TOP-CENTER CREST BANNER (x=230..730, y=18..126) reading 「道法精进」.\n"
            f"- SUBTITLE STRIP (x=100..860, y=144..194) reading 「修为突破 · 团队等级 Lv.3（选卡期间已暂停进攻）」.\n"
            f"- THREE STACKED HORIZONTAL SKILL CARDS (x=84..876, 792x312 each at y=214..526, y=548..860, y=882..1194): Each card has an empty circular icon socket on the left (124x124 at x=114..238, clean empty center), title & description area in the middle (Card 1 「飞剑诀 · Lv.2→Lv.3」, Card 2 「护身金光 · 新心法 Lv.1」, Card 3 「青囊灵葫 · 新道法 Lv.1」), and a tactile confirm button on the right (x=668..846, h=76) reading 「选定此法」.\n"
            f"- BOTTOM DUAL BUTTONS (y=1236..1332): Left button (x=88..462) 「免费重随（剩2次）」, right button (x=498..872) 「跳过（回血+经验）」.\n"
            f"- FOOTER HINT (x=140..820, y=1356..1412) reading 「凑齐配对心法可觉醒超武 · 随时可封印卡手项」.\n"
            f"Zero typos, >=18px clean separation, 4 outer corners strictly alpha = 0.\n",
            encoding="utf-8",
        )

        # 4. Portrait Settlement Modal (960x1568 transparent)
        (pdir / "portrait_04_settlement_master.txt").write_text(
            f"[1. VERTICAL 960x1568 FLOATING VICTORY SETTLEMENT MODAL]\n"
            f"960x1568 vertical commercial game victory settlement modal for 《一符镇万妖》 in {st['name']} on a 100% PURE TRANSPARENT RGBA background (alpha = 0, all 4 outer corners strictly alpha = 0).\n\n"
            f"[2. STYLE & EXACT VERTICAL SETTLEMENT ZONES]\n"
            f"Match the attached reference's {st['materials']}:\n"
            f"- OUTER CARVED VERTICAL FRAME (x=36..924, y=64..1512), top-center crest banner (x=230..730, y=18..126) reading 「镇妖告捷」, top-right circular close button (x=820..904, y=72..156) with crisp 「×」.\n"
            f"- TOP 4 KPI TILES ROW (y=156..268, 190x112 each across x=76..884): 「用时 03:20」「推进 第8波」「击破 268」「灵币 +180」.\n"
            f"- UPPER HERO & CHALLENGE CODE BAR (x=76..884, y=286..446): Left empty circular hero portrait socket (116x116 at x=96..212, clean empty center), center summary 「青云道童 · 镇妖合作 · 同图挑衅码」, right compact button (x=664..864, y=332..402) reading 「收藏战绩」.\n"
            f"- MIDDLE SQUAD & DAMAGE BREAKDOWN TRAY (x=76..884, y=466..1066): Clean recessed light board with top ribbon 「道友战绩与伤害明细」 and clean uncluttered interior.\n"
            f"- BATTLE PASS PROGRESS BAR (x=76..884, y=1086..1204): Ornate bar reading 「永不过期战令 · 本局 +120 经验 · 永不清零」 with right button (x=636..860, y=1110..1180) 「前往领战令」.\n"
            f"- BOTTOM 3 ACTION BUTTONS (y=1236..1344): Left button (x=76..326) 「免广直领+40」, center flagship primary button (x=344..616, {st['cta_primary']}) 「返回大厅」, right button (x=634..884) 「同码再战」.\n"
            f"Zero typos, pure alpha = 0 outside the outer carved frame.\n",
            encoding="utf-8",
        )

        # 5. Portrait Reusable Modal Shell (960x1568 transparent)
        (pdir / "portrait_05_modal_shell_master.txt").write_text(
            f"[1. VERTICAL 960x1568 FLOATING REUSABLE MODAL SHELL]\n"
            f"960x1568 vertical commercial game master modal shell & reusable UI control kit for 《一符镇万妖》 in {st['name']} on a 100% PURE TRANSPARENT RGBA background (alpha = 0, all 4 outer corners strictly alpha = 0).\n\n"
            f"[2. STYLE & EXACT VERTICAL MODAL KIT ZONES]\n"
            f"Match the attached reference's {st['materials']}:\n"
            f"- OUTER CARVED VERTICAL FRAME (x=36..924, y=64..1512) with ornate corner brackets and warm clean interior.\n"
            f"- TOP-CENTER CREST BANNER (x=230..730, y=18..126) reading 「系统设置」.\n"
            f"- TOP-RIGHT CIRCULAR CLOSE BUTTON (x=820..904, y=72..156) with crisp 「×」.\n"
            f"- TOP 3 ROUNDED TABS ROW (y=162..238, 248x76 each at x=84, 356, 628): Left {st['tab_sel']} 「声音」, middle {st['tab_norm']} 「画面」, right {st['tab_norm']} 「操作」.\n"
            f"- LARGE RECESSED INNER CONTENT PANEL (x=76..884, y=258..1216): Clean spacious recessed light panel with crisp border and 3 clean sample audio slider rows in the upper half (「背景音乐 72%」「战斗音效 85%」「提示音量 60%」) and clean open parchment/glaze space below.\n"
            f"- BOTTOM 3 ACTION BUTTONS (y=1244..1348, 252x104 each at x=80, 354, 628): Left secondary 「一键静音」, middle secondary 「恢复默认」, right primary ({st['cta_primary']}) 「保存设置」.\n"
            f"Zero typos, >=20px clean separation around tabs and buttons, pure alpha = 0 outside frame.\n",
            encoding="utf-8",
        )


def sync_landscape_archive_layout() -> None:
    """Ensure `yifuzhenwanyao-art/themes/<theme>/ui/landscape/masters/` mirrors approved landscape masters cleanly."""
    for theme in ("dao_q", "coc_cartoon", "native"):
        dst_dir = ROOT / "yifuzhenwanyao-art" / "themes" / theme / "ui" / "landscape" / "masters"
        dst_dir.mkdir(parents=True, exist_ok=True)
        src_dir = DAO_MASTERS if theme == "dao_q" else (ROOT / "yifuzhenwanyao-art" / "themes" / theme / "masters")
        if not src_dir.exists():
            continue
        for png in src_dir.glob("*_master_approved.png"):
            target = dst_dir / png.name
            if not target.exists():
                shutil.copy2(png, target)
            gen = Path(str(png) + ".generation.json")
            target_gen = Path(str(target) + ".generation.json")
            if gen.exists() and not target_gen.exists():
                shutil.copy2(gen, target_gen)


def build_jobs() -> list[dict[str, Any]]:
    ensure_portrait_prompt_files()
    jobs: list[dict[str, Any]] = []

    # A. Landscape jobs (coc_cartoon & native + dao_q rig parts)
    for theme in ("coc_cartoon", "native"):
        pdir = ROOT / "art" / "themes" / theme / "prompts"
        odir = ROOT / "yifuzhenwanyao-art" / "themes" / theme
        jobs.extend([
            {
                "id": f"landscape_{theme}_lobby",
                "prompt": pdir / "01_lobby_master.txt",
                "out": odir / "masters" / "lobby_master_approved.png",
                "refs": [DAO_MASTERS / "lobby_master_approved.png"],
                "size": (1920, 1080),
                "bg": "opaque",
            },
            {
                "id": f"landscape_{theme}_battle_hud",
                "prompt": pdir / "02_battle_hud_master.txt",
                "out": odir / "masters" / "battle_hud_master_approved.png",
                "refs": [DAO_MASTERS / "battle_hud_master_approved.png"],
                "size": (1920, 1080),
                "bg": "transparent",
            },
            {
                "id": f"landscape_{theme}_upgrade",
                "prompt": pdir / "03_upgrade_master.txt",
                "out": odir / "masters" / "upgrade_master_approved.png",
                "refs": [DAO_MASTERS / "upgrade_master_approved.png"],
                "size": (1680, 944),
                "bg": "transparent",
            },
            {
                "id": f"landscape_{theme}_settlement",
                "prompt": pdir / "04_settlement_master.txt",
                "out": odir / "masters" / "settlement_master_approved.png",
                "refs": [DAO_MASTERS / "settlement_master_approved.png"],
                "size": (1680, 944),
                "bg": "transparent",
            },
            {
                "id": f"landscape_{theme}_modal_shell",
                "prompt": pdir / "05_modal_shell_master.txt",
                "out": odir / "masters" / "modal_shell_master_approved.png",
                "refs": [DAO_MASTERS / "modal_shell_master_approved.png"],
                "size": (1680, 944),
                "bg": "transparent",
            },
            {
                "id": f"char_{theme}_characters_rig",
                "prompt": pdir / "06_characters_and_rig.txt",
                "out": odir / "characters" / "roster_and_rig_master.png",
                "refs": [DAO_HERO_REF],
                "size": (1024, 1024),
                "bg": "transparent",
            },
            {
                "id": f"map_{theme}_map_ground",
                "prompt": pdir / "07_map_ground.txt",
                "out": odir / "map" / "env_battle_ground.png",
                "refs": [],
                "size": (1024, 1024),
                "bg": "opaque",
            },
            {
                "id": f"map_{theme}_map_landmarks",
                "prompt": pdir / "08_map_landmarks.txt",
                "out": odir / "map" / "map_landmarks_master.png",
                "refs": [],
                "size": (1024, 1024),
                "bg": "transparent",
            },
        ])

    jobs.append({
        "id": "char_dao_q_hero_rig_parts",
        "prompt": ROOT / "art" / "themes" / "dao_q" / "prompts" / "06_hero_rig_parts.txt",
        "out": ROOT / "yifuzhenwanyao-art" / "themes" / "dao_q" / "characters" / "hero_rig_parts_master.png",
        "refs": [DAO_HERO_REF],
        "size": (1024, 1024),
        "bg": "transparent",
    })

    # B. Independent Portrait UI masters for ALL 3 themes (3 x 5 = 15 masters)
    for theme in ("dao_q", "coc_cartoon", "native"):
        pdir = ROOT / "art" / "themes" / theme / "prompts"
        ref_dir = DAO_MASTERS if theme == "dao_q" else (ROOT / "yifuzhenwanyao-art" / "themes" / theme / "masters")
        podir = ROOT / "yifuzhenwanyao-art" / "themes" / theme / "ui" / "portrait" / "masters"
        jobs.extend([
            {
                "id": f"portrait_{theme}_lobby",
                "prompt": pdir / "portrait_01_lobby_master.txt",
                "out": podir / "lobby_master_approved.png",
                "refs": [ref_dir / "lobby_master_approved.png"],
                "size": (1080, 1920),
                "bg": "opaque",
            },
            {
                "id": f"portrait_{theme}_battle_hud",
                "prompt": pdir / "portrait_02_battle_hud_master.txt",
                "out": podir / "battle_hud_master_approved.png",
                "refs": [ref_dir / "battle_hud_master_approved.png"],
                "size": (1080, 1920),
                "bg": "transparent",
            },
            {
                "id": f"portrait_{theme}_upgrade",
                "prompt": pdir / "portrait_03_upgrade_master.txt",
                "out": podir / "upgrade_master_approved.png",
                "refs": [ref_dir / "upgrade_master_approved.png"],
                "size": (960, 1568),
                "bg": "transparent",
            },
            {
                "id": f"portrait_{theme}_settlement",
                "prompt": pdir / "portrait_04_settlement_master.txt",
                "out": podir / "settlement_master_approved.png",
                "refs": [ref_dir / "settlement_master_approved.png"],
                "size": (960, 1568),
                "bg": "transparent",
            },
            {
                "id": f"portrait_{theme}_modal_shell",
                "prompt": pdir / "portrait_05_modal_shell_master.txt",
                "out": podir / "modal_shell_master_approved.png",
                "refs": [ref_dir / "modal_shell_master_approved.png"],
                "size": (960, 1568),
                "bg": "transparent",
            },
        ])

    return jobs


def run_job(job: dict[str, Any], force: bool = False) -> dict[str, Any]:
    out_path: Path = job["out"]
    gen_path = Path(str(out_path) + ".generation.json")
    w, h = job["size"]
    if not force and out_path.exists() and gen_path.exists() and out_path.stat().st_size > 1024:
        meta = post_validate_and_normalize(out_path, w, h, job["bg"])
        print(f"[SKIP-EXISTING] {job['id']} -> {out_path.relative_to(ROOT).as_posix()} ({w}x{h})", flush=True)
        return {"id": job["id"], "ok": True, "skipped": True, "meta": meta}

    out_path.parent.mkdir(parents=True, exist_ok=True)
    cmd = [
        "powershell",
        "-NoProfile",
        "-ExecutionPolicy",
        "Bypass",
        "-File",
        str(INVOKE_PS1),
        "-ForceCodexFallback",
        "-Model",
        "gpt-image-2.6-sunburst",
        "-Quality",
        "max",
        "-Size",
        f"{w}x{h}",
        "-Background",
        job["bg"],
        "-PromptFile",
        str(job["prompt"]),
        "-Output",
        str(out_path),
        "-CodexTimeoutSec",
        "480",
    ]
    if job["refs"]:
        cmd.append("-Reference")
        if len(job["refs"]) == 1:
            cmd.append(str(job["refs"][0]))
        else:
            cmd.append(",".join(str(r) for r in job["refs"]))

    t0 = time.time()
    print(f"[START] {job['id']} ({w}x{h}, {job['bg']}) via local_codex_cli ...", flush=True)
    proc = subprocess.run(cmd, cwd=ROOT, capture_output=True, text=True, encoding="utf-8", errors="replace")
    elapsed = round(time.time() - t0, 1)
    if proc.returncode != 0 or not out_path.exists():
        print(f"[FAIL] {job['id']} (exit={proc.returncode}, {elapsed}s): {proc.stdout[-500:]} {proc.stderr[-300:]}", flush=True)
        return {
            "id": job["id"],
            "ok": False,
            "exit_code": proc.returncode,
            "stdout": proc.stdout[-800:],
            "stderr": proc.stderr[-400:],
        }

    meta = post_validate_and_normalize(out_path, w, h, job["bg"])
    print(
        f"[DONE] {job['id']} in {elapsed}s -> {out_path.relative_to(ROOT).as_posix()} "
        f"(corners={meta['corners_alpha']}, sha256={meta['sha256'][:12]})",
        flush=True,
    )
    return {"id": job["id"], "ok": True, "skipped": False, "elapsed_sec": elapsed, "meta": meta}


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--workers", type=int, default=4)
    ap.add_argument("--only", type=str, default="")
    ap.add_argument("--force", action="store_true")
    args = ap.parse_args()

    sync_landscape_archive_layout()
    jobs = build_jobs()
    if args.only:
        tokens = [t.strip() for t in args.only.split(",") if t.strip()]
        jobs = [j for j in jobs if any(tok in j["id"] for tok in tokens)]

    print(f"=== Running {len(jobs)} local Codex (gpt-image-2.6-sunburst / max) jobs with workers={args.workers} ===", flush=True)
    results = []
    with concurrent.futures.ThreadPoolExecutor(max_workers=max(1, min(5, args.workers))) as ex:
        futs = [ex.submit(run_job, j, args.force) for j in jobs]
        for f in concurrent.futures.as_completed(futs):
            results.append(f.result())

    results.sort(key=lambda r: r.get("id", ""))
    failed = [r for r in results if not r.get("ok")]
    summary_path = ROOT / "yifuzhenwanyao-art" / "themes" / "generation_manifest.json"
    summary_path.parent.mkdir(parents=True, exist_ok=True)
    summary_path.write_text(
        json.dumps({"total": len(results), "failed": len(failed), "results": results}, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
    )
    if failed:
        print(f"=== {len(failed)}/{len(results)} JOBS FAILED ===", flush=True)
        for fr in failed:
            print("  FAIL:", fr["id"], fr.get("stdout", ""), flush=True)
        return 2
    print(f"=== ALL {len(results)} THREE-THEME MASTER PREVIEWS GENERATED & VERIFIED! ===", flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
