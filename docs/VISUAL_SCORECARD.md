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
