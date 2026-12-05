import crypto from 'node:crypto';
import { Pool } from 'pg';
import type {
  AppTheme,
  AuthUser,
  BookingInquiry,
  BookingStatus,
  FamilyPoll,
  FamilyPollOption,
  FamilyPollVote,
  GarmentPhotoType,
  OutfitItem,
  ShoppingSegment,
  StoreConfig,
  UsageEventRecord,
  UserRole,
} from '../types';
import {
  hashPassword,
  signSessionToken,
  validateLoginId,
  validatePassword,
  verifyPassword,
  verifySessionToken,
} from './auth';
import { DEFAULT_STORE_CONFIG } from './db';
import type { IShowroomDatabase } from './dbTypes';

const SESSION_TTL_MS = 7 * 24 * 60 * 60 * 1000; // 7 days
const FIRST_USER_LOCK_KEY = 7864201;

function toIsoString(value: unknown): string {
  if (value instanceof Date) return value.toISOString();
  if (typeof value === 'string') return value;
  return new Date().toISOString();
}

export class PostgresShowroomDatabase implements IShowroomDatabase {
  public readonly driver = 'postgres' as const;
  private readonly pool: Pool;

  constructor(connectionString: string) {
    const sslMode = (process.env.PGSSLMODE || '').toLowerCase();
    const useSsl =
      sslMode === 'require' ||
      sslMode === 'verify-full' ||
      connectionString.includes('sslmode=require');

    this.pool = new Pool({
      connectionString,
      max: Number(process.env.PG_POOL_MAX || 10),
      idleTimeoutMillis: 30_000,
      connectionTimeoutMillis: 10_000,
      ssl: useSsl
        ? { rejectUnauthorized: process.env.PGSSL_REJECT_UNAUTHORIZED !== 'false' }
        : undefined,
    });
  }

  async init(): Promise<void> {
    await this.pool.query(`
      CREATE TABLE IF NOT EXISTS users (
        id            TEXT PRIMARY KEY,
        login_id      TEXT NOT NULL UNIQUE,
        display_name  TEXT NOT NULL,
        password_hash TEXT NOT NULL,
        role          TEXT NOT NULL CHECK (role IN ('admin', 'member')),
        created_at    TIMESTAMPTZ NOT NULL DEFAULT NOW()
      );
      CREATE INDEX IF NOT EXISTS idx_users_login_id ON users (login_id);
      CREATE INDEX IF NOT EXISTS idx_users_role ON users (role);

      CREATE TABLE IF NOT EXISTS sessions (
        id         TEXT PRIMARY KEY,
        user_id    TEXT NOT NULL REFERENCES users (id) ON DELETE CASCADE,
        expires_at BIGINT NOT NULL,
        created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
      );
      CREATE INDEX IF NOT EXISTS idx_sessions_user_id ON sessions (user_id);
      CREATE INDEX IF NOT EXISTS idx_sessions_expires_at ON sessions (expires_at);

      CREATE TABLE IF NOT EXISTS store_config (
        id              TEXT PRIMARY KEY,
        store_name      TEXT NOT NULL,
        city            TEXT NOT NULL,
        whatsapp_number TEXT NOT NULL,
        default_theme   TEXT NOT NULL CHECK (default_theme IN ('wedding', 'general', 'mirror')),
        watermark_text  TEXT NOT NULL,
        monthly_quota   INTEGER NOT NULL,
        updated_at      TIMESTAMPTZ NOT NULL DEFAULT NOW()
      );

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
        created_at           TIMESTAMPTZ NOT NULL DEFAULT NOW()
      );
      CREATE INDEX IF NOT EXISTS idx_custom_outfits_created_at ON custom_outfits (created_at DESC);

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
        created_at    TIMESTAMPTZ NOT NULL DEFAULT NOW()
      );
      CREATE INDEX IF NOT EXISTS idx_bookings_owner_user_id ON bookings (owner_user_id);
      CREATE INDEX IF NOT EXISTS idx_bookings_outfit_mode_date ON bookings (outfit_id, mode, event_date);
      CREATE INDEX IF NOT EXISTS idx_bookings_created_at ON bookings (created_at DESC);

      CREATE TABLE IF NOT EXISTS usage_events (
        id           TEXT PRIMARY KEY,
        outfit_id    TEXT NOT NULL,
        outfit_title TEXT NOT NULL,
        garment_type TEXT NOT NULL,
        drape_style  TEXT NOT NULL,
        source       TEXT NOT NULL CHECK (source IN ('studio', 'kiosk', 'remote')),
        month_key    TEXT NOT NULL,
        created_by   TEXT,
        created_at   TIMESTAMPTZ NOT NULL DEFAULT NOW()
      );
      CREATE INDEX IF NOT EXISTS idx_usage_events_month_key ON usage_events (month_key);
      CREATE INDEX IF NOT EXISTS idx_usage_events_created_at ON usage_events (created_at DESC);

      CREATE TABLE IF NOT EXISTS family_polls (
        id               TEXT PRIMARY KEY,
        title            TEXT NOT NULL,
        occasion         TEXT NOT NULL,
        created_by_label TEXT NOT NULL,
        store_name       TEXT NOT NULL,
        options_json     JSONB NOT NULL,
        created_at       TIMESTAMPTZ NOT NULL DEFAULT NOW()
      );

      CREATE TABLE IF NOT EXISTS family_poll_votes (
        id         TEXT PRIMARY KEY,
        poll_id    TEXT NOT NULL REFERENCES family_polls (id) ON DELETE CASCADE,
        option_id  TEXT NOT NULL,
        voter_name TEXT NOT NULL,
        relation   TEXT NOT NULL,
        comment    TEXT NOT NULL,
        created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
      );
      CREATE INDEX IF NOT EXISTS idx_family_poll_votes_poll_id ON family_poll_votes (poll_id);
    `);

    await this.pool.query(
      `INSERT INTO store_config (
         id, store_name, city, whatsapp_number, default_theme, watermark_text, monthly_quota, updated_at
       ) VALUES ($1, $2, $3, $4, $5, $6, $7, NOW())
       ON CONFLICT (id) DO NOTHING`,
      [
        'flagship',
        DEFAULT_STORE_CONFIG.storeName,
        DEFAULT_STORE_CONFIG.city,
        DEFAULT_STORE_CONFIG.whatsappNumber,
        DEFAULT_STORE_CONFIG.defaultTheme,
        DEFAULT_STORE_CONFIG.watermarkText,
        DEFAULT_STORE_CONFIG.monthlyQuota,
      ],
    );
  }

  async hasAnyUsers(): Promise<boolean> {
    const res = await this.pool.query<{ count: string }>('SELECT COUNT(*)::text AS count FROM users');
    return Number(res.rows[0]?.count || 0) > 0;
  }

  async registerUser(params: {
    loginId: string;
    displayName: string;
    password: string;
  }): Promise<{ user: AuthUser; token: string }> {
    const idCheck = validateLoginId(params.loginId);
    if (!idCheck.valid) {
      throw new Error(idCheck.error);
    }
    const pwCheck = validatePassword(params.password);
    if (!pwCheck.valid) {
      throw new Error(pwCheck.error);
    }
    const displayName = params.displayName.trim().slice(0, 80);
    if (displayName.length < 2) {
      throw new Error('Display name must be at least 2 characters.');
    }

    const passwordHash = hashPassword(params.password);
    const userId = `usr_${crypto.randomUUID().replace(/-/g, '').slice(0, 16)}`;
    const now = new Date().toISOString();

    const client = await this.pool.connect();
    try {
      await client.query('BEGIN');
      // Advisory lock guarantees atomic first-user-becomes-admin claim across concurrent requests
      await client.query('SELECT pg_advisory_xact_lock($1)', [FIRST_USER_LOCK_KEY]);

      const dup = await client.query('SELECT id FROM users WHERE login_id = $1', [
        idCheck.normalized,
      ]);
      if (dup.rowCount && dup.rowCount > 0) {
        await client.query('ROLLBACK');
        throw new Error('This Login ID is already taken. Please choose another ID.');
      }

      const countRes = await client.query<{ count: string }>(
        'SELECT COUNT(*)::text AS count FROM users',
      );
      const role: UserRole = Number(countRes.rows[0]?.count || 0) === 0 ? 'admin' : 'member';

      await client.query(
        `INSERT INTO users (id, login_id, display_name, password_hash, role, created_at)
         VALUES ($1, $2, $3, $4, $5, $6)`,
        [userId, idCheck.normalized, displayName, passwordHash, role, now],
      );

      const sid = `ses_${crypto.randomUUID().replace(/-/g, '')}`;
      const exp = Date.now() + SESSION_TTL_MS;
      await client.query(
        'INSERT INTO sessions (id, user_id, expires_at, created_at) VALUES ($1, $2, $3, $4)',
        [sid, userId, exp, now],
      );

      await client.query('COMMIT');

      const user: AuthUser = {
        id: userId,
        loginId: idCheck.normalized,
        displayName,
        role,
        createdAt: now,
      };
      const token = signSessionToken({ sid, uid: userId, exp });
      return { user, token };
    } catch (err) {
      await client.query('ROLLBACK').catch(() => {});
      throw err;
    } finally {
      client.release();
    }
  }

  async loginUser(params: {
    loginId: string;
    password: string;
  }): Promise<{ user: AuthUser; token: string }> {
    const idCheck = validateLoginId(params.loginId);
    if (!idCheck.valid || typeof params.password !== 'string' || !params.password) {
      throw new Error('Invalid Login ID or password.');
    }

    const res = await this.pool.query<{
      id: string;
      login_id: string;
      display_name: string;
      password_hash: string;
      role: UserRole;
      created_at: Date | string;
    }>(
      'SELECT id, login_id, display_name, password_hash, role, created_at FROM users WHERE login_id = $1',
      [idCheck.normalized],
    );
    const row = res.rows[0];
    if (!row || !verifyPassword(params.password, row.password_hash)) {
      throw new Error('Invalid Login ID or password.');
    }

    const sid = `ses_${crypto.randomUUID().replace(/-/g, '')}`;
    const exp = Date.now() + SESSION_TTL_MS;
    await this.pool.query(
      'INSERT INTO sessions (id, user_id, expires_at, created_at) VALUES ($1, $2, $3, NOW())',
      [sid, row.id, exp],
    );

    const user: AuthUser = {
      id: row.id,
      loginId: row.login_id,
      displayName: row.display_name,
      role: row.role,
      createdAt: toIsoString(row.created_at),
    };
    const token = signSessionToken({ sid, uid: user.id, exp });
    return { user, token };
  }

  async authenticateToken(token: string | null | undefined): Promise<AuthUser | null> {
    if (!token) return null;
    const payload = verifySessionToken(token);
    if (!payload) return null;

    const res = await this.pool.query<{
      id: string;
      login_id: string;
      display_name: string;
      role: UserRole;
      created_at: Date | string;
      expires_at: string | number;
    }>(
      `SELECT u.id, u.login_id, u.display_name, u.role, u.created_at, s.expires_at
       FROM sessions s
       JOIN users u ON u.id = s.user_id
       WHERE s.id = $1 AND s.user_id = $2`,
      [payload.sid, payload.uid],
    );

    const row = res.rows[0];
    if (!row || Date.now() > Number(row.expires_at)) {
      return null;
    }

    return {
      id: row.id,
      loginId: row.login_id,
      displayName: row.display_name,
      role: row.role,
      createdAt: toIsoString(row.created_at),
    };
  }

  async revokeToken(token: string | null | undefined): Promise<void> {
    if (!token) return;
    const payload = verifySessionToken(token);
    if (!payload) return;
    await this.pool.query('DELETE FROM sessions WHERE id = $1', [payload.sid]);
  }

  async listUsers(): Promise<AuthUser[]> {
    const res = await this.pool.query<{
      id: string;
      login_id: string;
      display_name: string;
      role: UserRole;
      created_at: Date | string;
    }>('SELECT id, login_id, display_name, role, created_at FROM users ORDER BY created_at ASC');

    return res.rows.map((r) => ({
      id: r.id,
      loginId: r.login_id,
      displayName: r.display_name,
      role: r.role,
      createdAt: toIsoString(r.created_at),
    }));
  }

  async updateUserRole(targetUserId: string, role: UserRole): Promise<AuthUser | null> {
    if (role !== 'admin' && role !== 'member') {
      throw new Error('Invalid role.');
    }

    const client = await this.pool.connect();
    try {
      await client.query('BEGIN');
      await client.query('SELECT pg_advisory_xact_lock($1)', [FIRST_USER_LOCK_KEY]);

      if (role === 'member') {
        const target = await client.query<{ role: UserRole }>(
          'SELECT role FROM users WHERE id = $1',
          [targetUserId],
        );
        const admins = await client.query<{ count: string }>(
          "SELECT COUNT(*)::text AS count FROM users WHERE role = 'admin'",
        );
        if (target.rows[0]?.role === 'admin' && Number(admins.rows[0]?.count || 0) <= 1) {
          await client.query('ROLLBACK');
          throw new Error('At least one Showroom Admin account must remain active.');
        }
      }

      const updated = await client.query<{
        id: string;
        login_id: string;
        display_name: string;
        role: UserRole;
        created_at: Date | string;
      }>(
        `UPDATE users SET role = $1 WHERE id = $2
         RETURNING id, login_id, display_name, role, created_at`,
        [role, targetUserId],
      );

      await client.query('COMMIT');
      const row = updated.rows[0];
      if (!row) return null;
      return {
        id: row.id,
        loginId: row.login_id,
        displayName: row.display_name,
        role: row.role,
        createdAt: toIsoString(row.created_at),
      };
    } catch (err) {
      await client.query('ROLLBACK').catch(() => {});
      throw err;
    } finally {
      client.release();
    }
  }

  async getStoreConfig(): Promise<StoreConfig> {
    const res = await this.pool.query<{
      store_name: string;
      city: string;
      whatsapp_number: string;
      default_theme: AppTheme;
      watermark_text: string;
      monthly_quota: number;
    }>(
      'SELECT store_name, city, whatsapp_number, default_theme, watermark_text, monthly_quota FROM store_config WHERE id = $1',
      ['flagship'],
    );
    const row = res.rows[0];
    if (!row) return DEFAULT_STORE_CONFIG;
    return {
      storeName: row.store_name,
      city: row.city,
      whatsappNumber: row.whatsapp_number,
      defaultTheme:
        row.default_theme === 'general' || row.default_theme === 'mirror'
          ? row.default_theme
          : 'wedding',
      watermarkText: row.watermark_text,
      monthlyQuota: Number(row.monthly_quota),
    };
  }

  async saveStoreConfig(config: StoreConfig): Promise<StoreConfig> {
    const sanitized: StoreConfig = {
      storeName: config.storeName.trim().slice(0, 80) || DEFAULT_STORE_CONFIG.storeName,
      city: config.city.trim().slice(0, 60) || DEFAULT_STORE_CONFIG.city,
      whatsappNumber: config.whatsappNumber.replace(/[^0-9+\-\s]/g, '').trim().slice(0, 20),
      defaultTheme:
        config.defaultTheme === 'general' || config.defaultTheme === 'mirror'
          ? config.defaultTheme
          : 'wedding',
      watermarkText: config.watermarkText.trim().slice(0, 80) || DEFAULT_STORE_CONFIG.watermarkText,
      monthlyQuota: Math.min(100000, Math.max(10, Math.round(Number(config.monthlyQuota) || 1000))),
    };

    await this.pool.query(
      `INSERT INTO store_config (
         id, store_name, city, whatsapp_number, default_theme, watermark_text, monthly_quota, updated_at
       ) VALUES ($1, $2, $3, $4, $5, $6, $7, NOW())
       ON CONFLICT (id) DO UPDATE SET
         store_name = EXCLUDED.store_name,
         city = EXCLUDED.city,
         whatsapp_number = EXCLUDED.whatsapp_number,
         default_theme = EXCLUDED.default_theme,
         watermark_text = EXCLUDED.watermark_text,
         monthly_quota = EXCLUDED.monthly_quota,
         updated_at = NOW()`,
      [
        'flagship',
        sanitized.storeName,
        sanitized.city,
        sanitized.whatsappNumber,
        sanitized.defaultTheme,
        sanitized.watermarkText,
        sanitized.monthlyQuota,
      ],
    );
    return sanitized;
  }

  async listCustomOutfits(): Promise<OutfitItem[]> {
    const res = await this.pool.query<Record<string, unknown>>(
      'SELECT * FROM custom_outfits ORDER BY created_at DESC LIMIT 100',
    );
    return res.rows.map((r) => ({
      id: String(r.id),
      title: String(r.title),
      designer: String(r.designer),
      collection: 'Counter Unfolded Sarees & Fabrics',
      garmentType: String(r.garment_type),
      gender: r.gender === 'Men' ? 'Men' : 'Women',
      occasion: String(r.occasion),
      shoppingSegment: (r.shopping_segment === 'daily_wear'
        ? 'daily_wear'
        : 'wedding_couture') as ShoppingSegment,
      garmentPhotoType: (r.garment_photo_type || 'folded-saree') as GarmentPhotoType,
      buyPrice: Number(r.buy_price),
      rentPrice: Number(r.rent_price),
      stitchingPrice: Number(r.stitching_price),
      mrp: Number(r.mrp),
      deposit: Number(r.deposit),
      fabric: String(r.fabric),
      embroidery: 'Scanned Live at Showroom Counter',
      includes: ['Showroom Counter Piece'],
      sizes: ['Free Size / Custom Fit'],
      rating: 5.0,
      reviews: 1,
      imageUrl: String(r.image_url),
      recommendedModelId: String(r.recommended_model_id),
      isCustom: true,
    }));
  }

  async insertCustomOutfit(item: OutfitItem, createdBy: string | null): Promise<OutfitItem> {
    await this.pool.query(
      `INSERT INTO custom_outfits (
         id, title, designer, garment_type, gender, occasion, shopping_segment,
         garment_photo_type, buy_price, rent_price, stitching_price, mrp, deposit,
         fabric, image_url, recommended_model_id, created_by, created_at
       ) VALUES ($1,$2,$3,$4,$5,$6,$7,$8,$9,$10,$11,$12,$13,$14,$15,$16,$17,NOW())`,
      [
        item.id,
        item.title,
        item.designer,
        item.garmentType,
        item.gender,
        item.occasion,
        item.shoppingSegment,
        item.garmentPhotoType,
        item.buyPrice,
        item.rentPrice,
        item.stitchingPrice,
        item.mrp,
        item.deposit,
        item.fabric,
        item.imageUrl,
        item.recommendedModelId,
        createdBy,
      ],
    );
    return item;
  }

  async deleteCustomOutfit(id: string): Promise<boolean> {
    const res = await this.pool.query('DELETE FROM custom_outfits WHERE id = $1', [id]);
    return (res.rowCount ?? 0) > 0;
  }

  async listAllBookings(): Promise<BookingInquiry[]> {
    const res = await this.pool.query<Record<string, unknown>>(
      'SELECT * FROM bookings ORDER BY created_at DESC LIMIT 300',
    );
    return res.rows.map((r) => this.mapBookingRow(r));
  }

  async listUserBookings(userId: string): Promise<BookingInquiry[]> {
    const res = await this.pool.query<Record<string, unknown>>(
      'SELECT * FROM bookings WHERE owner_user_id = $1 ORDER BY created_at DESC LIMIT 100',
      [userId],
    );
    return res.rows.map((r) => this.mapBookingRow(r));
  }

  async insertBooking(booking: BookingInquiry): Promise<BookingInquiry> {
    await this.pool.query(
      `INSERT INTO bookings (
         id, outfit_id, outfit_title, customer_name, phone, mode, event_date,
         size, total_amount, status, owner_user_id, created_at
       ) VALUES ($1,$2,$3,$4,$5,$6,$7,$8,$9,$10,$11,$12)`,
      [
        booking.id,
        booking.outfitId,
        booking.outfitTitle,
        booking.customerName,
        booking.phone,
        booking.mode,
        booking.eventDate,
        booking.size,
        booking.totalAmount,
        booking.status || 'pending',
        booking.ownerUid || null,
        booking.createdAt,
      ],
    );
    return booking;
  }

  async updateBookingStatus(
    bookingId: string,
    status: BookingStatus,
  ): Promise<BookingInquiry | null> {
    if (!['pending', 'confirmed', 'completed', 'cancelled'].includes(status)) {
      throw new Error('Invalid booking status.');
    }
    const res = await this.pool.query<Record<string, unknown>>(
      'UPDATE bookings SET status = $1 WHERE id = $2 RETURNING *',
      [status, bookingId],
    );
    return res.rows[0] ? this.mapBookingRow(res.rows[0]) : null;
  }

  private mapBookingRow(r: Record<string, unknown>): BookingInquiry {
    return {
      id: String(r.id),
      outfitId: String(r.outfit_id),
      outfitTitle: String(r.outfit_title),
      customerName: String(r.customer_name),
      phone: String(r.phone),
      mode: r.mode === 'rent' || r.mode === 'stitch' ? r.mode : 'buy',
      eventDate: String(r.event_date),
      size: String(r.size),
      totalAmount: Number(r.total_amount),
      status: (r.status as BookingStatus) || 'pending',
      ownerUid: r.owner_user_id ? String(r.owner_user_id) : undefined,
      createdAt: toIsoString(r.created_at),
    };
  }

  async logUsageEvent(params: {
    outfitId: string;
    outfitTitle: string;
    garmentType: string;
    drapeStyle: string;
    source: 'studio' | 'kiosk' | 'remote';
    createdBy: string | null;
  }): Promise<void> {
    const now = new Date().toISOString();
    const id = `ev_${crypto.randomUUID().replace(/-/g, '').slice(0, 12)}`;
    await this.pool.query(
      `INSERT INTO usage_events (
         id, outfit_id, outfit_title, garment_type, drape_style, source, month_key, created_by, created_at
       ) VALUES ($1,$2,$3,$4,$5,$6,$7,$8,$9)`,
      [
        id,
        params.outfitId.slice(0, 64),
        params.outfitTitle.slice(0, 140),
        params.garmentType.slice(0, 40),
        params.drapeStyle.slice(0, 40),
        params.source,
        now.slice(0, 7),
        params.createdBy,
        now,
      ],
    );
  }

  async listUsageEvents(): Promise<UsageEventRecord[]> {
    const res = await this.pool.query<Record<string, unknown>>(
      'SELECT * FROM usage_events ORDER BY created_at DESC LIMIT 500',
    );
    return res.rows.map((r) => ({
      id: String(r.id),
      storeId: 'flagship',
      outfitId: String(r.outfit_id),
      outfitTitle: String(r.outfit_title),
      garmentType: String(r.garment_type),
      drapeStyle: String(r.drape_style),
      source: r.source === 'kiosk' || r.source === 'remote' ? r.source : 'studio',
      monthKey: String(r.month_key),
      createdBy: r.created_by ? String(r.created_by) : 'guest',
      createdAt: toIsoString(r.created_at),
    }));
  }

  async createFamilyPoll(params: {
    title: string;
    occasion: string;
    createdByLabel: string;
    storeName: string;
    options: FamilyPollOption[];
  }): Promise<FamilyPoll> {
    if (!Array.isArray(params.options) || params.options.length < 2 || params.options.length > 4) {
      throw new Error('Please shortlist between 2 and 4 looks to start a Family Vote.');
    }
    const id = `FV-${crypto.randomBytes(3).toString('hex').toUpperCase()}`;
    const now = new Date().toISOString();
    const sanitizedOptions: FamilyPollOption[] = params.options.map((opt, idx) => ({
      id: `opt_${idx + 1}`,
      outfitId: opt.outfitId ?? null,
      title: String(opt.title || `Look ${idx + 1}`).trim().slice(0, 120),
      subtitle: String(opt.subtitle || '').trim().slice(0, 120),
      price: Math.max(0, Math.round(Number(opt.price) || 0)),
      imageUrl: String(opt.imageUrl || ''),
    }));
    const title = params.title.trim().slice(0, 120) || 'Family Shortlist Vote';
    const occasion = params.occasion.trim().slice(0, 60) || 'Wedding & Festive';
    const createdByLabel = params.createdByLabel.trim().slice(0, 60) || 'Showroom Guest';
    const storeName = params.storeName.trim().slice(0, 80) || DEFAULT_STORE_CONFIG.storeName;

    await this.pool.query(
      `INSERT INTO family_polls (id, title, occasion, created_by_label, store_name, options_json, created_at)
       VALUES ($1, $2, $3, $4, $5, $6::jsonb, $7)`,
      [id, title, occasion, createdByLabel, storeName, JSON.stringify(sanitizedOptions), now],
    );

    return {
      id,
      title,
      occasion,
      createdByLabel,
      storeName,
      options: sanitizedOptions,
      votes: [],
      createdAt: now,
    };
  }

  async getFamilyPoll(pollId: string): Promise<FamilyPoll | null> {
    const res = await this.pool.query<Record<string, unknown>>(
      'SELECT * FROM family_polls WHERE id = $1',
      [pollId],
    );
    const row = res.rows[0];
    if (!row) return null;

    const votesRes = await this.pool.query<Record<string, unknown>>(
      'SELECT * FROM family_poll_votes WHERE poll_id = $1 ORDER BY created_at DESC LIMIT 200',
      [pollId],
    );

    const parsedOptions =
      typeof row.options_json === 'string'
        ? (JSON.parse(row.options_json) as FamilyPollOption[])
        : (row.options_json as FamilyPollOption[]);

    return {
      id: String(row.id),
      title: String(row.title),
      occasion: String(row.occasion),
      createdByLabel: String(row.created_by_label),
      storeName: String(row.store_name),
      options: parsedOptions,
      votes: votesRes.rows.map((v) => ({
        id: String(v.id),
        optionId: String(v.option_id),
        voterName: String(v.voter_name),
        relation: String(v.relation),
        comment: String(v.comment),
        createdAt: toIsoString(v.created_at),
      })),
      createdAt: toIsoString(row.created_at),
    };
  }

  async castFamilyPollVote(params: {
    pollId: string;
    optionId: string;
    voterName: string;
    relation: string;
    comment: string;
  }): Promise<{ poll: FamilyPoll; vote: FamilyPollVote }> {
    const poll = await this.getFamilyPoll(params.pollId);
    if (!poll) {
      throw new Error('Family Vote poll was not found.');
    }
    if (!poll.options.some((o) => o.id === params.optionId)) {
      throw new Error('Selected outfit option is invalid for this poll.');
    }
    const voterName = params.voterName.trim().slice(0, 60);
    if (voterName.length < 2) {
      throw new Error('Please enter your name (at least 2 characters) to cast a vote.');
    }
    const relation = params.relation.trim().slice(0, 40) || 'Family';
    const comment = params.comment.trim().slice(0, 220);
    const vote: FamilyPollVote = {
      id: `vt_${crypto.randomUUID().replace(/-/g, '').slice(0, 12)}`,
      optionId: params.optionId,
      voterName,
      relation,
      comment,
      createdAt: new Date().toISOString(),
    };

    await this.pool.query(
      `INSERT INTO family_poll_votes (id, poll_id, option_id, voter_name, relation, comment, created_at)
       VALUES ($1, $2, $3, $4, $5, $6, $7)`,
      [vote.id, poll.id, vote.optionId, vote.voterName, vote.relation, vote.comment, vote.createdAt],
    );

    const refreshed = (await this.getFamilyPoll(poll.id))!;
    return { poll: refreshed, vote };
  }

  async listRecentFamilyPolls(): Promise<FamilyPoll[]> {
    const res = await this.pool.query<{ id: string }>(
      'SELECT id FROM family_polls ORDER BY created_at DESC LIMIT 20',
    );
    const polls = await Promise.all(res.rows.map((r) => this.getFamilyPoll(r.id)));
    return polls.filter((p): p is FamilyPoll => p !== null);
  }

  async close(): Promise<void> {
    await this.pool.end();
  }
}
