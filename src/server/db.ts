import fs from 'node:fs';
import path from 'node:path';
import crypto from 'node:crypto';
import { DatabaseSync } from 'node:sqlite';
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

export const DEFAULT_STORE_CONFIG: StoreConfig = {
  storeName: 'ShaadiVastra',
  city: 'Jaipur & Mumbai Flagship',
  whatsappNumber: '919876543210',
  defaultTheme: 'wedding',
  watermarkText: 'ShaadiVastra Bridal & Saree Atelier',
  monthlyQuota: 1000,
};

const SESSION_TTL_MS = 7 * 24 * 60 * 60 * 1000; // 7 days

export class ShowroomDatabase {
  private readonly db: DatabaseSync;

  constructor(dbPath?: string) {
    const resolvedPath =
      dbPath || path.resolve(process.cwd(), 'data', 'shaadivastra.db');
    if (resolvedPath !== ':memory:') {
      fs.mkdirSync(path.dirname(resolvedPath), { recursive: true });
    }
    this.db = new DatabaseSync(resolvedPath);
    this.db.exec('PRAGMA journal_mode = WAL; PRAGMA foreign_keys = ON;');
    this.initSchema();
  }

  private initSchema(): void {
    this.db.exec(`
      CREATE TABLE IF NOT EXISTS users (
        id TEXT PRIMARY KEY,
        login_id TEXT NOT NULL UNIQUE,
        display_name TEXT NOT NULL,
        password_hash TEXT NOT NULL,
        role TEXT NOT NULL CHECK(role IN ('admin', 'member')),
        created_at TEXT NOT NULL
      );

      CREATE TABLE IF NOT EXISTS sessions (
        id TEXT PRIMARY KEY,
        user_id TEXT NOT NULL,
        expires_at INTEGER NOT NULL,
        created_at TEXT NOT NULL,
        FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE
      );

      CREATE TABLE IF NOT EXISTS store_config (
        id TEXT PRIMARY KEY,
        store_name TEXT NOT NULL,
        city TEXT NOT NULL,
        whatsapp_number TEXT NOT NULL,
        default_theme TEXT NOT NULL,
        watermark_text TEXT NOT NULL,
        monthly_quota INTEGER NOT NULL,
        updated_at TEXT NOT NULL
      );

      CREATE TABLE IF NOT EXISTS custom_outfits (
        id TEXT PRIMARY KEY,
        title TEXT NOT NULL,
        designer TEXT NOT NULL,
        garment_type TEXT NOT NULL,
        gender TEXT NOT NULL,
        occasion TEXT NOT NULL,
        shopping_segment TEXT NOT NULL,
        garment_photo_type TEXT NOT NULL,
        buy_price INTEGER NOT NULL,
        rent_price INTEGER NOT NULL,
        stitching_price INTEGER NOT NULL,
        mrp INTEGER NOT NULL,
        deposit INTEGER NOT NULL,
        fabric TEXT NOT NULL,
        image_url TEXT NOT NULL,
        recommended_model_id TEXT NOT NULL,
        created_by TEXT,
        created_at TEXT NOT NULL
      );

      CREATE TABLE IF NOT EXISTS bookings (
        id TEXT PRIMARY KEY,
        outfit_id TEXT NOT NULL,
        outfit_title TEXT NOT NULL,
        customer_name TEXT NOT NULL,
        phone TEXT NOT NULL,
        mode TEXT NOT NULL,
        event_date TEXT NOT NULL,
        size TEXT NOT NULL,
        total_amount INTEGER NOT NULL,
        status TEXT NOT NULL,
        owner_user_id TEXT,
        created_at TEXT NOT NULL
      );

      CREATE TABLE IF NOT EXISTS usage_events (
        id TEXT PRIMARY KEY,
        outfit_id TEXT NOT NULL,
        outfit_title TEXT NOT NULL,
        garment_type TEXT NOT NULL,
        drape_style TEXT NOT NULL,
        source TEXT NOT NULL,
        month_key TEXT NOT NULL,
        created_by TEXT,
        created_at TEXT NOT NULL
      );

      CREATE TABLE IF NOT EXISTS family_polls (
        id TEXT PRIMARY KEY,
        title TEXT NOT NULL,
        occasion TEXT NOT NULL,
        created_by_label TEXT NOT NULL,
        store_name TEXT NOT NULL,
        options_json TEXT NOT NULL,
        created_at TEXT NOT NULL
      );

      CREATE TABLE IF NOT EXISTS family_poll_votes (
        id TEXT PRIMARY KEY,
        poll_id TEXT NOT NULL,
        option_id TEXT NOT NULL,
        voter_name TEXT NOT NULL,
        relation TEXT NOT NULL,
        comment TEXT NOT NULL,
        created_at TEXT NOT NULL,
        FOREIGN KEY (poll_id) REFERENCES family_polls(id) ON DELETE CASCADE
      );
    `);

    // Seed default store config row if absent
    const existingStore = this.db
      .prepare('SELECT id FROM store_config WHERE id = ?')
      .get('flagship');
    if (!existingStore) {
      this.db
        .prepare(
          `INSERT INTO store_config (id, store_name, city, whatsapp_number, default_theme, watermark_text, monthly_quota, updated_at)
           VALUES (?, ?, ?, ?, ?, ?, ?, ?)`,
        )
        .run(
          'flagship',
          DEFAULT_STORE_CONFIG.storeName,
          DEFAULT_STORE_CONFIG.city,
          DEFAULT_STORE_CONFIG.whatsappNumber,
          DEFAULT_STORE_CONFIG.defaultTheme,
          DEFAULT_STORE_CONFIG.watermarkText,
          DEFAULT_STORE_CONFIG.monthlyQuota,
          new Date().toISOString(),
        );
    }
  }

  // --- Auth & Users ---

  hasAnyUsers(): boolean {
    const row = this.db.prepare('SELECT COUNT(*) AS count FROM users').get() as { count: number };
    return (row?.count ?? 0) > 0;
  }

  registerUser(params: {
    loginId: string;
    displayName: string;
    password: string;
  }): { user: AuthUser; token: string } {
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

    this.db.exec('BEGIN IMMEDIATE');
    try {
      const duplicate = this.db
        .prepare('SELECT id FROM users WHERE login_id = ?')
        .get(idCheck.normalized);
      if (duplicate) {
        this.db.exec('ROLLBACK');
        throw new Error('This Login ID is already taken. Please choose another ID.');
      }

      const countRow = this.db.prepare('SELECT COUNT(*) AS count FROM users').get() as {
        count: number;
      };
      // First registered account atomically becomes Showroom Admin
      const role: UserRole = (countRow?.count ?? 0) === 0 ? 'admin' : 'member';

      this.db
        .prepare(
          `INSERT INTO users (id, login_id, display_name, password_hash, role, created_at)
           VALUES (?, ?, ?, ?, ?, ?)`,
        )
        .run(userId, idCheck.normalized, displayName, passwordHash, role, now);

      this.db.exec('COMMIT');

      const user: AuthUser = {
        id: userId,
        loginId: idCheck.normalized,
        displayName,
        role,
        createdAt: now,
      };
      const token = this.createSession(user.id);
      return { user, token };
    } catch (err) {
      try {
        this.db.exec('ROLLBACK');
      } catch {
        // already rolled back
      }
      throw err;
    }
  }

  loginUser(params: { loginId: string; password: string }): { user: AuthUser; token: string } {
    const idCheck = validateLoginId(params.loginId);
    if (!idCheck.valid || typeof params.password !== 'string' || !params.password) {
      throw new Error('Invalid Login ID or password.');
    }

    const row = this.db
      .prepare(
        'SELECT id, login_id, display_name, password_hash, role, created_at FROM users WHERE login_id = ?',
      )
      .get(idCheck.normalized) as
      | {
          id: string;
          login_id: string;
          display_name: string;
          password_hash: string;
          role: UserRole;
          created_at: string;
        }
      | undefined;

    if (!row || !verifyPassword(params.password, row.password_hash)) {
      throw new Error('Invalid Login ID or password.');
    }

    const user: AuthUser = {
      id: row.id,
      loginId: row.login_id,
      displayName: row.display_name,
      role: row.role,
      createdAt: row.created_at,
    };
    const token = this.createSession(user.id);
    return { user, token };
  }

  private createSession(userId: string): string {
    const sid = `ses_${crypto.randomUUID().replace(/-/g, '')}`;
    const exp = Date.now() + SESSION_TTL_MS;
    this.db
      .prepare('INSERT INTO sessions (id, user_id, expires_at, created_at) VALUES (?, ?, ?, ?)')
      .run(sid, userId, exp, new Date().toISOString());
    return signSessionToken({ sid, uid: userId, exp });
  }

  authenticateToken(token: string | null | undefined): AuthUser | null {
    if (!token) return null;
    const payload = verifySessionToken(token);
    if (!payload) return null;

    const row = this.db
      .prepare(
        `SELECT u.id, u.login_id, u.display_name, u.role, u.created_at, s.expires_at
         FROM sessions s
         JOIN users u ON u.id = s.user_id
         WHERE s.id = ? AND s.user_id = ?`,
      )
      .get(payload.sid, payload.uid) as
      | {
          id: string;
          login_id: string;
          display_name: string;
          role: UserRole;
          created_at: string;
          expires_at: number;
        }
      | undefined;

    if (!row || Date.now() > row.expires_at) {
      return null;
    }

    return {
      id: row.id,
      loginId: row.login_id,
      displayName: row.display_name,
      role: row.role,
      createdAt: row.created_at,
    };
  }

  revokeToken(token: string | null | undefined): void {
    if (!token) return;
    const payload = verifySessionToken(token);
    if (!payload) return;
    this.db.prepare('DELETE FROM sessions WHERE id = ?').run(payload.sid);
  }

  listUsers(): AuthUser[] {
    const rows = this.db
      .prepare('SELECT id, login_id, display_name, role, created_at FROM users ORDER BY created_at ASC')
      .all() as Array<{
      id: string;
      login_id: string;
      display_name: string;
      role: UserRole;
      created_at: string;
    }>;
    return rows.map((r) => ({
      id: r.id,
      loginId: r.login_id,
      displayName: r.display_name,
      role: r.role,
      createdAt: r.created_at,
    }));
  }

  updateUserRole(targetUserId: string, role: UserRole): AuthUser | null {
    if (role !== 'admin' && role !== 'member') {
      throw new Error('Invalid role.');
    }
    if (role === 'member') {
      const adminCount = this.db
        .prepare("SELECT COUNT(*) AS count FROM users WHERE role = 'admin'")
        .get() as { count: number };
      const target = this.db
        .prepare('SELECT role FROM users WHERE id = ?')
        .get(targetUserId) as { role: UserRole } | undefined;
      if (target?.role === 'admin' && (adminCount?.count ?? 0) <= 1) {
        throw new Error('At least one Showroom Admin account must remain active.');
      }
    }

    this.db.prepare('UPDATE users SET role = ? WHERE id = ?').run(role, targetUserId);
    const updated = this.db
      .prepare('SELECT id, login_id, display_name, role, created_at FROM users WHERE id = ?')
      .get(targetUserId) as
      | {
          id: string;
          login_id: string;
          display_name: string;
          role: UserRole;
          created_at: string;
        }
      | undefined;

    if (!updated) return null;
    return {
      id: updated.id,
      loginId: updated.login_id,
      displayName: updated.display_name,
      role: updated.role,
      createdAt: updated.created_at,
    };
  }

  // --- Store Config ---

  getStoreConfig(): StoreConfig {
    const row = this.db
      .prepare(
        'SELECT store_name, city, whatsapp_number, default_theme, watermark_text, monthly_quota FROM store_config WHERE id = ?',
      )
      .get('flagship') as
      | {
          store_name: string;
          city: string;
          whatsapp_number: string;
          default_theme: AppTheme;
          watermark_text: string;
          monthly_quota: number;
        }
      | undefined;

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
      monthlyQuota: row.monthly_quota,
    };
  }

  saveStoreConfig(config: StoreConfig): StoreConfig {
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

    this.db
      .prepare(
        `UPDATE store_config
         SET store_name = ?, city = ?, whatsapp_number = ?, default_theme = ?, watermark_text = ?, monthly_quota = ?, updated_at = ?
         WHERE id = ?`,
      )
      .run(
        sanitized.storeName,
        sanitized.city,
        sanitized.whatsappNumber,
        sanitized.defaultTheme,
        sanitized.watermarkText,
        sanitized.monthlyQuota,
        new Date().toISOString(),
        'flagship',
      );
    return sanitized;
  }

  // --- Custom Outfits ---

  listCustomOutfits(): OutfitItem[] {
    const rows = this.db
      .prepare('SELECT * FROM custom_outfits ORDER BY created_at DESC LIMIT 100')
      .all() as Array<Record<string, unknown>>;

    return rows.map((r) => ({
      id: String(r.id),
      title: String(r.title),
      designer: String(r.designer),
      collection: 'Counter Unfolded Sarees & Fabrics',
      garmentType: String(r.garment_type),
      gender: r.gender === 'Men' ? 'Men' : 'Women',
      occasion: String(r.occasion),
      shoppingSegment: (r.shopping_segment === 'daily_wear' ? 'daily_wear' : 'wedding_couture') as ShoppingSegment,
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

  insertCustomOutfit(item: OutfitItem, createdBy: string | null): OutfitItem {
    this.db
      .prepare(
        `INSERT INTO custom_outfits (
          id, title, designer, garment_type, gender, occasion, shopping_segment,
          garment_photo_type, buy_price, rent_price, stitching_price, mrp, deposit,
          fabric, image_url, recommended_model_id, created_by, created_at
        ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)`,
      )
      .run(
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
        new Date().toISOString(),
      );
    return item;
  }

  deleteCustomOutfit(id: string): boolean {
    const info = this.db.prepare('DELETE FROM custom_outfits WHERE id = ?').run(id);
    return Number(info.changes) > 0;
  }

  // --- Bookings ---

  listAllBookings(): BookingInquiry[] {
    const rows = this.db
      .prepare('SELECT * FROM bookings ORDER BY created_at DESC LIMIT 300')
      .all() as Array<Record<string, unknown>>;
    return rows.map((r) => this.mapBookingRow(r));
  }

  listUserBookings(userId: string): BookingInquiry[] {
    const rows = this.db
      .prepare('SELECT * FROM bookings WHERE owner_user_id = ? ORDER BY created_at DESC LIMIT 100')
      .all(userId) as Array<Record<string, unknown>>;
    return rows.map((r) => this.mapBookingRow(r));
  }

  insertBooking(booking: BookingInquiry): BookingInquiry {
    this.db
      .prepare(
        `INSERT INTO bookings (
          id, outfit_id, outfit_title, customer_name, phone, mode, event_date,
          size, total_amount, status, owner_user_id, created_at
        ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)`,
      )
      .run(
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
      );
    return booking;
  }

  updateBookingStatus(bookingId: string, status: BookingStatus): BookingInquiry | null {
    if (!['pending', 'confirmed', 'completed', 'cancelled'].includes(status)) {
      throw new Error('Invalid booking status.');
    }
    this.db.prepare('UPDATE bookings SET status = ? WHERE id = ?').run(status, bookingId);
    const row = this.db
      .prepare('SELECT * FROM bookings WHERE id = ?')
      .get(bookingId) as Record<string, unknown> | undefined;
    return row ? this.mapBookingRow(row) : null;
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
      createdAt: String(r.created_at),
    };
  }

  // --- Usage Analytics ---

  logUsageEvent(params: {
    outfitId: string;
    outfitTitle: string;
    garmentType: string;
    drapeStyle: string;
    source: 'studio' | 'kiosk' | 'remote';
    createdBy: string | null;
  }): void {
    const now = new Date().toISOString();
    const id = `ev_${crypto.randomUUID().replace(/-/g, '').slice(0, 12)}`;
    this.db
      .prepare(
        `INSERT INTO usage_events (id, outfit_id, outfit_title, garment_type, drape_style, source, month_key, created_by, created_at)
         VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)`,
      )
      .run(
        id,
        params.outfitId.slice(0, 64),
        params.outfitTitle.slice(0, 140),
        params.garmentType.slice(0, 40),
        params.drapeStyle.slice(0, 40),
        params.source,
        now.slice(0, 7),
        params.createdBy,
        now,
      );
  }

  listUsageEvents(): UsageEventRecord[] {
    const rows = this.db
      .prepare('SELECT * FROM usage_events ORDER BY created_at DESC LIMIT 500')
      .all() as Array<Record<string, unknown>>;

    return rows.map((r) => ({
      id: String(r.id),
      storeId: 'flagship',
      outfitId: String(r.outfit_id),
      outfitTitle: String(r.outfit_title),
      garmentType: String(r.garment_type),
      drapeStyle: String(r.drape_style),
      source: r.source === 'kiosk' || r.source === 'remote' ? r.source : 'studio',
      monthKey: String(r.month_key),
      createdBy: r.created_by ? String(r.created_by) : 'guest',
      createdAt: String(r.created_at),
    }));
  }

  // --- WhatsApp Family Vote Polls ---

  createFamilyPoll(params: {
    title: string;
    occasion: string;
    createdByLabel: string;
    storeName: string;
    options: FamilyPollOption[];
  }): FamilyPoll {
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

    this.db
      .prepare(
        `INSERT INTO family_polls (id, title, occasion, created_by_label, store_name, options_json, created_at)
         VALUES (?, ?, ?, ?, ?, ?, ?)`,
      )
      .run(id, title, occasion, createdByLabel, storeName, JSON.stringify(sanitizedOptions), now);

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

  getFamilyPoll(pollId: string): FamilyPoll | null {
    const row = this.db
      .prepare('SELECT * FROM family_polls WHERE id = ?')
      .get(pollId) as Record<string, unknown> | undefined;
    if (!row) return null;

    const voteRows = this.db
      .prepare('SELECT * FROM family_poll_votes WHERE poll_id = ? ORDER BY created_at DESC LIMIT 200')
      .all(pollId) as Array<Record<string, unknown>>;

    return {
      id: String(row.id),
      title: String(row.title),
      occasion: String(row.occasion),
      createdByLabel: String(row.created_by_label),
      storeName: String(row.store_name),
      options: JSON.parse(String(row.options_json)) as FamilyPollOption[],
      votes: voteRows.map((v) => ({
        id: String(v.id),
        optionId: String(v.option_id),
        voterName: String(v.voter_name),
        relation: String(v.relation),
        comment: String(v.comment),
        createdAt: String(v.created_at),
      })),
      createdAt: String(row.created_at),
    };
  }

  castFamilyPollVote(params: {
    pollId: string;
    optionId: string;
    voterName: string;
    relation: string;
    comment: string;
  }): { poll: FamilyPoll; vote: FamilyPollVote } {
    const poll = this.getFamilyPoll(params.pollId);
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

    this.db
      .prepare(
        `INSERT INTO family_poll_votes (id, poll_id, option_id, voter_name, relation, comment, created_at)
         VALUES (?, ?, ?, ?, ?, ?, ?)`,
      )
      .run(vote.id, poll.id, vote.optionId, vote.voterName, vote.relation, vote.comment, vote.createdAt);

    const refreshed = this.getFamilyPoll(poll.id)!;
    return { poll: refreshed, vote };
  }

  listRecentFamilyPolls(): FamilyPoll[] {
    const rows = this.db
      .prepare('SELECT id FROM family_polls ORDER BY created_at DESC LIMIT 20')
      .all() as Array<{ id: string }>;
    return rows.map((r) => this.getFamilyPoll(r.id)).filter((p): p is FamilyPoll => p !== null);
  }

  close(): void {
    this.db.close();
  }
}
