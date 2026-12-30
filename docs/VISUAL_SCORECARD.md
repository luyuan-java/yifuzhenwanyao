# 《一符镇万妖》实机视觉品质验收记录（Visual Scorecard · Unity 7000 D3D12）

> 采集环境：Unity `7000.0.0b2` / Direct3D 12 / URP 17.7 / `1920×1080` 实时连接本地平台服 (`:18081`) 与独立多人战斗服 (`:18082`)
> 自动化实机冒烟报告：`yifuzhenwanyao-client/IntegrationReports/main-game-smoke-review.json`（**27/27 PASS，0 运行报错，0 粉屏像素**）
> WebGL 构建报告：`yifuzhenwanyao-client/IntegrationReports/webgl-build-report.json`（`Succeeded`，`0 errors`，首包 **0.106 MiB ≤ 4 MiB**）

## 一、八屏实机截屏逐项核验（对照 `spring-ui-131` 预览图）

| 验收画面 | 对照预览基准 | 实测观察与本次实装改进 | 验收状态 |
|---|---|---|---|
| **大厅屏 (`smoke-lobby.png`)** | `preserved/landscape/01-main.webp` | 清理原压在左上角春联门楼上的 3 枚杂乱按钮至左侧铭牌下方；右侧指令卡接入经典 5 圆章系统坞（角色/图鉴/炼器台/外观商城/永不战令）+ 公开房/设置条；点击主角立绘或铭牌直达角色详情 | **通过（零遮挡）** |
| **角色详情屏 (`smoke-character.png`)** | `preserved/landscape/03-character.webp` | 补齐三页签（属性总览 / 道法与连携 / 外观与道伴）+ 围绕主角的 6 格玉槽 + 5 位道友底部切换坞 + 右上翠玉关闭叉 | **通过** |
| **灵影图鉴屏 (`smoke-bestiary.png`)** | `preserved/landscape/10-bestiary-overview.webp` | 复用仓库闲置高清妖魔/首领头像，补齐四分类（全部 15 / 普通小妖 6 / 春节首领 5 / 伴随灵宠 4）3×2 卡片与点击详情破绽反打技巧 | **通过** |
| **三页签设置屏 (`smoke-settings.png`)** | `preserved/landscape/02-settings.webp` | 替换原简陋 ±15% 按钮，接入 4 条真 UGUI 翠玉拖动滑块（背景古筝音乐 / 战斗音效 / 提示音量 / 主音量）+ 画面护眼开关 + 操作指南，已修正 `NotoSansCJKsc` 行高裁切 | **通过** |
| **雕花升级选卡屏 (`smoke-upgrade.png`)** | `functional/landscape/levelup_three.webp` | 切换为仓库既有雕花碧玉大框（`original-base__panel_main`）+ 雕花玉卡（`original-base__card_normal/selected`），整卡可点、零边框碰撞 | **通过** |
| **实战与爆发屏 (`smoke-battle-live.png` / `smoke-battle-ultimate.png`)** | `functional/landscape/survival_hud_normal.webp` | `Yifu/GroundUnlit` 升级日光暖斑与庭院外围渐暗，补齐 `±26.5` 庭院界碑石灯、中心暖金光环与 14 枚低层飘落桃花/金尘粒子；右上「音效/震屏/设置」按钮加宽无压结 | **通过（仍为 2D 俯视庭院，待后续扩充多主题地图）** |
| **结算屏 (`smoke-settlement.png`)** | `preserved/landscape/07-results.webp` + `survival_results_win.webp` | 重构为左立绘灵宠 + 右上 4 格玉框指标卡 + 队友战绩明细与 3 枚所得奖励图标块 + 永不过期战令条 + 翠玉关闭叉 | **通过** |

## 二、硬指标核验

- D3D12/URP 紫/粉屏像素数 = **0**（全部 8 屏实测）
- 编译与 PlayMode 控制台报错数 = **0**（27/27 冒烟检查全绿）
- WebGL / 小游戏代码首包体积 = **0.106 MiB**（远低于 `≤ 4 MiB` 硬上限；CDN 远端资源 `45.76 MiB`）
- 仍需后续迭代的坦诚缺口：战斗主战场目前仍是单一俯视石板庭院（非透视仙山多地图），后加的 2 位英雄 / 3 位新 Boss / 4 只灵宠仍为单帧摇晃动画，BGM/SFX 仍为程序合成（已升级古筝拨弦泛音）。

## 三、2026-12-27 同源 1:1 UI 精修升级记录（参考玄冥 `ui-1to1-same-source-slicing-pipeline` + 本地 Codex `gpt-image-2.6-sunburst` max）

- **同源重绘 7 件核心 UI 资产**（生成回执存盘 `yifuzhenwanyao-client/IntegrationReports/generations/*.generation.json`，全部走 `local_codex_cli`）：
  - `yifu_shell_ornate_window.png` & `yifu_shell_ornate_noclose.png`（`1570×859` 精装雕花碧玉金边大窗母壳，带/无右上翠玉 `×` 圆扣）；
  - `yifu_lobby_card_shell.png`（`680×630` 大厅山门初启雕花宣纸卡）、`yifu_lobby_top_plaque.png`（`880×148` 大厅顶中红灯笼翡翠主匾）；
  - `yifu_hud_status_card.png`（`640×218` 战斗左上状态卡/顶部波次匾）、`yifu_hud_skill_slot.png`（`256×256` 雕花碧玉技能/装备槽）、`yifu_round_medallion.png`（`256×256` 鎏金翠玉圆章）。
- **既有素材缺陷清零**：批量清理 26 张既有 UI 图的不可见 alpha 噪点与左上角浮空红「福」字残影，对称镜像修复 7 张卡片/槽位左上角缺口，并替换破损涂抹的 `preserved-ui__title_plate`、`preserved-ui__section_plate` 与锯齿糊边的 `preserved-ui__close`。
- **代码与字体落地**：切换全局字体为 `LXGWWenKaiLite-Medium.ttf`（全量 UI 字符缺字校验 **0 缺字**），新增 `YifuWindowShell.cs` / `YifuUiFeedback.cs` / `yifu_ui_layout.json`，将全量 16 个弹窗与大厅/战斗 HUD 切换至同源母壳与净边窄按钮，更新 `YifuBuildAndAtlasOptimizer.cs` 收纳 `yifu_*` 入 `YifuUI` SpriteAtlas V2。
- **本轮验证实测结果**：
  - `ClientContractCheck`：**PASS**（85 DTO + 0-P2W 守卫 + **262** 运行时资产 + 20 角色 80 帧 + 36 路由全绿）；
  - 全量 19 个 Runtime C# 脚本 Roslyn 编译：**0 Errors, 0 Warnings**；
  - 7 屏 `1920×1080` 1:1 uGUI 布局+真实 9-slice+实装楷体渲染逐屏比对 `spring-ui-131` 预览图：大厅/设置/角色/图鉴/战斗 HUD/升级选卡/结算全部通过，修正结算战令条贴边、升级卡按钮贴拱底与 `▸` 缺字；
  - **待真机/目标编辑器复拍项**：本机仅装 Unity `7000.0.0a23`（工程锁定 `7000.0.0b2`），未用不匹配 alpha 版本覆盖 `ProjectSettings` 或重跑 `YifuBattleSmokeReview.Run` / WebGL 实机导出；请在装有 Unity `7000.0.0b2` 的机器上运行菜单「一符镇万妖/运行 MainGame 真实联机冒烟截图验收」与「应用客户端包体与图集优化」完成最终实机截屏与图集重打。

## 四、2026-12-27 ~ 2026-12-28 玄冥 1:1 全游 8 屏同源商业级 UI 彻底重构（`ui-commercial-1to1-pipeline` Standard V2）

> 根治前版“脱离母图的通用空框 + 代码硬拼坐标 + 原始纯色进度条 + 二级弹窗混用旧拉伸框”导致的实机观感与预览图脱节问题；已在仓库内与全端五目录同步安装 `ui-commercial-1to1-pipeline` 及 4 项配套 Skill（`.agents/skills/ui-commercial-1to1-pipeline/SKILL.md`），并落地完整管线脚本、离线 8 屏对比审片页与自动化门禁。

### 1. 全游 8 屏商业级母图生成回执（全部走本地已登录 Codex CLI `local_codex_cli`，请求 `gpt-image-2.6-sunburst` / `max`）

| 界面 | 分辨率/通道 | 切片 / 坐标数 | 静态掩码最大差值 | 母图与回执路径（均位于私有美术仓 `yifuzhenwanyao-art`） | 离线真字体 QA 合成图 |
|---|---|---:|---:|---|---|
| **主大厅 (`lobby`)** | `1920×1080` Opaque | 12 / 37 | **0** | `yifuzhenwanyao-art/commercial-1to1/masters/lobby_master_approved.png`（`sha256: d8ef90f4...`）+ `.generation.json` | `yifuzhenwanyao-art/commercial-1to1/qa/lobby_qa_composite.png` |
| **战斗 HUD (`battle_hud`)** | `1920×1080` RGBA 透底 | 16 / 26 | **0** | `yifuzhenwanyao-art/commercial-1to1/masters/battle_hud_master_approved.png`（`sha256: 14aac561...`）+ `.generation.json` | `yifuzhenwanyao-art/commercial-1to1/qa/battle_hud_qa_composite.png` |
| **升级选卡 (`upgrade`)** | `1680×944` RGBA 透底 | 4 / 22 | **0** | `yifuzhenwanyao-art/commercial-1to1/masters/upgrade_master_approved.png`（`sha256: 559c8860...`）+ `.generation.json` | `yifuzhenwanyao-art/commercial-1to1/qa/upgrade_qa_composite.png` |
| **战斗结算 (`settlement`)** | `1680×944` RGBA 透底 | 6 / 21 | **0** | `yifuzhenwanyao-art/commercial-1to1/masters/settlement_master_approved.png`（`sha256: b198d0e2...`）+ `.generation.json` | `yifuzhenwanyao-art/commercial-1to1/qa/settlement_qa_composite.png` |
| **系统设置 & 通用母壳 (`modal_shell`)** | `1680×944` RGBA 透底 | 10 / 10 | **0** | `yifuzhenwanyao-art/commercial-1to1/masters/modal_shell_master_approved.png`（`sha256: b0b15303...`）+ `.generation.json` | `yifuzhenwanyao-art/commercial-1to1/qa/modal_shell_qa_composite.png` |
| **角色详情 (`character`)** | `1680×944` RGBA 透底 | 3 / 20 | **0** | `yifuzhenwanyao-art/commercial-1to1/masters/character_master_approved.png`（`sha256: d97190c7...`）+ `.generation.json` | `yifuzhenwanyao-art/commercial-1to1/qa/character_qa_composite.png` |
| **灵影图鉴 (`bestiary`)** | `1680×944` RGBA 透底 | 3 / 40 | **0** | `yifuzhenwanyao-art/commercial-1to1/masters/bestiary_master_approved.png`（`sha256: 0ede299d...`）+ `.generation.json` | `yifuzhenwanyao-art/commercial-1to1/qa/bestiary_qa_composite.png` |
| **外观百宝阁 (`shop`)** | `1680×944` RGBA 透底 | 4 / 53 | **0** | `yifuzhenwanyao-art/commercial-1to1/masters/shop_master_approved.png`（`sha256: 43a77bbb...`）+ `.generation.json` | `yifuzhenwanyao-art/commercial-1to1/qa/shop_qa_composite.png` |

- **离线 8 屏对比审片页**：`yifuzhenwanyao-art/commercial-1to1/preview-review.html`（逐屏并排对比旧 `spring-ui-131` 预览图、定稿母图与实装楷体 1:1 QA 合成图）；
- **参考图锚点**：全部以本仓 `spring-ui-131` 对应横版参考图（`01-main` / `survival_hud_normal` / `levelup_three` / `07-results` / `02-settings` / `03-character` / `10-bestiary-overview`）为布局基线，并以 `modal_shell_master_approved.png` + 玄冥 `team-ui-main` 工艺参考为统一外框锚点，彻底消除平庸白底表单感；
- **视觉质检闭环**：全部 **8 张** 离线真字体 QA 合成图（使用 `LXGWWenKaiLite-Medium.ttf` 实装楷体）均已高分辨率逐屏肉眼复检，修复清字边缘 12 处微弱残点与 `sub_card_9slice` 顶部接缝，复查全屏 **100% 洁净无残影、无错字、无裁切**。

### 2. 客户端 1:1 装配与自动化门禁实测

- **客户端新增/升级模块**：
  - `Assets/Scripts/Game/YifuUiLayout1to1.cs`：解析 `Resources/DaoUi1to1/{screen}/layout.json`，提供 `PlaceTopLeft` / `PlaceCenteredNative` / `MountFullscreenShell` / `MountSlice` / `MountSliceButton` / `MountText`；
  - `Assets/Scripts/Game/YifuMultiplayerGameController.Commercial1to1.cs`：以 `scale = 1.000` 像素级 1:1 重构全部 **8 大核心界面**（大厅、战斗 HUD、升级三选一、战斗结算、三页签系统设置、角色详情、灵影图鉴、外观百宝阁）；
  - `Assets/Scripts/Game/YifuWindowShell.cs` & `YifuMultiplayerGameController.cs` & `.Panels.cs`：其余二级弹窗（免费炼器台、游历手记、公开开黑房、好友开黑、PVE 战术工坊、快捷预设、战绩收藏、词缀、灵影详卡及大厅组队席位条）全部升级 `modal_shell` (`1680×944`) 母壳、`alpha = 0.85` 压暗遮罩与 4 向无缝 `sub_card_9slice` / `tab_selected` / `tab_normal` / 朱砂宣纸按钮 / 玉质滑块，同时修复游历手记列表行超框宽度（`1340px → 1240px`）；
  - `Assets/Editor/YifuUi1to1FidelityCapture.cs`：覆盖 8 屏 `layout.json` 校验与 7 屏离屏 `1920×1080` 高保真截屏验收菜单（`一符镇万妖/1:1 商业级 UI 离屏高保真截屏验收 (1920x1080)`）；
  - `Assets/Editor/YifuBuildAndAtlasOptimizer.cs`：将 `Assets/Resources/DaoUi1to1` 内 `<= 512px` 切片纳入 `YifuUI.spriteatlasv2`；
  - `Tools/ClientContractCheck/Program.cs`：升级 `VerifyCommercialUi1to1Packs` 强门禁校验覆盖全部 **8 屏**。
- **本轮自动化验证实测结果**：
  - `ClientContractCheck`：**PASS（exit 0）**——85 DTO、0-P2W/零抽卡/反上班守卫、262 既有艺术资产 + **8 屏 `DaoUi1to1` 包（58 切片 + `.meta`、229 坐标、全部 `staticLockDiffMax == 0`）** 全绿；
  - **Roslyn 全量 C# 编译核验**：全部 **21 个 Runtime 脚本** 在 Player 模式与 `UNITY_EDITOR` 模式下均以 **0 Errors, 0 Warnings** 通过编译；新增 Editor 脚本 `YifuUi1to1FidelityCapture.cs` 零错误零警告（预存 `YifuBuildAndAtlasOptimizer.cs` 第 62 行依赖 `UnityEditor.WebGL`，本机 `7000.0.0a23` 未装 WebGL 模块）；
  - **`.meta` 与 GUID 完整性审计**：109 个 `.meta` 检查 **0 缺失、0 孤立、0 重复 GUID**；
  - **红线与上游隔离审计**：仓库内新增代码/脚本/文档 **0 硬编码盘符、0 明文 API Key**；`yifuzhenwanyao-server` 上游改动数保持为 **0**；
  - **待在 Unity `7000.0.0b2` 真机执行项**：本机尚未安装与 `ProjectVersion.txt` 匹配的 Unity `7000.0.0b2`（含 WebGL 模块），切勿用低版本 `7000.0.0a23` 打开工程；请安装 `7000.0.0b2` 后运行菜单「`一符镇万妖/1:1 商业级 UI 离屏高保真截屏验收 (1920x1080)`」与「`一符镇万妖/应用客户端包体与图集优化`」完成最终编辑器内实机截屏落盘。

## 五、2026-12-29 第 9 屏「暂停休整」1:1 商业 UI 与 5 项零肝零氪玩法全栈收官验收

- **第 9 屏商业级母图生成与切片回执**：
  - **实际路由**：`local_codex_cli`（本地已登录 Codex CLI 兜底）；
  - **请求模型与画质**：`gpt-image-2.6-sunburst` / `max`（注：Codex 内置 ImageGen 不回传服务端真实模型遥测字段）；
  - **实际输入参考图**：`yifuzhenwanyao-art/commercial-1to1/masters/modal_shell_master_approved.png`、`yifuzhenwanyao-art/commercial-1to1/masters/settlement_master_approved.png`；
  - **产出路径与校验**：母图 `yifuzhenwanyao-art/commercial-1to1/masters/pause_master_approved.png`（`1680×944` RGBA 透底、四角透明、Git LFS 追踪、`sha256: a49a9e53...`）+ `.generation.json` + 离线真字体 QA 合成图 `yifuzhenwanyao-art/commercial-1to1/qa/pause_qa_composite.png`（采用 BFS 翡翠漫水清字保护顶部鎏金祥云卷角，**`staticLockDiffMax == 0`**，3 切片、7 像素框，已高分辨率肉眼复检零错字/零残点），并更新离线 9 屏审片页 `yifuzhenwanyao-art/commercial-1to1/preview-review.html`。
- **5 项零肝零氪玩法全栈验证实测**：
  - **Go 独立战斗服单测**：`go vet ./...` 零告警；`go test -count=1 ./internal/sim ./internal/httpapi ./internal/tactics` 全绿通过（含新增 4 项单测：`TestUpgradeBanishExcludesCardForeverAndDecrementsCounter`、`TestSoloTruePauseAndTurboSpeedScale`、`TestSoloAiAlliesReviveAndThreeHeroResonance`、`TestSettlementDamageBreakdownBySource`）；
  - **客户端 C# 契约与 1:1 资产门禁（`ClientContractCheck`）**：**PASS（exit 0）**——**86 DTO** 全 `[Serializable]` 零 `Dictionary`、0-P2W/零抽卡/反上班守卫、262 艺术资产 + **9 屏 `DaoUi1to1` 包（61 切片 + `.meta`、236 坐标、全部 `staticLockDiffMax == 0`）** + 全量客户端联机/QoL 符号 wiring 全绿；
  - **Roslyn C# 编译核验**：21 个 Runtime 脚本 Player 模式 **0 Errors, 0 Warnings**；完整 31 脚本 Editor 编译中新增/修改的 `YifuUi1to1FidelityCapture.cs` **0 Errors, 0 Warnings**（仅预存 `YifuBuildAndAtlasOptimizer.cs` 缺本机 `7000.0.0a23` 未安装的 `UnityEditor.WebGL`）；
  - **完整性与红线审计**：`DaoUi1to1` 97 资产 / 97 `.meta`（0 缺失、0 孤立、0 重复 GUID）；`yifuzhenwanyao-server` 上游改动数 **0**；新增代码/脚本 **0 硬编码盘符、0 明文 Key**。

## 六、2026-12-29 一端三风格（`dao_q` / `coc_cartoon` / `native`）× 横竖屏双独立 1:1 商业母图、`SpriteAtlas V2` 9 图集合批、2D 分层骨骼与 Unity `7000.0.0b2` 40 屏 D3D12 实拍终验

### 1. 本机已登录 Codex CLI（`local_codex_cli`，`gpt-image-2.6-sunburst` / `max`）美术母图生成四项来源回执总表

- **生成通道**：100% 经 `scripts/Invoke-ImageApi.ps1 -ForceCodexFallback` 调用本机已登录 Codex CLI（`local_codex_cli`，仓库零明文 OpenAI API Key）；
- **模型与画质规格**：全部锁定 `gpt-image-2.6-sunburst` + `max` 最高画质；
- **实际参考图锚点**：`yifuzhenwanyao-art/commercial-1to1/masters/{lobby,battle_hud,upgrade,settlement,modal_shell}_master_approved.png` 及 `yifuzhenwanyao-client/Assets/Resources/DaoArt/{original-base__hero_daotong,env_battle_ground_01}.png`；
- **成图与 `.generation.json` 回执归档路径（全部纳入 `yifuzhenwanyao-art` Git LFS）**：
  - 横屏商业 UI 母图（`1920×1080` / `1680×944`）：`yifuzhenwanyao-art/themes/{coc_cartoon,native}/masters/{lobby,battle_hud,upgrade,settlement,modal_shell}_master_approved.png`（及对应 `.generation.json`）；
  - 竖屏独立商业 UI 母图（`1080×1920` / `960×1568`）：`yifuzhenwanyao-art/themes/{dao_q,coc_cartoon,native}/ui/portrait/masters/{lobby,battle_hud,upgrade,settlement,modal_shell}_master_approved.png`（及对应 `.generation.json`）；
  - 三风格角色立绘与 2D 分层骨骼部件母图（`1024×1024` RGBA 透底，四角 `alpha == 0`）：`yifuzhenwanyao-art/themes/dao_q/characters/hero_rig_parts_master.png`、`yifuzhenwanyao-art/themes/{coc_cartoon,native}/characters/roster_and_rig_master.png`（及对应 `.generation.json`）；
  - 三风格战场无缝地表与地标母图：`yifuzhenwanyao-art/themes/{coc_cartoon,native}/map/{env_battle_ground,map_landmarks_master}.png`（及对应 `.generation.json`）；
  - 同源三件套离线真字体 QA 审片总台：`yifuzhenwanyao-art/themes/three-themes-review.html` + `yifuzhenwanyao-art/themes/dual_orientation_1to1_manifest.json`（全量 **30 套横竖屏 UI 包 `staticLockDiffMax == 0`**，**3 套 `skeletal_rig_assembled_qa.png` 零断颈/零残边**）。

### 2. Unity `7000.0.0b2` 分主题 `SpriteAtlas V2` 实测回读与 40 屏 1:1 离屏实拍报告

- **`SpriteAtlas V2` 回读核验报告**（`yifuzhenwanyao-client/IntegrationReports/spriteatlas-v2-verify.json`）：
  - `EditorSettings.spritePackerMode` 实测回读值 = **`SpriteAtlasV2`**（`ok = true`）；
  - 9 张分主题 V2 图集全部 `canBindSample == true`、`Padding = 4px`、`Allow Rotation = Off`、`Tight Packing = Off`、`MipMaps = Off`：
    - `dao_q`：`Atlas_UI_Common_dao_q` (`81` sprites) / `Atlas_Icons_dao_q` (`36` sprites) / `Atlas_Combat_dao_q` (`115` sprites)；
    - `coc_cartoon`：`Atlas_UI_Common_coc_cartoon` (`78` sprites) / `Atlas_Icons_coc_cartoon` (`41` sprites) / `Atlas_Combat_coc_cartoon` (`8` sprites)；
    - `native`：`Atlas_UI_Common_native` (`77` sprites) / `Atlas_Icons_native` (`41` sprites) / `Atlas_Combat_native` (`8` sprites)；
  - 双朝向独立显式锚点画布 Prefab：`Assets/Resources/Prefabs/UI/YifuCanvas_Landscape.prefab` (`1920×1080`, `match=1.0`) & `YifuCanvas_Portrait.prefab` (`1080×1920`, `match=0.0`)。
- **Unity `7000.0.0b2` D3D12 40 屏 1:1 实拍核验报告**（`yifuzhenwanyao-client/IntegrationReports/captures-1to1/fidelity_capture_report.json`）：
  - `ok = true`、`editorVersion = "7000.0.0b2"`、`wenkaiTextCount = 1274`、**`nonWenkaiTextCount = 0`**、**`0` 粉屏像素**；
  - 覆盖 `dao_q` 横屏 9 屏 + 竖屏 9 屏、`coc_cartoon` 横屏 5 屏 + 竖屏 5 屏、`native` 横屏 5 屏 + 竖屏 5 屏，以及 **`21:9` 超宽屏 (`2520×1080`)** 与 **`9:19.5` 全面屏 (`1080×2340`)** 显式锚点贴边实测图，全部已逐张与定稿母图肉眼比对 100% 达标。
