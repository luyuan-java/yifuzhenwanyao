# 《一符镇万妖》5 维度深度审计与优化清单（GameDev Skills 驱动）

> 审计基准：根仓与各子模块当前代码状态 + `AGENTS.md` 必装 38 仓 GameDev Skills（`gamedev-skills-hub` / `gamedev-balance-check` / `roguelike` / `rpg` / `ai-behavior-trees-utility-ai` / `multiplayer-networking` / `gamedev-soak-test` / `gamedev-security-audit` / `manage-sprite-atlas` / `optimize-web` / `optimize-text-mesh-pro` / `game-ui-ux` / `game-perf-patterns` / `game-feel` / `create-vfx-effects` / `audio-design` / `route-audio-to-mixer-groups`）。
> 本文档严格遵守良心商业化、零 Pay-to-Win、零强插广告、反「像上班」与零拒审红线，仅记录已落盘实测证据，不重复总控已完成项（`link.xml`、`LateUpdate` 帧率无关相机与 `trauma^2` 震屏、`CS0165` 修复、`room.go` 非有限输入守卫）。

---

## 一、审计前基线实测数据（2026-12-09）

| 检查项 | 命令/目标 | 实测结果 |
|---|---|---|
| 战斗服单测 | `go test -v -count=1 ./...` (`yifuzhenwanyao-battle-server`) | **PASS**（`httpapi` 2 用例、`sim` 10 用例全绿） |
| 平台服单测 | `go test -v -count=1 ./...` (`yifuzhenwanyao-server/yifu_platform`) | **PASS**（含 `TestZeroP2WAndComplianceCatalogGuardrails` 等全绿） |
| 客户端契约与资产审计 | `ClientContractCheck.csproj` (`yifuzhenwanyao-client`) | **PASS**（69 个 `[Serializable]` DTO、0 Dictionary、251 个运行时图元 / 16 角色 / 64 帧） |
| 全栈 E2E 联调 | `scripts/run_e2e_fullstack.py` | **PASS**（`[1/6]` ~ `[6/6]` 含 2 人/4 人/1v1 斗法、轮换玩法、游历书架/凑齐特惠/1h 试玩/房间同庆全绿） |
| WebGL 现有包体基线 | `yifuzhenwanyao-client/Builds/WebGL/Build` | **88.91 MB** 未压缩（`WebGL.data` 47.78 MB + `WebGL.wasm` 40.77 MB + `WebGL.framework.js` 0.34 MB + `WebGL.loader.js` 0.02 MB） |
| `Resources/` 资产结构 | `yifuzhenwanyao-client/Assets/Resources` | `DaoArt` 245 文件 87.51 MB；`DaoFonts` 2 文件 21.26 MB（其中 `NotoSansCJKsc-Regular.otf` 15.68 MB、`MaShanZheng-Regular.ttf` 5.59 MB） |

---

## 二、5 维度 P0 / P1 / P2 问题与优化清单

### 维度①：代码、联机与客户端性能（`multiplayer-networking` / `gamedev-soak-test` / `game-perf-patterns` / `manage-sprite-atlas` / `optimize-web` / `gamedev-security-audit`）

| 优先级 | 所在位置 | 问题描述与依据 | 拟定可验证优化方案 | 落地状态 |
|---|---|---|---|---|
| **P0** | `yifuzhenwanyao-battle-server/internal/sim/room.go` (`run`) | 仅在 `r.settled && r.connectedCount() == 0` 时累加 `idleEmptySec` 退出；若房间创建后玩家未连入、或未结算全员掉线，房间协程与 `RoomManager.rooms` 条目永不释放，导致长稳内存/goroutine 泄漏（`gamedev-soak-test`）。 | 为 `!r.settled && r.connectedCount() == 0` 增加空房超时回收（如 90s），且玩家重连（`connectedCount() > 0`）时清零 `idleEmptySec`，并补单测。 | 本轮落地 |
| **P0** | `yifuzhenwanyao-battle-server/internal/sim/room.go` (`stepPickups`) & `monsters.go` (`onMonsterKilled`) | 每次击杀必掉 `xp` 且 35% 掉 `coin`，无上限、无过期/聚合；长局或离线挂机压测会导致 `r.pickups` 与 10Hz `BattleSnapshot.Pickups` 切片无限膨胀。 | 设定场内散落掉落物安全上限与旧经验/灵石向近邻同队吸并聚合机制，防快照与 GC 爆涨，并补单测。 | 本轮落地 |
| **P0** | `yifuzhenwanyao-battle-server/internal/sim/room.go` (`applyUpgradeChoice`) | `passive_cooldown` 使用 `math.Max(0.45, cooldownMult*0.88)`；当玩家凭借法宝/阵法/本周五行已低于 `0.45`（最低 `0.40`）时，选升级反而把冷却**拉高回 `0.45`**（数值倒退 Bug）。 | 保留既有更低冷却下限：`math.Min(cur, math.Max(0.40, cur*0.88))`，并补单测。 | 本轮落地 |
| **P0** | `yifuzhenwanyao-client/Assets/Scripts/ArtActor.cs` (`Update`) & `YifuMultiplayerGameController.cs` | 角色 `sortingOrder = 1000 - Mathf.RoundToInt(y * 100)`，场地 `y ∈ [-28, 28]` 时范围为 `[-1800, 3800]`；而阴影(`100`)、阵法/复活圈(`800/820`)、弹幕(`1500`)、血条(`1900`) 均写死在该区间内，导致北部(`y>9`)角色钻到地板阴影下、南部(`y<-5`)角色遮挡弹幕与血条！ | 统一全局渲染深度层带：地面(`-12000`)、地表阵法/阴影(`-11000` 及角色相对 `-1`)、实体(`-Mathf.RoundToInt(y*100)`)、弹幕(`+4000`)、飘血条(`+5000/+5001`)。 | 本轮落地 |
| **P0** | `yifuzhenwanyao-client/Assets/Scripts/Game/YifuMultiplayerGameController.cs` (`SyncSimpleSprites` / `SyncPickupSprites` / `SyncZones` / 怪物与血条同步 / `BuildBattleArenaWorld`) | 弹幕、掉落、阵区、怪物、血条每帧高频 `new GameObject`/`Destroy` 无对象池；每局重新 `new Mesh { name = "YifuGroundQuad" }` 未销毁导致原生内存泄漏；10Hz 快照反序列化与同步每次 `new HashSet` / `new List` / 字符串拼接。 | 引入轻量静态类型池与复用的集合容器，统一在 `ClearBattleWorld()` 回收销毁；复用并及时 `Destroy` 地面动态 `Mesh`。 | 本轮落地 |
| **P0** | `yifuzhenwanyao-client/ProjectSettings/EditorSettings.asset` & `GraphicsSettings.asset` & `Assets/Resources/DaoFonts` | `m_SpritePackerMode: 0` 未启用 SpriteAtlas V2（UI 与战斗散图零合批）；`MaShanZheng-Regular.ttf`（**5.59 MB**）放在 `Resources/DaoFonts/` 下却零运行时加载，白白打进 `WebGL.data`；Shader 裁剪开关全关且 `StripUnusedMeshComponents: 0`。 | 启用 `SpriteAtlasV2` 预构建打包（`manage-sprite-atlas`）；将未运行加载字体移出 `Resources/` 并同步检查 `DaoProjectBuilder.cs`；开启安全级别的 Shader/Mesh/Managed 裁剪（`optimize-web`）。 | 本轮落地（核验包体与合批安全） |
| **P1** | `yifuzhenwanyao-battle-server/internal/sim/room.go` (`buildSnapshot`) | `ModeDoufa` / `ModePolarityDoufa` 双方分居 `x=-70` 与 `x=+70` 隔离区，但快照把两队全部怪物、弹幕、掉落、阵区推给每名玩家，浪费约 50% 带宽与客户端渲染压力（`multiplayer-networking`）。 | 斗法模式下按玩家所属阵营仅下发本阵营隔离区的怪物/阵区/掉落/弹幕（保留对局比分与双方玩家状态摘要），并补单测验证隔离与同步正确性。 | 本轮落地 |
| **P1** | `yifuzhenwanyao-server/yifu_platform/internal/service/matchmaking.go` & `platform.go` | `mmMatched` 匹配置换票据、已结束的 `rooms` 与 `tokenToPlayer` 随运行时间持续累积无清理上限（`gamedev-soak-test`）。 | 增加已完成/过期匹配票据与长时间已结算冷房间的有界清理，并补单测。 | 本轮落地 |
| **P2** | `yifuzhenwanyao-battle-server/internal/sim/room.go` | 战斗循环对 `r.players` map 直接遍历，Go 随机遍历序导致日志/技能状态结算顺序非确定性。 | 关键战局循环改用已维护的 `r.playerOrder` 切片顺序迭代。 | 本轮落地 |

---

### 维度②：策划文档、构筑协同与数值平衡（`gamedev-balance-check` / `roguelike` / `rpg` / `ai-behavior-trees-utility-ai`）

| 优先级 | 所在位置 | 问题描述与依据 | 拟定可验证优化方案 | 落地状态 |
|---|---|---|---|---|
| **P1** | `yifuzhenwanyao-battle-server/internal/sim/catalog.go` (`BuildUpgradeCardsForMode`) | 当玩家所有武器/被动满级（`MaxLevel: 5`）后，`eligible` 为空会回退塞入 `UpgradePool[:3]`，导致武器突破 5 级上限继续叠级，破坏数值封顶。 | 满级池枯竭时改为提供「聚灵回元（回血 + 灵石）」保底修为选项或清空无效突破卡，严格守住 `MaxLevel`。 | 本轮落地 |
| **P1** | `yifuzhenwanyao-battle-server/internal/sim/monsters.go` (`stepSpawning`) | 第 8 波关底 Boss（`StageBossSpec` / `BossThunderDrakeSpec`）使用写死 `scale = 1.0`，导致 4~5 人联机时 Boss 血量相对队伍 DPS 偏脆（仅够数秒集火）；同时第 6 波精英 Boss 未受 `earlyShift` 节奏调节。 | 按出战人数对第 8 波关底 Boss 做平滑难度缩放（单人保持 `1.0` 不增负，多人适度增强），确保机制与二阶段转阶段能够充分演绎；同步补第 6 波节奏，并补单测。 | 本轮落地 |
| **P1** | `yifuzhenwanyao-battle-server/internal/sim/combat.go` (`firePlayerWeapons`) | 1) `hero_lingyi` 初始 `weapon_gourd` 每 3 次发射才生成灵露圈（`volley%3==0`）且每次脉冲击伤仅 `dmg/4`，叠加上灵医全英雄最低移速 `4.3`，前期清怪节奏显著落后于飞剑/天雷；2) `weapon_shuriken` 围绕半径 `2.1`、判定半径 `0.7` 存在近身 `<1.4m` 贴脸盲区。 | 适当提升灵露圈对怪脉冲击伤权重（保证辅助不失前期刷怪手感），并略微收敛八卦旋镖近身盲区（增大判定或调优轨道半径），保持原有技能上限与协同乐趣。 | 本轮落地 |
| **P1** | `yifuzhenwanyao-battle-server/internal/sim/boss_ai.go` (`stepBoss` / `MiniBossSpec`) | 1) 在 `guard_furnace` 护炉守阵玩法中，只要 Boss 当帧朝灵炉走（`targetIsFurnace == true`），`stepBoss` 直接跳过全部 Boss 技能释放，导致 Boss 在炉边哑火；2) `MiniBossSpec` 独立硬编码单技能 `boss_slam`，未接入多技能 Utility 决策与风筝/连招节奏。 | 当 `nearestTarget != nil` 时允许 Boss 在护炉行进间隙对最近修士择机施法；为 `MiniBossSpec` 补齐次要破阵技能纳入 `boss_ai.go` 统一 Utility 效用评估，并补单测。 | 本轮落地 |
| **P2** | `yifuzhenwanyao-server/yifu_platform/internal/domain` & `GAMEPLAY_DESIGN.md` | 5 维度审计与长局平衡参数应在策划/进展文档与测试中对齐，确保单人/多人掉率与游历通行证永不过期体验一致。 | 在测试验证后同步更新 `docs/PROGRESS.md` 与本审计报告实测数值。 | 随验收落地 |

---

### 维度③：UI / UX 与字体排版（`game-ui-workflow` / `game-ui-ux` / `optimize-text-mesh-pro`）

| 优先级 | 所在位置 | 问题描述与依据 | 拟定可验证优化方案 | 落地状态 |
|---|---|---|---|---|
| **P1** | `yifuzhenwanyao-client/Assets/Scripts/Game/YifuMultiplayerGameController.cs` (`BuildLobbyCanvas` / 弹窗构建) & `SafeAreaFitter.cs` | 1) 大厅全屏背景放在 `safeRoot` 内，刘海屏/异形屏边缘会露出黑边/底色；2) 升级三选一、法宝锻造、赠礼、Boss 投票、结算等弹窗打开时未锁定底层 `CanvasGroup.interactable`，手柄/键盘方向键焦点可能穿出弹窗误触背景按钮；3) 小游戏端右上角胶囊区域需要额外避让。 | 背景图独立置于 `canvas.transform` 最底层实现全出血，控件层严格留在 `safeRoot` 内；增加小游戏顶部胶囊右缘避让与统一模态 `CanvasGroup` 焦点隔离锁定。 | 本轮落地 |
| **P1** | `yifuzhenwanyao-client/Packages/packages-lock.json` & `Assets/Resources/DaoFonts` | `com.unity.ugui@7.0.0` 已把 TMP 编译进 `WebGL.wasm`，但当前 UI 全走旧版 `UnityEngine.UI.Text` 叠加 15.68 MB 原始 `NotoSansCJKsc-Regular.otf`，且额外附带未使用的 5.59 MB `MaShanZheng-Regular.ttf`。 | 第一阶段先剥离未使用的 `MaShanZheng-Regular.ttf` 出 `Resources/`（实省 5.59 MB 且零风险）；第二阶段建议规划将运行时文本迁至 TMP SDF 动态字库子集化以大幅瘦身 `WebGL.data`。 | 本轮落地第一阶段，第二阶段列长期规划 |

---

### 维度④：角色、骨骼动画与特效手感（`game-feel` / `create-vfx-effects` / `unity-animation` / `spine-animation-ai`）

| 优先级 | 所在位置 | 问题描述与依据 | 拟定可验证优化方案 | 落地状态 |
|---|---|---|---|---|
| **P1** | `yifuzhenwanyao-client/Assets/Scripts/ArtActor.cs` & `YifuMultiplayerGameController.cs` | 战斗中虽然已有相机指数平滑与 `trauma^2` 震屏，但玩家与怪物受击均无受击闪白（Hit Flash）、挤压回弹（Squash & Stretch）及击中/击杀粒子爆散，也缺乏伤害数字/受击高亮层次（而 `DaoArt` 已有 `combat__particle_*` 与 `combat__fx_*` 贴图资源）。 | 在 `ArtActor` 增加零额外纹理/零 GC 的 `TriggerHitFlash(Color)` 与弹性缩放回弹动画；利用对象池复用的 `combat__particle_*` 贴图粒子表现命中火星、受击闪白与小妖击杀碎符粒子，保持清爽不遮挡弹幕。 | 本轮落地 |
| **P2** | `yifuzhenwanyao-client/Assets/Scripts/ArtActor.cs` | 角色当前为 4 帧道家 Q 版序列帧（`idle/run/attack/hurt` 共 64 帧），`ArtCatalog` 已支持完整状态切换，后续如引入更高帧率骨骼表现可接入 `spine-animation-ai` / `SpriteSkin`，当前版本优先确保受击/攻击态势反馈与帧动画零 GC。 | 本轮保持既有 64 帧资产契约（`ClientContractCheck` 硬指标）并叠加程序化受击闪白/缩放打击感。 | 本轮增强程序化手感 |

---

### 维度⑤：场景层次、Shader 与音频混音（`audio-design` / `route-audio-to-mixer-groups` / `optimize-audio` / `shader-programming`）

| 优先级 | 所在位置 | 问题描述与依据 | 拟定可验证优化方案 | 落地状态 |
|---|---|---|---|---|
| **P0** | `yifuzhenwanyao-client` 全项目 | 项目仅有默认 `AudioManager.asset`，战斗、施法、受击、升级、撤离结算、商铺交互**零音效与零音量管理**，对动作类镇妖游戏打击感与反馈损失极大。 | 新建轻量纯代码程序化道家风音效合成与池化播放器（`YifuAudioManager`，零外部版权隐患/零二进制音频资源包体膨胀），涵盖发符/命中/Boss 预警/升级/按钮/结算音效，提供符合 `audio-design` 的平方法映射 `dB` 音量控制（主音量/音效/UI + 静音持久化）。 | 本轮落地 |
| **P2** | `yifuzhenwanyao-client/Assets/Shaders/YifuSpriteUnlit.shader` & `YifuGroundUnlit.shader` | URP 开启了 `m_UseSRPBatcher: 1`，但两个着色器仍为内置管线 `CGPROGRAM` + `fixed4`，未声明 `UnityPerMaterial` CBUFFER（跳过 SRP Batcher）；但考虑 WebGL/D3D12 已 0 紫屏验证，贸然重写有平台回归风险。 | 本轮保持 Shader 兼容稳定性，列为后续专轮迁移 URP HLSL（`half4` + `CBUFFER_START(UnityPerMaterial)`）并配合全平台真机冒烟验收集成。 | 列后续专轮 |

---

## 三、落地验收实测结果（2026-12-10）

| 验证项 | 执行命令 / 目标 | 实测结果 |
|---|---|---|
| 战斗服静态检查与全量单测 | `go -C yifuzhenwanyao-battle-server vet ./...` + `go test -count=1 ./...` | **PASS**（`httpapi` + `sim` 全部通过，含新增 `TestAbandonedRoomTimeoutCooldownFloorAndPickupCompaction`、`TestDoufaSnapshotIsolationWave8ScalingAndGuardFurnaceBossSkills` 与既有 `TestInputRejectsNonFiniteVector`） |
| 平台服静态检查与全量单测 | `go -C yifuzhenwanyao-server/yifu_platform vet ./...` + `go test -count=1 ./...` | **PASS**（`httpapi` + `service` 全部通过，含新增 `TestBoundedTokensMatchedGrantsAndFinishedRooms`；上游 `xuanming-server-mmo` 文件改动数为 0） |
| Unity `7000.0.0a22` 编译与 `SpriteAtlas V2` 合图 | `YifuArt.Editor.YifuBuildAndAtlasOptimizer.ApplyAllFromMenu` | **EXIT=0（0 编译报错，新增脚本 0 警告）**；按精灵自身 `sp.rect <= 512px` 筛选，生成 `YifuUI(53)` + `YifuCombat(98)` 紧凑合图（压至 4 张 2048 图集页，消除 1024px 大帧裂出 63 页浪费页）；`MaShanZheng-Regular.ttf`（5.59 MB）已移出 `Resources/` 至 `Assets/DaoFonts/`；已写入 `m_SpritePackerMode: 5`、`StripUnusedMeshComponents: 1`、Shader 裁剪全开及 WebGL `OptimizeSize` / `High` 裁剪 / `Gzip` |
| 客户端契约与资产审计 | `ClientContractCheck.csproj` | **PASS**（69 个 `[Serializable]` DTO、0 Dictionary、251 运行图 / 16 角色 / 64 帧、WebGL/小游戏 `jslib`、0 裸 TCP、27 API 路由全绿） |
| 全栈真进程 E2E 联调 | `python scripts/run_e2e_fullstack.py` | **FULL-STACK E2E VERIFICATION PASSED 100%**（`[1/6]` ~ `[6/6]` 全绿） |

> 注：本轮未重新跑完 WebGL 全量 Emscripten `wasm` 打包（因上一轮 `DiskSizeLTO` 链接期间遭遇服务重启，已将构建脚本优化为 `WasmCodeOptimization.DiskSize` + `Gzip` 直接产出 `.gz` 供 `serve_4_webgl_clients.py` 托管，后续需更新 `Builds/WebGL` 时在 Unity 菜单执行「构建 WebGL 多人客户端」即可）。
