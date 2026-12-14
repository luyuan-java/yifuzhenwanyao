# 一符镇万妖（YiFu Zhen WanYao）· 跨平台多人联机游戏主控仓库

> 本仓库为《一符镇万妖》多子模块统一总控仓（账号：`luyuan-java`），汇总 Git LFS 瘦身美术、Unity 全主流平台客户端、跟踪上游 `xuanming-server-mmo` 的局外平台服与独立 Go 多人实时战斗服。全仓仅使用相对路径，换电脑一键拉取即可无缝继续开发与联调。

## 1. Submodule 仓库总览

| 子模块目录 | GitHub 仓库 | 可见性 | 职责定位 |
|---|---|---|---|
| `yifuzhenwanyao-art` | `https://github.com/luyuan-java/yifuzhenwanyao-art` | **Private** | Git LFS 瘦身正式美术仓（244 运行图、131 春节 UI WebP 参考、30 名著人物 90 图、2 套字体 + OFL；较 1.97 GB 冷归档缩减 **89.38%**） |
| `yifuzhenwanyao-client` | `https://github.com/luyuan-java/yifuzhenwanyao-client` | Public | Unity 全主流平台客户端（3 大运行时底座 + `IPlatformService` + 主机预留 + WSS `jslib` 桥接 + 244 运行图/11 身份 44 帧 + `MainGame.unity` + `EventSystem` + WebGL 一键构建） |
| `yifuzhenwanyao-server` | `https://github.com/luyuan-java/yifuzhenwanyao-server` | Public（Fork） | 局外平台服（原生 Fork 自 `luyuan-cpp/xuanming-server-mmo` 保留 `upstream`，**0 修改上游文件**；本项目独立目录 `yifu_platform/`） |
| `yifuzhenwanyao-battle-server` | `https://github.com/luyuan-java/yifuzhenwanyao-battle-server` | Public | 独立 Go 多人实时权威战斗服（1~5 人开黑 + 单人秒开、20Hz Actor 模拟、RFC 6455 WSS、断线重连、主动大招、奇遇/词缀/重随跳过/无尽模式） |

## 2. 核心设计文档与品质门禁报告

- [架构评估与全栈技术设计](docs/ARCHITECTURE.md)
- [玩家体验四条红线与良心商业化体系](docs/CONSCIENCE_MONETIZATION_AND_EXPERIENCE.md)
- [10,000 局蒙特卡洛数值平衡仿真报告](docs/BALANCE_MONTE_CARLO_REPORT.md)
- [UI 视觉契约与三层明度分离规范](docs/UI_VISUAL_CONTRACT.md)
- [公网生产部署、渠道提审切换与安全运维手册](docs/PRODUCTION_DEPLOYMENT_AND_CHANNEL_GUIDE.md)
- [多人联机安全审计报告](docs/SECURITY_AUDIT_REPORT.md)
- [5 维度 GameDev Skills 深度审计](docs/FIVE_DIMENSION_OPTIMIZATION_AUDIT.md)
- [项目进度与换电脑无缝接续记录](docs/PROGRESS.md)

## 3. 新电脑无缝接续（Clone → 一键联调 → 全栈 E2E）

前置依赖：`Git`、`Git LFS`、`Go 1.24+`、`Python 3.11+`、`.NET SDK 10+`、`Unity 6000+/7000+`（以及本机已登录具备私有美术仓访问权限的 GitHub 账号）。

```powershell
# 1. 拉取主控仓及全部 4 个子模块（含 Git LFS 实图）
git lfs install
git clone --recurse-submodules https://github.com/luyuan-java/yifuzhenwanyao.git
cd yifuzhenwanyao

# 2. 一键运行全栈真进程 E2E 联调验证（平台服 + 战斗服 + WSS 多人 + 商业化红线 + 客户端契约）
python scripts/run_e2e_fullstack.py

# 3. 本地一键启动双服供 Unity 编辑器实机联调（平台服 :18081 / 战斗服 :18082）
pwsh scripts/start_local_stack.ps1

# 4. 一键拉起双服 + 4 个独立 WebGL 客户端与 2x2 联机控制台（首次缺构建可加 -Rebuild）
pwsh scripts/start_4_webgl_clients.ps1 -OpenQuadPortal

# 5. 如需跟进上游 xuanming-server-mmo 的最新修复（零冲突校验）
pwsh yifuzhenwanyao-server/yifu_platform/scripts/sync_upstream.ps1

# 6. 运行 10,000 局数值平衡蒙特卡洛仿真 & WebGL 小游戏首包体积审计
python scripts/simulate_balance_montecarlo.py --runs 10000 --write-report docs/BALANCE_MONTE_CARLO_REPORT.md
python scripts/audit_webgl_budget.py

# 7. 公网生产一键编排与状态自动备份/恢复（先复制 deploy/.env.prod.example -> deploy/.env.prod）
docker compose -f deploy/docker-compose.prod.yml up -d --build
pwsh deploy/scripts/backup_state.ps1
```

## 4. 新美术/UI 补图与换机协作规范

- 新增或补齐 UI/美术图时，优先调用本机加密多 Key 轮换脚本 `%LOCALAPPDATA%\DaoGameImageApi\Invoke-ImageApi.ps1`（严格锁定 `gpt-image-2.6-sunburst` + `quality: "max"`，附真实道家 Q 版参照图，自然融入春节招财元素；严禁将明文 Key 写入仓库）；每次生图必须汇报 Key 槽位/掩码、模型画质、参考图与 `.generation.json` 回执路径。
- 当全部 API Key 耗尽或失效（返回 `fallback: "CODEX"`）时，转由 Codex 仅负责作图和切图（回复中直接附完整可复制的纯功能清单，不写画风词和引擎/脚本/协议术语）。
