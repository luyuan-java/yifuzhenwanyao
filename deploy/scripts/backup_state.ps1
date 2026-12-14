<#
.SYNOPSIS
    《一符镇万妖》平台状态全量/增量定时备份脚本（支持 SHA256 校验与旧备份保留滚动清理，仅用相对路径）。
#>
param(
    [string]$DataFile = ".local-data/yifu_platform_state.json",
    [string]$BackupDir = ".local-data/backups",
    [int]$RetainCount = 30
)

$ErrorActionPreference = "Stop"
$root = Resolve-Path (Join-Path $PSScriptRoot "../..")
$src = if ([System.IO.Path]::IsPathRooted($DataFile)) { $DataFile } else { Join-Path $root $DataFile }
$dstDir = if ([System.IO.Path]::IsPathRooted($BackupDir)) { $BackupDir } else { Join-Path $root $BackupDir }

if (-not (Test-Path $src)) {
    throw "Source state file not found: $src"
}
New-Item -ItemType Directory -Force -Path $dstDir | Out-Null

$stamp = (Get-Date).ToUniversalTime().ToString("yyyyMMddTHHmmssZ")
$srcHash = (Get-FileHash -Algorithm SHA256 -Path $src).Hash
$latestHashFile = Join-Path $dstDir "LATEST.sha256"
if ((Test-Path $latestHashFile) -and ((Get-Content -Raw $latestHashFile).Trim() -eq $srcHash)) {
    Write-Output "SKIP: state unchanged (sha256=$srcHash)"
    exit 0
}

$target = Join-Path $dstDir "yifu_state_$stamp.json"
Copy-Item -Path $src -Destination $target -Force
"$srcHash  $(Split-Path -Leaf $target)" | Set-Content -Path "$target.sha256" -Encoding utf8
$srcHash | Set-Content -Path $latestHashFile -Encoding utf8

# 滚动保留最近 N 份备份
$allBackups = Get-ChildItem -Path $dstDir -Filter "yifu_state_*.json" | Sort-Object Name -Descending
if ($allBackups.Count -gt $RetainCount) {
    $allBackups | Select-Object -Skip $RetainCount | ForEach-Object {
        Remove-Item -Path $_.FullName -Force -ErrorAction SilentlyContinue
        Remove-Item -Path "$($_.FullName).sha256" -Force -ErrorAction SilentlyContinue
    }
}
Write-Output "BACKUP OK: $target (sha256=$srcHash)"
