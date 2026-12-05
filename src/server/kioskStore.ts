import type { Response } from 'express';
import type { AppTheme, KioskSessionState, TryOnResultRecord } from '../types';
import { generatePairingCode } from './pureLogic';

interface SessionRecord {
  state: KioskSessionState;
  listeners: Set<Response>;
}

const sessions = new Map<string, SessionRecord>();

function broadcast(record: SessionRecord): void {
  const payload = `data: ${JSON.stringify(record.state)}\n\n`;
  for (const res of record.listeners) {
    try {
      res.write(payload);
    } catch {
      record.listeners.delete(res);
    }
  }
}

export function createKioskSession(theme: AppTheme = 'wedding'): KioskSessionState {
  const existing = new Set(sessions.keys());
  const code = generatePairingCode(existing);
  const now = new Date().toISOString();
  const state: KioskSessionState = {
    code,
    createdAt: now,
    updatedAt: now,
    status: 'idle',
    pairedClients: 0,
    customerLabel: 'Ready for Guest',
    customerImageUrl: null,
    selectedOutfitId: null,
    selectedOutfitTitle: null,
    garmentImageUrl: null,
    activeResult: null,
    compareList: [],
    errorMessage: null,
    theme,
    privacyExpiresAt: null,
  };
  sessions.set(code, { state, listeners: new Set() });
  return state;
}

export function getKioskSession(code: string): KioskSessionState | null {
  return sessions.get(code)?.state ?? null;
}

export function subscribeKioskSession(code: string, res: Response): boolean {
  const record = sessions.get(code);
  if (!record) return false;
  record.listeners.add(res);
  res.write(`data: ${JSON.stringify(record.state)}\n\n`);
  res.on('close', () => {
    record.listeners.delete(res);
  });
  return true;
}

export function updateKioskSession(
  code: string,
  patch: Partial<KioskSessionState>,
): KioskSessionState | null {
  const record = sessions.get(code);
  if (!record) return null;
  record.state = {
    ...record.state,
    ...patch,
    updatedAt: new Date().toISOString(),
  };
  broadcast(record);
  return record.state;
}

export function pairRemoteToKiosk(code: string): KioskSessionState | null {
  const record = sessions.get(code);
  if (!record) return null;
  record.state = {
    ...record.state,
    pairedClients: record.state.pairedClients + 1,
    status: record.state.status === 'idle' ? 'ready' : record.state.status,
    updatedAt: new Date().toISOString(),
  };
  broadcast(record);
  return record.state;
}

export function pushTryOnResultToKiosk(
  code: string,
  result: TryOnResultRecord,
  pinToCompare = false,
): KioskSessionState | null {
  const record = sessions.get(code);
  if (!record) return null;
  const expiresAt = new Date(Date.now() + 15 * 60_000).toISOString();
  const nextCompare = pinToCompare
    ? [result, ...record.state.compareList.filter((item) => item.id !== result.id)].slice(0, 3)
    : record.state.compareList;

  record.state = {
    ...record.state,
    status: pinToCompare && nextCompare.length >= 2 ? 'compare' : 'result',
    activeResult: result,
    compareList: nextCompare,
    errorMessage: null,
    privacyExpiresAt: expiresAt,
    updatedAt: new Date().toISOString(),
  };
  broadcast(record);
  return record.state;
}

export function wipeKioskSession(code: string): KioskSessionState | null {
  const record = sessions.get(code);
  if (!record) return null;
  record.state = {
    ...record.state,
    status: record.state.pairedClients > 0 ? 'ready' : 'idle',
    customerLabel: 'Ready for Guest',
    customerImageUrl: null,
    selectedOutfitId: null,
    selectedOutfitTitle: null,
    garmentImageUrl: null,
    activeResult: null,
    compareList: [],
    errorMessage: null,
    privacyExpiresAt: null,
    updatedAt: new Date().toISOString(),
  };
  broadcast(record);
  return record.state;
}
