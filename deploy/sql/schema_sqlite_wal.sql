-- 《一符镇万妖》平台服单节点轻量持久化脚本（SQLite 3 WAL 模式）
PRAGMA journal_mode = WAL;
PRAGMA synchronous = NORMAL;
PRAGMA busy_timeout = 5000;

CREATE TABLE IF NOT EXISTS yifu_players (
    player_id    TEXT PRIMARY KEY,
    platform_id  TEXT NOT NULL,
    nickname     TEXT NOT NULL,
    profile_json TEXT NOT NULL,
    updated_at   INTEGER NOT NULL
);
CREATE INDEX IF NOT EXISTS idx_yifu_players_platform ON yifu_players(platform_id);

CREATE TABLE IF NOT EXISTS yifu_orders (
    order_id            TEXT PRIMARY KEY,
    player_id           TEXT NOT NULL,
    recipient_player_id TEXT NOT NULL,
    platform_id         TEXT NOT NULL,
    item_id             TEXT NOT NULL,
    granted_items_json  TEXT NOT NULL,
    amount_coins        INTEGER NOT NULL DEFAULT 0,
    amount_cents_cny    INTEGER NOT NULL DEFAULT 0,
    receipt_id          TEXT UNIQUE,
    status              TEXT NOT NULL,
    revoked_mask        INTEGER NOT NULL DEFAULT 0,
    created_at          INTEGER NOT NULL,
    refunded_at         INTEGER NOT NULL DEFAULT 0
);

CREATE TABLE IF NOT EXISTS yifu_pve_templates (
    template_id      TEXT PRIMARY KEY,
    share_code       TEXT NOT NULL UNIQUE,
    author_player_id TEXT NOT NULL,
    name             TEXT NOT NULL,
    config_json      TEXT NOT NULL,
    play_count       INTEGER NOT NULL DEFAULT 0,
    created_at       INTEGER NOT NULL
);

CREATE TABLE IF NOT EXISTS yifu_settled_matches (
    match_id   TEXT PRIMARY KEY,
    settled_at INTEGER NOT NULL
);

CREATE TABLE IF NOT EXISTS yifu_ad_callbacks (
    trans_id   TEXT PRIMARY KEY,
    player_id  TEXT NOT NULL,
    slot_id    TEXT NOT NULL,
    token      TEXT NOT NULL UNIQUE,
    consumed   INTEGER NOT NULL DEFAULT 0,
    expires_at INTEGER NOT NULL
);
