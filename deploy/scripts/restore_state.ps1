<#
.SYNOPSIS
    《一符镇万妖》平台状态一键校验并原子恢复脚本（先验证 SHA256 与合法 JSON，再安全替换并备份当前状态）。
#>
param(
    [Parameter(Mandatory = $true)]
    [string]$BackupFile,
    [string]$TargetDataFile = ".local-data/yifu_platform_state.json"
)

$ErrorActionPreference = "Stop"
$root = Resolve-Path (Join-Path $PSScriptRoot "../..")
$src = if ([System.IO.Path]::IsPathRooted($BackupFile)) { $BackupFile } else { Join-Path $root $BackupFile }
$dst = if ([System.IO.Path]::IsPathRooted($TargetDataFile)) { $TargetDataFile } else { Join-Path $root $TargetDataFile }

if (-not (Test-Path $src)) { throw "Backup file not found: $src" }

$shaFile = "$src.sha256"
if (Test-Path $shaFile) {
    $expected = ((Get-Content -Raw $shaFile).Trim() -split '\s+')[0]
    $actual = (Get-FileHash -Algorithm SHA256 -Path $src).Hash
    if ($expected -ne $actual) {
        throw "SHA256 mismatch! expected=$expected actual=$actual"
    }
}

# 校验 JSON 完整性
$null = Get-Content -Raw $src | ConvertFrom-Json

New-Item -ItemType Directory -Force -Path (Split-Path -Parent $dst) | Out-Null
if (Test-Path $dst) {
    $preBackup = "$dst.pre_restore_$(Get-Date -Format 'yyyyMMddHHmmss').bak"
    Copy-Item -Path $dst -Destination $preBackup -Force
}
$tmp = "$dst.restore.tmp"
Copy-Item -Path $src -Destination $tmp -Force
Move-Item -Path $tmp -Destination $dst -Force
Write-Output "RESTORE OK: $src -> $dst"
