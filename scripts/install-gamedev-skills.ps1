<#
.SYNOPSIS
    一键安装 luyuan-cpp/gamedev-agent-skills-list 列举的全部 38 个游戏开发 Agent Skill 仓库，
    并同步高价值游戏开发核心技能 + 38 仓总路由 Skill（gamedev-skills-hub）至：
    Codex / Claude Code / Antigravity / Copilot / ~/.agents/skills。

.DESCRIPTION
    两层防截断架构：
      1. 全量仓库层（~/.agents/gamedev-skills-repos/）：全部 38 个仓库 100% 浅克隆落盘（超大仓按稀疏检出仅拉取 SKILL/规则/文档，避免浪费数 GB 演示二进制），并生成 INDEX.json 与 CATALOG.md。
      2. 三端活跃直装层：将与 Unity / UE5 / WebGL-H5 / 2D-3D 美术动画特效 / 游戏 UI / 联机网络 / 手感音频直接相关的精选高频 Skill + 38 仓总路由 Skill 同步到：
         - ~/.agents/skills
         - ~/.codex/skills        （Codex 可直接使用全部游戏开发与美术/UI Skill）
         - ~/.claude/skills       （Claude Code，自动保留原生 ponytail 插件去重）
         - ~/.gemini/config/skills（Antigravity，自动保留原生 ponytail 插件去重）
         - ~/.copilot/skills      （GitHub Copilot）
    安全边界：仅复制纯 Markdown / 规范 / 模板 / 只读检查脚本，不执行任何第三方仓库的 install hook 或未审计二进制。

.PARAMETER SkipClone
    跳过已存在仓库的 git clone，仅重建索引与同步三端活跃目录。

.PARAMETER UpdateExisting
    对已克隆仓库执行 git pull --ff-only 更新。
#>
[CmdletBinding()]
param(
    [switch]$SkipClone,
    [switch]$UpdateExisting
)

$ErrorActionPreference = "Stop"

$userHome = $env:USERPROFILE
$repoBase = Join-Path $userHome ".agents\gamedev-skills-repos"
New-Item -ItemType Directory -Force -Path $repoBase | Out-Null

# 全部 38 个来自 https://github.com/luyuan-cpp/gamedev-agent-skills-list 的仓库清单
$allRepos = @(
    # 1. 一站式全流程 (5)
    @{ Repo = "Donchitos/Claude-Code-Game-Studios"; Category = "all-in-one"; Sparse = $null },
    @{ Repo = "gamedev-skills/awesome-gamedev-agent-skills"; Category = "all-in-one"; Sparse = $null },
    @{ Repo = "htdt/godogen"; Category = "all-in-one"; Sparse = $null },
    @{ Repo = "nexu-io/opengame"; Category = "all-in-one"; Sparse = @(".agents/skills", "library/skills", "library/design/skills", "README.md") },
    @{ Repo = "OpenDCAI/GameFactory-3A"; Category = "all-in-one"; Sparse = $null },

    # 2. 游戏 UI 专项 (5)
    @{ Repo = "majidmanzarpour/threejs-game-skills"; Category = "game-ui"; Sparse = $null },
    @{ Repo = "guiguiyan930-source/game-ui-design-workflow"; Category = "game-ui"; Sparse = $null },
    @{ Repo = "zimo-xiao-zheng/godot-ui-integration"; Category = "game-ui"; Sparse = $null },
    @{ Repo = "winyunq/UnrealMotionGraphicsMCP"; Category = "game-ui"; Sparse = @("Skills", "README.md", "docs") },
    @{ Repo = "nextlevelbuilder/ui-ux-pro-max-skill"; Category = "game-ui"; Sparse = $null },

    # 3. 游戏场景与 3D 资产管线 (6)
    @{ Repo = "arjun988/blender-skills"; Category = "3d-scene"; Sparse = $null },
    @{ Repo = "EL4CTEO/blender-skills"; Category = "3d-scene"; Sparse = $null },
    @{ Repo = "scenario-labs/skills"; Category = "3d-scene"; Sparse = @("skills", ".agents/skills", "README.md") },
    @{ Repo = "achimala/dream-loop"; Category = "3d-scene"; Sparse = $null },
    @{ Repo = "sixtysevenlf/dsh-blender-plugin"; Category = "3d-scene"; Sparse = $null },
    @{ Repo = "viettranx/3dviz-pro-max"; Category = "3d-scene"; Sparse = @("skills", "README.md") },

    # 4. 游戏角色、动画与美术特效 (7)
    @{ Repo = "patch-gg/pixelfx"; Category = "art-vfx"; Sparse = @("skills", "README.md") },
    @{ Repo = "aldegad/sprite-gen"; Category = "art-vfx"; Sparse = @("SKILL.md", "README.md", "scripts", "references") },
    @{ Repo = "xikhar/pixelcore"; Category = "art-vfx"; Sparse = $null },
    @{ Repo = "danielwh2/sprite-stacking"; Category = "art-vfx"; Sparse = $null },
    @{ Repo = "GenielabsOpenSource/spine-animation-ai"; Category = "art-vfx"; Sparse = @("SKILL.md", "README.md", "reskin-app/design-system", "scripts", "references") },
    @{ Repo = "with-pebbly/aseprite-ai-artist"; Category = "art-vfx"; Sparse = @("skills", "README.md") },
    @{ Repo = "majidmanzarpour/blender-game-skills"; Category = "art-vfx"; Sparse = $null },

    # 5. 游戏客户端代码 & 引擎直连 (9)
    @{ Repo = "IvanMurzak/Unity-MCP"; Category = "client-unity"; Sparse = @("README.md", "AGENTS.md", ".claude", "commands", "cli") },
    @{ Repo = "Besty0728/Unity-Skills"; Category = "client-unity"; Sparse = @(".agents/skills", ".claude/skills", "SkillsForUnity", "README.md") },
    @{ Repo = "Unity-Technologies/skills"; Category = "client-unity"; Sparse = $null },
    @{ Repo = "Unity-Technologies/unity-agent-plugin"; Category = "client-unity"; Sparse = $null },
    @{ Repo = "EpicGames/unreal-engine-skills-for-claude-code-plugin"; Category = "client-ue"; Sparse = $null },
    @{ Repo = "quodsoler/unreal-engine-skills"; Category = "client-ue"; Sparse = $null },
    @{ Repo = "thedivergentai/Game-Dev-Agentic-Skills"; Category = "client-godot"; Sparse = @("skills", "README.md") },
    @{ Repo = "jame581/GodotPrompter"; Category = "client-godot"; Sparse = $null },
    @{ Repo = "op7418/guizang-game-skill"; Category = "client-web"; Sparse = @("SKILL.md", "README.md", "references", "assets") },

    # 6. 游戏服务器代码 & 多人联机 (6)
    @{ Repo = "FlameskyDexive/Legends-Of-Heroes"; Category = "server-net"; Sparse = @(".codex/skills", "Packages/cn.etetet.harness/skills", "Packages/cn.etetet.test/skills", "Packages/cn.etetet.unitybridge/skills", "README.md") },
    @{ Repo = "ShrugYu/game-client-to-server-reverse"; Category = "server-net"; Sparse = $null },
    @{ Repo = "HermeticOrmus/claude-code-game-development"; Category = "server-net"; Sparse = $null },
    @{ Repo = "colyseus/skill"; Category = "server-net"; Sparse = $null },
    @{ Repo = "sickn33/antigravity-awesome-skills"; Category = "server-ext"; Sparse = @("CATALOG.md", "README.md", "AGENTS.md") },
    @{ Repo = "alirezarezvani/claude-skills"; Category = "server-ext"; Sparse = @("CLAUDE.md", "README.md", "engineering", "engineering-team", ".claude") }
)

# 检测 git 代理是否可用；若本机代理未开则自动回落直连，不改写全局 ~/.gitconfig
$gitExtra = @("-c", "core.longpaths=true")
$testDirect = $false
try {
    & git ls-remote --exit-code "https://github.com/htdt/godogen.git" HEAD *> $null
    if ($LASTEXITCODE -ne 0) { $testDirect = $true }
} catch {
    $testDirect = $true
}
if ($testDirect) {
    $gitExtra += @("-c", "http.https://github.com.proxy=")
}

function Test-ValidGitRepo([string]$Dir) {
    if (-not (Test-Path (Join-Path $Dir ".git"))) { return $false }
    & git -C $Dir rev-parse --verify HEAD *> $null
    if ($LASTEXITCODE -ne 0) { return $false }
    $items = Get-ChildItem $Dir -Force | Where-Object { $_.Name -ne ".git" }
    return ($items.Count -gt 0)
}

# 1. 拉齐 38 个完整仓库到本地统一库
if (-not $SkipClone) {
    foreach ($entry in $allRepos) {
        $repo = $entry.Repo
        $slug = $repo -replace "/", "__"
        $dest = Join-Path $repoBase $slug
        $url = "https://github.com/$repo.git"

        if (Test-ValidGitRepo $dest) {
            if ($UpdateExisting) {
                Write-Host "[UPDATE] $repo"
                & git @gitExtra -C $dest pull --ff-only *> $null
            } else {
                Write-Host "[EXISTS] $repo"
            }
            continue
        }

        if (Test-Path $dest) {
            Get-ChildItem $dest -Recurse -Force -ErrorAction SilentlyContinue | ForEach-Object {
                try { $_.Attributes = 'Normal' } catch {}
            }
            Remove-Item -Recurse -Force $dest
        }

        Write-Host "[CLONE ] $repo"
        if ($entry.Sparse) {
            & git @gitExtra clone --depth 1 --filter=blob:none --sparse --no-checkout $url $dest
            if ($LASTEXITCODE -ne 0) { throw "Clone failed: $repo" }
            & git @gitExtra -C $dest sparse-checkout init --no-cone
            $patterns = @()
            foreach ($p in $entry.Sparse) {
                $leaf = Split-Path $p -Leaf
                if ($leaf -match "\." -and -not $leaf.StartsWith(".")) {
                    $patterns += "/$p"
                } else {
                    $trim = $p.Trim("/")
                    $patterns += "/$trim/**"
                    $patterns += "/$trim"
                }
            }
            & git @gitExtra -C $dest sparse-checkout set @patterns
            & git @gitExtra -C $dest checkout
            if ($LASTEXITCODE -ne 0) { throw "Checkout failed: $repo" }
        } else {
            & git @gitExtra clone --depth 1 --filter=blob:none $url $dest
            if ($LASTEXITCODE -ne 0) { throw "Clone failed: $repo" }
        }
    }
}

# 2. 用 Python 统一完成：
#    - 生成 ~/.agents/gamedev-skills-repos/INDEX.json 与 CATALOG.md
#    - 生成 3 个聚合路由 Skill（gamedev-skills-hub / claude-code-game-studios / unity-mcp）
#    - 复制全部核心高价值游戏开发 Skill 到 ~/.agents/skills + Codex + Claude Code + Antigravity + Copilot
$pyScript = @'
import json, os, re, shutil, stat

home = os.path.expanduser("~")
repo_base = os.path.join(home, ".agents", "gamedev-skills-repos")

repos_meta = [
    ("Donchitos/Claude-Code-Game-Studios", "一站式全流程", "49岗位Agent+78工作流Skill+14条分目录规则(Unity/UE5/Godot/Networking/UI/AI/Shader)"),
    ("gamedev-skills/awesome-gamedev-agent-skills", "一站式全流程", "79细分游戏Skill+智能路由(12款引擎+手感/UI/音频/相机/Shader/AI)"),
    ("htdt/godogen", "一站式全流程", "双技能引擎指南+2D/3D/音频资产生成"),
    ("nexu-io/opengame", "一站式全流程", "跨20+Agent游戏模板与3C/动画/美术Skill"),
    ("OpenDCAI/GameFactory-3A", "一站式全流程", "3A角色/场景/绑定/动作/VFX全链路QA与生成"),
    ("majidmanzarpour/threejs-game-skills", "游戏UI与Web", "10个Three.js 3D游戏/UI/VFX/移动端适配/QA Skill"),
    ("guiguiyan930-source/game-ui-design-workflow", "游戏UI专项", "中文纯游戏UI垂直工作流(PRD→原型→组件拆解→切图图集)"),
    ("zimo-xiao-zheng/godot-ui-integration", "游戏UI专项", "设计稿转Godot UI与运行时视觉一致性比对"),
    ("winyunq/UnrealMotionGraphicsMCP", "游戏UI专项", "UE5 UMG界面与材质MCP+Skill"),
    ("nextlevelbuilder/ui-ux-pro-max-skill", "游戏UI补强", "高星通用UI/UX配色、层级与设计系统"),
    ("arjun988/blender-skills", "3D场景与资产", "94个Blender专家Skill与导演调度"),
    ("EL4CTEO/blender-skills", "3D场景与资产", "28个CI验证Blender 5.3生产级Skill"),
    ("scenario-labs/skills", "3D场景与资产", "风格统一贴图/场景道具/音频/3D资产与DCC管线"),
    ("achimala/dream-loop", "3D场景与资产", "Blender+生图+Critic多轮自检3D场景迭代"),
    ("sixtysevenlf/dsh-blender-plugin", "3D场景与资产", "GUI Blender建模与事务回滚配方库"),
    ("viettranx/3dviz-pro-max", "3D场景与资产", "交互式Three.js/Blender 3D场景构建"),
    ("patch-gg/pixelfx", "角色动画特效", "244个代码驱动像素风游戏特效与编写Skill"),
    ("aldegad/sprite-gen", "角色动画特效", "2D角色精灵表与动画图集(分状态行/去底/切帧)"),
    ("xikhar/pixelcore", "角色动画特效", "分层动态光照像素风角色/动画/场景/UI"),
    ("danielwh2/sprite-stacking", "角色动画特效", "四视图像素角色转伪3D堆叠精灵"),
    ("GenielabsOpenSource/spine-animation-ai", "角色动画特效", "Spine 2D骨骼自动绑定与动作生成"),
    ("with-pebbly/aseprite-ai-artist", "角色动画特效", "直连Aseprite绘制像素角色与帧动画"),
    ("majidmanzarpour/blender-game-skills", "角色动画特效", "概念图转可绑定3D游戏角色"),
    ("IvanMurzak/Unity-MCP", "客户端-Unity", "Unity Editor直连CLI/MCP/PlayMode闭环测试"),
    ("Besty0728/Unity-Skills", "客户端-Unity", "Unity自动化Skill套件(权限分级/dryRun/回滚)"),
    ("Unity-Technologies/skills", "客户端-Unity", "Unity官方37个生产级Skill(WebGL/SpriteAtlas/TMP/音频/UI/QA)"),
    ("Unity-Technologies/unity-agent-plugin", "客户端-Unity", "Unity官方Agent插件Skill(using-unity)"),
    ("EpicGames/unreal-engine-skills-for-claude-code-plugin", "客户端-UE5", "Epic官方UE5 MCP与工具集Skill"),
    ("quodsoler/unreal-engine-skills", "客户端-UE5", "31个UE5 C++专项Skill(GAS/网络同步/架构/多线程/UMG)"),
    ("thedivergentai/Game-Dev-Agentic-Skills", "客户端-Godot/Bevy", "184个Godot 4.7+与Bevy ECS玩法蓝图Skill"),
    ("jame581/GodotPrompter", "客户端-Godot", "70个Godot 4.x架构与编码规范Skill"),
    ("op7418/guizang-game-skill", "客户端-Web/H5", "中文3D浏览器动作游戏端到端Skill"),
    ("FlameskyDexive/Legends-Of-Heroes", "服务端与双端", "ET 10(.NET 10+Unity)双端实战框架与AI Bridge/YAML Skill"),
    ("ShrugYu/game-client-to-server-reverse", "服务端与双端", "从Unity/UE/Cocos客户端反推协议并生成服务端"),
    ("HermeticOrmus/claude-code-game-development", "服务端与双端", "跨引擎多人网络/游戏架构/性能/AI/特效插件Skill集"),
    ("colyseus/skill", "服务端与双端", "Colyseus v0.18房间制多人后端官方Skill"),
    ("sickn33/antigravity-awesome-skills", "通用后端补充", "51.2k星综合技能索引(CATALOG.md按需检索，禁止整仓盲装)"),
    ("alirezarezvani/claude-skills", "通用后端补充", "31.1k星工程与后端架构技能库(按需检索)"),
]

# 扫描全部 38 仓构建 INDEX.json
catalog = []
total_skills = 0
for repo, cat, summary in repos_meta:
    slug = repo.replace("/", "__")
    root = os.path.join(repo_base, slug)
    skills = []
    if os.path.isdir(root):
        for dp, dns, fns in os.walk(root):
            dns[:] = [x for x in dns if x != ".git"]
            for fn in fns:
                if fn.lower() == "skill.md":
                    fp = os.path.join(dp, fn)
                    rel = os.path.relpath(fp, root)
                    txt = open(fp, encoding="utf-8", errors="ignore").read(1200)
                    nm = os.path.basename(dp) if dp != root else repo.split("/")[-1]
                    m = re.search(r"(?m)^name:\s*(.+)$", txt)
                    if m:
                        nm = m.group(1).strip().strip("\"'")
                    skills.append({"name": nm, "rel": rel.replace("\\", "/")})
    total_skills += len(skills)
    catalog.append({
        "repo": repo,
        "slug": slug,
        "category": cat,
        "summary": summary,
        "installed": os.path.isdir(root),
        "skill_count": len(skills),
        "skills": skills,
    })

with open(os.path.join(repo_base, "INDEX.json"), "w", encoding="utf-8") as f:
    json.dump({"total_repos": len(catalog), "total_skill_files": total_skills, "repos": catalog}, f, indent=2, ensure_ascii=False)

# 生成 CATALOG.md
md_lines = [
    "# 本地已安装游戏开发 Agent Skills 总目录（38 仓全量）",
    "",
    f"> 来源：`https://github.com/luyuan-cpp/gamedev-agent-skills-list`  ",
    f"> 根目录：`~/.agents/gamedev-skills-repos/` | 仓库数：**{len(catalog)}/38** | 已落盘 `SKILL.md`：**{total_skills}**",
    "",
    "| 分类 | 仓库 | 本地目录 | SKILL 数 | 核心覆盖 |",
    "|---|---|---|---:|---|",
]
for c in catalog:
    md_lines.append(f"| {c['category']} | `{c['repo']}` | `{c['slug']}` | {c['skill_count']} | {c['summary']} |")
with open(os.path.join(repo_base, "CATALOG.md"), "w", encoding="utf-8") as f:
    f.write("\n".join(md_lines) + "\n")

# 直接安装到全部 Agent skills 目录的核心游戏开发 Skill 映射: (target_skill_name, source_rel_dir_under_repo_base)
direct_skills = [
    # --- 1. Awesome GameDev Disciplines & Genres (跨引擎核心) ---
    ("gamedev-router", "gamedev-skills__awesome-gamedev-agent-skills/router"),
    ("ai-behavior-trees-utility-ai", "gamedev-skills__awesome-gamedev-agent-skills/skills/disciplines/ai-behavior-trees-utility-ai"),
    ("audio-design", "gamedev-skills__awesome-gamedev-agent-skills/skills/disciplines/audio-design"),
    ("camera-systems", "gamedev-skills__awesome-gamedev-agent-skills/skills/disciplines/camera-systems"),
    ("create-game-assets", "gamedev-skills__awesome-gamedev-agent-skills/skills/disciplines/create-game-assets"),
    ("game-ai", "gamedev-skills__awesome-gamedev-agent-skills/skills/disciplines/game-ai"),
    ("game-feel", "gamedev-skills__awesome-gamedev-agent-skills/skills/disciplines/game-feel"),
    ("game-ui-ux", "gamedev-skills__awesome-gamedev-agent-skills/skills/disciplines/game-ui-ux"),
    ("input-systems", "gamedev-skills__awesome-gamedev-agent-skills/skills/disciplines/input-systems"),
    ("level-design", "gamedev-skills__awesome-gamedev-agent-skills/skills/disciplines/level-design"),
    ("physics-tuning", "gamedev-skills__awesome-gamedev-agent-skills/skills/disciplines/physics-tuning"),
    ("procedural-gen", "gamedev-skills__awesome-gamedev-agent-skills/skills/disciplines/procedural-gen"),
    ("save-systems", "gamedev-skills__awesome-gamedev-agent-skills/skills/disciplines/save-systems"),
    ("shader-programming", "gamedev-skills__awesome-gamedev-agent-skills/skills/disciplines/shader-programming"),
    ("steam-publish", "gamedev-skills__awesome-gamedev-agent-skills/skills/workflows/steam-publish"),
    ("roguelike", "gamedev-skills__awesome-gamedev-agent-skills/skills/genres/roguelike"),
    ("card-game", "gamedev-skills__awesome-gamedev-agent-skills/skills/genres/card-game"),
    ("tower-defense", "gamedev-skills__awesome-gamedev-agent-skills/skills/genres/tower-defense"),
    ("rpg", "gamedev-skills__awesome-gamedev-agent-skills/skills/genres/rpg"),

    # --- 2. Unity (Awesome-GameDev + Official Unity + Besty + Legends-Of-Heroes) ---
    ("unity-animation", "gamedev-skills__awesome-gamedev-agent-skills/skills/unity/unity-animation"),
    ("unity-build-pipeline", "gamedev-skills__awesome-gamedev-agent-skills/skills/unity/unity-build-pipeline"),
    ("unity-csharp-scripting", "gamedev-skills__awesome-gamedev-agent-skills/skills/unity/unity-csharp-scripting"),
    ("unity-input-system", "gamedev-skills__awesome-gamedev-agent-skills/skills/unity/unity-input-system"),
    ("unity-navmesh", "gamedev-skills__awesome-gamedev-agent-skills/skills/unity/unity-navmesh"),
    ("unity-physics", "gamedev-skills__awesome-gamedev-agent-skills/skills/unity/unity-physics"),
    ("unity-scriptableobjects", "gamedev-skills__awesome-gamedev-agent-skills/skills/unity/unity-scriptableobjects"),
    ("unity-tilemap-2d", "gamedev-skills__awesome-gamedev-agent-skills/skills/unity/unity-tilemap-2d"),
    ("optimize-web", "Unity-Technologies__skills/skills/optimize-web"),
    ("manage-sprite-atlas", "Unity-Technologies__skills/skills/manage-sprite-atlas"),
    ("optimize-text-mesh-pro", "Unity-Technologies__skills/skills/optimize-text-mesh-pro"),
    ("optimize-audio", "Unity-Technologies__skills/skills/optimize-audio"),
    ("route-audio-to-mixer-groups", "Unity-Technologies__skills/skills/route-audio-to-mixer-groups"),
    ("craft-game-floors", "Unity-Technologies__skills/skills/craft-game-floors"),
    ("create-ui", "Unity-Technologies__skills/skills/create-ui"),
    ("project-auditor-fixes", "Unity-Technologies__skills/skills/project-auditor-fixes"),
    ("configure-2d-pixel-perfect", "Unity-Technologies__skills/skills/configure-2d-pixel-perfect"),
    ("sprite-editor", "Unity-Technologies__skills/skills/sprite-editor"),
    ("implement-in-app-purchases", "Unity-Technologies__skills/skills/implement-in-app-purchases"),
    ("instrument-game-telemetry", "Unity-Technologies__skills/skills/instrument-game-telemetry"),
    ("build-multiplayer-game", "Unity-Technologies__skills/skills/build-multiplayer-game"),
    ("using-unity", "Unity-Technologies__unity-agent-plugin/skills/using-unity"),
    ("unity-skills", "Besty0728__Unity-Skills/SkillsForUnity/unity-skills~"),
    ("unity-yaml-editing", "FlameskyDexive__Legends-Of-Heroes/.codex/skills/unity-yaml-editing"),

    # --- 3. Unreal Engine 5 (Epic Official + Quodsoler + UMG + Awesome-GameDev) ---
    ("unreal-mcp", "EpicGames__unreal-engine-skills-for-claude-code-plugin/skills/unreal-mcp"),
    ("unreal-skill", "EpicGames__unreal-engine-skills-for-claude-code-plugin/skills/unreal-skill"),
    ("ue-networking-replication", "quodsoler__unreal-engine-skills/skills/ue-networking-replication"),
    ("ue-gameplay-abilities", "quodsoler__unreal-engine-skills/skills/ue-gameplay-abilities"),
    ("ue-actor-component-architecture", "quodsoler__unreal-engine-skills/skills/ue-actor-component-architecture"),
    ("ue-async-threading", "quodsoler__unreal-engine-skills/skills/ue-async-threading"),
    ("ue-ui-umg-slate", "quodsoler__unreal-engine-skills/skills/ue-ui-umg-slate"),
    ("umg-mcp-authoring", "winyunq__UnrealMotionGraphicsMCP/Skills/umg-mcp-authoring"),
    ("umg-material-mcp", "winyunq__UnrealMotionGraphicsMCP/Skills/umg-material-mcp"),
    ("unreal-behavior-trees", "gamedev-skills__awesome-gamedev-agent-skills/skills/unreal/unreal-behavior-trees"),
    ("unreal-cpp-gameplay", "gamedev-skills__awesome-gamedev-agent-skills/skills/unreal/unreal-cpp-gameplay"),
    ("unreal-enhanced-input", "gamedev-skills__awesome-gamedev-agent-skills/skills/unreal/unreal-enhanced-input"),
    ("unreal-niagara", "gamedev-skills__awesome-gamedev-agent-skills/skills/unreal/unreal-niagara"),
    ("unreal-packaging", "gamedev-skills__awesome-gamedev-agent-skills/skills/unreal/unreal-packaging"),

    # --- 4. 游戏 UI 专项 + 通用 UI 补强 ---
    ("game-ui-workflow", "guiguiyan930-source__game-ui-design-workflow/skills/game-ui-workflow"),
    ("game-ui-product-design", "guiguiyan930-source__game-ui-design-workflow/skills/game-ui-product-design"),
    ("game-ui-specification", "guiguiyan930-source__game-ui-design-workflow/skills/game-ui-specification"),
    ("game-ui-page-generator", "guiguiyan930-source__game-ui-design-workflow/skills/game-ui-page-generator"),
    ("game-ui-extension", "guiguiyan930-source__game-ui-design-workflow/skills/game-ui-extension"),
    ("game-ui-component-breakdown", "guiguiyan930-source__game-ui-design-workflow/skills/game-ui-component-breakdown"),
    ("game-ui-sprite-sheet-splitter", "guiguiyan930-source__game-ui-design-workflow/skills/game-ui-sprite-sheet-splitter"),
    ("game-ui-asset-pipeline", "guiguiyan930-source__game-ui-design-workflow/skills/game-ui-asset-pipeline"),
    ("ui-ux-pro-max", "nextlevelbuilder__ui-ux-pro-max-skill/.claude/skills/ui-ux-pro-max"),
    ("godot-ui-integration", "zimo-xiao-zheng__godot-ui-integration"),

    # --- 5. 角色、动画、2D/3D 美术、特效与 Web 游戏 ---
    ("asset-gen", "htdt__godogen/skills/asset-gen"),
    ("engine-guide", "htdt__godogen/skills/engine-guide"),
    ("pixelfx", "patch-gg__pixelfx/skills/pixelfx"),
    ("sprite-gen", "aldegad__sprite-gen"),
    ("pixelcore", "xikhar__pixelcore/skills/pixelcore"),
    ("sprite-stacking", "danielwh2__sprite-stacking/skills/sprite-stacking"),
    ("spine-animation-ai", "GenielabsOpenSource__spine-animation-ai"),
    ("blender-image-to-3d", "majidmanzarpour__blender-game-skills/skills/blender-image-to-3d"),
    ("dream-loop", "achimala__dream-loop"),
    ("blender-modeling", "sixtysevenlf__dsh-blender-plugin/skills/blender-modeling"),
    ("3dviz-pro-max", "viettranx__3dviz-pro-max/skills/3dviz-pro-max"),
    ("guizang-game-skill", "op7418__guizang-game-skill"),
    ("threejs-game-director", "majidmanzarpour__threejs-game-skills/skills/threejs-game-director"),
    ("threejs-aaa-vfx-builder", "majidmanzarpour__threejs-game-skills/skills/threejs-aaa-vfx-builder"),
    ("threejs-qa-release", "majidmanzarpour__threejs-game-skills/skills/threejs-qa-release"),
    ("create-vfx-effects", "OpenDCAI__GameFactory-3A/agent_skills/engine_context/create-vfx-effects"),

    # --- 6. 游戏服务器、多人联机与工作室质量门禁 ---
    ("multiplayer-networking", "HermeticOrmus__claude-code-game-development/plugins/multiplayer-networking/skills/multiplayer-networking"),
    ("game-arch-patterns", "HermeticOrmus__claude-code-game-development/plugins/game-architecture/skills/game-arch-patterns"),
    ("game-perf-patterns", "HermeticOrmus__claude-code-game-development/plugins/performance-optimization/skills/game-perf-patterns"),
    ("game-client-to-server-reverse", "ShrugYu__game-client-to-server-reverse/game-client-to-server-reverse"),
    ("colyseus-multiplayer", "colyseus__skill"),
    ("gamedev-balance-check", "Donchitos__Claude-Code-Game-Studios/.claude/skills/balance-check"),
    ("gamedev-perf-profile", "Donchitos__Claude-Code-Game-Studios/.claude/skills/perf-profile"),
    ("gamedev-security-audit", "Donchitos__Claude-Code-Game-Studios/.claude/skills/security-audit"),
    ("gamedev-soak-test", "Donchitos__Claude-Code-Game-Studios/.claude/skills/soak-test"),
    ("gamedev-launch-checklist", "Donchitos__Claude-Code-Game-Studios/.claude/skills/launch-checklist"),
]

# 目标安装目录：全量统一覆盖 Codex + Claude Code + Antigravity + Copilot + ~/.agents/skills
target_dirs = [
    os.path.join(home, ".agents", "skills"),
    os.path.join(home, ".codex", "skills"),
    os.path.join(home, ".claude", "skills"),
    os.path.join(home, ".gemini", "config", "skills"),
    os.path.join(home, ".copilot", "skills"),
]
for td in target_dirs:
    os.makedirs(td, exist_ok=True)

def force_rm(p):
    def onexc(fn, path, exc):
        os.chmod(path, stat.S_IWRITE)
        fn(path)
    if os.path.exists(p):
        shutil.rmtree(p, onexc=onexc)

def normalize_skill_md(raw_bytes, target_name):
    if b"\x00" in raw_bytes or len(raw_bytes) == 0:
        raise ValueError(f"Corrupted NUL/empty SKILL.md for {target_name}")
    txt = raw_bytes.decode("utf-8", errors="replace").lstrip("\ufeff")
    txt = txt.replace("\r\n", "\n").replace("\r", "\n")

    desc = ""
    body = txt
    if txt.startswith("---\n"):
        m_end = re.search(r"(?m)^---\s*$", txt[4:])
        if m_end:
            fm_raw = txt[4:4 + m_end.start()]
            body = txt[4 + m_end.end():].lstrip("\n")
            try:
                import yaml
                fm = yaml.safe_load(fm_raw)
                if isinstance(fm, dict) and fm.get("description"):
                    desc = str(fm["description"])
            except Exception:
                pass
            if not desc:
                m_desc = re.search(r"(?ms)^description:\s*(.+?)(?=^[a-zA-Z0-9_-]+:|\Z)", fm_raw)
                if m_desc:
                    desc = re.sub(r"^[>|][-+]?\s*", "", m_desc.group(1).strip())

    # 折叠多行空白为单行，去掉首尾引号，限长 160 字符（兼容 Antigravity/Claude/Codex 所有解析器并避免挤爆上下文预算）
    desc = re.sub(r"\s+", " ", desc).strip().strip('"').strip("'")
    if not desc:
        desc = f"Game development skill: {target_name}."
    if len(desc) > 160:
        desc = desc[:157].rstrip() + "..."

    # 清理 Donchitos 相对仓库 hooks 命令占位行（独立安装目录下不存在 ../../hooks/yaml-helper.sh）
    body = re.sub(r'(?m)^!`bash "\$\{CLAUDE_SKILL_DIR\}/../../hooks/yaml-helper\.sh"[^\n]*\n?', '', body)

    # 严格通用 YAML frontmatter：仅保留 name 与单行 JSON 转义 description，LF 换行
    desc_quoted = json.dumps(desc, ensure_ascii=False)
    out = f"---\nname: {target_name}\ndescription: {desc_quoted}\n---\n\n{body.lstrip()}"
    if not out.endswith("\n"):
        out += "\n"
    return out.encode("utf-8")

def copy_skill_dir(src_dir, dst_dir, rename_name):
    os.makedirs(dst_dir, exist_ok=True)
    # 清理旧的多余子文件（不直接整目录删掉重建，避免文件监控瞬间看到空目录）
    src_entries = set()
    for item in os.listdir(src_dir):
        if item in (".git", ".github", "node_modules", "__pycache__"):
            continue
        s = os.path.join(src_dir, item)
        if os.path.isdir(s) and os.path.dirname(src_dir) == repo_base and item not in ("references", "scripts", "templates", "assets", "examples", "rules"):
            continue
        src_entries.add(item)

    for old in list(os.listdir(dst_dir)):
        if old not in src_entries and old != "SKILL.md":
            old_p = os.path.join(dst_dir, old)
            if os.path.isdir(old_p):
                force_rm(old_p)
            else:
                try: os.remove(old_p)
                except OSError: pass

    for item in sorted(src_entries):
        s = os.path.join(src_dir, item)
        d = os.path.join(dst_dir, item)
        if item.lower() == "skill.md" and os.path.isfile(s):
            norm_bytes = normalize_skill_md(open(s, "rb").read(), rename_name)
            tmp_p = os.path.join(dst_dir, ".SKILL.md.tmp")
            with open(tmp_p, "wb") as wf:
                wf.write(norm_bytes)
            os.replace(tmp_p, os.path.join(dst_dir, "SKILL.md"))
        elif os.path.isdir(s):
            force_rm(d)
            shutil.copytree(s, d, ignore=shutil.ignore_patterns(".git", "__pycache__", "*.pyc"))
        else:
            shutil.copy2(s, d)

# 构建 3 个聚合路由器 Skill，放入 staging 目录再同步到 5 端
staging = os.path.join(repo_base, "_generated_hub_skills")
force_rm(staging)
os.makedirs(staging, exist_ok=True)

# Hub 1: gamedev-skills-hub (索引全部 38 仓 / 1518 SKILL.md)
hub_dir = os.path.join(staging, "gamedev-skills-hub")
os.makedirs(hub_dir, exist_ok=True)
hub_table = "\n".join(
    f"| {c['category']} | `{c['repo']}` | `{c['skill_count']}` | `~/.agents/gamedev-skills-repos/{c['slug']}` |"
    for c in catalog
)
open(os.path.join(hub_dir, "SKILL.md"), "w", encoding="utf-8").write(f"""---
name: gamedev-skills-hub
description: >-
  Master router and catalog for all 38 installed GameDev Agent Skill repositories
  from luyuan-cpp/gamedev-agent-skills-list (1,500+ skills across Unity, UE5, Godot,
  Blender, 2D/3D art, Spine, Aseprite, Three.js, multiplayer networking, studio rules).
  Use whenever you need a specialized game-dev skill not already directly loaded.
---

# GameDev Agent Skills Hub (38 Installed Repositories)

All 38 repositories from `https://github.com/luyuan-cpp/gamedev-agent-skills-list` are installed locally under `~/.agents/gamedev-skills-repos/`.

## How to Use

1. Search the machine-readable index: `~/.agents/gamedev-skills-repos/INDEX.json` or human catalog `~/.agents/gamedev-skills-repos/CATALOG.md`.
2. Read the exact `SKILL.md`, rule file, or specialist agent markdown directly from `~/.agents/gamedev-skills-repos/<slug>/...` before implementing.
3. Priority rule: local project `AGENTS.md` always overrides external skill conventions.

## Installed Repositories (38/38)

| Category | Repository | Skills | Local Path |
|---|---|---:|---|
{hub_table}
""")

# Hub 2: claude-code-game-studios (Donchitos 14 Rules + 49 Agents + 78 Skills)
don_dir = os.path.join(staging, "claude-code-game-studios")
os.makedirs(don_dir, exist_ok=True)
open(os.path.join(don_dir, "SKILL.md"), "w", encoding="utf-8").write("""---
name: claude-code-game-studios
description: >-
  Full game studio engineering standards from Donchitos/Claude-Code-Game-Studios:
  14 domain rules (gameplay, networking, UI, AI, shaders, data, tests), 49 studio role agents,
  and 78 workflow skills for Unity, UE5, and Godot. Use for game architecture, multiplayer security,
  shader/UI/gameplay audits, and studio QA/release workflows.
---

# Claude Code Game Studios (Donchitos)

Installed locally at: `~/.agents/gamedev-skills-repos/Donchitos__Claude-Code-Game-Studios/`

## Mandatory Domain Rules (read matching file before editing)
- Gameplay: `.claude/rules/gameplay-code.md` (data-driven config, deltaTime, event decoupling, no UI refs)
- Networking: `.claude/rules/network-code.md` (server authority, packet size/range validation, rate-limited logging, reconciliation)
- UI: `.claude/rules/ui-code.md` (display-only, localization, keyboard+gamepad, safe area, non-blocking)
- AI: `.claude/rules/ai-code.md` (2ms frame budget, telegraph intentions, utility/BT over deep if-else)
- Shaders: `.claude/rules/shader-code.md` (`half`/`mediump` mobile precision, minimize samples/branches/variants)
- Data & Tests: `.claude/rules/data-files.md`, `.claude/rules/test-standards.md`, `.claude/rules/engine-code.md`

## Specialist Agents (49) & Workflow Skills (78)
- Agents: `~/.agents/gamedev-skills-repos/Donchitos__Claude-Code-Game-Studios/.claude/agents/` (`unity-specialist.md`, `unity-ui-specialist.md`, `unity-shader-specialist.md`, `unity-addressables-specialist.md`, `network-programmer.md`, `performance-analyst.md`, `security-engineer.md`, `ue-gas-specialist.md`, `ue-replication-specialist.md`, etc.)
- Skills: `~/.agents/gamedev-skills-repos/Donchitos__Claude-Code-Game-Studios/.claude/skills/`
""")

# Hub 3: unity-mcp (IvanMurzak/Unity-MCP)
umcp_dir = os.path.join(staging, "unity-mcp")
os.makedirs(umcp_dir, exist_ok=True)
open(os.path.join(umcp_dir, "SKILL.md"), "w", encoding="utf-8").write("""---
name: unity-mcp
description: >-
  Unity Editor live MCP & CLI automation reference from IvanMurzak/Unity-MCP:
  inspecting/editing scenes, prefabs, assets, and running PlayMode verification loops.
  Use when connecting an AI agent directly to a running Unity Editor.
---

# Unity-MCP (IvanMurzak/Unity-MCP)

Installed locally at: `~/.agents/gamedev-skills-repos/IvanMurzak__Unity-MCP/`

## Key References
- Overview & installation: `~/.agents/gamedev-skills-repos/IvanMurzak__Unity-MCP/README.md`
- Agent conventions: `~/.agents/gamedev-skills-repos/IvanMurzak__Unity-MCP/AGENTS.md`
- Commands & CLI templates: `~/.agents/gamedev-skills-repos/IvanMurzak__Unity-MCP/commands/` and `cli/`
""")

# 同步所有直装 Skill + 3 个聚合 Hub Skill 到全部 5 个 Agent 目录
installed_count = 0
missing_src = []
hub_list = [
    ("gamedev-skills-hub", hub_dir),
    ("claude-code-game-studios", don_dir),
    ("unity-mcp", umcp_dir),
]

for skill_name, rel_src in direct_skills:
    src = os.path.join(repo_base, rel_src.replace("/", os.sep))
    if not os.path.isdir(src) or not os.path.isfile(os.path.join(src, "SKILL.md")):
        missing_src.append((skill_name, rel_src))
        continue
    for td in target_dirs:
        copy_skill_dir(src, os.path.join(td, skill_name), rename_name=skill_name)
    installed_count += 1

for skill_name, src in hub_list:
    for td in target_dirs:
        copy_skill_dir(src, os.path.join(td, skill_name), rename_name=skill_name)
    installed_count += 1

# 原生 ponytail 插件去重（仅移除 Claude Code / Antigravity skills/ 中的重复副本）
ponytail_names = ["ponytail", "ponytail-audit", "ponytail-debt", "ponytail-gain", "ponytail-help", "ponytail-review"]
if os.path.isdir(os.path.join(home, ".gemini", "config", "plugins", "ponytail", "skills")):
    for pn in ponytail_names:
        force_rm(os.path.join(home, ".gemini", "config", "skills", pn))
claude_cache = os.path.join(home, ".claude", "plugins", "cache", "ponytail")
if os.path.isdir(claude_cache):
    for pn in ponytail_names:
        force_rm(os.path.join(home, ".claude", "skills", pn))

print(f"SYNCED {installed_count} GameDev skills to all 5 agent skill dirs!")
if missing_src:
    print("MISSING SOURCES:", missing_src)

# 严格校验全部 5 端目录中所有同步技能的 SKILL.md 均为合法 UTF-8 + 合法 YAML frontmatter（零 NUL、零缺失字段）
synced_names = [n for n, _ in direct_skills] + [n for n, _ in hub_list]
bad_fm = []
for td in target_dirs:
    n = len([d for d in os.listdir(td) if os.path.isdir(os.path.join(td, d)) and not d.startswith(".")])
    errs = 0
    for sn in synced_names:
        sm = os.path.join(td, sn, "SKILL.md")
        if not os.path.isfile(sm):
            bad_fm.append((td, sn, "MISSING"))
            errs += 1
            continue
        raw = open(sm, "rb").read()
        if b"\x00" in raw or b"\r\n" in raw or not raw.startswith(b"---\n"):
            bad_fm.append((td, sn, "RAW_FORMAT"))
            errs += 1
            continue
        txt = raw.decode("utf-8")
        m_end = re.search(r"(?m)^---\s*$", txt[4:])
        if not m_end:
            bad_fm.append((td, sn, "NO_CLOSING_FM"))
            errs += 1
            continue
        try:
            import yaml
            fm = yaml.safe_load(txt[4:4 + m_end.start()])
            if not isinstance(fm, dict) or not fm.get("name") or not fm.get("description"):
                bad_fm.append((td, sn, "MISSING_KEYS"))
                errs += 1
        except Exception as exc:
            bad_fm.append((td, sn, f"YAML_ERR:{exc}"))
            errs += 1
    print(f"  {td:45} -> {n:4} skills | gamedev_errors={errs}")

if bad_fm:
    print("FRONTMATTER VALIDATION FAILED:", bad_fm[:10])
    raise SystemExit(1)
print("ALL 96 GAMEDEV SKILLS PASSED STRICT FRONTMATTER VALIDATION ACROSS ALL 5 AGENT DIRS!")
'@

$tmpPy = Join-Path $env:TEMP "sync_gamedev_skills.py"
Set-Content -Path $tmpPy -Value $pyScript -Encoding UTF8
python -u $tmpPy
if ($LASTEXITCODE -ne 0) { throw "Python sync failed with exit code $LASTEXITCODE" }
Remove-Item -Force $tmpPy -ErrorAction SilentlyContinue

# 同步本仓 .agents/skills 下的项目专属核心 Skill（xuanming-ui-1to1-fidelity / ui-commercial-1to1-pipeline）至全端目录
$repoSkillsRoot = Join-Path (Split-Path -Parent $PSScriptRoot) ".agents\skills"
if (Test-Path $repoSkillsRoot) {
    $agentTargets = @(
        (Join-Path $userHome ".agents\skills"),
        (Join-Path $userHome ".codex\skills"),
        (Join-Path $userHome ".claude\skills"),
        (Join-Path $userHome ".gemini\config\skills"),
        (Join-Path $userHome ".copilot\skills")
    )
    Get-ChildItem -Path $repoSkillsRoot -Directory | ForEach-Object {
        $sdir = $_
        if (Test-Path (Join-Path $sdir.FullName "SKILL.md")) {
            foreach ($at in $agentTargets) {
                New-Item -ItemType Directory -Force -Path (Join-Path $at $sdir.Name) | Out-Null
                Copy-Item -Force -Recurse (Join-Path $sdir.FullName "*") (Join-Path $at $sdir.Name)
            }
        }
    }
    Write-Output "Synced repository .agents/skills (xuanming-ui-1to1-fidelity & ui-commercial-1to1-pipeline) to all 5 agent skill dirs."
}
