# 一符镇万妖 · 游戏体验四条红线与良心商业化体系

> 本规范同时写死在 **平台服 `yifu_platform/internal/monetization`**、**独立战斗服 `ticket/sim`**、**Unity 客户端 `YifuMonetizationGuard`** 以及自动化单测/E2E 门禁中，任何破坏红线的配置或改动将在编译与测试阶段直接阻断。

## 1. 玩家体验四条硬红线（代码级强制校验）

1. **不像上班（绝不逼打卡）**：
   - `AntiWorkPolicy.staminaCap == 0`（无体力上限、无定点领体力）；
   - `dailyMandatoryQuests == 0`（无强制每日一条龙）；
   - `loginStreakPenalty == false`（无每日签到与断签血亏惩罚）；
   - `fixedHourForcedEvents == false`（无固定钟点强制同时在线）；
   - `combatPowerLeaderboard == false`（无滚服与战力排行榜逼氪）。
2. **不氪（零 Pay-to-Win）**：
   - 商城目录与战令全量商品强制校验 `combatBonus == 0`（`attackBonus == 0 && hpBonus == 0 && speedBonus == 0`）；
   - 严禁概率抽卡赌数值（`isGacha == false`），全部明码标价直购；
   - 免费玩家或买断玩家靠正常游玩即可解锁与体验全部核心玩法和流派毕业。
3. **不肝（随时玩、随时停）**：
   - 单局 3~12 分钟短平快，支持单人秒开与 1~4 人好友随时开黑；
   - 支持局内随时优雅撤离结算（`extract_now`），按真实击杀与波次稳定发放永不过期战令经验与招财灵币，长时间不上线回来也不掉队。
4. **无痛成长**：
   - 游历通行证与外观货币随正常对局自然累积，不设卡死数值门槛。

## 2. 按端分层的良心变现体系

| 平台层 | 覆盖渠道 | 变现结构 | 广告与审核红线 |
|---|---|---|---|
| **PC / 主机端** | Steam / Steam Deck / WeGame / Epic / TapTap PC / itch.io / Switch(2) / PS5 / Xbox | 低价买断制本体 + 高性价比内容 DLC（新秘境/名著图鉴/主题扩展）+ 可选 0 数值外观 | **全链路 0 广告**（`rewardedAdSlotEnabled = false`, `interstitialAdsAllowed = false`） |
| **小游戏 / 网页端** | 微信 / 抖音 / 快手 / QQ / B 站 / 支付宝 / 厂商快游戏 / Discord / YouTube Playables / Poki / CrazyGames / Telegram | **严禁强制插屏与误触广告**；仅提供纯自愿点击激励视频（锦上添花外观币） + 一次性低价 **「永久免广告特权卡」**（买断后直接跳过播放领奖） | 首审默认服务端关闭广告位（`YIFU_REWARDED_AD_ENABLED=false`），未就绪时客户端整块隐藏入口（杜绝 Apple 2.1 空按钮）；国内未获版号前不开小游戏内购 |
| **原生移动端** | TapTap / 好游快爆 / B 站 / 4399 / App Store / Google Play / 华米OV应用宝 / HarmonyOS NEXT | 明码 0 数值纯外观直购 + 永不过期战令 + 可选永久免广告卡 / 内容 DLC | 严禁个人收款码/外链捐赠/切支付；App 第三方广告 SDK 由 `YIFU_ENABLE_MOBILE_AD_SDK` 编译宏默认关闭隔离；严禁诱导点击/支持作者文案 |

## 3. 全平台长期营收核心设计

- **0 数值纯外观直购 + 组合包折扣**：道家 Q 版/春节招财限定角色皮肤、金元宝符阵特效皮肤、入场战旗、结算 MVP 抱拳动作、头像框、聊天气泡、联机快捷表情包，以及新春合家欢 7 折合集包。
- **「永不过期」轻量游历通行证（`neverExpires == true, expiresAtUnix == 0`）**：买断后永久有效、绝不赛季清零，正常打几局自然领满全部免费与典藏外观。
- **多人联机社交视觉裂变**：开黑房内只要有任意一名队友拥有春节招财庭院主题皮肤（如 `theme_spring_golden_courtyard`），全队立即共享该房间节日灯笼与庭院视觉氛围（`sharedThemeCombatBonus == 0`），并支持好友外观直购赠礼（`POST /api/v1/shop/gift`）。
