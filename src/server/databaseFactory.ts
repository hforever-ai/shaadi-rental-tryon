import type {
  AuthUser,
  BookingInquiry,
  BookingStatus,
  FamilyPoll,
  FamilyPollOption,
  FamilyPollVote,
  OutfitItem,
  StoreConfig,
  UsageEventRecord,
  UserRole,
} from '../types';
import { ShowroomDatabase } from './db';
import { PostgresShowroomDatabase } from './postgresDb';
import type { IShowroomDatabase } from './dbTypes';

class AsyncSqliteAdapter implements IShowroomDatabase {
  public readonly driver = 'sqlite' as const;
  private readonly inner: ShowroomDatabase;

  constructor(dbPath?: string) {
    this.inner = new ShowroomDatabase(dbPath);
  }

  async init(): Promise<void> {
    // SQLite schema initializes synchronously in constructor
  }

  async hasAnyUsers(): Promise<boolean> {
    return this.inner.hasAnyUsers();
  }

  async registerUser(params: {
    loginId: string;
    displayName: string;
    password: string;
  }): Promise<{ user: AuthUser; token: string }> {
    return this.inner.registerUser(params);
  }

  async loginUser(params: {
    loginId: string;
    password: string;
  }): Promise<{ user: AuthUser; token: string }> {
    return this.inner.loginUser(params);
  }

  async authenticateToken(token: string | null | undefined): Promise<AuthUser | null> {
    return this.inner.authenticateToken(token);
  }

  async revokeToken(token: string | null | undefined): Promise<void> {
    this.inner.revokeToken(token);
  }

  async listUsers(): Promise<AuthUser[]> {
    return this.inner.listUsers();
  }

  async updateUserRole(targetUserId: string, role: UserRole): Promise<AuthUser | null> {
    return this.inner.updateUserRole(targetUserId, role);
  }

  async getStoreConfig(): Promise<StoreConfig> {
    return this.inner.getStoreConfig();
  }

  async saveStoreConfig(config: StoreConfig): Promise<StoreConfig> {
    return this.inner.saveStoreConfig(config);
  }

  async listCustomOutfits(): Promise<OutfitItem[]> {
    return this.inner.listCustomOutfits();
  }

  async insertCustomOutfit(item: OutfitItem, createdBy: string | null): Promise<OutfitItem> {
    return this.inner.insertCustomOutfit(item, createdBy);
  }

  async deleteCustomOutfit(id: string): Promise<boolean> {
    return this.inner.deleteCustomOutfit(id);
  }

  async listAllBookings(): Promise<BookingInquiry[]> {
    return this.inner.listAllBookings();
  }

  async listUserBookings(userId: string): Promise<BookingInquiry[]> {
    return this.inner.listUserBookings(userId);
  }

  async insertBooking(booking: BookingInquiry): Promise<BookingInquiry> {
    return this.inner.insertBooking(booking);
  }

  async updateBookingStatus(
    bookingId: string,
    status: BookingStatus,
  ): Promise<BookingInquiry | null> {
    return this.inner.updateBookingStatus(bookingId, status);
  }

  async logUsageEvent(params: {
    outfitId: string;
    outfitTitle: string;
    garmentType: string;
    drapeStyle: string;
    source: 'studio' | 'kiosk' | 'remote';
    createdBy: string | null;
  }): Promise<void> {
    this.inner.logUsageEvent(params);
  }

  async listUsageEvents(): Promise<UsageEventRecord[]> {
    return this.inner.listUsageEvents();
  }

  async createFamilyPoll(params: {
    title: string;
    occasion: string;
    createdByLabel: string;
    storeName: string;
    options: FamilyPollOption[];
  }): Promise<FamilyPoll> {
    return this.inner.createFamilyPoll(params);
  }

  async getFamilyPoll(pollId: string): Promise<FamilyPoll | null> {
    return this.inner.getFamilyPoll(pollId);
  }

  async castFamilyPollVote(params: {
    pollId: string;
    optionId: string;
    voterName: string;
    relation: string;
    comment: string;
  }): Promise<{ poll: FamilyPoll; vote: FamilyPollVote }> {
    return this.inner.castFamilyPollVote(params);
  }

  async listRecentFamilyPolls(): Promise<FamilyPoll[]> {
    return this.inner.listRecentFamilyPolls();
  }

  async close(): Promise<void> {
    this.inner.close();
  }
}

export async function createShowroomDatabase(): Promise<IShowroomDatabase> {
  const pgUrl = (process.env.DATABASE_URL || '').trim();
  if (pgUrl.startsWith('postgres://') || pgUrl.startsWith('postgresql://')) {
    const pgDb = new PostgresShowroomDatabase(pgUrl);
    await pgDb.init();
    return pgDb;
  }

  const sqliteDb = new AsyncSqliteAdapter(process.env.DB_PATH);
  await sqliteDb.init();
  return sqliteDb;
}
