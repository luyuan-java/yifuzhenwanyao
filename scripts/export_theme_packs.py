#!/usr/bin/env python3
"""
《一符镇万妖》三风格按配置主包优先 + 按需拉取独立资源包导出器（仅使用仓库相对路径）。

读取 `config/theme_package_config.json`，将 `dao_q` / `coc_cartoon` / `native` 三套风格的：
- 横屏与竖屏独立 1:1 UI 底壳 (`shell_empty.png`)、九宫格/图标切片 (`slices/*.png`, `icons/*.png`)、显式锚点配置 (`layout*.json`)
- 2D 分层骨骼部件 (`rig/*.png`，完整保留 `.png.meta` 中的关节 Pivot 与 PPU)
- 风格角色与灵宠/首领立绘 (`actors/*.png`) 及战场地面/地标贴图 (`map/*.png`，保留 Repeat 平铺属性)
分别打包为跨全平台通用单文件二进制资源包 `theme-packs/<themeId>/theme_<themeId>.yifupack` + `manifest.json`。
"""

from __future__ import annotations

import argparse
import hashlib
import json
import re
import shutil
import struct
from pathlib import Path


MAGIC = b"YFPK\x01"
ROOT = Path(__file__).resolve().parent.parent
CONFIG_PATH = ROOT / "config" / "theme_package_config.json"
CLIENT_RESOURCES = ROOT / "yifuzhenwanyao-client" / "Assets" / "Resources"
CLIENT_CONFIG_COPY = CLIENT_RESOURCES / "YifuThemeConfig.json"
DEFAULT_OUT_DIR = ROOT / "theme-packs"

RE_PPU = re.compile(r"^\s*spritePixelsToUnits:\s*([0-9.]+)", re.MULTILINE)
RE_ALIGN = re.compile(r"^\s*alignment:\s*([0-9]+)", re.MULTILINE)
RE_PIVOT = re.compile(
    r"^\s*spritePivot:\s*\{\s*x:\s*([-0-9.eE]+)\s*,\s*y:\s*([-0-9.eE]+)\s*\}",
    re.MULTILINE,
)
RE_BORDER = re.compile(
    r"^\s*spriteBorder:\s*\{\s*x:\s*([-0-9.eE]+)\s*,\s*y:\s*([-0-9.eE]+)\s*,\s*z:\s*([-0-9.eE]+)\s*,\s*w:\s*([-0-9.eE]+)\s*\}",
    re.MULTILINE,
)
RE_WRAP_U = re.compile(r"^\s*wrapU:\s*([0-9]+)", re.MULTILINE)

ALIGNMENT_PIVOTS = {
    0: (0.5, 0.5),
    1: (0.0, 1.0),
    2: (0.5, 1.0),
    3: (1.0, 1.0),
    4: (0.0, 0.5),
    5: (1.0, 0.5),
    6: (0.0, 0.0),
    7: (0.5, 0.0),
    8: (1.0, 0.0),
}


def parse_png_meta(meta_path: Path) -> dict:
    ppu = 100.0
    pivot_x, pivot_y = 0.5, 0.5
    border_l = border_b = border_r = border_t = 0.0
    repeat = False
    if meta_path.exists():
        raw = meta_path.read_text(encoding="utf-8", errors="replace")
        m_ppu = RE_PPU.search(raw)
        if m_ppu:
            ppu = float(m_ppu.group(1))
        align = 0
        m_align = RE_ALIGN.search(raw)
        if m_align:
            align = int(m_align.group(1))
        if align in ALIGNMENT_PIVOTS:
            pivot_x, pivot_y = ALIGNMENT_PIVOTS[align]
        else:
            m_piv = RE_PIVOT.search(raw)
            if m_piv:
                pivot_x = float(m_piv.group(1))
                pivot_y = float(m_piv.group(2))
        m_brd = RE_BORDER.search(raw)
        if m_brd:
            border_l = float(m_brd.group(1))
            border_b = float(m_brd.group(2))
            border_r = float(m_brd.group(3))
            border_t = float(m_brd.group(4))
        m_wrap = RE_WRAP_U.search(raw)
        if m_wrap and int(m_wrap.group(1)) == 0:
            repeat = True
    return {
        "ppu": ppu,
        "pivotX": pivot_x,
        "pivotY": pivot_y,
        "borderL": border_l,
        "borderB": border_b,
        "borderR": border_r,
        "borderT": border_t,
        "repeat": repeat,
    }


def collect_theme_files(theme_id: str) -> list[Path]:
    roots = [CLIENT_RESOURCES / "Themes" / theme_id]
    if theme_id == "dao_q":
        # 非 dao_q 作为主包优先风格时，DaoUi1to1 会从主包物理剥离，必须随 dao_q 按需资源包完整下发
        roots.append(CLIENT_RESOURCES / "DaoUi1to1")
    files: list[Path] = []
    for r in roots:
        if not r.exists():
            continue
        for p in sorted(r.rglob("*")):
            if not p.is_file() or p.name.endswith(".meta"):
                continue
            if p.suffix.lower() in (".png", ".json"):
                files.append(p)
    return files


def build_single_pack(theme_cfg: dict, version: str, out_dir: Path) -> dict:
    theme_id = theme_cfg["themeId"]
    pack_name = theme_cfg.get("packFileName") or f"theme_{theme_id}.yifupack"
    manifest_name = theme_cfg.get("manifestFileName") or "manifest.json"
    files = collect_theme_files(theme_id)
    if not files:
        raise RuntimeError(f"No resource files found for theme '{theme_id}' under {CLIENT_RESOURCES}")

    entries: list[dict] = []
    payload_chunks: list[bytes] = []
    offset = 0

    for fpath in files:
        rel_no_ext = fpath.relative_to(CLIENT_RESOURCES).with_suffix("").as_posix()
        raw_bytes = fpath.read_bytes()
        ext = fpath.suffix.lower()
        kind = "png" if ext == ".png" else "json"
        meta_info = (
            parse_png_meta(Path(str(fpath) + ".meta"))
            if kind == "png"
            else {
                "ppu": 100.0,
                "pivotX": 0.5,
                "pivotY": 0.5,
                "borderL": 0.0,
                "borderB": 0.0,
                "borderR": 0.0,
                "borderT": 0.0,
                "repeat": False,
            }
        )
        entries.append(
            {
                "key": rel_no_ext,
                "kind": kind,
                "offset": offset,
                "length": len(raw_bytes),
                **meta_info,
            }
        )
        payload_chunks.append(raw_bytes)
        offset += len(raw_bytes)

    header_obj = {
        "schema": "yifu.pack.v1",
        "themeId": theme_id,
        "version": version,
        "entries": entries,
    }
    header_bytes = json.dumps(header_obj, ensure_ascii=False, separators=(",", ":")).encode("utf-8")

    theme_out = out_dir / theme_id
    theme_out.mkdir(parents=True, exist_ok=True)
    pack_path = theme_out / pack_name

    hasher = hashlib.sha256()
    with pack_path.open("wb") as wf:
        prefix = MAGIC + struct.pack("<I", len(header_bytes)) + header_bytes
        wf.write(prefix)
        hasher.update(prefix)
        for chunk in payload_chunks:
            wf.write(chunk)
            hasher.update(chunk)

    size_bytes = pack_path.stat().st_size
    sha256_hex = hasher.hexdigest()

    # 自检回读：确认二进制头、偏移与全部切片字节完整无损
    verify_pack_file(pack_path, expected_theme=theme_id, expected_count=len(entries))

    manifest = {
        "schema": "yifu.theme_pack_manifest.v1",
        "themeId": theme_id,
        "displayName": theme_cfg.get("displayName", theme_id),
        "version": version,
        "packFileName": pack_name,
        "sizeBytes": size_bytes,
        "sha256": sha256_hex,
        "entryCount": len(entries),
    }
    (theme_out / manifest_name).write_text(
        json.dumps(manifest, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
    )
    return manifest


def verify_pack_file(pack_path: Path, expected_theme: str, expected_count: int) -> None:
    data = pack_path.read_bytes()
    if len(data) < 9 or data[:5] != MAGIC:
        raise ValueError(f"Invalid .yifupack magic header in {pack_path}")
    (hdr_len,) = struct.unpack("<I", data[5:9])
    payload_start = 9 + hdr_len
    if payload_start > len(data):
        raise ValueError(f"Truncated .yifupack header in {pack_path}")
    hdr = json.loads(data[9:payload_start].decode("utf-8"))
    if hdr.get("themeId") != expected_theme:
        raise ValueError(f"Theme mismatch in {pack_path}: {hdr.get('themeId')} != {expected_theme}")
    entries = hdr.get("entries") or []
    if len(entries) != expected_count or expected_count <= 0:
        raise ValueError(f"Entry count mismatch in {pack_path}: {len(entries)} != {expected_count}")
    for e in entries:
        start = payload_start + int(e["offset"])
        end = start + int(e["length"])
        if start < payload_start or end > len(data) or end <= start:
            raise ValueError(f"Corrupt slice bounds for {e.get('key')} in {pack_path}")
        if e["kind"] == "png" and data[start : start + 8] != b"\x89PNG\r\n\x1a\n":
            raise ValueError(f"Invalid PNG signature for {e.get('key')} in {pack_path}")


def main() -> int:
    ap = argparse.ArgumentParser(description="Export on-demand .yifupack theme bundles from config.")
    ap.add_argument("--config", default=str(CONFIG_PATH), help="Path to theme_package_config.json")
    ap.add_argument("--out", default=str(DEFAULT_OUT_DIR), help="Output directory for theme packs")
    ap.add_argument("--no-sync-client-config", action="store_true", help="Skip copying config into Assets/Resources/YifuThemeConfig.json")
    args = ap.parse_args()

    cfg_path = Path(args.config).resolve()
    cfg = json.loads(cfg_path.read_text(encoding="utf-8"))
    if not args.no_sync_client_config and cfg_path != CLIENT_CONFIG_COPY.resolve():
        shutil.copyfile(cfg_path, CLIENT_CONFIG_COPY)

    out_dir = Path(args.out).resolve()
    out_dir.mkdir(parents=True, exist_ok=True)
    version = cfg.get("version", "1.0.0")
    manifests = []
    for t_cfg in cfg.get("themes", []):
        if not t_cfg.get("enabled", True):
            continue
        m = build_single_pack(t_cfg, version, out_dir)
        manifests.append(m)
        mb = m["sizeBytes"] / (1024 * 1024)
        print(f"  [OK] {m['themeId']:12s} -> {m['packFileName']} ({m['entryCount']} entries, {mb:.2f} MiB, sha256={m['sha256'][:12]}...)")

    index_doc = {
        "schema": "yifu.theme_pack_index.v1",
        "version": version,
        "primaryTheme": cfg.get("primaryTheme", "dao_q"),
        "packs": manifests,
    }
    (out_dir / "index.json").write_text(
        json.dumps(index_doc, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
    )
    print(f"[ExportThemePacks] Exported {len(manifests)} theme packs to {out_dir.relative_to(ROOT) if out_dir.is_relative_to(ROOT) else out_dir}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
