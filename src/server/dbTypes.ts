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

export type DatabaseDriver = 'postgres' | 'sqlite';

export interface IShowroomDatabase {
  readonly driver: DatabaseDriver;
  init(): Promise<void>;
  hasAnyUsers(): Promise<boolean>;
  registerUser(params: {
    loginId: string;
    displayName: string;
    password: string;
  }): Promise<{ user: AuthUser; token: string }>;
  loginUser(params: {
    loginId: string;
    password: string;
  }): Promise<{ user: AuthUser; token: string }>;
  authenticateToken(token: string | null | undefined): Promise<AuthUser | null>;
  revokeToken(token: string | null | undefined): Promise<void>;
  listUsers(): Promise<AuthUser[]>;
  updateUserRole(targetUserId: string, role: UserRole): Promise<AuthUser | null>;
  getStoreConfig(): Promise<StoreConfig>;
  saveStoreConfig(config: StoreConfig): Promise<StoreConfig>;
  listCustomOutfits(): Promise<OutfitItem[]>;
  insertCustomOutfit(item: OutfitItem, createdBy: string | null): Promise<OutfitItem>;
  deleteCustomOutfit(id: string): Promise<boolean>;
  listAllBookings(): Promise<BookingInquiry[]>;
  listUserBookings(userId: string): Promise<BookingInquiry[]>;
  insertBooking(booking: BookingInquiry): Promise<BookingInquiry>;
  updateBookingStatus(bookingId: string, status: BookingStatus): Promise<BookingInquiry | null>;
  logUsageEvent(params: {
    outfitId: string;
    outfitTitle: string;
    garmentType: string;
    drapeStyle: string;
    source: 'studio' | 'kiosk' | 'remote';
    createdBy: string | null;
  }): Promise<void>;
  listUsageEvents(): Promise<UsageEventRecord[]>;
  createFamilyPoll(params: {
    title: string;
    occasion: string;
    createdByLabel: string;
    storeName: string;
    options: FamilyPollOption[];
  }): Promise<FamilyPoll>;
  getFamilyPoll(pollId: string): Promise<FamilyPoll | null>;
  castFamilyPollVote(params: {
    pollId: string;
    optionId: string;
    voterName: string;
    relation: string;
    comment: string;
  }): Promise<{ poll: FamilyPoll; vote: FamilyPollVote }>;
  listRecentFamilyPolls(): Promise<FamilyPoll[]>;
  close(): Promise<void>;
}
