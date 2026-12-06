import type {
  AppTheme,
  BlouseStyle,
  BookingInquiry,
  FamilyPollOption,
  FamilyPollVote,
  FitScope,
  GarmentPhotoType,
  GuardrailResult,
  MasterjiSpecCard,
  OutfitItem,
  SareeDrapeStyle,
  ShoppingSegment,
  StudioModel,
  TryOnStylingOptions,
  VenueLighting,
} from '../types';

export interface CatalogFilterInput {
  segment?: 'all' | ShoppingSegment;
  gender?: 'all' | 'Women' | 'Men';
  garmentType?: string;
  onlyCounterPackets?: boolean;
  search?: string;
}

export function filterCatalog(items: OutfitItem[], filters: CatalogFilterInput): OutfitItem[] {
  const query = (filters.search ?? '').trim().toLowerCase();
  return items.filter((item) => {
    if (filters.segment && filters.segment !== 'all' && item.shoppingSegment !== filters.segment) {
      return false;
    }
    if (filters.gender && filters.gender !== 'all' && item.gender !== filters.gender) {
      return false;
    }
    if (filters.garmentType && filters.garmentType !== 'all') {
      if (filters.garmentType === 'Kids') {
        if (!item.garmentType.toLowerCase().includes('kids')) return false;
      } else if (item.garmentType.toLowerCase() !== filters.garmentType.toLowerCase()) {
        return false;
      }
    }
    if (filters.onlyCounterPackets && item.garmentPhotoType === 'standard') {
      return false;
    }
    if (query) {
      const haystack = `${item.id} ${item.title} ${item.designer} ${item.garmentType} ${item.occasion} ${item.fabric}`.toLowerCase();
      if (!haystack.includes(query)) return false;
    }
    return true;
  });
}

const DRAPE_INSTRUCTIONS: Record<SareeDrapeStyle, string> = {
  nivi: 'Classic Nivi drape: crisp front waist pleats tucked neatly at the center navel, pleated or smoothly draped pallu diagonally across the chest and resting gracefully over the left shoulder, showing the zari border cleanly down to the floor.',
  'gujarati-seedha': 'Traditional Gujarati Seedha Pallu drape: pleats neatly arranged in front, pallu brought from the back over the right shoulder and fanned richly across the front torso displaying the full zari pallu artwork.',
  'bengali-atpoure': 'Traditional Bengali Atpoure drape: wide box-pleated skirt without narrow center pleats, broad pallu pleated over the left shoulder with the decorative border brought forward across the right shoulder.',
  'maharashtrian-nauvari': 'Traditional Maharashtrian Nauvari drape: regal nine-yard Kashta drape pleated between the legs like a dhoti skirt with crisp zari borders framing the ankles and a neatly pinned left-shoulder pallu.',
  'open-pallu': 'Open Floating Pallu drape: classic Nivi waist pleats paired with a flowing unpleated open pallu cascading softly over the left arm and shoulder to showcase the full weave and border.',
};

const BLOUSE_INSTRUCTIONS: Record<BlouseStyle, string> = {
  'matching-elbow': 'Tailored elbow-length traditional Indian silk blouse matching the saree weave with clean zari sleeve border.',
  'sleeveless-modern': 'Modern tailored sleeveless Indian blouse matching the saree palette with refined neckline.',
  'contrast-zari': 'Rich jewel-toned contrast brocade zari blouse complementing the saree border.',
  'high-neck-bridal': 'Regal embroidered high-neck bridal blouse with three-quarter zari sleeves.',
};

const VENUE_LIGHTING_INSTRUCTIONS: Record<VenueLighting, string> = {
  'showroom-neutral': 'Balanced natural showroom lighting matching Image 1 with accurate true-to-life silk colors.',
  'haldi-daylight': 'Bright, cheerful Indian morning outdoor Haldi sunlight with crisp sunlit highlights and natural breathable textile vibrance.',
  'mandap-gold': 'Warm golden evening wedding mandap lighting (soft chandelier and diya warmth) bringing out rich antique zari luster while keeping natural Indian skin tone accurate.',
  'reception-spotlight': 'Refined evening wedding reception spotlighting with crisp specular shimmer on metallic zari borders and embroidery.',
};

export function buildIndianTryOnPrompt(params: {
  outfitTitle: string;
  garmentType: string;
  garmentPhotoType: GarmentPhotoType;
  fabric?: string;
  embroidery?: string;
  styling: TryOnStylingOptions;
}): string {
  const isSaree = params.garmentType.toLowerCase().includes('saree') || params.garmentPhotoType === 'folded-saree';
  const isFolded = params.garmentPhotoType !== 'standard';

  const lines: string[] = [
    'You are an expert Indian fashion virtual try-on photography engine for a luxury showroom.',
    'Image 1 is the customer or full-body Indian model. Image 2 is the reference garment or fabric.',
    'STRICT IDENTITY & BODY PRESERVATION:',
    '- Preserve the exact face, expression, hair, skin tone, age, gender, body proportions, posture, hands, feet, and studio background of Image 1 with 100% fidelity.',
    '- Do NOT slim, reshape, whiten, age, or alter the person in Image 1.',
    `- Dress the person from Image 1 in the exact Indian garment from Image 2: "${params.outfitTitle}" (${params.garmentType}).`,
  ];

  if (params.fabric) {
    lines.push(`- Preserve true textile texture, luster, and weave: ${params.fabric}.`);
  }
  if (params.embroidery) {
    lines.push(`- Reproduce the exact border motifs, embroidery, and color palette: ${params.embroidery}.`);
  }

  if (isFolded) {
    if (params.garmentPhotoType === 'folded-saree') {
      lines.push(
        '- Image 2 shows an unopened folded saree counter packet. Accurately unfold the exact silk color, coin/buti weave, and zari temple border from Image 2 and drape it as a full 5.5-meter worn saree on the person in Image 1.',
      );
    } else if (params.garmentPhotoType === 'folded-salwar') {
      lines.push(
        `- Image 2 shows an unstitched Indian dress material packet. Tailored-stitch the exact fabric print, neckline patch, and dupatta into a fitted ${params.styling.unstitchedStyle || 'Straight Salwar Kameez with Dupatta'} worn naturally by the person in Image 1.`,
      );
    } else if (params.garmentPhotoType === 'folded-shirting') {
      lines.push(
        '- Image 2 shows a 2-piece unstitched shirting and suiting box. Tailor the shirting fabric into a crisp collared shirt and the suiting fabric into tailored formal trousers on the person in Image 1.',
      );
    } else if (params.garmentPhotoType === 'folded-kurta') {
      lines.push(
        '- Image 2 shows an unstitched Indian kurta fabric packet. Tailor it into a structured Mandarin-collar festive kurta with matching churidar pajama on the person in Image 1.',
      );
    }
  }

  if (isSaree) {
    lines.push(`- SAREE DRAPE STYLE: ${DRAPE_INSTRUCTIONS[params.styling.drapeStyle]}`);
    lines.push(`- BLOUSE DESIGN: ${BLOUSE_INSTRUCTIONS[params.styling.blouseStyle]}`);
  } else {
    const scopeMap: Record<FitScope, string> = {
      'full-outfit': 'Replace the full outfit head-to-toe with the complete reference ensemble from Image 2, maintaining authentic Indian tailoring, natural cloth gravity, and realistic shadows.',
      'top-only': 'Replace only the upper garment (kurta, shirt, blouse, or jacket) with the upper piece from Image 2 while keeping the person’s lower garment neat and harmonious.',
      'bottom-only': 'Replace only the lower garment (trouser, palazzo, lehenga skirt, or pajama) with the lower piece from Image 2 while keeping the upper garment clean.',
    };
    lines.push(`- FIT SCOPE: ${scopeMap[params.styling.fitScope]}`);
  }

  const lightingKey: VenueLighting = params.styling.venueLighting || 'showroom-neutral';
  lines.push(`- VENUE LIGHTING AMBIANCE: ${VENUE_LIGHTING_INSTRUCTIONS[lightingKey]}`);
  lines.push(
    'OUTPUT QUALITY: Photorealistic studio full-body vertical fashion photograph (3:4), realistic cloth folds, zero watermarks, zero extra text, zero extra limbs.',
  );

  return lines.join('\n');
}

export function generatePairingCode(existingCodes: Set<string>, randomFn: () => number = Math.random): string {
  for (let attempt = 0; attempt < 100; attempt += 1) {
    const num = Math.floor(1000 + randomFn() * 9000);
    const code = String(num);
    if (!existingCodes.has(code)) return code;
  }
  return String(Math.floor(1000 + (Date.now() % 9000)));
}

export function calculateOrderTotal(
  outfit: Pick<OutfitItem, 'buyPrice' | 'rentPrice' | 'stitchingPrice' | 'deposit'>,
  mode: 'buy' | 'rent' | 'stitch',
): { subtotal: number; deposit: number; total: number } {
  if (mode === 'rent') {
    return {
      subtotal: outfit.rentPrice,
      deposit: outfit.deposit,
      total: outfit.rentPrice + outfit.deposit,
    };
  }
  if (mode === 'stitch') {
    const stitchFee = outfit.stitchingPrice > 0 ? outfit.stitchingPrice : 499;
    return {
      subtotal: outfit.buyPrice + stitchFee,
      deposit: 0,
      total: outfit.buyPrice + stitchFee,
    };
  }
  return {
    subtotal: outfit.buyPrice,
    deposit: 0,
    total: outfit.buyPrice,
  };
}

/**
 * 7-day dry-cleaning & turnaround buffer collision guard for wedding rentals.
 */
export function hasRentalDateCollision(
  existingBookings: BookingInquiry[],
  outfitId: string,
  requestedDateIso: string,
  bufferDays = 7,
): { conflict: boolean; conflictingDate?: string } {
  const targetMs = Date.parse(requestedDateIso);
  if (Number.isNaN(targetMs)) return { conflict: false };

  const msPerDay = 86_400_000;
  for (const booking of existingBookings) {
    if (booking.mode !== 'rent' || booking.outfitId !== outfitId) continue;
    const existingMs = Date.parse(booking.eventDate);
    if (Number.isNaN(existingMs)) continue;
    const diffDays = Math.abs(targetMs - existingMs) / msPerDay;
    if (diffDays < bufferDays) {
      return { conflict: true, conflictingDate: booking.eventDate };
    }
  }
  return { conflict: false };
}

/**
 * Lightweight pure-JS image dimension reader (PNG / JPEG / WebP) for photo guardrail validation.
 */
export function inspectImageDimensions(buf: Uint8Array): { width: number; height: number } | null {
  if (buf.length < 24) return null;

  // PNG: 89 50 4E 47 0D 0A 1A 0A, IHDR width/height at offset 16..23
  if (buf[0] === 0x89 && buf[1] === 0x50 && buf[2] === 0x4e && buf[3] === 0x47) {
    const view = new DataView(buf.buffer, buf.byteOffset, buf.byteLength);
    return { width: view.getUint32(16, false), height: view.getUint32(20, false) };
  }

  // JPEG: FF D8
  if (buf[0] === 0xff && buf[1] === 0xd8) {
    let offset = 2;
    while (offset + 9 < buf.length) {
      if (buf[offset] !== 0xff) {
        offset += 1;
        continue;
      }
      const marker = buf[offset + 1];
      if (marker === 0xd8 || marker === 0xd9 || marker === 0x01) {
        offset += 2;
        continue;
      }
      const length = (buf[offset + 2] << 8) | buf[offset + 3];
      if (length < 2) break;
      const isSof =
        (marker >= 0xc0 && marker <= 0xc3) ||
        (marker >= 0xc5 && marker <= 0xc7) ||
        (marker >= 0xc9 && marker <= 0xcb) ||
        (marker >= 0xcd && marker <= 0xcf);
      if (isSof && offset + 8 < buf.length) {
        const height = (buf[offset + 5] << 8) | buf[offset + 6];
        const width = (buf[offset + 7] << 8) | buf[offset + 8];
        return { width, height };
      }
      offset += 2 + length;
    }
  }

  // WebP: RIFF....WEBP
  if (
    buf[0] === 0x52 &&
    buf[1] === 0x49 &&
    buf[2] === 0x46 &&
    buf[3] === 0x46 &&
    buf[8] === 0x57 &&
    buf[9] === 0x45 &&
    buf[10] === 0x42 &&
    buf[11] === 0x50
  ) {
    // VP8X
    if (buf[12] === 0x56 && buf[13] === 0x50 && buf[14] === 0x38 && buf[15] === 0x58 && buf.length >= 30) {
      const width = 1 + (buf[24] | (buf[25] << 8) | (buf[26] << 16));
      const height = 1 + (buf[27] | (buf[28] << 8) | (buf[29] << 16));
      return { width, height };
    }
  }

  return null;
}

export function evaluateCustomerPhotoGuardrail(width: number, height: number): GuardrailResult {
  const warnings: string[] = [];
  const aspectRatio = height > 0 ? Number((width / height).toFixed(2)) : 0;

  if (width < 320 || height < 420) {
    warnings.push('Image resolution is low; use a clear vertical full-body photo for sharpest saree drape.');
  }
  if (aspectRatio > 1.15) {
    warnings.push('Landscape photo detected; portrait full-body framing works best for head-to-toe Indian ethnic wear.');
  }

  return {
    passed: warnings.length === 0,
    width,
    height,
    aspectRatio,
    warnings,
  };
}

/**
 * Formula-injection safe CSV cell escaper (prevents =, +, -, @ execution in Excel/Sheets).
 */
export function escapeCsvCell(raw: string | number | null | undefined): string {
  const str = String(raw ?? '');
  const formulaSafe = /^[=+\-@\t\r]/.test(str) ? `'${str}` : str;
  if (/[",\n\r]/.test(formulaSafe)) {
    return `"${formulaSafe.replace(/"/g, '""')}"`;
  }
  return formulaSafe;
}

export function buildBookingsCsv(bookings: BookingInquiry[]): string {
  const headers = [
    'Booking ID',
    'Mode',
    'Status',
    'Outfit SKU',
    'Outfit Title',
    'Customer Name',
    'Phone',
    'Size',
    'Event Date',
    'Total INR',
    'Created At',
  ];
  const rows = bookings.map((b) =>
    [
      b.id,
      b.mode,
      b.status || 'pending',
      b.outfitId,
      b.outfitTitle,
      b.customerName,
      b.phone,
      b.size,
      b.eventDate,
      b.totalAmount,
      b.createdAt,
    ]
      .map(escapeCsvCell)
      .join(','),
  );
  return [headers.join(','), ...rows].join('\n');
}

export function buildWhatsAppShareUrl(params: {
  whatsappNumber?: string;
  storeName: string;
  outfitTitle: string;
  shareUrl: string;
  drapeStyle?: string;
}): string {
  const digits = (params.whatsappNumber || '').replace(/[^0-9]/g, '');
  const drapeNote = params.drapeStyle ? ` (${params.drapeStyle.replace(/-/g, ' ')} drape)` : '';
  const text = `Namaste from ${params.storeName}! Check out this virtual try-on look: ${params.outfitTitle}${drapeNote}. View & try online: ${params.shareUrl}`;
  const encoded = encodeURIComponent(text);
  if (digits.length >= 10) {
    return `https://wa.me/${digits}?text=${encoded}`;
  }
  return `https://wa.me/?text=${encoded}`;
}

export interface UsageAnalyticsSummary {
  monthCount: number;
  monthlyQuota: number;
  percentUsed: number;
  remaining: number;
  bySource: { studio: number; kiosk: number; remote: number };
  topGarments: { title: string; count: number }[];
  topDrapes: { drape: string; count: number }[];
}

export function computeUsageAnalytics(
  events: Array<{
    monthKey: string;
    outfitTitle: string;
    drapeStyle: string;
    source: 'studio' | 'kiosk' | 'remote';
  }>,
  monthlyQuota: number,
  currentMonthKey: string,
): UsageAnalyticsSummary {
  const safeQuota = Math.max(1, monthlyQuota);
  const currentMonthEvents = events.filter((e) => e.monthKey === currentMonthKey);
  const monthCount = currentMonthEvents.length;
  const percentUsed = Math.min(100, Math.round((monthCount / safeQuota) * 100));
  const remaining = Math.max(0, safeQuota - monthCount);

  const bySource = { studio: 0, kiosk: 0, remote: 0 };
  const garmentCounts = new Map<string, number>();
  const drapeCounts = new Map<string, number>();

  for (const ev of events) {
    bySource[ev.source] = (bySource[ev.source] || 0) + 1;
    garmentCounts.set(ev.outfitTitle, (garmentCounts.get(ev.outfitTitle) || 0) + 1);
    drapeCounts.set(ev.drapeStyle, (drapeCounts.get(ev.drapeStyle) || 0) + 1);
  }

  const topGarments = [...garmentCounts.entries()]
    .sort((a, b) => b[1] - a[1])
    .slice(0, 5)
    .map(([title, count]) => ({ title, count }));

  const topDrapes = [...drapeCounts.entries()]
    .sort((a, b) => b[1] - a[1])
    .slice(0, 5)
    .map(([drape, count]) => ({ drape, count }));

  return {
    monthCount,
    monthlyQuota: safeQuota,
    percentUsed,
    remaining,
    bySource,
    topGarments,
    topDrapes,
  };
}

/**
 * Pure sliding-window rate limiter for Express API guardrails.
 */
export class SlidingWindowRateLimiter {
  private readonly maxRequests: number;
  private readonly windowMs: number;
  private readonly nowFn: () => number;
  private readonly buckets = new Map<string, number[]>();

  constructor(maxRequests: number, windowMs: number, nowFn: () => number = Date.now) {
    this.maxRequests = maxRequests;
    this.windowMs = windowMs;
    this.nowFn = nowFn;
  }

  check(key: string): { allowed: boolean; remaining: number; retryAfterSec: number } {
    const now = this.nowFn();
    const cutoff = now - this.windowMs;
    const prev = this.buckets.get(key) ?? [];
    const active = prev.filter((ts) => ts > cutoff);

    if (active.length >= this.maxRequests) {
      this.buckets.set(key, active);
      const oldest = active[0] ?? now;
      const retryAfterSec = Math.max(1, Math.ceil((oldest + this.windowMs - now) / 1000));
      return { allowed: false, remaining: 0, retryAfterSec };
    }

    active.push(now);
    this.buckets.set(key, active);
    return {
      allowed: true,
      remaining: Math.max(0, this.maxRequests - active.length),
      retryAfterSec: 0,
    };
  }
}

export interface FamilyPollTallyItem {
  optionId: string;
  count: number;
  percent: number;
  isLeader: boolean;
}

export function tallyFamilyPoll(
  options: Pick<FamilyPollOption, 'id'>[],
  votes: Pick<FamilyPollVote, 'optionId'>[],
): { totalVotes: number; leadingOptionId: string | null; breakdown: FamilyPollTallyItem[] } {
  const counts = new Map<string, number>();
  for (const opt of options) counts.set(opt.id, 0);
  for (const v of votes) {
    if (counts.has(v.optionId)) {
      counts.set(v.optionId, (counts.get(v.optionId) || 0) + 1);
    }
  }

  const totalVotes = [...counts.values()].reduce((sum, n) => sum + n, 0);
  let maxVotes = 0;
  let leadingOptionId: string | null = null;
  for (const [id, count] of counts.entries()) {
    if (count > maxVotes) {
      maxVotes = count;
      leadingOptionId = id;
    }
  }

  const breakdown: FamilyPollTallyItem[] = options.map((opt) => {
    const count = counts.get(opt.id) || 0;
    const percent = totalVotes > 0 ? Math.round((count / totalVotes) * 100) : 0;
    return {
      optionId: opt.id,
      count,
      percent,
      isLeader: maxVotes > 0 && count === maxVotes,
    };
  });

  return { totalVotes, leadingOptionId, breakdown };
}

export function buildFamilyVoteWhatsAppUrl(params: {
  storeName: string;
  pollTitle: string;
  occasion: string;
  voteUrl: string;
}): string {
  const text = `Namaste Family! Help us finalize our ${params.occasion} look at ${params.storeName}.\n\n"${params.pollTitle}"\n\nTap to view all shortlisted looks & cast your vote live:\n${params.voteUrl}`;
  return `https://wa.me/?text=${encodeURIComponent(text)}`;
}

export function buildMasterjiWhatsAppUrl(spec: MasterjiSpecCard, phone?: string): string {
  const digits = (phone || '').replace(/[^0-9]/g, '');
  const lines = [
    `*MASTERJI TAILORING PARCHI — ${spec.storeName}*`,
    `Guest: ${spec.customerName || 'Walk-in Guest'}`,
    `Outfit: ${spec.outfitTitle} (${spec.outfitId})`,
    `Type / Fabric: ${spec.garmentType} · ${spec.fabric}`,
    `Blouse Back-Neck: ${spec.blouseBackNeck}`,
    `Sleeves: ${spec.sleeveStyle}`,
    `Drape / Cut: ${spec.drapeOrSilhouette}`,
    `Measurements (in): Chest/Bust ${spec.bustInches || 'TBD'} | Waist ${spec.waistInches || 'TBD'} | Length ${spec.lengthInches || 'TBD'} | Shoulder ${spec.shoulderInches || 'TBD'}`,
    spec.deliveryDate ? `Trial / Delivery Date: ${spec.deliveryDate}` : '',
    spec.notes ? `Masterji Notes: ${spec.notes}` : '',
  ].filter(Boolean);
  const encoded = encodeURIComponent(lines.join('\n'));
  return digits.length >= 10 ? `https://wa.me/${digits}?text=${encoded}` : `https://wa.me/?text=${encoded}`;
}

export function buildDigitalParchiWhatsAppUrl(params: {
  customerPhone?: string;
  storeName: string;
  city: string;
  storeWhatsapp?: string;
  outfitTitle: string;
  skuId: string;
  price: number;
  drapeStyle: string;
  shareUrl: string;
}): string {
  const digits = (params.customerPhone || '').replace(/[^0-9]/g, '');
  const lines = [
    `Namaste from *${params.storeName}* (${params.city})!`,
    `Digital Showroom Parchi:`,
    `• Piece: ${params.outfitTitle} (${params.skuId})`,
    `• Price: ₹${params.price.toLocaleString('en-IN')}`,
    `• Styling: ${params.drapeStyle.replace(/-/g, ' ')}`,
    `• View / Try again: ${params.shareUrl}`,
    params.storeWhatsapp ? `• Showroom Desk: +${params.storeWhatsapp.replace(/[^0-9]/g, '')}` : '',
  ].filter(Boolean);
  const encoded = encodeURIComponent(lines.join('\n'));
  return digits.length >= 10 ? `https://wa.me/${digits}?text=${encoded}` : `https://wa.me/?text=${encoded}`;
}

/**
 * Generates a deterministic cache key ONLY for standard Studio Model + Catalog SKU pairs.
 * Returns null whenever a private guest photo or raw uploaded garment scan is present (DPDP privacy).
 */
export function computeTryOnCacheKey(params: {
  modelId?: string | null;
  outfitId?: string | null;
  hasCustomCustomerPhoto: boolean;
  hasCustomGarmentPhoto: boolean;
  drapeStyle: string;
  blouseStyle: string;
  fitScope: string;
  venueLighting: string;
  unstitchedStyle?: string;
}): string | null {
  if (params.hasCustomCustomerPhoto || params.hasCustomGarmentPhoto) {
    return null;
  }
  const modelId = (params.modelId || '').trim();
  const outfitId = (params.outfitId || '').trim();
  if (!modelId || !outfitId) {
    return null;
  }
  const raw = [
    'v1',
    modelId,
    outfitId,
    params.drapeStyle || 'nivi',
    params.blouseStyle || 'matching-elbow',
    params.fitScope || 'full-outfit',
    params.venueLighting || 'showroom-neutral',
    params.unstitchedStyle || '',
  ].join('|');

  let hash = 2166136261;
  for (let i = 0; i < raw.length; i += 1) {
    hash ^= raw.charCodeAt(i);
    hash = Math.imul(hash, 16777619);
  }
  const hex = (hash >>> 0).toString(16).padStart(8, '0');
  const safeIds = `${modelId}_${outfitId}`.replace(/[^a-zA-Z0-9_-]/g, '');
  return `tc_${safeIds}_${hex}`;
}

export function escapeHtmlMeta(value: string): string {
  return String(value || '')
    .replace(/&/g, '&amp;')
    .replace(/"/g, '&quot;')
    .replace(/'/g, '&#39;')
    .replace(/</g, '&lt;')
    .replace(/>/g, '&gt;');
}

const WEDDING_MODEL_IDS = ['f4', 'f5', 'f2', 'f6', 'f3', 'm2'] as const;
const DAILY_MODEL_IDS = ['f1', 'f7', 'm1', 'm3', 'm4'] as const;
const FAMILY_MODEL_IDS = ['s3', 's4', 's1', 's2', 'k3', 'k1', 'k2'] as const;

const WEDDING_OUTFIT_IDS = [
  'SV-110',
  'SV-129',
  'SV-102',
  'SV-133',
  'SV-101',
  'SV-117',
  'SV-130',
  'SV-113',
  'SV-114',
  'SV-135',
  'SV-136',
  'SV-106',
  'SV-103',
  'SV-108',
  'SV-138',
  'SV-104',
  'SV-109',
  'SV-111',
] as const;

const DAILY_OUTFIT_IDS = [
  'SV-125',
  'SV-126',
  'SV-131',
  'SV-127',
  'SV-115',
  'SV-116',
  'SV-112',
  'SV-119',
  'SV-128',
  'SV-118',
] as const;

const FAMILY_OUTFIT_IDS = [
  'SV-124',
  'SV-132',
  'SV-123',
  'SV-134',
  'SV-137',
  'SV-120',
  'SV-121',
  'SV-122',
  'SV-107',
  'SV-105',
] as const;

const ALL_CURATED_OUTFIT_IDS = new Set<string>([
  ...WEDDING_OUTFIT_IDS,
  ...DAILY_OUTFIT_IDS,
  ...FAMILY_OUTFIT_IDS,
]);

export function getShowroomModeForModel(modelId: string): AppTheme {
  if ((DAILY_MODEL_IDS as readonly string[]).includes(modelId)) return 'general';
  if ((FAMILY_MODEL_IDS as readonly string[]).includes(modelId)) return 'mirror';
  return 'wedding';
}

export function getShowroomModeForOutfit(outfit: Pick<OutfitItem, 'id' | 'garmentType' | 'shoppingSegment'>): AppTheme {
  if ((DAILY_OUTFIT_IDS as readonly string[]).includes(outfit.id)) return 'general';
  if ((FAMILY_OUTFIT_IDS as readonly string[]).includes(outfit.id)) return 'mirror';
  if ((WEDDING_OUTFIT_IDS as readonly string[]).includes(outfit.id)) return 'wedding';

  // Custom shopkeeper SKUs added dynamically
  if (outfit.garmentType.toLowerCase().includes('kids')) return 'mirror';
  if (outfit.shoppingSegment === 'daily_wear') return 'general';
  return 'wedding';
}

export interface ShowroomWorldData {
  mode: AppTheme;
  models: StudioModel[];
  outfits: OutfitItem[];
  defaultModelId: string;
  defaultOutfitId: string;
  defaultLighting: VenueLighting;
}

const ALL_CURATED_MODEL_IDS = new Set<string>([
  ...WEDDING_MODEL_IDS,
  ...DAILY_MODEL_IDS,
  ...FAMILY_MODEL_IDS,
]);

export function getShowroomWorldData(
  mode: AppTheme,
  allModels: StudioModel[],
  allCatalog: OutfitItem[],
  forceIncludeOutfitId?: string | null,
): ShowroomWorldData {
  const modelOrder: readonly string[] =
    mode === 'general' ? DAILY_MODEL_IDS : mode === 'mirror' ? FAMILY_MODEL_IDS : WEDDING_MODEL_IDS;

  const orderedModels: StudioModel[] = [];
  for (const id of modelOrder) {
    const found = allModels.find((m) => m.id === id);
    if (found) orderedModels.push(found);
  }
  // Include any custom/extra models not in standard IDs according to demographic area
  for (const m of allModels) {
    if (ALL_CURATED_MODEL_IDS.has(m.id) || orderedModels.some((x) => x.id === m.id)) continue;
    if (mode === 'mirror' && (m.modelArea === '50+ & Seniors' || m.modelArea === 'Kids')) {
      orderedModels.push(m);
    } else if (mode === 'wedding' && m.modelArea !== '50+ & Seniors' && m.modelArea !== 'Kids') {
      orderedModels.push(m);
    }
  }

  const outfitOrder: readonly string[] =
    mode === 'general' ? DAILY_OUTFIT_IDS : mode === 'mirror' ? FAMILY_OUTFIT_IDS : WEDDING_OUTFIT_IDS;

  const orderedOutfits: OutfitItem[] = [];
  // First surface custom shopkeeper SKUs matching this showroom mode (or explicitly active)
  for (const item of allCatalog) {
    if (ALL_CURATED_OUTFIT_IDS.has(item.id)) continue;
    const itemMode = getShowroomModeForOutfit(item);
    if (itemMode === mode || (forceIncludeOutfitId && item.id === forceIncludeOutfitId)) {
      orderedOutfits.push(item);
    }
  }
  // Next add curated outfits in flagship order
  for (const id of outfitOrder) {
    const found = allCatalog.find((o) => o.id === id);
    if (found && !orderedOutfits.some((x) => x.id === found.id)) {
      orderedOutfits.push(found);
    }
  }

  const defaultModelId =
    (mode === 'general' ? 'f1' : mode === 'mirror' ? 's3' : 'f4');
  const defaultOutfitId =
    (mode === 'general' ? 'SV-125' : mode === 'mirror' ? 'SV-124' : 'SV-110');
  const defaultLighting: VenueLighting =
    mode === 'general' ? 'showroom-neutral' : mode === 'mirror' ? 'haldi-daylight' : 'mandap-gold';

  return {
    mode,
    models: orderedModels.length > 0 ? orderedModels : allModels,
    outfits: orderedOutfits.length > 0 ? orderedOutfits : allCatalog,
    defaultModelId: orderedModels.find((m) => m.id === defaultModelId)?.id || orderedModels[0]?.id || 'f4',
    defaultOutfitId: orderedOutfits.find((o) => o.id === defaultOutfitId)?.id || orderedOutfits[0]?.id || 'SV-110',
    defaultLighting,
  };
}

export interface PostgresTableSpec {
  tableName: string;
  primaryKey: string;
  keyColumns: string;
  indexesAndLocks: string;
  purposeEn: string;
  purposeHi: string;
}

export const POSTGRES_SCHEMA_TABLES: readonly PostgresTableSpec[] = [
  {
    tableName: 'users',
    primaryKey: 'id (TEXT)',
    keyColumns: 'login_id UNIQUE, display_name, password_hash (scrypt), role (admin | member)',
    indexesAndLocks: 'idx_users_login_id · idx_users_role · pg_advisory_xact_lock(7864201)',
    purposeEn: 'Showroom owner, counter staff & customer Login ID accounts. First registered account atomically claims Admin.',
    purposeHi: 'शो-रूम मालिक, काउंटर स्टाफ और ग्राहकों के लॉगिन अकाउंट। पहला रजिस्टर होने वाला अकाउंट अपने-आप Admin बनता है।',
  },
  {
    tableName: 'sessions',
    primaryKey: 'id (TEXT)',
    keyColumns: 'user_id FK -> users(id) ON DELETE CASCADE, expires_at (BIGINT), created_at',
    indexesAndLocks: 'idx_sessions_user_id · idx_sessions_expires_at',
    purposeEn: '7-day HMAC-signed Bearer sessions with instant server-side logout revocation.',
    purposeHi: '7-दिन के सुरक्षित सेशन टोकन और तुरंत लॉगआउट रिवोकेशन।',
  },
  {
    tableName: 'store_config',
    primaryKey: 'id (TEXT = flagship)',
    keyColumns: 'store_name, city, whatsapp_number, default_theme, watermark_text, monthly_quota',
    indexesAndLocks: 'Upsert on flagship row',
    purposeEn: 'White-label showroom branding, WhatsApp desk number, default department & monthly AI try-on quota.',
    purposeHi: 'दुकान का नाम, शहर, WhatsApp नंबर, डिफ़ॉल्ट विभाग और मासिक AI ट्राई-ऑन कोटा।',
  },
  {
    tableName: 'custom_outfits',
    primaryKey: 'id (TEXT)',
    keyColumns: 'title, garment_type, shopping_segment, garment_photo_type, buy_price, rent_price, stitching_price, image_url',
    indexesAndLocks: 'idx_custom_outfits_created_at',
    purposeEn: 'Live counter SKUs — folded sarees, unstitched thaans & boutique pieces uploaded by showroom staff.',
    purposeHi: 'काउंटर से जोड़ी गई साड़ियाँ, बिना सिले थान और बुटीक के नए पीस व रेट।',
  },
  {
    tableName: 'bookings',
    primaryKey: 'id (TEXT)',
    keyColumns: 'outfit_id, customer_name, phone, mode (buy | rent | stitch), event_date, total_amount, status',
    indexesAndLocks: 'idx_bookings_outfit_mode_date · idx_bookings_owner_user_id · idx_bookings_created_at',
    purposeEn: 'Buy, 3-day wedding rental (with ±3 day date-collision guard) & custom tailoring reservations.',
    purposeHi: 'खरीद, 3-दिन वेडिंग रेंटल (तारीख क्लैश सुरक्षा सहित) और कस्टम सिलाई बुकिंग।',
  },
  {
    tableName: 'usage_events',
    primaryKey: 'id (TEXT)',
    keyColumns: 'outfit_id, garment_type, drape_style, source (studio | kiosk | remote), month_key',
    indexesAndLocks: 'idx_usage_events_month_key · idx_usage_events_created_at',
    purposeEn: 'DPDP-safe anonymized try-on metering & drape popularity analytics (never stores guest photos).',
    purposeHi: 'ग्राहक की फोटो सेव किए बिना मासिक ट्राई-ऑन काउंट और सबसे लोकप्रिय साड़ी/ड्रेप एनालिटिक्स।',
  },
  {
    tableName: 'family_polls',
    primaryKey: 'id (TEXT = FV-XXXXXX)',
    keyColumns: 'title, occasion, created_by_label, store_name, options_json (JSONB)',
    indexesAndLocks: 'Primary key lookup + recent 20 index scan',
    purposeEn: 'WhatsApp Family Vote polls storing 2–4 shortlisted looks as native PostgreSQL JSONB.',
    purposeHi: 'WhatsApp फ़ैमिली वोटिंग पोल जिसमें 2–4 शॉर्टलिस्टेड लुक्स JSONB में सेव होते हैं।',
  },
  {
    tableName: 'family_poll_votes',
    primaryKey: 'id (TEXT)',
    keyColumns: 'poll_id FK -> family_polls(id) ON DELETE CASCADE, option_id, voter_name, relation, comment',
    indexesAndLocks: 'idx_family_poll_votes_poll_id',
    purposeEn: 'Real-time votes & blessings from parents, sisters & relatives on shared WhatsApp shortlist links.',
    purposeHi: 'रिश्तेदारों और परिवार के सदस्यों के लाइव वोट और कमेंट।',
  },
];

export interface ProductionEnvSpec {
  key: string;
  required: boolean;
  example: string;
  purposeEn: string;
  purposeHi: string;
}

export const PRODUCTION_ENV_SPECS: readonly ProductionEnvSpec[] = [
  {
    key: 'DATABASE_URL',
    required: true,
    example: 'postgresql://shaadivastra:STRONG_PASSWORD@127.0.0.1:5432/shaadivastra',
    purposeEn: 'Switches backend automatically to PostgreSQL 14+ connection pool (falls back to SQLite only if empty).',
    purposeHi: 'डालते ही सर्वर अपने-आप PostgreSQL 14+ से जुड़ जाता है (खाली छोड़ने पर लोकल SQLite चलता है)।',
  },
  {
    key: 'GEMINI_API_KEY',
    required: true,
    example: 'AIzaSy... (Billing-enabled Gemini API key)',
    purposeEn: 'Powers live gemini-3.1-flash-lite-image virtual drape & gemini-4-hydrogen Hindi/English stylist.',
    purposeHi: 'लाइव फोटो ट्राई-ऑन (gemini-3.1-flash-lite-image) और हिंदी/इंग्लिश स्टाइलिस्ट के लिए ज़रूरी।',
  },
  {
    key: 'AUTH_SESSION_SECRET',
    required: true,
    example: '64-char hex from: openssl rand -hex 32',
    purposeEn: 'Signs 7-day staff & admin Bearer tokens so logins survive server restarts.',
    purposeHi: 'सर्वर रीस्टार्ट होने पर भी एडमिन व स्टाफ लॉगिन सुरक्षित रखने की 64-अक्षर सीक्रेट की।',
  },
  {
    key: 'APP_URL',
    required: true,
    example: 'https://showroom.yourdomain.com',
    purposeEn: 'Public HTTPS URL encoded into 9:16 Kiosk TV pairing QR codes, WhatsApp Parchi & Family Vote links.',
    purposeHi: 'कियोस्क QR कोड, डिजिटल पर्ची और WhatsApp फ़ैमिली वोट लिंक के लिए आपका HTTPS डोमेन।',
  },
  {
    key: 'PGSSLMODE',
    required: false,
    example: 'require (for managed cloud Postgres; leave empty on local 127.0.0.1 VPS)',
    purposeEn: 'Enables TLS encryption when connecting to external managed PostgreSQL (RDS, Neon, Supabase, Cloud SQL).',
    purposeHi: 'अगर PostgreSQL किसी क्लाउड सर्वर (RDS/Neon/Supabase) पर है तो SSL के लिए require लिखें।',
  },
  {
    key: 'PORT',
    required: false,
    example: '3000',
    purposeEn: 'Internal Node.js Express port proxied behind Nginx / Cloudflare HTTPS.',
    purposeHi: 'Node.js सर्वर का इंटरनल पोर्ट जिसके आगे Nginx HTTPS चलता है।',
  },
];



