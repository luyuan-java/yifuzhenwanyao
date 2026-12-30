<#
.SYNOPSIS
    自动定位本机已安装的 Unity 编辑器并在当前桌面打开 yifuzhenwanyao-client 工程（仅使用相对路径与 Unity Hub 配置）。
#>
param(
    [string]$UnityExe = ""
)

$ErrorActionPreference = 'Stop'
$root = Resolve-Path (Join-Path $PSScriptRoot '..')
$clientDir = Join-Path $root 'yifuzhenwanyao-client'

if (-not $UnityExe) {
    $searchRoots = @((Join-Path $env:ProgramFiles "Unity\Hub\Editor"))
    $hubCfg = Join-Path $env:APPDATA "UnityHub\secondaryInstallPath.json"
    if (Test-Path $hubCfg) {
        $sec = (Get-Content -Raw $hubCfg).Trim().Trim('"').Replace('\\', '\')
        if ($sec) { $searchRoots = @($sec) + $searchRoots }
    }
    foreach ($sr in $searchRoots) {
        if (-not (Test-Path $sr)) { continue }
        $found = Get-ChildItem -Path $sr -Directory -ErrorAction SilentlyContinue |
            Sort-Object Name -Descending |
            ForEach-Object { Join-Path $_.FullName "Editor\Unity.exe" } |
            Where-Object { Test-Path $_ } |
            Select-Object -First 1
        if ($found) { $UnityExe = $found; break }
    }
}

if (-not $UnityExe -or -not (Test-Path $UnityExe)) {
    throw "未自动找到 Unity.exe，请通过 Unity Hub 手动添加目录：$clientDir"
}

Write-Output "Opening Unity client with: $UnityExe"
Start-Process -FilePath $UnityExe -ArgumentList @("-projectPath", "`"$clientDir`"")
