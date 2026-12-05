export type AppTheme = 'wedding' | 'general' | 'mirror';
export type AppLang = 'en' | 'hi';
export type AppTab =
  | 'home'
  | 'studio'
  | 'counter'
  | 'catalog'
  | 'kiosk'
  | 'lookbook'
  | 'remote'
  | 'how-it-works'
  | 'admin'
  | 'vote';

export type UserRole = 'admin' | 'member';

export interface AuthUser {
  id: string;
  loginId: string;
  displayName: string;
  role: UserRole;
  createdAt: string;
}

export type BookingStatus = 'pending' | 'confirmed' | 'completed' | 'cancelled';

export interface StoreConfig {
  storeName: string;
  city: string;
  whatsappNumber: string;
  defaultTheme: AppTheme;
  watermarkText: string;
  monthlyQuota: number;
}

export interface UsageEventRecord {
  id: string;
  storeId: string;
  outfitId: string;
  outfitTitle: string;
  garmentType: string;
  drapeStyle: string;
  source: 'studio' | 'kiosk' | 'remote';
  monthKey: string;
  createdBy: string;
  createdAt: string;
}

export type ModelArea = 'Women' | 'Men' | '50+ & Seniors' | 'Kids';
export type ShoppingSegment = 'wedding_couture' | 'daily_wear';
export type GarmentPhotoType =
  | 'standard'
  | 'folded-saree'
  | 'folded-salwar'
  | 'folded-shirting'
  | 'folded-kurta';

export type SareeDrapeStyle =
  | 'nivi'
  | 'gujarati-seedha'
  | 'bengali-atpoure'
  | 'maharashtrian-nauvari'
  | 'open-pallu';

export type BlouseStyle =
  | 'matching-elbow'
  | 'sleeveless-modern'
  | 'contrast-zari'
  | 'high-neck-bridal';

export type FitScope = 'full-outfit' | 'top-only' | 'bottom-only';

export type VenueLighting =
  | 'showroom-neutral'
  | 'haldi-daylight'
  | 'mandap-gold'
  | 'reception-spotlight';

export type TryOnConnectorId =
  | 'auto'
  | 'colab-gpu'
  | 'fashn-serverless'
  | 'pruna'
  | 'byteplus-seedream'
  | 'novita-qwen'
  | 'qwen-dashscope'
  | 'fal-klein'
  | 'nano-banana';

export interface TryOnConnectorStatus {
  id: Exclude<TryOnConnectorId, 'auto'>;
  label: string;
  costHint: string;
  configured: boolean;
  online: boolean;
  supportsFoldedPacket: boolean;
  isPaidGemini?: boolean;
  detail?: string;
}

export interface ColabWorkerStatus {
  url: string;
  gpu_name: string;
  online: boolean;
  registered_at: string | null;
  last_heartbeat: string | null;
  heartbeat_count: number;
  jobs_served: number;
}

export interface StudioModel {
  id: string;
  name: string;
  nameHi: string;
  gender: 'Women' | 'Men';
  modelArea: ModelArea;
  ageGroup: string;
  ageYears: number;
  bodyType: string;
  garmentFocus: string;
  size: string;
  height: string;
  complexionLabel: string;
  complexionHex: string;
  url: string;
}

export interface OutfitItem {
  id: string;
  title: string;
  designer: string;
  collection: string;
  garmentType: string;
  gender: 'Women' | 'Men';
  occasion: string;
  shoppingSegment: ShoppingSegment;
  garmentPhotoType: GarmentPhotoType;
  buyPrice: number;
  rentPrice: number;
  stitchingPrice: number;
  mrp: number;
  deposit: number;
  fabric: string;
  embroidery: string;
  includes: string[];
  sizes: string[];
  rating: number;
  reviews: number;
  imageUrl: string;
  recommendedModelId: string;
  isCustom?: boolean;
}

export interface TryOnStylingOptions {
  drapeStyle: SareeDrapeStyle;
  blouseStyle: BlouseStyle;
  fitScope: FitScope;
  unstitchedStyle?: string;
  venueLighting?: VenueLighting;
}

export interface TryOnResultRecord {
  id: string;
  createdAt: string;
  resultDataUrl: string;
  beforeImageUrl: string;
  garmentImageUrl: string;
  outfitId: string | null;
  outfitTitle: string;
  modelName: string;
  drapeStyle: SareeDrapeStyle;
  blouseStyle: BlouseStyle;
  venueLighting?: VenueLighting;
  connectorId?: string;
  engineModel: string;
  latencyMs: number;
  cached?: boolean;
  stylistNote?: string;
}

export interface FamilyPollOption {
  id: string;
  outfitId: string | null;
  title: string;
  subtitle: string;
  price: number;
  imageUrl: string;
}

export interface FamilyPollVote {
  id: string;
  optionId: string;
  voterName: string;
  relation: string;
  comment: string;
  createdAt: string;
}

export interface FamilyPoll {
  id: string;
  title: string;
  occasion: string;
  createdByLabel: string;
  storeName: string;
  options: FamilyPollOption[];
  votes: FamilyPollVote[];
  createdAt: string;
}

export interface MasterjiSpecCard {
  storeName: string;
  customerName: string;
  outfitTitle: string;
  outfitId: string;
  garmentType: string;
  fabric: string;
  blouseBackNeck: string;
  sleeveStyle: string;
  drapeOrSilhouette: string;
  bustInches: string;
  waistInches: string;
  lengthInches: string;
  shoulderInches: string;
  deliveryDate: string;
  notes: string;
}

export interface BookingInquiry {
  id: string;
  outfitId: string;
  outfitTitle: string;
  customerName: string;
  phone: string;
  mode: 'buy' | 'rent' | 'stitch';
  eventDate: string;
  size: string;
  totalAmount: number;
  status?: BookingStatus;
  ownerUid?: string;
  createdAt: string;
}

export interface KioskSessionState {
  code: string;
  createdAt: string;
  updatedAt: string;
  status: 'idle' | 'ready' | 'processing' | 'result' | 'compare';
  pairedClients: number;
  customerLabel: string;
  customerImageUrl: string | null;
  selectedOutfitId: string | null;
  selectedOutfitTitle: string | null;
  garmentImageUrl: string | null;
  activeResult: TryOnResultRecord | null;
  compareList: TryOnResultRecord[];
  errorMessage: string | null;
  theme: AppTheme;
  privacyExpiresAt: string | null;
}

export interface GuardrailResult {
  passed: boolean;
  width: number;
  height: number;
  aspectRatio: number;
  warnings: string[];
}
