#!/usr/bin/env python3
"""
生成《一符镇万妖》三套风格 × 横竖屏双端「定稿预览母图 vs Unity 7000.0.0b2 1:1 实拍截屏」并排对照验收图板。
全文件仅使用仓库相对路径，零硬编码本机盘符。
"""
from __future__ import annotations

import json
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parent.parent
ART_THEMES = ROOT / "yifuzhenwanyao-art" / "themes"
ART_COMM_DAO = ROOT / "yifuzhenwanyao-art" / "commercial-1to1" / "masters"
CAPTURES_DIR = ROOT / "yifuzhenwanyao-client" / "IntegrationReports" / "captures-1to1"
FONT_PATH = ROOT / "yifuzhenwanyao-client" / "Assets" / "Resources" / "DaoFonts" / "LXGWWenKaiLite-Medium.ttf"
OUT_DIR = ART_THEMES / "unity_1to1_side_by_side"


def resolve_master_path(theme: str, orient: str, screen_key: str) -> Path:
    map_screen = {
        "01_lobby": "lobby",
        "02_settings": "modal_shell",
        "03_character": "character",
        "04_bestiary": "bestiary",
        "05_upgrade": "upgrade",
        "06_settlement": "settlement",
        "07_shop": "shop",
        "08_pause": "pause",
        "09_battle_hud": "battle_hud",
    }[screen_key]

    if orient == "portrait":
        p = ART_THEMES / theme / "ui" / "portrait" / "masters" / f"{map_screen}_master_approved.png"
        if p.exists():
            return p
        return ART_THEMES / theme / "ui" / "portrait" / "masters" / "modal_shell_master_approved.png"

    if theme == "dao_q":
        p = ART_COMM_DAO / f"{map_screen}_master_approved.png"
        if p.exists():
            return p
    p2 = ART_THEMES / theme / "ui" / "landscape" / "masters" / f"{map_screen}_master_approved.png"
    if p2.exists():
        return p2
    p3 = ART_THEMES / theme / "ui" / "masters" / f"{map_screen}_master_approved.png"
    if p3.exists():
        return p3
    return ART_COMM_DAO / f"{map_screen}_master_approved.png"


def composite_master_on_stage(master_path: Path, target_w: int, target_h: int) -> Image.Image:
    stage = Image.new("RGBA", (target_w, target_h), (46, 61, 51, 255))
    im = Image.open(master_path).convert("RGBA")
    ox = (target_w - im.width) // 2
    oy = (target_h - im.height) // 2
    stage.alpha_composite(im, (ox, oy))
    return stage.convert("RGB")


def main() -> None:
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    font_title = ImageFont.truetype(str(FONT_PATH), 26) if FONT_PATH.exists() else ImageFont.load_default()
    font_sub = ImageFont.truetype(str(FONT_PATH), 18) if FONT_PATH.exists() else ImageFont.load_default()

    pairs = []
    themes = ["dao_q", "coc_cartoon", "native"]
    screens = ["01_lobby", "02_settings", "05_upgrade", "06_settlement", "09_battle_hud"]

    for theme in themes:
        for orient, (w, h) in [("landscape", (1920, 1080)), ("portrait", (1080, 1920))]:
            for sc in screens:
                cap_path = CAPTURES_DIR / f"{theme}_{orient}_{sc}_{w}x{h}.png"
                if not cap_path.exists():
                    continue
                master_path = resolve_master_path(theme, orient, sc)
                if not master_path.exists():
                    continue

                left_img = composite_master_on_stage(master_path, w, h)
                right_img = Image.open(cap_path).convert("RGB")

                # Export half-scale crisp side-by-side sheet to keep Git LFS lean while preserving legible 1:1 layout proof
                scale = 0.5
                sw, sh = int(w * scale), int(h * scale)
                left_s = left_img.resize((sw, sh), Image.Resampling.LANCZOS)
                right_s = right_img.resize((sw, sh), Image.Resampling.LANCZOS)

                header_h = 68
                pad = 16
                board_w = sw * 2 + pad * 3
                board_h = sh + header_h + pad * 2
                board = Image.new("RGB", (board_w, board_h), (24, 30, 28))
                draw = ImageDraw.Draw(board)
                draw.text(
                    (pad, 14),
                    f"[{theme} · {orient} · {sc}] 左：Codex 定稿母图 ({master_path.name})   |   右：Unity 7000.0.0b2 1:1 实拍 ({w}x{h}, scale=1.000)",
                    fill=(245, 232, 196),
                    font=font_title,
                )
                draw.text(
                    (pad, 44),
                    f"Master: {master_path.relative_to(ROOT).as_posix()}   ->   Capture: {cap_path.relative_to(ROOT).as_posix()}",
                    fill=(172, 198, 184),
                    font=font_sub,
                )
                board.paste(left_s, (pad, header_h))
                board.paste(right_s, (pad * 2 + sw, header_h))

                out_file = OUT_DIR / f"{theme}_{orient}_{sc}_side_by_side.png"
                board.save(out_file, format="PNG", optimize=True)
                pairs.append({
                    "theme": theme,
                    "orientation": orient,
                    "screen": sc,
                    "nativeResolution": f"{w}x{h}",
                    "masterPath": master_path.relative_to(ROOT).as_posix(),
                    "unityCapturePath": cap_path.relative_to(ROOT).as_posix(),
                    "sideBySidePath": out_file.relative_to(ROOT).as_posix(),
                })

    manifest_path = OUT_DIR / "side_by_side_manifest.json"
    manifest_path.write_text(json.dumps({"ok": True, "count": len(pairs), "comparisons": pairs}, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(f"[OK] Generated {len(pairs)} Unity 1:1 side-by-side comparison boards -> {manifest_path.relative_to(ROOT).as_posix()}")


if __name__ == "__main__":
    main()
