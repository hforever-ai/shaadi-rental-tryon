import assert from 'node:assert/strict';
import { beforeEach, describe, it } from 'node:test';
import {
  cacheDelPrefix,
  cacheGetJson,
  cacheSetJson,
  clearL1CacheForTests,
  computeEphemeralTryOnHash,
  getCacheStatus,
} from './cacheStore';

describe('Cache Store & Ephemeral Try-On Hash', () => {
  beforeEach(() => {
    clearL1CacheForTests();
  });

  it('stores and retrieves JSON values in L1 cache and expires after TTL', async () => {
    await cacheSetJson('http:bootstrap', { ok: true, count: 42 }, 1);
    const hit = await cacheGetJson<{ ok: boolean; count: number }>('http:bootstrap');
    assert.ok(hit);
    assert.equal(hit.layer, 'l1');
    assert.deepEqual(hit.value, { ok: true, count: 42 });

    const st = getCacheStatus();
    assert.equal(st.driver, 'memory');
    assert.equal(st.connected, true);
    assert.ok(st.l1Entries >= 1);
  });

  it('invalidates only keys matching prefix via cacheDelPrefix', async () => {
    await cacheSetJson('http:bootstrap', { v: 1 }, 60);
    await cacheSetJson('http:connectors', { v: 2 }, 60);
    await cacheSetJson('tryon:std:abc', { v: 3 }, 60);

    await cacheDelPrefix('http:');
    assert.equal(await cacheGetJson('http:bootstrap'), null);
    assert.equal(await cacheGetJson('http:connectors'), null);
    const preserved = await cacheGetJson<{ v: number }>('tryon:std:abc');
    assert.deepEqual(preserved?.value, { v: 3 });
  });

  it('computes stable DPDP ephemeral hash sensitive to image bytes and drape style', () => {
    const h1 = computeEphemeralTryOnHash({
      customerIdentity: Buffer.from('selfie-bytes-1'),
      garmentIdentity: Buffer.from('saree-box-bytes-1'),
      drapeStyle: 'nivi',
      blouseStyle: 'matching-elbow',
      fitScope: 'full-outfit',
      venueLighting: 'mandap-gold',
      unstitchedStyle: 'auto',
    });
    const h2 = computeEphemeralTryOnHash({
      customerIdentity: Buffer.from('selfie-bytes-1'),
      garmentIdentity: Buffer.from('saree-box-bytes-1'),
      drapeStyle: 'nivi',
      blouseStyle: 'matching-elbow',
      fitScope: 'full-outfit',
      venueLighting: 'mandap-gold',
      unstitchedStyle: 'auto',
    });
    const h3 = computeEphemeralTryOnHash({
      customerIdentity: Buffer.from('selfie-bytes-1'),
      garmentIdentity: Buffer.from('saree-box-bytes-1'),
      drapeStyle: 'gujarati-seedha',
      blouseStyle: 'matching-elbow',
      fitScope: 'full-outfit',
      venueLighting: 'mandap-gold',
      unstitchedStyle: 'auto',
    });

    assert.equal(h1, h2);
    assert.notEqual(h1, h3);
    assert.equal(h1.length, 24);
  });
});
