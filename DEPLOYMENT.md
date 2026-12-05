# ShaadiVastra — Complete VPS Deployment & PostgreSQL Installation Guide

This guide walks through deploying **ShaadiVastra** (Virtual Try-On Studio, 9:16 Showroom Kiosk TV Mirror, Salesman Remote, and Database-Backed Showroom Admin) on your own Linux VPS (Ubuntu 22.04 / 24.04 LTS or Debian 12) connected to **your VPS PostgreSQL database**.

---

## 1. What You Need Before Starting

| Requirement | Recommendation | Why |
|---|---|---|
| **VPS Specs** | 2 vCPU · 2 GB RAM · 20 GB SSD (Ubuntu 22.04 / 24.04 LTS) | Runs Node.js + Vite build + PostgreSQL smoothly for multiple showrooms & concurrent kiosks |
| **PostgreSQL** | **PostgreSQL 14+** (already on your VPS) | Primary production database via `DATABASE_URL` (`pg` connection pool, parameterized SQL, advisory-locked admin bootstrap) |
| **Node.js** | **v20+ or v22 LTS** | Runs the Express server and React/Vite build (Node 22+ also supports local SQLite fallback when `DATABASE_URL` is unset) |
| **Domain Name** | e.g. `showroom.yourdomain.com` pointed to VPS IPv4 (`A` record) | Required for **HTTPS** (browser camera access on smartphones & kiosk TVs requires HTTPS) |
| **Gemini API Key** | Billing-enabled Google AI Studio / Gemini API key | Powers live Nano Banana (`gemini-3.1-flash-lite-image`) try-on & AI stylist |
| **Reverse Proxy** | Nginx + Certbot (Let's Encrypt) | Free SSL/TLS, `25M` upload limit for mobile photos, and unbuffered SSE streaming for Kiosk TVs |

---

## 2. Database & Standalone SQL Scripts

ShaadiVastra automatically selects **PostgreSQL** whenever `DATABASE_URL=postgresql://...` is set in `.env` (and falls back to local SQLite only if `DATABASE_URL` is blank).

- **PostgreSQL SQL Script**: **`database/schema.postgres.sql`** — complete, idempotent PostgreSQL 14+ schema with all **8 tables** (`users`, `sessions`, `store_config`, `custom_outfits`, `bookings`, `usage_events`, `family_polls`, `family_poll_votes`), foreign keys, `JSONB` shortlist storage, `CHECK` constraints, indexes, and the default `flagship` showroom row.
- **SQLite SQL Script (optional local/offline fallback)**: **`database/schema.sql`**.
- **Auto-init safety**: Even if you skip running the SQL file manually, `PostgresShowroomDatabase.init()` runs `CREATE TABLE IF NOT EXISTS` for all 8 tables automatically on startup.
- **Persistent Media & Cost-Saving Cache Folders**: Keep `data/uploads/` (counter saree & lookbook uploads served at `/uploads/*`) and `data/tryon-cache/` (deterministic SHA-256 cache for Studio Model + Catalog SKU try-ons so repeat renders cost ₹0) on persistent disk across deploys.
- **First Admin Account**: There are **no hardcoded default passwords**. After deployment, visit `https://showroom.yourdomain.com/admin` and create the very first Login ID — it atomically claims **Showroom Admin (Owner)** privileges inside a PostgreSQL advisory-locked transaction (`pg_advisory_xact_lock`).

---

## 3. Step-by-Step VPS Installation (Ubuntu 22.04 / 24.04 + PostgreSQL)

### Step 1 — Install Node.js 22 LTS, Nginx & Certbot

```bash
sudo apt-get update && sudo apt-get upgrade -y
sudo apt-get install -y curl git nginx certbot python3-certbot-nginx ufw

# Install Node.js 22 LTS
curl -fsSL https://deb.nodesource.com/setup_22.x | sudo -E bash -
sudo apt-get install -y nodejs

node -v
npm -v
psql --version
```

### Step 2 — Create the PostgreSQL User & Database on Your VPS

Replace `STRONG_DB_PASSWORD` with a strong generated password (`openssl rand -base64 24`):

```bash
sudo -u postgres psql <<'SQL'
CREATE USER shaadivastra WITH PASSWORD 'STRONG_DB_PASSWORD';
CREATE DATABASE shaadivastra OWNER shaadivastra;
GRANT ALL PRIVILEGES ON DATABASE shaadivastra TO shaadivastra;
SQL
```

### Step 3 — Create a Dedicated App User & Install the App

```bash
sudo useradd --system --create-home --shell /bin/bash shaadivastra
sudo mkdir -p /opt/shaadivastra
sudo chown -R shaadivastra:shaadivastra /opt/shaadivastra
```

Upload your repository (via `git clone` or `scp`/`rsync`) into `/opt/shaadivastra`, then switch to the `shaadivastra` user:

```bash
sudo -u shaadivastra -i
cd /opt/shaadivastra

# Install dependencies cleanly
npm ci
```

### Step 4 — Apply the PostgreSQL Schema Script (`database/schema.postgres.sql`)

```bash
PGPASSWORD='STRONG_DB_PASSWORD' psql -h 127.0.0.1 -U shaadivastra -d shaadivastra -f /opt/shaadivastra/database/schema.postgres.sql
```

Verify all 8 tables (`users`, `sessions`, `store_config`, `custom_outfits`, `bookings`, `usage_events`, `family_polls`, `family_poll_votes`) were created:

```bash
PGPASSWORD='STRONG_DB_PASSWORD' psql -h 127.0.0.1 -U shaadivastra -d shaadivastra -c "\dt"
```

### Step 5 — Configure Production Environment Variables (`.env`)

```bash
cp .env.example .env
chmod 600 .env
openssl rand -hex 32
```

Edit `.env` (`nano .env`):

```ini
GEMINI_API_KEY=your_real_gemini_api_key_here
AUTH_SESSION_SECRET=paste_64_char_hex_from_openssl_here
DATABASE_URL=postgresql://shaadivastra:STRONG_DB_PASSWORD@127.0.0.1:5432/shaadivastra
PGSSLMODE=
APP_URL=https://showroom.yourdomain.com
NODE_ENV=production
PORT=3000
```

> **Note**: If your PostgreSQL password contains special URL characters (`@`, `/`, `#`, `%`, `?`), URL-encode them in `DATABASE_URL`. For a remote managed PostgreSQL host requiring TLS, set `PGSSLMODE=require`.

### Step 6 — Run Tests & Build Production Bundle

```bash
npm run test
npm run lint
npm run build
```

Exit the `shaadivastra` shell (`exit`) back to your sudo user.

---

## 4. Run 24/7 with `systemd` (Recommended)

Create `/etc/systemd/system/shaadivastra.service`:

```ini
[Unit]
Description=ShaadiVastra Virtual Try-On & Showroom Kiosk Server
After=network.target postgresql.service
Wants=postgresql.service

[Service]
Type=simple
User=shaadivastra
Group=shaadivastra
WorkingDirectory=/opt/shaadivastra
EnvironmentFile=/opt/shaadivastra/.env
ExecStart=/usr/bin/npm start
Restart=on-failure
RestartSec=5
StandardOutput=journal
StandardError=journal

# Process hardening
NoNewPrivileges=true
PrivateTmp=true

[Install]
WantedBy=multi-user.target
```

Enable and start the service:

```bash
sudo systemctl daemon-reload
sudo systemctl enable --now shaadivastra
sudo systemctl status shaadivastra
```

Verify the server connected to PostgreSQL:

```bash
curl -s http://127.0.0.1:3000/api/health
# Expected: {"status":"ok","app":"ShaadiVastra","database":"postgres","geminiConfigured":true,...}
```

*(Alternative: if you prefer **PM2**, run `sudo npm i -g pm2`, then as `shaadivastra`: `pm2 start "npm start" --name shaadivastra --cwd /opt/shaadivastra && pm2 save`.)*

---

## 5. Configure Nginx Reverse Proxy + HTTPS (Camera & Kiosk SSE Ready)

Create `/etc/nginx/sites-available/shaadivastra`:

```nginx
server {
    listen 80;
    server_name showroom.yourdomain.com;

    # Required for guest portrait & folded saree counter uploads
    client_max_body_size 25M;

    # Real-time 9:16 Kiosk TV Server-Sent Events (SSE) — MUST disable buffering
    location ~ ^/api/v1/kiosk/.+/stream$ {
        proxy_pass http://127.0.0.1:3000;
        proxy_http_version 1.1;
        proxy_set_header Host $host;
        proxy_set_header X-Real-IP $remote_addr;
        proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
        proxy_set_header X-Forwarded-Proto $scheme;
        proxy_set_header Connection "";
        proxy_buffering off;
        proxy_cache off;
        chunked_transfer_encoding off;
        proxy_read_timeout 3600s;
    }

    # Main app & REST APIs (generous timeout for AI try-on generation)
    location / {
        proxy_pass http://127.0.0.1:3000;
        proxy_http_version 1.1;
        proxy_set_header Host $host;
        proxy_set_header X-Real-IP $remote_addr;
        proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
        proxy_set_header X-Forwarded-Proto $scheme;
        proxy_read_timeout 120s;
    }
}
```

Enable the site, lock down the firewall, and issue free Let's Encrypt HTTPS:

```bash
sudo ln -sf /etc/nginx/sites-available/shaadivastra /etc/nginx/sites-enabled/shaadivastra
sudo rm -f /etc/nginx/sites-enabled/default
sudo nginx -t && sudo systemctl reload nginx

# Allow only SSH, HTTP, and HTTPS (keep ports 3000 and 5432 private to localhost)
sudo ufw allow OpenSSH
sudo ufw allow 'Nginx Full'
sudo ufw --force enable

# Issue & auto-renew HTTPS certificate
sudo certbot --nginx -d showroom.yourdomain.com
```

---

## 6. Post-Install Setup Checklist & Showroom Routes

1. **Claim Showroom Admin**: Visit `https://showroom.yourdomain.com/admin` immediately after deployment and create your owner Login ID & password.
2. **Customize White-Label Branding**: Inside `/admin` -> **White-Label Branding**, set your Showroom Brand Name, City, WhatsApp Business number, Default Showroom Department (`Royal Shaadi`, `Daily & Formal`, or `Family & Kids`), Watermark Ribbon, and Monthly Quota.
3. **Add Staff Accounts**: Have sales counter staff register their own Login IDs at `/admin`, then promote managers inside **Team & Accounts** if needed.
4. **Open Dedicated Showroom Entry Routes**:
   - `/studio` (or `/wedding`) — **Royal Shaadi** bridal & groom flagship studio
   - `/daily` — **Daily & Formal** kurtis, cotton sarees, office shirts & suits
   - `/family` — **Family & Kids** 50+ parents, 65+ Dada/Dadi & kids ethnic wear
   - `/counter` — **Dukaan Counter Mode** (3-tap folded saree / thaan scanner + Digital WhatsApp Parchi)
   - `/kiosk` — **9:16 Showroom Kiosk TV** (`chromium-browser --kiosk https://showroom.yourdomain.com/kiosk`) paired via QR with `/remote`
   - `/vote/:pollId` — **WhatsApp Family Vote** live shortlist voting link for relatives
   - `/setup` (or `/how-it-works`) — **In-App Production & PostgreSQL Setup Blueprint**

---

## 7. Automated Daily PostgreSQL Backups (`pg_dump`)

```bash
sudo mkdir -p /var/backups/shaadivastra
sudo chown postgres:postgres /var/backups/shaadivastra
```

Add a daily 3:00 AM cron job (`sudo crontab -u postgres -e`):

```cron
0 3 * * * pg_dump -Fc shaadivastra > /var/backups/shaadivastra/shaadivastra-$(date +\%F).dump && find /var/backups/shaadivastra -name "*.dump" -mtime +14 -delete
```

To restore a backup anytime:

```bash
sudo -u postgres pg_restore --clean --if-exists -d shaadivastra /var/backups/shaadivastra/shaadivastra-YYYY-MM-DD.dump
```

---

## 8. Updating the App on Your VPS

```bash
sudo -u shaadivastra bash -lc '
  cd /opt/shaadivastra &&
  git pull &&
  npm ci &&
  npm run build
'
sudo systemctl restart shaadivastra
```

---

## 9. Common Troubleshooting

| Symptom | Cause & Fix |
|---|---|
| `/api/health` shows `"database":"sqlite"` instead of `"postgres"` | Check `DATABASE_URL` in `/opt/shaadivastra/.env` starts with `postgresql://` and restart `shaadivastra`. |
| `password authentication failed for user "shaadivastra"` | Verify the DB password matches `CREATE USER` and URL-encode special characters in `DATABASE_URL`. |
| Camera button blocked on mobile/kiosk | Browser requires **HTTPS** for `getUserMedia`. Ensure Certbot SSL is active and visit `https://`. |
| Kiosk TV doesn't receive instant updates from Remote | Nginx is buffering SSE. Confirm `proxy_buffering off;` is set on `/api/v1/kiosk/.+/stream`. |
| `413 Request Entity Too Large` on photo upload | Confirm `client_max_body_size 25M;` in Nginx and reload Nginx. |
| Users logged out after server restart | Set a fixed 64-char hex `AUTH_SESSION_SECRET` in `.env` and restart `shaadivastra`. |
