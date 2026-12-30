# 《一符镇万妖》UI 视觉契约与三层明度分离规范（Game UI & Scene Gate）

> 对应品质门禁 ①（`game-ui-workflow` / `game-ui-ux` / `optimize-text-mesh-pro`）与 ②（`dream-loop` / `craft-game-floors` / `shader-programming`）。

## 1. 道家 Q 版新春色板（锁定不偏移）

| 角色 | 十六进制色值 | 用途 |
|---|---|---|
| 宣纸暖底 | `#F4ECD8` / `#EDE2C6` | 面板底板、大厅背景暖日光基调 |
| 朱砂喜红 | `#B92D26` / `#D63F34` | 主行动按钮、新春灯笼、财神结算朱印、危险预警 |
| 翠玉松青 | `#2C7A68` / `#3F9C84` | 次级确认按钮、道家牌坊瓦檐、灵露回春状态 |
| 祥云鎏金 | `#E8B84B` / `#FFF0B3` | 标题描边、破绽易伤高亮、金玉伤害飘字、招财元宝 |
| 墨玉深褐 | `#2D221C` / `#5C4A3D` | 正文与次级说明文字（与宣纸底对比度 ≥ 7:1） |

## 2. 字体、玄冥 1:1 同源母图管线与装配契约（`ui-commercial-1to1-pipeline` Standard V2）

> 详细工程规范见 `docs/UI_COMMERCIAL_1TO1_PIPELINE.md` 与项目内直装 Skill `.agents/skills/ui-commercial-1to1-pipeline/SKILL.md`。彻底根治 R1（脱离母图零散拼框）、R2（代码手猜坐标）、R3（非整数拉伸变形）、R4（字体/透明边缘割裂）与 R5（缺少离线 1:1 差值验收）五大根因。

- **全局字体**：统一采用开源温润楷体 `Assets/Resources/DaoFonts/LXGWWenKaiLite-Medium.ttf`（SIL OFL 1.1，覆盖全部 25,694 字形，零缺字方块），离线 QA 合成与运行时共用同一 `.ttf`，严禁混用内置 `LegacyRuntime.ttf`；
- **9 屏全覆盖同源三件套（`Assets/Resources/DaoUi1to1/{lobby,battle_hud,upgrade,settlement,modal_shell,character,bestiary,shop,pause}/`）**：
  - 每屏由 `scripts/Invoke-ImageApi.ps1`（`gpt-image-2.6-sunburst` / `max`，API Key → 本地已登录 Codex CLI 双层兜底）生成商业母图 `yifuzhenwanyao-art/commercial-1to1/masters/*_master_approved.png`；
  - 由 `scripts/slice_commercial_ui_1to1.py`（5 套防坑算法：严苛漫水+2px 内缩清字、边廓漫水+`solid_inset` 护框切片、Alpha 灰尘清除与实心化、离线 Lanczos3 预缩放、真字体 QA 合成）从同一母图原坐标切出 `shell_empty.png` + `slices/*.png` + `layout.json`（总计 **9 屏、61 张切片、236 个像素矩形框**），并对静态装饰掩码硬断言 `staticLockDiffMax == 0`，同步生成离线 9 屏对比审片页 `yifuzhenwanyao-art/commercial-1to1/preview-review.html`；
- **客户端 `scale = 1.000` 1:1 装配（`YifuUiLayout1to1` + `YifuMultiplayerGameController.Commercial1to1` + `YifuWindowShell`）**：
  - 全屏画布锁定 `1920×1080` 且 `matchWidthOrHeight = 1.0`；全屏大厅与战斗 HUD（`1920×1080`）及居中浮窗（升级/结算/设置/角色详情/灵影图鉴/外观百宝阁/单人暂停休整/16 个二级弹窗 `1680×944`）全部以原生 `scale = 1.000` 渲染，子控件统一按 `layout.json` 左上角绝对像素 `[x, y, w, h]` 原位装配，严禁非等比九宫格拉伸精装母壳；
  - 模态遮罩统一采用 `alpha = 0.85` 压暗，次级按钮/页签/滑块/内嵌行卡统一复用 `modal_shell` 同源精装切片（`btn_primary_vermilion`、`btn_secondary_ivory`、`tab_selected`/`tab_normal`、`slider_track`/`slider_fill`/`slider_thumb`、`inner_card`、`sub_card_9slice`），全面淘汰旧版拉伸平纸框 `original-base__panel_small` 与 `preserved-ui__stat_field`；
  - 通过 `YifuUiFeedback` 注入 PlayMode 按压 `0.96x→1.00x` BackOut 与弹窗 `0.96x→1.00x` CubicOut 淡入；
- **安全区与小游戏胶囊避让**：全屏背景置 `canvas` 底层全出血，交互控件统一收口在 `SafeAreaFitter` + `YifuGetMiniGameTopInsetRatio`（微信/抖音右上角胶囊避让）安全框内；所有模态弹窗启用 `CanvasGroup` 焦点隔离，保障手柄/键盘方向键不穿透底层。

## 4. 一端三风格（`dao_q` / `coc_cartoon` / `native`）× 横竖屏双独立 1:1 UI + Per-UI 显式锚点 + `SpriteAtlas V2` 分主题图集契约（2026-12-29 升级）

1. **三套高反差原创美术风格（`yifuzhenwanyao-art/themes/{dao_q,coc_cartoon,native}/`）**：
   - **`dao_q`（道家 Q 版新春国风）**：朱砂 `#B92D26` + 翠玉 `#2C7A68` + 鎏金 `#E8B84B` + 宣纸 `#F4ECD8`；
   - **`coc_cartoon`（欧美明亮卡通奇幻部落风，100% 原创美术）**：暖橡木 `#8B5224` + 灰白石砖 + 皇家宝石绿 `#1E7A2E` / 绯红旗幡 + 厚涂立体金铆钉按钮；
   - **`native`（山海青绿岩彩琉璃绘卷风）**：孔雀石青绿 `#188C7E` + 青金石深蓝 `#143B7D` + 香槟曜金 `#E8C468` + 云母浮雕琉璃边，三套风格视觉辨识度鲜明且逻辑碰撞盒、脚底根点 Pivot (`[0.5, 0.125]`) 与联机协议 100% 同服互通。
2. **横屏版 (`1920×1080` / 弹窗 `1680×944`) 与竖屏版 (`1080×1920` / 弹窗 `960×1568`) 严格分开独立制作 + Per-UI 显式锚点**：
   - 严禁横竖屏互相硬缩拉伸：横屏锁定 `matchWidthOrHeight = 1f` (`scale = 1.000`) 对应 `layout.landscape.json`，竖屏锁定 `matchWidthOrHeight = 0f` (`scale = 1.000`) 对应 `layout.portrait.json`（30 套独立 UI 包、681 个显式锚点，全部 `staticLockDiffMax == 0`）；
   - 双朝向独立画布 Prefab `Assets/Resources/Prefabs/UI/YifuCanvas_Landscape.prefab` 与 `YifuCanvas_Portrait.prefab` 及 `YifuUiLayout1to1.PlaceWithExplicitAnchor` 按每个控件显式 `anchorMin/anchorMax/pivot/safeArea` 贴边避让，在 `16:9 / 16:10 / 21:9 (2520×1080)` 与 `9:16 / 9:19.5 (1080×2340)` 下均零偏位、零重叠。
3. **Unity `SpriteAtlas V2` 分主题图集 Icon 模式 + 构建标志物理裁剪**：
   - `YifuBuildAndAtlasOptimizer`（`IPreprocessBuildWithReport`）强制 `EditorSettings.spritePackerMode = SpritePackerMode.SpriteAtlasV2` 并回读校验，按主题生成 9 张 V2 图集：`Atlas_{UI_Common,Icons,Combat}_{dao_q,coc_cartoon,native}.spriteatlasv2`（`Padding = 4px >= 4`、`Allow Rotation = Off`、`Tight Packing = Off`、`Generate Mip Maps = Off`、`sRGB = On`、`ASTC_6x6`），大底壳 `shell_empty.png` 独立分层不挤爆 2048 贴图，运行时统一经 `YifuThemeManager` -> `SpriteAtlas.GetSprite(key)` 解析；
   - `scripts/build_client_themes.ps1 -GameTheme dao_q|coc_cartoon|native|all -Orientation landscape|portrait|both` 在单风格/单朝向出包时物理隔离非目标风格资源与 `.spriteatlasv2`，并自动注入 `GAME_THEME_*` / `GAME_ORIENTATION_*` 编译宏。

## 3. 场景三层明度/饱和度分离规范（实装于 Shader）

1. **Layer 1 · 地表与远景（`Yifu/GroundUnlit`）**：`_Saturation = 0.82`、`_Brightness = 0.94`，暖砂岩庭院石板保持低干扰柔和明度，`sortingOrder = -12000`；
2. **Layer 2 · 角色、首领与道伴（`Yifu/SpriteUnlit`）**：高饱和主色 + 脚底接触柔影（`-9500`）+ 4 邻域边缘光（常态 `_RimStrength = 0.14`，首领 `1.2s` 假动作破绽易伤窗 `_RimStrength = 0.48~0.73` 暖金脉动）+ `0.08s` 纯白受击闪白（`_FlashAmount` via `MaterialPropertyBlock`，零合批破坏）；
3. **Layer 3 · 弹幕、红圈预警与飘血跳字**：高对比明色 + `sortingOrder = +4000..+5001`，配合 `trauma^2` 震屏与 35–42ms 重叠安全顿帧、`-10 dB` 背景五声音阶风铃平滑 Ducking。
