import assert from 'node:assert/strict';
import fs from 'node:fs';
import os from 'node:os';
import path from 'node:path';
import { after, describe, it } from 'node:test';
import { mapToFashnCategory, type ConcreteConnectorId, type ConnectorExecutionContext, type TryOnConnector } from './connectors/providers';
import { registerColabWorker } from './connectors/colabWorkerStore';
import { normalizeConnectorId, parseConnectorChain, routeConnectorExecution, TryOnServiceError } from './tryonService';

const SAMPLE_CTX: ConnectorExecutionContext = {
  customerBase64: 'AAAA',
  customerMime: 'image/jpeg',
  garmentBase64: 'BBBB',
  garmentMime: 'image/jpeg',
  prompt: 'Dress customer in saree.',
  garmentType: 'Banarasi Saree',
  garmentPhotoType: 'folded-saree',
  fitScope: 'full-outfit',
};

function makeFakeRegistry(overrides: Partial<Record<ConcreteConnectorId, Partial<TryOnConnector>>> = {}): Record<ConcreteConnectorId, TryOnConnector> {
  const ids: ConcreteConnectorId[] = [
    'colab-gpu',
    'fashn-serverless',
    'pruna',
    'byteplus-seedream',
    'novita-qwen',
    'qwen-dashscope',
    'fal-klein',
    'nano-banana',
  ];
  const reg = {} as Record<ConcreteConnectorId, TryOnConnector>;
  for (const id of ids) {
    const custom = overrides[id] ?? {};
    reg[id] = {
      id,
      getStatus:
        custom.getStatus ||
        (() => ({
          id,
          label: id,
          costHint: '$0',
          configured: false,
          online: false,
          supportsFoldedPacket: true,
          isPaidGemini: id === 'nano-banana',
        })),
      run:
        custom.run ||
        (async () => {
          throw new Error(`${id} should not have been called`);
        }),
    };
  }
  return reg;
}

describe('Multi-Connector Try-On Router', () => {
  const origFallback = process.env.ALLOW_NANO_BANANA_FALLBACK;
  const origChain = process.env.TRYON_CONNECTOR_CHAIN;

  after(() => {
    if (origFallback === undefined) delete process.env.ALLOW_NANO_BANANA_FALLBACK;
    else process.env.ALLOW_NANO_BANANA_FALLBACK = origFallback;
    if (origChain === undefined) delete process.env.TRYON_CONNECTOR_CHAIN;
    else process.env.TRYON_CONNECTOR_CHAIN = origChain;
  });

  it('auto mode never falls back to nano-banana when ALLOW_NANO_BANANA_FALLBACK is false', async () => {
    delete process.env.ALLOW_NANO_BANANA_FALLBACK;
    delete process.env.TRYON_CONNECTOR_CHAIN;
    let nanoBananaCalled = false;

    const reg = makeFakeRegistry({
      'colab-gpu': {
        getStatus: () => ({
          id: 'colab-gpu',
          label: 'Colab GPU',
          costHint: '₹0',
          configured: true,
          online: true,
          supportsFoldedPacket: true,
        }),
        run: async () => {
          throw new Error('Colab temporary timeout');
        },
      },
      'nano-banana': {
        getStatus: () => ({
          id: 'nano-banana',
          label: 'Nano Banana',
          costHint: '~₹2.85',
          configured: true,
          online: true,
          supportsFoldedPacket: true,
          isPaidGemini: true,
        }),
        run: async () => {
          nanoBananaCalled = true;
          return { resultDataUrl: 'data:image/png;base64,BANANA', engineModel: 'gemini-3.1-flash-lite-image' };
        },
      },
    });

    await assert.rejects(
      () => routeConnectorExecution('auto', SAMPLE_CTX, reg),
      (err: unknown) =>
        err instanceof TryOnServiceError &&
        err.code === 'NO_CONNECTOR_AVAILABLE' &&
        err.statusCode === 503 &&
        err.message.includes('ALLOW_NANO_BANANA_FALLBACK=false'),
    );
    assert.equal(nanoBananaCalled, false, 'Paid Nano Banana must NEVER execute in auto mode');
  });

  it('auto mode succeeds via colab-gpu when online without touching nano-banana', async () => {
    process.env.ALLOW_NANO_BANANA_FALLBACK = 'false';
    const reg = makeFakeRegistry({
      'colab-gpu': {
        getStatus: () => ({
          id: 'colab-gpu',
          label: 'Colab GPU',
          costHint: '₹0',
          configured: true,
          online: true,
          supportsFoldedPacket: true,
        }),
        run: async () => ({
          resultDataUrl: 'data:image/jpeg;base64,COLABOK',
          engineModel: 'colab-fashn-v1.5 (T4)',
        }),
      },
    });

    const out = await routeConnectorExecution('auto', SAMPLE_CTX, reg);
    assert.equal(out.connectorId, 'colab-gpu');
    assert.equal(out.resultDataUrl, 'data:image/jpeg;base64,COLABOK');
  });

  it('explicit nano-banana selection invokes nano-banana directly', async () => {
    process.env.ALLOW_NANO_BANANA_FALLBACK = 'false';
    const reg = makeFakeRegistry({
      'nano-banana': {
        getStatus: () => ({
          id: 'nano-banana',
          label: 'Nano Banana',
          costHint: '~₹2.85',
          configured: true,
          online: true,
          supportsFoldedPacket: true,
          isPaidGemini: true,
        }),
        run: async () => ({
          resultDataUrl: 'data:image/png;base64,EXPLICIT',
          engineModel: 'gemini-3.1-flash-lite-image',
        }),
      },
    });

    const out = await routeConnectorExecution('nano-banana', SAMPLE_CTX, reg);
    assert.equal(out.connectorId, 'nano-banana');
    assert.equal(out.resultDataUrl, 'data:image/png;base64,EXPLICIT');
  });

  it('parseConnectorChain strips nano-banana unless explicitly enabled', () => {
    process.env.TRYON_CONNECTOR_CHAIN = 'colab-gpu,nano-banana,pruna';
    process.env.ALLOW_NANO_BANANA_FALLBACK = 'false';
    assert.deepEqual(parseConnectorChain(), ['colab-gpu', 'pruna']);

    process.env.ALLOW_NANO_BANANA_FALLBACK = 'true';
    assert.deepEqual(parseConnectorChain(), ['colab-gpu', 'nano-banana', 'pruna']);
  });

  it('maps Indian garments to FASHN categories and normalizes provider aliases', () => {
    assert.deepEqual(mapToFashnCategory('Banarasi Saree', 'full-outfit', 'folded-saree'), {
      category: 'one-pieces',
      fashnPhotoType: 'flat-lay',
    });
    assert.deepEqual(mapToFashnCategory('Silk Kurti', 'top-only', 'standard'), {
      category: 'tops',
      fashnPhotoType: 'model',
    });
    assert.equal(normalizeConnectorId('antigravity-nano-banana'), 'nano-banana');
    assert.equal(normalizeConnectorId('novita-qwen'), 'novita-qwen');
    assert.equal(normalizeConnectorId('unknown-foo'), 'auto');
  });

  it('registers Colab worker state cleanly in temp cwd', () => {
    const prevCwd = process.cwd();
    const tmpDir = fs.mkdtempSync(path.join(os.tmpdir(), 'sv-colab-test-'));
    try {
      process.chdir(tmpDir);
      const st = registerColabWorker({ url: 'https://demo.trycloudflare.com/', gpu_name: 'Tesla T4' });
      assert.equal(st.url, 'https://demo.trycloudflare.com');
      assert.equal(st.online, true);
      assert.equal(st.gpu_name, 'Tesla T4');
    } finally {
      process.chdir(prevCwd);
      fs.rmSync(tmpDir, { recursive: true, force: true });
    }
  });
});
