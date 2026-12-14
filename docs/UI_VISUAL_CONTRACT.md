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

## 2. 三级字号与圆角/描边契约

- **一级标题（弹窗/模式主标题）**：`24–28px Bold`，配 `1.5px` 深墨描边或暖金阴影；
- **二级按钮与卡片标题**：`16–20px Bold`，启用 `resizeTextForBestFit` 防止多语言/竖屏裁切；
- **三级数据标签与辅助说明**：`12–15px Regular`，严禁小于 `11px`；
- **安全区与小游戏胶囊避让**：全屏背景置 `canvas` 底层全出血，交互控件统一收口在 `SafeAreaFitter` + `YifuGetMiniGameTopInsetRatio`（微信/抖音右上角胶囊避让）安全框内；所有模态弹窗启用 `CanvasGroup` 焦点隔离，保障手柄/键盘方向键不穿透底层。

## 3. 场景三层明度/饱和度分离规范（实装于 Shader）

1. **Layer 1 · 地表与远景（`Yifu/GroundUnlit`）**：`_Saturation = 0.82`、`_Brightness = 0.94`，暖砂岩庭院石板保持低干扰柔和明度，`sortingOrder = -12000`；
2. **Layer 2 · 角色、首领与道伴（`Yifu/SpriteUnlit`）**：高饱和主色 + 脚底接触柔影（`-9500`）+ 4 邻域边缘光（常态 `_RimStrength = 0.14`，首领 `1.2s` 假动作破绽易伤窗 `_RimStrength = 0.48~0.73` 暖金脉动）+ `0.08s` 纯白受击闪白（`_FlashAmount` via `MaterialPropertyBlock`，零合批破坏）；
3. **Layer 3 · 弹幕、红圈预警与飘血跳字**：高对比明色 + `sortingOrder = +4000..+5001`，配合 `trauma^2` 震屏与 35–42ms 重叠安全顿帧、`-10 dB` 背景五声音阶风铃平滑 Ducking。
