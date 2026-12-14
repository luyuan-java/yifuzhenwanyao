# 《一符镇万妖》公网生产部署、渠道提审切换与安全运维手册

## 1. 内测沙箱 → 公网生产一键切换开关

双服通过环境变量无代码改动切换运行模式（模板见 [`deploy/.env.prod.example`](../deploy/.env.prod.example)）：

| 环境变量 | 内测默认 | 公测/提审推荐 | 作用说明 |
|---|---|---|---|
| `DAO_AUTH_MODE` | `sandbox` | `prod` | 切换真实渠道登录验签（微信 `jscode2session` / 抖音 `code2Session` / Steam `ISteamUserAuth`） |
| `DAO_PAY_MODE` | `sandbox` | `prod` | 强制支付回调、退款回调、激励视频回调 HMAC 验签 + ±300s 防重放时间窗 + 一次性激励凭证校验 |
| `YIFU_CN_MINIGAME_LICENSED` | `false` | 版号前 `false` / 获批后 `true` | 国内无版号小游戏物理置 `realMoneyIapEnabled=false`、`giftingEnabled=false` 并服务端硬拒真钱下单 |
| `YIFU_REWARDED_AD_ENABLED` | `false` | 首审 `false` / 过审接广告 `true` | 首审关闭广告位防 Apple 2.1 空按钮与小游戏误审 |
| `YIFU_STORE_DRIVER` | `file` | `file` / `sqlite_wal` / `postgres` / `mysql` | 存储驱动选择，配套 SQL 建表见 `deploy/sql/` |

## 2. 上架前待填外部渠道凭证清单（需在部署环境配置，严禁入库）

1. **核心双服密钥**：`YIFU_BATTLE_SHARED_SECRET`、`YIFU_PAYMENT_WEBHOOK_SECRET`、`YIFU_AD_CALLBACK_SECRET`（均需 32+ 字节随机密钥）；
2. **微信 / 抖音小游戏**：`WECHAT_APP_ID`、`WECHAT_APP_SECRET`、`DOUYIN_APP_ID`、`DOUYIN_APP_SECRET`；
3. **Steam / PC**：`STEAM_WEB_API_KEY`、`STEAM_APP_ID`；
4. **异步慢脑免费大模型（可选，任配其一即激活，未配自动 0 延迟回退本地启发式军师）**：`GROQ_API_KEY`、`CEREBRAS_API_KEY`、`GEMINI_API_KEY`、`OPENROUTER_API_KEY`、`SILICONFLOW_API_KEY`、`ZHIPU_API_KEY`，或设 `YIFU_ENABLE_OLLAMA=true`。

## 3. 公网部署方案（二选一）

- **Docker Compose 一键编排**：
  ```bash
  cp deploy/.env.prod.example deploy/.env.prod
  # 编辑 deploy/.env.prod 填写真实域名与密钥
  docker compose -f deploy/docker-compose.prod.yml up -d --build
  ```
- **Bare-metal systemd + Nginx / Caddy**：
  - 安装 `deploy/systemd/yifu-platform.service` 与 `deploy/systemd/yifu-battle.service`；
  - 反向代理启用 `deploy/nginx/yifu.conf` 或 `deploy/caddy/Caddyfile`（已内置 TLS 1.2/1.3、WSS `/ws/battle` 3600s 保活、外网封禁 `/internal/*`、`application/wasm` + `Content-Encoding: gzip` 静态头与限流区）。

## 4. 自动备份与一键恢复

- **Windows 定时任务**：`pwsh -NoProfile -File deploy/scripts/backup_state.ps1`（SHA256 增量去重 + 保留最近 30 份）；一键恢复：`pwsh -NoProfile -File deploy/scripts/restore_state.ps1 -BackupFile <path>`；
- **Linux Cron**：`0 * * * * /opt/yifuzhenwanyao/deploy/scripts/backup_state.sh /var/lib/yifu/yifu_platform_state.json /var/backups/yifu 30`；恢复：`deploy/scripts/restore_state.sh <backup.json>`。
