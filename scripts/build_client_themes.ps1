<#
.SYNOPSIS
    《一符镇万妖》一端三风格 + 横竖屏双独立 UI 按构建标志物理裁剪出包脚本（第四节 §4 & 第七节 §1）。
.DESCRIPTION
    支持按 `-GameTheme dao_q|coc_cartoon|native|all` 与 `-Orientation landscape|portrait|both`
    自动物理隔离非目标风格与非目标朝向的 Resources/图集资源（暂移至 Unity 忽略目录 `.ThemeStripStaging~` 并在 finally 100% 恢复），
    注入编译宏 `GAME_THEME_*` 与 `GAME_ORIENTATION_*`，调用 Unity 7000 产出真实可运行构建包，并对 WebGL 构建自动执行首包 <= 4 MiB 审计。
    全脚本仅使用仓库相对路径与 Unity Hub 标准发现机制，零硬编码盘符。
#>
param(
    [ValidateSet('dao_q', 'coc_cartoon', 'native', 'all')]
    [string]$GameTheme = 'dao_q',
    [ValidateSet('landscape', 'portrait', 'both')]
    [string]$Orientation = 'both',
    [ValidateSet('WebGL', 'Win64', 'Android')]
    [string]$Target = 'WebGL',
    [string]$Output = '',
    [string]$UnityExe = ''
)

$ErrorActionPreference = 'Stop'
$repoRoot = (Resolve-Path (Join-Path $PSScriptRoot '..')).Path
$clientDir = Join-Path $repoRoot 'yifuzhenwanyao-client'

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
Write-Host "[BuildThemes] Unity=$unity | Theme=$GameTheme | Orientation=$Orientation | Target=$Target"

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

    # 1. 单风格物理隔离：其余 2 套风格的 Themes/<other> 与 DaoAtlases/Atlas_*_<other>.spriteatlasv2 物理移出包体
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
            # 非 dao_q 单风格出包时物理隔离 dao_q 横屏专属大底壳目录 DaoUi1to1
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
    Write-Host "[BuildThemes] Unity build succeeded ($Target / $GameTheme / $Orientation)."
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
