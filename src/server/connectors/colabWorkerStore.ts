import fs from 'node:fs';
import path from 'node:path';
import type { ColabWorkerStatus } from '../../types';

function getWorkerStatePath(): string {
  return path.resolve(process.cwd(), 'data', 'colab_worker.json');
}

const DEFAULT_WORKER_STATE: ColabWorkerStatus = {
  url: '',
  gpu_name: '',
  online: false,
  registered_at: null,
  last_heartbeat: null,
  heartbeat_count: 0,
  jobs_served: 0,
};

let workerState: ColabWorkerStatus = { ...DEFAULT_WORKER_STATE };
let initialized = false;
let keepAliveStarted = false;

export function loadColabWorkerState(forceDisk = false): ColabWorkerStatus {
  if (!initialized || forceDisk) {
    initialized = true;
    const filePath = getWorkerStatePath();
    if (fs.existsSync(filePath)) {
      try {
        const parsed = JSON.parse(fs.readFileSync(filePath, 'utf-8')) as Partial<ColabWorkerStatus>;
        workerState = {
          ...DEFAULT_WORKER_STATE,
          ...parsed,
          heartbeat_count: Number(parsed.heartbeat_count || 0),
          jobs_served: Number(parsed.jobs_served || 0),
          online: Boolean(parsed.online),
        };
      } catch {
        // Ignore corrupt cache file; keep in-memory state
      }
    }
  }
  return { ...workerState };
}

export function saveColabWorkerState(patch?: Partial<ColabWorkerStatus>): ColabWorkerStatus {
  if (patch) {
    workerState = { ...workerState, ...patch };
  }
  const filePath = getWorkerStatePath();
  try {
    fs.mkdirSync(path.dirname(filePath), { recursive: true });
    fs.writeFileSync(filePath, JSON.stringify(workerState, null, 2), 'utf-8');
  } catch {
    // Non-fatal in read-only environments
  }
  return { ...workerState };
}

export function registerColabWorker(params: { url: string; gpu_name?: string }): ColabWorkerStatus {
  loadColabWorkerState();
  const cleanUrl = String(params.url || '').trim().replace(/\/+$/, '');
  const now = new Date().toISOString();
  return saveColabWorkerState({
    url: cleanUrl,
    gpu_name: String(params.gpu_name || workerState.gpu_name || 'Google Colab GPU').trim(),
    online: Boolean(cleanUrl),
    registered_at: workerState.registered_at || now,
    last_heartbeat: now,
  });
}

export function recordColabJobServed(gpuName?: string): ColabWorkerStatus {
  loadColabWorkerState();
  return saveColabWorkerState({
    online: true,
    gpu_name: gpuName || workerState.gpu_name,
    last_heartbeat: new Date().toISOString(),
    jobs_served: Number(workerState.jobs_served || 0) + 1,
  });
}

export function markColabOffline(): ColabWorkerStatus {
  loadColabWorkerState();
  return saveColabWorkerState({ online: false });
}

export async function pingColabWorker(): Promise<boolean> {
  const current = loadColabWorkerState();
  const url = current.url.trim().replace(/\/+$/, '');
  if (!url) {
    saveColabWorkerState({ online: false });
    return false;
  }

  try {
    const res = await fetch(`${url}/warmup`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({
        source: 'shaadivastra-keepalive',
        ts: new Date().toISOString(),
      }),
      signal: AbortSignal.timeout(20_000),
    });
    if (res.ok) {
      const data = (await res.json().catch(() => ({}))) as { gpu_name?: string };
      saveColabWorkerState({
        online: true,
        gpu_name: data.gpu_name || current.gpu_name,
        last_heartbeat: new Date().toISOString(),
        heartbeat_count: Number(current.heartbeat_count || 0) + 1,
      });
      return true;
    }
  } catch {
    // Worker unreachable or timed out
  }

  saveColabWorkerState({ online: false });
  return false;
}

export function startColabKeepAliveTimer(intervalMs = 8 * 60 * 1000): void {
  if (keepAliveStarted) return;
  keepAliveStarted = true;
  const timer = setInterval(() => {
    const current = loadColabWorkerState();
    if (current.url) {
      void pingColabWorker();
    }
  }, intervalMs);
  timer.unref();
}
