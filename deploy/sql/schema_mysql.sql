-- 《一符镇万妖》平台服生产数据库建表脚本（MySQL 8.0+ / MariaDB 10.6+）
CREATE TABLE IF NOT EXISTS yifu_players (
    player_id    VARCHAR(128) PRIMARY KEY,
    platform_id  VARCHAR(64) NOT NULL,
    nickname     VARCHAR(64) NOT NULL,
    profile_json JSON NOT NULL,
    updated_at   TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
    KEY idx_platform (platform_id)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

CREATE TABLE IF NOT EXISTS yifu_orders (
    order_id            VARCHAR(64) PRIMARY KEY,
    player_id           VARCHAR(128) NOT NULL,
    recipient_player_id VARCHAR(128) NOT NULL,
    platform_id         VARCHAR(64) NOT NULL,
    item_id             VARCHAR(128) NOT NULL,
    granted_items_json  JSON NOT NULL,
    amount_coins        INT NOT NULL DEFAULT 0,
    amount_cents_cny    INT NOT NULL DEFAULT 0,
    receipt_id          VARCHAR(191) UNIQUE,
    status              VARCHAR(32) NOT NULL,
    revoked_mask        BIGINT UNSIGNED NOT NULL DEFAULT 0,
    created_at          TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
    refunded_at         TIMESTAMP NULL,
    KEY idx_player_created (player_id, created_at),
    KEY idx_recipient (recipient_player_id)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

CREATE TABLE IF NOT EXISTS yifu_pve_templates (
    template_id      VARCHAR(64) PRIMARY KEY,
    share_code       CHAR(6) NOT NULL UNIQUE,
    author_player_id VARCHAR(128) NOT NULL,
    name             VARCHAR(64) NOT NULL,
    config_json      JSON NOT NULL,
    play_count       INT NOT NULL DEFAULT 0,
    created_at       TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
    KEY idx_author (author_player_id)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

CREATE TABLE IF NOT EXISTS yifu_settled_matches (
    match_id   VARCHAR(128) PRIMARY KEY,
    settled_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

CREATE TABLE IF NOT EXISTS yifu_ad_callbacks (
    trans_id   VARCHAR(128) PRIMARY KEY,
    player_id  VARCHAR(128) NOT NULL,
    slot_id    VARCHAR(64) NOT NULL,
    token      VARCHAR(128) NOT NULL UNIQUE,
    consumed   TINYINT(1) NOT NULL DEFAULT 0,
    expires_at TIMESTAMP NOT NULL
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;
