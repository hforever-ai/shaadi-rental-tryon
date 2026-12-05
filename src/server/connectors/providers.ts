import type {
  FitScope,
  GarmentPhotoType,
  TryOnConnectorId,
  TryOnConnectorStatus,
} from '../../types';
import {
  loadColabWorkerState,
  markColabOffline,
  pingColabWorker,
  recordColabJobServed,
} from './colabWorkerStore';

export type ConcreteConnectorId = Exclude<TryOnConnectorId, 'auto'>;

export interface ConnectorExecutionContext {
  customerBase64: string;
  customerMime: string;
  garmentBase64: string;
  garmentMime: string;
  prompt: string;
  garmentType: string;
  garmentPhotoType: GarmentPhotoType;
  fitScope: FitScope;
}

export interface ConnectorExecutionResult {
  resultDataUrl: string;
  engineModel: string;
  stylistNote?: string;
}

export class ConnectorHttpError extends Error {
  statusCode: number;
  code: string;

  constructor(message: string, statusCode = 502, code = 'CONNECTOR_ERROR') {
    super(message);
    this.statusCode = statusCode;
    this.code = code;
  }
}

export interface TryOnConnector {
  readonly id: ConcreteConnectorId;
  getStatus(): TryOnConnectorStatus;
  run(ctx: ConnectorExecutionContext): Promise<ConnectorExecutionResult>;
}

/** Map Indian garment attributes and fit scope onto FASHN VTON v1.5 categories. */
export function mapToFashnCategory(
  garmentType: string,
  fitScope: FitScope,
  garmentPhotoType: GarmentPhotoType,
): { category: 'tops' | 'bottoms' | 'one-pieces'; fashnPhotoType: 'model' | 'flat-lay' } {
  let category: 'tops' | 'bottoms' | 'one-pieces' = 'one-pieces';
  if (fitScope === 'top-only') {
    category = 'tops';
  } else if (fitScope === 'bottom-only') {
    category = 'bottoms';
  } else {
    const gt = garmentType.toLowerCase();
    if (gt.includes('blouse') || gt.includes('shirt') || gt.includes('top') || gt.includes('kurti')) {
      category = 'tops';
    } else if (gt.includes('trouser') || gt.includes('pant') || gt.includes('skirt')) {
      category = 'bottoms';
    } else {
      category = 'one-pieces';
    }
  }
  const fashnPhotoType: 'model' | 'flat-lay' =
    garmentPhotoType === 'standard' ? 'model' : 'flat-lay';
  return { category, fashnPhotoType };
}

function toDataUri(base64: string, mimeType: string): string {
  return `data:${mimeType || 'image/jpeg'};base64,${base64}`;
}

async function fetchImageAsDataUrl(url: string, headers: Record<string, string> = {}): Promise<string> {
  const res = await fetch(url, { headers, signal: AbortSignal.timeout(90_000) });
  if (!res.ok) {
    throw new ConnectorHttpError(`Failed to download rendered image (${res.status})`, 502, 'IMAGE_DOWNLOAD_FAILED');
  }
  const mime = res.headers.get('content-type')?.split(';')[0]?.trim() || 'image/png';
  const buf = Buffer.from(await res.arrayBuffer());
  return `data:${mime};base64,${buf.toString('base64')}`;
}

async function runFashnHttpWorker(
  endpointUrl: string,
  ctx: ConnectorExecutionContext,
  options: { bearerToken?: string; labelPrefix: string },
): Promise<ConnectorExecutionResult> {
  const mapped = mapToFashnCategory(ctx.garmentType, ctx.fitScope, ctx.garmentPhotoType);
  const headers: Record<string, string> = { 'Content-Type': 'application/json' };
  if (options.bearerToken) {
    headers.Authorization = `Bearer ${options.bearerToken}`;
  }
  const base = endpointUrl.replace(/\/+$/, '');
  const res = await fetch(`${base}/tryon`, {
    method: 'POST',
    headers,
    body: JSON.stringify({
      person_b64: ctx.customerBase64,
      garment_b64: ctx.garmentBase64,
      category: mapped.category,
      garment_photo_type: mapped.fashnPhotoType,
      steps: 18,
      seed: 42,
      prompt: ctx.prompt,
    }),
    signal: AbortSignal.timeout(120_000),
  });
  if (!res.ok) {
    const errText = await res.text().catch(() => '');
    throw new ConnectorHttpError(
      `${options.labelPrefix} worker HTTP ${res.status}: ${errText.slice(0, 180)}`,
      res.status >= 500 ? 503 : 502,
      'WORKER_HTTP_ERROR',
    );
  }
  const data = (await res.json()) as { image_b64?: string; gpu_name?: string };
  if (!data.image_b64) {
    throw new ConnectorHttpError(`${options.labelPrefix} worker returned empty image_b64`, 502, 'EMPTY_MODEL_OUTPUT');
  }
  const imageUrl = data.image_b64.startsWith('data:')
    ? data.image_b64
    : `data:image/jpeg;base64,${data.image_b64}`;
  return {
    resultDataUrl: imageUrl,
    engineModel: `${options.labelPrefix} (${data.gpu_name || 'FASHN v1.5'})`,
  };
}

export const colabGpuConnector: TryOnConnector = {
  id: 'colab-gpu',
  getStatus() {
    const state = loadColabWorkerState();
    const configured = Boolean(state.url.trim());
    return {
      id: 'colab-gpu',
      label: 'Colab Dedicated GPU (FASHN v1.5)',
      costHint: '₹0 (Colab Compute)',
      configured,
      online: Boolean(configured && state.online),
      supportsFoldedPacket: true,
      detail: state.gpu_name ? `${state.gpu_name} · ${state.jobs_served} jobs` : undefined,
    };
  },
  async run(ctx) {
    let state = loadColabWorkerState();
    if (!state.url.trim()) {
      throw new ConnectorHttpError(
        'No Colab GPU worker is registered yet. Run the headless Colab worker or notebook first.',
        503,
        'CONNECTOR_NOT_CONFIGURED',
      );
    }
    if (!state.online) {
      const recovered = await pingColabWorker();
      if (!recovered) {
        throw new ConnectorHttpError('Registered Colab GPU worker is currently offline.', 503, 'CONNECTOR_OFFLINE');
      }
      state = loadColabWorkerState();
    }
    try {
      const out = await runFashnHttpWorker(state.url, ctx, {
        labelPrefix: 'colab-fashn-v1.5',
      });
      recordColabJobServed(state.gpu_name);
      return out;
    } catch (err) {
      markColabOffline();
      throw err;
    }
  },
};

export const fashnServerlessConnector: TryOnConnector = {
  id: 'fashn-serverless',
  getStatus() {
    const url = process.env.FASHN_WORKER_URL?.trim() || '';
    const configured = Boolean(url);
    return {
      id: 'fashn-serverless',
      label: 'Serverless FASHN v1.5 (Modal / RunPod)',
      costHint: '~₹0.12 / img',
      configured,
      online: configured,
      supportsFoldedPacket: true,
    };
  },
  async run(ctx) {
    const url = process.env.FASHN_WORKER_URL?.trim();
    if (!url) {
      throw new ConnectorHttpError('FASHN_WORKER_URL is not configured.', 503, 'CONNECTOR_NOT_CONFIGURED');
    }
    return runFashnHttpWorker(url, ctx, {
      bearerToken: process.env.FASHN_WORKER_TOKEN?.trim(),
      labelPrefix: 'fashn-v1.5-serverless',
    });
  },
};

async function uploadToPrunaFiles(
  baseUrl: string,
  apiKey: string,
  base64: string,
  mimeType: string,
  filename: string,
): Promise<string> {
  const form = new FormData();
  const blob = new Blob([Buffer.from(base64, 'base64')], { type: mimeType || 'image/jpeg' });
  form.append('content', blob, filename);
  const res = await fetch(`${baseUrl}/v1/files`, {
    method: 'POST',
    headers: { apikey: apiKey },
    body: form,
    signal: AbortSignal.timeout(60_000),
  });
  if (!res.ok) {
    throw new ConnectorHttpError(`Pruna upload HTTP ${res.status}`, 502, 'PRUNA_UPLOAD_FAILED');
  }
  const data = (await res.json()) as { urls?: { get?: string } };
  if (!data.urls?.get) {
    throw new ConnectorHttpError('Pruna upload response missing urls.get', 502, 'PRUNA_UPLOAD_FAILED');
  }
  return data.urls.get;
}

export const prunaConnector: TryOnConnector = {
  id: 'pruna',
  getStatus() {
    const configured = Boolean(process.env.PRUNA_API_KEY?.trim());
    return {
      id: 'pruna',
      label: 'Pruna AI (p-image-edit Turbo)',
      costHint: '$0.008–$0.010 / img',
      configured,
      online: configured,
      supportsFoldedPacket: true,
    };
  },
  async run(ctx) {
    const apiKey = process.env.PRUNA_API_KEY?.trim();
    if (!apiKey) {
      throw new ConnectorHttpError('PRUNA_API_KEY is not configured.', 503, 'CONNECTOR_NOT_CONFIGURED');
    }
    const baseUrl = (process.env.PRUNA_BASE_URL || 'https://api.pruna.ai').replace(/\/+$/, '');
    const model = process.env.PRUNA_MODEL?.trim() || 'p-image-edit';
    const [custUrl, garmUrl] = await Promise.all([
      uploadToPrunaFiles(baseUrl, apiKey, ctx.customerBase64, ctx.customerMime, 'customer.jpg'),
      uploadToPrunaFiles(baseUrl, apiKey, ctx.garmentBase64, ctx.garmentMime, 'garment.jpg'),
    ]);

    const predRes = await fetch(`${baseUrl}/v1/predictions`, {
      method: 'POST',
      headers: {
        apikey: apiKey,
        'Content-Type': 'application/json',
        Model: model,
        'Try-Sync': 'true',
      },
      body: JSON.stringify({
        input: {
          prompt: ctx.prompt,
          images: [custUrl, garmUrl],
          aspect_ratio: '3:4',
          turbo: true,
        },
      }),
      signal: AbortSignal.timeout(90_000),
    });
    if (!predRes.ok) {
      const txt = await predRes.text().catch(() => '');
      throw new ConnectorHttpError(`Pruna prediction HTTP ${predRes.status}: ${txt.slice(0, 180)}`, 502, 'PRUNA_ERROR');
    }
    let pred = (await predRes.json()) as {
      id?: string;
      status?: string;
      get_url?: string;
      generation_url?: string;
      error?: string;
    };

    const started = Date.now();
    while (pred.status !== 'succeeded') {
      if (pred.status === 'failed' || pred.status === 'canceled') {
        throw new ConnectorHttpError(`Pruna prediction ${pred.status}: ${pred.error || ''}`, 502, 'PRUNA_FAILED');
      }
      if (Date.now() - started > 90_000) {
        throw new ConnectorHttpError('Pruna prediction timed out.', 504, 'PRUNA_TIMEOUT');
      }
      await new Promise((r) => setTimeout(r, 1000));
      const pollUrl = pred.get_url || `${baseUrl}/v1/predictions/status/${pred.id}`;
      const pollRes = await fetch(pollUrl, { headers: { apikey: apiKey }, signal: AbortSignal.timeout(30_000) });
      if (!pollRes.ok) {
        throw new ConnectorHttpError(`Pruna poll HTTP ${pollRes.status}`, 502, 'PRUNA_ERROR');
      }
      pred = (await pollRes.json()) as typeof pred;
    }

    if (!pred.generation_url) {
      throw new ConnectorHttpError('Pruna prediction succeeded without generation_url.', 502, 'EMPTY_MODEL_OUTPUT');
    }
    const genUrl = pred.generation_url.startsWith('http')
      ? pred.generation_url
      : `${baseUrl}${pred.generation_url.startsWith('/') ? '' : '/'}${pred.generation_url}`;
    const resultDataUrl = await fetchImageAsDataUrl(genUrl, { apikey: apiKey });
    return { resultDataUrl, engineModel: `pruna/${model}` };
  },
};

export const byteplusSeedreamConnector: TryOnConnector = {
  id: 'byteplus-seedream',
  getStatus() {
    const configured = Boolean((process.env.ARK_API_KEY || process.env.BYTEPLUS_ARK_API_KEY)?.trim());
    return {
      id: 'byteplus-seedream',
      label: 'BytePlus Seedream 5.0/5.5',
      costHint: '$0.018 / img',
      configured,
      online: configured,
      supportsFoldedPacket: true,
    };
  },
  async run(ctx) {
    const apiKey = (process.env.ARK_API_KEY || process.env.BYTEPLUS_ARK_API_KEY)?.trim();
    if (!apiKey) {
      throw new ConnectorHttpError('ARK_API_KEY / BYTEPLUS_ARK_API_KEY is not configured.', 503, 'CONNECTOR_NOT_CONFIGURED');
    }
    const baseUrl = (
      process.env.BYTEPLUS_ARK_BASE_URL || 'https://ark.ap-southeast.bytepluses.com/api/v3'
    ).replace(/\/+$/, '');
    const model = process.env.BYTEPLUS_MODEL?.trim() || 'seedream-5-0-lite';

    const res = await fetch(`${baseUrl}/images/generations`, {
      method: 'POST',
      headers: {
        Authorization: `Bearer ${apiKey}`,
        'Content-Type': 'application/json',
      },
      body: JSON.stringify({
        model,
        prompt: ctx.prompt,
        image: [
          toDataUri(ctx.customerBase64, ctx.customerMime),
          toDataUri(ctx.garmentBase64, ctx.garmentMime),
        ],
        size: '2K',
        watermark: false,
        response_format: 'b64_json',
      }),
      signal: AbortSignal.timeout(120_000),
    });
    if (!res.ok) {
      const txt = await res.text().catch(() => '');
      throw new ConnectorHttpError(`BytePlus HTTP ${res.status}: ${txt.slice(0, 180)}`, 502, 'BYTEPLUS_ERROR');
    }
    const data = (await res.json()) as {
      data?: Array<{ b64_json?: string; url?: string }>;
      images?: Array<{ b64_json?: string; url?: string }>;
    };
    const item = (data.data || data.images || [])[0];
    if (!item) {
      throw new ConnectorHttpError('BytePlus Seedream returned no images.', 502, 'EMPTY_MODEL_OUTPUT');
    }
    const resultDataUrl = item.b64_json
      ? `data:image/png;base64,${item.b64_json}`
      : item.url
        ? await fetchImageAsDataUrl(item.url)
        : '';
    if (!resultDataUrl) {
      throw new ConnectorHttpError('BytePlus response missing b64_json/url.', 502, 'EMPTY_MODEL_OUTPUT');
    }
    return { resultDataUrl, engineModel: `byteplus/${model}` };
  },
};

export const novitaQwenConnector: TryOnConnector = {
  id: 'novita-qwen',
  getStatus() {
    const configured = Boolean(process.env.NOVITA_API_KEY?.trim());
    return {
      id: 'novita-qwen',
      label: 'Novita AI (Qwen-Image-Edit)',
      costHint: '$0.020 / img',
      configured,
      online: configured,
      supportsFoldedPacket: true,
    };
  },
  async run(ctx) {
    const apiKey = process.env.NOVITA_API_KEY?.trim();
    if (!apiKey) {
      throw new ConnectorHttpError('NOVITA_API_KEY is not configured.', 503, 'CONNECTOR_NOT_CONFIGURED');
    }
    const endpoint =
      process.env.NOVITA_TRYON_URL?.trim() || 'https://api.novita.ai/v3/async/qwen-image-edit';
    const res = await fetch(endpoint, {
      method: 'POST',
      headers: {
        Authorization: `Bearer ${apiKey}`,
        'Content-Type': 'application/json',
      },
      body: JSON.stringify({
        prompt: ctx.prompt,
        images: [
          toDataUri(ctx.customerBase64, ctx.customerMime),
          toDataUri(ctx.garmentBase64, ctx.garmentMime),
        ],
      }),
      signal: AbortSignal.timeout(90_000),
    });
    if (!res.ok) {
      const txt = await res.text().catch(() => '');
      throw new ConnectorHttpError(`Novita HTTP ${res.status}: ${txt.slice(0, 180)}`, 502, 'NOVITA_ERROR');
    }
    const initial = (await res.json()) as {
      task_id?: string;
      images?: Array<{ image_url?: string }>;
    };
    if (initial.images?.[0]?.image_url) {
      return {
        resultDataUrl: await fetchImageAsDataUrl(initial.images[0].image_url),
        engineModel: 'novita/qwen-image-edit',
      };
    }
    if (!initial.task_id) {
      throw new ConnectorHttpError('Novita returned neither images nor task_id.', 502, 'EMPTY_MODEL_OUTPUT');
    }

    const started = Date.now();
    while (Date.now() - started < 120_000) {
      await new Promise((r) => setTimeout(r, 1500));
      const pollRes = await fetch(
        `https://api.novita.ai/v3/async/task-result?task_id=${encodeURIComponent(initial.task_id)}`,
        { headers: { Authorization: `Bearer ${apiKey}` }, signal: AbortSignal.timeout(30_000) },
      );
      if (!pollRes.ok) {
        throw new ConnectorHttpError(`Novita poll HTTP ${pollRes.status}`, 502, 'NOVITA_ERROR');
      }
      const poll = (await pollRes.json()) as {
        task?: { status?: string; reason?: string };
        images?: Array<{ image_url?: string }>;
      };
      const status = poll.task?.status;
      if (status === 'TASK_STATUS_SUCCEED' && poll.images?.[0]?.image_url) {
        return {
          resultDataUrl: await fetchImageAsDataUrl(poll.images[0].image_url),
          engineModel: 'novita/qwen-image-edit',
        };
      }
      if (status === 'TASK_STATUS_FAILED') {
        throw new ConnectorHttpError(`Novita task failed: ${poll.task?.reason || ''}`, 502, 'NOVITA_FAILED');
      }
    }
    throw new ConnectorHttpError('Novita task timed out.', 504, 'NOVITA_TIMEOUT');
  },
};

export const qwenDashscopeConnector: TryOnConnector = {
  id: 'qwen-dashscope',
  getStatus() {
    const configured = Boolean(process.env.DASHSCOPE_API_KEY?.trim());
    return {
      id: 'qwen-dashscope',
      label: 'Alibaba Qwen-Image (DashScope)',
      costHint: '$0.030–$0.042 / img',
      configured,
      online: configured,
      supportsFoldedPacket: true,
    };
  },
  async run(ctx) {
    const apiKey = process.env.DASHSCOPE_API_KEY?.trim();
    if (!apiKey) {
      throw new ConnectorHttpError('DASHSCOPE_API_KEY is not configured.', 503, 'CONNECTOR_NOT_CONFIGURED');
    }
    const baseUrl = (
      process.env.QWEN_IMAGE_BASE_URL || 'https://dashscope-intl.aliyuncs.com/api/v1'
    ).replace(/\/+$/, '');
    const model = process.env.QWEN_IMAGE_MODEL?.trim() || 'qwen-image-2.1-turbo';

    const res = await fetch(`${baseUrl}/services/aigc/multimodal-generation/generation`, {
      method: 'POST',
      headers: {
        Authorization: `Bearer ${apiKey}`,
        'Content-Type': 'application/json',
      },
      body: JSON.stringify({
        model,
        input: {
          messages: [
            {
              role: 'user',
              content: [
                { image: toDataUri(ctx.customerBase64, ctx.customerMime) },
                { image: toDataUri(ctx.garmentBase64, ctx.garmentMime) },
                { text: ctx.prompt },
              ],
            },
          ],
        },
        parameters: { n: 1, prompt_extend: true, watermark: false },
      }),
      signal: AbortSignal.timeout(120_000),
    });
    const data = (await res.json().catch(() => ({}))) as {
      code?: string;
      message?: string;
      output?: { choices?: Array<{ message?: { content?: Array<{ image?: string }> } }> };
    };
    if (!res.ok || data.code) {
      throw new ConnectorHttpError(
        `DashScope Qwen error (${res.status}): ${data.message || data.code || 'unknown'}`,
        502,
        'DASHSCOPE_ERROR',
      );
    }
    const content = data.output?.choices?.[0]?.message?.content ?? [];
    const imageUrl = content.find((p) => Boolean(p.image))?.image;
    if (!imageUrl) {
      throw new ConnectorHttpError('DashScope Qwen returned no output image.', 502, 'EMPTY_MODEL_OUTPUT');
    }
    return {
      resultDataUrl: await fetchImageAsDataUrl(imageUrl),
      engineModel: `dashscope/${model}`,
    };
  },
};

export const falKleinConnector: TryOnConnector = {
  id: 'fal-klein',
  getStatus() {
    const configured = Boolean(process.env.FAL_KEY?.trim());
    return {
      id: 'fal-klein',
      label: 'fal.ai (FLUX.2 Klein / FASHN)',
      costHint: '$0.009 / img',
      configured,
      online: configured,
      supportsFoldedPacket: true,
    };
  },
  async run(ctx) {
    const falKey = process.env.FAL_KEY?.trim();
    if (!falKey) {
      throw new ConnectorHttpError('FAL_KEY is not configured.', 503, 'CONNECTOR_NOT_CONFIGURED');
    }
    const model = process.env.FAL_TRYON_MODEL?.trim() || 'fal-ai/flux-2/klein/4b/edit';
    const mapped = mapToFashnCategory(ctx.garmentType, ctx.fitScope, ctx.garmentPhotoType);
    const body = model.includes('fashn')
      ? {
          model_image: toDataUri(ctx.customerBase64, ctx.customerMime),
          garment_image: toDataUri(ctx.garmentBase64, ctx.garmentMime),
          category: mapped.category,
        }
      : {
          prompt: ctx.prompt,
          image_urls: [
            toDataUri(ctx.customerBase64, ctx.customerMime),
            toDataUri(ctx.garmentBase64, ctx.garmentMime),
          ],
        };

    const res = await fetch(`https://fal.run/${model}`, {
      method: 'POST',
      headers: {
        Authorization: `Key ${falKey}`,
        'Content-Type': 'application/json',
      },
      body: JSON.stringify(body),
      signal: AbortSignal.timeout(120_000),
    });
    if (!res.ok) {
      const txt = await res.text().catch(() => '');
      throw new ConnectorHttpError(`fal.ai HTTP ${res.status}: ${txt.slice(0, 180)}`, 502, 'FAL_ERROR');
    }
    const data = (await res.json()) as {
      images?: Array<{ url?: string }>;
      image?: { url?: string };
    };
    const imgUrl = data.images?.[0]?.url || data.image?.url;
    if (!imgUrl) {
      throw new ConnectorHttpError('fal.ai returned no output image URL.', 502, 'EMPTY_MODEL_OUTPUT');
    }
    return {
      resultDataUrl: await fetchImageAsDataUrl(imgUrl),
      engineModel: model,
    };
  },
};
