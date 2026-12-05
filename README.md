# ShaadiVastra — Indian Virtual Try-On Studio & Showroom Kiosk Platform

**ShaadiVastra** is a full-stack Indian ethnic and bridal virtual try-on platform built for **mobile shoppers**, **saree & bridal showrooms (vertical 9:16 Smart Mirror TVs)**, and **e-commerce partners**.

---

## How It Works

ShaadiVastra runs on **one unified try-on engine and shared catalog**, exposed through **three specialized showroom experiences**:

### 1. Shopper Virtual Try-On Studio (`/`, `/wedding`, `/daily`)
- **Step 1 — Guest or Authentic Indian Model**: Shoppers either take a live full-body photo using the built-in camera silhouette guide (with a 3-second hands-free timer), upload a photo, or choose from **15 authentic Indian full-body studio models** across **Women (S–XL)**, **Men (38–44 broad build)**, **50+ Parents & 65+ Seniors (Dada/Dadi)**, and **Kids (8–11 yrs)**.
- **Step 2 — Outfit or Folded Counter Fabric**: Select from 28 Indian couture & daily pieces (Kanjeevaram & Banarasi sarees, bridal lehengas, sherwanis, bandhgalas, daily kurtis, kids wear, and unopened folded counter packets) or scan/add a live showroom SKU.
- **Step 3 — Regional Indian Drape & Tailoring**: Choose regional saree drapes (**Classic Nivi**, **Gujarati Seedha Pallu**, **Bengali Atpoure**, **Maharashtrian Nauvari**, **Open Floating Pallu**), blouse styling, unstitched salwar silhouettes, or fit scope (`Full Ensemble`, `Top Only`, `Bottom Only`).
- **Virtual Showroom Mirror**: Renders identity-preserving try-on via server-side **Gemini Nano Banana (`gemini-3.1-flash-lite-image`)**, with an interactive Before/After wipe slider, 3-look side-by-side comparison, Lookbook saving, HD download, QR mobile handoff, and an optional **Gemini 4 Hydrogen** Master Stylist (English & Hindi).

### 2. Showroom Kiosk TV Smart Mirror (`/kiosk`) + Salesman Remote (`/remote`)
- Mount any **43"–55" vertical (9:16) TV or Smart Mirror** in a saree or bridal showroom and open `/kiosk` in fullscreen browser mode.
- The TV automatically creates a live session (`POST /api/v1/kiosk/sessions`), opens a real-time Server-Sent Events stream (`GET /api/v1/kiosk/sessions/:code/stream`), and displays a **4-digit pairing code + QR code**.
- A counter salesman scans the QR on their smartphone (`/remote?pair=XXXX`), snaps the customer or picks a body twin, selects a saree or counter packet, and pushes previews or live try-on renders straight onto the showroom TV.
- **Showroom Privacy**: Guest photos remain ephemeral in session memory and wipe immediately on **Next Customer (Wipe Photo)** or after the 15-minute auto-expiry timer.

### 3. Multi-Theme & Bilingual Architecture
- **Royal Shaadi (`wedding`)** — Warm silk ivory, sindoor burgundy, and antique zari gold for bridal & wedding boutiques (`/wedding`).
- **General Showroom (`general`)** — Clean gallery alabaster and indigo slate for everyday ethnic & officewear (`/daily`).
- **Kiosk Mirror (`mirror`)** — High-contrast obsidian velvet & champagne gold engineered for vertical showroom TV lighting (`/kiosk`).
- Full **English / हिंदी** bilingual toggle across navigation, studio workflows, models, and saree drapes.

### 4. Database-Backed Login IDs, Showroom Admin (`/admin`) & Commercial Finishing
- **Database-Backed Login ID & Password Auth (SQLite `node:sqlite`)**: Shoppers, staff, and showroom owners create their own custom Login ID & password (`POST /api/v1/auth/register`) and sign in directly without third-party Google sign-in. Passwords are salted and hashed server-side using `scrypt`, with HMAC-SHA256 signed Bearer sessions and server-side revocation on sign-out. The first Login ID registered automatically receives **Showroom Admin (Owner)** privileges; additional accounts default to **Member** and can be promoted inside **Team & Accounts**.
- **White-Label Branding**: Showroom Admins customize Showroom Name, City, WhatsApp Business number, Default Theme, Shared Photo Watermark Ribbon, and Monthly Try-On Quota — propagating live across the Navbar, 9:16 Kiosk TV Mirror, WhatsApp links, and downloaded HD portraits.
- **Counter SKU Persistence & Lead Export**: Upload compressed (`<210KB`) folded saree packets directly into SQLite, manage Buy / 3-Day Rent / Stitch booking statuses with owner PII isolation, and export formula-safe CSV lead sheets.
- **DPDP Act Privacy & Indian Network Reliability**: Explicit guest photo consent gate before camera capture or upload, automatic on-device canvas JPEG compression, 1-tap WhatsApp family share, server-side sliding-window rate guardrails, and automatic transient Gemini retry.

---

## Architecture Overview

```text
├── server.ts                       # Express full-stack server (port 3000) + auth/rate limits + Vite middleware
├── data/shaadivastra.db            # Local SQLite database (users, sessions, store_config, custom_outfits, bookings, usage_events)
├── src/
│   ├── App.tsx                     # Clean multi-route shell, auth state, theme switcher, EN/HI state
│   ├── lib/apiClient.ts            # Typed REST API client keeping Bearer tokens strictly in JS memory
│   ├── utils/imageTools.ts         # Client-side JPEG compression & showroom watermark compositor
│   ├── data/catalog.ts             # 15 authentic Indian models + 28 couture/daily/packet SKUs
│   ├── i18n/translations.ts        # Complete English & Hindi translations
│   ├── server/
│   │   ├── auth.ts                 # scrypt password hashing + timingSafeEqual + HMAC-SHA256 session tokens
│   │   ├── db.ts                   # SQLite ShowroomDatabase repository with parameterized queries & role guards
│   │   ├── db.test.ts              # Deterministic SQLite auth, role, SKU & booking isolation unit tests
│   │   ├── pureLogic.ts            # Pure logic (filters, drapes, 7-day rental guard, CSV, WhatsApp, rate limiter)
│   │   ├── pureLogic.test.ts       # Deterministic node:test unit tests
│   │   ├── tryonService.ts         # Server-side @google/genai Nano Banana & Gemini 4 Hydrogen + retry
│   │   └── kioskStore.ts           # Real-time 4-digit Kiosk TV pairing & SSE broadcast store
│   └── components/
│       ├── Navbar.tsx              # 3-zone responsive navigation with live white-label store brand
│       ├── StudioView.tsx          # Unified Try-On Studio + DPDP consent + WhatsApp & watermarked download
│       ├── CatalogView.tsx         # Buy / 3-Day Rent / Buy + Stitch catalog & reservation modal
│       ├── KioskTvView.tsx         # 9:16 Showroom Smart Mirror + Split Demo
│       ├── RemoteControllerView.tsx# Mobile Salesman Counter Controller
│       ├── LookbookView.tsx        # Saved looks, shortlist, and confirmed bookings
│       ├── AdminPortalView.tsx     # Login ID sign-in/register, Member Account, and 5-tab Showroom Admin Console
│       ├── HowItWorksView.tsx      # In-app interactive guide for showroom owners & buyers
│       ├── ErrorBoundary.tsx       # Showroom runtime error boundary
│       ├── CameraModal.tsx         # Full-body silhouette camera + DPDP consent + 3s timer
│       ├── CompareSlider.tsx       # Interactive Before/After comparison slider
│       ├── AddSkuModal.tsx         # Live showroom counter SKU uploader with compression
│       └── PartnerApiModal.tsx     # Showroom hardware & REST API guide
└── static/                         # Catalog photography & studio model portraits
```

---

## REST & Real-Time API Reference

| Endpoint | Method | Purpose |
|---|---|---|
| `/api/health` | `GET` | Health check & server status |
| `/api/v1/bootstrap` | `GET` | Initial public models, catalog, counter SKUs, branding & setup status |
| `/api/v1/auth/register` | `POST` | Create a custom Login ID & password (first user becomes Showroom Admin) |
| `/api/v1/auth/login` | `POST` | Authenticate with Login ID & password and issue a signed Bearer session token |
| `/api/v1/auth/logout` | `POST` | Revoke the active server-side session token |
| `/api/v1/admin/users` | `GET` / `PATCH` | List registered Login IDs and promote/demote showroom roles (Admin only) |
| `/api/v1/store` | `GET` / `PUT` | Read or update white-label showroom branding & monthly quota (Admin write) |
| `/api/v1/catalog` | `GET` | Filter catalog (`segment`, `gender`, `garmentType`, `onlyCounterPackets`, `search`) |
| `/api/v1/catalog/custom` | `POST` / `DELETE` | Persist or remove counter saree / unstitched SKUs in SQLite |
| `/api/v1/tryon` | `POST` | Run virtual try-on (JSON or `multipart/form-data`); logs anonymized usage events |
| `/api/v1/stylist` | `POST` | Personalized Indian styling advice (EN / HI) |
| `/api/v1/bookings` | `GET` / `POST` | Create Buy / 3-Day Rent / Stitch reservations; authenticated `GET` enforces owner/admin PII isolation |
| `/api/v1/analytics` | `GET` | Fetch showroom try-on metering events & quota totals (Admin only) |
| `/api/v1/kiosk/sessions` | `POST` | Create a Kiosk TV session with 4-digit code + QR data URL |
| `/api/v1/kiosk/sessions/:code/stream` | `GET` | Server-Sent Events (SSE) live stream for vertical TV mirror |
| `/api/v1/kiosk/sessions/:code/pair` | `POST` | Pair a salesman smartphone to a Kiosk TV |
| `/api/v1/kiosk/sessions/:code/update` | `POST` | Push guest/garment preview or status to Kiosk TV |
| `/api/v1/kiosk/sessions/:code/wipe` | `POST` | Immediate privacy wipe for next showroom customer |
| `/api/v1/qr?text=...` | `GET` | Generate local QR code data URL |

---

## Local Development & Verification

```bash
npm install
npm run test       # Run pure domain logic unit tests (node:test via tsx)
npm run lint       # Strict TypeScript check (tsc --noEmit)
npm run build      # Build production Vite bundle into dist/
npm run dev        # Start Express + Vite dev server on http://0.0.0.0:3000
```

Configure `GEMINI_API_KEY` (billing-enabled for `gemini-3.1-flash-lite-image`) in `.env` or **Settings > Secrets** to enable live virtual try-on renders and AI styling.

For self-hosted Ubuntu/Debian VPS deployment with **PostgreSQL** (`DATABASE_URL` + standalone SQL script at `database/schema.postgres.sql`), `systemd`, Nginx + Let's Encrypt HTTPS with Kiosk SSE support, and automated `pg_dump` backups, see **`DEPLOYMENT.md`**.
