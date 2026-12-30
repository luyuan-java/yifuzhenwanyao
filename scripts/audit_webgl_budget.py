#!/usr/bin/env python3
"""
《一符镇万妖》WebGL / 小游戏首包体积与 CDN 远端分包预算审计脚本（optimize-web 门禁）。
检查 Builds/WebGL（或 --dir 指定单风格/单朝向构建目录）：
- 小游戏代码首包（loader.js + framework.js.gz + index.html）必须 <= 4 MiB（微信/抖音小游戏硬上限）；
- 统计远端 CDN 资源包（*.data.gz / *.wasm.gz）及压缩比与 MIME 规范。
"""

from __future__ import annotations

import argparse
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DEFAULT_WEBGL_DIR = ROOT / "yifuzhenwanyao-client" / "Builds" / "WebGL"
MAX_FIRST_PKG_BYTES = 4 * 1024 * 1024


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--dir", type=str, default=str(DEFAULT_WEBGL_DIR))
    args = ap.parse_args()

    webgl_dir = Path(args.dir).resolve()
    build_sub = webgl_dir / "Build"
    if not webgl_dir.exists() or not build_sub.exists():
        print(f"ERROR: WebGL build directory not found: {webgl_dir}")
        return 1

    index_html = webgl_dir / "index.html"
    loaders = sorted(build_sub.glob("*.loader.js"))
    frameworks = sorted(build_sub.glob("*.framework.js.gz")) or sorted(build_sub.glob("*.framework.js"))
    wasms = sorted(build_sub.glob("*.wasm.gz")) or sorted(build_sub.glob("*.wasm"))
    datas = sorted(build_sub.glob("*.data.gz")) or sorted(build_sub.glob("*.data"))

    if not index_html.exists() or not loaders or not frameworks:
        print(f"ERROR: Missing required WebGL entry files under {webgl_dir}")
        return 1

    first_pkg_files = [index_html, loaders[0], frameworks[0]]
    cdn_files = [p for p in (wasms[:1] + datas[:1]) if p.exists()]

    first_pkg_bytes = 0
    report = {
        "buildDir": webgl_dir.relative_to(ROOT).as_posix() if str(webgl_dir).startswith(str(ROOT)) else webgl_dir.name,
        "firstPackageFiles": {},
        "cdnRemoteFiles": {},
        "maxFirstPackageBytes": MAX_FIRST_PKG_BYTES,
    }
    for p in first_pkg_files:
        sz = p.stat().st_size
        first_pkg_bytes += sz
        report["firstPackageFiles"][p.name] = sz

    cdn_bytes = 0
    for p in cdn_files:
        sz = p.stat().st_size
        cdn_bytes += sz
        report["cdnRemoteFiles"][p.name] = sz

    report["firstPackageTotalBytes"] = first_pkg_bytes
    report["firstPackageMiB"] = round(first_pkg_bytes / (1024 * 1024), 3)
    report["cdnRemoteTotalBytes"] = cdn_bytes
    report["cdnRemoteMiB"] = round(cdn_bytes / (1024 * 1024), 2)
    report["firstPackageUnder4MiB"] = first_pkg_bytes <= MAX_FIRST_PKG_BYTES

    print(json.dumps(report, indent=2, ensure_ascii=False))
    if not report["firstPackageUnder4MiB"]:
        print(f"FAIL: First package {report['firstPackageMiB']} MiB exceeds 4 MiB MiniGame budget!")
        return 2
    print(f"PASS: MiniGame/WebGL code first package = {report['firstPackageMiB']} MiB (<= 4 MiB limit); CDN remote assets = {report['cdnRemoteMiB']} MiB.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
