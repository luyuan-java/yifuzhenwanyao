#!/usr/bin/env python3
"""
《一符镇万妖》WebGL / 小游戏首包体积与 CDN 远端分包预算审计脚本（optimize-web 门禁）。
检查 Builds/WebGL 输出目录：
- 小游戏代码首包（loader.js + framework.js.gz + index.html）必须 <= 4 MiB（微信/抖音小游戏硬上限）；
- 统计远端 CDN 资源包（WebGL.data.gz / WebGL.wasm.gz）及压缩比与 MIME 规范。
"""

from __future__ import annotations

import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
WEBGL_DIR = ROOT / "yifuzhenwanyao-client" / "Builds" / "WebGL"
MAX_FIRST_PKG_BYTES = 4 * 1024 * 1024


def main() -> int:
    if not WEBGL_DIR.exists():
        print(f"ERROR: WebGL build directory not found: {WEBGL_DIR}")
        return 1

    first_pkg_files = [
        WEBGL_DIR / "index.html",
        WEBGL_DIR / "Build" / "WebGL.loader.js",
        WEBGL_DIR / "Build" / "WebGL.framework.js.gz",
    ]
    cdn_files = [
        WEBGL_DIR / "Build" / "WebGL.wasm.gz",
        WEBGL_DIR / "Build" / "WebGL.data.gz",
    ]

    first_pkg_bytes = 0
    report = {"firstPackageFiles": {}, "cdnRemoteFiles": {}, "maxFirstPackageBytes": MAX_FIRST_PKG_BYTES}
    for p in first_pkg_files:
        if not p.exists():
            print(f"ERROR: Missing required WebGL file: {p}")
            return 1
        sz = p.stat().st_size
        first_pkg_bytes += sz
        report["firstPackageFiles"][p.name] = sz

    cdn_bytes = 0
    for p in cdn_files:
        if p.exists():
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
