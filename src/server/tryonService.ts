import fs from 'node:fs/promises';
import path from 'node:path';
import { GoogleGenAI, ThinkingLevel } from '@google/genai';
import type {
  GarmentPhotoType,
  GuardrailResult,
  TryOnConnectorId,
  TryOnConnectorStatus,
  TryOnStylingOptions,
} from '../types';
import {
  buildIndianTryOnPrompt,
  evaluateCustomerPhotoGuardrail,
  inspectImageDimensions,
} from './pureLogic';
import {
  byteplusSeedreamConnector,
  colabGpuConnector,
  type ConcreteConnectorId,
  type ConnectorExecutionContext,
  type ConnectorExecutionResult,
  ConnectorHttpError,
  falKleinConnector,
  fashnServerlessConnector,
  novitaQwenConnector,
  prunaConnector,
  qwenDashscopeConnector,
  type TryOnConnector,
} from './connectors/providers';

const WORKSPACE_ROOT = path.resolve(process.cwd());

const DEFAULT_CONNECTOR_CHAIN: ConcreteConnectorId[] = [
  'colab-gpu',
  'fashn-serverless',
  'pruna',
  'byteplus-seedream',
  'novita-qwen',
  'qwen-dashscope',
  'fal-klein',
];

export class TryOnServiceError extends Error {
  statusCode: number;
  code: string;

  constructor(message: string, statusCode = 500, code = 'TRYON_ERROR') {
    super(message);
    this.statusCode = statusCode;
    this.code = code;
  }
}

function createGeminiClient(): GoogleGenAI {
  const apiKey = process.env.GEMINI_API_KEY?.trim();
  if (!apiKey) {
    throw new TryOnServiceError(
      'Gemini API key is not configured. Configure a free/cheap connector (Colab GPU / Pruna / BytePlus / Novita) or add GEMINI_API_KEY for explicit Nano Banana calls.',
      503,
      'API_KEY_MISSING',
    );
  }
  return new GoogleGenAI({
    apiKey,
    httpOptions: {
      headers: {
        'User-Agent': 'aistudio-build',
      },
    },
  });
}

function guessMimeFromPath(filePath: string): string {
  const ext = path.extname(filePath).toLowerCase();
  if (ext === '.png') return 'image/png';
  if (ext === '.webp') return 'image/webp';
  return 'image/jpeg';
}

export async function resolveImageInput(input: {
  dataUrlOrBase64?: string;
  localUrl?: string;
  buffer?: Buffer;
  mimeType?: string;
}): Promise<{ buffer: Buffer; base64: string; mimeType: string; guardrail: GuardrailResult | null }> {
  if (input.buffer && input.buffer.length > 0) {
    const dims = inspectImageDimensions(input.buffer);
    return {
      buffer: input.buffer,
      base64: input.buffer.toString('base64'),
      mimeType: input.mimeType || 'image/jpeg',
      guardrail: dims ? evaluateCustomerPhotoGuardrail(dims.width, dims.height) : null,
    };
  }

  if (input.dataUrlOrBase64 && input.dataUrlOrBase64.trim()) {
    const raw = input.dataUrlOrBase64.trim();
    const match = raw.match(/^data:(image\/[a-zA-Z0-9.+-]+);base64,(.+)$/s);
    const mimeType = match ? match[1] : input.mimeType || 'image/jpeg';
    const base64 = match ? match[2].replace(/\s+/g, '') : raw.replace(/\s+/g, '');
    const buffer = Buffer.from(base64, 'base64');
    const dims = inspectImageDimensions(buffer);
    return {
      buffer,
      base64,
      mimeType,
      guardrail: dims ? evaluateCustomerPhotoGuardrail(dims.width, dims.height) : null,
    };
  }

  if (input.localUrl && input.localUrl.trim()) {
    const cleanRel = input.localUrl.split('?')[0].replace(/^\/+/, '');
    const mappedRel = cleanRel.startsWith('uploads/')
      ? path.join('data', cleanRel)
      : cleanRel;
    const resolved = path.resolve(WORKSPACE_ROOT, mappedRel);
    const allowedPrefixes = [
      path.resolve(WORKSPACE_ROOT, 'static'),
      path.resolve(WORKSPACE_ROOT, 'src', 'assets', 'images'),
      path.resolve(WORKSPACE_ROOT, 'data', 'uploads'),
    ];
    const isAllowed = allowedPrefixes.some((prefix) => resolved.startsWith(prefix + path.sep));
    if (!isAllowed) {
      throw new TryOnServiceError('Invalid local image asset path.', 400, 'INVALID_IMAGE_PATH');
    }
    const buffer = await fs.readFile(resolved);
    const dims = inspectImageDimensions(buffer);
    return {
      buffer,
      base64: buffer.toString('base64'),
      mimeType: guessMimeFromPath(resolved),
      guardrail: dims ? evaluateCustomerPhotoGuardrail(dims.width, dims.height) : null,
    };
  }

  throw new TryOnServiceError('Missing required image input.', 400, 'MISSING_IMAGE');
}

async function runNanoBananaGemini(ctx: ConnectorExecutionContext): Promise<ConnectorExecutionResult> {
  const ai = createGeminiClient();
  const engineModel = 'gemini-3.1-flash-lite-image';

  const invokeGemini = () =>
    ai.models.generateContent({
      model: engineModel,
      contents: {
        parts: [
          { inlineData: { data: ctx.customerBase64, mimeType: ctx.customerMime } },
          { inlineData: { data: ctx.garmentBase64, mimeType: ctx.garmentMime } },
          { text: ctx.prompt },
        ],
      },
      config: { imageConfig: { aspectRatio: '3:4' } },
    });

  try {
    let response;
    try {
      response = await invokeGemini();
    } catch (firstErr: unknown) {
      const msg = firstErr instanceof Error ? firstErr.message.toLowerCase() : '';
      const isTransient =
        msg.includes('503') || msg.includes('unavailable') || msg.includes('econnreset') || msg.includes('timeout');
      if (!isTransient) throw firstErr;
      await new Promise((resolve) => setTimeout(resolve, 900));
      response = await invokeGemini();
    }

    let resultDataUrl = '';
    let stylistNote = '';
    for (const part of response.candidates?.[0]?.content?.parts ?? []) {
      if (part.inlineData?.data && !resultDataUrl) {
        const mime = part.inlineData.mimeType || 'image/png';
        resultDataUrl = `data:${mime};base64,${part.inlineData.data}`;
      } else if (part.text) {
        stylistNote += `${part.text} `;
      }
    }

    if (!resultDataUrl) {
      throw new TryOnServiceError(
        'Nano Banana returned no rendered garment image. Try another clear full-body photo or garment.',
        502,
        'EMPTY_MODEL_OUTPUT',
      );
    }

    return { resultDataUrl, engineModel, stylistNote: stylistNote.trim() || undefined };
  } catch (err: unknown) {
    if (err instanceof TryOnServiceError) throw err;
    const message = err instanceof Error ? err.message : 'Unexpected Gemini try-on failure';
    const lower = message.toLowerCase();
    if (lower.includes('403') || lower.includes('permission') || lower.includes('api_key_invalid')) {
      throw new TryOnServiceError('Gemini API key was rejected or lacks permission.', 403, 'API_KEY_INVALID');
    }
    if (lower.includes('429') || lower.includes('resource_exhausted') || lower.includes('quota')) {
      throw new TryOnServiceError('Gemini API quota reached for Nano Banana image generation.', 429, 'QUOTA_EXCEEDED');
    }
    throw new TryOnServiceError(`Nano Banana try-on failed: ${message}`, 502, 'UPSTREAM_ERROR');
  }
}

export const nanoBananaConnector: TryOnConnector = {
  id: 'nano-banana',
  getStatus() {
    const configured = Boolean(process.env.GEMINI_API_KEY?.trim());
    return {
      id: 'nano-banana',
      label: 'Google Gemini Nano Banana Lite (Paid Opt-In)',
      costHint: '~₹2.85 / img',
      configured,
      online: configured,
      supportsFoldedPacket: true,
      isPaidGemini: true,
    };
  },
  run: runNanoBananaGemini,
};

export function getAllConnectors(): Record<ConcreteConnectorId, TryOnConnector> {
  return {
    'colab-gpu': colabGpuConnector,
    'fashn-serverless': fashnServerlessConnector,
    pruna: prunaConnector,
    'byteplus-seedream': byteplusSeedreamConnector,
    'novita-qwen': novitaQwenConnector,
    'qwen-dashscope': qwenDashscopeConnector,
    'fal-klein': falKleinConnector,
    'nano-banana': nanoBananaConnector,
  };
}

export function isNanoBananaFallbackAllowed(): boolean {
  return process.env.ALLOW_NANO_BANANA_FALLBACK === 'true';
}

export function parseConnectorChain(): ConcreteConnectorId[] {
  const registry = getAllConnectors();
  const raw = process.env.TRYON_CONNECTOR_CHAIN?.trim();
  const base = raw
    ? raw
        .split(',')
        .map((s) => s.trim())
        .filter((id): id is ConcreteConnectorId => id in registry)
    : DEFAULT_CONNECTOR_CHAIN;
  const allowBanana = isNanoBananaFallbackAllowed();
  return base.filter((id) => allowBanana || id !== 'nano-banana');
}

export function listConnectorStatuses(): {
  connectors: TryOnConnectorStatus[];
  defaultConnector: TryOnConnectorId;
  allowNanoBananaFallback: boolean;
  connectorChain: ConcreteConnectorId[];
} {
  const registry = getAllConnectors();
  const order: ConcreteConnectorId[] = [
    'colab-gpu',
    'fashn-serverless',
    'pruna',
    'byteplus-seedream',
    'novita-qwen',
    'qwen-dashscope',
    'fal-klein',
    'nano-banana',
  ];
  return {
    connectors: order.map((id) => registry[id].getStatus()),
    defaultConnector: 'auto',
    allowNanoBananaFallback: isNanoBananaFallbackAllowed(),
    connectorChain: parseConnectorChain(),
  };
}

export function normalizeConnectorId(raw?: string | null): TryOnConnectorId {
  const val = String(raw || 'auto').trim().toLowerCase();
  if (val === '' || val === 'auto') return 'auto';
  if (val === 'antigravity-nano-banana' || val === 'nano-banana-pro' || val === 'gemini') {
    return 'nano-banana';
  }
  const registry = getAllConnectors();
  if (val in registry) return val as ConcreteConnectorId;
  return 'auto';
}

export async function routeConnectorExecution(
  requestedConnector: TryOnConnectorId,
  ctx: ConnectorExecutionContext,
  registry: Record<ConcreteConnectorId, TryOnConnector> = getAllConnectors(),
): Promise<ConnectorExecutionResult & { connectorId: ConcreteConnectorId }> {
  if (requestedConnector !== 'auto') {
    const chosen = registry[requestedConnector];
    if (!chosen) {
      throw new TryOnServiceError(`Unknown try-on connector '${requestedConnector}'.`, 400, 'UNKNOWN_CONNECTOR');
    }
    const status = chosen.getStatus();
    if (!status.configured) {
      throw new TryOnServiceError(
        `Connector "${status.label}" is not configured or registered yet.`,
        503,
        'CONNECTOR_NOT_CONFIGURED',
      );
    }
    try {
      const res = await chosen.run(ctx);
      return { ...res, connectorId: chosen.id };
    } catch (err) {
      if (err instanceof TryOnServiceError) throw err;
      if (err instanceof ConnectorHttpError) throw new TryOnServiceError(err.message, err.statusCode, err.code);
      throw new TryOnServiceError(
        err instanceof Error ? err.message : `Connector ${chosen.id} failed.`,
        502,
        'CONNECTOR_ERROR',
      );
    }
  }

  // Auto mode: ONLY try configured non-Banana connectors unless ALLOW_NANO_BANANA_FALLBACK=true
  const chain = parseConnectorChain();
  const attemptedErrors: string[] = [];

  for (const id of chain) {
    const candidate = registry[id];
    const status = candidate.getStatus();
    if (!status.configured) {
      continue;
    }
    if (id === 'colab-gpu' && !status.online) {
      // Allow run() one quick /warmup recovery chance only if a URL exists
    }
    try {
      const out = await candidate.run(ctx);
      return { ...out, connectorId: id };
    } catch (err) {
      const msg = err instanceof Error ? err.message : String(err);
      attemptedErrors.push(`${id}: ${msg}`);
    }
  }

  const bananaNote = isNanoBananaFallbackAllowed()
    ? ''
    : ' Auto fallback to paid Gemini Nano Banana is disabled (ALLOW_NANO_BANANA_FALLBACK=false).';
  const detail = attemptedErrors.length
    ? `Live fitting GPU is temporarily busy or restarting (${attemptedErrors[0]}). Previously tried showroom looks remain instant from cache; showroom admin can wake the Colab GPU worker or pick another connector.`
    : 'Live fitting GPU is currently sleeping. Previously generated showroom looks still open instantly; showroom admin can start the Colab GPU worker (or configure Pruna / BytePlus / Novita / Modal).';

  throw new TryOnServiceError(
    `${detail}${bananaNote}`,
    503,
    'NO_CONNECTOR_AVAILABLE',
  );
}

export async function runVirtualTryOn(params: {
  customerImage: { dataUrlOrBase64?: string; localUrl?: string; buffer?: Buffer; mimeType?: string };
  garmentImage: { dataUrlOrBase64?: string; localUrl?: string; buffer?: Buffer; mimeType?: string };
  outfitTitle: string;
  garmentType: string;
  garmentPhotoType: GarmentPhotoType;
  fabric?: string;
  embroidery?: string;
  styling: TryOnStylingOptions;
  connector?: TryOnConnectorId;
}): Promise<{
  connectorId: ConcreteConnectorId;
  resultDataUrl: string;
  engineModel: string;
  latencyMs: number;
  guardrail: GuardrailResult | null;
  stylistNote?: string;
}> {
  const startedAt = Date.now();
  const [customerResolved, garmentResolved] = await Promise.all([
    resolveImageInput(params.customerImage),
    resolveImageInput(params.garmentImage),
  ]);

  const prompt = buildIndianTryOnPrompt({
    outfitTitle: params.outfitTitle,
    garmentType: params.garmentType,
    garmentPhotoType: params.garmentPhotoType,
    fabric: params.fabric,
    embroidery: params.embroidery,
    styling: params.styling,
  });

  const out = await routeConnectorExecution(params.connector || 'auto', {
    customerBase64: customerResolved.base64,
    customerMime: customerResolved.mimeType,
    garmentBase64: garmentResolved.base64,
    garmentMime: garmentResolved.mimeType,
    prompt,
    garmentType: params.garmentType,
    garmentPhotoType: params.garmentPhotoType,
    fitScope: params.styling.fitScope,
  });

  return {
    connectorId: out.connectorId,
    resultDataUrl: out.resultDataUrl,
    engineModel: out.engineModel,
    latencyMs: Date.now() - startedAt,
    guardrail: customerResolved.guardrail,
    stylistNote: out.stylistNote,
  };
}

export async function generateIndianStylistAdvice(params: {
  outfitTitle: string;
  garmentType: string;
  occasion: string;
  modelSummary: string;
  drapeStyle: string;
  lang: 'en' | 'hi';
}): Promise<string> {
  const ai = createGeminiClient();
  const languageDirective =
    params.lang === 'hi'
      ? 'Respond in warm, natural Hindi (Devanagari script) suitable for an Indian wedding & saree showroom stylist.'
      : 'Respond in warm, concise English with natural Indian fashion terminology (zari, jhumka, mojari, pallu, potli).';

  const response = await ai.models.generateContent({
    model: 'gemini-4-hydrogen',
    contents: `Give a 3-point personalized showroom styling recommendation (1: Drape & Fit tip, 2: Jewellery & Accessories pairing, 3: Footwear & Hair/Makeup finish) for "${params.outfitTitle}" (${params.garmentType}) for occasion "${params.occasion}", worn by "${params.modelSummary}" with drape style "${params.drapeStyle}". Keep it crisp, warm, and under 110 words.`,
    config: {
      systemInstruction: `You are a senior Indian bridal & ethnic couture master stylist at ShaadiVastra. ${languageDirective}`,
      thinkingConfig: { thinkingLevel: ThinkingLevel.LOW },
    },
  });

  return (response.text ?? '').trim() || 'Pair this ensemble with antique gold accents and structured footwear for balanced showroom elegance.';
}
