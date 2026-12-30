<#
.SYNOPSIS
    一键启动《一符镇万妖》后端双服（:18081 / :18082）与 5 个独立 WebGL 客户端（:18091..18095 + 5开总控台 :18090）。
    脚本全部使用仓库相对路径，换电脑 clone 后可直接运行；若尚未构建 Builds/WebGL 可加 -Rebuild 自动调用 Unity 构建。
#>
param(
    [int]$PlatformPort = 18081,
    [int]$BattlePort = 18082,
    [int]$WebBasePort = 18090,
    [string]$SharedSecret = "yifu-dev-shared-secret-change-in-prod",
    [switch]$Rebuild,
    [switch]$OpenQuadPortal,
    [switch]$OpenFourTabs,
    [switch]$Background
)

$ErrorActionPreference = 'Stop'
$root = Resolve-Path (Join-Path $PSScriptRoot '..')
$platformDir = Join-Path $root 'yifuzhenwanyao-server\yifu_platform'
$battleDir = Join-Path $root 'yifuzhenwanyao-battle-server'
$clientDir = Join-Path $root 'yifuzhenwanyao-client'
$webglBuildDir = Join-Path $clientDir 'Builds\WebGL'
$serverScript = Join-Path $root 'scripts\serve_4_webgl_clients.py'

function Test-Health([string]$url) {
    try {
        $resp = Invoke-WebRequest -Uri $url -UseBasicParsing -TimeoutSec 2
        return ($resp.StatusCode -eq 200)
    } catch {
        return $false
    }
}

function Find-UnityExe {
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
        if ($found) { return $found }
    }
    return $null
}

if ($Rebuild -or -not (Test-Path (Join-Path $webglBuildDir 'index.html'))) {
    $unityExe = Find-UnityExe
    if (-not $unityExe) {
        throw "未找到已构建的 WebGL 客户端（$webglBuildDir\index.html），且未自动找到 Unity.exe。请在 Unity 菜单执行：一符镇万妖 -> 构建 WebGL 多人客户端。"
    }
    Write-Output "Building Unity WebGL client via $unityExe ..."
    $logFile = Join-Path $clientDir 'Logs\webgl-build.log'
    $proc = Start-Process -FilePath $unityExe -ArgumentList @(
        '-batchmode', '-nographics', '-quit',
        '-projectPath', $clientDir,
        '-buildTarget', 'WebGL',
        '-executeMethod', 'YifuGame.Editor.YifuGameSceneBuilder.BuildWebGLClient',
        '-logFile', $logFile
    ) -Wait -PassThru
    if ($proc.ExitCode -ne 0 -or -not (Test-Path (Join-Path $webglBuildDir 'index.html'))) {
        throw "WebGL 构建失败（ExitCode=$($proc.ExitCode)），请查看日志：$logFile"
    }
}

$env:YIFU_BATTLE_SHARED_SECRET = $SharedSecret
$env:YIFU_BATTLE_ADDR = ":$BattlePort"
$env:YIFU_PLATFORM_ADDR = ":$PlatformPort"
$env:YIFU_BATTLE_HTTP_URL = "http://127.0.0.1:$BattlePort"
$env:YIFU_BATTLE_WS_URL = "ws://127.0.0.1:$BattlePort"
$env:YIFU_PLATFORM_PUBLIC_URL = "http://127.0.0.1:$PlatformPort"
$env:YIFU_REWARDED_AD_ENABLED = "false"

$startedProcs = @()

if (-not (Test-Health "http://127.0.0.1:$BattlePort/healthz")) {
    $battleBin = Join-Path $battleDir 'bin\yifu-battle-server.exe'
    if (Test-Path $battleBin) {
        Write-Output "Starting battle-server ($battleBin) on :$BattlePort ..."
        $startedProcs += Start-Process -FilePath $battleBin -WorkingDirectory $battleDir -WindowStyle Hidden -PassThru
    } else {
        Write-Output "Starting battle-server (go run) on :$BattlePort ..."
        $startedProcs += Start-Process -FilePath "go" -ArgumentList @("run", "./cmd/battle-server") -WorkingDirectory $battleDir -WindowStyle Hidden -PassThru
    }
}

if (-not (Test-Health "http://127.0.0.1:$PlatformPort/healthz")) {
    $platformBin = Join-Path $platformDir 'bin\yifu-platform-server.exe'
    if (Test-Path $platformBin) {
        Write-Output "Starting platform-server ($platformBin) on :$PlatformPort ..."
        $startedProcs += Start-Process -FilePath $platformBin -WorkingDirectory $platformDir -WindowStyle Hidden -PassThru
    } else {
        Write-Output "Starting platform-server (go run) on :$PlatformPort ..."
        $startedProcs += Start-Process -FilePath "go" -ArgumentList @("run", "./cmd/platform-server") -WorkingDirectory $platformDir -WindowStyle Hidden -PassThru
    }
}

if (-not (Test-Health "http://127.0.0.1:$WebBasePort/healthz")) {
    Write-Output "Starting 5-client WebGL HTTP server on :$WebBasePort..:$($WebBasePort+5) ..."
    $startedProcs += Start-Process -FilePath "python" -ArgumentList @(
        $serverScript,
        "--host", "127.0.0.1",
        "--base-port", "$WebBasePort",
        "--build-dir", $webglBuildDir,
        "--api-url", "http://127.0.0.1:$PlatformPort",
        "--ws-url", "ws://127.0.0.1:$BattlePort"
    ) -WorkingDirectory $root -WindowStyle Hidden -PassThru
}

foreach ($checkUrl in @("http://127.0.0.1:$BattlePort/healthz", "http://127.0.0.1:$PlatformPort/healthz", "http://127.0.0.1:$WebBasePort/healthz")) {
    $ok = $false
    for ($i = 0; $i -lt 30; $i++) {
        if (Test-Health $checkUrl) { $ok = $true; break }
        Start-Sleep -Milliseconds 300
    }
    if (-not $ok) { throw "服务启动超时：$checkUrl" }
}

$portalUrl = "http://127.0.0.1:$WebBasePort/"
$clientUrls = @(
    "http://127.0.0.1:$($WebBasePort+1)/?slot=1&hero=hero_daotong&api=http://127.0.0.1:$PlatformPort&ws=ws://127.0.0.1:$BattlePort",
    "http://127.0.0.1:$($WebBasePort+2)/?slot=2&hero=hero_lingyi&api=http://127.0.0.1:$PlatformPort&ws=ws://127.0.0.1:$BattlePort",
    "http://127.0.0.1:$($WebBasePort+3)/?slot=3&hero=hero_leixiu&api=http://127.0.0.1:$PlatformPort&ws=ws://127.0.0.1:$BattlePort",
    "http://127.0.0.1:$($WebBasePort+4)/?slot=4&hero=hero_huofu&api=http://127.0.0.1:$PlatformPort&ws=ws://127.0.0.1:$BattlePort",
    "http://127.0.0.1:$($WebBasePort+5)/?slot=5&hero=hero_jianxia&api=http://127.0.0.1:$PlatformPort&ws=ws://127.0.0.1:$BattlePort"
)

Write-Output "=== 《一符镇万妖》5 WebGL 客户端已就绪 ==="
Write-Output "5开同屏联机控制台: $portalUrl"
for ($i = 0; $i -lt $clientUrls.Count; $i++) {
    Write-Output "客户端 $($i+1): $($clientUrls[$i])"
}

if ($OpenQuadPortal) {
    Start-Process $portalUrl
}
if ($OpenFourTabs) {
    foreach ($u in $clientUrls) { Start-Process $u }
}

if (-not $Background -and $startedProcs.Count -gt 0) {
    Write-Output "按 Enter 键停止本次启动的全部本地服务..."
    [void][Console]::ReadLine()
    foreach ($p in $startedProcs) {
        Stop-Process -Id $p.Id -Force -ErrorAction SilentlyContinue
    }
}
