<#
.SYNOPSIS
    一键启动《一符镇万妖》本地多人全栈服务（局外平台服 :18081 + 独立多人实时战斗服 :18082）。
    脚本仅使用仓库相对路径，换机 clone 后可直接运行。
#>
param(
    [string]$PlatformAddr = ":18081",
    [string]$BattleAddr = ":18082",
    [string]$SharedSecret = "yifu-dev-shared-secret-change-in-prod",
    [switch]$EnableRewardedAdSlot
)

$ErrorActionPreference = 'Stop'
$root = Resolve-Path (Join-Path $PSScriptRoot '..')
$platformDir = Join-Path $root 'yifuzhenwanyao-server\yifu_platform'
$battleDir = Join-Path $root 'yifuzhenwanyao-battle-server'

$env:YIFU_BATTLE_SHARED_SECRET = $SharedSecret
$env:YIFU_BATTLE_ADDR = $BattleAddr
$env:YIFU_PLATFORM_ADDR = $PlatformAddr
$env:YIFU_BATTLE_HTTP_URL = "http://127.0.0.1$BattleAddr"
$env:YIFU_BATTLE_WS_URL = "ws://127.0.0.1$BattleAddr"
$env:YIFU_PLATFORM_PUBLIC_URL = "http://127.0.0.1$PlatformAddr"
$env:YIFU_REWARDED_AD_ENABLED = if ($EnableRewardedAdSlot) { "true" } else { "false" }

Write-Output "Starting yifuzhenwanyao-battle-server on $BattleAddr ..."
$battleProc = Start-Process -FilePath "go" -ArgumentList @("run", "./cmd/battle-server") -WorkingDirectory $battleDir -PassThru
Write-Output "Starting yifu_platform on $PlatformAddr ..."
$platformProc = Start-Process -FilePath "go" -ArgumentList @("run", "./cmd/platform-server") -WorkingDirectory $platformDir -PassThru

Write-Output "Started PIDs -> battle=$($battleProc.Id), platform=$($platformProc.Id)"
Write-Output "Health checks: http://127.0.0.1$PlatformAddr/healthz  |  http://127.0.0.1$BattleAddr/healthz"
Write-Output "Press Enter to stop both servers..."
[void][Console]::ReadLine()
Stop-Process -Id $battleProc.Id,$platformProc.Id -Force -ErrorAction SilentlyContinue
