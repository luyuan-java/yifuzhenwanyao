# 一符镇万妖 · 开发进度与换机接续记录

## 2026-12-30 · 配置驱动「主包优先单风格 + 其余风格 `.yifupack` 按需拉取热切换」全栈闭环

### 本次交付与核验
1. **配置驱动主包优先单风格架构（拒绝三套风格全塞单包）**：
   - 新增 `config/theme_package_config.json`（同步至 `yifuzhenwanyao-client/Assets/Resources/YifuThemeConfig.json`），采用兼容 Unity `JsonUtility` 的 100% 扁平数组结构声明 `primaryTheme`、`bundleAllInBasePackage = false`、`remoteThemePackBaseUrl = "/theme-packs"` 与三套启用风格列表；
   - 新增 `scripts/export_theme_packs.py`（自动解析 `.png.meta` 中的 `spritePixelsToUnits`、`alignment/spritePivot`、`spriteBorder` 九宫格与 `wrapU` Repeat 平铺属性），一键导出跨全平台单文件按需资源包 `theme-packs/{dao_q,coc_cartoon,native}/theme_*.yifupack` + `manifest.json`（`dao_q` 含 `Themes/dao_q` 与 `DaoUi1to1` 共 144 项，确保非 `dao_q` 优先出包后仍可 100% 按需拉取切回 `dao_q`）；`/theme-packs/` 已加入 `.gitignore` 零仓库膨胀。
2. **局外平台服 `/theme-packs/` 安全按需分发（`yifuzhenwanyao-server/yifu_platform`，上游修改文件数仍为 `0`）**：
   - `internal/httpapi/server.go` 新增 `/theme-packs/` `GET/HEAD` 静态包分发（自动发现 `YIFU_THEME_PACKS_DIR` 或 `../../theme-packs`，支持 CORS `204` 预检、缓存头与严格路径清洗/防 `..` 目录穿越校验），通过 `TestThemePacksOnDemandStaticHostingAndTraversalGuard` 单测。
3. **Unity `7000.0.0b2` 运行时按需拉取、持久化缓存与实时热切换（`yifuzhenwanyao-client`）**：
   - 新增 `YifuRuntimeThemePack.cs`，升级 `YifuThemeManager.cs`：单风格优先包运行时仍完整列出 `dao_q` / `coc_cartoon` / `native` 三套风格并展示 `[主包优先]` / `[已缓存]` / `[按需拉取]` 状态；切至非内置风格时自动按「本地持久化缓存 → 远端 `/theme-packs/` 或 CDN HTTP 拉取并落盘 → 离线旁置 `ThemePacks/` 兜底」加载 `.yifupack` 并实时热切换横竖屏 UI、2D 分层骨骼与战场地面；
   - 升级 `scripts/build_client_themes.ps1` 支持默认从 `config/theme_package_config.json` 读取优先内置风格或通过 `-PrimaryTheme` 覆盖，出包前自动导出 `.yifupack`、写入构建期 `YifuThemeConfig.json` 并物理剥离非优先风格资源；
   - 实证通过：Unity `7000.0.0b2` `VerifyRuntimeThemePacksBatch`（3 套 `.yifupack` 九宫格/骨骼 Pivot/地图 Repeat 全部 `ok=true`）、`-PrimaryTheme coc_cartoon -Target Win64` 精简出包（`0` 错误）、`ClientContractCheck` 与 `python scripts/run_e2e_fullstack.py`（含 `[5i/6]` 真进程 HTTP 拉取 `.yifupack` SHA256 核验）100% 全绿。

---

## 2026-12-29 · 十项全栈生产规范全量闭环：一端三风格（`dao_q`/`coc_cartoon`/`native`）× 横竖屏双独立 1:1 UI、`SpriteAtlas V2` 9 图集、2D 分层骨骼、三大独创杀手锏、45s 非阻断引导与物理裁剪多风格实编包交付

### 本次交付与核验
1. **十项全栈规范同步落盘**：完整写入并同步更新 `AGENTS.md`、`README.md` 与 `HANDOFF_PROGRESS.md`，全仓脚本与 `.generation.json` 回执统一规范为仓库相对路径（零硬编码盘符、零明文 API Key）。
2. **独立多人战斗服三大杀手锏升级（`yifuzhenwanyao-battle-server`）**：
   - 实装多人协同满屏合体绝招 **「天罡合击·一符镇万妖」**（`cast_coop_fusion`，`fusionGauge 0..100`，单人局灵宠/AI 道友对等共鸣触发，全屏镇妖剑雨 + 全队 35% 回春 + 首领 `1.8s` 破绽易伤窗）；
   - 实装 **90 秒零门槛极速高潮爽局（`blitz_climax`）**（开局 Lv.5 配对超武 + 初始法宝 + 天命道果三选一 + 双首领狂潮）与结算 **6 位确定性同图挑衅码（`challengeCode` / `challengeSeed`）**；`go vet` 与全量单测（含 `killer_features_test.go`）100% 通过。
3. **局外平台服良心变现与渠道增强（`yifuzhenwanyao-server/yifu_platform`，上游 `xuanming-server-mmo` 修改文件数仍为 `0`）**：
   - 新增 `GAME_AUTH_MODE` / `GAME_PAY_MODE`（兼容 `DAO_*`）及 Apple App Store / Google Play 生产验单钩子；
   - 新增 `seal_starter_1cny`（¥1 迎新破冰福印）与 `bundle_starter_impulse_85`（8.5 折缺口自动抵扣礼盒，0 战斗数值）；
   - 实装 **1 局免费试穿结算自动回收闭环**（`oneMatchOnly=true` -> `matchesLeft=1` -> 结算自动回收写入 `lastRecycledTrialItemId`）、`POST /api/v1/profile/preferences`（`tutorialCompleted` / `preferredThemeId` 云同步）及 `GET /api/v1/challenges/by-code` 同种子复刻建房；全量单测 100% 通过。
4. **一端三风格 × 横竖屏双独立 1:1 美术母图与 2D 分层骨骼（`yifuzhenwanyao-art` Git LFS）**：
   - 全部通过本机已登录 Codex CLI（`local_codex_cli`，`gpt-image-2.6-sunburst` / `max`）生成三套风格横屏（`1920×1080` / `1680×944`）与竖屏（`1080×1920` / `960×1568`）商业母图、2D 分层骨骼部件与战场贴图；
   - `scripts/slice_three_themes_1to1.py` 与 `scripts/slice_portrait_and_anchors_1to1.py` 完成全量 **30 套横竖屏 UI 包（681 个 Per-UI 显式锚点，`staticLockDiffMax == 0`）** 与三风格 4 部件骨骼切片（`hero_head/torso/arm_right/arm_left`）。
5. **Unity `7000.0.0b2` 客户端接线、`SpriteAtlas V2` 9 图集、40 屏 D3D12 实拍、物理裁剪多风格出包与全栈 E2E**：
   - 落地 `YifuThemeManager`（`IThemeAssetResolver`）、`YifuSkeletalRig2D`（一骨三肤 4 段动作曲线）、`YifuInteractiveOnboarding`（45 秒非阻断可跳过引导）、`TripoLocalDetector` 与 `YifuMultiplayerGameController.DualOrientationAndFeatures`；
   - Unity `7000.0.0b2` 批处理实测 `EditorSettings.spritePackerMode == SpriteAtlasV2`，9 张分主题图集全部 `canBindSample == true`，40 张三风格横竖屏 + `21:9` / `9:19.5` 1:1 截图 `0` 粉屏、`1274` 处霞鹜文楷文本（`nonWenkai == 0`），并经 `scripts/build_client_themes.ps1` 完成 `dao_q` / `coc_cartoon` / `native` 物理裁剪独立出包；
   - `ClientContractCheck`、10,000 局蒙特卡洛仿真（5 英雄极差 `3.60% <= 8%`，`HEALTHY`）与 `python scripts/run_e2e_fullstack.py`（`[1/6]..[6/6]` 含 `[5h/6]`）100% 全绿通过。

---

## 2026-12-27 · 新电脑换机全量同步与干净克隆补漏

### 本次补漏与同步核验
1. **补齐两处被 `.gitignore` 误忽略的新机关键文件**：
   - `yifuzhenwanyao-client`（`16518bb`）：`.gitignore` 放行并纳入 `Tools/ClientContractCheck/ClientContractCheck.csproj`，确保新电脑干净克隆后 `python scripts/run_e2e_fullstack.py` 可直接编译运行 C# 契约校验；
   - `yifuzhenwanyao-server`（`36c2084a8`）：强制纳入 `yifu_platform/scripts/sync_upstream.ps1`（未改动任何上游文件，上游改动数仍为 **0**）。
2. **全 5 仓同步基线（`luyuan-java` 远端 `main` 已逐仓校验一致、Git LFS 无未推对象）**：
   - `yifuzhenwanyao-art`：`fe11ff1`（Private，含全部 LFS 正式图与参考图）
   - `yifuzhenwanyao-battle-server`：`3ac0f5f`
   - `yifuzhenwanyao-client`：`16518bb`（Unity `7000.0.0b2`，含 12-26 8 屏 UI 升级与 `ClientContractCheck.csproj`）
   - `yifuzhenwanyao-server`：`36c2084a8`（含 `yifu_platform/` 与 `sync_upstream.ps1`）

---

## 2026-12-26 · 对齐 `spring-ui-131` 预览图 UI/局外面板重塑 + 战场光影落花层次 + 古筝拨弦音频升级 + 8 屏实拍验收与 WebGL 重打

### 本次交付与核验
1. **严格守住边界**：`yifuzhenwanyao-server` 与 `yifuzhenwanyao-battle-server` **0 行修改**，所有 UI/表现升级全部在 `yifuzhenwanyao-client` 落地。
2. **对齐 `spring-ui-131` 预览图重构 4 大界面并激活闲置切图（`YifuMultiplayerGameController.cs` + 新增 `YifuMultiplayerGameController.Panels.cs`）**：
   - **大厅（对齐 `01-main.webp`）**：将原遮挡左上春联门楼的 3 枚工具按钮收口至左侧铭牌下方；右侧指令卡底栏重构为经典 5 圆章坞（角色 / 图鉴 / 炼器台 / 外观商城 / 永不战令）+ 公开房/设置条；全部主次按钮接入真实 `SpriteSwap`（`_pressed` / `_disabled`）与文字描边；
   - **雕花升级选卡（对齐 `levelup_three.webp`）**：启用仓库闲置的 `original-base__panel_main` 雕花碧玉框与 `original-base__card_normal/selected` 碧玉弧顶卡，支持整卡点击；
   - **结算页（对齐 `07-results.webp` + `survival_results_win.webp`）**：重构为左主角与灵宠立绘 + 右上 4 格玉框指标卡 + 队友战绩明细与 3 枚奖励图标块 + 永不过期战令条 + 右上角 `preserved-ui__close` 翠玉关闭叉；
   - **补齐 3 套缺失局外面板**：① **角色详情页**（对齐 `03-character.webp`：属性总览 / 道法与连携 / 外观与道伴 3 页签 + 6 格玉槽 + 5 英雄切换）；② **灵影图鉴**（对齐 `10-bestiary-overview.webp`：复用全部闲置高清妖魔/首领头像，覆盖 6 小妖 + 5 首领 + 4 灵宠及点击查看机制与破绽反打技巧）；③ **三页签设置页**（对齐 `02-settings.webp`：4 条真 UGUI 翠玉拖动滑块 `slider_track/fill/thumb` + 画面手感开关 + 操作指南，战内右上亦可直接呼出）。
3. **战场层次与道家音频质感升级**：
   - `YifuGroundUnlit.shader` 增加柔和日光斑驳、中央广场暖光与 `[-28, 28]` 庭院外围渐暗（兼容斗法 `±70` 双场，严守 Layer-1 降饱和规范）；
   - `BuildBattleArenaWorld` / `SpawnArenaLandmarks` 补齐 `±26.5` 庭院界碑石灯、主题色温适配、中心柔光环与 14 枚低层池化飘落桃花瓣/金尘环境粒子；
   - `YifuAudioManager.cs` 升级 16 拍古筝拨弦泛音 + 低音磬/箫铺底循环 BGM 与独立 `MusicLinear` 滑块调节，新增 `PlayExplosion()` 绑定爆竹桶/连携爆炸。
4. **全链路真机核验（100% 实证过关）**：
   - 扩展 `YifuBattleSmokeReview.cs`，在真实 **Unity `7000.0.0b2` Direct3D 12** 下连接本地双服完成两轮实机冒烟（首轮现场发现并修复 `NotoSansCJKsc` 行高裁切滑块标签等 4 处细节），最终 **27/27 项全绿、0 报错、0 粉屏像素**，实拍全部 8 张 1920×1080 画面均已逐张核验；
   - 重新构建 `yifuzhenwanyao-client/Builds/WebGL`（`Succeeded`，`0 errors`，补齐此前停留在 12-10 的滞后包）；`scripts/audit_webgl_budget.py` 实测首包 **0.106 MiB ≤ 4 MiB**（CDN 资源 `45.76 MiB`）；
   - `ClientContractCheck` 与 `python scripts/run_e2e_fullstack.py` 100% 通过。

---

## 2026-12-18 · 高复玩「不肝不氪」局内机制四件套落地（6 大天命海克斯 + 3 大跨武器五行连携 + 爆竹炸药桶机关 + 贪财聚妖坛/鸿运爆箱）

### 本次交付与核验
1. **严格守住边界**：`yifuzhenwanyao-server`（含 `yifu_platform` 与上游 `xuanming-server-mmo`）**0 行修改**，所有局内机制严格 0 付费数值、0 加肝、0 打卡，覆盖合作/单人/无尽/斗法/克隆/护炉等全模式。
2. **战斗服（`yifuzhenwanyao-battle-server`）**：
   - `internal/protocol/messages.go` 新增 `BarrelView`（`BattleSnapshot.Barrels`）、`PlayerView.ActiveSynergies` 与 `UpgradeOfferView.IsHexOffer`（全扁平数组，0 `map`）；
   - `internal/sim/catalog.go` 新增 6 大规则改写型 **天命海克斯**（`HexCatalog`：不动如山/灵珠爆煞/剑走偏锋/劫雷护道/法相天地/血燃道心，Lv.3/6/9 里程碑三选一，免费重随与跳过全兼容）与 3 大 **跨武器五行连携**（雷火交加/寒露冰刃/万剑八卦）；
   - `internal/sim/room.go`、`combat.go`、`monsters.go` 实装全部 6 项海克斯规则、3 项武器连携、3+ 不同英雄「五行合鸣」共鸣升级、可交互「新春爆竹炸药桶」（符法击爆/擦过 0.65s 引燃/连锁引爆/震出首领 1.2s 破绽/溅元宝）、以及「贪财聚妖坛」（主动踩满召贪财精英，击破掉双倍法宝宝箱 + 80 灵币）与 15% 首领鸿运多爆箱；
   - 新增 3 组专项单测（`TestHexMilestoneOffersRerollAndRuleModifiers`、`TestWeaponSynergiesAndThreeHeroResonance`、`TestFirecrackerBarrelsAndGreedAltarRiskReward`），`go vet ./...`、全量单测与 `bin/yifu-battle-server.exe` 构建全绿。
3. **Unity 客户端（`yifuzhenwanyao-client`）**：
   - `YifuProtocolModels.cs` 扩至 **85 个扁平 `[Serializable]` DTO**（0 `Dictionary`）；
   - `YifuMultiplayerGameController.cs` 落地耀金「天命道果」选卡面板与被动徽章「道果」标记、`SyncBarrels` 爆竹桶渲染（引燃脉冲抖动）、`firecracker` / `combo_blast` / `xp_nova` 爆炸法阵与顿帧/震屏/火星粒子、朱红脉冲「贪财聚妖坛」及 `synergy:` / `event:` 顶部喜庆横幅播报；
   - `ClientContractCheck`、全栈 `python scripts/run_e2e_fullstack.py` 与真实 Unity `7000.0.0a22` 批处理编译核验（退出码 `0`、0 `error CS`）100% 通过。

---

## 2026-12-13 · 拟人 PVE 快慢双脑（免费大模型自动热换 + 过时/突变拦截）+ 玩家自定义 PVE 模板 + 真实渠道/黑卡位图退款 + 公网部署加固 + 万局蒙特卡洛调优 + 四屏实机验屏全量闭环

### 本次交付与核验
1. **拟人 PVE 快慢双脑 & 免费大模型自动升级热换（`yifuzhenwanyao-battle-server`）**：
   - 新增多源免费大模型注册表 `config/free_llm_providers.json`（零明文 Key，按优先级级联 Groq / Cerebras / Gemini Flash / OpenRouter `:free` / 硅基流动 / 智谱 GLM-Flash / 本地 Ollama）；
   - 新增异步慢脑包 `internal/tactics/slow_brain.go`：非阻塞协程仅下达 15~18s 宏观战术方针与 Boss 台词；支持 `model: "auto"` 定时查询 `/v1/models` 自动追踪最新最强免费模型（强校验 `:free` 等免费约束防误调收费模型）、文件 `mtime` 零重启热重载、自动剥离 `<think>` 与 Markdown 围栏、429 自动冷却切源、无 Key 0 延迟回退本地启发式军师；
   - 强实装异步回包「过时 & 战局突变拦截器」（`ValidateDirectiveAgainstLive`）：TTL 超时拦截、救人结束拦截 `hunt_rescuer`、残血奶满拦截 `all_in_burst`、集火目标倒地自动改选存活目标；
   - 快脑升级（`boss_ai.go` / `monsters.go` / `combat.go`）：近战小妖个体弧线偏转角包抄、远程/Boss 提前量 `±7°` 人类手感角抖动、脚下法阵 `0.4s` 拟人反应延迟、5 大 AI 性格（`balanced/flank/kite/hunt_rescuer/feint`）、假动作突进扑空进入 **`1.2s` 破绽易伤窗（受反击 `+35%` 暴击伤害）**；
   - 新增战斗服 IP/账号令牌桶限流、单 IP WebSocket 并发连接上限、单连接消息限频与 `16 KiB` 单包体上限；全量 **24 组单测**（含多房 Soak 稳压测试）与 `go vet ./...` 全绿。
2. **玩家自定义 PVE 战术模板 + 真实渠道适配 + 黑卡退款位图精准回收 + 存储抽象（`yifuzhenwanyao-server/yifu_platform`，上游 `xuanming-server-mmo` 修改文件数仍为 **0**）**：
   - 新增 `pve_templates.go`（4 条路由：保存/列表/6 位分享码查询/删除，服务端强制安全上下界 `[0.6..2.2]` 与防刷收益折算，内置 3 套官方模板，按 6 位码一键建房透传至战斗服）；
   - 新增 `internal/channels/adapters.go`：支持 `DAO_AUTH_MODE=sandbox|prod`（微信 `jscode2session` / 抖音 `code2Session` / Steam `ISteamUserAuth`）与 `DAO_PAY_MODE=sandbox|prod`；国内无版号小游戏在 prod 下物理置 `realMoneyIapEnabled=false`、`giftingEnabled=false` 并拦截真钱下单与赠礼；
   - 新增 `channel_payments.go`：权威预下单（`/api/v1/payments/create-order`）、异步回调验签补单（`/api/v1/payments/callback`）、**黑卡/退款 64 位位图精准回收硬闸**（`/api/v1/payments/refund`，精准收回自购或赠礼目标玩家外观并卸载穿戴槽，保留其他合法来源资产）、以及激励视频服务端回调（`/api/v1/ads/rewarded/callback`）；
   - 新增平台服 IP/账号限流与 `X-Request-Nonce` 防重放守门 + `StateStore` 存储抽象；全量 **13 组单测**与 `go vet ./...` 全绿。
3. **10,000 局 Python 蒙特卡洛数值平衡仿真与实装调优（`scripts/simulate_balance_montecarlo.py` + `docs/BALANCE_MONTE_CARLO_REPORT.md`）**：
   - 仿真抓出 `weapon_gourd` 多圈叠奶退化策略（调优前 5 英雄胜率极差达 **50.00%**）与 Wave 5 铜铃卫血量倒挂 / Wave 8 关底过脆问题；
   - 在 `combat.go` 落地 `hasActiveZone` 限 1 圈防叠奶、大招自疗与火符/天雷微调，在 `catalog.go` 对齐 5 英雄气血移速与单调递增 Boss 血量曲线；
   - 重跑 10,000 局验证：5 英雄胜率极差收敛至 **3.60%**（远优于 ≤ 8% 红线，全部处于 58.8%~62.4%）、整体通关率 **60.41%**、Boss TTK 单调递增（`6.9s → 7.6s → 7.8s → 9.1s`）、单局中位数 **3.33 分钟**，结论 **HEALTHY**。
4. **公网生产部署加固与自动备份恢复（`deploy/` + `docs/PRODUCTION_DEPLOYMENT_AND_CHANNEL_GUIDE.md` + `docs/SECURITY_AUDIT_REPORT.md`）**：
   - 沉淀 `deploy/.env.prod.example`、`deploy/nginx/yifu.conf`、`deploy/caddy/Caddyfile`、`deploy/docker-compose.prod.yml`、`Dockerfile.platform/battle`、`systemd/*.service`、PostgreSQL / MySQL / SQLite WAL 建表脚本，以及带 SHA256 校验的 `backup_state` / `restore_state`（PowerShell + Bash 双端已实测自检通过）。
5. **Unity 客户端升级与实机 4 屏验收（`yifuzhenwanyao-client` + `docs/UI_VISUAL_CONTRACT.md` + `docs/VISUAL_SCORECARD.md`）**：
   - `YifuSpriteUnlit.shader` 升级支持 `MaterialPropertyBlock` `0.08s` 真正纯白受击闪白与 4 邻域暖金边缘光/破绽脉动；`YifuGroundUnlit.shader` 落地 Layer 1 降饱和/降明三层分离；
   - `ArtActor.cs` 补齐 4 段动作节奏包络、方向性视觉击退回弹与破绽高亮；`YifuAudioManager.cs` 补齐道家五声音阶背景总线、爆发 `-10 dB` 平滑 `MusicDuck` 与 ±3~5% 随机音高；
   - `YifuProtocolModels.cs`（扩至 **84 DTO**，0 `Dictionary`）、`YifuPlatformApiClient.cs`（**36 路由**）与 `YifuMultiplayerGameController.cs` 落地大厅 **「PVE 战术工坊」**（调参、生成 6 位码、按码一键开黑）与战内慢脑宏观方针横幅 + 破绽暴击反馈；
   - 真实 **Unity `7000.0.0a22` Direct3D 12** 运行 `YifuBattleSmokeReview.Run` 连接本地双服 **15/15 项全绿**（退出码 `0`、0 报错、0 粉屏像素），四屏实拍视觉评分 **91.8/100**；`scripts/run_e2e_fullstack.py`（含 `[5g/6]`）与 `scripts/audit_webgl_budget.py`（首包 **0.107 MiB ≤ 4 MiB**）100% 通过。

---

## 2026-12-10（续 2）· 非逼氪/零战斗服同步改动拉收升级包落地（按需 IAA 续试穿 + 90 天季享卡 + 局内高曝光零美工外观 + 灵宠补齐包/十殿 DLC/第 4 卷手记 + 轻便利预设/战绩收藏）

### 本次交付与核验
1. **严格守住边界**：`yifuzhenwanyao-battle-server` **0 行修改**（完全不触碰任何战斗服移动同步与战斗逻辑）；`yifuzhenwanyao-server` 上游 `xuanming-server-mmo` 文件 **0 行修改**，所有服务端新增均隔离在 `yifuzhenwanyao-server/yifu_platform/`。
2. **平台服（`yifuzhenwanyao-server/yifu_platform`）**：
   - 0 数值目录从 31 项扩至 **39 项 SKU**（全部通过 `combatBonus == 0`、`isGacha == false`、零拒审文案门禁）：
     - **90 天仙途季享卡**（`light_card_quarterly`，¥30/90 天，省 ¥6，严守 **180 天**叠加上限，激活期额外 +1 套开黑预设槽）；
     - **第 4 卷永不过期手记**（`travel_pass_ten_realms_v4` · 十殿瑞兽游历手记 ¥18，同步纳入 `DefaultTravelPassBooks()` 4 卷书架）；
     - **高曝光零新美工外观**：`damage_font_spring_gold`（金玉贺岁伤害飘字，220 币/¥6）、`seal_settlement_caishen`（财神御赐结算朱印，220 币/¥6），均支持 1 小时免费试穿与赠礼；同步为 `formation_skin_bagua_gold`、`card_frame_wuyue_jade` 开通 1 小时试穿；
     - **补齐包与第二份全队共享 DLC**：`bundle_pets_trio`（灵宠三瑞 75 折按缺口补齐）、`dlc_ten_realms_expedition`（十殿奇境秘境篇 ¥18，全队 5 人共享并按缺口单调折算）；
     - **0 战斗数值轻便利**：`preset_slot_expand`（开黑预设 2→5 套，240 币/¥6）、`highlight_vault_expand`（精彩战绩收藏 5→20 席，240 币/¥6）；
   - **按需 IAA 续试穿与周配额防刷**：`POST /api/v1/ads/rewarded/claim` 扩展 `slotId="shop_trial_extend"`（周限 7 次，续 1 小时试穿且绝不写入 `ownedItemIds`）与 `lobby_voluntary_bag`（周限 14 次，UTC+8 周一 05:00 重置），PC/主机端硬拒、首审未开时仅免广卡持有者可直领；
   - 新增 4 条轻便利路由：`POST /api/v1/presets/save`、`/api/v1/presets/delete`、`/api/v1/highlights/pin`、`/api/v1/highlights/unpin`，并在真实结算回调 `HandleSettlementCallback` 自动留存最近 6 场 `RecentMatches`；
   - 新增单测 `TestIaaTrialExtendQuarterlyCardPresetsAndHighlights`，全量 **9 组单测**、`go vet ./...` 与 `bin/yifu-platform-server.exe` 构建全绿。
3. **Unity 客户端（`yifuzhenwanyao-client`）**：
   - `YifuProtocolModels.cs` 与 `YifuPlatformApiClient.cs` 补齐扁平 `[Serializable]` DTO（总计 **77 个 DTO**，0 `Dictionary`）与 4 条新接口（总计 **31 条 API 路由**）；
   - `YifuMultiplayerGameController.cs` 落地 4 项客户端实时渲染外观（零改战斗服）：脚底旋转金光八卦阵纹（`myFormationHalo`）、金玉贺岁伤害跳字（`SpawnDamagePopup`）、五岳灵玉结算底纹与财神御赐朱印（`ShowSettlementModal`）；
   - 商城补齐 90 天季享卡、新外观装备与「观影续试/免广续试」按钮；游历手记书架扩至 **4 卷**切换；大厅左上与结算页新增「快捷预设」「战绩收藏」弹窗与一键收藏按钮。
4. **全链路核验**：
   - `python scripts/run_e2e_fullstack.py`（新增 `[5f/6]` 实测第 4 卷、季享卡、灵宠补齐包、十殿 DLC 共享、免广卡续试穿、预设增删与实局结算回调→战绩收藏/移出）与 `ClientContractCheck`（77 DTO / 31 路由 / 255 图 / 20 Actor）100% 通过；
   - 真实 **Unity 7000.0.0a22** `-batchmode -nographics -quit` 编译核验退出码 `0`（零 `error CS`）。

---

## 2026-12-10（续）· 体验+轻社交变现打磨包全量交付（4 只 OpenAI 灵宠道伴 + 斗法空投喜报旗 + 0 打卡仙途轻享卡 + 飘血跳字/顿帧/超武音效）

### 本次交付与核验
1. **OpenAI API (`gpt-image-2.6-sunburst` / `max`, DPAPI Slot 3 `sk-proj-...O_MA`) 新增 4 只道家春节伴随灵宠**：
   - 传入标准参照原图 `original-base__hero_daotong.png`，生成 4 张 1024×1024 透明 PNG 与 `.generation.json` 来源回执，写入 `yifuzhenwanyao-art`（Git LFS）与 `yifuzhenwanyao-client` 双图鉴（运行图扩至 **255 项**，Actor 扩至 **20 个 / 80 帧**，Unity 7000 批处理生成 4 套 `Assets/Resources/DaoActors/pet_*.prefab`）：
     - `pet_fox_free.png`（**青云小灵狐** · 全员免费永久自带）
     - `pet_gold_toad_cub.png`（**招财金蟾崽** · 420 灵币 / ¥12，0 数值）
     - `pet_nian_lion_cub.png`（**醒狮年兽崽** · 520 灵币 / ¥15，0 数值）
     - `pet_jade_rabbit.png`（**丹炉小玉兔** · 420 灵币 / ¥12，0 数值）
2. **平台服（`yifuzhenwanyao-server/yifu_platform`，上游 `xuanming-server-mmo` 零改动）**：
   - 目录扩至 **31 项 0 数值 SKU**：新增 3 只灵宠外观（`pet_skin`，支持 1 小时试穿/赠礼/灵币或直购）、**斗法空投喜报 · 财神送福旗**（`taunt_airdrop_caishen`，180 币 / ¥6）、**仙途轻享卡（30天 · 0打卡）**（`light_card_monthly`，¥12/30 天，绝无每日签到：每周 3 次任意外观 1 小时实战试穿 + 结算纯外观灵币 +20%，0 战斗数值）；
   - 全员登录默认 `equippedPetId = "pet_fox_free"`，支持随时免费切回；`equippedPetId` / `equippedTauntId`（含试穿生效态）透传至 `RoomMember` 与签名 `BattleClaims`；新增 `TestPetsTauntBannerAndLightCardMonetization`，8 组单测全绿。
3. **战斗服（`yifuzhenwanyao-battle-server`）**：
   - `BattleClaims` 与 `PlayerView` 同步 `equippedPetId` / `equippedTauntId`；斗法/阴阳易势 `sendEliteTo` 装备 `taunt_airdrop_caishen` 时广播 `taunt:` 喜报横幅（精英属性 100% 零差异）；新增 `TestPetSyncAndDoufaAirdropTauntZeroStatDiff`，17 组单测全绿。
4. **Unity 客户端（`yifuzhenwanyao-client`）与实机验屏**：
   - 全队 1~5 人局内 60FPS 平滑伴随灵宠跟随渲染（`1.45×` 比例 + 脚底投影 + 转向跟随）；
   - 新增 0 GC 池化飘血伤害跳字（`SpawnDamagePopup`）、重叠安全微顿帧（`TriggerHitStop` 35~55ms，首领击破/超武觉醒/大招爆发）、超武觉醒与铜锣/拾币程序化音效、受击红边柔闪（`<= 3Hz`）以及局内右上角 184×48「音效：开/静」「震屏：开/柔」持久化开关；商城补齐灵宠/空投旗/轻享卡/一键换回免费灵狐；
   - `python scripts/run_e2e_fullstack.py`、`ClientContractCheck`（69 DTO / 255 图 / 20 Actor / 27 路由）、Unity `7000.0.0a22` WebGL 构建（0 错误）与本地浏览器 `http://127.0.0.1:18091/` 实机两轮验屏（0 控制台报错）100% 通过。

---

## 2026-12-10 · 5 维度深度审计与可验证全栈优化（GameDev Skills 驱动）

### 本次交付与核验
1. **审计报告落盘**：新增 [FIVE_DIMENSION_OPTIMIZATION_AUDIT.md](FIVE_DIMENSION_OPTIMIZATION_AUDIT.md)，按 P0/P1/P2 系统梳理代码/联机/性能、策划/数值/Boss AI、UI/UX/字体、角色/特效/打击感、场景层级/音频五大维度问题与验收数据。
2. **战斗服优化（`yifuzhenwanyao-battle-server`）**：
   - 未结算空房超时回收（`abandonedTimeoutSec=90s`）与重连计时清零，防止长期运行协程与房间表泄漏；
   - 场内散落经验珠/灵石超过 `160` 时无损归并到同半区邻近同类掉落，守恒总收益并封顶快照体积；
   - 修复 `passive_cooldown` 覆盖更低冷却下限（`< 0.45`）的倒退 Bug，补齐升级全满级 `bonus_recover_qi` 聚灵回元保底卡防止突破 `MaxLevel`；
   - 斗法模式快照按阵营过滤怪物/弹幕/掉落/红圈；第 8 波关底 Boss 按队伍人数平滑缩放（单人保持 `1.0`）；护炉模式 Boss 推进中可对附近修士正常施法；铜铃卫接入 3 招 Utility AI；调优灵露圈前期伤怪与八卦旋镖贴脸盲区；
   - 新增单测 `TestAbandonedRoomTimeoutCooldownFloorAndPickupCompaction`、`TestDoufaSnapshotIsolationWave8ScalingAndGuardFurnaceBossSkills`，`go vet` 与全量单测通过。
3. **平台服优化（`yifuzhenwanyao-server/yifu_platform`，上游零改动）**：
   - 同账号重登淘汰旧 `tokenToPlayer` 映射、过期匹配票据按 10 分钟 TTL 清理、已结算 `finished` 房间注销房号并按 128 上限裁剪冷房；新增 `TestBoundedTokensMatchedGrantsAndFinishedRooms`，`go vet` 与全量单测通过。
4. **Unity 客户端优化（`yifuzhenwanyao-client`）**：
   - 统一渲染 `sortingOrder` 层带（地表 `-12000` / 阵区 `-10600..-10500` / 阴影 `-9500` / 掉落 `-4000` / 角色与灯柱 `-Mathf.RoundToInt(y*100)` / 粒子 `+3800` / 弹幕 `+4000` / 血条 `+5000..+5001`），根除南北半场遮挡穿插；
   - 引入弹幕/掉落/阵区/粒子/按 `actorId` 分桶怪物/血条对象池与集合复用，修复精英缩放被 `Update` 覆盖与地面 `YifuGroundQuad` 原生 `Mesh` 泄漏；
   - `ArtActor` 增加零额外贴图受击闪白与挤压回弹 + 池化受击/击杀火花粒子；新增纯程序化 `YifuAudioManager`（主/战斗/UI 平方法 dB 音量控制与静音持久化）；
   - 大厅背景全出血置于 `safeRoot` 底层，新增小游戏右上胶囊 `YifuGetMiniGameTopInsetRatio` 安全区避让与统一模态 `CanvasGroup` 焦点隔离；
   - 将未运行时加载的 `MaShanZheng-Regular.ttf`（5.59 MB）移出 `Resources/` 至 `Assets/DaoFonts/`；新增 `YifuBuildAndAtlasOptimizer.cs` 启用 `SpriteAtlas V2` 仅合批 `<=512px` 精灵（`YifuUI(53)` + `YifuCombat(98)` 压入 4 张图集页，消除 1024px 大帧裂出 63 页浪费），并写入 WebGL `OptimizeSize` / `High` 裁剪 / `Gzip` 与 Shader 裁剪配置；
   - 真实 Unity `7000.0.0a22` 批处理 `ApplyAllFromMenu` 退出码 `0`（0 编译报错），`ClientContractCheck` 与 `python scripts/run_e2e_fullstack.py` 100% 通过。

---

## 2026-12-08 · 5 大首领类玩家策略引擎落地（情境效用打分 + 反应延迟避阵 + 预判封路连招 + 性格喊话）

### 本次交付与核验
1. **战斗服（`yifuzhenwanyao-battle-server/internal/sim`）**：
   - 新增 `boss_ai.go`，为 5 大首领替换原固定 `pattern % 3` 秒表轮询与直线磁铁追击：
     - **情境效用打分（Utility AI）+ Q/W/E 独立技能冷却**：每 `0.35~0.55s` 读局评估拉人打断、残血收割、落单目标、奇遇坛/灵露圈扎堆、元宝钓鱼与大招空窗，结合冷却抖动与防复读降权选招；
     - **玩家式 Steering 走位**：感知玩家火场/雷圈/八卦阵并经 `0.25~0.40s` 人类反应延迟后侧滑避险；远程风筝首领（红莲灯魅娘）贴脸斜退并借小怪掩护；近战/刺客首领按玩家平滑移速截路包抄；玩家持续绕圈风筝超 `3.2s` 触发短暂虚晃反切；
     - **预判提前量 + 两段封走位连招 + 公平反打窗口**：按平滑速度加限幅与人类误差做预判瞄准，蓄力突进最后 `0.18s` 锁角不读帧，扇形弹幕/重砸阶段 1 后可接 `0.60~0.65s` 二段封走位红圈，高威胁连招与突进后留 `0.75~0.95s` 喘息反打窗；
     - **5 大首领差异化性格 + 65%/30% 血量阶段变阵 + 阵营隔离喊话**：复用 `emote_broadcast`（`playerId="boss:<actorId>"`、`calloutCd >= 8.5s`）仅向己方阵营广播首领心理反应；
   - 新增 4 组专项单测（`boss_ai_test.go`），`go vet ./...` 与全量 11 组单测 100% 通过。
2. **客户端（`yifuzhenwanyao-client`）与全栈核验**：
   - `YifuMultiplayerGameController.cs` 识别 `boss:` 前缀的 `emote_broadcast` 并以首领专属口吻显示在战斗顶栏横幅（0 协议破坏、向下兼容）；
   - `python scripts/run_e2e_fullstack.py` 全栈 E2E 与 C# 契约核验 100% 通过。

---

## 2026-12-07（续）· 良心拉收入四大引擎落地（多卷永不过期手记书架 + Steam 式缺口补齐包 + 1 小时免费试穿 + 开黑同乐礼炮/仙茶席，0 修改战斗服移动同步）

### 本次交付与核验
1. **严格守住零改动约束**：`yifuzhenwanyao-battle-server` 改动文件数 = **0**（未触碰任何战斗服移动同步与模拟代码）；`yifuzhenwanyao-server` 上游 `xuanming-server-mmo` 文件改动数 = **0**（全部局外商业化增量隔离在 `yifu_platform/`）。
2. **平台服（`yifuzhenwanyao-server/yifu_platform`）新增四大 0-P2W / 0-打卡拉收引擎**（目录扩至 **26 项 0 数值 SKU** + **3 卷永不过期游历手记**）：
   - **永不绝版多卷游历手记书架**（`POST /api/v1/pass/select` + `GET /api/v1/pass/status?passId=...`）：第 1 卷「新春招财」/ 第 2 卷「五岳仙锋」/ 第 3 卷「群英赏灯」（各 ¥18 永不过期、支持好友赠礼）；单局经验仅注入当前选定的 1 卷防同时刷穿，满 920 经验自动顺延下一未满卷；
   - **Steam 式套装按缺口自动折算补齐包**（`bundle_spring_grand_set` 7 折 / `bundle_vfx_trio` 75 折 / `bundle_five_blessings_coop` 65 折 / `dlc_founder_archive_pack` 75 折）：实时按未拥有成员折算灵币与人民币补齐价，带 `expectedPriceCoins / expectedPriceCentsCny` 报价防呆，已集齐套装自动拦截防重买；
   - **1 小时免费试穿种草**（`POST /api/v1/shop/trial`）：未拥有的英雄皮肤/满屏特效/共享庭院主题每件终身 1 次 1 小时实战免费试穿（0 数值、不写入 `ownedItemIds`、到期自动还原），直接随平台服战斗票据透传进实时战局（无需修改战斗服）；
   - **开黑同乐礼炮 / 聚宝仙茶席**（`POST /api/v1/rooms/celebrate` & `/api/v1/rooms/celebrate/claim`）：房间内可复购小额情绪耗材（¥3 礼炮全队各领 +35 币 / ¥6 仙茶席全队各领 +70 币），单房同屏上限 3 场防刷屏 + 每账号每周 300 币软顶（UTC+8 周一 05:00 重置，无每日打卡）；
   - 新增单测 `TestTravelPassBookshelfCompleteSetTrialAndCelebration`，`yifu_platform` 全部 6 组单测全绿。
3. **客户端（`yifuzhenwanyao-client`）与全栈核验**：
   - `YifuProtocolModels.cs` 扩充至 **69 个扁平 `[Serializable]` DTO**，`YifuPlatformApiClient.cs` 接通全部 **27 条平台 API 路由**；
   - 大厅房间条新增「放招财礼炮(请全队)」「摆仙茶席」与队友实时「沾喜气」领币入口；商城新增套装缺口抵扣价展示与「免费试穿」按钮；游历通行证新增 3 卷书架切换条与按卷解锁领奖；战斗画面兼容 `theme_immortal_tea_pavilion` 共享庭院装饰；
   - `python scripts/run_e2e_fullstack.py` 全栈 E2E（含 `[5e/6]` 书架切换、缺口补齐包、1 小时免费试穿实连未改动的战斗服 WS 快照验证、房间同乐礼炮与 `ClientContractCheck` 69 DTO / 27 路由 / 251 图）100% 通过。

---

## 2026-12-07 · 方案 A+B 全量交付：3 大新春节 Boss（最高画质）+ 装备双层强化 + 5 套免费阵法 + 五行周常词缀 + 弹性一键匹配 + 三大零加肝轮换 + 放置挂机

### 本次交付与核验
1. **OpenAI API (`gpt-image-2.6-sunburst` / `max`, DPAPI Slot 1 `sk-proj-...crkA`) 新增 3 位春节道家 Boss（凑齐 5 大差异化 Boss）**：
   - 传入项目标准参照原图 `original-base__orig_boss01_runtime_E.png`，生成 3 项 1024×1024 透明 PNG 与 `.generation.json` 来源回执，同步写入 `yifuzhenwanyao-art`（Git LFS `92b81c4`）与 `yifuzhenwanyao-client` 双图鉴（总运行图增至 **251 项**，Actor 增至 **16 个 / 64 帧**）：
     - `boss_gold_toad.png`（**金甲招财蟾王** · Wave 3：三连跳震地溅元宝 / 八方铜钱弹幕环 / 召冲锋小魅）
     - `boss_lantern_spirit.png`（**红莲灯魅娘** · Wave 6：红莲火灯十字爆 / 双旋 10 球扇 / 召远程青符灵 + 6% 自疗）
     - `boss_thunder_drake.png`（**九霄玄雷蛟** · Wave 8 与玄坛石尊按周常轮换：全队点名延迟天雷 / 11 道雷霆宽扇 / 奔雷突进留雷阵）
2. **战斗服（`yifuzhenwanyao-battle-server` · `33ce8d0`）**：
   - **局内法宝 5 阶升品（凡→灵→宝→仙→鸿蒙）+ 云游招财道商**：4 槽装满后首领宝箱自动升品，战斗中也可点击左侧法宝槽消耗本局临时灵币 100% 不掉级升品（25/50/75/100 币，空槽 30 币）；击败中盘 Boss 场中现身「云游招财道商」奇遇坛全队免费升 1 阶；
   - **5 套全员免费道家阵法**（`天覆/地载/风扬/云垂/虎翼`）+ **每 20 秒全队五行共鸣波** + **跨复活保留的叠层心法「道心叠浪」**（上限 5 层，守 60% 减伤红线）；
   - **五行周常词缀自动轮换**（UTC+8 周一 05:00 零时钟 5 周确定性循环，共享奖励池不加肝）；
   - **三大零加肝娱乐轮换模式**：`skill_clone`（万法同源克隆赛，`use_free_preset=true`）、`guard_furnace`（护卫招财炉，拾元宝修炉 +15 HP）、`polarity_doufa`（阴阳易势斗法，每 25 秒阳/阴极 +40% 爆发，`use_free_preset=true`）；
   - 7 组单元测试全通过（`go test -count=1 ./...`）。
3. **平台服（`yifuzhenwanyao-server/yifu_platform` · `0ddb04901`，上游文件修改数仍为 0）**：
   - 新增 **免费 PvE 炼器台** `POST /api/v1/forge/enhance`（仅消耗对局免费产出的灵粹，严禁付费出售，永不掉级 + 3 败硬保底；PvP/克隆赛经 `use_free_preset=true` 自动归零拉平）；
   - 新增 **零加肝周常轮换查询** `GET /api/v1/rotation/current`；
   - 新增 **一键快速匹配队列** `POST /api/v1/matchmaking/enqueue|cancel`、`GET /api/v1/matchmaking/status`（散人与 2~5 人好友小队不可拆混排、8 秒动态扩窗平衡分边、15 秒兜底不卡死）；
   - 5 组单元测试全通过（`go test -count=1 ./...`）。
4. **客户端（`yifuzhenwanyao-client`）与全栈核验**：
   - 58 个扁平 `[Serializable]` DTO 与 23 个平台 API 路由全部对齐；大厅新增阵法一键切换、免费 PvE 炼器台弹窗、本周轮换模式入口与一键快速匹配；战斗 HUD 新增可点击升品的 4 槽法宝栏、护炉血量/阴阳极倒计时显示、以及 PvE 专属一键「放置挂机：开/关」护道开关；
   - `python scripts/run_e2e_fullstack.py` 全栈 E2E（含 1v1、4 人 2v2 斗法、周常轮换、免费炼器、快速匹配、克隆赛公平归零、护卫招财炉、C# Contract Check 251 图/16 Actor）100% 通过；
   - Unity 7000 WebGL 构建（0 错误）并在实时浏览器 `http://127.0.0.1:18091/` 完成大厅、免费炼器台强化、万法同源克隆赛实战与放置挂机开关实拍验证。

---

## 2026-12-06（续）· 代码审核 11 项问题全量清零（战斗服拆分与边界修复 + 斗法 E2E + 客户端全端 UI/WebGL 精修）

### 本次审核与修复核验
1. **战斗服（`yifuzhenwanyao-battle-server`）**：
   - 将 2,247 行 `room.go` 按职责拆分为 `room.go` / `combat.go` / `monsters.go`，清理死代码 `findNearestMonster` 与重复快照广播；
   - 修复镇妖斗法单人撤离误判全队认输问题（改为仅本人离场，全队无人存活再判负；`waiting_opponent` 撤离判平）；
   - 修复刷怪、空投精英、远程后撤、冲锋与分裂坐标越墙问题，统一按阵营场地裁剪到 `[cx±28, ±28]`；
   - 修复八卦旋镖 PvP 一撞即消失与打 Boss 3 秒只判定 1 次问题（引入 0.5 秒每目标命中冷却，PvP 同样遵守 `orbit`/`pierce`）；
   - 修复 `handleJoin` 按平台服 `ExpectedPlayerIDs` 确定性交替分队 + 满员当帧转 `running`；修复 1v1 演武单方选卡防「快手偷杀」（任一方选卡即暂停，8 秒上限自动选首张）；`ModeDuel` 保持 `wave=0` 不污染 PvE 记录；`BuildUpgradeCards` 对齐客户端 4 格武器上限；
   - 补齐 `gameplay_test.go` 全部回归用例（含玄坛石尊三招轮换、冲锋蓄力、治疗怪、旋镖多段、斗法确定性分队与单人撤离容错）。
2. **平台服（`yifu_platform`，上游文件修改数仍为 0）**：
   - 结算回调模型补充 `Mode`/`WinnerTeam`/`Team`/`Won`，`duel_1v1` 结算不刷写 PvE `BestWave`（仍照常发放永不过期战令经验），新增单测核验。
3. **客户端（`yifuzhenwanyao-client`）**：
   - 结算弹窗全量遍历 `players` 计算本局战令经验，6~10 人斗法双列完整展示青龙队/朱雀队战绩；
   - 结算页永不过期战令条改浅米黄高对比文字 + 左避卷轴边 + 单行按钮；战令页标题防重叠且未达标/未解锁/已领档位自动置灰防误点 400；
   - 法宝 4 槽改为左侧边竖排，彻底避让升级/结算弹窗；修复共享主题房当帧覆盖「获得法宝」横幅（加 3.5 秒保护期）；竖屏小游戏独立成行展示「1v1 好友演武 / 镇妖斗法 5v5」；
   - 斗法模式在 `x=±70` 镜像生成太极阵与 12 座灯笼柱；仅对己方倒地队友画绿复活圈；
   - 手建 4 顶点 Quad `Mesh` 彻底消除 WebGL `MeshCollider doesn't exist` 日志；法阵与妖弹自转改用 `Time.unscaledTime` 顺滑驱动。
4. **全栈核验**：双服 `go test -count=1 ./...`、4 人 2v2 斗法 + 1v1 演武全栈 E2E、`ClientContractCheck` 52 DTO 与 Unity 7000 WebGL 构建（0 错误）全部通过。

---

## 2026-12-06 · 玩法深度三件套：武器机制分化 + 局内法宝 + 妖魔/Boss 预警，以及 1v1 演武与镇妖斗法（PvPvE）

设计细节见 [GAMEPLAY_DESIGN.md](GAMEPLAY_DESIGN.md)。

### 本次交付与核验
1. **战斗服（`yifuzhenwanyao-battle-server/internal/sim`）**：
   - 7 武器机制分化（追踪飞剑 / 穿透飞刀 / 环绕旋镖 / 落雷 / 火场 / 灵露圈 / 八卦阵）+ Lv.5 配对心法飞升超武（万剑归宗、九霄雷海等 7 种）；
   - 局内法宝 4 槽（头冠/道袍/佩玉/法器，8 件，首领宝箱按人数掉落，仅本局生效，0 局外数值）；
   - 小妖 5 种行为（蜂拥 / 远程妖弹 / 蓄力冲锋 / 治疗同伴 / 死后分裂）+ 铜铃卫红圈震地、玄坛石尊三招轮换（红圈砸地 / 扇形弹幕 / 召唤）；
   - 新模式 `duel_1v1`（2 人，无妖魔，修为随时间增长，击倒或限时 150 秒比血量）与 `doufa`（2~10 人交替分队，x=±70 镜像战场刷怪竞速，灵气满 100 空投精英到对面，限时 240 秒比积分）；PvP 中撤离 = 认输，双方都照常得战令经验，无排位/战力榜；
   - 快照新增 `mode / zones / teamLevels / teamScores / teamGauges`、玩家 `team / relics`、妖魔 `behavior / windingUp / elite`、弹体 `hostile`；新增 `gameplay_test.go` 5 个用例。
2. **平台服（`yifu_platform`，上游文件 0 修改）**：建房支持 `duel_1v1`(2 人) / `doufa`(≤10 人)，未知模式拒绝，PvP 少于 2 人禁止开战；单测覆盖。
3. **客户端**：大厅新增「1v1 好友演武」「镇妖斗法 5v5」入口；战斗中渲染地面法阵 / Boss 红圈闪烁预警 / 妖弹 / 冲锋闪红 / 精英金色；状态卡下方 4 槽法宝 HUD；超武技能槽标「超武」；PvP 顶栏比分倒计时、敌方染红、结算页胜负标题。
4. **核验**：两仓 `go test ./...` 通过；`python scripts/run_e2e_fullstack.py` 全通过（新增 1v1 演武建房→实战→认输结算）；`ClientContractCheck` 52 DTO 通过；Unity WebGL 构建见下次提交记录。

---

## 2026-12-05（续 2）· 全端拉收闭环落地（5 英雄 + 满屏特效皮肤 + 平台落盘/验签/埋点 + 高转化结算触点）

### 本次交付与核验
1. **OpenAI API (`gpt-image-2.6-sunburst` / `max`, DPAPI Slot 1) 新增 2 位可玩英雄与 2 套满屏技能弹幕特效**：
   - 新增 4 项 1024×1024 透明 PNG 与 `.generation.json` 回执，同步写入 `yifuzhenwanyao-art`（Git LFS）与 `yifuzhenwanyao-client` 双图鉴（总运行图增至 **248 项**，Actor 增至 **13 个 / 52 帧**）：
     - `hero_huofu.png`（第 4 英雄 **赤焰符师** · 三昧火符 / 赤焰招财阵）
     - `hero_jianxia.png`（第 5 英雄 **玉衡剑侠** · 八卦旋镖 / 玉衡万刃阵）
     - `vfx_proj_golden_ingot.png`（金元宝祥云符法弹幕特效，局内全队 5 人实时可见）
     - `vfx_proj_peach_sword.png`（桃花御剑新春飞剑弹幕特效，局内全队 5 人实时可见）
2. **平台服商用基建落地（`yifuzhenwanyao-server/yifu_platform`，修改上游文件数仍为 0）**：
   - 新增 `internal/store/filestore.go` 原子 JSON 文件持久化落盘（`YIFU_DATA_FILE`，跨进程重启完整恢复玩家资产、订单账本、结算幂等表与漏斗统计）；
   - 新增幂等订单验签与订单账本接口 `POST /api/v1/payments/verify`、`GET /api/v1/orders`，以及转化漏斗上报/汇总接口 `POST /api/v1/analytics/event`、`GET /api/v1/analytics/summary`；
   - 扩充 0 数值商城目录至 17 项 SKU（含五英雄春节外观、3 套满屏技能特效、¥38 五福临门五人开黑合集、房主共享全队 5 人的 DLC `dlc_classic_heroes_gallery`），单测新增 `TestPersistencePaymentVerifyAndAnalyticsFunnel` 核验落盘恢复与签名防伪。
3. **战斗服 5 英雄与局内特效皮肤实时透传（`yifuzhenwanyao-battle-server`）**：
   - 新增 `hero_huofu` / `hero_jianxia` 及专属大招，票据与实时快照透传 `equippedVfxId` / `vfxSkinId`，全队 5 人局内实时可见队友装备的金元宝/桃花御剑/瑞雷金龙特效（严格 0 伤害/0 冷却变化）。
4. **客户端高转化触点与小游戏/全端渠道桥接（`yifuzhenwanyao-client`）**：
   - 大厅同排展示 **5 位道家英雄**（5 人开黑不撞角）；房内共享主题条显示分享者昵称与一键「同款主题」入口；
   - 商城升级 5 类页签 + 分页浏览全部 17 SKU，现金直购走 `/api/v1/payments/verify` 幂等落账；
   - **结算页三大情绪高点触点**：永不过期游历通行证实时进度条 + 「¥18 永久解锁立领典藏」按钮、队友行一键「赠福礼」（直连 `/api/v1/shop/gift`）、小游戏/网页端合规自愿福利 + 「¥12 永久免广告」快捷入口；
   - `YifuWebSocketBridge.jslib` 新增微信/抖音/快手/QQ 小游戏分享、激励视频与虚拟支付原生桥接函数。

---

## 2026-12-05（续）· 5 人开黑上限升级、4 开 WebGL 客户端构建、账号隔离与一键联机托管

### 本次交付与核验
1. **最大组队人数升级为 5 人（全栈统一对齐）**：
   - `yifuzhenwanyao-server/yifu_platform`：`CreateRoom` 上限与默认值升至 5 人，新增 `TestFivePlayerPartyCap` 单测核验 5 人正常入队、第 6 人返回 `400 room is full`（修改上游文件数仍为 0）；
   - `yifuzhenwanyao-battle-server`：战斗房上限与 `GetOrCreateFromTicket` 默认升至 5 人，玩家出生点改为按 `2π / maxPlayers` 五方位均匀环布避免第 5 人与 1 号位重叠，怪物上限与血量平滑适配 1~5 人；
   - `yifuzhenwanyao-client`：开黑建房默认请求 `maxPlayers = 5`，结算弹窗 3~5 人自动切紧凑排版防溢出，WebGL 槽位支持 `slot=5`（`五行道友5号`）；`scripts/run_e2e_fullstack.py` 同步校验 `maxPlayers == 5`。
2. **WebGL 多人联机客户端多开隔离与自动入战**：
   - `yifuzhenwanyao-client/Assets/Plugins/WebGL/YifuWebSocketBridge.jslib`：显式声明 Unity 7000 Emscripten `__deps`（`$UTF8ToString` / `$SendMessage` / `$lengthBytesUTF8` / `$stringToUTF8`），并隔离已关闭旧 Socket 回调防止重连串扰；
   - `yifuzhenwanyao-client/Assets/Scripts/Platform/WebGlMiniGamePlatformService.cs`：支持按 URL 查询参数 `?slot=1..4` 与 `?name=` 独立生成 `deviceId`（`web_slot_1..4`）及道家昵称，避免同机多浏览器窗口共享 `PlayerPrefs` 撞号；
   - `yifuzhenwanyao-client/Assets/Scripts/Game/YifuMultiplayerGameController.cs`：支持 `?api=` / `?ws=` / `?hero=` 参数覆盖；入队后每 1.2s 自动同步房间成员与状态，**房主点击【立即开战】后，2/3/4 号队友自动获取战斗票据并同步进入同一场实时多人战斗**；
   - 新增全屏响应式 WebGL 模板 `Assets/WebGLTemplates/YifuResponsive/index.html` 与菜单/CLI 一键构建入口 `YifuGameSceneBuilder.BuildWebGLClient`（开启 `insecureHttpOption=AlwaysAllowed`、`runInBackground=true`、`WebGLCompressionFormat.Disabled`）。
2. **4 端口 WebGL 独立托管与 2×2 四开联机控制台（全仓库相对路径，换机可复现）**：
   - 新增 `scripts/serve_4_webgl_clients.py`：在 `127.0.0.1:18090` 提供 2×2 四开同屏联机控制台与 `/healthz`，并在 `18091..18094` 四个独立 Origin 端口分别托管 `yifuzhenwanyao-client/Builds/WebGL`；
   - 新增 `scripts/start_4_webgl_clients.ps1`：一键拉起本地双服（`:18081` / `:18082`）与 4 客户端 WebGL 服务（缺构建时可加 `-Rebuild` 自动定位本机 Unity 构建）。
3. **实证验收**：
   - Unity 7000.0.0a22 批处理 `BuildWebGLClient` 零报错构建成功（`IntegrationReports/webgl-build-report.json`，`totalErrors: 0`）；
   - 浏览器加载 `http://127.0.0.1:18090/` 后，平台服日志证实 4 个 WebGL 客户端（`p_webgl_web_slot_1..4`）均以独立身份登录，且完成真实 WebSocket 实时战斗与 HMAC 结算回调；
   - 全栈 `python scripts/run_e2e_fullstack.py` 100% 通过。

---

## 2026-12-05 · Unity 7000 粉屏/精灵合批根因修复、OpenAI 生图日光春节战场地标升级与战斗技能 HUD 闭环

### 根因修复与交付核验
1. **Unity 7000.0.0a22 + URP 17.7 + Direct3D 12 粉屏与多精灵同图合批根因修复**：
   - 新增跨平台 `Yifu/GroundUnlit`、`Yifu/SpriteUnlit` Shader 与 `Assets/Resources/DaoMaterials/YifuSpriteDefault.mat` / `YifuGroundDefault.mat`，并在 `ArtCatalog.SpriteMaterialFor(Texture2D)` + `ArtActor.LateUpdate` 中按纹理缓存共享材质，彻底消除默认 D3D12 下的 `#FF00FF` 粉屏与多 `SpriteRenderer` 共用单材质时 11 角色贴图串图问题；
   - `Main Camera` 显式配置 `CameraClearFlags.SolidColor`，`DaoProjectBuilder` 不再覆盖清掉 `EditorBuildSettings` 中的 `MainGame.unity`。
2. **冒烟测试进入异常与战斗服体验修复**：
   - 修复 `YifuMultiplayerGameController.HandleBattleMessage` 中 Unity `JsonUtility` 对缺失嵌套 DTO 字段自动实例化非空空对象、导致进战即误弹空白 `团队升级 Lv.0` 且每 0.1s 覆盖真升级弹窗的根因缺陷；
   - 升级 `yifuzhenwanyao-battle-server`：快照新增 `activeAbilities`（含名称/图标/等级/实时冷却比）与本命主动大招 `cast_ultimate`（8 向镇妖符法 + 8 秒冷却）、弹体速度方向 `vx/vy`、全队选卡期间暂缓战斗演算防暴毙、战败/撤离结算前先广播终帧快照防止血条残留旧值。
3. **OpenAI API (`gpt-image-2.6-sunburst` / `max`) 重制道家 Q 版春节战斗地图**：
   - 通过本机 DPAPI Slot 1 (`sk-proj-...crkA`) 传入项目确认的道家春节庭院参照原图（`original-base__bg_courtyard_landscape.png` 与道家山门战场参照原图），生成并落地 3 项无缝日光庭院地图素材与 `.generation.json` 回执（总运行图增至 244 项，同步更新 `yifuzhenwanyao-art` LFS 与 `yifuzhenwanyao-client`）：
     - `env_battle_ground_01.png`（无缝明亮日光暖砂岩道家庭院石板地面，含细腻青苔与桃花瓣）
     - `env_battle_arena_center_plaza.png`（透明中心太极八卦招财石阵地标）
     - `env_battle_prop_lantern_pillar.png`（透明日光翡翠瓦红灯笼元宝桃花石灯柱）
4. **完整战斗 HUD 与「道法技能」栏（对齐 `05-battle` / `survival_hud_normal` 规范）**：
   - 左上角色头像、气血条与修为经验条分层排布；顶部居中波次/时长/击破/灵币；右上防文字重叠的 `断线重连` / `撤离结算`；左下实时跟随 WASD/拖动的太极摇杆；右下 4 格自动道法技能槽 + 实时冷却遮罩 + 6 格被动心法徽章 + 空格/点击触发的本命大招槽；升级选卡与结算弹窗完整对齐道家玉牌视觉。
5. **实证验收**：
   - 真实 Unity 7000.0.0a22 默认 Direct3D 12 下运行 `YifuBattleSmokeReview.Run` 连接本地双服，14 项检查全部通过、0 报错、0 粉屏像素，输出 `smoke-lobby.png` / `smoke-battle-live.png` / `smoke-battle-ultimate.png` / `smoke-settlement.png`；
   - `yifuzhenwanyao-battle-server` `go test -v ./...` 与全栈 `python scripts/run_e2e_fullstack.py`（含 43 DTO 与 244 美术资产校验）100% 通过。

---

## 2026-12-04 · 仓库搭建、LFS 瘦身、全栈多人架构、良心商业化与 E2E 闭环验证

### 已完成交付与远端核验
1. **统一建仓（GitHub 账号 `luyuan-java`）**：
   - 主控仓：`https://github.com/luyuan-java/yifuzhenwanyao`（public）
   - 美术仓：`https://github.com/luyuan-java/yifuzhenwanyao-art`（**private**，463 项正式美术 + 2 字体，LFS 去重 457 对象）
   - 客户端：`https://github.com/luyuan-java/yifuzhenwanyao-client`（public，Unity 跨平台客户端，238 LFS 对象）
   - 平台服：`https://github.com/luyuan-java/yifuzhenwanyao-server`（public，原生 Fork 自 `luyuan-cpp/xuanming-server-mmo`，保留 `upstream`，新增独立目录 `yifu_platform/`，修改上游文件数 **0**）
   - 战斗服：`https://github.com/luyuan-java/yifuzhenwanyao-battle-server`（public，独立 Go 多人实时权威战斗服）
2. **Git LFS 瘦身实测数据**：
   - 冷归档私库（1.97 GB / 12 份归档包）→ 瘦身后 `yifuzhenwanyao-art` **199.97 MB（-89.38%）**；
   - 242 运行 PNG 与 30 名著人物 90 PNG 全部完成 **RGBA 逐像素 SHA256 无损校验**；
   - 131 张春节整页 UI 设计参考图转 `WebP q=92`（297.22 MB → 43.42 MB）；
   - 客户端 `DaoArtCatalog.json` 对 6 组同像素运行图启用别名去重（242 ID → 236 PNG，首包再省 5.91 MB）。
3. **验证与单测实证**：
   - `yifuzhenwanyao-battle-server`：`go test -v ./...` 全部通过（CORS 预检、0 数值票据守门、2 人开黑 WS 联机、重连票据、随时撤离与 HMAC 结算回调）；
   - `yifuzhenwanyao-server/yifu_platform`：`go test -v ./...` 全部通过（0 数值/0 抽卡/零拒审文案守门、Steam/微信分层商业化、永久免广告卡直领、全队春节主题视觉共享、永不过期战令领取、幂等结算回调；且上游文件修改数 = **0**）；
   - `yifuzhenwanyao-client`：真实 **Unity 7000.0.0a22** 批处理零报错编译并生成 `Assets/Scenes/MainGame.unity`（已挂载 `EventSystem` + `StandaloneInputModule` + `YifuMultiplayerGameController`），且 `dotnet run ClientContractCheck` 0 警告通过（35 个扁平 DTO、0 数值守门、242 运行图 + 11 身份 44 帧、WebGL/小游戏 `jslib`、0 裸 TCP）；
   - 全栈真进程 E2E：`python scripts/run_e2e_fullstack.py` 100% 通过。
   - 静态安全审计：全仓硬编码本地盘符路径 = `0`，明文 API Key = `0`。

### 下一步可推进事项（按需开展）
- 接入各渠道真实 SDK 密钥与商店配置（Steam AppID、WeChat AppID、TapTap/App Store/Google Play IAP 商品 ID）并进行真机实测；
- 如需补充新春节/玩法 UI 或美术素材，统一通过 `scripts/Invoke-ImageApi.ps1 -ForceCodexFallback` 调用本机已登录 Codex CLI（锁定 `gpt-image-2.6-sunburst` / `max`）生成并随图落盘仓库相对路径 `.generation.json` 回执。
