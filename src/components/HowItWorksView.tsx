import React, { useEffect, useState } from 'react';
import {
  Camera,
  Check,
  Code2,
  Copy,
  Database,
  HardDrive,
  Layers,
  Lock,
  MonitorSmartphone,
  Server,
  ShieldCheck,
  Smartphone,
  Sparkles,
} from 'lucide-react';
import type { AppLang, AppTab, AppTheme } from '../types';
import { POSTGRES_SCHEMA_TABLES, PRODUCTION_ENV_SPECS } from '../server/pureLogic';

export type GuideSection = 'playbook' | 'production';

interface HowItWorksViewProps {
  onNavigate: (tab: AppTab, preferredTheme?: AppTheme) => void;
  onOpenApiModal: () => void;
  lang?: AppLang;
  initialSection?: GuideSection;
}

const PSQL_BOOTSTRAP_SNIPPET = `# 1. Create PostgreSQL user & database (Ubuntu / Debian VPS)
sudo -u postgres psql <<'SQL'
CREATE USER shaadivastra WITH PASSWORD 'CHANGE_ME_STRONG_PASSWORD';
CREATE DATABASE shaadivastra OWNER shaadivastra;
GRANT ALL PRIVILEGES ON DATABASE shaadivastra TO shaadivastra;
SQL

# 2. Apply all 8 idempotent tables + indexes (or let server auto-init on boot)
PGPASSWORD='CHANGE_ME_STRONG_PASSWORD' psql -h 127.0.0.1 \\
  -U shaadivastra -d shaadivastra \\
  -f database/schema.postgres.sql`;

const ENV_BLUEPRINT_SNIPPET = `GEMINI_API_KEY=your_billing_enabled_gemini_api_key
AUTH_SESSION_SECRET=64_char_hex_generated_via_openssl_rand_hex_32
DATABASE_URL=postgresql://shaadivastra:CHANGE_ME_STRONG_PASSWORD@127.0.0.1:5432/shaadivastra
PGSSLMODE=
APP_URL=https://showroom.yourdomain.com
NODE_ENV=production
PORT=3000`;

const SYSTEMD_AND_BACKUP_SNIPPET = `# Build & verify connection ("database": "postgres")
npm ci && npm run build
npm start
curl -s http://127.0.0.1:3000/api/health

# Daily 3:00 AM compressed PostgreSQL backup (14-day retention)
0 3 * * * pg_dump -Fc shaadivastra > /var/backups/shaadivastra/db-$(date +\\%F).dump`;

const NGINX_SSE_SNIPPET = `# /etc/nginx/sites-available/shaadivastra (HTTPS via Certbot required for camera)
client_max_body_size 25M;

location ~ ^/api/v1/kiosk/.+/stream$ {
    proxy_pass http://127.0.0.1:3000;
    proxy_http_version 1.1;
    proxy_set_header Connection "";
    proxy_buffering off;
    proxy_cache off;
    proxy_read_timeout 3600s;
}`;

export const HowItWorksView: React.FC<HowItWorksViewProps> = ({
  onNavigate,
  onOpenApiModal,
  lang = 'en',
  initialSection = 'production',
}) => {
  const [activeSection, setActiveSection] = useState<GuideSection>(initialSection);
  const [copiedId, setCopiedId] = useState<string | null>(null);
  const isHi = lang === 'hi';

  useEffect(() => {
    setActiveSection(initialSection);
  }, [initialSection]);

  const handleCopy = async (id: string, text: string) => {
    try {
      await navigator.clipboard.writeText(text);
      setCopiedId(id);
      window.setTimeout(() => {
        setCopiedId((prev) => (prev === id ? null : prev));
      }, 1800);
    } catch {
      // Clipboard API unavailable in restricted contexts
    }
  };

  return (
    <div className="space-y-10">
      {/* Editorial Header + Section Switcher */}
      <section
        className="flex flex-col gap-5 border-b pb-6 lg:flex-row lg:items-end lg:justify-between"
        style={{ borderColor: 'var(--border)' }}
      >
        <div className="space-y-1.5">
          <p className="text-xs font-semibold tracking-wider" style={{ color: 'var(--gold)' }}>
            {isHi
              ? 'प्लेटफ़ॉर्म आर्किटेक्चर · PostgreSQL डेटाबेस व लाइव सर्वर गाइड'
              : 'Platform Architecture · PostgreSQL Database & Production Launch Guide'}
          </p>
          <h1
            className="font-display text-3xl font-semibold sm:text-5xl"
            style={{ color: 'var(--text-primary)', textWrap: 'balance' }}
          >
            {isHi
              ? 'ShaadiVastra को लाइव चलाने के लिए क्या-क्या लगेगा?'
              : 'How ShaadiVastra Works & Production Setup'}
          </h1>
          <p
            className="max-w-3xl text-sm leading-relaxed sm:text-base"
            style={{ color: 'var(--text-secondary)' }}
          >
            {isHi
              ? 'छोटी दुकान से लेकर बड़े वेडिंग शो-रूम तक: PostgreSQL 14+ डेटाबेस (8 टेबल्स), Gemini AI वर्चुअल ट्राई-ऑन, स्मार्ट कैशिंग और सर्वर सेटअप की पूरी जानकारी।'
              : 'Complete technical & showroom blueprint: dual-engine PostgreSQL 14+ database (8 tables), Gemini virtual drape engine, deterministic disk caching, and counter-to-kiosk hardware setup.'}
          </p>
        </div>

        <div
          className="inline-flex self-start border p-1 shrink-0"
          style={{ borderColor: 'var(--border)', backgroundColor: 'var(--bg-surface)' }}
          role="tablist"
          aria-label={isHi ? 'गाइड अनुभाग चुनें' : 'Select guide section'}
        >
          <button
            type="button"
            role="tab"
            aria-selected={activeSection === 'production'}
            onClick={() => setActiveSection('production')}
            className="inline-flex items-center gap-2 whitespace-nowrap px-4 py-2 text-xs font-semibold transition-colors"
            style={{
              backgroundColor: activeSection === 'production' ? 'var(--accent)' : 'transparent',
              color: activeSection === 'production' ? 'var(--accent-ink)' : 'var(--text-secondary)',
            }}
          >
            <Database className="h-3.5 w-3.5" />
            {isHi ? 'PostgreSQL व लाइव सेटअप' : 'Production & PostgreSQL DB'}
          </button>
          <button
            type="button"
            role="tab"
            aria-selected={activeSection === 'playbook'}
            onClick={() => setActiveSection('playbook')}
            className="inline-flex items-center gap-2 whitespace-nowrap px-4 py-2 text-xs font-semibold transition-colors"
            style={{
              backgroundColor: activeSection === 'playbook' ? 'var(--accent)' : 'transparent',
              color: activeSection === 'playbook' ? 'var(--accent-ink)' : 'var(--text-secondary)',
            }}
          >
            <Sparkles className="h-3.5 w-3.5" />
            {isHi ? 'शो-रूम वर्कफ़्लो व विभाग' : 'Showroom Workflow & Routes'}
          </button>
        </div>
      </section>

      {activeSection === 'production' ? (
        <div className="space-y-10">
          {/* 1. 4-Pillar "What You Need to Run Live" Overview */}
          <section className="space-y-4">
            <div className="space-y-1">
              <p className="text-xs font-semibold" style={{ color: 'var(--gold)' }}>
                {isHi ? '01. मुख्य आवश्यकताएँ · प्रोडक्शन चेकलिस्ट' : '01. Core Requirements · Production Checklist'}
              </p>
              <h2 className="font-display text-2xl font-semibold sm:text-3xl" style={{ color: 'var(--text-primary)' }}>
                {isHi ? 'सिस्टम चालू करने के लिए 4 मुख्य चीज़ें' : 'Four Essentials Required to Run Live'}
              </h2>
            </div>

            <div className="grid grid-cols-1 gap-5 md:grid-cols-2 lg:grid-cols-4">
              <div
                className="border p-5 space-y-2.5"
                style={{ borderColor: 'var(--border)', backgroundColor: 'var(--bg-surface)' }}
              >
                <div className="flex items-center justify-between">
                  <Database className="h-5 w-5" style={{ color: 'var(--accent)' }} />
                  <span className="font-mono-tabular text-xs" style={{ color: 'var(--gold)' }}>
                    PostgreSQL 14+
                  </span>
                </div>
                <h3 className="font-display text-xl font-semibold" style={{ color: 'var(--text-primary)' }}>
                  {isHi ? '1. PostgreSQL डेटाबेस' : '1. PostgreSQL Database'}
                </h3>
                <p className="text-xs leading-relaxed" style={{ color: 'var(--text-secondary)' }}>
                  {isHi
                    ? '.env में DATABASE_URL डालते ही ऐप अपने-आप PostgreSQL से जुड़ जाता है (pg पूल + 8 टेबल्स)। लोकल टेस्टिंग में बिना सेटअप SQLite फॉलबैक चलता है।'
                    : 'Setting DATABASE_URL in .env automatically switches the backend to PostgreSQL connection pooling across all 8 tables (with automatic SQLite fallback for offline/local testing).'}
                </p>
              </div>

              <div
                className="border p-5 space-y-2.5"
                style={{ borderColor: 'var(--border)', backgroundColor: 'var(--bg-surface)' }}
              >
                <div className="flex items-center justify-between">
                  <Sparkles className="h-5 w-5" style={{ color: 'var(--accent)' }} />
                  <span className="font-mono-tabular text-xs" style={{ color: 'var(--gold)' }}>
                    GEMINI_API_KEY
                  </span>
                </div>
                <h3 className="font-display text-xl font-semibold" style={{ color: 'var(--text-primary)' }}>
                  {isHi ? '2. Gemini AI Key व कैश' : '2. Gemini AI & Smart Cache'}
                </h3>
                <p className="text-xs leading-relaxed" style={{ color: 'var(--text-secondary)' }}>
                  {isHi
                    ? 'लाइव साड़ी ड्रेपिंग (gemini-3.1-flash-lite-image) और स्टाइलिस्ट के लिए बिलिंग-इनेबल्ड API Key। मॉडल+कैटलॉग ट्राई-ऑन data/tryon-cache/ में सेव होकर दोबारा ₹0 खर्च लेते हैं।'
                    : 'Billing-enabled Gemini API key powers live saree/lehenga drape rendering & Hindi/English stylist notes. Repeat Studio Model + Catalog combinations serve instantly from data/tryon-cache/ at ₹0 cost.'}
                </p>
              </div>

              <div
                className="border p-5 space-y-2.5"
                style={{ borderColor: 'var(--border)', backgroundColor: 'var(--bg-surface)' }}
              >
                <div className="flex items-center justify-between">
                  <Server className="h-5 w-5" style={{ color: 'var(--accent)' }} />
                  <span className="font-mono-tabular text-xs" style={{ color: 'var(--gold)' }}>
                    2 vCPU · 4 GB RAM
                  </span>
                </div>
                <h3 className="font-display text-xl font-semibold" style={{ color: 'var(--text-primary)' }}>
                  {isHi ? '3. Linux VPS व HTTPS डोमेन' : '3. Linux VPS & HTTPS Domain'}
                </h3>
                <p className="text-xs leading-relaxed" style={{ color: 'var(--text-secondary)' }}>
                  {isHi
                    ? 'Ubuntu 22.04/24.04 VPS + Node.js 22 LTS + Nginx + फ्री Certbot SSL। मोबाइल/कियोस्क कैमरा चालू करने के लिए HTTPS डोमेन अनिवार्य है।'
                    : 'Ubuntu 22.04/24.04 VPS running Node.js 22 LTS behind Nginx + free Let’s Encrypt HTTPS (browser camera access on mobile & kiosk TVs strictly requires HTTPS).'}
                </p>
              </div>

              <div
                className="border p-5 space-y-2.5"
                style={{ borderColor: 'var(--border)', backgroundColor: 'var(--bg-surface)' }}
              >
                <div className="flex items-center justify-between">
                  <MonitorSmartphone className="h-5 w-5" style={{ color: 'var(--accent)' }} />
                  <span className="font-mono-tabular text-xs" style={{ color: 'var(--gold)' }}>
                    /counter · /kiosk
                  </span>
                </div>
                <h3 className="font-display text-xl font-semibold" style={{ color: 'var(--text-primary)' }}>
                  {isHi ? '4. दुकान का फोन या 9:16 TV' : '4. Counter Phone or 9:16 TV'}
                </h3>
                <p className="text-xs leading-relaxed" style={{ color: 'var(--text-secondary)' }}>
                  {isHi
                    ? 'छोटी दुकान में सिर्फ 1 स्मार्टफोन/टैबलेट (/counter) काफी है (₹0 अतिरिक्त खर्च)। बड़े शो-रूम में 43"–55" वर्टिकल TV (/kiosk) + स्टाफ फोन (/remote) लगाएँ।'
                    : 'Small boutiques start with 1 existing phone/tablet on /counter (₹0 extra hardware). Large showrooms mount a 43"–55" vertical TV on /kiosk paired via QR with staff phones.'}
                </p>
              </div>
            </div>
          </section>

          {/* 2. All 8 PostgreSQL Tables Reference */}
          <section className="space-y-4">
            <div className="flex flex-col gap-2 sm:flex-row sm:items-end sm:justify-between">
              <div className="space-y-1">
                <p className="text-xs font-semibold" style={{ color: 'var(--gold)' }}>
                  {isHi
                    ? '02. PostgreSQL डेटाबेस आर्किटेक्चर · database/schema.postgres.sql'
                    : '02. PostgreSQL Schema Architecture · database/schema.postgres.sql'}
                </p>
                <h2 className="font-display text-2xl font-semibold sm:text-3xl" style={{ color: 'var(--text-primary)' }}>
                  {isHi
                    ? 'प्रोडक्शन PostgreSQL के सभी 8 टेबल्स'
                    : 'All 8 Production PostgreSQL Tables'}
                </h2>
              </div>
              <p className="text-xs" style={{ color: 'var(--text-muted)' }}>
                {isHi
                  ? 'ऑटो-इनिट सुरक्षा · सर्वर बूट पर CREATE TABLE IF NOT EXISTS अपने-आप चलता है'
                  : 'Auto-init enabled · PostgresShowroomDatabase.init() creates missing tables on boot'}
              </p>
            </div>

            <div
              className="overflow-x-auto border"
              style={{ borderColor: 'var(--border)', backgroundColor: 'var(--bg-surface)' }}
            >
              <table className="w-full min-w-[760px] border-collapse text-left text-xs">
                <thead>
                  <tr
                    className="border-b"
                    style={{ borderColor: 'var(--border)', backgroundColor: 'var(--bg-elevated)' }}
                  >
                    <th className="px-4 py-3 font-semibold" style={{ color: 'var(--text-primary)' }}>
                      #
                    </th>
                    <th className="px-4 py-3 font-semibold" style={{ color: 'var(--text-primary)' }}>
                      {isHi ? 'टेबल नाम' : 'Table Name'}
                    </th>
                    <th className="px-4 py-3 font-semibold" style={{ color: 'var(--text-primary)' }}>
                      {isHi ? 'प्राइमरी की व मुख्य कॉलम' : 'Primary Key & Core Columns'}
                    </th>
                    <th className="px-4 py-3 font-semibold" style={{ color: 'var(--text-primary)' }}>
                      {isHi ? 'इंडेक्स व सुरक्षा लॉक' : 'Indexes & Concurrency Locks'}
                    </th>
                    <th className="px-4 py-3 font-semibold" style={{ color: 'var(--text-primary)' }}>
                      {isHi ? 'काम / उपयोग' : 'Showroom Purpose'}
                    </th>
                  </tr>
                </thead>
                <tbody>
                  {POSTGRES_SCHEMA_TABLES.map((tbl, idx) => (
                    <tr
                      key={tbl.tableName}
                      className="border-b last:border-b-0 align-top"
                      style={{ borderColor: 'var(--border)' }}
                    >
                      <td className="px-4 py-3 font-mono-tabular" style={{ color: 'var(--gold)' }}>
                        {String(idx + 1).padStart(2, '0')}
                      </td>
                      <td className="px-4 py-3 font-mono-tabular font-semibold whitespace-nowrap" style={{ color: 'var(--accent)' }}>
                        {tbl.tableName}
                      </td>
                      <td className="px-4 py-3 space-y-1">
                        <div className="font-mono-tabular font-medium" style={{ color: 'var(--text-primary)' }}>
                          PK: {tbl.primaryKey}
                        </div>
                        <div style={{ color: 'var(--text-secondary)' }}>{tbl.keyColumns}</div>
                      </td>
                      <td className="px-4 py-3 font-mono-tabular" style={{ color: 'var(--text-muted)' }}>
                        {tbl.indexesAndLocks}
                      </td>
                      <td className="px-4 py-3 leading-relaxed" style={{ color: 'var(--text-secondary)' }}>
                        {isHi ? tbl.purposeHi : tbl.purposeEn}
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          </section>

          {/* 3. Server Environment Variables (.env) Reference */}
          <section className="space-y-4">
            <div className="space-y-1">
              <p className="text-xs font-semibold" style={{ color: 'var(--gold)' }}>
                {isHi ? '03. सर्वर एनवायरनमेंट वेरिएबल्स · .env फ़ाइल' : '03. Server Environment Variables · .env Configuration'}
              </p>
              <h2 className="font-display text-2xl font-semibold sm:text-3xl" style={{ color: 'var(--text-primary)' }}>
                {isHi ? 'प्रोडक्शन .env कॉन्फ़िगरेशन' : 'Production .env Reference'}
              </h2>
            </div>

            <div className="grid grid-cols-1 gap-4 md:grid-cols-2 lg:grid-cols-3">
              {PRODUCTION_ENV_SPECS.map((env) => (
                <div
                  key={env.key}
                  className="border p-4 space-y-2"
                  style={{ borderColor: 'var(--border)', backgroundColor: 'var(--bg-surface)' }}
                >
                  <div className="flex items-center justify-between gap-2 text-xs">
                    <span className="font-mono-tabular font-semibold" style={{ color: 'var(--accent)' }}>
                      {env.key}
                    </span>
                    <span style={{ color: env.required ? 'var(--gold)' : 'var(--text-muted)' }}>
                      {env.required
                        ? isHi
                          ? 'अनिवार्य · Required'
                          : 'Required · Server .env'
                        : isHi
                          ? 'वैकल्पिक · Optional'
                          : 'Optional · Server .env'}
                    </span>
                  </div>
                  <p className="font-mono-tabular text-[11px] break-all" style={{ color: 'var(--text-primary)' }}>
                    {env.example}
                  </p>
                  <p className="text-xs leading-relaxed" style={{ color: 'var(--text-secondary)' }}>
                    {isHi ? env.purposeHi : env.purposeEn}
                  </p>
                </div>
              ))}
            </div>
          </section>

          {/* 4. Copy-Ready PostgreSQL, .env, Systemd & Nginx Commands */}
          <section className="space-y-4">
            <div className="space-y-1">
              <p className="text-xs font-semibold" style={{ color: 'var(--gold)' }}>
                {isHi ? '04. स्टेप-बाय-स्टेप सर्वर कमांड्स · DEPLOYMENT.md' : '04. Step-by-Step Deployment Commands · DEPLOYMENT.md'}
              </p>
              <h2 className="font-display text-2xl font-semibold sm:text-3xl" style={{ color: 'var(--text-primary)' }}>
                {isHi
                  ? 'PostgreSQL, Nginx SSE और बैकअप सेटअप कमांड्स'
                  : 'PostgreSQL Bootstrap, Nginx SSE & Daily Backup Snippets'}
              </h2>
            </div>

            <div className="grid grid-cols-1 gap-5 lg:grid-cols-2">
              {[
                {
                  id: 'psql',
                  title: isHi
                    ? 'A. PostgreSQL यूज़र, डेटाबेस और 8 टेबल्स बनाएँ'
                    : 'A. Create PostgreSQL User, Database & 8 Tables',
                  code: PSQL_BOOTSTRAP_SNIPPET,
                },
                {
                  id: 'env',
                  title: isHi
                    ? 'B. प्रोडक्शन .env फ़ाइल सेट करें (/opt/shaadivastra/.env)'
                    : 'B. Configure Production .env (/opt/shaadivastra/.env)',
                  code: ENV_BLUEPRINT_SNIPPET,
                },
                {
                  id: 'systemd',
                  title: isHi
                    ? 'C. बिल्ड, /api/health चेक और रोज़ाना pg_dump बैकअप'
                    : 'C. Build, /api/health Check & Daily pg_dump Backup',
                  code: SYSTEMD_AND_BACKUP_SNIPPET,
                },
                {
                  id: 'nginx',
                  title: isHi
                    ? 'D. Nginx 25MB फोटो अपलोड व 9:16 कियोस्क SSE स्ट्रीमिंग'
                    : 'D. Nginx 25MB Photo Upload & Unbuffered Kiosk SSE',
                  code: NGINX_SSE_SNIPPET,
                },
              ].map((block) => {
                const isCopied = copiedId === block.id;
                return (
                  <div
                    key={block.id}
                    className="flex flex-col justify-between border"
                    style={{ borderColor: 'var(--border)', backgroundColor: 'var(--bg-surface)' }}
                  >
                    <div
                      className="flex items-center justify-between gap-3 border-b px-4 py-3"
                      style={{ borderColor: 'var(--border)', backgroundColor: 'var(--bg-elevated)' }}
                    >
                      <h3 className="text-xs font-semibold" style={{ color: 'var(--text-primary)' }}>
                        {block.title}
                      </h3>
                      <button
                        type="button"
                        onClick={() => handleCopy(block.id, block.code)}
                        className="inline-flex items-center gap-1.5 whitespace-nowrap border px-2.5 py-1 text-[11px] font-semibold transition-colors"
                        style={{
                          borderColor: 'var(--border)',
                          backgroundColor: isCopied ? 'var(--accent)' : 'var(--bg-canvas)',
                          color: isCopied ? 'var(--accent-ink)' : 'var(--text-primary)',
                        }}
                      >
                        {isCopied ? <Check className="h-3 w-3" /> : <Copy className="h-3 w-3" />}
                        {isCopied ? (isHi ? 'कॉपी हो गया' : 'Copied') : isHi ? 'कॉपी करें' : 'Copy'}
                      </button>
                    </div>
                    <pre
                      className="overflow-x-auto p-4 font-mono-tabular text-[11px] leading-relaxed"
                      style={{ color: 'var(--text-primary)' }}
                    >
                      <code>{block.code}</code>
                    </pre>
                  </div>
                );
              })}
            </div>
          </section>

          {/* 5. Persistent Disk, First-Admin Bootstrap & DPDP Privacy Guarantees */}
          <section
            className="grid grid-cols-1 gap-6 border p-6 md:grid-cols-3"
            style={{ borderColor: 'var(--border)', backgroundColor: 'var(--bg-elevated)' }}
          >
            <div className="space-y-1.5">
              <p
                className="flex items-center gap-2 text-xs font-semibold"
                style={{ color: 'var(--text-primary)' }}
              >
                <HardDrive className="h-4 w-4" style={{ color: 'var(--gold)' }} />
                {isHi ? 'पर्सिस्टेंट डिस्क फ़ोल्डर' : 'Persistent Storage Directories'}
              </p>
              <p className="text-xs leading-relaxed" style={{ color: 'var(--text-secondary)' }}>
                {isHi
                  ? 'डिप्लॉयमेंट के दौरान data/uploads/ (काउंटर साड़ी फोटो) और data/tryon-cache/ (SHA-256 AI ट्राई-ऑन कैश) को सुरक्षित रखें ताकि दोबारा API खर्च न लगे।'
                  : 'Keep data/uploads/ (counter saree uploads) and data/tryon-cache/ (deterministic Studio Model + SKU renders) mounted on persistent storage across deploys.'}
              </p>
            </div>

            <div className="space-y-1.5">
              <p
                className="flex items-center gap-2 text-xs font-semibold"
                style={{ color: 'var(--text-primary)' }}
              >
                <Lock className="h-4 w-4" style={{ color: 'var(--gold)' }} />
                {isHi ? 'पहला अकाउंट = शो-रूम मालिक (Admin)' : 'Zero Default Passwords · First User = Admin'}
              </p>
              <p className="text-xs leading-relaxed" style={{ color: 'var(--text-secondary)' }}>
                {isHi
                  ? 'कोई डिफ़ॉल्ट पासवर्ड नहीं है। सर्वर लाइव होने के बाद सबसे पहले /admin खोलकर अपना Login ID बनाएँ — PostgreSQL लॉक उसे अपने-आप Owner Admin बना देगा।'
                  : 'No hardcoded credentials ship in code. Visit /admin immediately after launch to register your first Login ID — PostgreSQL advisory locking promotes it to Owner Admin.'}
              </p>
            </div>

            <div className="space-y-1.5">
              <p
                className="flex items-center gap-2 text-xs font-semibold"
                style={{ color: 'var(--text-primary)' }}
              >
                <ShieldCheck className="h-4 w-4" style={{ color: 'var(--gold)' }} />
                {isHi ? 'ग्राहक फोटो प्राइवेसी (DPDP सुरक्षित)' : 'Customer Photo Privacy (DPDP Compliant)'}
              </p>
              <p className="text-xs leading-relaxed" style={{ color: 'var(--text-secondary)' }}>
                {isHi
                  ? 'ग्राहक की सेल्फी या फुल-बॉडी फोटो कभी भी PostgreSQL या पब्लिक कैश में सेव नहीं होती। कियोस्क पर 1-टैप "अगला ग्राहक" बटन तुरंत फोटो हटा देता है।'
                  : 'Private customer photos are never persisted in PostgreSQL or shared try-on cache. Kiosk sessions auto-expire and wipe cleanly in one tap.'}
              </p>
            </div>
          </section>
        </div>
      ) : (
        <div className="space-y-10">
          {/* 3-Step Visual Workflow */}
          <section className="grid grid-cols-1 gap-6 md:grid-cols-3">
            <div
              className="border p-6 space-y-3"
              style={{ borderColor: 'var(--border)', backgroundColor: 'var(--bg-surface)' }}
            >
              <Camera className="h-6 w-6" style={{ color: 'var(--accent)' }} />
              <p className="font-mono-tabular text-xs font-semibold" style={{ color: 'var(--gold)' }}>
                {isHi ? '01 · फोटो लें या बॉडी-ट्विन चुनें' : '01 · Capture or Body Twin'}
              </p>
              <h2 className="font-display text-2xl font-semibold" style={{ color: 'var(--text-primary)' }}>
                {isHi ? 'असली भारतीय कद-काठी' : 'Real Indian Proportions'}
              </h2>
              <p className="text-sm leading-relaxed" style={{ color: 'var(--text-secondary)' }}>
                {isHi
                  ? 'ग्राहक अपनी फुल-बॉडी फोटो खींचें या 15 भारतीय मॉडल्स (दुल्हन, दूल्हा, कर्वी XL, 50+ माता-पिता, 65+ दादा-दादी और बच्चे) में से चुनें।'
                  : 'Shoppers capture a full-body photo using our silhouette alignment guide or pick from 15 Indian models covering bridal, groom, curvy XL, 50+ parents, 65+ seniors, and kids.'}
              </p>
            </div>

            <div
              className="border p-6 space-y-3"
              style={{ borderColor: 'var(--border)', backgroundColor: 'var(--bg-surface)' }}
            >
              <Sparkles className="h-6 w-6" style={{ color: 'var(--accent)' }} />
              <p className="font-mono-tabular text-xs font-semibold" style={{ color: 'var(--gold)' }}>
                {isHi ? '02 · बिना तह खोले साड़ी पहनाएँ' : '02 · Unfold & Drape'}
              </p>
              <h2 className="font-display text-2xl font-semibold" style={{ color: 'var(--text-primary)' }}>
                {isHi ? 'क्षेत्रीय भारतीय ड्रेपिंग' : 'Regional Indian Styling'}
              </h2>
              <p className="text-sm leading-relaxed" style={{ color: 'var(--text-secondary)' }}>
                {isHi
                  ? 'कैटलॉग चुनें या काउंटर पर रखी बंद तह वाली साड़ी की फोटो लें। महँगी सिल्क साड़ी खोले बिना नीवी, गुजराती सीधा पल्लू, बंगाली या नौवारी ड्रेप में दिखाएँ।'
                  : 'Select catalog outfits or scan an unopened folded saree packet. Preview Nivi, Gujarati Seedha Pallu, Bengali Atpoure, Nauvari, or Open Pallu drapes without unfolding silk stock.'}
              </p>
            </div>

            <div
              className="border p-6 space-y-3"
              style={{ borderColor: 'var(--border)', backgroundColor: 'var(--bg-surface)' }}
            >
              <MonitorSmartphone className="h-6 w-6" style={{ color: 'var(--accent)' }} />
              <p className="font-mono-tabular text-xs font-semibold" style={{ color: 'var(--gold)' }}>
                {isHi ? '03 · तुलना, फ़ैमिली वोट व बुकिंग' : '03 · Compare & Convert'}
              </p>
              <h2 className="font-display text-2xl font-semibold" style={{ color: 'var(--text-primary)' }}>
                {isHi ? 'WhatsApp पर्ची व कियोस्क मिरर' : 'Smart Mirror & Family Poll'}
              </h2>
              <p className="text-sm leading-relaxed" style={{ color: 'var(--text-secondary)' }}>
                {isHi
                  ? 'Before/After स्लाइडर देखें, घर बैठे रिश्तेदारों को WhatsApp फ़ैमिली वोट लिंक भेजें, और खरीद / 3-दिन वेडिंग रेंटल / सिलाई की बुकिंग सेव करें।'
                  : 'Inspect Before/After drape fidelity, share live WhatsApp Family Vote shortlists, and confirm Buy, 3-Day Wedding Rental, or Masterji Custom Stitching orders.'}
              </p>
            </div>
          </section>

          {/* Dedicated Showroom Department Routes */}
          <section className="space-y-4">
            <div>
              <p className="text-xs font-semibold" style={{ color: 'var(--gold)' }}>
                {isHi ? 'एक ही रॉयल थीम · अलग-अलग शो-रूम विभाग' : 'Unified Royal Palette · Dedicated Showroom Routes'}
              </p>
              <h2 className="font-display text-3xl font-semibold" style={{ color: 'var(--text-primary)' }}>
                {isHi ? 'हर विभाग को खोलकर देखें' : 'Explore Each Showroom Experience'}
              </h2>
            </div>

            <div className="grid grid-cols-1 gap-5 md:grid-cols-2 lg:grid-cols-4">
              <div
                className="flex flex-col justify-between border p-5"
                style={{ borderColor: 'var(--border)', backgroundColor: 'var(--bg-surface)' }}
              >
                <div className="space-y-2">
                  <p className="font-mono-tabular text-xs" style={{ color: 'var(--gold)' }}>
                    /studio · /wedding
                  </p>
                  <h3 className="font-display text-xl font-semibold" style={{ color: 'var(--text-primary)' }}>
                    {isHi ? 'रॉयल शादी विभाग' : 'Royal Shaadi Atelier'}
                  </h3>
                  <p className="text-xs leading-relaxed" style={{ color: 'var(--text-secondary)' }}>
                    {isHi
                      ? 'दुल्हन के लहंगे, कांजीवरम, बनारसी सिल्क और दूल्हे की शेरवानी व जोधपुरी सूट।'
                      : 'Flagship bridal lehengas, Kanjeevaram & Banarasi silks, and groom sherwanis under golden mandap lighting.'}
                  </p>
                </div>
                <button
                  type="button"
                  onClick={() => onNavigate('studio', 'wedding')}
                  className="mt-4 w-full rounded-sm border px-3 py-2 text-xs font-semibold whitespace-nowrap"
                  style={{ borderColor: 'var(--accent)', color: 'var(--accent)' }}
                >
                  {isHi ? 'रॉयल शादी खोलें' : 'Open Royal Shaadi'}
                </button>
              </div>

              <div
                className="flex flex-col justify-between border p-5"
                style={{ borderColor: 'var(--border)', backgroundColor: 'var(--bg-surface)' }}
              >
                <div className="space-y-2">
                  <p className="font-mono-tabular text-xs" style={{ color: 'var(--gold)' }}>
                    /daily · /family
                  </p>
                  <h3 className="font-display text-xl font-semibold" style={{ color: 'var(--text-primary)' }}>
                    {isHi ? 'डेली, फॉर्मल व परिवार' : 'Daily, Formal & Family'}
                  </h3>
                  <p className="text-xs leading-relaxed" style={{ color: 'var(--text-secondary)' }}>
                    {isHi
                      ? 'कुर्ती, कॉटन साड़ी, ऑफिस शर्ट-ट्राउज़र, टू-पीस सूट, बुज़ुर्गों और बच्चों के अलग-अलग विभाग।'
                      : 'Dedicated departments for daily kurtis, office shirts & suits (/daily) plus 50+ parents, seniors & kids (/family).'}
                  </p>
                </div>
                <button
                  type="button"
                  onClick={() => onNavigate('studio', 'general')}
                  className="mt-4 w-full rounded-sm border px-3 py-2 text-xs font-semibold whitespace-nowrap"
                  style={{ borderColor: 'var(--accent)', color: 'var(--accent)' }}
                >
                  {isHi ? 'डेली व फॉर्मल खोलें' : 'Open Daily & Formal'}
                </button>
              </div>

              <div
                className="flex flex-col justify-between border p-5"
                style={{ borderColor: 'var(--border)', backgroundColor: 'var(--bg-surface)' }}
              >
                <div className="space-y-2">
                  <p className="font-mono-tabular text-xs" style={{ color: 'var(--gold)' }}>
                    /kiosk · /counter
                  </p>
                  <h3 className="font-display text-xl font-semibold" style={{ color: 'var(--text-primary)' }}>
                    {isHi ? '9:16 कियोस्क TV व काउंटर' : '9:16 Kiosk TV & Counter'}
                  </h3>
                  <p className="text-xs leading-relaxed" style={{ color: 'var(--text-secondary)' }}>
                    {isHi
                      ? 'बड़े शो-रूम के लिए वर्टिकल स्मार्ट मिरर TV (/kiosk) और छोटी दुकान के लिए 3-टैप काउंटर मोड (/counter)।'
                      : 'Vertical smart mirror TV with QR pairing (/kiosk) and 3-tap folded saree scanner for busy shop counters (/counter).'}
                  </p>
                </div>
                <button
                  type="button"
                  onClick={() => onNavigate('kiosk')}
                  className="mt-4 w-full rounded-sm border px-3 py-2 text-xs font-semibold whitespace-nowrap"
                  style={{ borderColor: 'var(--accent)', color: 'var(--accent)' }}
                >
                  {isHi ? 'कियोस्क मिरर चलाएँ' : 'Launch Kiosk Mirror'}
                </button>
              </div>

              <div
                className="flex flex-col justify-between border p-5"
                style={{ borderColor: 'var(--border)', backgroundColor: 'var(--bg-surface)' }}
              >
                <div className="space-y-2">
                  <p className="font-mono-tabular text-xs" style={{ color: 'var(--gold)' }}>
                    /api/v1/tryon
                  </p>
                  <h3 className="font-display text-xl font-semibold" style={{ color: 'var(--text-primary)' }}>
                    {isHi ? 'पार्टनर व काउंटर API' : 'Partner & Counter API'}
                  </h3>
                  <p className="text-xs leading-relaxed" style={{ color: 'var(--text-secondary)' }}>
                    {isHi
                      ? 'अपनी मौजूदा ई-कॉमर्स वेबसाइट या बिलिंग काउंटर को REST व SSE API से जोड़ें।'
                      : 'Connect existing e-commerce storefronts, POS inventory counters, or custom showroom displays via REST & SSE endpoints.'}
                  </p>
                </div>
                <button
                  type="button"
                  onClick={onOpenApiModal}
                  className="mt-4 inline-flex w-full items-center justify-center gap-1.5 rounded-sm px-3 py-2 text-xs font-semibold whitespace-nowrap"
                  style={{ backgroundColor: 'var(--accent)', color: 'var(--accent-ink)' }}
                >
                  <Code2 className="h-3.5 w-3.5" />
                  {isHi ? 'API डॉक्स देखें' : 'View API Docs'}
                </button>
              </div>
            </div>
          </section>

          {/* Showroom Hardware & Privacy Checklist */}
          <section
            className="grid grid-cols-1 gap-6 border p-6 md:grid-cols-3"
            style={{ borderColor: 'var(--border)', backgroundColor: 'var(--bg-elevated)' }}
          >
            <div className="space-y-1.5">
              <p
                className="flex items-center gap-2 text-xs font-semibold"
                style={{ color: 'var(--text-primary)' }}
              >
                <Layers className="h-4 w-4" style={{ color: 'var(--gold)' }} />
                {isHi ? 'कियोस्क TV हार्डवेयर' : 'Recommended Kiosk Hardware'}
              </p>
              <p className="text-xs leading-relaxed" style={{ color: 'var(--text-secondary)' }}>
                {isHi
                  ? '43"–55" वर्टिकल कमर्शियल TV (₹28k–₹45k) + Mini-PC / Android Box (Chrome Kiosk Mode) + चेस्ट हाइट पर 1080p वेबकैम।'
                  : '43"–55" vertical commercial TV (₹28k–₹45k) + Mini-PC running Chrome in kiosk mode + 1080p webcam mounted at chest height.'}
              </p>
            </div>
            <div className="space-y-1.5">
              <p
                className="flex items-center gap-2 text-xs font-semibold"
                style={{ color: 'var(--text-primary)' }}
              >
                <Smartphone className="h-4 w-4" style={{ color: 'var(--gold)' }} />
                {isHi ? 'ज़ीरो-हार्डवेयर सेल्समैन रिमोट' : 'Zero-Hardware Salesman Remote'}
              </p>
              <p className="text-xs leading-relaxed" style={{ color: 'var(--text-secondary)' }}>
                {isHi
                  ? 'किसी भी स्टाफ के फोन से 2 सेकंड में QR कोड स्कैन करें — बिना कोई ऐप डाउनलोड किए ग्राहक फोटो व साड़ी TV पर बदलें।'
                  : 'Any staff smartphone pairs via QR code in 2 seconds — no app store install required to control customer capture and saree switching.'}
              </p>
            </div>
            <div className="space-y-1.5">
              <p
                className="flex items-center gap-2 text-xs font-semibold"
                style={{ color: 'var(--text-primary)' }}
              >
                <ShieldCheck className="h-4 w-4" style={{ color: 'var(--gold)' }} />
                {isHi ? 'भारतीय परिवार प्राइवेसी स्टैंडर्ड' : 'Indian Family Privacy Standard'}
              </p>
              <p className="text-xs leading-relaxed" style={{ color: 'var(--text-secondary)' }}>
                {isHi
                  ? 'ग्राहकों की फोटो पब्लिक गैलरी में कभी सेव नहीं होती। हर सेशन अपने-आप एक्सपायर होता है और 1-टैप में डिलीट किया जा सकता है।'
                  : 'Guest photos are never stored in a public gallery. Every showroom session auto-expires and includes a visible one-tap Delete Photo control.'}
              </p>
            </div>
          </section>
        </div>
      )}
    </div>
  );
};
