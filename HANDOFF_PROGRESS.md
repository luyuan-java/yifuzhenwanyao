# 《一符镇万妖》跨窗口 / 换电脑无缝接续总账（HANDOFF_PROGRESS.md）

> **维护铁律**：本文件与 [AGENTS.md](AGENTS.md)、[README.md](README.md) 及详细阶段记录 [docs/PROGRESS.md](docs/PROGRESS.md) 同步随仓维护。每完成一个独立功能、美术产出、切片合图或联调门禁并验证通过后，立即更新本总账并按「先子模块（含 Git LFS 实图核验）→ 后主控仓指针」顺序 `git commit` + `git push`。全文件仅使用仓库相对路径，零明文密钥。

---

## 一、十项全栈规范执行矩阵与当前状态总览

| 规范模块 | 核心验收标准 | 当前状态 | 代码 / 资产 / 报告相对路径锚点 |
|---|---|---|---|
| **一、仓库与 Submodule + LFS 瘦身** | 主控仓 + 4 个独立子模块（`art` 私有 LFS 缩减 89.38%），大二进制与文本分离，小游戏首包 `<= 4 MiB` | **已完成并持续维护** | `.gitmodules`、`yifuzhenwanyao-art/.gitattributes`、`scripts/audit_webgl_budget.py` |
| **二、平台服跟进上游 + 独立多人战斗服** | `yifuzhenwanyao-server` Fork 自 `xuanming-server-mmo`（上游改动 = `0`，业务隔离于 `yifu_platform/`）；独立 Go 实时战斗服 WSS + HMAC 票据/回调；CORS `204` + 100% 扁平数组 DTO | **已完成** | `yifuzhenwanyao-server/yifu_platform/`、`yifuzhenwanyao-battle-server/`、`scripts/run_e2e_fullstack.py` |
| **三、全主流平台 Unity 客户端底座** | PC/桌面 + 原生移动 + WebGL/小游戏 + 主机预留，统一 `IPlatformService`，0 裸 TCP，`jslib` 自动识别 `wx/tt/ks/WebSocket`，`EventSystem` 完整挂载 | **已完成** | `yifuzhenwanyao-client/Assets/Scripts/Platform/`、`Assets/Plugins/WebGL/YifuWebSocketBridge.jslib` |
| **四、一端三风格架构（`dao_q` / `coc_cartoon` / `native`）** | 本地 Codex `gpt-image-2.6-sunburst (max)` 出齐三套风格横/竖屏独立 UI、角色骨骼部件与地图预览母图 → 同源 1:1 切图 → `config/theme_package_config.json` 配置驱动主包优先单风格内置（拒绝三套全塞一包）+ 其余风格导出跨端单文件 `.yifupack` 经 `/theme-packs/` 或 CDN 按需拉取缓存并实时热切换 UI / 2D 骨骼 / 地面贴图 | **已完成并经 Unity `7000.0.0b2` `.yifupack` 解码核验、40 屏实拍与优先单风格独立出包验收** | `config/theme_package_config.json`、`scripts/export_theme_packs.py`、`yifuzhenwanyao-client/Assets/Scripts/Theme/`、`scripts/build_client_themes.ps1` |
| **五、四条体验红线与良心商业化体系** | `combatBonus == 0`、`isGacha == false`、0 体力/0 打卡/0 战力榜、国内无版号小游戏 `prod` 物理隐藏真钱内购；PC 买断+共享 DLC、小游戏免广卡、0 数值灵宠、1 局免费试穿结算自动回收直推 8.5 折礼盒、¥1 破冰福印、4 卷永不过期手记、黑卡退款 64 位位图回收 | **已完成并经全栈 E2E `[5h/6]` 实测通过** | `yifuzhenwanyao-server/yifu_platform/internal/monetization/`、`docs/CONSCIENCE_MONETIZATION_AND_EXPERIENCE.md` |
| **六、原版 100% 对齐 + 三大杀手锏 + 45s 引导 + 双脑 PVE** | ① 原版全机制 100% 对齐（含 5 项肉鸽 QoL）；② 三大杀手锏：**天罡合击满屏合体绝招 (`cast_coop_fusion`)** + **快慢双脑拟人 PVE（免费大模型热换 & 突变拦截）& 6 位码工坊** + **90s 极速高潮模式 (`blitz_climax`) & 结算 6 位同种子挑衅码 (`challengeCode`)**；③ **45 秒非阻断可跳过新手引导**（云端持久化 + 设置重温） | **已完成并经双服单测、万局蒙特卡洛仿真与全栈 E2E 验收** | `yifuzhenwanyao-battle-server/internal/sim/`、`internal/tactics/slow_brain.go`、`yifuzhenwanyao-client/Assets/Scripts/Game/YifuInteractiveOnboarding.cs` |
| **七、上线交付四项硬门槛** | `-GameTheme` / `-Orientation` 批处理物理裁剪真实出包、`GAME_AUTH_MODE` / `GAME_PAY_MODE`（兼容 `DAO_*`）微信/抖音/Steam/Apple/Google 鉴权与回调验签、`deploy/` TLS/WSS/DB/自动备份/双服令牌桶限流防重放、全栈 E2E | **已完成（Win64 三风格裁剪包均已实编出包；WebGL 待安装 Unity Hub `WebGLSupport` 模块一键编出）** | `yifuzhenwanyao-server/yifu_platform/internal/channels/`、`deploy/`、`scripts/build_client_themes.ps1` |
| **八、`xuanming-ui-1to1-fidelity` + `SpriteAtlas V2` + 5 维度 Skills 优化** | 三套风格横屏 (`1920×1080`/`1680×944`) + 竖屏 (`1080×1920`/`960×1568`) 30 套独立 UI 包（681 显式锚点，静态区 `max_diff == 0`），9 张 `Atlas_{UI_Common,Icons,Combat}_<theme>.spriteatlasv2`（`Padding = 4px`、`Rotation=Off`、`Tight=Off`、`MipMap=Off`），运行时 `SpriteAtlas.GetSprite(key)`，`scale=1.000` 40 屏实拍验收 | **已完成（Unity `7000.0.0b2` 回读 `SpriteAtlasV2`、9 图集 `canBind=True`、40 屏 0 粉屏 / 1274 处文楷 0 杂体）** | `scripts/slice_three_themes_1to1.py`、`scripts/slice_portrait_and_anchors_1to1.py`、`yifuzhenwanyao-client/Assets/Editor/YifuBuildAndAtlasOptimizer.cs`、`docs/VISUAL_SCORECARD.md` |
| **九、模型分工与本地 Codex 美术规范** | 原 OpenAI API Key 已删除，全量 2D 图经 `scripts/Invoke-ImageApi.ps1 -ForceCodexFallback` 调本机已登录 Codex（`gpt-image-2.6-sunburst` / `max`），落盘相对路径 `.generation.json` 并汇报四项来源；2D 走分层骨骼，3D 检测本地 Tripo / Material Swap | **已锁定执行** | `scripts/Invoke-ImageApi.ps1`、`yifuzhenwanyao-art/themes/` |
| **十、规范落盘与每步立即 Commit & Push** | `AGENTS.md` / `README.md` / `HANDOFF_PROGRESS.md` 同步维护；子模块与 LFS 先推、主仓后推、核验远端 SHA | **已完成并持续遵守** | `AGENTS.md`、`README.md`、`HANDOFF_PROGRESS.md` |

---

## 二、已验收里程碑摘要（换窗口免重复排查）

1. **仓库、LFS 瘦身与双服基础闭环（2026-12-04 ~ 12-07）**：
   - 建立 `luyuan-java` 下主控仓与 4 子模块；`yifuzhenwanyao-art` 私有 LFS 瘦身 89.38%；`yifuzhenwanyao-server` 上游 0 修改；
   - 完成 5 英雄、7 武器 + 7 超武、4 槽法宝 5 阶升品、5 首领（含 3 新绘春节首领）、4 伴随灵宠（含全员免费 `pet_fox_free`）、5 免费阵法、周常词缀、快速匹配与 `duel_1v1` / `doufa` / `skill_clone` / `guard_furnace` / `polarity_doufa` 多模式；
   - 落地 4 卷永不过期手记书架、Steam 式缺口补齐包、免费试穿、房间礼炮/仙茶席、轻享/季享卡、预设与战绩收藏。
2. **双脑拟人 PVE、万局蒙特卡洛调优与生产加固（2026-12-08 ~ 12-18）**：
   - 完成 5 首领 Utility AI 快脑 + 多源免费大模型慢脑（`config/free_llm_providers.json` + `ValidateDirectiveAgainstLive` 突变拦截器）+ 6 位码 PVE 战术工坊；
   - 完成 10,000 局蒙特卡洛仿真调优（5 英雄胜率极差收敛至 `3.60% <= 8%`，通关率 `60.41%`）；
   - 完成 6 大天命海克斯、3 大跨武器五行连携、新春爆竹炸药桶、贪财聚妖坛；
   - 完成渠道鉴权/支付回调/64 位黑卡退款位图精准回收、双服令牌桶限流防重放及 `deploy/` 生产编排与自动备份脚本。
3. **`dao_q` 风格 9 屏玄冥 1:1 同源商业 UI 与 5 项肉鸽 QoL（2026-12-27 ~ 12-29）**：
   - 通过本机已登录 Codex CLI（`local_codex_cli`，`gpt-image-2.6-sunburst` / `max`）生成 `dao_q` 全部 9 屏商业母图（`lobby` / `battle_hud` / `upgrade` / `settlement` / `modal_shell` / `character` / `bestiary` / `shop` / `pause`），全部完成同源切图（61 切片、236 坐标框、静态掩码 `staticLockDiffMax == 0`）与真字体 `LXGWWenKaiLite-Medium.ttf` 离线 QA 合成；
   - 战斗服与客户端实装升级选卡封印（`banish_upgrade`）、单人真暂停（`set_pause`）、结算逐源伤害占比（`damageBreakdown`）、单人倍速（`set_speed_scale`）与免费可选 AI 道友助战（`spawn_ai_allies`）。
4. **一端三风格 × 横竖屏双独立 UI + 配置驱动主包优先单风格 & `.yifupack` 按需拉取热切换（2026-12-29 ~ 12-30）**：
   - 新增 `config/theme_package_config.json`（同步至 `Assets/Resources/YifuThemeConfig.json`）与 `scripts/export_theme_packs.py`，按配置指定出包默认优先内置风格 `primaryTheme`（主包仅打入 1 套优先风格），并将三套风格分别导出为跨端单文件 `theme-packs/<themeId>/theme_<themeId>.yifupack`（完整保留 `.png.meta` 九宫格 `border`、2D 骨骼关节 `pivot/PPU` 与地图 `Repeat` 平铺）；
   - 平台服 `yifu_platform` 新增 `/theme-packs/` 安全静态分发（含 CORS `204` 与防目录穿越单测，上游改动数仍为 `0`），客户端实装 `YifuRuntimeThemePack` + `YifuThemeManager.EnsureThemeReadyAndActivate` 按需拉取、持久化磁盘缓存与三风格直选热切换，通过 Unity `7000.0.0b2` 真机解码核验、优先 `coc_cartoon` 精简出包与全栈 E2E `[5i/6]` 验证。

---

## 三、新电脑 5 分钟接续检查清单

1. **克隆与 LFS 拉取**：
   ```powershell
   git lfs install
   git clone --recurse-submodules https://github.com/luyuan-java/yifuzhenwanyao.git
   cd yifuzhenwanyao
   ```
2. **一键同步 38 仓 GameDev Skills + `xuanming-ui-1to1-fidelity` + `manage-sprite-atlas`**：
   ```powershell
   powershell -NoProfile -ExecutionPolicy Bypass -File scripts/install-gamedev-skills.ps1
   ```
3. **登录本机 Codex CLI（生图唯一凭证，无需配置任何明文 API Key）**：
   ```powershell
   codex login
   codex login status
   ```
4. **跑通全栈自动化回归门禁**：
   ```powershell
   python scripts/run_e2e_fullstack.py
   python scripts/simulate_balance_montecarlo.py --runs 10000
   ```
5. **在 Unity `7000.0.0b2` 执行 1:1 离屏高保真截图验收或按风格物理裁剪构建**：
   ```powershell
   powershell -NoProfile -ExecutionPolicy Bypass -File scripts/build_client_themes.ps1 -PrimaryTheme coc_cartoon -Target Win64
   ```

---

## 四、本机环境备注与已知待填项（透明交接）

- **Unity 版本**：工程锁定 `7000.0.0b2`（当前开发机安装路径为本机 Unity Hub `7000.0.0b2`，已安装 `Windows Standalone` 与 `Android` 构建模块；若在新机器出 `WebGL` 包，请在 Unity Hub 为 `7000.0.0b2` 勾选 `WebGL Build Support` 模块后运行 `scripts/build_client_themes.ps1 -GameTheme <theme> -Target WebGL`）。
- **本地 Tripo 3D 检测**：当前开发机未安装本地 Tripo 客户端，项目主视觉为 2D/2.5D 俯视动作闯关，角色走 Unity 2D 分层部件骨骼一骨三肤，战场地面 Quad 与场景道具走三风格贴图/材质直换（`TripoLocalDetector` 已预置自动探测钩子）。
- **公网提审待填环境变量**（上线前复制 `deploy/.env.prod.example -> deploy/.env.prod` 填入）：`GAME_AUTH_MODE=prod`、`GAME_PAY_MODE=prod`、`YIFU_CN_MINIGAME_LICENSED`、`WECHAT_APP_ID/SECRET`、`DOUYIN_APP_ID/SECRET`、`STEAM_WEB_API_KEY/APP_ID`、`YIFU_PAYMENT_WEBHOOK_SECRET`、`YIFU_AD_CALLBACK_SECRET` 及可选免费大模型军师环境变量 Key（`GROQ_API_KEY` / `CEREBRAS_API_KEY` / `GEMINI_API_KEY` / `OPENROUTER_API_KEY` / `SILICONFLOW_API_KEY` / `ZHIPU_API_KEY`）。
