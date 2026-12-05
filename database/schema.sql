-- ============================================================================
-- ShaadiVastra Showroom Platform — SQLite Database Schema
-- Compatible with Node.js built-in SQLite (node:sqlite, Node 22.13+) & sqlite3
--
-- NOTE: The server automatically creates these tables and the default flagship
-- showroom row on first boot if they do not exist. You can also run this file
-- manually on your VPS before starting the app:
--
--   mkdir -p data
--   sqlite3 data/shaadivastra.db < database/schema.sql
-- ============================================================================

PRAGMA journal_mode = WAL;
PRAGMA foreign_keys = ON;

-- 1. Registered User & Showroom Staff Accounts (DB-backed Login ID & scrypt hash)
CREATE TABLE IF NOT EXISTS users (
  id            TEXT PRIMARY KEY,
  login_id      TEXT NOT NULL UNIQUE,
  display_name  TEXT NOT NULL,
  password_hash TEXT NOT NULL,
  role          TEXT NOT NULL CHECK (role IN ('admin', 'member')),
  created_at    TEXT NOT NULL
);

CREATE INDEX IF NOT EXISTS idx_users_login_id ON users (login_id);
CREATE INDEX IF NOT EXISTS idx_users_role ON users (role);

-- 2. Active Server-Side Sessions (Bearer token validation & instant logout revocation)
CREATE TABLE IF NOT EXISTS sessions (
  id         TEXT PRIMARY KEY,
  user_id    TEXT NOT NULL,
  expires_at INTEGER NOT NULL,
  created_at TEXT NOT NULL,
  FOREIGN KEY (user_id) REFERENCES users (id) ON DELETE CASCADE
);

CREATE INDEX IF NOT EXISTS idx_sessions_user_id ON sessions (user_id);
CREATE INDEX IF NOT EXISTS idx_sessions_expires_at ON sessions (expires_at);

-- 3. White-Label Showroom Branding & Monthly Quota Configuration
CREATE TABLE IF NOT EXISTS store_config (
  id              TEXT PRIMARY KEY,
  store_name      TEXT NOT NULL,
  city            TEXT NOT NULL,
  whatsapp_number TEXT NOT NULL,
  default_theme   TEXT NOT NULL CHECK (default_theme IN ('wedding', 'general', 'mirror')),
  watermark_text  TEXT NOT NULL,
  monthly_quota   INTEGER NOT NULL,
  updated_at      TEXT NOT NULL
);

-- 4. Live Showroom Counter SKUs (Folded Sarees, Unstitched Fabrics, Boutique Pieces)
CREATE TABLE IF NOT EXISTS custom_outfits (
  id                   TEXT PRIMARY KEY,
  title                TEXT NOT NULL,
  designer             TEXT NOT NULL,
  garment_type         TEXT NOT NULL,
  gender               TEXT NOT NULL CHECK (gender IN ('Women', 'Men')),
  occasion             TEXT NOT NULL,
  shopping_segment     TEXT NOT NULL CHECK (shopping_segment IN ('wedding_couture', 'daily_wear')),
  garment_photo_type   TEXT NOT NULL,
  buy_price            INTEGER NOT NULL,
  rent_price           INTEGER NOT NULL,
  stitching_price      INTEGER NOT NULL,
  mrp                  INTEGER NOT NULL,
  deposit              INTEGER NOT NULL,
  fabric               TEXT NOT NULL,
  image_url            TEXT NOT NULL,
  recommended_model_id TEXT NOT NULL,
  created_by           TEXT,
  created_at           TEXT NOT NULL
);

CREATE INDEX IF NOT EXISTS idx_custom_outfits_created_at ON custom_outfits (created_at DESC);

-- 5. Showroom Reservations (Retail Buy, 3-Day Wedding Rental, Custom Stitch)
CREATE TABLE IF NOT EXISTS bookings (
  id            TEXT PRIMARY KEY,
  outfit_id     TEXT NOT NULL,
  outfit_title  TEXT NOT NULL,
  customer_name TEXT NOT NULL,
  phone         TEXT NOT NULL,
  mode          TEXT NOT NULL CHECK (mode IN ('buy', 'rent', 'stitch')),
  event_date    TEXT NOT NULL,
  size          TEXT NOT NULL,
  total_amount  INTEGER NOT NULL,
  status        TEXT NOT NULL CHECK (status IN ('pending', 'confirmed', 'completed', 'cancelled')),
  owner_user_id TEXT,
  created_at    TEXT NOT NULL
);

CREATE INDEX IF NOT EXISTS idx_bookings_owner_user_id ON bookings (owner_user_id);
CREATE INDEX IF NOT EXISTS idx_bookings_outfit_mode_date ON bookings (outfit_id, mode, event_date);
CREATE INDEX IF NOT EXISTS idx_bookings_created_at ON bookings (created_at DESC);

-- 6. Anonymized Try-On Metering & Drape Popularity Events (DPDP-safe: zero guest photos stored)
CREATE TABLE IF NOT EXISTS usage_events (
  id           TEXT PRIMARY KEY,
  outfit_id    TEXT NOT NULL,
  outfit_title TEXT NOT NULL,
  garment_type TEXT NOT NULL,
  drape_style  TEXT NOT NULL,
  source       TEXT NOT NULL CHECK (source IN ('studio', 'kiosk', 'remote')),
  month_key    TEXT NOT NULL,
  created_by   TEXT,
  created_at   TEXT NOT NULL
);

CREATE INDEX IF NOT EXISTS idx_usage_events_month_key ON usage_events (month_key);
CREATE INDEX IF NOT EXISTS idx_usage_events_created_at ON usage_events (created_at DESC);

-- 7. WhatsApp Family Vote Polls (Shortlisted looks shared with relatives for live voting)
CREATE TABLE IF NOT EXISTS family_polls (
  id               TEXT PRIMARY KEY,
  title            TEXT NOT NULL,
  occasion         TEXT NOT NULL,
  created_by_label TEXT NOT NULL,
  store_name       TEXT NOT NULL,
  options_json     TEXT NOT NULL,
  created_at       TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS family_poll_votes (
  id         TEXT PRIMARY KEY,
  poll_id    TEXT NOT NULL,
  option_id  TEXT NOT NULL,
  voter_name TEXT NOT NULL,
  relation   TEXT NOT NULL,
  comment    TEXT NOT NULL,
  created_at TEXT NOT NULL,
  FOREIGN KEY (poll_id) REFERENCES family_polls (id) ON DELETE CASCADE
);

CREATE INDEX IF NOT EXISTS idx_family_poll_votes_poll_id ON family_poll_votes (poll_id);

-- Default flagship showroom configuration (idempotent)
INSERT OR IGNORE INTO store_config (
  id,
  store_name,
  city,
  whatsapp_number,
  default_theme,
  watermark_text,
  monthly_quota,
  updated_at
) VALUES (
  'flagship',
  'ShaadiVastra',
  'Jaipur & Mumbai Flagship',
  '919876543210',
  'wedding',
  'ShaadiVastra Bridal & Saree Atelier',
  1000,
  strftime('%Y-%m-%dT%H:%M:%fZ', 'now')
);
