# 《一符镇万妖》多人联机安全审计报告（gamedev-security-audit）

**Date**: 2026-12-13  
**Scope**: Full Multiplayer (Go Platform Server + Go Battle Server + Unity C# Client + Deploy Configs)  
**Engine**: Unity 7000.0.0a22 (C#) + Go 1.24.5 Authoritative Servers  
**Audited by**: Antigravity (local static + dynamic unit/E2E verification; `platform.multiplayer=true`, `platform.online=true`)

---

## Executive Summary

| Severity | Count | Status |
|---|---|---|
| CRITICAL | 0 | Clear |
| HIGH | 0 | Clear (all pre-existing gaps remediated below) |
| MEDIUM | 0 | Clear |
| LOW | 2 | Accepted / Documented for post-launch scale |

**Release recommendation**: **CLEAR TO SHIP (once production env secrets in `deploy/.env.prod.example` are populated before public deploy)**

---

## Remediated Security Controls Verified in This Audit

1. **Authoritative Multiplayer Combat & Zero Client Trust** (`yifuzhenwanyao-battle-server`):
   - All damage, HP, monster spawns, boss AI, loot, progression, and settlement rewards run exclusively on the 20Hz Go server actor.
   - Non-finite movement input vectors (`NaN`/`Inf`) rejected (`TestInputRejectsNonFiniteVector`).
   - Battle tickets HMAC-SHA256 signed with expiry & hard `combatBonus == 0` guard (`TestTicketRejectsNonZeroCombatBonus`).
   - Settlement callbacks HMAC-SHA256 signed + idempotent `settledMatch` deduplication.
2. **DDoS, Flood, Frame-Size & Replay Protection** (Remediated in this round):
   - Platform HTTP IP/Account token-bucket rate limiter + `X-Request-Nonce` replay rejection (`TestPlatformRateLimitAndNonceReplayProtection`).
   - Battle HTTP/WS IP/Account token-bucket rate limiter + per-IP max concurrent WebSocket connection cap (`YIFU_WS_MAX_CONNS_PER_IP`) + per-connection 60 msg/s flood throttle + `16 KiB` client WS message size hard limit (`TestBattleServerRateLimitAndWSConnectionCap`).
   - Reverse proxy blocks external access to `/internal/*` (`deploy/nginx/yifu.conf`, `deploy/caddy/Caddyfile`).
3. **Payment Fraud, Chargeback & Compliance Gates** (Remediated in this round):
   - `DAO_AUTH_MODE=prod` enforces real channel login (`jscode2session`, `code2Session`, `ISteamUserAuth`).
   - `DAO_PAY_MODE=prod` enforces HMAC-SHA256 webhook signature + `±300s` timestamp window + receipt idempotency + single-use server-verified `AdCompletionToken`.
   - Domestic unlicensed mini-games physically hide & reject real-money IAP/gifting in prod (`YIFU_CN_MINIGAME_LICENSED=false`).
   - **Chargeback Bitmask Revocation (`POST /api/v1/payments/refund`)** computes a 64-bit revocation bitmask over granted items and accurately reclaims refunded self-purchase or gifted items from the recipient while preserving items with independent legitimate ownership (`TestPaymentCallbackAndChargebackBitmaskRevocation`).
   - Custom PVE templates strictly clamped server-side and easy custom maps scale `rewardMult` down (`<= 1.0`) to prevent reward-farming exploits (`TestFeintDashMissVulnerableCritAndCustomPveClamping`).
4. **Secret & Supply-Chain Hygiene**:
   - Zero plaintext API keys in repository (`config/free_llm_providers.json` references env var names only; Image API keys stay in Windows DPAPI outside Git).
   - Zero raw TCP sockets in Unity client (`ClientContractCheck` verified).
   - Zero upstream file edits in `yifuzhenwanyao-server` (`xuanming-server-mmo` clean).

## Accepted Low-Risk Items (LOW)

- **LOW-001 (Single-Node JSON Store Scaling)**: Default `file` backend is atomic & sufficient for beta/early launch; switch `YIFU_STORE_DRIVER` to PostgreSQL/MySQL (`deploy/sql/`) before scaling past 1 platform node.
- **LOW-002 (Doufa Mirror Arena Single-Room Load)**: `doufa` runs both teams in one room actor at `x=±70`; split into cross-room mirror actors when concurrent PvPvE rooms grow large.
