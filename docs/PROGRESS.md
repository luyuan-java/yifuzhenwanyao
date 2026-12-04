# 一符镇万妖 · 开发进度与换机接续记录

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
- 如需补充新春节/玩法 UI 或美术素材，优先通过本机多 Key 轮换脚本 `%LOCALAPPDATA%\DaoGameImageApi\Invoke-ImageApi.ps1`（锁定 `gpt-image-2.6-sunburst` / `max`）生成并随图落盘 `.generation.json` 回执。
