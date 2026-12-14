-- 《一符镇万妖》平台服生产数据库建表脚本（PostgreSQL 15+）
CREATE TABLE IF NOT EXISTS yifu_players (
    player_id      TEXT PRIMARY KEY,
    platform_id    TEXT NOT NULL,
    nickname       TEXT NOT NULL,
    profile_json   JSONB NOT NULL,
    updated_at     TIMESTAMPTZ NOT NULL DEFAULT NOW()
);
CREATE INDEX IF NOT EXISTS idx_yifu_players_platform ON yifu_players(platform_id);

CREATE TABLE IF NOT EXISTS yifu_orders (
    order_id            TEXT PRIMARY KEY,
    player_id           TEXT NOT NULL,
    recipient_player_id TEXT NOT NULL,
    platform_id         TEXT NOT NULL,
    item_id             TEXT NOT NULL,
    granted_items_json  JSONB NOT NULL DEFAULT '[]'::jsonb,
    amount_coins        INTEGER NOT NULL DEFAULT 0,
    amount_cents_cny    INTEGER NOT NULL DEFAULT 0,
    receipt_id          TEXT UNIQUE,
    status              TEXT NOT NULL,
    revoked_mask        BIGINT NOT NULL DEFAULT 0,
    created_at          TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    refunded_at         TIMESTAMPTZ
);
CREATE INDEX IF NOT EXISTS idx_yifu_orders_player ON yifu_orders(player_id, created_at DESC);
CREATE INDEX IF NOT EXISTS idx_yifu_orders_recipient ON yifu_orders(recipient_player_id);

CREATE TABLE IF NOT EXISTS yifu_pve_templates (
    template_id      TEXT PRIMARY KEY,
    share_code       CHAR(6) NOT NULL UNIQUE,
    author_player_id TEXT NOT NULL,
    name             TEXT NOT NULL,
    config_json      JSONB NOT NULL,
    play_count       INTEGER NOT NULL DEFAULT 0,
    created_at       TIMESTAMPTZ NOT NULL DEFAULT NOW()
);
CREATE INDEX IF NOT EXISTS idx_yifu_pve_author ON yifu_pve_templates(author_player_id);

CREATE TABLE IF NOT EXISTS yifu_settled_matches (
    match_id   TEXT PRIMARY KEY,
    settled_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE TABLE IF NOT EXISTS yifu_ad_callbacks (
    trans_id   TEXT PRIMARY KEY,
    player_id  TEXT NOT NULL,
    slot_id    TEXT NOT NULL,
    token      TEXT NOT NULL UNIQUE,
    consumed   BOOLEAN NOT NULL DEFAULT FALSE,
    expires_at TIMESTAMPTZ NOT NULL
);
