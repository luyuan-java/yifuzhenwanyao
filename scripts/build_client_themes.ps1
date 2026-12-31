<#
.SYNOPSIS
    《一符镇万妖》配置驱动「主包优先单风格 + 其余风格按需拉取」物理裁剪出包脚本（第四节 §4 & 第七节 §1）。
.DESCRIPTION
    默认读取 `config/theme_package_config.json` 中的 `primaryTheme`（亦可通过 `-PrimaryTheme` / `-GameTheme` 显式指定优先内置风格，如 `dao_q` 或 `coc_cartoon` 或 `native`）：
    1. 先调用 `scripts/export_theme_packs.py` 导出三套风格的跨端单文件按需资源包 `theme-packs/<themeId>/theme_<themeId>.yifupack`（供平台服 `/theme-packs/` 或 CDN 按需拉取）；
    2. 将本次构建选定的 `primaryTheme` 写入 `Assets/Resources/YifuThemeConfig.json`，并把非优先风格的 `Themes/<other>`、`DaoAtlases/Atlas_*_<other>.spriteatlasv2`（及非 `dao_q` 优先时的 `DaoUi1to1`）物理暂移出主包；
    3. 调用 Unity 7000 产出仅含优先内置风格的精简运行包（运行时仍展示全部三套风格，玩家点击其他风格时自动从 `/theme-packs/` 或 CDN 拉取对应 `.yifupack` 并实时热切换）；
    4. `finally` 块 100% 无损恢复暂移资源与默认 `YifuThemeConfig.json`。
    全脚本仅使用仓库相对路径与 Unity Hub 标准发现机制，零硬编码盘符。
#>
param(
    [Alias('PrimaryTheme')]
    [ValidateSet('', 'dao_q', 'coc_cartoon', 'native', 'all')]
    [string]$GameTheme = '',
    [ValidateSet('landscape', 'portrait', 'both')]
    [string]$Orientation = 'both',
    [ValidateSet('WebGL', 'Win64', 'Android')]
    [string]$Target = 'WebGL',
    [string]$ThemeConfig = '',
    [switch]$IncludeOfflineSidecarPacks,
    [string]$Output = '',
    [string]$UnityExe = ''
)

$ErrorActionPreference = 'Stop'
$repoRoot = (Resolve-Path (Join-Path $PSScriptRoot '..')).Path
$clientDir = Join-Path $repoRoot 'yifuzhenwanyao-client'
$cfgPath = if (-not [string]::IsNullOrWhiteSpace($ThemeConfig)) {
    (Resolve-Path $ThemeConfig).Path
} else {
    Join-Path $repoRoot 'config\theme_package_config.json'
}

if (-not (Test-Path -LiteralPath $cfgPath)) {
    throw "未找到主题打包配置文件: $cfgPath"
}
$cfgRaw = Get-Content -LiteralPath $cfgPath -Raw -Encoding UTF8
$cfgObj = $cfgRaw | ConvertFrom-Json

if ([string]::IsNullOrWhiteSpace($GameTheme)) {
    if ($cfgObj.bundleAllInBasePackage -eq $true) {
        $GameTheme = 'all'
    } elseif (-not [string]::IsNullOrWhiteSpace($cfgObj.primaryTheme)) {
        $GameTheme = $cfgObj.primaryTheme.Trim().ToLowerInvariant()
    } else {
        $GameTheme = 'dao_q'
    }
}

$effectivePrimary = if ($GameTheme -eq 'all') {
    if (-not [string]::IsNullOrWhiteSpace($cfgObj.primaryTheme)) { $cfgObj.primaryTheme.Trim().ToLowerInvariant() } else { 'dao_q' }
} else {
    $GameTheme
}

function Resolve-UnityEditorExe([string]$ExplicitExe) {
    if (-not [string]::IsNullOrWhiteSpace($ExplicitExe) -and (Test-Path $ExplicitExe)) {
        return (Resolve-Path $ExplicitExe).Path
    }
    $verTxt = Join-Path $clientDir 'ProjectSettings\ProjectVersion.txt'
    $preferredVer = ''
    if (Test-Path $verTxt) {
        $raw = Get-Content -Raw -Encoding UTF8 $verTxt
        if ($raw -match 'm_EditorVersion:\s*([^\r\n]+)') {
            $preferredVer = $Matches[1].Trim()
        }
    }
    $searchRoots = @((Join-Path $env:ProgramFiles 'Unity\Hub\Editor'))
    $hubCfg = Join-Path $env:APPDATA 'UnityHub\secondaryInstallPath.json'
    if (Test-Path $hubCfg) {
        $sec = (Get-Content -Raw -Encoding UTF8 $hubCfg).Trim().Trim('"').Replace('\\', '\')
        if ($sec) { $searchRoots = @($sec) + $searchRoots }
    }
    foreach ($sr in $searchRoots) {
        if (-not (Test-Path $sr)) { continue }
        if ($preferredVer) {
            $exact = Join-Path $sr (Join-Path $preferredVer 'Editor\Unity.exe')
            if (Test-Path $exact) { return $exact }
        }
        $found = Get-ChildItem -Path $sr -Directory -ErrorAction SilentlyContinue |
            Sort-Object Name -Descending |
            ForEach-Object { Join-Path $_.FullName 'Editor\Unity.exe' } |
            Where-Object { Test-Path $_ } |
            Select-Object -First 1
        if ($found) { return $found }
    }
    throw "未自动找到 Unity.exe（目标版本 $preferredVer），请确认 Unity Hub 已安装对应编辑器。"
}

$unity = Resolve-UnityEditorExe $UnityExe
Write-Host "[BuildThemes] Unity=$unity | PrimaryTheme=$effectivePrimary (PackMode=$GameTheme) | Orientation=$Orientation | Target=$Target"

# 0. 在物理剥离前先导出全量三套风格的按需 `.yifupack` 资源包（供平台服 `/theme-packs/` 或 CDN 按需下发）
$exportScript = Join-Path $repoRoot 'scripts\export_theme_packs.py'
& python $exportScript --config $cfgPath --no-sync-client-config
if ($LASTEXITCODE -ne 0) {
    throw "导出按需主题资源包 (.yifupack) 失败！"
}

$clientThemeCfgPath = Join-Path $clientDir 'Assets\Resources\YifuThemeConfig.json'
$originalClientCfgBytes = if (Test-Path -LiteralPath $clientThemeCfgPath) { [System.IO.File]::ReadAllBytes($clientThemeCfgPath) } else { $null }

$stagingRoot = Join-Path $clientDir 'Assets\.ThemeStripStaging~'
$movedPairs = New-Object System.Collections.Generic.List[object]

function Stage-OutIfPresent([string]$RelAssetPath) {
    $src = Join-Path $clientDir ($RelAssetPath -replace '/', [System.IO.Path]::DirectorySeparatorChar)
    if (-not (Test-Path $src)) { return }
    $dst = Join-Path $stagingRoot ($RelAssetPath -replace '/', [System.IO.Path]::DirectorySeparatorChar)
    $dstParent = Split-Path -Parent $dst
    if ($dstParent) { New-Item -ItemType Directory -Force -Path $dstParent | Out-Null }
    Move-Item -Force -Path $src -Destination $dst
    $movedPairs.Add([pscustomobject]@{ Src = $src; Dst = $dst })
    $srcMeta = $src + '.meta'
    if (Test-Path $srcMeta) {
        $dstMeta = $dst + '.meta'
        Move-Item -Force -Path $srcMeta -Destination $dstMeta
        $movedPairs.Add([pscustomobject]@{ Src = $srcMeta; Dst = $dstMeta })
    }
}

try {
    if (Test-Path $stagingRoot) {
        Remove-Item -Recurse -Force $stagingRoot
    }

    # 将本次构建的优先主题写入 Resources/YifuThemeConfig.json（UTF-8 无 BOM）
    $cfgObj.primaryTheme = $effectivePrimary
    $cfgObj.bundleAllInBasePackage = ($GameTheme -eq 'all')
    $buildCfgJson = ($cfgObj | ConvertTo-Json -Depth 8) + "`n"
    [System.IO.File]::WriteAllText($clientThemeCfgPath, $buildCfgJson, (New-Object System.Text.UTF8Encoding($false)))

    # 1. 主包单风格优先物理隔离：仅保留优先风格的资源进主包，其余 2 套风格走运行时 `.yifupack` 按需拉取
    $allThemes = @('dao_q', 'coc_cartoon', 'native')
    if ($GameTheme -ne 'all') {
        foreach ($th in $allThemes) {
            if ($th -ne $GameTheme) {
                Stage-OutIfPresent "Assets/Resources/Themes/$th"
                foreach ($cat in @('UI_Common', 'Icons', 'Combat')) {
                    Stage-OutIfPresent "Assets/Resources/DaoAtlases/Atlas_${cat}_${th}.spriteatlasv2"
                }
            }
        }
        if ($GameTheme -ne 'dao_q') {
            # 非 dao_q 作为优先主包时，物理移出 dao_q 横屏大底壳目录 DaoUi1to1（已完整打入 theme_dao_q.yifupack 按需包）
            Stage-OutIfPresent "Assets/Resources/DaoUi1to1"
        }
    }

    # 2. 单朝向物理隔离：-Orientation landscape 排除竖屏母壳；-Orientation portrait 排除横屏母壳
    $orientThemes = if ($GameTheme -eq 'all') { $allThemes } else { @($GameTheme) }
    if ($Orientation -eq 'landscape') {
        foreach ($th in $orientThemes) {
            Stage-OutIfPresent "Assets/Resources/Themes/$th/ui/portrait"
        }
    } elseif ($Orientation -eq 'portrait') {
        foreach ($th in $orientThemes) {
            Stage-OutIfPresent "Assets/Resources/Themes/$th/ui/landscape"
            Stage-OutIfPresent "Assets/Resources/Themes/$th/ui/lobby"
            Stage-OutIfPresent "Assets/Resources/Themes/$th/ui/battle_hud"
            Stage-OutIfPresent "Assets/Resources/Themes/$th/ui/upgrade"
            Stage-OutIfPresent "Assets/Resources/Themes/$th/ui/settlement"
            Stage-OutIfPresent "Assets/Resources/Themes/$th/ui/modal_shell"
        }
        if ($GameTheme -eq 'all' -or $GameTheme -eq 'dao_q') {
            Stage-OutIfPresent "Assets/Resources/DaoUi1to1"
        }
    }

    $reportsDir = Join-Path $clientDir 'IntegrationReports'
    New-Item -ItemType Directory -Force -Path $reportsDir | Out-Null
    $logFile = Join-Path $reportsDir "unity-build-${Target}-${GameTheme}-${Orientation}.log"

    $argList = @(
        '-batchmode',
        '-nographics',
        '-quit',
        '-projectPath', $clientDir,
        '-executeMethod', 'YifuArt.Editor.YifuBuildAndAtlasOptimizer.BuildConfiguredThemePackage',
        '-GameTheme', $GameTheme,
        '-Orientation', $Orientation,
        '-YifuTarget', $Target,
        '-logFile', $logFile
    )
    if (-not [string]::IsNullOrWhiteSpace($Output)) {
        $argList += @('-YifuOutput', $Output)
    }

    $proc = Start-Process -FilePath $unity -ArgumentList $argList -PassThru -WindowStyle Hidden
    $proc.WaitForExit()
    if ($proc.ExitCode -ne 0) {
        $tail = if (Test-Path $logFile) { (Get-Content $logFile -Tail 60) -join "`n" } else { 'no log' }
        throw "Unity 批处理构建失败 (exit=$($proc.ExitCode)):`n$tail"
    }
    Write-Host "[BuildThemes] Unity build succeeded ($Target / PrimaryTheme=$effectivePrimary / $Orientation)."
} finally {
    function Restore-StagedEntry([string]$DstPath, [string]$SrcPath) {
        if (-not (Test-Path -LiteralPath $DstPath)) { return }
        if (Test-Path -LiteralPath $DstPath -PathType Container) {
            if (Test-Path -LiteralPath $SrcPath -PathType Container) {
                Get-ChildItem -LiteralPath $DstPath -Force | ForEach-Object {
                    Restore-StagedEntry $_.FullName (Join-Path $SrcPath $_.Name)
                }
                Remove-Item -LiteralPath $DstPath -Recurse -Force -ErrorAction SilentlyContinue
            } else {
                $pDir = Split-Path -Parent $SrcPath
                if ($pDir -and -not (Test-Path -LiteralPath $pDir)) {
                    New-Item -ItemType Directory -Force -Path $pDir | Out-Null
                }
                [System.IO.Directory]::Move($DstPath, $SrcPath)
            }
        } else {
            $pDir = Split-Path -Parent $SrcPath
            if ($pDir -and -not (Test-Path -LiteralPath $pDir)) {
                New-Item -ItemType Directory -Force -Path $pDir | Out-Null
            }
            if (Test-Path -LiteralPath $SrcPath) {
                Remove-Item -LiteralPath $SrcPath -Force
            }
            [System.IO.File]::Move($DstPath, $SrcPath)
        }
    }

    # 严格逆序恢复被隔离的资源目录与 .meta，根绝 Move-Item 同名目录嵌套问题
    for ($i = $movedPairs.Count - 1; $i -ge 0; $i--) {
        $pair = $movedPairs[$i]
        Restore-StagedEntry $pair.Dst $pair.Src
    }
    if (Test-Path $stagingRoot) {
        Remove-Item -Recurse -Force -ErrorAction SilentlyContinue $stagingRoot
    }
    if ($null -ne $originalClientCfgBytes) {
        [System.IO.File]::WriteAllBytes($clientThemeCfgPath, $originalClientCfgBytes)
    } else {
        [System.IO.File]::Copy($cfgPath, $clientThemeCfgPath, $true)
    }
}

if ($IncludeOfflineSidecarPacks -and $GameTheme -ne 'all') {
    $buildDir = if (-not [string]::IsNullOrWhiteSpace($Output)) {
        $fullOut = Join-Path $clientDir $Output
        if ($Target -eq 'WebGL') { $fullOut } else { Split-Path -Parent $fullOut }
    } elseif ($Target -eq 'Win64') {
        Join-Path $clientDir "Builds\Win64_${GameTheme}_${Orientation}"
    } elseif ($Target -eq 'Android') {
        Join-Path $clientDir "Builds\Android_${GameTheme}_${Orientation}"
    } else {
        Join-Path $clientDir "Builds\WebGL_${GameTheme}_${Orientation}"
    }
    $sidecarDst = Join-Path $buildDir 'ThemePacks'
    New-Item -ItemType Directory -Force -Path $sidecarDst | Out-Null
    foreach ($th in @('dao_q', 'coc_cartoon', 'native')) {
        if ($th -ne $GameTheme) {
            Copy-Item -Recurse -Force (Join-Path $repoRoot "theme-packs\$th") (Join-Path $sidecarDst $th)
        }
    }
    Write-Host "[BuildThemes] Copied non-primary on-demand sidecar packs into $sidecarDst"
}

if ($Target -eq 'WebGL') {
    $resolvedOut = if (-not [string]::IsNullOrWhiteSpace($Output)) {
        Join-Path $clientDir $Output
    } elseif ($GameTheme -eq 'dao_q' -and $Orientation -eq 'both') {
        Join-Path $clientDir 'Builds\WebGL'
    } else {
        Join-Path $clientDir "Builds\WebGL_${GameTheme}_${Orientation}"
    }
    $auditScript = Join-Path $repoRoot 'scripts\audit_webgl_budget.py'
    & python $auditScript --dir $resolvedOut
    if ($LASTEXITCODE -ne 0) {
        throw "WebGL 首包 <= 4 MiB 审计未通过！"
    }
}
