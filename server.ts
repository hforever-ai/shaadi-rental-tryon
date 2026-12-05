import express from 'express';
import multer from 'multer';
import path from 'node:path';
import fs from 'node:fs/promises';
import crypto from 'node:crypto';
import QRCode from 'qrcode';
import { createServer as createViteServer } from 'vite';
import { INITIAL_CATALOG, STUDIO_MODELS, findOutfit, findStudioModel } from './src/data/catalog';
import {
  SlidingWindowRateLimiter,
  calculateOrderTotal,
  computeTryOnCacheKey,
  escapeHtmlMeta,
  filterCatalog,
  hasRentalDateCollision,
} from './src/server/pureLogic';
import { createShowroomDatabase } from './src/server/databaseFactory';
import type { IShowroomDatabase } from './src/server/dbTypes';
import {
  createKioskSession,
  getKioskSession,
  pairRemoteToKiosk,
  pushTryOnResultToKiosk,
  subscribeKioskSession,
  updateKioskSession,
  wipeKioskSession,
} from './src/server/kioskStore';
import {
  TryOnServiceError,
  generateIndianStylistAdvice,
  listConnectorStatuses,
  normalizeConnectorId,
  runVirtualTryOn,
} from './src/server/tryonService';
import {
  loadColabWorkerState,
  pingColabWorker,
  registerColabWorker,
  startColabKeepAliveTimer,
} from './src/server/connectors/colabWorkerStore';
import {
  cacheDelPrefix,
  cacheGetJson,
  cacheSetJson,
  closeCacheStore,
  computeEphemeralTryOnHash,
  getCacheStatus,
  initCacheStore,
  sha256Short,
} from './src/server/cacheStore';
import type {
  AppTheme,
  AuthUser,
  BookingInquiry,
  BookingStatus,
  GarmentPhotoType,
  OutfitItem,
  SareeDrapeStyle,
  BlouseStyle,
  FitScope,
  TryOnResultRecord,
  UserRole,
  VenueLighting,
} from './src/types';

const PORT = Number(process.env.PORT || 3000);
const WORKSPACE_ROOT = path.resolve(process.cwd());
const UPLOADS_DIR = path.resolve(WORKSPACE_ROOT, 'data', 'uploads');
const TRYON_CACHE_DIR = path.resolve(WORKSPACE_ROOT, 'data', 'tryon-cache');

async function persistDataUrlToUploads(dataUrl: string, prefix: string): Promise<string> {
  const match = dataUrl.trim().match(/^data:image\/(jpeg|jpg|png|webp);base64,(.+)$/i);
  if (!match) return dataUrl;
  const rawExt = match[1].toLowerCase();
  const ext = rawExt === 'jpeg' ? 'jpg' : rawExt;
  const buffer = Buffer.from(match[2], 'base64');
  const hash = crypto.createHash('sha256').update(buffer).digest('hex').slice(0, 16);
  const filename = `${prefix}_${hash}.${ext}`;
  await fs.mkdir(UPLOADS_DIR, { recursive: true });
  await fs.writeFile(path.join(UPLOADS_DIR, filename), buffer);
  return `/uploads/${filename}`;
}

const upload = multer({
  storage: multer.memoryStorage(),
  limits: { fileSize: 12 * 1024 * 1024 },
});

const tryOnRateLimiter = new SlidingWindowRateLimiter(20, 60_000);
const stylistRateLimiter = new SlidingWindowRateLimiter(30, 60_000);
const authRateLimiter = new SlidingWindowRateLimiter(15, 5 * 60_000);
const pollRateLimiter = new SlidingWindowRateLimiter(30, 5 * 60_000);

function getClientKey(req: express.Request): string {
  const forwarded = req.headers['x-forwarded-for'];
  if (typeof forwarded === 'string' && forwarded.trim()) {
    return forwarded.split(',')[0].trim();
  }
  return req.ip || 'unknown';
}

function extractBearerToken(req: express.Request): string | null {
  const header = req.headers.authorization;
  if (!header || typeof header !== 'string') return null;
  const match = header.match(/^Bearer\s+(.+)$/i);
  return match ? match[1].trim() : null;
}

async function startServer() {
  await initCacheStore();
  const db: IShowroomDatabase = await createShowroomDatabase();
  startColabKeepAliveTimer();

  const invalidatePublicStateCache = async () => {
    await cacheDelPrefix('http:');
  };

  const getAuthenticatedUser = async (req: express.Request): Promise<AuthUser | null> => {
    return db.authenticateToken(extractBearerToken(req));
  };

  const requireAuth = async (
    req: express.Request,
    res: express.Response,
  ): Promise<AuthUser | null> => {
    const user = await getAuthenticatedUser(req);
    if (!user) {
      res.status(401).json({ error: 'Please sign in with your Login ID to continue.' });
      return null;
    }
    return user;
  };

  const requireAdmin = async (
    req: express.Request,
    res: express.Response,
  ): Promise<AuthUser | null> => {
    const user = await requireAuth(req, res);
    if (!user) return null;
    if (user.role !== 'admin') {
      res.status(403).json({ error: 'Showroom Admin permissions are required for this action.' });
      return null;
    }
    return user;
  };

  const app = express();
  app.set('trust proxy', 1);
  app.use(express.json({ limit: '20mb' }));
  app.use(express.urlencoded({ extended: true, limit: '20mb' }));

  // Serve existing catalog/model assets, generated portraits, and uploaded counter/cache media
  await fs.mkdir(UPLOADS_DIR, { recursive: true });
  await fs.mkdir(TRYON_CACHE_DIR, { recursive: true });
  app.use('/static', express.static(path.resolve(WORKSPACE_ROOT, 'static'), { maxAge: '7d' }));
  app.use(
    '/src/assets/images',
    express.static(path.resolve(WORKSPACE_ROOT, 'src/assets/images'), {
      maxAge: '30d',
      immutable: true,
    }),
  );
  app.use('/uploads', express.static(UPLOADS_DIR, { maxAge: '30d', immutable: true }));

  app.get('/api/health', async (_req, res) => {
    const cachedHealth = await cacheGetJson<Record<string, unknown>>('http:health');
    if (cachedHealth) {
      res.setHeader('X-Cache', `HIT-${cachedHealth.layer.toUpperCase()}`);
      res.json({
        ...cachedHealth.value,
        cache: getCacheStatus(),
        timestamp: new Date().toISOString(),
      });
      return;
    }
    const storeConfig = await db.getStoreConfig();
    const colabWorker = loadColabWorkerState();
    const payload = {
      status: 'ok',
      app: storeConfig.storeName,
      database: db.driver,
      geminiConfigured: Boolean(process.env.GEMINI_API_KEY?.trim()),
      colabGpuOnline: colabWorker.online,
      colabGpuName: colabWorker.gpu_name || null,
    };
    await cacheSetJson('http:health', payload, 15);
    res.setHeader('X-Cache', 'MISS');
    res.json({
      ...payload,
      cache: getCacheStatus(),
      timestamp: new Date().toISOString(),
    });
  });

  // --- Headless / Notebook Colab GPU Worker & Multi-Connector Endpoints ---
  app.post('/api/v1/colab-worker/register', async (req, res) => {
    const body = req.body ?? {};
    const workerUrl = String(body.url || '').trim().replace(/\/+$/, '');
    if (!workerUrl.startsWith('http')) {
      res.status(400).json({ error: 'Valid https:// worker URL is required.' });
      return;
    }
    const worker = registerColabWorker({
      url: workerUrl,
      gpu_name: body.gpu_name ? String(body.gpu_name) : undefined,
    });
    await invalidatePublicStateCache();
    res.json({ success: true, worker });
  });

  app.get('/api/v1/colab-worker/status', async (_req, res) => {
    const current = loadColabWorkerState();
    if (current.url) {
      await pingColabWorker();
      await invalidatePublicStateCache();
    }
    res.json({ success: true, worker: loadColabWorkerState() });
  });

  app.get('/api/v1/connectors', async (_req, res) => {
    const cached = await cacheGetJson<Record<string, unknown>>('http:connectors');
    if (cached) {
      res.setHeader('X-Cache', `HIT-${cached.layer.toUpperCase()}`);
      res.json(cached.value);
      return;
    }
    const payload = {
      ...listConnectorStatuses(),
      colabWorker: loadColabWorkerState(),
    };
    await cacheSetJson('http:connectors', payload, 30);
    res.setHeader('X-Cache', 'MISS');
    res.json(payload);
  });

  // --- Database-Backed Login ID & Password Auth Routes ---
  app.get('/api/v1/auth/status', async (_req, res) => {
    res.json({ hasAnyUsers: await db.hasAnyUsers() });
  });

  app.post('/api/v1/auth/register', async (req, res) => {
    const rateCheck = authRateLimiter.check(`reg:${getClientKey(req)}`);
    if (!rateCheck.allowed) {
      res.setHeader('Retry-After', String(rateCheck.retryAfterSec));
      res.status(429).json({
        error: `Too many account attempts. Please wait ${rateCheck.retryAfterSec}s and try again.`,
      });
      return;
    }

    const { loginId, displayName, password } = req.body ?? {};
    try {
      const result = await db.registerUser({
        loginId: String(loginId || ''),
        displayName: String(displayName || ''),
        password: String(password || ''),
      });
      await invalidatePublicStateCache();
      res.status(201).json(result);
    } catch (err) {
      const message = err instanceof Error ? err.message : 'Unable to create account.';
      const status = message.includes('already taken') ? 409 : 400;
      res.status(status).json({ error: message });
    }
  });

  app.post('/api/v1/auth/login', async (req, res) => {
    const rateCheck = authRateLimiter.check(`login:${getClientKey(req)}`);
    if (!rateCheck.allowed) {
      res.setHeader('Retry-After', String(rateCheck.retryAfterSec));
      res.status(429).json({
        error: `Too many sign-in attempts. Please wait ${rateCheck.retryAfterSec}s and try again.`,
      });
      return;
    }

    const { loginId, password } = req.body ?? {};
    try {
      const result = await db.loginUser({
        loginId: String(loginId || ''),
        password: String(password || ''),
      });
      res.json(result);
    } catch (err) {
      res.status(401).json({
        error: err instanceof Error ? err.message : 'Invalid Login ID or password.',
      });
    }
  });

  app.get('/api/v1/auth/me', async (req, res) => {
    const user = await requireAuth(req, res);
    if (!user) return;
    res.json({ user });
  });

  app.post('/api/v1/auth/logout', async (req, res) => {
    await db.revokeToken(extractBearerToken(req));
    res.json({ ok: true });
  });

  app.get('/api/v1/admin/users', async (req, res) => {
    if (!(await requireAdmin(req, res))) return;
    res.json({ users: await db.listUsers() });
  });

  app.patch('/api/v1/admin/users/:id/role', async (req, res) => {
    if (!(await requireAdmin(req, res))) return;
    const role = req.body?.role as UserRole;
    try {
      const updated = await db.updateUserRole(req.params.id, role);
      if (!updated) {
        res.status(404).json({ error: 'Account not found.' });
        return;
      }
      res.json({ user: updated });
    } catch (err) {
      res.status(400).json({ error: err instanceof Error ? err.message : 'Role update failed.' });
    }
  });

  // --- White-Label Store Config ---
  app.get('/api/v1/store', async (_req, res) => {
    res.json({ storeConfig: await db.getStoreConfig() });
  });

  app.put('/api/v1/store', async (req, res) => {
    if (!(await requireAdmin(req, res))) return;
    const body = req.body ?? {};
    const saved = await db.saveStoreConfig({
      storeName: String(body.storeName || ''),
      city: String(body.city || ''),
      whatsappNumber: String(body.whatsappNumber || ''),
      defaultTheme: (body.defaultTheme as AppTheme) || 'wedding',
      watermarkText: String(body.watermarkText || ''),
      monthlyQuota: Number(body.monthlyQuota) || 1000,
    });
    await invalidatePublicStateCache();
    res.json({ storeConfig: saved });
  });

  // --- Public Bootstrap (Zero PII) ---
  app.get('/api/v1/bootstrap', async (_req, res) => {
    const cached = await cacheGetJson<Record<string, unknown>>('http:bootstrap');
    if (cached) {
      res.setHeader('X-Cache', `HIT-${cached.layer.toUpperCase()}`);
      res.json(cached.value);
      return;
    }
    const [customCatalog, storeConfig, hasAnyUsers] = await Promise.all([
      db.listCustomOutfits(),
      db.getStoreConfig(),
      db.hasAnyUsers(),
    ]);
    const payload = {
      models: STUDIO_MODELS,
      catalog: [...customCatalog, ...INITIAL_CATALOG],
      customCatalog,
      storeConfig,
      hasAnyUsers,
      geminiConfigured: Boolean(process.env.GEMINI_API_KEY?.trim()),
      ...listConnectorStatuses(),
      colabWorker: loadColabWorkerState(),
    };
    await cacheSetJson('http:bootstrap', payload, 60);
    res.setHeader('X-Cache', 'MISS');
    res.json(payload);
  });

  app.get('/api/v1/catalog', async (req, res) => {
    const all = [...(await db.listCustomOutfits()), ...INITIAL_CATALOG];
    const filtered = filterCatalog(all, {
      segment: (req.query.segment as 'all' | 'wedding_couture' | 'daily_wear') || 'all',
      gender: (req.query.gender as 'all' | 'Women' | 'Men') || 'all',
      garmentType: (req.query.garmentType as string) || 'all',
      onlyCounterPackets: req.query.onlyCounterPackets === 'true',
      search: (req.query.search as string) || '',
    });
    res.json({ items: filtered, total: filtered.length });
  });

  app.post('/api/v1/catalog/custom', async (req, res) => {
    const user = await getAuthenticatedUser(req);
    const {
      title,
      designer,
      garmentType,
      gender,
      occasion,
      garmentPhotoType,
      buyPrice,
      rentPrice,
      fabric,
      imageDataUrl,
    } = req.body ?? {};

    if (!title || !imageDataUrl) {
      res.status(400).json({ error: 'Title and garment image are required.' });
      return;
    }

    const id = `SKU-${Math.floor(200 + Math.random() * 799)}-${Date.now().toString(36).slice(-3).toUpperCase()}`;
    const parsedBuy = Math.min(10_000_000, Math.max(499, Number(buyPrice) || 4999));
    const parsedRent = Math.min(5_000_000, Math.max(299, Number(rentPrice) || Math.round(parsedBuy * 0.2)));
    const item: OutfitItem = {
      id,
      title: String(title).trim().slice(0, 120),
      designer: String(designer || 'Showroom Counter Edition').trim().slice(0, 80),
      collection: 'Counter Unfolded Sarees & Fabrics',
      garmentType: String(garmentType || 'Saree').slice(0, 40),
      gender: gender === 'Men' ? 'Men' : 'Women',
      occasion: String(occasion || 'Wedding & Festive').slice(0, 60),
      shoppingSegment: parsedBuy >= 5000 ? 'wedding_couture' : 'daily_wear',
      garmentPhotoType: (garmentPhotoType as GarmentPhotoType) || 'folded-saree',
      buyPrice: parsedBuy,
      rentPrice: parsedRent,
      stitchingPrice: 450,
      mrp: Math.round(parsedBuy * 1.4),
      deposit: parsedBuy >= 5000 ? 2500 : 0,
      fabric: String(fabric || 'Showroom Counter Silk / Handloom').slice(0, 120),
      embroidery: 'Scanned Live at Showroom Counter',
      includes: ['Showroom Counter Piece'],
      sizes: ['Free Size / Custom Fit'],
      rating: 5.0,
      reviews: 1,
      imageUrl: await persistDataUrlToUploads(String(imageDataUrl), 'sku'),
      recommendedModelId: gender === 'Men' ? 'm2' : 'f4',
      isCustom: true,
    };

    // Persist in database when added by an authenticated showroom user/admin
    if (user) {
      await db.insertCustomOutfit(item, user.id);
      await invalidatePublicStateCache();
    }
    res.status(201).json({ item, persisted: Boolean(user) });
  });

  app.delete('/api/v1/catalog/custom/:id', async (req, res) => {
    if (!(await requireAdmin(req, res))) return;
    const deleted = await db.deleteCustomOutfit(req.params.id);
    if (!deleted) {
      res.status(404).json({ error: 'Custom SKU not found.' });
      return;
    }
    await invalidatePublicStateCache();
    res.json({ ok: true });
  });

  app.get('/api/v1/qr', async (req, res) => {
    const text = String(req.query.text || '').trim();
    if (!text) {
      res.status(400).json({ error: 'Missing text parameter' });
      return;
    }
    try {
      const qrKey = `qr:${sha256Short(text)}`;
      const cached = await cacheGetJson<{ dataUrl: string }>(qrKey);
      if (cached) {
        res.setHeader('X-Cache', `HIT-${cached.layer.toUpperCase()}`);
        res.json(cached.value);
        return;
      }
      const dataUrl = await QRCode.toDataURL(text, {
        width: 260,
        margin: 1,
        color: { dark: '#1f1614', light: '#ffffff' },
      });
      await cacheSetJson(qrKey, { dataUrl }, 86_400);
      res.setHeader('X-Cache', 'MISS');
      res.json({ dataUrl });
    } catch {
      res.status(500).json({ error: 'Failed to generate QR code' });
    }
  });

  // Unified Try-On Endpoint (supports both JSON for SPA/Kiosk and multipart/form-data for external partners)
  app.post(
    '/api/v1/tryon',
    upload.fields([
      { name: 'customer_photo', maxCount: 1 },
      { name: 'garment_photo', maxCount: 1 },
    ]),
    async (req, res) => {
      const rateCheck = tryOnRateLimiter.check(getClientKey(req));
      if (!rateCheck.allowed) {
        res.setHeader('Retry-After', String(rateCheck.retryAfterSec));
        res.status(429).json({
          error: `Showroom try-on rate limit reached. Please retry in ${rateCheck.retryAfterSec}s.`,
          code: 'RATE_LIMITED',
        });
        return;
      }
      try {
        const user = await getAuthenticatedUser(req);
        const files = (req.files as Record<string, Express.Multer.File[]> | undefined) ?? {};
        const customerFile = files.customer_photo?.[0];
        const garmentFile = files.garment_photo?.[0];
        const body = req.body ?? {};
        const customCatalog = await db.listCustomOutfits();

        const modelId = body.modelId || body.model_id;
        const model = modelId ? findStudioModel(String(modelId)) : undefined;
        const outfitId = body.outfitId || body.outfit_id;
        const outfit = outfitId ? findOutfit(String(outfitId), customCatalog) : undefined;

        const customerLocalUrl = body.customerImageUrl || model?.url;
        const customerBase64 = body.customerImageBase64;
        const garmentLocalUrl = body.garmentImageUrl || outfit?.imageUrl;
        const garmentBase64 = body.garmentImageBase64;

        const customerIsDataUrl = typeof customerLocalUrl === 'string' && customerLocalUrl.startsWith('data:');
        const garmentIsDataUrl = typeof garmentLocalUrl === 'string' && garmentLocalUrl.startsWith('data:');

        const drapeStyle = (body.drapeStyle || body.drape_style || 'nivi') as SareeDrapeStyle;
        const blouseStyle = (body.blouseStyle || body.blouse_style || 'matching-elbow') as BlouseStyle;
        const fitScope = (body.fitScope || body.fit_scope || 'full-outfit') as FitScope;
        const unstitchedStyle = body.unstitchedStyle ? String(body.unstitchedStyle) : undefined;
        const rawLighting = String(body.venueLighting || body.venue_lighting || 'showroom-neutral');
        const venueLighting: VenueLighting =
          rawLighting === 'haldi-daylight' ||
          rawLighting === 'mandap-gold' ||
          rawLighting === 'reception-spotlight'
            ? rawLighting
            : 'showroom-neutral';

        const kioskCode = body.kioskCode ? String(body.kioskCode).trim() : '';
        const pinToCompare = body.pinToCompare === true || body.pinToCompare === 'true';
        const connector = normalizeConnectorId(body.connector || body.provider);

        if (kioskCode) {
          updateKioskSession(kioskCode, {
            status: 'processing',
            selectedOutfitId: outfit?.id ?? null,
            selectedOutfitTitle: body.outfitTitle || outfit?.title || 'Counter Garment',
            garmentImageUrl: garmentBase64 || garmentLocalUrl || null,
            errorMessage: null,
          });
        }

        const cacheKey = computeTryOnCacheKey({
          modelId: model?.id ?? null,
          outfitId: outfit?.id ?? null,
          hasCustomCustomerPhoto: Boolean(customerFile?.buffer || customerBase64 || customerIsDataUrl),
          hasCustomGarmentPhoto: Boolean(garmentFile?.buffer || garmentBase64 || garmentIsDataUrl),
          drapeStyle,
          blouseStyle,
          fitScope,
          venueLighting,
          unstitchedStyle,
        });

        const ephemKey = cacheKey
          ? null
          : computeEphemeralTryOnHash({
              customerIdentity:
                customerFile?.buffer ||
                String(customerBase64 || customerLocalUrl || model?.id || 'guest'),
              garmentIdentity:
                garmentFile?.buffer ||
                String(garmentBase64 || garmentLocalUrl || outfit?.id || 'garment'),
              drapeStyle,
              blouseStyle,
              fitScope,
              venueLighting,
              unstitchedStyle: `${unstitchedStyle || ''}|${connector === 'auto' ? 'auto' : connector}`,
            });

        type TryOnCachePayload = {
          resultDataUrl: string;
          connectorId?: string;
          engineModel: string;
          stylistNote?: string;
        };

        let cachedPayload: TryOnCachePayload | null = null;
        let cacheSource: string = 'MISS';

        if (cacheKey) {
          const redisStd = await cacheGetJson<TryOnCachePayload>(`tryon:std:${cacheKey}`);
          if (redisStd) {
            cachedPayload = redisStd.value;
            cacheSource = `HIT-${redisStd.layer.toUpperCase()}`;
          } else {
            try {
              const rawCache = await fs.readFile(path.join(TRYON_CACHE_DIR, `${cacheKey}.json`), 'utf-8');
              cachedPayload = JSON.parse(rawCache) as TryOnCachePayload;
              cacheSource = 'HIT-DISK';
              await cacheSetJson(`tryon:std:${cacheKey}`, cachedPayload, 30 * 86_400);
            } catch {
              cachedPayload = null;
            }
          }
        } else if (ephemKey) {
          const redisEphem = await cacheGetJson<TryOnCachePayload>(`tryon:ephem:${ephemKey}`);
          if (redisEphem) {
            cachedPayload = redisEphem.value;
            cacheSource = `HIT-EPHEMERAL-${redisEphem.layer.toUpperCase()}`;
          }
        }

        const cacheStart = Date.now();
        const tryOnOutput = cachedPayload
          ? {
              connectorId: cachedPayload.connectorId || 'cache',
              resultDataUrl: cachedPayload.resultDataUrl,
              engineModel: cachedPayload.engineModel,
              latencyMs: Math.max(4, Date.now() - cacheStart),
              guardrail: null,
              stylistNote: cachedPayload.stylistNote,
            }
          : await runVirtualTryOn({
              connector,
              customerImage: {
                buffer: customerFile?.buffer,
                mimeType: customerFile?.mimetype,
                dataUrlOrBase64: customerBase64 || (customerIsDataUrl ? customerLocalUrl : undefined),
                localUrl: !customerIsDataUrl ? customerLocalUrl : undefined,
              },
              garmentImage: {
                buffer: garmentFile?.buffer,
                mimeType: garmentFile?.mimetype,
                dataUrlOrBase64: garmentBase64 || (garmentIsDataUrl ? garmentLocalUrl : undefined),
                localUrl: !garmentIsDataUrl ? garmentLocalUrl : undefined,
              },
              outfitTitle: String(body.outfitTitle || outfit?.title || 'Indian Ethnic Ensemble'),
              garmentType: String(body.garmentType || outfit?.garmentType || 'Saree'),
              garmentPhotoType: (body.garmentPhotoType || outfit?.garmentPhotoType || 'standard') as GarmentPhotoType,
              fabric: outfit?.fabric,
              embroidery: outfit?.embroidery,
              styling: {
                drapeStyle,
                blouseStyle,
                fitScope,
                unstitchedStyle,
                venueLighting,
              },
            });

        let finalResultUrl = tryOnOutput.resultDataUrl;
        if (cacheKey && !cachedPayload) {
          try {
            finalResultUrl = await persistDataUrlToUploads(tryOnOutput.resultDataUrl, cacheKey);
            const stdPayload: TryOnCachePayload = {
              resultDataUrl: finalResultUrl,
              connectorId: tryOnOutput.connectorId,
              engineModel: tryOnOutput.engineModel,
              stylistNote: tryOnOutput.stylistNote,
            };
            await fs.writeFile(
              path.join(TRYON_CACHE_DIR, `${cacheKey}.json`),
              JSON.stringify({ ...stdPayload, cachedAt: new Date().toISOString() }),
            );
            await cacheSetJson(`tryon:std:${cacheKey}`, stdPayload, 30 * 86_400);
          } catch {
            // Non-fatal if cache write fails
          }
        } else if (ephemKey && !cachedPayload) {
          // DPDP Privacy: keep custom-photo repeats ONLY in RAM/Redis for 30 min (never persist to disk)
          await cacheSetJson(
            `tryon:ephem:${ephemKey}`,
            {
              resultDataUrl: finalResultUrl,
              connectorId: tryOnOutput.connectorId,
              engineModel: tryOnOutput.engineModel,
              stylistNote: tryOnOutput.stylistNote,
            },
            1800,
          );
        }
        res.setHeader('X-TryOn-Cache', cacheSource);

        const record: TryOnResultRecord = {
          id: `tryon-${crypto.randomUUID().slice(0, 8)}`,
          createdAt: new Date().toISOString(),
          resultDataUrl: finalResultUrl,
          beforeImageUrl: customerBase64 || customerLocalUrl || '',
          garmentImageUrl: garmentBase64 || garmentLocalUrl || '',
          outfitId: outfit?.id ?? null,
          outfitTitle: String(body.outfitTitle || outfit?.title || 'Custom Counter Garment'),
          modelName: String(body.customerLabel || model?.name || 'Showroom Guest'),
          drapeStyle,
          blouseStyle,
          venueLighting,
          connectorId: tryOnOutput.connectorId,
          engineModel: tryOnOutput.engineModel,
          latencyMs: tryOnOutput.latencyMs,
          cached: Boolean(cachedPayload),
          stylistNote: tryOnOutput.stylistNote,
        };

        await db.logUsageEvent({
          outfitId: record.outfitId || 'counter-scan',
          outfitTitle: record.outfitTitle,
          garmentType: String(body.garmentType || outfit?.garmentType || 'Saree'),
          drapeStyle,
          source: kioskCode ? 'kiosk' : 'studio',
          createdBy: user?.id ?? null,
        });

        if (kioskCode) {
          pushTryOnResultToKiosk(kioskCode, record, pinToCompare);
        }

        res.json({
          result: record,
          guardrail: tryOnOutput.guardrail,
        });
      } catch (err: unknown) {
        const kioskCode = req.body?.kioskCode ? String(req.body.kioskCode).trim() : '';
        if (err instanceof TryOnServiceError) {
          if (kioskCode) {
            updateKioskSession(kioskCode, { status: 'ready', errorMessage: err.message });
          }
          res.status(err.statusCode).json({ error: err.message, code: err.code });
          return;
        }
        const message = err instanceof Error ? err.message : 'Virtual try-on failed.';
        if (kioskCode) {
          updateKioskSession(kioskCode, { status: 'ready', errorMessage: message });
        }
        res.status(500).json({ error: message, code: 'INTERNAL_ERROR' });
      }
    },
  );

  app.post('/api/v1/stylist', async (req, res) => {
    const rateCheck = stylistRateLimiter.check(getClientKey(req));
    if (!rateCheck.allowed) {
      res.setHeader('Retry-After', String(rateCheck.retryAfterSec));
      res.status(429).json({
        error: `Stylist rate limit reached. Please retry in ${rateCheck.retryAfterSec}s.`,
        code: 'RATE_LIMITED',
      });
      return;
    }
    try {
      const { outfitTitle, garmentType, occasion, modelSummary, drapeStyle, lang } = req.body ?? {};
      const stylistInput = {
        outfitTitle: String(outfitTitle || 'Banarasi Silk Saree'),
        garmentType: String(garmentType || 'Saree'),
        occasion: String(occasion || 'Wedding & Festive'),
        modelSummary: String(modelSummary || 'Indian Showroom Guest'),
        drapeStyle: String(drapeStyle || 'nivi'),
        lang: (lang === 'hi' ? 'hi' : 'en') as 'en' | 'hi',
      };
      const stylistKey = `stylist:${sha256Short(JSON.stringify(stylistInput))}`;
      const cached = await cacheGetJson<{ advice: string }>(stylistKey);
      if (cached) {
        res.setHeader('X-Cache', `HIT-${cached.layer.toUpperCase()}`);
        res.json(cached.value);
        return;
      }
      const advice = await generateIndianStylistAdvice(stylistInput);
      await cacheSetJson(stylistKey, { advice }, 7 * 86_400);
      res.setHeader('X-Cache', 'MISS');
      res.json({ advice });
    } catch (err: unknown) {
      if (err instanceof TryOnServiceError) {
        res.status(err.statusCode).json({ error: err.message, code: err.code });
        return;
      }
      res.status(500).json({ error: 'Stylist service unavailable.' });
    }
  });

  // --- PII-Protected Showroom Bookings ---
  app.get('/api/v1/bookings', async (req, res) => {
    const user = await requireAuth(req, res);
    if (!user) return;
    const list =
      user.role === 'admin' ? await db.listAllBookings() : await db.listUserBookings(user.id);
    res.json({ bookings: list });
  });

  app.post('/api/v1/bookings', async (req, res) => {
    const user = await getAuthenticatedUser(req);
    const { outfitId, customerName, phone, mode, eventDate, size } = req.body ?? {};
    const customCatalog = await db.listCustomOutfits();
    const outfit = findOutfit(String(outfitId || ''), customCatalog);
    if (!outfit) {
      res.status(404).json({ error: 'Selected outfit was not found.' });
      return;
    }
    if (!customerName || !String(customerName).trim() || !phone || !String(phone).trim()) {
      res.status(400).json({ error: 'Guest name and phone number are required.' });
      return;
    }
    const normalizedMode: 'buy' | 'rent' | 'stitch' =
      mode === 'rent' || mode === 'stitch' ? mode : 'buy';

    if (normalizedMode === 'rent') {
      if (!eventDate) {
        res.status(400).json({ error: 'Please select an event date for 3-day rental reservation.' });
        return;
      }
      const collision = hasRentalDateCollision(
        await db.listAllBookings(),
        outfit.id,
        String(eventDate),
      );
      if (collision.conflict) {
        res.status(409).json({
          error: `This couture piece is already reserved around ${collision.conflictingDate}. A 7-day dry-cleaning buffer is required between wedding rentals.`,
        });
        return;
      }
    }

    const pricing = calculateOrderTotal(outfit, normalizedMode);
    const inquiry: BookingInquiry = {
      id: `BK-${Math.floor(10000 + Math.random() * 89999)}`,
      outfitId: outfit.id,
      outfitTitle: outfit.title,
      customerName: String(customerName).trim().slice(0, 80),
      phone: String(phone).trim().slice(0, 20),
      mode: normalizedMode,
      eventDate: String(eventDate || new Date().toISOString().slice(0, 10)).slice(0, 16),
      size: String(size || outfit.sizes[0] || 'Free Size').slice(0, 40),
      totalAmount: pricing.total,
      status: 'pending',
      ownerUid: user?.id,
      createdAt: new Date().toISOString(),
    };

    await db.insertBooking(inquiry);
    res.status(201).json({ booking: inquiry, pricing });
  });

  app.patch('/api/v1/bookings/:id/status', async (req, res) => {
    if (!(await requireAdmin(req, res))) return;
    const status = req.body?.status as BookingStatus;
    try {
      const updated = await db.updateBookingStatus(req.params.id, status);
      if (!updated) {
        res.status(404).json({ error: 'Booking not found.' });
        return;
      }
      res.json({ booking: updated });
    } catch (err) {
      res.status(400).json({ error: err instanceof Error ? err.message : 'Status update failed.' });
    }
  });

  app.get('/api/v1/analytics', async (req, res) => {
    if (!(await requireAdmin(req, res))) return;
    res.json({ events: await db.listUsageEvents() });
  });

  // --- WhatsApp Family Vote Live Polls ---
  app.post('/api/v1/family-polls', async (req, res) => {
    const rateCheck = pollRateLimiter.check(`create:${getClientKey(req)}`);
    if (!rateCheck.allowed) {
      res.setHeader('Retry-After', String(rateCheck.retryAfterSec));
      res.status(429).json({ error: `Please wait ${rateCheck.retryAfterSec}s before creating another Family Vote.` });
      return;
    }
    try {
      const storeConfig = await db.getStoreConfig();
      const { title, occasion, createdByLabel, options } = req.body ?? {};
      const poll = await db.createFamilyPoll({
        title: String(title || 'Family Shortlist Vote'),
        occasion: String(occasion || 'Wedding & Festive'),
        createdByLabel: String(createdByLabel || 'Showroom Guest'),
        storeName: storeConfig.storeName,
        options: Array.isArray(options) ? options : [],
      });
      res.status(201).json({ poll });
    } catch (err) {
      res.status(400).json({ error: err instanceof Error ? err.message : 'Unable to create Family Vote.' });
    }
  });

  app.get('/api/v1/family-polls/:id', async (req, res) => {
    const poll = await db.getFamilyPoll(req.params.id);
    if (!poll) {
      res.status(404).json({ error: 'Family Vote poll not found.' });
      return;
    }
    res.json({ poll });
  });

  app.post('/api/v1/family-polls/:id/vote', async (req, res) => {
    const rateCheck = pollRateLimiter.check(`vote:${getClientKey(req)}`);
    if (!rateCheck.allowed) {
      res.setHeader('Retry-After', String(rateCheck.retryAfterSec));
      res.status(429).json({ error: `Too many votes from this device. Please retry in ${rateCheck.retryAfterSec}s.` });
      return;
    }
    try {
      const { optionId, voterName, relation, comment } = req.body ?? {};
      const result = await db.castFamilyPollVote({
        pollId: req.params.id,
        optionId: String(optionId || ''),
        voterName: String(voterName || ''),
        relation: String(relation || 'Family'),
        comment: String(comment || ''),
      });
      res.status(201).json(result);
    } catch (err) {
      const message = err instanceof Error ? err.message : 'Unable to record vote.';
      const status = message.includes('not found') ? 404 : 400;
      res.status(status).json({ error: message });
    }
  });

  // Showroom Kiosk TV & Paired Salesman Remote APIs
  app.post('/api/v1/kiosk/sessions', async (req, res) => {
    const theme = (req.body?.theme as AppTheme) || 'wedding';
    const session = createKioskSession(theme);
    const origin = req.body?.origin || `${req.protocol}://${req.get('host')}`;
    const remoteUrl = `${origin}/?tab=remote&pair=${session.code}`;
    const qrDataUrl = await QRCode.toDataURL(remoteUrl, {
      width: 240,
      margin: 1,
      color: { dark: '#1f1614', light: '#ffffff' },
    });
    res.status(201).json({ session, remoteUrl, qrDataUrl });
  });

  app.get('/api/v1/kiosk/sessions/:code', (req, res) => {
    const session = getKioskSession(req.params.code);
    if (!session) {
      res.status(404).json({ error: 'Kiosk pairing code not found. Check the 4-digit code on the TV.' });
      return;
    }
    res.json({ session });
  });

  app.get('/api/v1/kiosk/sessions/:code/stream', (req, res) => {
    const session = getKioskSession(req.params.code);
    if (!session) {
      res.status(404).json({ error: 'Kiosk session not found.' });
      return;
    }
    res.setHeader('Content-Type', 'text/event-stream');
    res.setHeader('Cache-Control', 'no-cache');
    res.setHeader('Connection', 'keep-alive');
    res.flushHeaders?.();
    subscribeKioskSession(req.params.code, res);
  });

  app.post('/api/v1/kiosk/sessions/:code/pair', (req, res) => {
    const session = pairRemoteToKiosk(req.params.code);
    if (!session) {
      res.status(404).json({ error: 'Kiosk pairing code not found.' });
      return;
    }
    res.json({ session });
  });

  app.post('/api/v1/kiosk/sessions/:code/update', (req, res) => {
    const updated = updateKioskSession(req.params.code, req.body ?? {});
    if (!updated) {
      res.status(404).json({ error: 'Kiosk session not found.' });
      return;
    }
    res.json({ session: updated });
  });

  app.post('/api/v1/kiosk/sessions/:code/push-result', (req, res) => {
    const { result, pinToCompare } = req.body ?? {};
    if (!result) {
      res.status(400).json({ error: 'Missing try-on result payload.' });
      return;
    }
    const updated = pushTryOnResultToKiosk(req.params.code, result, Boolean(pinToCompare));
    if (!updated) {
      res.status(404).json({ error: 'Kiosk session not found.' });
      return;
    }
    res.json({ session: updated });
  });

  app.post('/api/v1/kiosk/sessions/:code/wipe', (req, res) => {
    const wiped = wipeKioskSession(req.params.code);
    if (!wiped) {
      res.status(404).json({ error: 'Kiosk session not found.' });
      return;
    }
    res.json({ session: wiped });
  });

  // SEO robots.txt and XML sitemap covering all persona & showroom routes
  app.get('/robots.txt', (req, res) => {
    const origin = process.env.APP_URL || `${req.protocol}://${req.get('host')}`;
    res.type('text/plain').send(
      `User-agent: *\nAllow: /\nDisallow: /api/\nDisallow: /remote\nDisallow: /admin\nSitemap: ${origin}/sitemap.xml\n`,
    );
  });

  app.get('/sitemap.xml', (req, res) => {
    const origin = process.env.APP_URL || `${req.protocol}://${req.get('host')}`;
    const urls = ['/', '/studio', '/wedding', '/daily', '/catalog', '/counter', '/kiosk', '/how-it-works'];
    const today = new Date().toISOString().slice(0, 10);
    const body = `<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n${urls
      .map(
        (u) =>
          `  <url><loc>${origin}${u}</loc><lastmod>${today}</lastmod><changefreq>weekly</changefreq><priority>${u === '/' ? '1.0' : '0.8'}</priority></url>`,
      )
      .join('\n')}\n</urlset>`;
    res.type('application/xml').send(body);
  });

  const injectDynamicSocialMeta = async (rawHtml: string, req: express.Request): Promise<string> => {
    try {
      const voteMatch = req.path.match(/^\/vote\/([a-zA-Z0-9_-]+)$/i);
      const outfitId = typeof req.query.outfit === 'string' ? req.query.outfit : '';

      if (voteMatch) {
        const poll = await db.getFamilyPoll(voteMatch[1]);
        if (poll) {
          const title = escapeHtmlMeta(`${poll.title} — Vote Live on ${poll.storeName}`);
          const desc = escapeHtmlMeta(
            `Help choose from ${poll.options.length} shortlisted ${poll.occasion} outfits at ${poll.storeName}. ${poll.votes.length} family votes cast so far.`,
          );
          const firstImg = poll.options[0]?.imageUrl?.startsWith('/')
            ? escapeHtmlMeta(poll.options[0].imageUrl)
            : '/static/catalog/SV-110.jpg';
          return rawHtml
            .replace(/<title>.*?<\/title>/s, `<title>${title}</title>`)
            .replace(/property="og:title" content="[^"]*"/, `property="og:title" content="${title}"`)
            .replace(/property="og:description" content="[^"]*"/, `property="og:description" content="${desc}"`)
            .replace(/property="og:image" content="[^"]*"/, `property="og:image" content="${firstImg}"`);
        }
      } else if (outfitId) {
        const customCatalog = await db.listCustomOutfits();
        const outfit = findOutfit(outfitId, customCatalog);
        if (outfit) {
          const store = await db.getStoreConfig();
          const title = escapeHtmlMeta(`${outfit.title} — ₹${outfit.buyPrice.toLocaleString('en-IN')} | ${store.storeName}`);
          const desc = escapeHtmlMeta(`${outfit.fabric} · ${outfit.embroidery}. Try on live in the ${store.storeName} Virtual Mirror.`);
          const img = outfit.imageUrl.startsWith('/') ? escapeHtmlMeta(outfit.imageUrl) : '/static/catalog/SV-110.jpg';
          return rawHtml
            .replace(/<title>.*?<\/title>/s, `<title>${title}</title>`)
            .replace(/property="og:title" content="[^"]*"/, `property="og:title" content="${title}"`)
            .replace(/property="og:description" content="[^"]*"/, `property="og:description" content="${desc}"`)
            .replace(/property="og:image" content="[^"]*"/, `property="og:image" content="${img}"`);
        }
      }
    } catch {
      // Fallback to static meta
    }
    return rawHtml;
  };

  // Vite dev middleware or production static build
  if (process.env.NODE_ENV !== 'production') {
    const vite = await createViteServer({
      server: { middlewareMode: true, hmr: false, ws: false },
      appType: 'spa',
    });
    app.use(async (req, res, next) => {
      if (req.method === 'GET' && (req.path.startsWith('/vote/') || req.query.outfit)) {
        try {
          const raw = await fs.readFile(path.join(WORKSPACE_ROOT, 'index.html'), 'utf-8');
          const transformed = await vite.transformIndexHtml(req.originalUrl, raw);
          const enriched = await injectDynamicSocialMeta(transformed, req);
          res.status(200).set({ 'Content-Type': 'text/html' }).end(enriched);
          return;
        } catch {
          next();
          return;
        }
      }
      next();
    });
    app.use(vite.middlewares);
  } else {
    const distDir = path.resolve(WORKSPACE_ROOT, 'dist');
    app.use(
      express.static(distDir, {
        index: false,
        setHeaders: (res, filePath) => {
          if (filePath.includes(`${path.sep}assets${path.sep}`)) {
            res.setHeader('Cache-Control', 'public, max-age=31536000, immutable');
          } else if (
            filePath.endsWith(`${path.sep}sw.js`) ||
            filePath.endsWith(`${path.sep}manifest.webmanifest`) ||
            filePath.endsWith('.html')
          ) {
            res.setHeader('Cache-Control', 'no-cache, no-store, must-revalidate');
          }
        },
      }),
    );
    app.use(async (req, res, next) => {
      if (req.method !== 'GET' || req.path.startsWith('/api/')) {
        next();
        return;
      }
      const html = await fs.readFile(path.join(distDir, 'index.html'), 'utf-8');
      const enriched = await injectDynamicSocialMeta(html, req);
      res
        .status(200)
        .set({
          'Content-Type': 'text/html',
          'Cache-Control': 'no-cache, no-store, must-revalidate',
        })
        .end(enriched);
    });
  }

  const server = app.listen(PORT, '0.0.0.0', () => {
    console.log(`ShaadiVastra server running on http://0.0.0.0:${PORT} (database: ${db.driver})`);
  });

  const shutdown = () => {
    server.close(async () => {
      await closeCacheStore().catch(() => {});
      await db.close().catch(() => {});
      process.exit(0);
    });
  };
  process.on('SIGTERM', shutdown);
  process.on('SIGINT', shutdown);
}

startServer().catch((err) => {
  console.error('Failed to start ShaadiVastra server:', err);
  process.exit(1);
});
