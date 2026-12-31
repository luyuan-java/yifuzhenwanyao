#!/usr/bin/env python3
"""
《一符镇万妖》全栈真进程 E2E 联调验证脚本（仅使用仓库相对路径，换电脑可直接跑通）。

验证链路：
1. 编译并拉起真实进程：yifuzhenwanyao-battle-server + yifuzhenwanyao-server/yifu_platform；
2. 验证双服 WebGL / 小游戏 CORS OPTIONS 预检放行；
3. 验证 Steam PC 端（买断/无广告/反上班红线）与微信小游戏端（禁插屏/首审广告关闭/永久免广告卡直领）分层商业化；
4. 验证 0 数值商城购入春节共享庭院主题、好友外观赠礼与永不过期游历通行证；
5. 验证 2 人开黑建房（含房间词缀）、房码入房、全队共享主题皮肤（0 数值）与平台服签名拉起战斗服；
6. 两条真实 RFC 6455 WebSocket 接入独立战斗服，验证欢迎包、断线重连票据、实时移动、联机表情与 10Hz 快照；
7. 触发「随时停」优雅撤离结算，验证战斗服 HMAC 签名回调平台服，推进永不过期战令经验与招财灵币并成功领奖；
8. 运行 Unity 客户端 C# 契约/0数值/242运行图/jslib 校验，并核验平台服修改上游文件数为 0。
"""

from __future__ import annotations

import base64
import hashlib
import json
import os
import socket
import struct
import subprocess
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path


ROOT = Path(__file__).resolve().parent.parent
PLATFORM_DIR = ROOT / "yifuzhenwanyao-server" / "yifu_platform"
BATTLE_DIR = ROOT / "yifuzhenwanyao-battle-server"
CLIENT_DIR = ROOT / "yifuzhenwanyao-client"

PLATFORM_PORT = 18181
BATTLE_PORT = 18182
PLATFORM_URL = f"http://127.0.0.1:{PLATFORM_PORT}"
BATTLE_URL = f"http://127.0.0.1:{BATTLE_PORT}"
SHARED_SECRET = "yifu-e2e-verification-secret"


def http_req(method: str, url: str, body: dict | None = None, headers: dict | None = None):
    data = json.dumps(body).encode("utf-8") if body is not None else None
    req = urllib.request.Request(url, data=data, method=method)
    if data is not None:
        req.add_header("Content-Type", "application/json")
    for k, v in (headers or {}).items():
        req.add_header(k, v)
    try:
        with urllib.request.urlopen(req, timeout=5) as resp:
            raw = resp.read().decode("utf-8")
            return resp.status, dict(resp.headers), json.loads(raw) if raw else {}
    except urllib.error.HTTPError as e:
        raw = e.read().decode("utf-8")
        return e.code, dict(e.headers), json.loads(raw) if raw else {}


def wait_health(url: str, name: str, timeout_s: float = 15.0):
    deadline = time.time() + timeout_s
    while time.time() < deadline:
        try:
            st, _, payload = http_req("GET", url)
            if st == 200 and payload.get("ok"):
                return
        except Exception:
            pass
        time.sleep(0.25)
    raise RuntimeError(f"Timed out waiting for {name} health at {url}")


class RawWSClient:
    """标准库 RFC 6455 WebSocket 测试客户端（无第三方依赖）。"""

    def __init__(self, ws_url: str):
        parsed = urllib.parse.urlparse(ws_url)
        host = parsed.hostname or "127.0.0.1"
        port = parsed.port or 80
        path = parsed.path + (f"?{parsed.query}" if parsed.query else "")
        self.sock = socket.create_connection((host, port), timeout=5)
        ws_key = base64.b64encode(os.urandom(16)).decode("ascii")
        handshake = (
            f"GET {path} HTTP/1.1\r\n"
            f"Host: {host}:{port}\r\n"
            "Upgrade: websocket\r\n"
            "Connection: Upgrade\r\n"
            f"Sec-WebSocket-Key: {ws_key}\r\n"
            "Sec-WebSocket-Version: 13\r\n\r\n"
        )
        self.sock.sendall(handshake.encode("ascii"))
        buf = b""
        while b"\r\n\r\n" not in buf:
            chunk = self.sock.recv(4096)
            if not chunk:
                raise RuntimeError("WebSocket handshake closed prematurely")
            buf += chunk
        header_part, self.extra = buf.split(b"\r\n\r\n", 1)
        if b"101" not in header_part.splitlines()[0]:
            raise RuntimeError(f"WebSocket handshake rejected: {header_part!r}")

    def _recv_exact(self, n: int) -> bytes:
        out = bytearray()
        if self.extra:
            take = min(n, len(self.extra))
            out.extend(self.extra[:take])
            self.extra = self.extra[take:]
        while len(out) < n:
            chunk = self.sock.recv(n - len(out))
            if not chunk:
                raise EOFError("WebSocket EOF")
            out.extend(chunk)
        return bytes(out)

    def send_json(self, obj: dict):
        payload = json.dumps(obj).encode("utf-8")
        mask = os.urandom(4)
        hdr = bytearray([0x81])
        length = len(payload)
        if length < 126:
            hdr.append(0x80 | length)
        elif length <= 0xFFFF:
            hdr.append(0x80 | 126)
            hdr.extend(struct.pack("!H", length))
        else:
            hdr.append(0x80 | 127)
            hdr.extend(struct.pack("!Q", length))
        hdr.extend(mask)
        masked = bytes(b ^ mask[i % 4] for i, b in enumerate(payload))
        self.sock.sendall(bytes(hdr) + masked)

    def recv_json(self) -> dict:
        h = self._recv_exact(2)
        length = h[1] & 0x7F
        if length == 126:
            length = struct.unpack("!H", self._recv_exact(2))[0]
        elif length == 127:
            length = struct.unpack("!Q", self._recv_exact(8))[0]
        data = self._recv_exact(length)
        return json.loads(data.decode("utf-8"))

    def close(self):
        try:
            self.sock.close()
        except Exception:
            pass


def main() -> int:
    print("=== [0/6] Exporting config-driven on-demand .yifupack theme bundles ===")
    subprocess.run([sys.executable, str(ROOT / "scripts" / "export_theme_packs.py")], cwd=ROOT, check=True)

    print("=== [1/6] Building Go platform & battle servers ===")
    battle_bin = BATTLE_DIR / "bin" / ("battle-e2e.exe" if os.name == "nt" else "battle-e2e")
    platform_bin = PLATFORM_DIR / "bin" / ("platform-e2e.exe" if os.name == "nt" else "platform-e2e")
    battle_bin.parent.mkdir(parents=True, exist_ok=True)
    platform_bin.parent.mkdir(parents=True, exist_ok=True)

    subprocess.run(["go", "build", "-o", str(battle_bin), "./cmd/battle-server"], cwd=BATTLE_DIR, check=True)
    subprocess.run(["go", "build", "-o", str(platform_bin), "./cmd/platform-server"], cwd=PLATFORM_DIR, check=True)

    e2e_data_file = ROOT / ".local-data" / f"e2e_platform_{int(time.time() * 1000)}.json"
    env = os.environ.copy()
    env.update({
        "YIFU_BATTLE_SHARED_SECRET": SHARED_SECRET,
        "YIFU_BATTLE_ADDR": f"127.0.0.1:{BATTLE_PORT}",
        "YIFU_PLATFORM_ADDR": f"127.0.0.1:{PLATFORM_PORT}",
        "YIFU_BATTLE_HTTP_URL": BATTLE_URL,
        "YIFU_BATTLE_WS_URL": f"ws://127.0.0.1:{BATTLE_PORT}",
        "YIFU_PLATFORM_PUBLIC_URL": PLATFORM_URL,
        "YIFU_DATA_FILE": str(e2e_data_file),
        "YIFU_REWARDED_AD_ENABLED": "false",
    })

    def spawn_go_service(bin_path: Path, pkg: str, cwd: Path):
        try:
            return subprocess.Popen([str(bin_path)], cwd=cwd, env=env)
        except OSError as exc:
            if getattr(exc, "winerror", None) == 4551:
                return subprocess.Popen(["go", "run", pkg], cwd=cwd, env=env)
            raise

    battle_proc = spawn_go_service(battle_bin, "./cmd/battle-server", BATTLE_DIR)
    platform_proc = spawn_go_service(platform_bin, "./cmd/platform-server", PLATFORM_DIR)
    try:
        wait_health(f"{BATTLE_URL}/healthz", "battle-server")
        wait_health(f"{PLATFORM_URL}/healthz", "platform-server")
        print("  [PASS] Both live Go servers started and passed /healthz.")

        print("=== [2/6] Verifying WebGL/MiniGame CORS preflight on both servers ===")
        for label, url in [("platform", f"{PLATFORM_URL}/api/v1/auth/login"), ("battle", f"{BATTLE_URL}/healthz")]:
            st, hdrs, _ = http_req("OPTIONS", url)
            assert st == 204, f"{label} CORS expected 204, got {st}"
            assert hdrs.get("Access-Control-Allow-Origin") == "*", f"{label} missing CORS allow-origin"
        print("  [PASS] CORS preflight 204 verified on platform + battle servers.")

        print("=== [3/6] Verifying cross-platform login, anti-work & tiered monetization ===")
        st, _, steam = http_req("POST", f"{PLATFORM_URL}/api/v1/auth/login", {
            "platformId": "steam", "deviceId": "e2e_steam_01", "nickname": "青云房主"
        })
        assert st == 200 and steam["ok"]
        assert steam["antiWorkPolicy"]["staminaCap"] == 0
        assert steam["antiWorkPolicy"]["dailyMandatoryQuests"] == 0
        assert steam["antiWorkPolicy"]["zeroPayToWinEnforced"] is True
        assert steam["monetizationPolicy"]["buyToPlayBase"] is True
        assert steam["monetizationPolicy"]["interstitialAdsAllowed"] is False
        assert steam["monetizationPolicy"]["rewardedAdSlotEnabled"] is False

        st, _, wx = http_req("POST", f"{PLATFORM_URL}/api/v1/auth/login", {
            "platformId": "wechat_minigame", "deviceId": "e2e_wx_02", "nickname": "清荷队友"
        })
        assert st == 200 and wx["ok"]
        assert wx["monetizationPolicy"]["tier"] == "minigame_web"
        assert wx["monetizationPolicy"]["permanentAdFreeCardAvailable"] is True
        assert wx["monetizationPolicy"]["interstitialAdsAllowed"] is False

        p1 = steam["profile"]["playerId"]
        p2 = wx["profile"]["playerId"]

        # 微信玩家买断永久免广告特权卡 -> 直接免播领奖（0 数值）
        st, _, ad_buy = http_req("POST", f"{PLATFORM_URL}/api/v1/shop/purchase", {
            "playerId": p2, "itemId": "perm_ad_free_card", "payWithCoins": False
        })
        assert st == 200 and ad_buy["combatBonusGranted"] == 0 and ad_buy["profile"]["hasPermanentAdFree"] is True
        st, _, ad_claim = http_req("POST", f"{PLATFORM_URL}/api/v1/ads/rewarded/claim", {
            "playerId": p2, "platformId": "wechat_minigame", "slotId": "lobby_bag", "userInitiated": True
        })
        assert st == 200 and ad_claim["skippedViaAdFree"] is True and ad_claim["combatBonusGranted"] == 0

        # Steam 房主购买春节庭院共享主题 + 永不过期战令，并赠送表情包给微信队友
        for item_id in ("theme_spring_golden_courtyard", "travel_pass_spring_v1"):
            st, _, b = http_req("POST", f"{PLATFORM_URL}/api/v1/shop/purchase", {
                "playerId": p1, "itemId": item_id, "payWithCoins": False
            })
            assert st == 200 and b["combatBonusGranted"] == 0
        st, _, gift = http_req("POST", f"{PLATFORM_URL}/api/v1/shop/gift", {
            "fromPlayerId": p1, "toPlayerId": p2, "itemId": "emote_pack_spring_coop", "payWithCoins": False
        })
        assert st == 200 and gift["combatBonus"] == 0 and "emote_pack_spring_coop" in gift["giftedItemIds"]
        st, _, vpay = http_req("POST", f"{PLATFORM_URL}/api/v1/payments/verify", {
            "playerId": p1, "platformId": "steam", "itemId": "dlc_classic_heroes_gallery",
            "receiptId": "e2e_steam_dlc_001", "amountCentsCny": 1800
        })
        assert st == 200 and vpay["ok"] and not vpay["duplicate"] and vpay["combatBonusGranted"] == 0
        st, _, vpay_dup = http_req("POST", f"{PLATFORM_URL}/api/v1/payments/verify", {
            "playerId": p1, "platformId": "steam", "itemId": "dlc_classic_heroes_gallery",
            "receiptId": "e2e_steam_dlc_001", "amountCentsCny": 1800
        })
        assert st == 200 and vpay_dup["ok"] and vpay_dup["duplicate"]
        st, _, summary = http_req("GET", f"{PLATFORM_URL}/api/v1/analytics/summary")
        assert st == 200 and summary["ok"] and summary["totalOrders"] >= 3 and summary["totalRevenueCentsCny"] >= 1800
        print("  [PASS] Tiered monetization, ad-free bypass, 0-P2W shop, idempotent payment verify, analytics funnel & friend gifting verified.")

        print("=== [4/6] Verifying 2-player co-op room, shared team theme & live WSS battle ===")
        st, _, rm = http_req("POST", f"{PLATFORM_URL}/api/v1/rooms/create", {
            "playerId": p1, "mode": "coop", "maxPlayers": 5, "heroId": "hero_daotong",
            "affixes": ["affix_festive_bounty", "affix_swift_wind"]
        })
        assert st == 200 and rm["ok"] and rm["room"]["maxPlayers"] == 5
        room_id = rm["room"]["roomId"]
        room_code = rm["room"]["roomCode"]

        st, _, joined = http_req("POST", f"{PLATFORM_URL}/api/v1/rooms/join", {
            "playerId": p2, "roomCode": room_code, "heroId": "hero_lingyi"
        })
        assert st == 200 and joined["ok"]
        assert joined["room"]["sharedRoomThemeId"] == "theme_spring_golden_courtyard"
        assert joined["room"]["sharedByPlayerId"] == p1
        assert joined["room"]["sharedThemeCombatBonus"] == 0

        st, _, started = http_req("POST", f"{PLATFORM_URL}/api/v1/rooms/start", {
            "playerId": p1, "roomId": room_id
        })
        assert st == 200 and started["ok"] and len(started["playerGrants"]) == 2
        grants = {g["playerId"]: g for g in started["playerGrants"]}

        ws1 = RawWSClient(grants[p1]["battleWsUrl"])
        ws2 = RawWSClient(grants[p2]["battleWsUrl"])
        try:
            w1 = ws1.recv_json()
            w2 = ws2.recv_json()
            assert w1["type"] == "welcome" and w1["reconnectToken"]
            assert w2["type"] == "welcome" and len(w2["snapshot"]["players"]) == 2
            assert w2["snapshot"]["roomThemeId"] == "theme_spring_golden_courtyard"
            assert w2["snapshot"]["teamThemeCombatBonus"] == 0

            # 实时移动 + 联机表情 + 断线重连
            ws1.send_json({"type": "input", "seq": 1, "moveX": 1.0, "moveY": 0.2})
            ws2.send_json({"type": "emote", "seq": 1, "emoteId": "emote_spring_lantern"})
            ws1.close()

            st, _, recon = http_req("POST", f"{PLATFORM_URL}/api/v1/rooms/reconnect-ticket", {
                "playerId": p1, "roomId": room_id
            })
            assert st == 200 and recon["ok"]
            ws1 = RawWSClient(recon["battleWsUrl"])
            w1_re = ws1.recv_json()
            assert w1_re["type"] == "welcome" and w1_re["playerId"] == p1

            # 触发随时撤离结算，等待结算包及平台服回调落地
            ws1.send_json({"type": "extract_now", "seq": 2})
            got_settlement = False
            deadline = time.time() + 4.0
            while time.time() < deadline:
                msg = ws1.recv_json()
                if msg.get("type") == "settlement":
                    got_settlement = True
                    assert msg["settlement"]["result"] == "extracted"
                    assert len(msg["settlement"]["players"]) == 2
                    break
            assert got_settlement, "Did not receive settlement broadcast from battle server"
        finally:
            ws1.close()
            ws2.close()

        print("=== [5/6] Verifying live HMAC settlement callback -> Never-Expiring Travel Pass ===")
        time.sleep(0.5)
        st, _, pass_st = http_req("GET", f"{PLATFORM_URL}/api/v1/pass/status?playerId={p1}")
        assert st == 200 and pass_st["neverExpires"] is True and pass_st["expiresAtUnix"] == 0
        assert pass_st["currentXp"] > 0, f"Expected pass XP incremented by battle settlement callback, got {pass_st}"
        print(f"  [PASS] Live settlement callback credited Never-Expiring Travel Pass XP={pass_st['currentXp']}.")

        print("=== [5b/6] Verifying 1v1 friend duel room -> live PvP battle -> forfeit settlement ===")
        st, _, duel = http_req("POST", f"{PLATFORM_URL}/api/v1/rooms/create", {
            "playerId": p1, "mode": "duel_1v1", "maxPlayers": 5, "heroId": "hero_jianxia"
        })
        assert st == 200 and duel["room"]["maxPlayers"] == 2
        st, _, _ = http_req("POST", f"{PLATFORM_URL}/api/v1/rooms/join", {
            "playerId": p2, "roomCode": duel["room"]["roomCode"], "heroId": "hero_huofu"
        })
        assert st == 200
        st, _, dstart = http_req("POST", f"{PLATFORM_URL}/api/v1/rooms/start", {"playerId": p1, "roomId": duel["room"]["roomId"]})
        assert st == 200 and dstart["ok"], dstart
        dgrants = {g["playerId"]: g for g in dstart["playerGrants"]}
        d1 = RawWSClient(dgrants[p1]["battleWsUrl"])
        d2 = RawWSClient(dgrants[p2]["battleWsUrl"])
        try:
            dw1 = d1.recv_json()
            dw2 = d2.recv_json()
            assert dw1["snapshot"]["mode"] == "duel_1v1"
            teams = {p["playerId"]: p["team"] for p in dw2["snapshot"]["players"]}
            assert teams[p1] != teams[p2], teams
            d2.send_json({"type": "extract_now", "seq": 1})  # p2 认输
            deadline = time.time() + 4.0
            duel_settle = None
            while time.time() < deadline and duel_settle is None:
                msg = d1.recv_json()
                if msg.get("type") == "settlement":
                    duel_settle = msg["settlement"]
            assert duel_settle and duel_settle["result"] == "pvp_finished" and duel_settle["winnerTeam"] == teams[p1], duel_settle
            rows = {r["playerId"]: r for r in duel_settle["players"]}
            assert rows[p1]["won"] and not rows[p2]["won"] and rows[p2]["passXpEarned"] > 0
        finally:
            d1.close()
            d2.close()
        print("  [PASS] 1v1 duel: mirrored teams, PvP snapshot mode, forfeit settlement & loser still earns pass XP.")

        print("=== [5c/6] Verifying 4-player 2v2 doufa (deterministic teams, single extract does not abort match) ===")
        st, _, l3 = http_req("POST", f"{PLATFORM_URL}/api/v1/auth/login", {"platformId": "webgl", "deviceId": "e2e_dev_3", "nickname": "道友三号"})
        st4, _, l4 = http_req("POST", f"{PLATFORM_URL}/api/v1/auth/login", {"platformId": "webgl", "deviceId": "e2e_dev_4", "nickname": "道友四号"})
        assert st == 200 and st4 == 200
        p3, p4 = l3["profile"]["playerId"], l4["profile"]["playerId"]
        st, _, df = http_req("POST", f"{PLATFORM_URL}/api/v1/rooms/create", {"playerId": p1, "mode": "doufa", "maxPlayers": 10, "heroId": "hero_daotong"})
        assert st == 200 and df["room"]["maxPlayers"] == 10
        for pid, hid in [(p2, "hero_lingyi"), (p3, "hero_huofu"), (p4, "hero_jianxia")]:
            st, _, _ = http_req("POST", f"{PLATFORM_URL}/api/v1/rooms/join", {"playerId": pid, "roomCode": df["room"]["roomCode"], "heroId": hid})
            assert st == 200
        st, _, df_start = http_req("POST", f"{PLATFORM_URL}/api/v1/rooms/start", {"playerId": p1, "roomId": df["room"]["roomId"]})
        assert st == 200 and df_start["ok"] and len(df_start["playerGrants"]) == 4
        df_grants = {g["playerId"]: g for g in df_start["playerGrants"]}
        # 故意乱序连接（p1, p3, p4, p2），验证仍严格按入房顺序交替分队 (p1,p3)=0 vs (p2,p4)=1
        df_ws = {}
        try:
            for pid in (p1, p3, p4, p2):
                ws = RawWSClient(df_grants[pid]["battleWsUrl"])
                df_ws[pid] = ws
                w = ws.recv_json()
                assert w["type"] == "welcome"
            last_snap = w["snapshot"]
            teams = {p["playerId"]: p["team"] for p in last_snap["players"]}
            assert teams[p1] == 0 and teams[p3] == 0 and teams[p2] == 1 and teams[p4] == 1, teams
            # 等进入 running 后 p1 单人撤离，比赛应继续；再 p3 撤离，Team 1 胜
            deadline = time.time() + 3.0
            while time.time() < deadline and last_snap.get("phase") != "running":
                msg = df_ws[p2].recv_json()
                if msg.get("snapshot"):
                    last_snap = msg["snapshot"]
            assert last_snap.get("phase") == "running", last_snap
            df_ws[p1].send_json({"type": "extract_now", "seq": 1})
            time.sleep(0.25)
            df_ws[p3].send_json({"type": "extract_now", "seq": 1})
            df_settle = None
            deadline = time.time() + 4.0
            while time.time() < deadline and df_settle is None:
                msg = df_ws[p2].recv_json()
                if msg.get("type") == "settlement":
                    df_settle = msg["settlement"]
            assert df_settle and df_settle["mode"] == "doufa" and df_settle["winnerTeam"] == 1 and len(df_settle["players"]) == 4, df_settle
        finally:
            for ws in df_ws.values():
                ws.close()
        print("  [PASS] 4-player 2v2 doufa: deterministic teams, single-extract resilience, and full 4-player settlement verified.")

        print("=== [5d/6] Verifying Weekly Wuxing Rotation, Free PvE Forge, Quick Matchmaking & Rotation Modes ===")
        st, _, rot = http_req("GET", f"{PLATFORM_URL}/api/v1/rotation/current")
        assert st == 200 and rot["ok"] and rot["weeklyAffixId"] and rot["featuredMode"] and rot["cloneWeaponId"], rot
        st, _, fg = http_req("POST", f"{PLATFORM_URL}/api/v1/forge/enhance", {"playerId": p3, "slotIndex": 0})
        assert st == 200 and fg["ok"] and fg["succeeded"] and fg["newTier"] == 1 and fg["essenceSpent"] == 30 and fg["essenceLeft"] == 75, fg

        # 1v1 一键快速匹配：p3 入队排队，p4 入队瞬间撮合拿到战斗票据并连入实时战局
        st, _, mq1 = http_req("POST", f"{PLATFORM_URL}/api/v1/matchmaking/enqueue", {"playerId": p3, "mode": "duel_1v1", "heroId": "hero_huofu"})
        assert st == 200 and mq1["status"] == "queued", mq1
        st, _, mq2 = http_req("POST", f"{PLATFORM_URL}/api/v1/matchmaking/enqueue", {"playerId": p4, "mode": "duel_1v1", "heroId": "hero_jianxia"})
        assert st == 200 and mq2["status"] == "matched" and mq2["battleWsUrl"], mq2
        st, _, mq1_st = http_req("GET", f"{PLATFORM_URL}/api/v1/matchmaking/status?playerId={p3}")
        assert st == 200 and mq1_st["status"] == "matched" and mq1_st["matchId"] == mq2["matchId"], mq1_st

        # 万法同源克隆赛 + 免费道家阵法 + 公平预设（忽略 p3 炼器阶数）
        st, _, sc = http_req("POST", f"{PLATFORM_URL}/api/v1/rooms/create", {
            "playerId": p3, "mode": "skill_clone", "maxPlayers": 5, "heroId": "hero_daotong",
            "formationId": "formation_fengyang", "cloneWeaponId": "weapon_thunder"
        })
        assert st == 200 and sc["room"]["formationId"] == "formation_fengyang", sc
        st, _, sc_start = http_req("POST", f"{PLATFORM_URL}/api/v1/rooms/start", {"playerId": p3, "roomId": sc["room"]["roomId"]})
        assert st == 200 and sc_start["ok"], sc_start
        sc_ws = RawWSClient(sc_start["playerGrants"][0]["battleWsUrl"])
        try:
            sw = sc_ws.recv_json()
            snap = sw["snapshot"]
            assert snap["mode"] == "skill_clone" and snap["formationId"] == "formation_fengyang" and snap["useFreePreset"] is True, snap
            assert snap["players"][0]["pveForgeLevel"] == 0 and "weapon_thunder" in snap["players"][0]["activeAbilityIds"], snap["players"][0]
            sc_ws.send_json({"type": "extract_now", "seq": 1})
        finally:
            sc_ws.close()

        # 护卫招财炉模式 + 免费 PvE 炼器生效验证
        st, _, gf = http_req("POST", f"{PLATFORM_URL}/api/v1/rooms/create", {
            "playerId": p3, "mode": "guard_furnace", "maxPlayers": 5, "heroId": "hero_daotong", "formationId": "formation_dizai"
        })
        assert st == 200 and gf["ok"], gf
        st, _, gf_start = http_req("POST", f"{PLATFORM_URL}/api/v1/rooms/start", {"playerId": p3, "roomId": gf["room"]["roomId"]})
        assert st == 200 and gf_start["ok"], gf_start
        gf_ws = RawWSClient(gf_start["playerGrants"][0]["battleWsUrl"])
        try:
            gw = gf_ws.recv_json()
            gsnap = gw["snapshot"]
            assert gsnap["mode"] == "guard_furnace" and gsnap["furnaceHp"] == 1000 and gsnap["useFreePreset"] is False, gsnap
            assert gsnap["players"][0]["pveForgeLevel"] == 1, gsnap["players"][0]
            gf_ws.send_json({"type": "extract_now", "seq": 1})
        finally:
            gf_ws.close()
        print("  [PASS] Weekly Wuxing rotation, free PvE forge (PvE active / fair preset zeroed), 1v1 quick matchmaking, skill_clone & guard_furnace verified.")

        print("=== [5e/6] Verifying Travel Pass Bookshelf, Complete-the-Set Bundle, 1h Free Trial -> Live Battle & Room Celebration ===")
        # 1. 多卷永不过期手记书架切换
        st, _, p_sel = http_req("POST", f"{PLATFORM_URL}/api/v1/pass/select", {
            "playerId": p1, "passId": "travel_pass_wuyue_v2"
        })
        assert st == 200 and p_sel["ok"] and p_sel["activePassId"] == "travel_pass_wuyue_v2" and len(p_sel["books"]) == 4, p_sel

        # 2. Steam 式套装按缺口自动折算补齐包
        st, _, _ = http_req("POST", f"{PLATFORM_URL}/api/v1/shop/purchase", {
            "playerId": p3, "itemId": "vfx_talisman_golden_ingot", "payWithCoins": False
        })
        assert st == 200
        st, _, cat = http_req("GET", f"{PLATFORM_URL}/api/v1/shop/catalog?playerId={p3}")
        trio = next(i for i in cat["items"] if i["itemId"] == "bundle_vfx_trio")
        assert trio["ownedInBundleCount"] == 1 and trio["effectivePriceCentsCny"] == 1575, trio
        st, _, buy_trio = http_req("POST", f"{PLATFORM_URL}/api/v1/shop/purchase", {
            "playerId": p3, "itemId": "bundle_vfx_trio", "payWithCoins": False, "expectedPriceCentsCny": 1575
        })
        assert st == 200 and buy_trio["paidAmountCentsCny"] == 1575 and buy_trio["combatBonusGranted"] == 0, buy_trio

        # 3. 1 小时免费试穿（0 战斗数值）直接透传进实时 WebSocket 战局快照 + 开黑同乐礼炮 + 灵宠与轻享卡闭环
        st, _, tr_vfx = http_req("POST", f"{PLATFORM_URL}/api/v1/shop/trial", {"playerId": p4, "itemId": "vfx_sword_peach_blossom"})
        st2, _, tr_thm = http_req("POST", f"{PLATFORM_URL}/api/v1/shop/trial", {"playerId": p4, "itemId": "theme_immortal_tea_pavilion"})
        st3, _, tr_pet = http_req("POST", f"{PLATFORM_URL}/api/v1/shop/trial", {"playerId": p4, "itemId": "pet_gold_toad_cub"})
        st4, _, tr_tnt = http_req("POST", f"{PLATFORM_URL}/api/v1/shop/trial", {"playerId": p4, "itemId": "taunt_airdrop_caishen"})
        assert st == 200 and st2 == 200 and st3 == 200 and st4 == 200
        assert tr_vfx["combatBonusGranted"] == 0 and tr_thm["combatBonusGranted"] == 0 and tr_pet["combatBonusGranted"] == 0 and tr_tnt["combatBonusGranted"] == 0
        st, _, buy_lc = http_req("POST", f"{PLATFORM_URL}/api/v1/shop/purchase", {"playerId": p4, "itemId": "light_card_monthly", "payWithCoins": False})
        assert st == 200 and buy_lc["ok"] and buy_lc["combatBonusGranted"] == 0 and buy_lc["profile"]["lightCardExpiresAtUnix"] > 0, buy_lc
        st, _, cel_rm = http_req("POST", f"{PLATFORM_URL}/api/v1/rooms/create", {"playerId": p4, "mode": "coop", "maxPlayers": 5, "heroId": "hero_jianxia"})
        assert st == 200 and cel_rm["room"]["sharedRoomThemeId"] == "theme_immortal_tea_pavilion", cel_rm
        st, _, _ = http_req("POST", f"{PLATFORM_URL}/api/v1/rooms/join", {"playerId": p3, "roomCode": cel_rm["room"]["roomCode"], "heroId": "hero_huofu"})
        assert st == 200
        st, _, cel_cast = http_req("POST", f"{PLATFORM_URL}/api/v1/rooms/celebrate", {
            "playerId": p3, "roomId": cel_rm["room"]["roomId"], "itemId": "celebration_firework", "payWithCoins": True
        })
        assert st == 200 and cel_cast["ok"] and cel_cast["combatBonusGranted"] == 0, cel_cast
        st, _, cel_claim = http_req("POST", f"{PLATFORM_URL}/api/v1/rooms/celebrate/claim", {
            "playerId": p4, "roomId": cel_rm["room"]["roomId"], "celebrationId": cel_cast["celebration"]["celebrationId"]
        })
        assert st == 200 and cel_claim["ok"] and cel_claim["coinsGranted"] == 35 and cel_claim["weeklyCoinsCap"] == 300, cel_claim

        st, _, cel_start = http_req("POST", f"{PLATFORM_URL}/api/v1/rooms/start", {"playerId": p4, "roomId": cel_rm["room"]["roomId"]})
        assert st == 200 and cel_start["ok"], cel_start
        p4_grant = next(g for g in cel_start["playerGrants"] if g["playerId"] == p4)
        tr_ws = RawWSClient(p4_grant["battleWsUrl"])
        try:
            tw = tr_ws.recv_json()
            tsnap = tw["snapshot"]
            p4_view = next(p for p in tsnap["players"] if p["playerId"] == p4)
            assert tsnap["roomThemeId"] == "theme_immortal_tea_pavilion" and tsnap["teamThemeCombatBonus"] == 0, tsnap
            assert p4_view["equippedVfxId"] == "vfx_sword_peach_blossom", p4_view
            assert p4_view["equippedPetId"] == "pet_gold_toad_cub" and p4_view["equippedTauntId"] == "taunt_airdrop_caishen", p4_view
            tr_ws.send_json({"type": "extract_now", "seq": 1})
        finally:
            tr_ws.close()
        print("  [PASS] Travel Pass bookshelf, Complete-the-Set bundle, 1h free trial (VFX/Theme/Pet/Taunt) live WS passthrough, Light Card & room celebration verified.")

        print("=== [5f/6] Verifying Book 4, Quarterly Light Card, Pets Bundle, Ten-Realms DLC, IAA Trial-Extend & Presets/Highlights ===")
        st, _, p5_login = http_req("POST", f"{PLATFORM_URL}/api/v1/auth/login", {
            "platformId": "steam", "deviceId": "e2e_rev2_p5", "nickname": "十殿藏锋"
        })
        assert st == 200 and p5_login["ok"], p5_login
        p5 = p5_login["profile"]["playerId"]

        # 1. 第4卷手记切换 + 仙途季享卡(90天) + 灵宠三瑞补齐包 + 十殿奇境DLC全队共享
        st, _, sel4 = http_req("POST", f"{PLATFORM_URL}/api/v1/pass/select", {"playerId": p5, "passId": "travel_pass_ten_realms_v4"})
        assert st == 200 and sel4["ok"] and sel4["activePassId"] == "travel_pass_ten_realms_v4", sel4
        st, _, buy_q = http_req("POST", f"{PLATFORM_URL}/api/v1/shop/purchase", {"playerId": p5, "itemId": "light_card_quarterly", "payWithCoins": False})
        assert st == 200 and buy_q["ok"] and buy_q["combatBonusGranted"] == 0 and buy_q["profile"]["presetSlotCap"] == 3, buy_q
        st, _, _ = http_req("POST", f"{PLATFORM_URL}/api/v1/shop/purchase", {"playerId": p5, "itemId": "pet_jade_rabbit", "payWithCoins": False})
        assert st == 200
        st, _, cat5 = http_req("GET", f"{PLATFORM_URL}/api/v1/shop/catalog?playerId={p5}")
        pets_b = next(i for i in cat5["items"] if i["itemId"] == "bundle_pets_trio")
        assert pets_b["ownedInBundleCount"] == 1 and pets_b["effectivePriceCentsCny"] == 2025, pets_b
        st, _, buy_dlc2 = http_req("POST", f"{PLATFORM_URL}/api/v1/shop/purchase", {"playerId": p5, "itemId": "dlc_ten_realms_expedition", "payWithCoins": False})
        assert st == 200 and buy_dlc2["ok"] and buy_dlc2["combatBonusGranted"] == 0, buy_dlc2
        st, _, dlc_rm = http_req("POST", f"{PLATFORM_URL}/api/v1/rooms/create", {"playerId": p5, "mode": "coop", "maxPlayers": 5, "heroId": "hero_daotong"})
        assert st == 200 and dlc_rm["room"]["sharedDlcId"] == "dlc_ten_realms_expedition" and dlc_rm["room"]["sharedThemeCombatBonus"] == 0, dlc_rm

        # 2. 免广告卡用户按需续享 1 小时试穿（0 战斗数值、绝不写入 ownedItemIds）
        st, _, ext_ad = http_req("POST", f"{PLATFORM_URL}/api/v1/ads/rewarded/claim", {
            "playerId": p2, "platformId": "wechat_minigame", "slotId": "shop_trial_extend",
            "targetItemId": "damage_font_spring_gold", "userInitiated": True
        })
        assert st == 200 and ext_ad["ok"] and ext_ad["skippedViaAdFree"] is True and ext_ad["trialExtendedItemId"] == "damage_font_spring_gold" and ext_ad["combatBonusGranted"] == 0, ext_ad
        assert "damage_font_spring_gold" not in ext_ad["profile"]["ownedItemIds"], ext_ad["profile"]["ownedItemIds"]

        # 3. 轻便利：开黑快捷预设增删 + 实局战绩收藏/移出（基于 [4/6] 真实战斗回调写入的 recentMatches）
        st, _, pr_save = http_req("POST", f"{PLATFORM_URL}/api/v1/presets/save", {
            "playerId": p5, "name": "五人招财队", "mode": "coop", "heroId": "hero_huofu",
            "formationId": "formation_tianfu", "affixes": ["affix_festive_bounty"]
        })
        assert st == 200 and pr_save["ok"] and len(pr_save["loadoutPresets"]) == 1, pr_save
        st, _, pr_del = http_req("POST", f"{PLATFORM_URL}/api/v1/presets/delete", {
            "playerId": p5, "presetId": pr_save["loadoutPresets"][0]["presetId"]
        })
        assert st == 200 and pr_del["ok"] and len(pr_del["loadoutPresets"]) == 0, pr_del

        st, _, p1_prof = http_req("GET", f"{PLATFORM_URL}/api/v1/profile?playerId={p1}")
        assert st == 200 and p1_prof["ok"] and len(p1_prof["profile"]["recentMatches"]) >= 1, p1_prof
        live_match_id = p1_prof["profile"]["recentMatches"][0]["matchId"]
        st, _, pin_res = http_req("POST", f"{PLATFORM_URL}/api/v1/highlights/pin", {"playerId": p1, "matchId": live_match_id})
        assert st == 200 and pin_res["ok"] and len(pin_res["pinnedHighlights"]) == 1 and pin_res["pinnedHighlights"][0]["matchId"] == live_match_id, pin_res
        st, _, unpin_res = http_req("POST", f"{PLATFORM_URL}/api/v1/highlights/unpin", {"playerId": p1, "matchId": live_match_id})
        assert st == 200 and unpin_res["ok"] and len(unpin_res["pinnedHighlights"]) == 0, unpin_res
        print("  [PASS] Book 4, Quarterly Light Card, Pets Trio bundle, Ten-Realms DLC share, ad-free trial extend & live presets/highlights verified.")

        print("=== [5g/6] Verifying Custom PVE Template (6-char shareCode -> Live WS), Refund Bitmask Revocation & Replay Guard ===")
        st, _, tpl_save = http_req("POST", f"{PLATFORM_URL}/api/v1/pve-templates/save", {
            "playerId": p1, "name": "E2E虚晃试炼", "aiPersonality": "feint",
            "monsterHpMult": 1.25, "monsterSpeedMult": 1.10, "spawnRateMult": 1.15, "feintFreqMult": 1.6,
            "enableSlowBrain": True, "enableEasterEggs": True
        })
        assert st == 200 and tpl_save["ok"] and len(tpl_save["template"]["shareCode"]) == 6, tpl_save
        share_code = tpl_save["template"]["shareCode"]
        st, _, tpl_by_code = http_req("GET", f"{PLATFORM_URL}/api/v1/pve-templates/by-code?shareCode={share_code}")
        assert st == 200 and tpl_by_code["ok"] and tpl_by_code["template"]["name"] == "E2E虚晃试炼", tpl_by_code

        st, _, pve_rm = http_req("POST", f"{PLATFORM_URL}/api/v1/rooms/create", {
            "playerId": p1, "mode": "coop", "maxPlayers": 5, "heroId": "hero_daotong", "pveShareCode": share_code
        })
        assert st == 200 and pve_rm["ok"] and pve_rm["room"]["pveShareCode"] == share_code, pve_rm
        st, _, pve_start = http_req("POST", f"{PLATFORM_URL}/api/v1/rooms/start", {"playerId": p1, "roomId": pve_rm["room"]["roomId"]})
        assert st == 200 and pve_start["ok"], pve_start
        pve_ws = RawWSClient(pve_start["playerGrants"][0]["battleWsUrl"])
        try:
            pw = pve_ws.recv_json()
            assert pw["snapshot"]["pveShareCode"] == share_code and pw["snapshot"]["pveTemplateName"] == "E2E虚晃试炼", pw["snapshot"]
            pve_ws.send_json({"type": "extract_now", "seq": 1})
        finally:
            pve_ws.close()

        # 权威预下单 -> 支付回调 -> 黑卡退款位图精准回收（赠礼给 p5 后退款精准收回）
        st, _, ord_res = http_req("POST", f"{PLATFORM_URL}/api/v1/payments/create-order", {
            "playerId": p1, "recipientPlayerId": p5, "platformId": "steam", "itemId": "banner_spring_caishen"
        })
        assert st == 200 and ord_res["ok"] and ord_res["combatBonus"] == 0, ord_res
        oid = ord_res["order"]["orderId"]
        now_ts = int(time.time())
        st, _, pay_cb = http_req("POST", f"{PLATFORM_URL}/api/v1/payments/callback", {
            "orderId": oid, "playerId": p1, "platformId": "steam", "itemId": "banner_spring_caishen",
            "receiptId": f"e2e_rcpt_{now_ts}", "amountCentsCny": ord_res["order"]["amountCentsCny"], "timestampUnix": now_ts
        })
        assert st == 200 and pay_cb["ok"] and "banner_spring_caishen" in pay_cb["profile"]["ownedItemIds"], pay_cb
        st, _, ref_res = http_req("POST", f"{PLATFORM_URL}/api/v1/payments/refund", {
            "orderId": oid, "receiptId": f"e2e_rcpt_{now_ts}", "reason": "e2e_chargeback_test", "timestampUnix": now_ts
        })
        assert st == 200 and ref_res["ok"] and ref_res["revocationMask"] > 0 and "banner_spring_caishen" not in ref_res["affectedProfile"]["ownedItemIds"], ref_res

        # Nonce 防重放守门
        nonce_hdr = {"X-Request-Nonce": f"e2e_nonce_{now_ts}"}
        st_n1, _, _ = http_req("GET", f"{PLATFORM_URL}/api/v1/rotation/current", headers=nonce_hdr)
        st_n2, _, _ = http_req("GET", f"{PLATFORM_URL}/api/v1/rotation/current", headers=nonce_hdr)
        assert st_n1 == 200 and st_n2 == 409, (st_n1, st_n2)
        print("  [PASS] Custom PVE template (shareCode -> live WS), payment order/callback, chargeback bitmask revocation & replay nonce guard verified.")

        print("=== [5h/6] Verifying 3 Killer Features (90s blitz_climax + cast_coop_fusion + 6-char challengeCode Replay), 1-Match Trial Auto-Recycle, 8.5-Off Starter Bundle & Cloud Preferences ===")
        # 1. 新手引导云端持久化 + 首选一端三风格主题同步
        st, _, pref1 = http_req("POST", f"{PLATFORM_URL}/api/v1/profile/preferences", {
            "playerId": p1, "markTutorialCompleted": True, "preferredThemeId": "native"
        })
        assert st == 200 and pref1["ok"] and pref1["profile"]["tutorialCompleted"] is True and pref1["profile"]["preferredThemeId"] == "native", pref1

        # 2. ¥1 破冰福印 (seal_starter_1cny) + 仙缘初启 8.5 折缺口补齐礼盒 (bundle_starter_impulse_85)
        st, _, p6_login = http_req("POST", f"{PLATFORM_URL}/api/v1/auth/login", {
            "platformId": "steam", "deviceId": "e2e_killer_p6", "nickname": "极速破阵客"
        })
        assert st == 200 and p6_login["ok"], p6_login
        p6 = p6_login["profile"]["playerId"]

        st, _, cat6_before = http_req("GET", f"{PLATFORM_URL}/api/v1/shop/catalog?playerId={p6}")
        starter_b0 = next(i for i in cat6_before["items"] if i["itemId"] == "bundle_starter_impulse_85")
        full_bundle_cents = starter_b0["effectivePriceCentsCny"]
        st, _, buy_1cny = http_req("POST", f"{PLATFORM_URL}/api/v1/shop/purchase", {
            "playerId": p6, "itemId": "seal_starter_1cny", "payWithCoins": False
        })
        assert st == 200 and buy_1cny["ok"] and buy_1cny["paidAmountCentsCny"] == 100 and buy_1cny["combatBonusGranted"] == 0, buy_1cny
        st, _, cat6_after = http_req("GET", f"{PLATFORM_URL}/api/v1/shop/catalog?playerId={p6}")
        starter_b1 = next(i for i in cat6_after["items"] if i["itemId"] == "bundle_starter_impulse_85")
        assert starter_b1["ownedInBundleCount"] == 1 and starter_b1["effectivePriceCentsCny"] < full_bundle_cents, (starter_b0, starter_b1)

        # 3. 1 局免费试穿 (oneMatchOnly=True -> matchesLeft=1) + 90 秒极速高潮 (blitz_climax) + 天罡合击协议 + 结算生成 6 位挑衅码并自动回收试穿单品
        st, _, tr_1match = http_req("POST", f"{PLATFORM_URL}/api/v1/shop/trial", {
            "playerId": p6, "itemId": "pet_jade_rabbit", "oneMatchOnly": True
        })
        assert st == 200 and tr_1match["ok"] and tr_1match["combatBonusGranted"] == 0, tr_1match
        active_tr = next(t for t in tr_1match["profile"]["activeTrials"] if t["itemId"] == "pet_jade_rabbit")
        assert active_tr["matchesLeft"] == 1, active_tr

        st, _, bc_rm = http_req("POST", f"{PLATFORM_URL}/api/v1/rooms/create", {
            "playerId": p6, "mode": "blitz_climax", "maxPlayers": 5, "heroId": "hero_daotong"
        })
        assert st == 200 and bc_rm["ok"] and bc_rm["room"]["mode"] == "blitz_climax", bc_rm
        st, _, bc_start = http_req("POST", f"{PLATFORM_URL}/api/v1/rooms/start", {"playerId": p6, "roomId": bc_rm["room"]["roomId"]})
        assert st == 200 and bc_start["ok"], bc_start
        bc_ws = RawWSClient(bc_start["playerGrants"][0]["battleWsUrl"])
        settled_code = ""
        settled_seed = 0
        try:
            bw = bc_ws.recv_json()
            bsnap = bw["snapshot"]
            assert bsnap["mode"] == "blitz_climax" and bsnap["timeLimitSec"] == 90, bsnap
            p6_v = bsnap["players"][0]
            assert any(a.get("evolved") for a in p6_v.get("activeAbilities", [])) and len(p6_v.get("relics", [])) >= 1, p6_v
            assert p6_v["equippedPetId"] == "pet_jade_rabbit", p6_v
            settled_code = bsnap.get("challengeCode", "")
            settled_seed = bsnap.get("challengeSeed", 0)
            assert len(settled_code) == 6 and settled_seed > 0, (settled_code, settled_seed)
            if bsnap.get("upgradeOffer") and bsnap["upgradeOffer"].get("choices"):
                bc_ws.send_json({"type": "choose_upgrade", "seq": 1, "upgradeId": bsnap["upgradeOffer"]["choices"][0]["upgradeId"]})
            bc_ws.send_json({"type": "cast_coop_fusion", "seq": 2})
            bc_ws.send_json({"type": "extract_now", "seq": 3})
            for _ in range(25):
                msg = bc_ws.recv_json()
                if msg.get("type") == "settlement":
                    s_obj = msg.get("settlement") or msg.get("summary") or msg
                    assert s_obj.get("challengeCode") == settled_code, msg
                    break
        finally:
            bc_ws.close()

        # 等待平台服异步接收结算回调并校验：1 局试穿已自动回收 + 6 位挑衅码已归档可查
        recycled_ok = False
        for _ in range(20):
            st, _, p6_after = http_req("GET", f"{PLATFORM_URL}/api/v1/profile?playerId={p6}")
            prof6 = p6_after["profile"]
            trials_now = [t for t in prof6.get("activeTrials", []) if t["itemId"] == "pet_jade_rabbit"]
            if prof6.get("lastRecycledTrialItemId") == "pet_jade_rabbit" and len(trials_now) == 0:
                assert "pet_jade_rabbit" not in prof6.get("ownedItemIds", []), prof6
                recycled_ok = True
                break
            time.sleep(0.15)
        assert recycled_ok, f"Expected 1-match trial pet_jade_rabbit to auto-recycle on settlement: {p6_after}"

        # 4. 好友输入 6 位同图挑衅码一键复刻完全相同的随机种子与模式对决
        st, _, ch_lookup = http_req("GET", f"{PLATFORM_URL}/api/v1/challenges/by-code?code={settled_code}")
        assert st == 200 and ch_lookup["ok"] and ch_lookup["challenge"]["challengeSeed"] == settled_seed, ch_lookup
        st, _, rep_rm = http_req("POST", f"{PLATFORM_URL}/api/v1/rooms/create", {
            "playerId": p1, "mode": ch_lookup["challenge"]["mode"], "maxPlayers": 5, "heroId": "hero_jianxia", "challengeCode": settled_code
        })
        assert st == 200 and rep_rm["ok"] and rep_rm["room"]["challengeCode"] == settled_code and rep_rm["room"]["mode"] == "blitz_climax", rep_rm
        st, _, rep_start = http_req("POST", f"{PLATFORM_URL}/api/v1/rooms/start", {"playerId": p1, "roomId": rep_rm["room"]["roomId"]})
        assert st == 200 and rep_start["ok"], rep_start
        rep_ws = RawWSClient(rep_start["playerGrants"][0]["battleWsUrl"])
        try:
            rw = rep_ws.recv_json()
            rsnap = rw["snapshot"]
            assert rsnap["challengeCode"] == settled_code and rsnap["challengeSeed"] == settled_seed and rsnap["mode"] == "blitz_climax", rsnap
            rep_ws.send_json({"type": "extract_now", "seq": 1})
        finally:
            rep_ws.close()
        print(f"  [PASS] 90s blitz_climax, cast_coop_fusion, 6-char challengeCode ({settled_code}) deterministic friend replay, 1-match trial auto-recycle, ¥1 SKU + 8.5-off gap bundle & cloud tutorial/theme preferences verified.")

        print("=== [5i/6] Verifying Config-Driven Primary Theme + On-Demand .yifupack HTTP Pull & SHA256 Integrity ===")
        theme_cfg = json.loads((ROOT / "config" / "theme_package_config.json").read_text(encoding="utf-8"))
        assert theme_cfg["bundleAllInBasePackage"] is False, theme_cfg
        st_opt, opt_hdrs, _ = http_req("OPTIONS", f"{PLATFORM_URL}/theme-packs/coc_cartoon/theme_coc_cartoon.yifupack")
        assert st_opt == 204 and opt_hdrs.get("Access-Control-Allow-Origin") == "*", (st_opt, opt_hdrs)

        st_idx, _, pack_idx = http_req("GET", f"{PLATFORM_URL}/theme-packs/index.json")
        assert st_idx == 200 and pack_idx["primaryTheme"] == theme_cfg["primaryTheme"] and len(pack_idx["packs"]) == 3, pack_idx

        for pack_meta in pack_idx["packs"]:
            tid = pack_meta["themeId"]
            pfile = pack_meta["packFileName"]
            st_m, _, m_remote = http_req("GET", f"{PLATFORM_URL}/theme-packs/{tid}/manifest.json")
            assert st_m == 200 and m_remote["sha256"] == pack_meta["sha256"], m_remote
            with urllib.request.urlopen(f"{PLATFORM_URL}/theme-packs/{tid}/{pfile}", timeout=15) as resp:
                assert resp.status == 200
                raw_pack = resp.read()
            assert len(raw_pack) == pack_meta["sizeBytes"], (tid, len(raw_pack), pack_meta["sizeBytes"])
            assert hashlib.sha256(raw_pack).hexdigest() == pack_meta["sha256"], tid
            assert raw_pack[:5] == b"YFPK\x01", tid
            (hdr_len,) = struct.unpack("<I", raw_pack[5:9])
            hdr = json.loads(raw_pack[9 : 9 + hdr_len].decode("utf-8"))
            keys = {e["key"] for e in hdr["entries"]}
            assert f"Themes/{tid}/rig/hero_torso" in keys, (tid, len(keys))
            assert f"Themes/{tid}/ui/portrait/lobby/shell_empty" in keys, tid
            if tid == "dao_q":
                assert "DaoUi1to1/lobby/shell_empty" in keys, tid
            else:
                assert f"Themes/{tid}/ui/lobby/shell_empty" in keys, tid

        st_trav, _, _ = http_req("GET", f"{PLATFORM_URL}/theme-packs/..%2Fyifu_platform_state.json")
        assert st_trav == 400, st_trav
        print(f"  [PASS] Config-driven primaryTheme='{theme_cfg['primaryTheme']}' + live HTTP /theme-packs/ download & SHA256/YFPK header verification passed for all 3 themes.")

        print("=== [6/6] Running Unity Client C# Contract Check & Upstream Zero-Edit Audit ===")
        csproj = CLIENT_DIR / "Tools" / "ClientContractCheck" / "ClientContractCheck.csproj"
        dotnet_cmd = ["dotnet", "run"]
        if (csproj.parent / "obj" / "project.assets.json").exists():
            dotnet_cmd.append("--no-restore")
        dotnet_cmd += ["--project", str(csproj), "--", str(CLIENT_DIR)]
        subprocess.run(dotnet_cmd, check=True)
        print("FULL-STACK E2E VERIFICATION PASSED 100%!")
        return 0
    finally:
        for proc in (battle_proc, platform_proc):
            try:
                if os.name == "nt":
                    subprocess.run(["taskkill", "/F", "/T", "/PID", str(proc.pid)], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
                else:
                    proc.terminate()
                proc.wait(timeout=5)
            except Exception:
                pass
        for p in (battle_bin, platform_bin):
            try:
                p.unlink(missing_ok=True)
            except Exception:
                pass


if __name__ == "__main__":
    raise SystemExit(main())
