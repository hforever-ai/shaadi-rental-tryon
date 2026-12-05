import type {
  AuthUser,
  BookingInquiry,
  BookingStatus,
  ColabWorkerStatus,
  FamilyPoll,
  FamilyPollOption,
  FamilyPollVote,
  OutfitItem,
  StoreConfig,
  TryOnConnectorId,
  TryOnConnectorStatus,
  UsageEventRecord,
  UserRole,
} from '../types';

export const DEFAULT_STORE_CONFIG: StoreConfig = {
  storeName: 'ShaadiVastra',
  city: 'Jaipur & Mumbai Flagship',
  whatsappNumber: '919876543210',
  defaultTheme: 'wedding',
  watermarkText: 'ShaadiVastra Bridal & Saree Atelier',
  monthlyQuota: 1000,
};

const SESSION_STORAGE_KEY = 'shaadivastra_auth_token';

function readStoredToken(): string | null {
  try {
    return typeof window !== 'undefined' ? window.sessionStorage.getItem(SESSION_STORAGE_KEY) : null;
  } catch {
    return null;
  }
}

let inMemoryAuthToken: string | null = readStoredToken();

export function setAuthToken(token: string | null): void {
  inMemoryAuthToken = token;
  try {
    if (typeof window !== 'undefined') {
      if (token) window.sessionStorage.setItem(SESSION_STORAGE_KEY, token);
      else window.sessionStorage.removeItem(SESSION_STORAGE_KEY);
    }
  } catch {
    // Ignore storage restriction in private/iframe contexts
  }
}

export function getAuthToken(): string | null {
  return inMemoryAuthToken;
}

function authHeaders(extra: Record<string, string> = {}): Record<string, string> {
  const headers: Record<string, string> = { ...extra };
  if (inMemoryAuthToken) {
    headers.Authorization = `Bearer ${inMemoryAuthToken}`;
  }
  return headers;
}

async function apiJson<T>(url: string, init: RequestInit = {}): Promise<T> {
  const res = await fetch(url, {
    ...init,
    headers: authHeaders({
      ...(init.body ? { 'Content-Type': 'application/json' } : {}),
      ...((init.headers as Record<string, string>) || {}),
    }),
  });
  const data = await res.json().catch(() => ({}));
  if (!res.ok) {
    if (res.status === 401 && url === '/api/v1/auth/me') {
      setAuthToken(null);
    }
    throw new Error(typeof data.error === 'string' ? data.error : `Request failed (${res.status})`);
  }
  return data as T;
}

export async function fetchAuthStatus(): Promise<{ hasAnyUsers: boolean }> {
  return apiJson<{ hasAnyUsers: boolean }>('/api/v1/auth/status');
}

export async function restoreSessionAccount(): Promise<AuthUser | null> {
  if (!inMemoryAuthToken) return null;
  try {
    const res = await apiJson<{ user: AuthUser }>('/api/v1/auth/me');
    return res.user;
  } catch {
    setAuthToken(null);
    return null;
  }
}

export async function registerAccount(params: {
  loginId: string;
  displayName: string;
  password: string;
}): Promise<{ user: AuthUser; token: string }> {
  const res = await apiJson<{ user: AuthUser; token: string }>('/api/v1/auth/register', {
    method: 'POST',
    body: JSON.stringify(params),
  });
  setAuthToken(res.token);
  return res;
}

export async function loginAccount(params: {
  loginId: string;
  password: string;
}): Promise<{ user: AuthUser; token: string }> {
  const res = await apiJson<{ user: AuthUser; token: string }>('/api/v1/auth/login', {
    method: 'POST',
    body: JSON.stringify(params),
  });
  setAuthToken(res.token);
  return res;
}

export async function logoutAccount(): Promise<void> {
  try {
    if (inMemoryAuthToken) {
      await apiJson<{ ok: boolean }>('/api/v1/auth/logout', { method: 'POST' });
    }
  } finally {
    setAuthToken(null);
  }
}

export async function saveStoreConfigApi(config: StoreConfig): Promise<StoreConfig> {
  const res = await apiJson<{ storeConfig: StoreConfig }>('/api/v1/store', {
    method: 'PUT',
    body: JSON.stringify(config),
  });
  return res.storeConfig;
}

export async function deleteCustomOutfitApi(outfitId: string): Promise<void> {
  await apiJson<{ ok: boolean }>(`/api/v1/catalog/custom/${encodeURIComponent(outfitId)}`, {
    method: 'DELETE',
  });
}

export async function fetchBookingsApi(): Promise<BookingInquiry[]> {
  const res = await apiJson<{ bookings: BookingInquiry[] }>('/api/v1/bookings');
  return res.bookings;
}

export async function updateBookingStatusApi(
  bookingId: string,
  status: BookingStatus,
): Promise<BookingInquiry> {
  const res = await apiJson<{ booking: BookingInquiry }>(
    `/api/v1/bookings/${encodeURIComponent(bookingId)}/status`,
    {
      method: 'PATCH',
      body: JSON.stringify({ status }),
    },
  );
  return res.booking;
}

export async function fetchAnalyticsApi(): Promise<UsageEventRecord[]> {
  const res = await apiJson<{ events: UsageEventRecord[] }>('/api/v1/analytics');
  return res.events;
}

export async function fetchAdminUsersApi(): Promise<AuthUser[]> {
  const res = await apiJson<{ users: AuthUser[] }>('/api/v1/admin/users');
  return res.users;
}

export async function updateUserRoleApi(userId: string, role: UserRole): Promise<AuthUser> {
  const res = await apiJson<{ user: AuthUser }>(
    `/api/v1/admin/users/${encodeURIComponent(userId)}/role`,
    {
      method: 'PATCH',
      body: JSON.stringify({ role }),
    },
  );
  return res.user;
}

export async function createCustomSkuApi(payload: {
  title: string;
  designer: string;
  garmentType: string;
  gender: 'Women' | 'Men';
  garmentPhotoType: string;
  buyPrice: number;
  fabric: string;
  imageDataUrl: string;
}): Promise<OutfitItem> {
  const res = await apiJson<{ item: OutfitItem }>('/api/v1/catalog/custom', {
    method: 'POST',
    body: JSON.stringify(payload),
  });
  return res.item;
}

export async function createBookingApi(payload: {
  outfitId: string;
  customerName: string;
  phone: string;
  mode: 'buy' | 'rent' | 'stitch';
  eventDate: string;
  size: string;
}): Promise<{ booking: BookingInquiry }> {
  return apiJson<{ booking: BookingInquiry }>('/api/v1/bookings', {
    method: 'POST',
    body: JSON.stringify(payload),
  });
}

export async function createFamilyPollApi(payload: {
  title: string;
  occasion: string;
  createdByLabel: string;
  options: FamilyPollOption[];
}): Promise<FamilyPoll> {
  const res = await apiJson<{ poll: FamilyPoll }>('/api/v1/family-polls', {
    method: 'POST',
    body: JSON.stringify(payload),
  });
  return res.poll;
}

export async function fetchFamilyPollApi(pollId: string): Promise<FamilyPoll> {
  const res = await apiJson<{ poll: FamilyPoll }>(
    `/api/v1/family-polls/${encodeURIComponent(pollId)}`,
  );
  return res.poll;
}

export async function castFamilyPollVoteApi(
  pollId: string,
  payload: {
    optionId: string;
    voterName: string;
    relation: string;
    comment: string;
  },
): Promise<{ poll: FamilyPoll; vote: FamilyPollVote }> {
  return apiJson<{ poll: FamilyPoll; vote: FamilyPollVote }>(
    `/api/v1/family-polls/${encodeURIComponent(pollId)}/vote`,
    {
      method: 'POST',
      body: JSON.stringify(payload),
    },
  );
}

export interface ConnectorsSnapshot {
  connectors: TryOnConnectorStatus[];
  defaultConnector: TryOnConnectorId;
  allowNanoBananaFallback: boolean;
  colabWorker: ColabWorkerStatus;
}

let cachedConnectors: { data: ConnectorsSnapshot; expiresAt: number } | null = null;
let inflightConnectors: Promise<ConnectorsSnapshot> | null = null;

export function seedConnectorsSnapshot(data: Partial<ConnectorsSnapshot>): void {
  if (!Array.isArray(data.connectors) || !data.colabWorker) return;
  cachedConnectors = {
    data: {
      connectors: data.connectors,
      defaultConnector: data.defaultConnector ?? 'auto',
      allowNanoBananaFallback: Boolean(data.allowNanoBananaFallback),
      colabWorker: data.colabWorker,
    },
    expiresAt: Date.now() + 15_000,
  };
}

export async function fetchConnectorsApi(): Promise<ConnectorsSnapshot> {
  if (cachedConnectors && cachedConnectors.expiresAt > Date.now()) {
    return cachedConnectors.data;
  }
  if (!inflightConnectors) {
    inflightConnectors = apiJson<ConnectorsSnapshot>('/api/v1/connectors')
      .then((res) => {
        cachedConnectors = { data: res, expiresAt: Date.now() + 15_000 };
        return res;
      })
      .finally(() => {
        inflightConnectors = null;
      });
  }
  return inflightConnectors;
}

