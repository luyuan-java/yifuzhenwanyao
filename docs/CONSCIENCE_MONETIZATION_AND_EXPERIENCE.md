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
   - 单局 3~12 分钟短平快，支持单人秒开与 1~5 人好友随时开黑；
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

- **0 数值纯外观直购 + Steam 式「套装按缺口折算补齐包」**：道家 Q 版/春节招财限定角色皮肤、金元宝/桃花御剑/瑞雷金龙满屏特效、八卦金光脚底阵纹、金玉贺岁伤害飘字、财神御赐结算朱印、五岳灵玉名片底纹、入场战旗、结算 MVP 抱拳动作、头像框、联机快捷表情包与 3 只随行道伴灵宠（免费青云小灵狐自带）；所有合集包（新春合家欢 7 折、满屏特效三合一 75 折、灵宠三瑞 75 折、五福临门 65 折、初灯典藏 DLC 75 折、十殿奇境 DLC 8 折）均按玩家未拥有的缺口实时单调折算补齐价，绝不对已拥有项重复收费，并带报价防呆校验。
- **「永不绝版多卷游历手记书架」（`neverExpires == true, expiresAtUnix == 0`）**：参照《五行奇谈》书架制，上线 **4 卷**接力手记（第 1 卷·新春招财 / 第 2 卷·五岳仙锋 / 第 3 卷·群英赏灯 / 第 4 卷·十殿瑞兽，均 ¥18 永不过期、先玩后买），支持 `POST /api/v1/pass/select` 零消耗自由切换在研卷；单局结算经验仅注入当前 1 卷（杜绝同时刷穿多卷），满级后自动顺延至下一未满卷。
- **「0 打卡轻享/季享卡」与「按需 1 小时试穿 / IAA 续试穿」**：
  - `light_card_monthly`（¥12/30 天）与 `light_card_quarterly`（¥30/90 天，省 ¥6，严守 180 天叠加上限）：0 每日签到，激活即享每周 3 次任意外观 1 小时实战试穿、结算纯外观灵币 +20%、额外 +1 套开黑快捷预设槽；
  - `POST /api/v1/shop/trial` 每件未拥有外观享终身 1 次 1 小时免费试穿（0 数值、到期自动还原）；小游戏/网页端在激励位就绪或持有永久免广卡时，可通过 `POST /api/v1/ads/rewarded/claim`（`slotId="shop_trial_extend"`，周限 7 次防刷；`lobby_voluntary_bag` 周限 14 次，均 UTC+8 周一 05:00 重置）按需观影/免广续享 1 小时试穿，绝不写入 `ownedItemIds`，PC/主机端硬禁。
- **「0 战斗数值轻便利」**：
  - 快捷开房方案预设（`POST /api/v1/presets/save` & `/delete`）：免费 2 套（轻享/季享卡激活期 +1 套），`preset_slot_expand`（240 币 / ¥6）永久扩至 5 套；
  - 精彩战绩永久收藏阁（`POST /api/v1/highlights/pin` & `/unpin`）：自动留存最近 6 场真实结算记录，免费永久收藏 5 席，`highlight_vault_expand`（240 币 / ¥6）永久扩至 20 席。
- **多人联机社交视觉裂变 + 「开黑同乐礼炮/仙茶席」可复购情绪引擎**：
  - 开黑房内只要任一队友拥有或试穿招财灯会/聚宝仙茶庭院主题或名著群英/十殿奇境 DLC（`dlc_classic_heroes_gallery` / `dlc_ten_realms_expedition`），全队 5 人立即共享（`sharedThemeCombatBonus == 0`）；
  - 支持好友外观/游历手记直购赠礼（`POST /api/v1/shop/gift`，自动拦截受赠方已拥有项防浪费）；
  - 房间可复购小额气氛耗材「招财红绸礼炮（¥3/90 币，全队各沾喜气 +35 币）」与「聚宝仙茶同乐席（¥6/180 币，全队各 +70 币）」（`POST /api/v1/rooms/celebrate` & `/claim`），单房同时上限 3 场防刷屏，每账号每周沾喜气上限 300 灵币（UTC+8 周一 05:00 重置，无日清打卡焦虑）。
- **高转化破冰与结算试穿回收三板斧（2026-12-29 升级）**：
  - **¥1 迎新破冰福印（`seal_starter_1cny`，60 币 / ¥1）** + **仙缘初启 8.5 折缺口自动抵扣礼盒（`bundle_starter_impulse_85`，8500 bps）**：自动扣减玩家已拥有的任意单品并附带 `expectedPriceCentsCny` 报价防并发错买校验，全量校验 `combatBonus == 0`、`isGacha == false`；
  - **1 局免费试穿结算自动回收闭环（`oneMatchOnly = true` -> `matchesLeft = 1`）**：玩家在百宝阁一键开启 1 局免费试穿/试带灵宠直接带入实时 WebSocket 战场，对局结算回调 `HandleSettlementCallback` 自动回收试穿单品（绝不误授永久权）并记录 `lastRecycledTrialItemId`，结算弹窗非阻断推送「享 8.5 折迎新礼盒收藏」转化入口；
  - **真实渠道开关与黑卡退款 64 位位图精准回收硬闸**：统一支持 `GAME_AUTH_MODE=sandbox|prod`（兼容 `DAO_AUTH_MODE`）与 `GAME_PAY_MODE=sandbox|prod`（兼容 `DAO_PAY_MODE`），覆盖微信/抖音/Steam/Apple App Store/Google Play 鉴权验单，国内无版号小游戏在 `prod` 下物理隐藏并拦截真钱内购与赠礼，退款按 64 位来源位图精准回收对应单品与穿戴态。
