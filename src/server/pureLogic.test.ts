import test from 'node:test';
import assert from 'node:assert/strict';
import { INITIAL_CATALOG } from '../data/catalog';
import {
  SlidingWindowRateLimiter,
  buildBookingsCsv,
  buildDigitalParchiWhatsAppUrl,
  buildFamilyVoteWhatsAppUrl,
  buildIndianTryOnPrompt,
  buildMasterjiWhatsAppUrl,
  buildWhatsAppShareUrl,
  calculateOrderTotal,
  computeUsageAnalytics,
  escapeCsvCell,
  evaluateCustomerPhotoGuardrail,
  filterCatalog,
  generatePairingCode,
  hasRentalDateCollision,
  inspectImageDimensions,
  tallyFamilyPoll,
} from './pureLogic';
import type { BookingInquiry, FamilyPoll } from '../types';

test('filterCatalog filters by wedding vs daily segment, gender, kids, counter packets, and search', () => {
  const daily = filterCatalog(INITIAL_CATALOG, { segment: 'daily_wear' });
  assert.ok(daily.length >= 6);
  assert.ok(daily.every((item) => item.shoppingSegment === 'daily_wear'));

  const packets = filterCatalog(INITIAL_CATALOG, { onlyCounterPackets: true });
  assert.ok(packets.length >= 5);
  assert.ok(packets.every((item) => item.garmentPhotoType !== 'standard'));

  const kids = filterCatalog(INITIAL_CATALOG, { garmentType: 'Kids' });
  assert.equal(kids.length, 2);

  const searchSaree = filterCatalog(INITIAL_CATALOG, { search: 'kanjeevaram' });
  assert.ok(searchSaree.some((item) => item.id === 'SV-110'));
});

test('buildIndianTryOnPrompt includes regional saree drape and folded counter-packet instructions', () => {
  const prompt = buildIndianTryOnPrompt({
    outfitTitle: 'Folded Peacock-Blue Zari Saree',
    garmentType: 'Saree',
    garmentPhotoType: 'folded-saree',
    fabric: 'Pure Mulberry Silk',
    embroidery: '4-Inch Gold Temple Border',
    styling: {
      drapeStyle: 'gujarati-seedha',
      blouseStyle: 'contrast-zari',
      fitScope: 'full-outfit',
    },
  });

  assert.match(prompt, /unopened folded saree/i);
  assert.match(prompt, /Gujarati Seedha Pallu/i);
  assert.match(prompt, /contrast brocade zari blouse/i);
  assert.match(prompt, /Preserve the exact face/i);
});

test('generatePairingCode produces unique 4-digit codes', () => {
  const existing = new Set(['1000', '2000']);
  const code = generatePairingCode(existing, () => 0.42);
  assert.equal(code.length, 4);
  assert.ok(!existing.has(code));
});

test('calculateOrderTotal computes buy, rent with deposit, and custom stitching totals', () => {
  const sample = { buyPrice: 1899, rentPrice: 699, stitchingPrice: 249, deposit: 2000 };
  assert.deepEqual(calculateOrderTotal(sample, 'buy'), { subtotal: 1899, deposit: 0, total: 1899 });
  assert.deepEqual(calculateOrderTotal(sample, 'rent'), { subtotal: 699, deposit: 2000, total: 2699 });
  assert.deepEqual(calculateOrderTotal(sample, 'stitch'), { subtotal: 2148, deposit: 0, total: 2148 });
});

test('hasRentalDateCollision enforces 7-day turnaround buffer only on rental bookings', () => {
  const bookings: BookingInquiry[] = [
    {
      id: 'b1',
      outfitId: 'SV-102',
      outfitTitle: 'Crimson Bridal Lehenga',
      customerName: 'Aditi',
      phone: '9876543210',
      mode: 'rent',
      eventDate: '2026-12-15',
      size: 'M (36)',
      totalAmount: 12499,
      createdAt: '2026-12-04T00:00:00Z',
    },
    {
      id: 'b2',
      outfitId: 'SV-101',
      outfitTitle: 'Ivory Sherwani',
      customerName: 'Rohan',
      phone: '9876543211',
      mode: 'buy',
      eventDate: '2026-12-15',
      size: 'L (42)',
      totalAmount: 28500,
      createdAt: '2026-12-04T00:00:00Z',
    },
  ];

  assert.equal(hasRentalDateCollision(bookings, 'SV-102', '2026-12-18').conflict, true);
  assert.equal(hasRentalDateCollision(bookings, 'SV-102', '2026-12-23').conflict, false);
  assert.equal(hasRentalDateCollision(bookings, 'SV-101', '2026-12-16').conflict, false);
});

test('inspectImageDimensions and evaluateCustomerPhotoGuardrail validate portrait PNG header', () => {
  const png = new Uint8Array(24);
  png.set([0x89, 0x50, 0x4e, 0x47, 0x0d, 0x0a, 0x1a, 0x0a], 0);
  const view = new DataView(png.buffer);
  view.setUint32(16, 768, false);
  view.setUint32(20, 1024, false);

  const dims = inspectImageDimensions(png);
  assert.deepEqual(dims, { width: 768, height: 1024 });

  const portraitCheck = evaluateCustomerPhotoGuardrail(768, 1024);
  assert.equal(portraitCheck.passed, true);

  const landscapeLowRes = evaluateCustomerPhotoGuardrail(280, 200);
  assert.equal(landscapeLowRes.passed, false);
  assert.equal(landscapeLowRes.warnings.length, 2);
});

test('escapeCsvCell and buildBookingsCsv neutralize spreadsheet formula injection', () => {
  assert.equal(escapeCsvCell('=CMD|test'), "'=CMD|test");
  assert.equal(escapeCsvCell('+91 98765'), "'+91 98765");
  assert.equal(escapeCsvCell('Silk, Zari "Royal"'), '"Silk, Zari ""Royal"""');

  const csv = buildBookingsCsv([
    {
      id: 'BK-10001',
      outfitId: 'SV-110',
      outfitTitle: 'Kanjeevaram, Gold',
      customerName: '=HYPERLINK("bad")',
      phone: '9876543210',
      mode: 'rent',
      status: 'confirmed',
      eventDate: '2026-12-20',
      size: 'Free Size',
      totalAmount: 14500,
      createdAt: '2026-12-04T09:00:00Z',
    },
  ]);

  assert.match(csv, /^Booking ID,Mode,Status,/);
  assert.ok(csv.includes('"\'=HYPERLINK(""bad"")"'));
  assert.ok(csv.includes('"Kanjeevaram, Gold"'));
});

test('buildWhatsAppShareUrl formats clean wa.me deep link with sanitized phone digits', () => {
  const withPhone = buildWhatsAppShareUrl({
    whatsappNumber: '+91 98765-43210',
    storeName: 'Royal Banaras House',
    outfitTitle: 'Crimson Kanjeevaram Saree',
    shareUrl: 'https://example.com/?outfit=SV-110',
    drapeStyle: 'gujarati-seedha',
  });
  assert.ok(withPhone.startsWith('https://wa.me/919876543210?text='));
  assert.match(decodeURIComponent(withPhone), /Royal Banaras House/);
  assert.match(decodeURIComponent(withPhone), /gujarati seedha drape/);

  const withoutPhone = buildWhatsAppShareUrl({
    storeName: 'ShaadiVastra',
    outfitTitle: 'Ivory Sherwani',
    shareUrl: 'https://example.com/?outfit=SV-101',
  });
  assert.ok(withoutPhone.startsWith('https://wa.me/?text='));
});

test('computeUsageAnalytics calculates monthly quota usage, channel totals, and top rankings', () => {
  const summary = computeUsageAnalytics(
    [
      { monthKey: '2026-12', outfitTitle: 'Banarasi Saree', drapeStyle: 'nivi', source: 'studio' },
      { monthKey: '2026-12', outfitTitle: 'Banarasi Saree', drapeStyle: 'gujarati-seedha', source: 'kiosk' },
      { monthKey: '2026-11', outfitTitle: 'Ivory Sherwani', drapeStyle: 'nivi', source: 'remote' },
    ],
    100,
    '2026-12',
  );

  assert.equal(summary.monthCount, 2);
  assert.equal(summary.percentUsed, 2);
  assert.equal(summary.remaining, 98);
  assert.deepEqual(summary.bySource, { studio: 1, kiosk: 1, remote: 1 });
  assert.equal(summary.topGarments[0].title, 'Banarasi Saree');
  assert.equal(summary.topGarments[0].count, 2);
});

test('SlidingWindowRateLimiter enforces per-IP quota and resets after window expires', () => {
  let now = 10_000;
  const limiter = new SlidingWindowRateLimiter(2, 60_000, () => now);

  assert.equal(limiter.check('1.2.3.4').allowed, true);
  assert.equal(limiter.check('1.2.3.4').allowed, true);
  const blocked = limiter.check('1.2.3.4');
  assert.equal(blocked.allowed, false);
  assert.ok(blocked.retryAfterSec >= 59);

  // Independent client key is still allowed
  assert.equal(limiter.check('5.6.7.8').allowed, true);

  // Advance clock past window
  now += 61_000;
  assert.equal(limiter.check('1.2.3.4').allowed, true);
});

test('buildIndianTryOnPrompt injects Indian venue lighting instructions when specified', () => {
  const mandapPrompt = buildIndianTryOnPrompt({
    outfitTitle: 'Crimson Kanjeevaram Saree',
    garmentType: 'Saree',
    garmentPhotoType: 'standard',
    styling: {
      drapeStyle: 'nivi',
      blouseStyle: 'matching-elbow',
      fitScope: 'full-outfit',
      venueLighting: 'mandap-gold',
    },
  });
  assert.match(mandapPrompt, /VENUE LIGHTING AMBIANCE/i);
  assert.match(mandapPrompt, /Warm golden evening wedding mandap lighting/i);

  const haldiPrompt = buildIndianTryOnPrompt({
    outfitTitle: 'Mustard Haldi Lehenga',
    garmentType: 'Lehenga',
    garmentPhotoType: 'standard',
    styling: {
      drapeStyle: 'nivi',
      blouseStyle: 'matching-elbow',
      fitScope: 'full-outfit',
      venueLighting: 'haldi-daylight',
    },
  });
  assert.match(haldiPrompt, /Haldi/i);
});

test('tallyFamilyPoll computes accurate counts, percentages, and leader option', () => {
  const poll: FamilyPoll = {
    id: 'FV-TEST01',
    title: 'Ananya Bridal Saree Vote',
    createdByLabel: 'Ananya',
    occasion: 'Wedding',
    storeName: 'Royal Banaras House',
    options: [
      { id: 'opt-1', outfitId: 'SV-110', title: 'Crimson Kanjeevaram', subtitle: 'Nivi drape', price: 24500, imageUrl: '/a.jpg' },
      { id: 'opt-2', outfitId: 'SV-111', title: 'Emerald Banarasi', subtitle: 'Seedha pallu', price: 28000, imageUrl: '/b.jpg' },
    ],
    votes: [
      { id: 'v1', optionId: 'opt-2', voterName: 'Sunita Maa', relation: 'Mother / Maa', comment: 'Zari border is royal', createdAt: '2026-12-04T10:00:00Z' },
      { id: 'v2', optionId: 'opt-2', voterName: 'Priya Didi', relation: 'Sister / Didi', comment: 'Best for pheras', createdAt: '2026-12-04T10:01:00Z' },
      { id: 'v3', optionId: 'opt-1', voterName: 'Rohan', relation: 'Fiancé / Partner', comment: '', createdAt: '2026-12-04T10:02:00Z' },
    ],
    createdAt: '2026-12-04T09:55:00Z',
  };

  const tally = tallyFamilyPoll(poll.options, poll.votes);
  assert.equal(tally.totalVotes, 3);
  assert.equal(tally.leadingOptionId, 'opt-2');
  const opt2 = tally.breakdown.find((b) => b.optionId === 'opt-2');
  const opt1 = tally.breakdown.find((b) => b.optionId === 'opt-1');
  assert.equal(opt2?.count, 2);
  assert.equal(opt2?.percent, 67);
  assert.equal(opt2?.isLeader, true);
  assert.equal(opt1?.percent, 33);
});

test('WhatsApp deep link builders generate valid wa.me links for Family Vote, Masterji Slip, and Digital Parchi', () => {
  const voteUrl = buildFamilyVoteWhatsAppUrl({
    pollTitle: 'Bridal Shortlist',
    occasion: 'Wedding',
    storeName: 'ShaadiVastra',
    voteUrl: 'https://example.com/vote/FV-123456',
  });
  assert.ok(voteUrl.startsWith('https://wa.me/?text='));
  assert.match(decodeURIComponent(voteUrl), /FV-123456/);

  const masterjiUrl = buildMasterjiWhatsAppUrl(
    {
      storeName: 'ShaadiVastra',
      customerName: 'Ananya',
      outfitTitle: 'Royal Kanjeevaram Saree',
      outfitId: 'SV-110',
      garmentType: 'Saree',
      fabric: 'Pure Mulberry Silk',
      blouseBackNeck: 'Deep Potli Button Back',
      sleeveStyle: 'Elbow Length with Zari Patti',
      drapeOrSilhouette: 'nivi',
      bustInches: '36',
      waistInches: '30',
      lengthInches: '15',
      shoulderInches: '14.5',
      deliveryDate: '2026-12-18',
      notes: 'Match gold piping',
    },
    '+91 98765-43210',
  );
  assert.ok(masterjiUrl.startsWith('https://wa.me/919876543210?text='));
  assert.match(decodeURIComponent(masterjiUrl), /MASTERJI TAILORING PARCHI/);
  assert.match(decodeURIComponent(masterjiUrl), /Chest\/Bust 36/);

  const parchiUrl = buildDigitalParchiWhatsAppUrl({
    customerPhone: '919829011223',
    storeName: 'Jaipur Saree Mahal',
    city: 'Johari Bazaar',
    outfitTitle: 'Peacock Silk Saree',
    skuId: 'SV-110',
    price: 12500,
    drapeStyle: 'gujarati-seedha',
    shareUrl: 'https://example.com/counter',
  });
  assert.ok(parchiUrl.startsWith('https://wa.me/919829011223?text='));
  assert.match(decodeURIComponent(parchiUrl), /Jaipur Saree Mahal/);
  assert.match(decodeURIComponent(parchiUrl), /12,500/);
});

test('computeTryOnCacheKey caches standard Studio Model + Catalog SKU combos and never caches private photos', async () => {
  const { computeTryOnCacheKey, escapeHtmlMeta } = await import('./pureLogic');

  const keyA = computeTryOnCacheKey({
    modelId: 'f4',
    outfitId: 'SV-110',
    hasCustomCustomerPhoto: false,
    hasCustomGarmentPhoto: false,
    drapeStyle: 'nivi',
    blouseStyle: 'matching-elbow',
    fitScope: 'full-outfit',
    venueLighting: 'mandap-gold',
  });
  assert.ok(keyA && keyA.startsWith('tc_f4_SV-110_'));

  const keyDifferentLight = computeTryOnCacheKey({
    modelId: 'f4',
    outfitId: 'SV-110',
    hasCustomCustomerPhoto: false,
    hasCustomGarmentPhoto: false,
    drapeStyle: 'nivi',
    blouseStyle: 'matching-elbow',
    fitScope: 'full-outfit',
    venueLighting: 'haldi-daylight',
  });
  assert.notEqual(keyA, keyDifferentLight);

  const privateSelfieKey = computeTryOnCacheKey({
    modelId: 'f4',
    outfitId: 'SV-110',
    hasCustomCustomerPhoto: true,
    hasCustomGarmentPhoto: false,
    drapeStyle: 'nivi',
    blouseStyle: 'matching-elbow',
    fitScope: 'full-outfit',
    venueLighting: 'mandap-gold',
  });
  assert.equal(privateSelfieKey, null);

  assert.equal(
    escapeHtmlMeta('Royal "Zari" & <Mandap>'),
    'Royal &quot;Zari&quot; &amp; &lt;Mandap&gt;',
  );
});

test('getShowroomWorldData partitions Royal Shaadi, Daily & Formal, and Family & Kids with zero overlap', async () => {
  const { STUDIO_MODELS } = await import('../data/catalog');
  const { getShowroomWorldData, getShowroomModeForModel, getShowroomModeForOutfit } = await import('./pureLogic');

  const wedding = getShowroomWorldData('wedding', STUDIO_MODELS, INITIAL_CATALOG);
  const daily = getShowroomWorldData('general', STUDIO_MODELS, INITIAL_CATALOG);
  const family = getShowroomWorldData('mirror', STUDIO_MODELS, INITIAL_CATALOG);

  // Every world has distinct models with zero overlap
  const weddingModelIds = new Set(wedding.models.map((m) => m.id));
  const dailyModelIds = new Set(daily.models.map((m) => m.id));
  const familyModelIds = new Set(family.models.map((m) => m.id));

  assert.equal(wedding.models.length + daily.models.length + family.models.length, STUDIO_MODELS.length);
  for (const id of dailyModelIds) assert.ok(!weddingModelIds.has(id) && !familyModelIds.has(id));
  for (const id of familyModelIds) assert.ok(!weddingModelIds.has(id));

  // Every world has distinct outfits with zero overlap and zero sehra-sherwani/lehenga leak in Daily & Formal
  const weddingOutfitIds = new Set(wedding.outfits.map((o) => o.id));
  const dailyOutfitIds = new Set(daily.outfits.map((o) => o.id));
  const familyOutfitIds = new Set(family.outfits.map((o) => o.id));

  assert.equal(wedding.outfits.length + daily.outfits.length + family.outfits.length, INITIAL_CATALOG.length);
  for (const id of dailyOutfitIds) assert.ok(!weddingOutfitIds.has(id) && !familyOutfitIds.has(id));
  assert.ok(!dailyOutfitIds.has('SV-101'), 'No wedding sehra-sherwani in Daily & Formal');
  assert.ok(!dailyOutfitIds.has('SV-102'), 'No heavy bridal lehenga in Daily & Formal');
  assert.ok(dailyOutfitIds.has('SV-125'), 'Daily Chikankari Kurti is in Daily & Formal');
  assert.ok(familyOutfitIds.has('SV-124') && familyOutfitIds.has('SV-121'), 'Elders Kasavu & Kids Pattu in Family & Kids');

  // Distinct defaults per mode
  assert.equal(wedding.defaultModelId, 'f4');
  assert.equal(wedding.defaultOutfitId, 'SV-110');
  assert.equal(daily.defaultModelId, 'f1');
  assert.equal(daily.defaultOutfitId, 'SV-125');
  assert.equal(family.defaultModelId, 's3');
  assert.equal(family.defaultOutfitId, 'SV-124');

  // Reverse lookups match
  assert.equal(getShowroomModeForModel('s3'), 'mirror');
  assert.equal(getShowroomModeForModel('f1'), 'general');
  assert.equal(getShowroomModeForModel('f4'), 'wedding');
  assert.equal(getShowroomModeForOutfit(INITIAL_CATALOG.find((o) => o.id === 'SV-125')!), 'general');
});

test('POSTGRES_SCHEMA_TABLES stays 1-to-1 synced with database/schema.postgres.sql', async () => {
  const fs = await import('node:fs/promises');
  const path = await import('node:path');
  const { POSTGRES_SCHEMA_TABLES, PRODUCTION_ENV_SPECS } = await import('./pureLogic');

  const sqlPath = path.resolve(process.cwd(), 'database', 'schema.postgres.sql');
  const sqlContent = await fs.readFile(sqlPath, 'utf8');
  const sqlTableMatches = [...sqlContent.matchAll(/CREATE\s+TABLE\s+IF\s+NOT\s+EXISTS\s+([a-z_]+)/gi)].map((m) =>
    m[1].toLowerCase(),
  );

  assert.equal(sqlTableMatches.length, 8);
  assert.deepEqual(
    POSTGRES_SCHEMA_TABLES.map((t) => t.tableName),
    sqlTableMatches,
  );
  assert.ok(PRODUCTION_ENV_SPECS.some((e) => e.key === 'DATABASE_URL' && e.required));
  assert.ok(PRODUCTION_ENV_SPECS.some((e) => e.key === 'GEMINI_API_KEY' && e.required));
  assert.ok(PRODUCTION_ENV_SPECS.some((e) => e.key === 'AUTH_SESSION_SECRET' && e.required));
});

test('PWA icon assets exist in public/ with compliant PNG pixel dimensions', async () => {
  const fs = await import('node:fs/promises');
  const path = await import('node:path');

  const expectedPngs: [string, number, number][] = [
    ['pwa-192x192.png', 192, 192],
    ['pwa-512x512.png', 512, 512],
    ['pwa-maskable-512x512.png', 512, 512],
    ['apple-touch-icon.png', 180, 180],
  ];

  for (const [fileName, width, height] of expectedPngs) {
    const buf = await fs.readFile(path.resolve(process.cwd(), 'public', fileName));
    const dims = inspectImageDimensions(buf);
    assert.deepEqual(dims, { width, height }, `${fileName} must be ${width}x${height}`);
  }

  const svg = await fs.readFile(path.resolve(process.cwd(), 'public', 'icon.svg'), 'utf8');
  assert.match(svg, /<svg/i);
});





