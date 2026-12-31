# 《一符镇万妖》（YiFu Zhen WanYao）AI 协作、十项全栈规范与必装 GameDev Skills 总纲

> `CLAUDE.md` 通过 `@AGENTS.md` 单行导入本文件，Codex / Claude Code / Antigravity / Copilot 共同遵守。全仓脚本、配置、代码与文档一律使用**仓库相对路径**（或 `~/.agents/...`），严禁硬编码本机盘符或提交任何明文密钥。

- **技术栈**：Unity `7000.0.0b2` 客户端（PC/桌面 + 原生移动 + WebGL/小游戏 + 主机预留，统一 `IPlatformService`）+ Go 局外平台服（Fork 跟进 `xuanming-server-mmo`）+ 独立 Go 多人实时权威战斗服
- **核心品类**：多人联机动作闯关。队友选择武器、心法与法宝，在关卡内构筑符法、协同镇妖并挑战首领。另有轻对抗斗法。

---

## 一、红线、优先级与十项强制工程规范

### 1.1 裁决优先级与版本安全
1. **优先级**：`本轮用户显式指令 > 本仓规范（AGENTS.md / README.md / HANDOFF_PROGRESS.md） > 玩家体验与良心商业化四条红线 > 外部 GameDev Skills`。
2. **即时提交推送（防掉盘 & 换电脑无缝接续铁律）**：
   - 动手前必查 `git status -sb`，严禁覆盖或回退既有未提交成果，严禁 `git push --force` 或破坏性 `git reset --hard`。
   - 每完成一个独立功能、修复、图片/UI/骨骼产出或文档更新并自检通过后，**立即执行 `git add`、`git commit` 与 `git push`**，严禁本地积压。
   - **子模块先行顺序**：先提交并推送发生变动的子模块（`yifuzhenwanyao-art` / `yifuzhenwanyao-battle-server` / `yifuzhenwanyao-server` / `yifuzhenwanyao-client`，确认 `git lfs status` 无未推送 LFS 实图对象），再在主控仓更新并推送 submodule 指针，最后核验远端 `origin/main` SHA 回执。

### 1.2 仓库、Submodule 与 Git LFS 瘦身（第一部分）
- 主控仓：`luyuan-java/yifuzhenwanyao`
- 四大独立子模块：
  1. `yifuzhenwanyao-art`（Private，Git LFS 瘦身正式美术与三套风格横/竖屏商业 1:1 母图/QA 审片仓）
  2. `yifuzhenwanyao-client`（Public，Unity 全主流平台客户端）
  3. `yifuzhenwanyao-server`（Public，Fork 自 `luyuan-cpp/xuanming-server-mmo`，保留 `upstream`）
  4. `yifuzhenwanyao-battle-server`（Public，独立 Go 多人实时权威战斗服）
- **LFS 瘦身准则**：拆分大二进制（`.png`/`.webp`/`.ttf` 走 Git LFS）与纯文本代码/JSON；小图标离线 Lanczos3 预缩，冷归档不进运行包，保障每套小游戏首包严格 `<= 4 MiB` 且正式运行画质零折损。

### 1.3 服务端双服解耦架构（第二部分）
1. **局外平台服（`yifuzhenwanyao-server`）**：保留 `upstream -> https://github.com/luyuan-cpp/xuanming-server-mmo.git` 同步链路（`yifu_platform/scripts/sync_upstream.ps1`），**修改上游原有文件数必须恒等于 `0`**；本项目全部局外业务（鉴权、房间、匹配、0 数值商城、手记书架、炼器、PVE 战术工坊、挑衅码、偏好同步、渠道订单/退款位图回收）100% 隔离在独立目录 `yifu_platform/`。
2. **独立多人实时战斗服（`yifuzhenwanyao-battle-server`）**：完全独立于 `xuanming-server-mmo` 战斗服，专注 1~5 人合作 / 2~10 人斗法 / 1v1 演武 / 90s 极速高潮等多人联机实时模拟（20Hz 权威 Tick、10Hz 快照、RFC 6455 WSS），仅通过轻量 HMAC 签名接口与平台服对接（建房 `/internal/v1/rooms/create`、重连票据、结算回调 `/internal/v1/battle/settlement`）。
3. **WebGL / 小游戏协议兼容**：双服默认放行 `OPTIONS` CORS 预检（`204`），全部 HTTP / WebSocket JSON 载荷统一采用兼容 Unity `JsonUtility` 的**扁平 `[Serializable]` 数组结构（0 动态 `map` / `Dictionary`）**。

### 1.4 全主流平台 Unity 客户端底座（第三部分）
采用 **3 大运行时底座 + 1 层 `IPlatformService` 适配层 + 主机预留**，核心玩法与网络同步零平台耦合：
1. **PC / 桌面端（Windows / macOS）**：Steam（含 Steam Deck）、WeGame、Epic Games Store、TapTap PC、itch.io；键鼠 + 手柄双输入，16:9 / 16:10 / 21:9 宽屏安全区与 Steamworks 票据预留。
2. **原生移动端（Android / iOS / HarmonyOS NEXT）**：TapTap、好游快爆、B 站、4399、App Store、Google Play、华米 OV 应用宝、鸿蒙原生；触控摇杆、异形屏/折叠屏 `Screen.safeArea`、ASTC 压缩与热更分包。
3. **WebGL / WASM 小游戏与网页端**：微信 `wx.*`、抖音 `tt.*`、快手 `ks.*`、QQ、B 站、支付宝、快游戏及 Discord Activities、YouTube Playables、Poki、CrazyGames、Telegram Mini Apps；**严禁裸 TCP Socket（0 `System.Net.Sockets`）**，统一走 `WSS / HTTPS` 与 `YifuWebSocketBridge.jslib`，首包严格 `<= 4 MiB`。
4. **主机预留（Switch / Switch 2 / PS5 / Xbox Series X|S）**：统一手柄映射与模态 `CanvasGroup` 焦点隔离，场景强制挂载 `EventSystem` + `StandaloneInputModule`。

### 1.5 一端三风格换皮架构：无图先重做定稿 + 横/竖屏独立两套 UI + 2D 骨骼/3D 贴图 + 按构建标志物理裁剪（第四部分）
**核心目标**：玩法逻辑、数值、碰撞/判定框、联机协议 100% 同一套，不同风格与不同横竖屏客户端可无缝同房联机；支持开发期一键实时切风格/切横竖屏、正式出包按 `-GameTheme` 与 `-Orientation` 物理裁剪单套资源进包：
1. **三套高辨识度原创美术风格（`yifuzhenwanyao-art/themes/{dao_q,coc_cartoon,native}/{ui/landscape,ui/portrait,characters,map}/`）**：
   - **`dao_q`（道家 Q 版新春国风）**：明快雅致道家 Q 版角色、朱砂/鎏金/青玉/宣纸质感 UI、日光道家庭院与仙山地标地图；
   - **`coc_cartoon`（欧美明亮卡通奇幻部落风）**：高饱和明亮日景、欧美 3D 渲染质感转 2D 粗轮廓大头 Q 比例、厚涂暖橡木/石砖/绿茵草地场景与强触感立体圆角木石金属按钮 UI（**100% 原创角色/道具/纹章美术，严禁照搬或侵犯任何第三方受版权保护形象与商标**）；
   - **`native`（山海青绿琉璃绘卷原生神话风）**：差异化第三套高辨识度原创风格——青绿山水矿物岩彩（孔雀石青绿 + 青金石蓝 + 香槟曜金 + 云母浮雕琉璃框）UI、山海神话灵修角色与昆仑瑶台青绿云海地图，与 `dao_q` 朱砂喜庆风及 `coc_cartoon` 欧美卡通木石风形成鲜明三足鼎立反差。
2. **硬前置门禁：无原画/无 UI 预览图必须先重做定稿，且横屏/竖屏两套 UI 严格分开独立制作**：
   - 凡是没有原画或完整 UI 预览母图（或原图平淡粗糙）的模块，严禁无图盲拼！必须先用本地已登录 Codex（`gpt-image-2.6-sunburst` + `max` 最高画质）把三套风格的原画及**「横屏版 (`1920×1080` / 弹窗 `1680×944`) + 竖屏版 (`1080×1920` / 弹窗 `960×1568`) 两套分开的商业 UI 预览母图」**重做定稿，后续切图、图集、骨骼与客户端装配一律严格沿该定稿母图推进。
3. **2D / 2.5D 骨骼动画与 3D 材质/本地 Tripo 务实策略**：
   - **2D / 2.5D 角色**：优先采用 **2D 分层部件骨骼动画（`YifuSkeletalRig2D` 分部件骨骼树：躯干/头部/主手器物/副手符印 + 4 段动作曲线）**，实现一套骨骼关节树无缝切换 `dao_q` / `coc_cartoon` / `native` 三套风格部件皮肤与外观换装；
   - **3D 模型与地表网格**：新建 3D 资产优先检测本机已安装的 **Tripo**（`TripoLocalDetector`）；三风格切换时，支持 UV/材质直换的网格（如战场地面 Quad）直接执行 **Material / Texture Swap**（100% 复用碰撞与坐标），结构不支持硬换的保持原样不强行穿帮。
4. **配置驱动主包优先单风格 + 按需拉取独立资源包热切换（拒绝三套塞一包）**：
   - 客户端严禁写死单一风格或单朝向路径，统一经 `IThemeAssetResolver` / `YifuThemeManager` 按逻辑键与当前横/竖屏朝向解析至对应风格的 `SpriteAtlas V2`、骨骼皮肤与 `layout.landscape.json` / `layout.portrait.json`；全风格锁定同一脚底根点 Pivot 与逻辑碰撞半径。
   - **配置驱动优先内置**：`config/theme_package_config.json`（同步至 `Assets/Resources/YifuThemeConfig.json`，`bundleAllInBasePackage = false`）显式声明当前包的默认优先风格 `primaryTheme`（如 `dao_q`、`coc_cartoon` 或 `native`）；构建脚本 `scripts/build_client_themes.ps1 -PrimaryTheme dao_q|coc_cartoon|native -Orientation landscape|portrait|both`（兼容 `-GameTheme`）先调用 `scripts/export_theme_packs.py` 导出跨全平台单文件按需资源包 `theme-packs/<themeId>/theme_<themeId>.yifupack`，再物理移出非优先风格资源，使主包**仅携带 1 套优先内置风格**（确保小游戏首包 `<= 4 MiB`）。
   - **运行时按需拉取与热切换**：单风格优先出包后，客户端界面仍完整展示三套可选风格并标注状态（`[主包优先]` / `[已缓存]` / `[按需拉取]`）；当玩家切换至非主包内置风格时，`YifuRuntimeThemePack` 自动从配置源 `remoteThemePackBaseUrl`（默认平台服 `/theme-packs/<themeId>/theme_<themeId>.yifupack` 或 CDN）拉取单文件资源包、落盘本地缓存（完整保留九宫格 `border`、骨骼 `pivot/PPU` 与地图 `Repeat` 平铺）并实时热切换 UI、2D 骨骼与战场地面。

### 1.6 玩家体验四条红线与高转化良心商业化（第五部分）
1. **代码级强制校验四条硬红线**：
   - **不像上班**：`staminaCap == 0`、`dailyMandatoryQuests == 0`、`loginStreakPenalty == false`、`fixedHourForcedEvents == false`、`combatPowerLeaderboard == false`；
   - **不氪（零 P2W）**：商城与手记全 SKU 强制 `combatBonus == 0`、`isGacha == false`；
   - **不肝（随时玩随时停）**：90 秒极速局 ~ 10 分钟标准局自由选，单人支持真暂停（`ESC`）与倍速（`1x/1.5x/2x`），全模式支持随时优雅撤离结算保留收益；
   - **过审零风险**：国内无版号小游戏在 `prod` 下物理隐藏并拦截真钱内购与赠礼，激励视频默认关闭按端门控。
2. **分层高转化良心变现组合**：
   - **PC / 主机**：低价买断本体 + 「房主买断、全队 5 人共享」内容扩展 DLC + 创始典藏包（全链路 0 广告）；
   - **小游戏 / 网页**：0 插屏广告，周限额自愿激励视频 + 一次性低价 **「永久免广告特权卡」**（买断直领）；
   - **纯外观与情绪消费闭环**：主题皮肤、**0 数值陪伴灵宠**（全员永久送免费默认灵宠 `pet_fox_free`）、满屏弹幕特效、八卦金光阵纹、金玉飘字、结算朱印（含 ¥1 迎新破冰 `seal_starter_1cny`）、斗法空投喜报旗、开黑房礼炮/仙茶席全队沾喜气；
   - **转化三板斧**：① **1 局/限时免费试穿试带**（`oneMatchOnly` 打完结算自动回收并弹出直推收藏/8.5折礼盒入口，绝不授永久权）；② **Steam 式缺口 8.5 折/梯度套装补齐包**（`bundle_starter_impulse_85` 等自动扣减已拥有单品 + 报价防并发错买）；③ **好友纯外观赠礼**（配 64 位黑卡退款位图精准回收硬闸）；
   - **永不过期多卷游历手记书架**：4 卷自由切换、先玩后买、绝不赛季清零。

### 1.7 原版 100% 玩法对齐、「凭什么玩我们」三大杀手锏、45 秒零说教引导与双脑拟人 PVE（第六部分）
1. **原版/参考基线 100% 完整对齐**：7 差异化武器 + 7 配对飞升超武、6 心法、4 槽 8 法宝 5 阶升品、5 首领 + 6 行为小妖、奇遇坛、队友互救、5 英雄、5 阵法、6 天命海克斯、3 跨武器五行连携、爆竹炸药桶、贪财聚妖坛、升级封印（Banish）、单人真暂停、伤害占比明细、单人倍速与免费 AI 道友助战 100% 完整跑通零缩水。
2. **「凭什么玩我们」三大独创杀手锏玩法（拒绝平庸换皮）**：
   - **杀手锏 ① · 强互动多人协同「天罡合击·一符镇万妖」满屏合体绝招**：队友协同作战/施放本命符法积攒团队合击灵契（`fusionGauge 0..100`），满值协同触发满屏金色符链连携合体大阵（`cast_coop_fusion`，单人局由免费伴随灵宠 / AI 道伴对等共鸣触发！），直接震碎首领护体进入 `1.8s` 黄金破绽易伤窗并倾泻全屏镇妖剑雨 + 全队护盾回春，自带 15 秒短视频传播高光；
   - **杀手锏 ② · 活人感快慢双脑拟人 PVE + 玩家自创 6 位码整活战术工坊**：Utility AI 快脑（弧线包抄、人类反应延迟、预判角抖动、5 种性格、假动作扑空 `1.2s` 破绽反打窗）+ 非阻塞协程慢脑（`config/free_llm_providers.json` 零明文 Key 级联 Groq / Cerebras / Gemini Flash / OpenRouter `:free` / 硅基流动 / 智谱 GLM-Flash / 本地 Ollama，支持 `model: "auto"` 轮询 `/v1/models` 自动追踪最新最强免费大模型、`:free` 后缀安全校验、剥离 `<think>`、文件 `mtime` 免重启热换、429 冷却切源、**实时战局快照过时/突变拦截器 `ValidateDirectiveAgainstLive`** 及 0ms 本地启发式兜底）+ 局外工坊生成 **6 位分享码**一键拉群挑战；
   - **杀手锏 ③ · 90 秒零门槛极速高潮爽局（`blitz_climax`）+ 结算 6 位同种子挑衅码（`challengeCode`）**：提供开局即 Lv.5 觉醒超武 + 天命道果直面双首领狂潮的 **90 秒极速高潮模式**；且任意对局结算均生成确定性 **6 位同图挑衅码**，好友输入挑衅码即可一键复刻完全相同的随机种子、首领序列与词缀配置同台比拼。
3. **45 秒零说教、可跳过互动新手引导（`YifuInteractiveOnboarding`）**：
   - 严禁灰屏锁死与连弹文字框！首局实操采用**非阻断悬浮气泡 (`Top-Center` 显式锚点) + 动态目标高亮箭头**（完整适配横屏与竖屏两套独立坐标）45 秒自然走完 4 步核心闭环（① 走位与自动索敌符法 → ② 躲红圈/引爆爆竹桶与首领破绽反制 → ③ 三选一构筑与免费重随/封印防卡手 → ④ 本命绝招与合体大阵爆发）；
   - 全程常驻 **「老玩家跳过引导」** 按钮，完成后同步写入本地与平台服云档案（`tutorialCompleted`）永不重复打扰，并支持在【系统设置】随时一键重温。

### 1.8 上线交付四项硬门槛（第七部分）
1. **实机 & 多风格/多朝向批处理真实出包**：提供 `scripts/build_client_themes.ps1` 支持 `-GameTheme dao_q|coc_cartoon|native|all` 与 `-Orientation landscape|portrait|both`，实际产出可运行构建包（含 `Builds/WebGL`）并校验首包预算 `<= 4 MiB` 与横竖屏 1:1 界面点测验收。
2. **真实渠道 SDK 适配与服务端验单闭环**：支持 `GAME_AUTH_MODE=sandbox|prod`（兼容 `DAO_AUTH_MODE`）与 `GAME_PAY_MODE=sandbox|prod`（兼容 `DAO_PAY_MODE`），落地微信 `jscode2session`、抖音 `code2Session`、Steam `ISteamUserAuth`、Apple App Store / Google Play 凭据核验、权威预下单、异步回调幂等验签补单、64 位位图退款精准回收及激励视频回调。
3. **公网生产部署加固**：`deploy/` 提供 TLS + WSS 保活 Nginx / Caddy、Docker Compose、systemd、PostgreSQL / MySQL / SQLite WAL 建表与 SHA256 自动备份恢复脚本；HTTP 与 WS 双端实装 IP+账号令牌桶限流、单 IP WS 并发连接上限、`16 KiB` 单包上限、`X-Request-Nonce` 防重放与结构化审计日志。
4. **全栈自动化联调硬证据**：双服 `go test`、10,000 局蒙特卡洛数值仿真、`ClientContractCheck`、Unity `7000.0.0b2` 三风格横竖屏双端 + 21:9/9:19.5 1:1 离屏高保真截屏与联机冒烟、`python scripts/run_e2e_fullstack.py` 全绿通过。

### 1.9 `xuanming-ui-1to1-fidelity` 零差别 UI 还原 + 横竖屏独立锚点契约 + `SpriteAtlas V2` 图集 Icon 模式（第八部分）
1. **横屏版与竖屏版两套 UI 严格分开独立制作（严禁横竖屏互相硬缩拉伸）**：
   - **横屏版 UI（Landscape）**：独立基准画布 `1920×1080`（弹窗母图 `1680×944`，16 倍数整数像素，`matchWidthOrHeight = 1f`，`scale = 1.000`），导出独立 `ui/landscape/` 三件套与 `layout.landscape.json`；
   - **竖屏版 UI（Portrait）**：独立基准画布 `1080×1920`（弹窗母图 `960×1568`，16 倍数整数像素，`matchWidthOrHeight = 0f`，`scale = 1.000`），针对单手拇指区、顶部刘海、底部 HomeBar 与右上角小游戏胶囊独立排版，导出独立 `ui/portrait/` 三件套与 `layout.portrait.json`；
   - **每个 UI 各自显式定锚点（Per-UI Anchor Contract）**：每个 UI 根节点、HUD 挂件与面板控件均在 `layout.<orientation>.json`（`rootAnchor` / `anchors`）与双朝向画布 Prefab（`YifuCanvas_Landscape.prefab` / `YifuCanvas_Portrait.prefab`）中显式定义 `anchorMin`、`anchorMax`、`pivot` 与 `safeArea`（全屏遮罩 `Stretch-Full`、顶部横匾 `Top-Center`、左上/右上 `Top-Left / Top-Right` 避让胶囊、左下摇杆/右下技能坞 `Bottom-Left / Bottom-Right` 避让底部安全区、浮动弹窗 `Middle-Center` 且内部子控件相对左上 `(0,1)` 整数落位），确保在 `16:9 / 16:10 / 21:9` 与 `9:16 / 9:19.5 / 折叠屏` 下均零偏位、零裁边、零重叠。
2. **三阶段 1:1 同源流水线（根除 R1~R5）+ `SpriteAtlas V2` 图集 Icon 模式**：
   - **阶段 A（商业母图定稿）**：`local_codex_cli`（`gpt-image-2.6-sunburst` / `max`）生成横屏与竖屏定稿母图，透明浮窗四角 `alpha == 0`、明亮柔和日景、零光污染、零错字；
   - **阶段 B（同源三件套直切）**：从同一张 `master_approved.png` 原位剥离 `shell_empty.png`（静态掩码 `max_diff == 0`）、`slices/*.png` 与 Lanczos3 离线预缩 Icon（清理 `alpha <= 3` 隐形脏尘），输出含显式锚点的 `layout.<orientation>.json` 与真字体 `qa_composite.png`；
   - **阶段 C（`SpriteAtlas V2` 图集 Icon 模式 + `scale = 1.000` 装配）**：全部 UI 图标、按钮、页签、九宫格切片按主题统一打包为 **`Atlas_UI_Common_<theme>.spriteatlasv2`**、**`Atlas_Icons_<theme>.spriteatlasv2`** 与 **`Atlas_Combat_<theme>.spriteatlasv2`**（横竖屏复用同一风格小图标图集，零重复占包体），强制 **`EditorSettings.spritePackerMode = SpritePackerMode.SpriteAtlasV2`、`Padding >= 4px`、`Allow Rotation = Off`、`Tight Packing = Off`、`Generate Mip Maps = Off`、`sRGB = On`、ASTC_6x6 平台压缩**，大底壳 `shell_empty.png` 独立分层不挤爆 2048 图集；运行时统一经 `SpriteAtlas.GetSprite(key)` 读取，并输出横竖屏 Unity 1:1 实拍与母图对照核验。

### 1.10 模型分工与本地已登录 Codex 美术生产规范（第九部分）
1. **代码与工程（Gemini）**：架构、协议、双服 Go 代码、Unity C#、`SpriteAtlas V2`、横竖屏显式锚点、2D 骨骼绑定、编译与全栈自动化验证全部由 Gemini 完成。
2. **2D 生图（统一调用本机已登录 Codex CLI，原 OpenAI API Key 已删除）**：
   - 统一通过 `scripts/Invoke-ImageApi.ps1 -ForceCodexFallback` 调用本机已登录的 **Codex CLI（`codex exec --enable image_generation`，锁定 `gpt-image-2.6-sunburst` + `max` 最高画质）**，仓库零明文 Key，换新电脑只需执行一次 `codex login` 即可无缝续产；
   - **每次生图必须汇报四项来源信息**：① 实际生成通道（`本地已登录 Codex 账号 · local_codex_cli`）；② 实际调用模型与画质规格（`gpt-image-2.6-sunburst` / `max`）；③ 实际传入参考图路径；④ 成图与 `.generation.json` 回执路径。
3. **3D 模型与降级兜底**：3D 优先检测本机 **Tripo** 或对既有网格做 Material/Texture Swap（不适合换贴图的保持原样不硬换）；仅当本机 Codex 未安装/未登录或调用失败时停止生图并输出纯功能制图清单交手动 Codex 窗口。

---

## 二、本项目 5 维度优化优先调用的 GameDev Skills

> 所有 38 仓游戏开发 Skills + `xuanming-ui-1to1-fidelity` + `manage-sprite-atlas` 已统一安装到 **Codex (`~/.codex/skills`)、Claude Code (`~/.claude/skills`)、Antigravity (`~/.gemini/config/skills`)、Copilot (`~/.copilot/skills`) 与 `~/.agents/skills`**；跨仓检索优先调用总路由 **`gamedev-skills-hub`**。换新电脑一键补齐：
> ```powershell
> powershell -NoProfile -ExecutionPolicy Bypass -File scripts/install-gamedev-skills.ps1
> ```

| 优化维度 | 本项目优先调用 Skills | 核查重点 |
|---|---|---|
| **① 代码、联机与客户端性能** | `claude-code-game-studios`、`unity-csharp-scripting`、`unity-build-pipeline`、`optimize-web`、`multiplayer-networking`、`game-arch-patterns`、`game-perf-patterns`、`gamedev-security-audit`、`gamedev-perf-profile`、`gamedev-soak-test` | GC 热路径、对象池、`SpriteAtlas V2` 合批、WebGL/IL2CPP 裁剪、防刷限流、断线重连与 Soak 压测 |
| **② 策划文档与数值平衡** | `gamedev-balance-check`、`roguelike`、`rpg`、`level-design`、`ai-behavior-trees-utility-ai`、`game-ai`、`procedural-gen`、`gamedev-launch-checklist` | 10,000 局蒙特卡洛仿真、防退化策略、三大差异化杀手锏、反上班合规与上线清单 |
| **③ UI / UX 与字体排版** | `xuanming-ui-1to1-fidelity`、`ui-commercial-1to1-pipeline`、`manage-sprite-atlas`、`game-ui-workflow`、`game-ui-ux`、`ui-ux-pro-max`、`create-ui`、`optimize-text-mesh-pro` | 三风格横竖屏独立同源 `shell_empty/slices/layout.<orientation>.json`、Per-UI 显式锚点、`SpriteAtlas V2` `Padding>=4`、胶囊避让、45s 非阻断引导、内置楷体零缺字 |
| **④ 角色、骨骼动画与特效** | `xuanming-2d-skeletal-8dir-pipeline`、`spine-animation-ai`、`unity-animation`、`sprite-gen`、`sprite-editor`、`manage-sprite-atlas`、`pixelfx`、`create-vfx-effects`、`create-game-assets` | 2D 分层骨骼一骨三肤换装、动作 4 段节奏、0.08s 受击白闪 Shader + 粒子 + 跳字三连击 |
| **⑤ 场景、手感、相机与音频** | `game-feel`、`camera-systems`、`shader-programming`、`dream-loop`、`craft-game-floors`、`audio-design`、`optimize-audio`、`route-audio-to-mixer-groups`、`input-systems`、`save-systems` | 三层明度/饱和度分离、指数平滑相机、`trauma^2` 震屏与 35–55ms 顿帧、3–5% 随机音高与分贝总线 Ducking |

---

## 三、成品标杆四大品质门禁（强制，无实测证据不得宣称过关）

| 品质板块 | 强制绑定 Skills | 核心落地动作 | 必交过关证据 |
|---|---|---|---|
| **① UI 品质** | `xuanming-ui-1to1-fidelity`、`manage-sprite-atlas`、`game-ui-workflow`、`game-ui-ux` | 本地 Codex `gpt-image-2.6-sunburst (max)` 出齐三风格**横屏 + 竖屏两套独立预览母图** → 同源剥离 `shell_empty.png` + `slices/*.png` + 含 Per-UI 显式锚点的 `layout.<orientation>.json`（静态区 `max_diff == 0`）→ 打包 `Atlas_UI_Common_<theme>.spriteatlasv2` / `Atlas_Icons_<theme>.spriteatlasv2`（`Padding >= 4px`）→ 客户端 `1920×1080` 与 `1080×1920` `scale=1.000` 装配 | 离线真字体 `qa_composite.png`（`max_diff == 0`）+ 横竖屏及 21:9/9:19.5 Unity 1:1 实拍与母图并排对照 + `SpriteAtlas.GetSprite` 实测通过 |
| **② 场景品质** | `dream-loop`、`craft-game-floors`、`shader-programming`、`camera-systems` | 三套风格独立地表与地标贴图 → 强制**三层明度/饱和度分离**（Layer 1 地表低饱和降明，Layer 2 角色高饱和+脚底影+边缘光，Layer 3 弹幕/预警高对比）+ 环境粒子 | 三风格实机场景截屏对比 + `docs/VISUAL_SCORECARD.md` 评分记录 |
| **③ 角色动作与手感** | `spine-animation-ai`、`unity-animation`、`game-feel`、`create-vfx-effects`、`audio-design` | 2D 分层部件骨骼一骨三肤 + 动作 **4 段节奏**（前摇 → 挤压拉伸爆发 → 30–60ms 命中顿帧 → 收招缓冲）+ **受击三连击** + 随机音高与爆发 `-10 dB` Ducking | 骨骼换肤与受击/天罡合击爆发实机截屏 + 音频总线核验 |
| **④ 策划与数值品质** | `gamedev-balance-check`、`roguelike`、`rpg`、`level-design` | 硬指标（英雄胜率极差 `<= 8%`、Boss TTK 单调递增、90s 极速局与标准局爽点闭环）→ Python 蒙特卡洛 10,000 局仿真抓退化策略 → 严守零 P2W 与反上班红线 | `scripts/simulate_balance_montecarlo.py` + `docs/BALANCE_MONTE_CARLO_REPORT.md` |

---

## 四、必装游戏开发专项 Skills 清单（38 仓全量，来源于 `luyuan-cpp/gamedev-agent-skills-list`）

| 分类 | 仓库 | 核心覆盖 |
|---|---|---|
| **一站式全流程 (5)** | `Donchitos/Claude-Code-Game-Studios`、`gamedev-skills/awesome-gamedev-agent-skills`、`htdt/godogen`、`nexu-io/opengame`、`OpenDCAI/GameFactory-3A` | 49 岗位 Agent + 79 细分 Skill + 3A 角色/场景/绑定/动作/VFX 全链路 QA |
| **游戏 UI 专项 (5)** | `majidmanzarpour/threejs-game-skills`、`guiguiyan930-source/game-ui-design-workflow`、`zimo-xiao-zheng/godot-ui-integration`、`winyunq/UnrealMotionGraphicsMCP`、`nextlevelbuilder/ui-ux-pro-max-skill` | 中文游戏 UI 垂直工作流、设计稿转引擎 UI 与运行时视觉一致性比对 |
| **场景与 3D 资产 (6)** | `arjun988/blender-skills`、`EL4CTEO/blender-skills`、`scenario-labs/skills`、`achimala/dream-loop`、`sixtysevenlf/dsh-blender-plugin`、`viettranx/3dviz-pro-max` | 3D 建模、风格统一贴图、多轮 Critic 场景自检 |
| **角色/动画/特效 (7)** | `patch-gg/pixelfx`、`aldegad/sprite-gen`、`xikhar/pixelcore`、`danielwh2/sprite-stacking`、`GenielabsOpenSource/spine-animation-ai`、`with-pebbly/aseprite-ai-artist`、`majidmanzarpour/blender-game-skills` | Spine/2D 骨骼自动绑定、精灵图集、分层光照与特效 |
| **客户端 & 引擎直连 (9)** | `IvanMurzak/Unity-MCP`、`Besty0728/Unity-Skills`、`Unity-Technologies/skills`、`Unity-Technologies/unity-agent-plugin`、`EpicGames/unreal-engine-skills-for-claude-code-plugin`、`quodsoler/unreal-engine-skills`、`thedivergentai/Game-Dev-Agentic-Skills`、`jame581/GodotPrompter`、`op7418/guizang-game-skill` | Unity 官方 `manage-sprite-atlas` / `optimize-web` / `optimize-text-mesh-pro` / PlayMode 自动化 |
| **服务器与多人联机 (6)** | `FlameskyDexive/Legends-Of-Heroes`、`ShrugYu/game-client-to-server-reverse`、`HermeticOrmus/claude-code-game-development`、`colyseus/skill`、`sickn33/antigravity-awesome-skills`、`alirezarezvani/claude-skills` | 多人权威同步、防刷安全、压测与后端工程模式 |
