# 一符镇万妖（YiFu Zhen WanYao）· 跨平台多人联机动作闯关游戏主控仓库

> 本仓库为《一符镇万妖》多子模块统一总控仓（GitHub 账号：`luyuan-java`），完整落地**全主流平台 Unity `7000.0.0b2` 客户端（一端三风格可切换 + 横屏/竖屏两套独立 UI 与 Per-UI 显式锚点 + 按构建标志物理裁剪）+ 跟进上游 `xuanming-server-mmo` 的局外平台服 + 独立 Go 多人实时权威战斗服 + 零 P2W 良心商业化 + 三大独创杀手锏玩法 + 45 秒零说教新手引导 + 快慢双脑拟人 PVE（免费大模型自动热换）+ 玄冥 `xuanming-ui-1to1-fidelity` 1:1 零差别 UI 与 `SpriteAtlas V2` 图集 Icon 管线**。全仓严格使用相对路径、零明文密钥，换新电脑一键克隆并执行一次 `codex login` 即可无缝接续开发与出包。

---

## 1. Submodule 四仓总览与职责隔离

| 子模块目录 | GitHub 仓库 | 可见性 | 核心职责与解耦边界 |
|---|---|---|---|
| `yifuzhenwanyao-art` | `https://github.com/luyuan-java/yifuzhenwanyao-art` | **Private** | Git LFS 瘦身美术主仓（较 1.97 GB 冷归档缩减 **89.38%**）：收纳 `dao_q` / `coc_cartoon` / `native` 三套风格**横屏 (`1920×1080` / `1680×944`) + 竖屏 (`1080×1920` / `960×1568`) 两套独立商业 1:1 预览母图**、离线真字体 QA 合成图、2D 分层骨骼部件、地图贴图与 `.generation.json` 来源回执 |
| `yifuzhenwanyao-client` | `https://github.com/luyuan-java/yifuzhenwanyao-client` | Public | Unity `7000.0.0b2` 全主流平台客户端：3 大运行时底座 + `IPlatformService` + 主机预留、`IThemeAssetResolver` 一端三风格 + 横竖屏双独立 UI（Per-UI 显式锚点契约）、`SpriteAtlas V2` 图集 Icon 模式（`Padding >= 4px`）、`YifuSkeletalRig2D` 2D 分层骨骼一骨三肤、45 秒非阻断新手引导与 `-GameTheme` / `-Orientation` 物理裁剪出包 |
| `yifuzhenwanyao-server` | `https://github.com/luyuan-java/yifuzhenwanyao-server` | Public（Fork） | 局外平台服：原生 Fork 自 `luyuan-cpp/xuanming-server-mmo` 保留 `upstream`，**上游原有文件修改数 = 0**；全部局外业务（多渠道鉴权、建房匹配、0 数值商城、4 卷永不过期手记、1 局免费试穿结算回收推 8.5 折礼盒、缺口补齐包、64 位黑卡退款回收、6 位 PVE 战术工坊与 6 位同种子挑衅码）隔离于 `yifu_platform/` |
| `yifuzhenwanyao-battle-server` | `https://github.com/luyuan-java/yifuzhenwanyao-battle-server` | Public | 独立 Go 多人实时权威战斗服：1~5 人合作 / 2~10 人斗法 / 1v1 演武 / **90 秒极速高潮爽局**、20Hz 物理模拟、RFC 6455 WSS、**天罡合击满屏合体绝招**、Utility AI 快脑 + 免费大模型自动热换慢脑（含实时战局突变拦截器） |

---

## 2. 核心架构亮点与「凭什么玩我们」差异化特色

1. **原版 100% 玩法对齐 + 三大独创杀手锏**：
   - **100% 对齐并夯实核心肉鸽动作循环**：7 差异化武器 + 7 飞升超武、6 心法、4 槽 8 法宝 5 阶升品、5 大策略首领 + 6 行为小妖、5 英雄、5 免费阵法、6 天命海克斯、3 跨武器五行连携、新春爆竹桶、贪财聚妖坛、升级封印（Banish）、单人真暂停、伤害占比明细、单人倍速与免费 AI 道友助战。
   - **杀手锏 ① · 多人协同「天罡合击·一符镇万妖」满屏合体绝招**：跨端 6 位码秒开黑，队友协同积攒合击灵契（`fusionGauge 0..100`），满值触发金色符链合击大阵（`cast_coop_fusion`，单人局由免费灵宠/AI 道伴对等共鸣触发），击碎首领护体打出 `1.8s` 黄金破绽易伤窗与满屏剑雨护盾。
   - **杀手锏 ② · 活人感快慢双脑拟人 PVE + 6 位码整活规则工坊**：快脑具备包抄、预判抖动、0.4s 人类反应延迟与假动作扑空 `1.2s` 破绽窗；异步慢脑通过 `config/free_llm_providers.json` 自动追踪最新最强免费大模型（支持 `/v1/models` `auto` 升级、`:free` 校验、`mtime` 热重载、429 切源与实时快照突变拦截 `ValidateDirectiveAgainstLive`）；玩家自创规则一键生成 **6 位分享码**裂变挑战。
   - **杀手锏 ③ · 90 秒极速高潮模式（`blitz_climax`）+ 结算 6 位同种子挑衅码（`challengeCode`）**：开局直达 Lv.5 超武 + 天命道果迎战双首领高潮；每局结算生成确定性 **6 位挑衅码**，好友一键复刻同种子/同词缀残局比拼。
2. **45 秒零说教、随时可跳过的互动新手引导（`YifuInteractiveOnboarding`）**：
   - 零灰屏锁死，首局实操以非阻断气泡（`Top-Center` 显式锚点）+ 动态高亮箭头（完整支持横竖屏双套坐标）45 秒教会「走位索敌 → 躲红圈/爆竹反打破绽 → 三选一重随/封印 → 本命大招与合击大阵」，常驻「老玩家跳过引导」，云端持久化永不重复打扰，设置页支持随时重温。
3. **一端三风格 + 横屏/竖屏两套独立 UI + Per-UI 显式锚点契约（1 套代码 = 3 画风 × 横竖屏独立成品包）**：
   - 三套高辨识度原创画风：`dao_q`（道家 Q 版新春国风）、`coc_cartoon`（欧美明亮卡通奇幻部落风，100% 原创）、`native`（山海青绿琉璃绘卷神话风）；
   - 横屏（`1920×1080` / 弹窗 `1680×944`）与竖屏（`1080×1920` / 弹窗 `960×1568`）分别独立定稿母图、同源切图并配置 `layout.landscape.json` / `layout.portrait.json` 显式 `anchorMin/anchorMax/pivot/safeArea`，高频小图标与九宫格切片共用对应风格的 `SpriteAtlas V2`（`Atlas_UI_Common_<theme>` / `Atlas_Icons_<theme>` / `Atlas_Combat_<theme>`，`Padding >= 4px`）；
   - **配置驱动主包优先 + 按需拉取热切换（拒绝三套全塞单包）**：由 `config/theme_package_config.json`（同步至 `Assets/Resources/YifuThemeConfig.json`）指定出包默认优先内置风格 `primaryTheme`（如优先 `dao_q` 或优先 `coc_cartoon`），主包物理仅打入该 1 套优先风格（小游戏首包严格 `<= 4 MiB`）；其余风格经 `scripts/export_theme_packs.py` 导出为跨全平台单文件 `theme-packs/<themeId>/theme_<themeId>.yifupack`，玩家在游戏内点击切换其他风格时自动从平台服 `/theme-packs/` 或 CDN 按需拉取、落盘缓存并实时热切换 UI、2D 骨骼与地图。
4. **「不肝、不氪、不像上班、随时玩」高转化良心商业化**：
   - 代码级锁死 `combatBonus == 0`、`isGacha == false`、无体力、无每日打卡、无滚服战力榜；国内无版号小游戏 `prod` 自动隐藏真钱内购与赠礼；
   - PC 买断 + 全队共享 DLC、小游戏周限额自愿激励 + 永久免广告卡、0 数值陪伴灵宠（送免费青云小灵狐）、1 局免费试穿（结算自动回收直推缺口 8.5 折礼盒 `bundle_starter_impulse_85`）、4 卷永不过期游历手记与 64 位黑卡退款位图精准回收。

---

## 3. 核心规范与品质报告索引

- [AI 协作与十项全栈强制规范](AGENTS.md)
- [跨窗口/换电脑无缝接续总账](HANDOFF_PROGRESS.md)
- [详细阶段交付历史日志](docs/PROGRESS.md)
- [架构评估与全栈技术设计](docs/ARCHITECTURE.md)
- [玩法设计、100% 对齐清单与三大杀手锏](docs/GAMEPLAY_DESIGN.md)
- [玩家体验四条红线与良心商业化体系](docs/CONSCIENCE_MONETIZATION_AND_EXPERIENCE.md)
- [商业级 UI 生图与横竖屏同源 1:1 零差别流水线](docs/UI_COMMERCIAL_1TO1_PIPELINE.md)
- [UI 视觉契约、Per-UI 显式锚点与三层明度分离规范](docs/UI_VISUAL_CONTRACT.md)
- [Unity 1:1 实机视觉品质验收卡](docs/VISUAL_SCORECARD.md)
- [10,000 局蒙特卡洛数值平衡仿真报告](docs/BALANCE_MONTE_CARLO_REPORT.md)
- [公网生产部署、真实渠道切换与安全运维手册](docs/PRODUCTION_DEPLOYMENT_AND_CHANNEL_GUIDE.md)
- [多人联机安全审计报告](docs/SECURITY_AUDIT_REPORT.md)
- [5 维度 GameDev Skills 深度审计](docs/FIVE_DIMENSION_OPTIMIZATION_AUDIT.md)

---

## 4. 新电脑无缝接续指南（Clone → `codex login` → 一键联调 → 按风格/横竖屏出包）

前置依赖：`Git`、`Git LFS`、`Go 1.24+`、`Python 3.11+`、`.NET SDK 10+`、`Unity 7000.0.0b2`、以及本地 `Codex CLI`（生图用，无需明文 OpenAI API Key）。

```powershell
# 1. 拉取主控仓及全部 4 个子模块（含 Git LFS 实图）并装齐 38 仓 GameDev Skills + xuanming-ui-1to1-fidelity + manage-sprite-atlas
git lfs install
git clone --recurse-submodules https://github.com/luyuan-java/yifuzhenwanyao.git
cd yifuzhenwanyao
powershell -NoProfile -ExecutionPolicy Bypass -File scripts/install-gamedev-skills.ps1

# 2. 登录本机 Codex（供 gpt-image-2.6-sunburst / max 2D 生图使用，全仓零明文 Key）
codex login

# 3. 一键运行全栈真进程 E2E 联调验证（双服 + WSS 多人 + 三大杀手锏 + 商业化红线 + 横竖屏三风格契约）
python scripts/run_e2e_fullstack.py

# 4. 本地一键启动双服供 Unity 编辑器实机联调（平台服 :18081 / 战斗服 :18082）
powershell -NoProfile -ExecutionPolicy Bypass -File scripts/start_local_stack.ps1

# 5. 按配置优先内置单风格 (-PrimaryTheme / config/theme_package_config.json) 精简出包 + 同步导出其余风格按需 .yifupack 资源包
python scripts/export_theme_packs.py
powershell -NoProfile -ExecutionPolicy Bypass -File scripts/build_client_themes.ps1 -PrimaryTheme dao_q -Orientation both -Target WebGL
powershell -NoProfile -ExecutionPolicy Bypass -File scripts/build_client_themes.ps1 -PrimaryTheme coc_cartoon -Orientation both -Target Win64
powershell -NoProfile -ExecutionPolicy Bypass -File scripts/build_client_themes.ps1 -PrimaryTheme native -Orientation portrait -Target Win64
python scripts/audit_webgl_budget.py

# 6. 运行 10,000 局数值平衡蒙特卡洛仿真 & 跟进上游 xuanming-server-mmo 修复（零冲突校验）
python scripts/simulate_balance_montecarlo.py --runs 10000 --write-report docs/BALANCE_MONTE_CARLO_REPORT.md
powershell -NoProfile -ExecutionPolicy Bypass -File yifuzhenwanyao-server/yifu_platform/scripts/sync_upstream.ps1

# 7. 公网生产一键编排与状态自动备份/恢复（复制 deploy/.env.prod.example -> deploy/.env.prod 填入渠道凭证）
docker compose -f deploy/docker-compose.prod.yml up -d --build
powershell -NoProfile -ExecutionPolicy Bypass -File deploy/scripts/backup_state.ps1
```

---

## 5. 美术生产与提交通用铁律

- **2D 作图**：原 OpenAI API Key 已停用删除，统一调用 `powershell -NoProfile -ExecutionPolicy Bypass -File scripts/Invoke-ImageApi.ps1 -ForceCodexFallback ...`（走本机已登录 Codex CLI，`gpt-image-2.6-sunburst` + `max` 最高画质），每次生图必落盘 `.generation.json` 并如实汇报通道、模型画质、参考图与成图路径。
- **3D 模型与 2D 骨骼**：2D/2.5D 角色走 `YifuSkeletalRig2D` 分层骨骼一骨三肤；3D 优先检测本机 Tripo 或执行 Material/Texture Swap（不适合硬换的模型保持原样）。
- **即时推送**：每完成一项独立改动并校验通过后，先提交并推送各变动子模块（确认 `git lfs status` 清零），再更新并推送主控仓指针。
