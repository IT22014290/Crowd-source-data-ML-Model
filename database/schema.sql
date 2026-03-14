-- ============================================================
-- Supermarket Product Availability System - Database Schema
-- ============================================================

-- Stores table
CREATE TABLE stores (
    id          SERIAL PRIMARY KEY,
    name        VARCHAR(255) NOT NULL,
    address     TEXT,
    latitude    DOUBLE PRECISION,
    longitude   DOUBLE PRECISION,
    city        VARCHAR(100),
    country     VARCHAR(100),
    created_at  TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

-- Products table
CREATE TABLE products (
    id              SERIAL PRIMARY KEY,
    name            VARCHAR(255) NOT NULL,
    barcode         VARCHAR(100) UNIQUE,
    category        VARCHAR(100),
    image_url       TEXT,
    is_active       BOOLEAN NOT NULL DEFAULT TRUE,   -- FALSE = hidden from main list
    deactivated_at  TIMESTAMPTZ,
    deactivated_by  INTEGER,                          -- user_id of admin who hid it (NULL = auto)
    created_at      TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

-- Users table (lightweight; auth handled externally)
CREATE TABLE users (
    id          SERIAL PRIMARY KEY,
    device_id   VARCHAR(255) UNIQUE NOT NULL,         -- anonymous device fingerprint
    role        VARCHAR(20) NOT NULL DEFAULT 'user',  -- 'user' | 'admin'
    created_at  TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

-- Votes table  (core crowdsourced data)
CREATE TABLE votes (
    id          BIGSERIAL PRIMARY KEY,
    product_id  INTEGER NOT NULL REFERENCES products(id) ON DELETE CASCADE,
    user_id     INTEGER NOT NULL REFERENCES users(id)   ON DELETE CASCADE,
    store_id    INTEGER NOT NULL REFERENCES stores(id)  ON DELETE CASCADE,
    vote        SMALLINT NOT NULL CHECK (vote IN (0, 1)),  -- 1 = YES available, 0 = NO
    voted_at    TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    vote_date   DATE        NOT NULL DEFAULT CURRENT_DATE, -- UTC date, stored explicitly

    -- One vote per user per product per store per calendar day
    CONSTRAINT uq_vote_daily UNIQUE (product_id, user_id, store_id, vote_date)
);

CREATE INDEX idx_votes_product_store ON votes (product_id, store_id);
CREATE INDEX idx_votes_voted_at      ON votes (voted_at DESC);

-- Aggregated availability snapshots (materialised daily by the pipeline)
CREATE TABLE availability_snapshots (
    id              BIGSERIAL PRIMARY KEY,
    product_id      INTEGER NOT NULL REFERENCES products(id) ON DELETE CASCADE,
    store_id        INTEGER NOT NULL REFERENCES stores(id)   ON DELETE CASCADE,
    snapshot_date   DATE NOT NULL,

    yes_count       INTEGER NOT NULL DEFAULT 0,
    no_count        INTEGER NOT NULL DEFAULT 0,
    total_votes     INTEGER NOT NULL DEFAULT 0,
    vote_ratio      DOUBLE PRECISION,                -- yes_count / total_votes

    -- Rule-based status
    rule_status     VARCHAR(20),                     -- 'AVAILABLE' | 'UNAVAILABLE' | 'UNKNOWN'

    -- ML model output
    ml_probability  DOUBLE PRECISION,                -- P(available)
    ml_status       VARCHAR(20),                     -- 'AVAILABLE' | 'UNAVAILABLE' | 'UNKNOWN'

    created_at      TIMESTAMPTZ NOT NULL DEFAULT NOW(),

    CONSTRAINT uq_snapshot UNIQUE (product_id, store_id, snapshot_date)
);

CREATE INDEX idx_snapshot_product_store ON availability_snapshots (product_id, store_id, snapshot_date DESC);

-- Admin audit log
CREATE TABLE admin_actions (
    id          BIGSERIAL PRIMARY KEY,
    admin_id    INTEGER NOT NULL REFERENCES users(id),
    action      VARCHAR(100) NOT NULL,               -- 'reactivate_product', 'deactivate_product'
    product_id  INTEGER REFERENCES products(id),
    store_id    INTEGER REFERENCES stores(id),
    notes       TEXT,
    created_at  TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

-- Convenience view: latest availability per product/store
CREATE OR REPLACE VIEW v_current_availability AS
SELECT DISTINCT ON (s.product_id, s.store_id)
    s.product_id,
    s.store_id,
    p.name          AS product_name,
    st.name         AS store_name,
    s.snapshot_date,
    s.vote_ratio,
    s.rule_status,
    s.ml_probability,
    s.ml_status,
    p.is_active
FROM   availability_snapshots s
JOIN   products p  ON p.id = s.product_id
JOIN   stores   st ON st.id = s.store_id
ORDER BY s.product_id, s.store_id, s.snapshot_date DESC;
