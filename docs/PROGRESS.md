# 一符镇万妖 · 开发进度与换机接续记录

## 2026-12-05（续）· 5 人开黑上限升级、4 开 WebGL 客户端构建、账号隔离与一键联机托管

### 本次交付与核验
1. **最大组队人数升级为 5 人（全栈统一对齐）**：
   - `yifuzhenwanyao-server/yifu_platform`：`CreateRoom` 上限与默认值升至 5 人，新增 `TestFivePlayerPartyCap` 单测核验 5 人正常入队、第 6 人返回 `400 room is full`（修改上游文件数仍为 0）；
   - `yifuzhenwanyao-battle-server`：战斗房上限与 `GetOrCreateFromTicket` 默认升至 5 人，玩家出生点改为按 `2π / maxPlayers` 五方位均匀环布避免第 5 人与 1 号位重叠，怪物上限与血量平滑适配 1~5 人；
   - `yifuzhenwanyao-client`：开黑建房默认请求 `maxPlayers = 5`，结算弹窗 3~5 人自动切紧凑排版防溢出，WebGL 槽位支持 `slot=5`（`五行道友5号`）；`scripts/run_e2e_fullstack.py` 同步校验 `maxPlayers == 5`。
2. **WebGL 多人联机客户端多开隔离与自动入战**：
   - `yifuzhenwanyao-client/Assets/Plugins/WebGL/YifuWebSocketBridge.jslib`：显式声明 Unity 7000 Emscripten `__deps`（`$UTF8ToString` / `$SendMessage` / `$lengthBytesUTF8` / `$stringToUTF8`），并隔离已关闭旧 Socket 回调防止重连串扰；
   - `yifuzhenwanyao-client/Assets/Scripts/Platform/WebGlMiniGamePlatformService.cs`：支持按 URL 查询参数 `?slot=1..4` 与 `?name=` 独立生成 `deviceId`（`web_slot_1..4`）及道家昵称，避免同机多浏览器窗口共享 `PlayerPrefs` 撞号；
   - `yifuzhenwanyao-client/Assets/Scripts/Game/YifuMultiplayerGameController.cs`：支持 `?api=` / `?ws=` / `?hero=` 参数覆盖；入队后每 1.2s 自动同步房间成员与状态，**房主点击【立即开战】后，2/3/4 号队友自动获取战斗票据并同步进入同一场实时多人战斗**；
   - 新增全屏响应式 WebGL 模板 `Assets/WebGLTemplates/YifuResponsive/index.html` 与菜单/CLI 一键构建入口 `YifuGameSceneBuilder.BuildWebGLClient`（开启 `insecureHttpOption=AlwaysAllowed`、`runInBackground=true`、`WebGLCompressionFormat.Disabled`）。
2. **4 端口 WebGL 独立托管与 2×2 四开联机控制台（全仓库相对路径，换机可复现）**：
   - 新增 `scripts/serve_4_webgl_clients.py`：在 `127.0.0.1:18090` 提供 2×2 四开同屏联机控制台与 `/healthz`，并在 `18091..18094` 四个独立 Origin 端口分别托管 `yifuzhenwanyao-client/Builds/WebGL`；
   - 新增 `scripts/start_4_webgl_clients.ps1`：一键拉起本地双服（`:18081` / `:18082`）与 4 客户端 WebGL 服务（缺构建时可加 `-Rebuild` 自动定位本机 Unity 构建）。
3. **实证验收**：
   - Unity 7000.0.0a22 批处理 `BuildWebGLClient` 零报错构建成功（`IntegrationReports/webgl-build-report.json`，`totalErrors: 0`）；
   - 浏览器加载 `http://127.0.0.1:18090/` 后，平台服日志证实 4 个 WebGL 客户端（`p_webgl_web_slot_1..4`）均以独立身份登录，且完成真实 WebSocket 实时战斗与 HMAC 结算回调；
   - 全栈 `python scripts/run_e2e_fullstack.py` 100% 通过。

---

## 2026-12-05 · Unity 7000 粉屏/精灵合批根因修复、OpenAI 生图日光春节战场地标升级与战斗技能 HUD 闭环

### 根因修复与交付核验
1. **Unity 7000.0.0a22 + URP 17.7 + Direct3D 12 粉屏与多精灵同图合批根因修复**：
   - 新增跨平台 `Yifu/GroundUnlit`、`Yifu/SpriteUnlit` Shader 与 `Assets/Resources/DaoMaterials/YifuSpriteDefault.mat` / `YifuGroundDefault.mat`，并在 `ArtCatalog.SpriteMaterialFor(Texture2D)` + `ArtActor.LateUpdate` 中按纹理缓存共享材质，彻底消除默认 D3D12 下的 `#FF00FF` 粉屏与多 `SpriteRenderer` 共用单材质时 11 角色贴图串图问题；
   - `Main Camera` 显式配置 `CameraClearFlags.SolidColor`，`DaoProjectBuilder` 不再覆盖清掉 `EditorBuildSettings` 中的 `MainGame.unity`。
2. **冒烟测试进入异常与战斗服体验修复**：
   - 修复 `YifuMultiplayerGameController.HandleBattleMessage` 中 Unity `JsonUtility` 对缺失嵌套 DTO 字段自动实例化非空空对象、导致进战即误弹空白 `团队升级 Lv.0` 且每 0.1s 覆盖真升级弹窗的根因缺陷；
   - 升级 `yifuzhenwanyao-battle-server`：快照新增 `activeAbilities`（含名称/图标/等级/实时冷却比）与本命主动大招 `cast_ultimate`（8 向镇妖符法 + 8 秒冷却）、弹体速度方向 `vx/vy`、全队选卡期间暂缓战斗演算防暴毙、战败/撤离结算前先广播终帧快照防止血条残留旧值。
3. **OpenAI API (`gpt-image-2.6-sunburst` / `max`) 重制道家 Q 版春节战斗地图**：
   - 通过本机 DPAPI Slot 1 (`sk-proj-...crkA`) 传入项目确认的道家春节庭院参照原图（`original-base__bg_courtyard_landscape.png` 与道家山门战场参照原图），生成并落地 3 项无缝日光庭院地图素材与 `.generation.json` 回执（总运行图增至 244 项，同步更新 `yifuzhenwanyao-art` LFS 与 `yifuzhenwanyao-client`）：
     - `env_battle_ground_01.png`（无缝明亮日光暖砂岩道家庭院石板地面，含细腻青苔与桃花瓣）
     - `env_battle_arena_center_plaza.png`（透明中心太极八卦招财石阵地标）
     - `env_battle_prop_lantern_pillar.png`（透明日光翡翠瓦红灯笼元宝桃花石灯柱）
4. **完整战斗 HUD 与「道法技能」栏（对齐 `05-battle` / `survival_hud_normal` 规范）**：
   - 左上角色头像、气血条与修为经验条分层排布；顶部居中波次/时长/击破/灵币；右上防文字重叠的 `断线重连` / `撤离结算`；左下实时跟随 WASD/拖动的太极摇杆；右下 4 格自动道法技能槽 + 实时冷却遮罩 + 6 格被动心法徽章 + 空格/点击触发的本命大招槽；升级选卡与结算弹窗完整对齐道家玉牌视觉。
5. **实证验收**：
   - 真实 Unity 7000.0.0a22 默认 Direct3D 12 下运行 `YifuBattleSmokeReview.Run` 连接本地双服，14 项检查全部通过、0 报错、0 粉屏像素，输出 `smoke-lobby.png` / `smoke-battle-live.png` / `smoke-battle-ultimate.png` / `smoke-settlement.png`；
   - `yifuzhenwanyao-battle-server` `go test -v ./...` 与全栈 `python scripts/run_e2e_fullstack.py`（含 43 DTO 与 244 美术资产校验）100% 通过。

---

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
