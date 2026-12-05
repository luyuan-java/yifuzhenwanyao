# 一符镇万妖 · 跨平台多人联机游戏架构评估与技术设计

## 1. 服务端架构评估结论（平台服跟进上游 + 独立多人战斗服）

经过全面评估，**「平台服原生 Fork `luyuan-cpp/xuanming-server-mmo`（保留 `upstream` + 独立目录隔离） + 新建独立多人实时战斗服」** 是当前最合理、最低风险且最具扩展性的工程方案：

| 维度 | 方案设计 | 核心收益 |
|---|---|---|
| 上游安全与 Bug 同步 | `luyuan-java/yifuzhenwanyao-server` 原生 Fork 自 `luyuan-cpp/xuanming-server-mmo`，配置 `upstream`，所有本项目新增局外平台代码严格放在 **`yifu_platform/`**，**零修改上游任何文件** | 上游修复普通 Bug 或高危安全 Bug 时，运行 `yifu_platform/scripts/sync_upstream.ps1` 即可零冲突合并 |
| 多人实时战斗解耦 | 新建独立 Go 实时权威战斗服 `luyuan-java/yifuzhenwanyao-battle-server`，彻底不依赖上游 MMORPG C++ Scene/Battle 节点 | 1~5 人开黑与单人秒开均可水平扩缩容；单房间 Actor 20Hz 权威模拟无锁竞争；原生输出 WSS/WebSocket 适配 WebGL 与小游戏 |
| 平台 ↔ 战斗轻量契约 | 仅通过 3 个 HMAC-SHA256 签名边界交互：① `POST /internal/v1/sessions/create`（建房与共享主题透传）；② `GET /ws/battle?ticket=...`（入场与断线重连票据验签）；③ `POST /api/v1/battle/settle`（幂等结算回调） | 平台服与战斗服可独立部署、独立发版与独立压测 |
| WebGL / 小游戏 / Unity 兼容 | 平台服与战斗服全局内置 CORS 中间件（`OPTIONS 204` 放行），所有客户端可见 JSON 严格采用扁平结构体 + 强类型数组（禁用动态 `map[string]T`） | Unity `JsonUtility.FromJson<T>()` 在 PC / 移动 / WebGL / 小游戏 / 主机 IL2CPP 下 100% 原生反序列化 |

```mermaid
flowchart LR
    C["Unity 跨平台客户端\n(PC / 移动 / WebGL小游戏 / 主机预留)"]
    P["局外平台服\nyifuzhenwanyao-server/yifu_platform\n(Fork自xuanming-server-mmo, 零改上游)"]
    B["独立多人实时战斗服\nyifuzhenwanyao-battle-server\n(Go Actor 20Hz + RFC6455 WSS)"]
    U["上游仓库\nluyuan-cpp/xuanming-server-mmo"]

    C -- "HTTPS / CORS / 扁平JSON\n登录·商城·战令·建房·重连票据" --> P
    C -- "WSS / WebSocket\n实时移动·技能·奇遇·升级·表情·结算" --> B
    P -- "HMAC-SHA256 建房契约\n/internal/v1/sessions/create" --> B
    B -- "HMAC-SHA256 幂等结算回调\n/api/v1/battle/settle" --> P
    U -. "git fetch upstream && merge\n零冲突跟进上游修复" .-> P
```

## 2. Unity 全主流平台客户端架构（3 大底座 + 1 层 `IPlatformService`）

核心玩法、联机同步与 UI 表现全部面向 `IPlatformService` 编程，零平台 SDK 耦合：

1. **PC / 桌面端底座（`PcDesktopPlatformService`）**：覆盖 Steam（含 Steam Deck）、WeGame、Epic Games Store、TapTap PC、itch.io；键鼠 + 手柄双输入、16:9 / 16:10 安全区、买断制 + 内容 DLC、**彻底禁用广告**。
2. **原生移动端底座（`MobileNativePlatformService`）**：覆盖 TapTap、好游快爆、B 站游戏中心、4399、App Store（国区/海外）、Google Play、华为/小米/OPPO/vivo/应用宝及 HarmonyOS NEXT；触控虚拟摇杆、`SafeAreaFitter` 刘海/折叠屏适配、ASTC 6x6 贴图压缩，第三方广告 SDK 由 `YIFU_ENABLE_MOBILE_AD_SDK` 编译宏默认关闭隔离。
3. **WebGL / WASM 小游戏与网页底座（`WebGlMiniGamePlatformService` + `YifuWebSocketBridge.jslib`）**：覆盖微信(`wx`)、抖音(`tt`)、快手(`ks`)、QQ(`qq`)、B 站(`bl`)、支付宝(`my`)、手机厂商快游戏(`qg`)、Discord Activities、YouTube Playables、Poki、CrazyGames、Telegram Mini Apps；**零裸 TCP Socket**（全链路 WSS/HTTPS）、JS 桥接自动识别宿主 `connectSocket` / `WebSocket`、首包运行图去重 + 远端分包加载。
4. **主机平台预留（`ConsoleReservedPlatformService`）**：预留 Nintendo Switch（含 Switch 2）、PS5、Xbox Series X\|S 的统一手柄映射与 UGUI `EventSystem` 焦点导航（不写死纯鼠标交互）。

## 3. 克制且耐玩的多人玩法扩展原则

严格遵守「有真实联机可玩性才做，绝不硬堆系统」：
- **倒地队友复活圈**：队友倒地后靠近 2.4 米维持 2.5 秒即可拉起，强化开黑互助体验；
- **联机奇遇祭坛**：局内周期生成招财聚宝阵 / 镇妖雷印坛 / 清荷回春泉，多人同站进度加速，共享全队补给与经验；
- **房间词缀（0~2 条）**：招财灯会（收益 +25%）、乘风御剑（移速 +15%）、万妖来朝（首领提前现身且奖励翻倍）；
- **升级选卡重随 + 跳过策略**：每局 2 次免费重随 + 无限跳过回血加经验，降低随机挫败感；
- **第 8 波首领击破二选一 + 随时撤离**：打完第 8 波玄坛石尊可自由选择「圆满收官（3~8 分钟短局）」或「无尽镇妖模式」；局内任意时刻也可「随时撤离结算」带走已得战令经验与招财灵币。

## 4. Git LFS 瘦身与小游戏首包治理

- 从冷归档私库 `luyuan-cpp/yifu-zhen-wanyao-art-backup`（1.97 GB / 12 份归档包）重构出 `luyuan-java/yifuzhenwanyao-art`（private），瘦身后总计 **199.97 MB（-89.38%）**；
- 244 项运行 PNG（含 3 项 OpenAI `gpt-image-2.6-sunburst`/`max` 升级的日光道家春节战场地标，附 `.generation.json` 回执）与 30 名著人物 90 PNG 均保持无损可用；
- 131 张春节整页 UI 设计参考图转为 `WebP q=92`（297.22 MB → 43.42 MB）；
- 客户端 `DaoArtCatalog.json` 针对 6 组同像素重复图启用别名去重（244 ID → 238 唯一运行 PNG，首包再省 **5.91 MB**），且 30 名著人物静态图库独立隔离于 `library/` 走 DLC / CDN 按需加载。
