import crypto from 'node:crypto';
import { createClient, type RedisClientType } from 'redis';

const KEY_PREFIX = 'sv:v2:';
const MAX_L1_ENTRIES = 500;

interface L1Entry {
  raw: string;
  expiresAt: number;
}

const l1Cache = new Map<string, L1Entry>();
let redisClient: RedisClientType | null = null;
let redisConnected = false;
let cacheDriver: 'redis' | 'memory' = 'memory';

function pruneL1IfNeeded(): void {
  if (l1Cache.size < MAX_L1_ENTRIES) return;
  const now = Date.now();
  for (const [k, entry] of l1Cache.entries()) {
    if (entry.expiresAt <= now) l1Cache.delete(k);
  }
  while (l1Cache.size >= MAX_L1_ENTRIES) {
    const oldest = l1Cache.keys().next().value;
    if (!oldest) break;
    l1Cache.delete(oldest);
  }
}

export async function initCacheStore(): Promise<void> {
  const url = process.env.REDIS_URL?.trim();
  if (!url) {
    cacheDriver = 'memory';
    redisConnected = false;
    return;
  }

  try {
    const client: RedisClientType = createClient({
      url,
      socket: {
        reconnectStrategy: (retries) => Math.min(retries * 200, 5000),
      },
    });
    client.on('error', (err: Error) => {
      redisConnected = false;
      console.warn('[cacheStore] Redis error (falling back to L1 memory):', err.message);
    });
    client.on('ready', () => {
      redisConnected = true;
    });
    client.on('end', () => {
      redisConnected = false;
    });
    await client.connect();
    await client.ping();
    redisClient = client;
    redisConnected = true;
    cacheDriver = 'redis';
    console.log(`[cacheStore] Connected to Redis (${url})`);
  } catch (err) {
    redisClient = null;
    redisConnected = false;
    cacheDriver = 'memory';
    console.warn(
      '[cacheStore] Could not connect to Redis, using L1 memory cache:',
      err instanceof Error ? err.message : err,
    );
  }
}

export async function closeCacheStore(): Promise<void> {
  if (redisClient) {
    try {
      await redisClient.quit();
    } catch {
      // Ignore shutdown error
    }
    redisClient = null;
    redisConnected = false;
  }
}

export function clearL1CacheForTests(): void {
  l1Cache.clear();
}

export function getCacheStatus(): {
  driver: 'redis' | 'memory';
  connected: boolean;
  l1Entries: number;
} {
  return {
    driver: cacheDriver,
    connected: cacheDriver === 'redis' ? redisConnected : true,
    l1Entries: l1Cache.size,
  };
}

export async function cacheGetJson<T>(
  key: string,
): Promise<{ value: T; layer: 'l1' | 'redis' } | null> {
  const now = Date.now();
  const l1Hit = l1Cache.get(key);
  if (l1Hit) {
    if (l1Hit.expiresAt > now) {
      return { value: JSON.parse(l1Hit.raw) as T, layer: 'l1' };
    }
    l1Cache.delete(key);
  }

  if (redisClient && redisConnected) {
    try {
      const raw = await redisClient.get(`${KEY_PREFIX}${key}`);
      if (raw) {
        const parsed = JSON.parse(raw) as T;
        pruneL1IfNeeded();
        l1Cache.set(key, { raw, expiresAt: now + 30_000 });
        return { value: parsed, layer: 'redis' };
      }
    } catch {
      // Non-fatal Redis read failure
    }
  }
  return null;
}

export async function cacheSetJson(key: string, value: unknown, ttlSec: number): Promise<void> {
  const safeTtl = Math.max(1, Math.floor(ttlSec));
  const raw = JSON.stringify(value);
  const now = Date.now();
  pruneL1IfNeeded();
  l1Cache.set(key, { raw, expiresAt: now + safeTtl * 1000 });

  if (redisClient && redisConnected) {
    try {
      await redisClient.set(`${KEY_PREFIX}${key}`, raw, { EX: safeTtl });
    } catch {
      // Non-fatal Redis write failure
    }
  }
}

export async function cacheDelPrefix(prefix: string): Promise<void> {
  for (const k of [...l1Cache.keys()]) {
    if (k.startsWith(prefix)) {
      l1Cache.delete(k);
    }
  }

  if (redisClient && redisConnected) {
    try {
      const pattern = `${KEY_PREFIX}${prefix}*`;
      const keysToDelete: string[] = [];
      for await (const batchOrKey of redisClient.scanIterator({ MATCH: pattern, COUNT: 100 })) {
        if (Array.isArray(batchOrKey)) {
          for (const k of batchOrKey) {
            keysToDelete.push(String(k));
          }
        } else {
          keysToDelete.push(String(batchOrKey));
        }
      }
      if (keysToDelete.length > 0) {
        await redisClient.del(keysToDelete);
      }
    } catch {
      // Non-fatal Redis invalidation failure
    }
  }
}

export function sha256Short(input: string | Buffer): string {
  return crypto.createHash('sha256').update(input).digest('hex').slice(0, 24);
}

/**
 * Deterministic hash for custom guest photos / counter packet scans (kept exclusively in
 * Redis / RAM with short TTL and NEVER written to persistent disk to uphold DPDP compliance).
 */
export function computeEphemeralTryOnHash(params: {
  customerIdentity: string | Buffer;
  garmentIdentity: string | Buffer;
  drapeStyle: string;
  blouseStyle: string;
  fitScope: string;
  venueLighting: string;
  unstitchedStyle?: string;
}): string {
  const h = crypto.createHash('sha256');
  h.update('ephem-v1|');
  h.update(params.customerIdentity);
  h.update('|');
  h.update(params.garmentIdentity);
  h.update(
    `|${params.drapeStyle}|${params.blouseStyle}|${params.fitScope}|${params.venueLighting}|${params.unstitchedStyle || ''}`,
  );
  return h.digest('hex').slice(0, 24);
}
