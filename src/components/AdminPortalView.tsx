import React, { useCallback, useEffect, useMemo, useState } from 'react';
import {
  BarChart3,
  Check,
  Database,
  Download,
  KeyRound,
  Lock,
  LogOut,
  Package,
  Plus,
  ShieldCheck,
  Store,
  Trash2,
  UserPlus,
  Users,
} from 'lucide-react';
import type {
  AppTheme,
  AuthUser,
  BookingInquiry,
  BookingStatus,
  OutfitItem,
  StoreConfig,
  UsageEventRecord,
  UserRole,
} from '../types';
import {
  type ConnectorsSnapshot,
  deleteCustomOutfitApi,
  fetchAdminUsersApi,
  fetchAnalyticsApi,
  fetchBookingsApi,
  fetchConnectorsApi,
  loginAccount,
  logoutAccount,
  registerAccount,
  saveStoreConfigApi,
  updateBookingStatusApi,
  updateUserRoleApi,
} from '../lib/apiClient';
import { buildBookingsCsv, computeUsageAnalytics } from '../server/pureLogic';
import { AddSkuModal } from './AddSkuModal';

interface AdminPortalViewProps {
  user: AuthUser | null;
  hasAnyUsers: boolean;
  storeConfig: StoreConfig;
  onAuthenticated: (user: AuthUser) => void;
  onLoggedOut: () => void;
  onStoreConfigSaved: (next: StoreConfig) => void;
  customOutfits: OutfitItem[];
  onCustomOutfitAdded: (item: OutfitItem) => void;
  onCustomOutfitDeleted: (outfitId: string) => void;
  sessionBookings: BookingInquiry[];
  onApplyDefaultTheme: (theme: AppTheme) => void;
  onOpenSetupGuide?: () => void;
}

type AdminSection = 'branding' | 'inventory' | 'bookings' | 'team' | 'analytics';
type AuthMode = 'login' | 'register';

export const AdminPortalView: React.FC<AdminPortalViewProps> = ({
  user,
  hasAnyUsers,
  storeConfig,
  onAuthenticated,
  onLoggedOut,
  onStoreConfigSaved,
  customOutfits,
  onCustomOutfitAdded,
  onCustomOutfitDeleted,
  sessionBookings,
  onApplyDefaultTheme,
  onOpenSetupGuide,
}) => {
  const [section, setSection] = useState<AdminSection>('branding');
  const [authMode, setAuthMode] = useState<AuthMode>(hasAnyUsers ? 'login' : 'register');
  const [loginId, setLoginId] = useState('');
  const [displayName, setDisplayName] = useState('');
  const [password, setPassword] = useState('');
  const [confirmPassword, setConfirmPassword] = useState('');
  const [authLoading, setAuthLoading] = useState(false);
  const [authError, setAuthError] = useState<string | null>(null);

  // Store Branding Form State
  const [storeName, setStoreName] = useState(storeConfig.storeName);
  const [city, setCity] = useState(storeConfig.city);
  const [whatsappNumber, setWhatsappNumber] = useState(storeConfig.whatsappNumber);
  const [defaultTheme, setDefaultTheme] = useState<AppTheme>(storeConfig.defaultTheme);
  const [watermarkText, setWatermarkText] = useState(storeConfig.watermarkText);
  const [monthlyQuota, setMonthlyQuota] = useState(String(storeConfig.monthlyQuota));
  const [savingStore, setSavingStore] = useState(false);
  const [storeNotice, setStoreNotice] = useState<string | null>(null);
  const [storeError, setStoreError] = useState<string | null>(null);

  // Inventory, Bookings, Team & Analytics state
  const [addSkuOpen, setAddSkuOpen] = useState(false);
  const [dbBookings, setDbBookings] = useState<BookingInquiry[]>([]);
  const [bookingFilter, setBookingFilter] = useState<'all' | 'buy' | 'rent' | 'stitch'>('all');
  const [usageEvents, setUsageEvents] = useState<UsageEventRecord[]>([]);
  const [accounts, setAccounts] = useState<AuthUser[]>([]);
  const [connectorsSnap, setConnectorsSnap] = useState<ConnectorsSnapshot | null>(null);
  const [statusUpdatingId, setStatusUpdatingId] = useState<string | null>(null);
  const [roleUpdatingId, setRoleUpdatingId] = useState<string | null>(null);

  const isAdmin = user?.role === 'admin';

  useEffect(() => {
    if (!hasAnyUsers) {
      setAuthMode('register');
    }
  }, [hasAnyUsers]);

  useEffect(() => {
    setStoreName(storeConfig.storeName);
    setCity(storeConfig.city);
    setWhatsappNumber(storeConfig.whatsappNumber);
    setDefaultTheme(storeConfig.defaultTheme);
    setWatermarkText(storeConfig.watermarkText);
    setMonthlyQuota(String(storeConfig.monthlyQuota));
  }, [storeConfig]);

  const loadProtectedData = useCallback(async () => {
    if (!user) return;
    try {
      const bookingsList = await fetchBookingsApi();
      setDbBookings(bookingsList);
    } catch (err) {
      console.warn('Could not load bookings:', err instanceof Error ? err.message : err);
    }
    if (user.role === 'admin') {
      try {
        const [eventsList, usersList, connSnap] = await Promise.all([
          fetchAnalyticsApi(),
          fetchAdminUsersApi(),
          fetchConnectorsApi().catch(() => null),
        ]);
        setUsageEvents(eventsList);
        setAccounts(usersList);
        if (connSnap) setConnectorsSnap(connSnap);
      } catch (err) {
        console.warn('Could not load admin telemetry:', err instanceof Error ? err.message : err);
      }
    }
  }, [user]);

  useEffect(() => {
    void loadProtectedData();
  }, [loadProtectedData]);

  const mergedBookings = useMemo(() => {
    const map = new Map<string, BookingInquiry>();
    for (const b of dbBookings) map.set(b.id, b);
    if (isAdmin) {
      for (const b of sessionBookings) {
        if (!map.has(b.id)) map.set(b.id, b);
      }
    }
    const all = [...map.values()].sort((a, b) => b.createdAt.localeCompare(a.createdAt));
    if (bookingFilter === 'all') return all;
    return all.filter((b) => b.mode === bookingFilter);
  }, [dbBookings, sessionBookings, bookingFilter, isAdmin]);

  const currentMonthKey = new Date().toISOString().slice(0, 7);
  const analytics = useMemo(
    () => computeUsageAnalytics(usageEvents, storeConfig.monthlyQuota, currentMonthKey),
    [usageEvents, storeConfig.monthlyQuota, currentMonthKey],
  );

  const handleAuthSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    setAuthError(null);

    const trimmedId = loginId.trim();
    if (!trimmedId) {
      setAuthError('Please enter your Login ID.');
      return;
    }
    if (!password) {
      setAuthError('Please enter your password.');
      return;
    }
    if (authMode === 'register') {
      if (password.length < 8) {
        setAuthError('Password must be at least 8 characters long.');
        return;
      }
      if (password !== confirmPassword) {
        setAuthError('Passwords do not match.');
        return;
      }
    }

    setAuthLoading(true);
    try {
      const result =
        authMode === 'register'
          ? await registerAccount({
              loginId: trimmedId,
              displayName: displayName.trim() || trimmedId,
              password,
            })
          : await loginAccount({
              loginId: trimmedId,
              password,
            });
      setPassword('');
      setConfirmPassword('');
      setStoreNotice(null);
      setStoreError(null);
      onAuthenticated(result.user);
    } catch (err) {
      setAuthError(err instanceof Error ? err.message : 'Authentication failed.');
    } finally {
      setAuthLoading(false);
    }
  };

  const handleSignOut = async () => {
    await logoutAccount();
    setDbBookings([]);
    setUsageEvents([]);
    setAccounts([]);
    setLoginId('');
    setDisplayName('');
    setPassword('');
    setConfirmPassword('');
    setAuthError(null);
    setAuthMode('login');
    setStoreNotice(null);
    setStoreError(null);
    onLoggedOut();
  };

  const handleSaveBranding = async (e: React.FormEvent) => {
    e.preventDefault();
    setSavingStore(true);
    setStoreNotice(null);
    setStoreError(null);

    const parsedQuota = Math.min(100000, Math.max(10, Math.round(Number(monthlyQuota) || 1000)));
    const nextConfig: StoreConfig = {
      storeName: storeName.trim() || 'ShaadiVastra',
      city: city.trim() || 'Flagship Showroom',
      whatsappNumber: whatsappNumber.replace(/[^0-9+\-\s]/g, '').trim(),
      defaultTheme,
      watermarkText: watermarkText.trim() || `${storeName.trim() || 'ShaadiVastra'} Atelier`,
      monthlyQuota: parsedQuota,
    };

    try {
      const saved = await saveStoreConfigApi(nextConfig);
      onStoreConfigSaved(saved);
      onApplyDefaultTheme(saved.defaultTheme);
      setStoreNotice('Showroom white-label branding and quota saved to the database.');
    } catch (err) {
      setStoreError(err instanceof Error ? err.message : 'Failed to save showroom configuration.');
    } finally {
      setSavingStore(false);
    }
  };

  const handleDeleteSku = async (outfitId: string) => {
    setStoreError(null);
    try {
      await deleteCustomOutfitApi(outfitId);
      onCustomOutfitDeleted(outfitId);
    } catch (err) {
      setStoreError(err instanceof Error ? err.message : 'Could not delete counter SKU.');
    }
  };

  const handleStatusChange = async (bookingId: string, status: BookingStatus) => {
    setStatusUpdatingId(bookingId);
    setStoreError(null);
    try {
      const updated = await updateBookingStatusApi(bookingId, status);
      setDbBookings((prev) => prev.map((b) => (b.id === bookingId ? updated : b)));
    } catch (err) {
      setStoreError(err instanceof Error ? err.message : 'Could not update booking status.');
    } finally {
      setStatusUpdatingId(null);
    }
  };

  const handleRoleChange = async (accountId: string, role: UserRole) => {
    setRoleUpdatingId(accountId);
    setStoreError(null);
    setStoreNotice(null);
    try {
      const updated = await updateUserRoleApi(accountId, role);
      setAccounts((prev) => prev.map((u) => (u.id === accountId ? updated : u)));
      setStoreNotice(`Updated @${updated.loginId} role to ${updated.role}.`);
    } catch (err) {
      setStoreError(err instanceof Error ? err.message : 'Could not update account role.');
    } finally {
      setRoleUpdatingId(null);
    }
  };

  const handleExportCsv = () => {
    const csv = buildBookingsCsv(mergedBookings);
    const blob = new Blob([csv], { type: 'text/csv;charset=utf-8;' });
    const url = URL.createObjectURL(blob);
    const link = document.createElement('a');
    link.href = url;
    link.download = `${storeConfig.storeName.toLowerCase().replace(/[^a-z0-9]+/g, '-')}-leads-${new Date().toISOString().slice(0, 10)}.csv`;
    link.click();
    window.setTimeout(() => URL.revokeObjectURL(url), 1000);
  };

  // Sign-In / Create Login ID Gate
  if (!user) {
    return (
      <div className="mx-auto max-w-xl space-y-6 py-6">
        <div
          className="border p-6 sm:p-8 space-y-6"
          style={{
            borderColor: 'var(--border)',
            backgroundColor: 'var(--bg-surface)',
            boxShadow: 'var(--shadow-card)',
          }}
        >
          <div className="flex items-center gap-3">
            <span
              className="flex h-10 w-10 items-center justify-center border"
              style={{ borderColor: 'var(--gold)', color: 'var(--accent)', backgroundColor: 'var(--accent-soft)' }}
            >
              <Lock className="h-5 w-5" />
            </span>
            <div>
              <p className="text-[11px] font-semibold uppercase tracking-[0.18em]" style={{ color: 'var(--gold)' }}>
                DATABASE ACCOUNT &amp; SHOWROOM PORTAL
              </p>
              <h1 className="font-display text-3xl font-semibold" style={{ color: 'var(--text-primary)' }}>
                {storeConfig.storeName} Account Access
              </h1>
            </div>
          </div>

          {!hasAnyUsers && (
            <div
              className="border px-4 py-3 text-xs leading-relaxed"
              style={{ borderColor: 'var(--gold)', backgroundColor: 'var(--gold-soft)', color: 'var(--text-primary)' }}
            >
              <strong style={{ color: 'var(--accent)' }}>First-Time Showroom Setup:</strong> Create the first Login ID below.
              It automatically receives <strong>Showroom Admin (Owner)</strong> privileges to manage branding, counter SKUs, bookings, and staff roles.
            </div>
          )}

          {/* Mode Toggle Tabs */}
          <div className="flex gap-6 border-b" style={{ borderColor: 'var(--border)' }} role="tablist" aria-label="Account Mode">
            <button
              type="button"
              role="tab"
              aria-selected={authMode === 'login'}
              onClick={() => {
                setAuthMode('login');
                setAuthError(null);
              }}
              className="relative inline-flex items-center gap-1.5 pb-3 text-xs font-semibold uppercase tracking-wider"
              style={{ color: authMode === 'login' ? 'var(--accent)' : 'var(--text-secondary)' }}
            >
              <KeyRound className="h-3.5 w-3.5" />
              Sign In
              {authMode === 'login' && (
                <span className="absolute inset-x-0 bottom-0 h-0.5" style={{ backgroundColor: 'var(--accent)' }} />
              )}
            </button>
            <button
              type="button"
              role="tab"
              aria-selected={authMode === 'register'}
              onClick={() => {
                setAuthMode('register');
                setAuthError(null);
              }}
              className="relative inline-flex items-center gap-1.5 pb-3 text-xs font-semibold uppercase tracking-wider"
              style={{ color: authMode === 'register' ? 'var(--accent)' : 'var(--text-secondary)' }}
            >
              <UserPlus className="h-3.5 w-3.5" />
              Create Login ID
              {authMode === 'register' && (
                <span className="absolute inset-x-0 bottom-0 h-0.5" style={{ backgroundColor: 'var(--accent)' }} />
              )}
            </button>
          </div>

          <form onSubmit={handleAuthSubmit} className="space-y-4">
            <div>
              <label htmlFor="auth-login-id" className="block text-xs font-semibold uppercase tracking-wider" style={{ color: 'var(--text-secondary)' }}>
                Login ID
              </label>
              <input
                id="auth-login-id"
                type="text"
                autoComplete="username"
                maxLength={32}
                value={loginId}
                onChange={(e) => setLoginId(e.target.value)}
                placeholder="e.g. raja_showroom or ananya.sharma"
                className="mt-1 w-full rounded-sm border px-3 py-2.5 text-sm font-mono-tabular"
                style={{ borderColor: 'var(--border)', backgroundColor: 'var(--bg-canvas)', color: 'var(--text-primary)' }}
              />
              <p className="mt-1 text-[11px]" style={{ color: 'var(--text-muted)' }}>
                3–32 characters using letters, numbers, dots, underscores, or hyphens.
              </p>
            </div>

            {authMode === 'register' && (
              <div>
                <label htmlFor="auth-display-name" className="block text-xs font-semibold uppercase tracking-wider" style={{ color: 'var(--text-secondary)' }}>
                  Full Name / Showroom Role Label
                </label>
                <input
                  id="auth-display-name"
                  type="text"
                  autoComplete="name"
                  maxLength={60}
                  value={displayName}
                  onChange={(e) => setDisplayName(e.target.value)}
                  placeholder="e.g. Raja Silks Owner or Meera Sharma"
                  className="mt-1 w-full rounded-sm border px-3 py-2.5 text-sm"
                  style={{ borderColor: 'var(--border)', backgroundColor: 'var(--bg-canvas)', color: 'var(--text-primary)' }}
                />
              </div>
            )}

            <div>
              <label htmlFor="auth-password" className="block text-xs font-semibold uppercase tracking-wider" style={{ color: 'var(--text-secondary)' }}>
                Password
              </label>
              <input
                id="auth-password"
                type="password"
                autoComplete={authMode === 'register' ? 'new-password' : 'current-password'}
                minLength={8}
                maxLength={128}
                value={password}
                onChange={(e) => setPassword(e.target.value)}
                placeholder={authMode === 'register' ? 'Minimum 8 characters' : 'Enter your password'}
                className="mt-1 w-full rounded-sm border px-3 py-2.5 text-sm"
                style={{ borderColor: 'var(--border)', backgroundColor: 'var(--bg-canvas)', color: 'var(--text-primary)' }}
              />
            </div>

            {authMode === 'register' && (
              <div>
                <label htmlFor="auth-confirm-password" className="block text-xs font-semibold uppercase tracking-wider" style={{ color: 'var(--text-secondary)' }}>
                  Confirm Password
                </label>
                <input
                  id="auth-confirm-password"
                  type="password"
                  autoComplete="new-password"
                  minLength={8}
                  maxLength={128}
                  value={confirmPassword}
                  onChange={(e) => setConfirmPassword(e.target.value)}
                  placeholder="Re-enter your password"
                  className="mt-1 w-full rounded-sm border px-3 py-2.5 text-sm"
                  style={{ borderColor: 'var(--border)', backgroundColor: 'var(--bg-canvas)', color: 'var(--text-primary)' }}
                />
              </div>
            )}

            {authError && (
              <p role="alert" className="border px-3 py-2 text-xs" style={{ borderColor: 'var(--accent)', backgroundColor: 'var(--accent-soft)', color: 'var(--accent)' }}>
                {authError}
              </p>
            )}

            <button
              type="submit"
              disabled={authLoading}
              className="inline-flex w-full items-center justify-center gap-2 rounded-sm px-5 py-3 text-xs font-semibold uppercase tracking-wider disabled:opacity-50"
              style={{ backgroundColor: 'var(--accent)', color: 'var(--accent-ink)' }}
            >
              <ShieldCheck className="h-4 w-4" />
              {authLoading
                ? authMode === 'register'
                  ? 'Creating Login ID...'
                  : 'Signing In...'
                : authMode === 'register'
                  ? 'Create Login ID & Continue'
                  : 'Sign In to Showroom'}
            </button>
          </form>

          <div className="flex flex-wrap items-center justify-between gap-3 border-t pt-4" style={{ borderColor: 'var(--border)' }}>
            <p className="max-w-sm text-[11px] leading-relaxed" style={{ color: 'var(--text-muted)' }}>
              Accounts are stored directly in PostgreSQL / SQLite with salted scrypt password hashing and signed sessions.
            </p>
            {onOpenSetupGuide && (
              <button
                type="button"
                onClick={onOpenSetupGuide}
                className="inline-flex items-center gap-1.5 whitespace-nowrap rounded-sm border px-3 py-1.5 text-[11px] font-semibold"
                style={{ borderColor: 'var(--gold)', color: 'var(--accent)', backgroundColor: 'var(--bg-canvas)' }}
              >
                <Database className="h-3.5 w-3.5" />
                PostgreSQL &amp; Setup Guide
              </button>
            )}
          </div>
        </div>
      </div>
    );
  }

  // Signed-in Member (non-admin) Account View
  if (!isAdmin) {
    return (
      <div className="mx-auto max-w-3xl space-y-6 py-4">
        <div
          className="flex flex-wrap items-center justify-between gap-4 border p-6"
          style={{ borderColor: 'var(--border)', backgroundColor: 'var(--bg-surface)' }}
        >
          <div>
            <p className="text-[11px] font-semibold uppercase tracking-[0.18em]" style={{ color: 'var(--gold)' }}>
              MEMBER ACCOUNT · @{user.loginId}
            </p>
            <h1 className="font-display text-3xl font-semibold" style={{ color: 'var(--text-primary)' }}>
              {user.displayName}
            </h1>
            <p className="mt-1 text-xs" style={{ color: 'var(--text-secondary)' }}>
              Signed in with your showroom Login ID. Reservations you place from the Catalog are linked directly to your account.
            </p>
          </div>
          <button
            type="button"
            onClick={() => void handleSignOut()}
            className="inline-flex items-center gap-1.5 rounded-sm border px-4 py-2 text-xs font-semibold uppercase tracking-wider"
            style={{ borderColor: 'var(--border-strong)', color: 'var(--text-primary)' }}
          >
            <LogOut className="h-3.5 w-3.5" />
            Sign Out
          </button>
        </div>

        <div
          className="border p-6 space-y-4"
          style={{ borderColor: 'var(--border)', backgroundColor: 'var(--bg-surface)' }}
        >
          <div className="flex items-center justify-between">
            <h2 className="font-display text-2xl font-semibold" style={{ color: 'var(--text-primary)' }}>
              Your Showroom Bookings ({mergedBookings.length})
            </h2>
          </div>

          {mergedBookings.length === 0 ? (
            <p className="text-sm" style={{ color: 'var(--text-secondary)' }}>
              No reservations saved under <strong>@{user.loginId}</strong> yet. Reserve or rent an ensemble from the Catalog to track it here.
            </p>
          ) : (
            <div className="divide-y" style={{ borderColor: 'var(--border)' }}>
              {mergedBookings.map((bk) => (
                <div key={bk.id} className="flex flex-wrap items-center justify-between gap-3 py-3 text-xs">
                  <div>
                    <p className="font-semibold" style={{ color: 'var(--text-primary)' }}>
                      {bk.outfitTitle} · Size {bk.size}
                    </p>
                    <p className="font-mono-tabular" style={{ color: 'var(--text-secondary)' }}>
                      {bk.id} · {bk.mode.toUpperCase()} · Event {bk.eventDate}
                    </p>
                  </div>
                  <div className="text-right font-mono-tabular">
                    <p className="font-semibold" style={{ color: 'var(--accent)' }}>
                      ₹{bk.totalAmount.toLocaleString('en-IN')}
                    </p>
                    <p className="uppercase text-[10px]" style={{ color: 'var(--gold)' }}>
                      {bk.status || 'pending'}
                    </p>
                  </div>
                </div>
              ))}
            </div>
          )}

          <p className="border-t pt-3 text-xs" style={{ borderColor: 'var(--border)', color: 'var(--text-muted)' }}>
            Need white-label branding or showroom counter staff access? Ask a Showroom Admin to promote <strong>@{user.loginId}</strong> in Team &amp; Accounts.
          </p>
        </div>
      </div>
    );
  }

  const tabs: { id: AdminSection; label: string; icon: React.ReactNode }[] = [
    { id: 'branding', label: 'White-Label Branding', icon: <Store className="h-4 w-4" /> },
    { id: 'inventory', label: `Counter SKUs (${customOutfits.length})`, icon: <Package className="h-4 w-4" /> },
    { id: 'bookings', label: `Leads & Bookings (${mergedBookings.length})`, icon: <Users className="h-4 w-4" /> },
    { id: 'team', label: `Team & Accounts (${accounts.length})`, icon: <ShieldCheck className="h-4 w-4" /> },
    { id: 'analytics', label: 'Usage & Quota', icon: <BarChart3 className="h-4 w-4" /> },
  ];

  return (
    <div className="space-y-6">
      {/* Header */}
      <div className="flex flex-wrap items-end justify-between gap-4 border-b pb-5" style={{ borderColor: 'var(--border)' }}>
        <div>
          <p className="text-[11px] font-semibold uppercase tracking-[0.2em]" style={{ color: 'var(--gold)' }}>
            SHOWROOM ADMIN CONSOLE · DATABASE BACKED
          </p>
          <h1 className="font-display text-4xl font-semibold" style={{ color: 'var(--text-primary)' }}>
            {storeConfig.storeName} Admin Portal
          </h1>
          <p className="mt-1 text-xs" style={{ color: 'var(--text-secondary)' }}>
            Signed in as <strong>{user.displayName}</strong> (<span className="font-mono-tabular">@{user.loginId}</span>) · {storeConfig.city}
          </p>
        </div>
        <div className="flex flex-wrap items-center gap-2.5">
          {onOpenSetupGuide && (
            <button
              type="button"
              onClick={onOpenSetupGuide}
              className="inline-flex items-center gap-1.5 whitespace-nowrap rounded-sm border px-3.5 py-2 text-xs font-semibold"
              style={{ borderColor: 'var(--gold)', color: 'var(--accent)', backgroundColor: 'var(--bg-surface)' }}
            >
              <Database className="h-3.5 w-3.5" />
              PostgreSQL &amp; Setup Guide
            </button>
          )}
          <button
            type="button"
            onClick={() => void handleSignOut()}
            className="inline-flex items-center gap-1.5 whitespace-nowrap rounded-sm border px-3.5 py-2 text-xs font-semibold uppercase tracking-wider"
            style={{ borderColor: 'var(--border-strong)', color: 'var(--text-primary)' }}
          >
            <LogOut className="h-3.5 w-3.5" />
            Sign Out
          </button>
        </div>
      </div>

      {/* Section Navigation */}
      <div className="flex flex-wrap gap-6 border-b" style={{ borderColor: 'var(--border)' }} role="tablist" aria-label="Showroom Admin Sections">
        {tabs.map((tab) => {
          const active = section === tab.id;
          return (
            <button
              key={tab.id}
              type="button"
              role="tab"
              aria-selected={active}
              onClick={() => setSection(tab.id)}
              className="relative inline-flex items-center gap-2 pb-3 text-xs font-semibold uppercase tracking-wider transition-colors"
              style={{ color: active ? 'var(--accent)' : 'var(--text-secondary)' }}
            >
              {tab.icon}
              {tab.label}
              {active && (
                <span className="absolute inset-x-0 bottom-0 h-0.5" style={{ backgroundColor: 'var(--accent)' }} />
              )}
            </button>
          );
        })}
      </div>

      {storeError && (
        <p role="alert" className="border px-4 py-2.5 text-xs" style={{ borderColor: 'var(--accent)', backgroundColor: 'var(--accent-soft)', color: 'var(--accent)' }}>
          {storeError}
        </p>
      )}
      {storeNotice && (
        <p className="flex items-center gap-2 border px-4 py-2.5 text-xs font-medium" style={{ borderColor: 'var(--gold)', backgroundColor: 'var(--gold-soft)', color: 'var(--text-primary)' }}>
          <Check className="h-4 w-4 shrink-0" style={{ color: 'var(--gold)' }} />
          {storeNotice}
        </p>
      )}

      {/* SECTION 1: WHITE-LABEL BRANDING */}
      {section === 'branding' && (
        <form
          onSubmit={handleSaveBranding}
          className="grid grid-cols-1 gap-6 border p-6 lg:grid-cols-12"
          style={{ borderColor: 'var(--border)', backgroundColor: 'var(--bg-surface)' }}
        >
          <div className="space-y-4 lg:col-span-7">
            <h2 className="font-display text-2xl font-semibold" style={{ color: 'var(--text-primary)' }}>
              Showroom Identity &amp; WhatsApp Desk
            </h2>

            <div className="grid grid-cols-1 gap-4 sm:grid-cols-2">
              <div>
                <label htmlFor="admin-store-name" className="block text-xs font-semibold uppercase tracking-wider" style={{ color: 'var(--text-secondary)' }}>
                  Showroom Brand Name
                </label>
                <input
                  id="admin-store-name"
                  type="text"
                  maxLength={80}
                  value={storeName}
                  onChange={(e) => setStoreName(e.target.value)}
                  className="mt-1 w-full rounded-sm border px-3 py-2 text-sm"
                  style={{ borderColor: 'var(--border)', backgroundColor: 'var(--bg-canvas)', color: 'var(--text-primary)' }}
                />
              </div>
              <div>
                <label htmlFor="admin-city" className="block text-xs font-semibold uppercase tracking-wider" style={{ color: 'var(--text-secondary)' }}>
                  City / Branch Label
                </label>
                <input
                  id="admin-city"
                  type="text"
                  maxLength={60}
                  value={city}
                  onChange={(e) => setCity(e.target.value)}
                  className="mt-1 w-full rounded-sm border px-3 py-2 text-sm"
                  style={{ borderColor: 'var(--border)', backgroundColor: 'var(--bg-canvas)', color: 'var(--text-primary)' }}
                />
              </div>
            </div>

            <div className="grid grid-cols-1 gap-4 sm:grid-cols-2">
              <div>
                <label htmlFor="admin-wa" className="block text-xs font-semibold uppercase tracking-wider" style={{ color: 'var(--text-secondary)' }}>
                  Showroom WhatsApp Business (with country code)
                </label>
                <input
                  id="admin-wa"
                  type="text"
                  maxLength={20}
                  value={whatsappNumber}
                  onChange={(e) => setWhatsappNumber(e.target.value)}
                  placeholder="919876543210"
                  className="mt-1 w-full rounded-sm border px-3 py-2 font-mono-tabular text-sm"
                  style={{ borderColor: 'var(--border)', backgroundColor: 'var(--bg-canvas)', color: 'var(--text-primary)' }}
                />
              </div>
              <div>
                <label htmlFor="admin-theme" className="block text-xs font-semibold uppercase tracking-wider" style={{ color: 'var(--text-secondary)' }}>
                  Default Showroom Section
                </label>
                <select
                  id="admin-theme"
                  value={defaultTheme}
                  onChange={(e) => setDefaultTheme(e.target.value as AppTheme)}
                  className="mt-1 w-full rounded-sm border px-3 py-2 text-sm"
                  style={{ borderColor: 'var(--border)', backgroundColor: 'var(--bg-canvas)', color: 'var(--text-primary)' }}
                >
                  <option value="wedding">Royal Shaadi (Bridal &amp; Groom Couture)</option>
                  <option value="general">Daily &amp; Formal (Kurtis, Cotton Sarees &amp; Suits)</option>
                  <option value="mirror">Family &amp; Kids (Elders 50+, Dada-Dadi &amp; Kids)</option>
                </select>
              </div>
            </div>

            <div className="grid grid-cols-1 gap-4 sm:grid-cols-2">
              <div>
                <label htmlFor="admin-watermark" className="block text-xs font-semibold uppercase tracking-wider" style={{ color: 'var(--text-secondary)' }}>
                  Shared Photo Watermark Ribbon
                </label>
                <input
                  id="admin-watermark"
                  type="text"
                  maxLength={80}
                  value={watermarkText}
                  onChange={(e) => setWatermarkText(e.target.value)}
                  className="mt-1 w-full rounded-sm border px-3 py-2 text-sm"
                  style={{ borderColor: 'var(--border)', backgroundColor: 'var(--bg-canvas)', color: 'var(--text-primary)' }}
                />
              </div>
              <div>
                <label htmlFor="admin-quota" className="block text-xs font-semibold uppercase tracking-wider" style={{ color: 'var(--text-secondary)' }}>
                  Monthly Try-On Quota Limit
                </label>
                <input
                  id="admin-quota"
                  type="number"
                  min={10}
                  max={100000}
                  value={monthlyQuota}
                  onChange={(e) => setMonthlyQuota(e.target.value)}
                  className="mt-1 w-full rounded-sm border px-3 py-2 font-mono-tabular text-sm"
                  style={{ borderColor: 'var(--border)', backgroundColor: 'var(--bg-canvas)', color: 'var(--text-primary)' }}
                />
              </div>
            </div>

            <button
              type="submit"
              disabled={savingStore}
              className="rounded-sm px-6 py-2.5 text-xs font-semibold uppercase tracking-wider disabled:opacity-50"
              style={{ backgroundColor: 'var(--accent)', color: 'var(--accent-ink)' }}
            >
              {savingStore ? 'Saving...' : 'Save Store Branding'}
            </button>
          </div>

          <div className="space-y-3 border-t pt-5 lg:col-span-5 lg:border-l lg:border-t-0 lg:pl-6 lg:pt-0" style={{ borderColor: 'var(--border)' }}>
            <p className="text-[11px] font-semibold uppercase tracking-[0.16em]" style={{ color: 'var(--gold)' }}>
              LIVE WATERMARK &amp; KIOSK PREVIEW
            </p>
            <div className="border p-4 space-y-2" style={{ borderColor: 'var(--border)', backgroundColor: 'var(--bg-elevated)' }}>
              <p className="font-display text-2xl font-semibold" style={{ color: 'var(--text-primary)' }}>
                {storeName || 'ShaadiVastra'}
              </p>
              <p className="text-xs" style={{ color: 'var(--text-secondary)' }}>
                {city || 'Flagship Showroom'} · WhatsApp: {whatsappNumber || 'Not configured'}
              </p>
              <div className="mt-3 flex items-center justify-between border-t-2 px-3 py-2 text-[11px]" style={{ borderColor: '#c59b47', backgroundColor: '#1f1614', color: '#f8f2e8' }}>
                <span className="font-display font-semibold">{watermarkText || 'ShaadiVastra Atelier'}</span>
                <span style={{ color: '#e5c687' }}>Kanjeevaram Bridal Saree</span>
              </div>
              <p className="text-[11px]" style={{ color: 'var(--text-muted)' }}>
                Changes publish immediately to the Top Bar, 9:16 Kiosk Mirror header, WhatsApp handoff links, and downloaded try-on portraits.
              </p>
            </div>
          </div>
        </form>
      )}

      {/* SECTION 2: COUNTER SKU INVENTORY */}
      {section === 'inventory' && (
        <div className="space-y-4">
          <div className="flex flex-wrap items-center justify-between gap-3">
            <div>
              <h2 className="font-display text-2xl font-semibold" style={{ color: 'var(--text-primary)' }}>
                Showroom Counter Saree &amp; Fabric Inventory
              </h2>
              <p className="text-xs" style={{ color: 'var(--text-secondary)' }}>
                Photos are compressed automatically below 180KB for instant kiosk loading and persistent database storage.
              </p>
            </div>
            <button
              type="button"
              onClick={() => setAddSkuOpen(true)}
              className="inline-flex items-center gap-1.5 rounded-sm px-4 py-2 text-xs font-semibold uppercase tracking-wider"
              style={{ backgroundColor: 'var(--accent)', color: 'var(--accent-ink)' }}
            >
              <Plus className="h-3.5 w-3.5" />
              Add Counter SKU
            </button>
          </div>

          {customOutfits.length === 0 ? (
            <div className="border p-10 text-center" style={{ borderColor: 'var(--border)', backgroundColor: 'var(--bg-surface)' }}>
              <p className="text-sm" style={{ color: 'var(--text-secondary)' }}>
                No custom showroom counter SKUs saved yet. Click &ldquo;Add Counter SKU&rdquo; to upload folded sarees or boutique fabrics directly into your live catalog.
              </p>
            </div>
          ) : (
            <div className="grid grid-cols-1 gap-5 sm:grid-cols-2 lg:grid-cols-4">
              {customOutfits.map((item) => (
                <div key={item.id} className="border flex flex-col" style={{ borderColor: 'var(--border)', backgroundColor: 'var(--bg-surface)' }}>
                  <div className="aspect-[3/4] overflow-hidden bg-[var(--bg-subtle)]">
                    <img src={item.imageUrl} alt={item.title} className="h-full w-full object-cover object-top" />
                  </div>
                  <div className="p-3 space-y-1.5 flex-1 flex flex-col justify-between">
                    <div>
                      <p className="font-mono-tabular text-[11px]" style={{ color: 'var(--gold)' }}>
                        {item.id} · {item.garmentType}
                      </p>
                      <p className="font-semibold text-sm line-clamp-1" style={{ color: 'var(--text-primary)' }}>
                        {item.title}
                      </p>
                      <p className="font-mono-tabular text-xs" style={{ color: 'var(--text-secondary)' }}>
                        Buy ₹{item.buyPrice.toLocaleString('en-IN')} · Rent ₹{item.rentPrice.toLocaleString('en-IN')}
                      </p>
                    </div>
                    <button
                      type="button"
                      onClick={() => void handleDeleteSku(item.id)}
                      className="mt-2 inline-flex items-center gap-1 text-xs font-medium"
                      style={{ color: 'var(--accent)' }}
                    >
                      <Trash2 className="h-3.5 w-3.5" />
                      Remove SKU
                    </button>
                  </div>
                </div>
              ))}
            </div>
          )}
        </div>
      )}

      {/* SECTION 3: LEADS & BOOKINGS */}
      {section === 'bookings' && (
        <div className="space-y-4">
          <div className="flex flex-wrap items-center justify-between gap-3">
            <div className="flex items-center gap-3">
              {(['all', 'buy', 'rent', 'stitch'] as const).map((m) => (
                <button
                  key={m}
                  type="button"
                  onClick={() => setBookingFilter(m)}
                  className="text-xs font-semibold uppercase tracking-wider"
                  style={{ color: bookingFilter === m ? 'var(--accent)' : 'var(--text-secondary)' }}
                >
                  {m === 'all' ? 'All Modes' : m}
                </button>
              ))}
            </div>

            <button
              type="button"
              onClick={handleExportCsv}
              disabled={mergedBookings.length === 0}
              className="inline-flex items-center gap-1.5 rounded-sm border px-4 py-2 text-xs font-semibold uppercase tracking-wider disabled:opacity-45"
              style={{ borderColor: 'var(--gold)', color: 'var(--text-primary)' }}
            >
              <Download className="h-3.5 w-3.5" />
              Export Leads CSV
            </button>
          </div>

          {mergedBookings.length === 0 ? (
            <div className="border p-10 text-center" style={{ borderColor: 'var(--border)', backgroundColor: 'var(--bg-surface)' }}>
              <p className="text-sm" style={{ color: 'var(--text-secondary)' }}>
                No showroom reservations recorded yet. Reservations submitted from Catalog appear here automatically.
              </p>
            </div>
          ) : (
            <div className="overflow-x-auto border" style={{ borderColor: 'var(--border)', backgroundColor: 'var(--bg-surface)' }}>
              <table className="w-full text-left text-xs">
                <thead className="border-b uppercase tracking-wider" style={{ borderColor: 'var(--border)', color: 'var(--text-muted)', backgroundColor: 'var(--bg-elevated)' }}>
                  <tr>
                    <th className="px-4 py-3">Booking</th>
                    <th className="px-4 py-3">Customer</th>
                    <th className="px-4 py-3">Outfit</th>
                    <th className="px-4 py-3">Event Date</th>
                    <th className="px-4 py-3">Total</th>
                    <th className="px-4 py-3">Status</th>
                  </tr>
                </thead>
                <tbody className="divide-y" style={{ borderColor: 'var(--border)' }}>
                  {mergedBookings.map((bk) => (
                    <tr key={bk.id}>
                      <td className="px-4 py-3 font-mono-tabular">
                        <p className="font-semibold" style={{ color: 'var(--text-primary)' }}>{bk.id}</p>
                        <p className="uppercase text-[10px]" style={{ color: 'var(--gold)' }}>{bk.mode}</p>
                      </td>
                      <td className="px-4 py-3">
                        <p className="font-semibold" style={{ color: 'var(--text-primary)' }}>{bk.customerName}</p>
                        <p className="font-mono-tabular" style={{ color: 'var(--text-secondary)' }}>{bk.phone}</p>
                      </td>
                      <td className="px-4 py-3">
                        <p className="font-medium" style={{ color: 'var(--text-primary)' }}>{bk.outfitTitle}</p>
                        <p style={{ color: 'var(--text-secondary)' }}>Size {bk.size}</p>
                      </td>
                      <td className="px-4 py-3 font-mono-tabular" style={{ color: 'var(--text-primary)' }}>
                        {bk.eventDate}
                      </td>
                      <td className="px-4 py-3 font-mono-tabular font-semibold" style={{ color: 'var(--accent)' }}>
                        ₹{bk.totalAmount.toLocaleString('en-IN')}
                      </td>
                      <td className="px-4 py-3">
                        <select
                          aria-label={`Status for booking ${bk.id}`}
                          value={bk.status || 'pending'}
                          disabled={statusUpdatingId === bk.id}
                          onChange={(e) => void handleStatusChange(bk.id, e.target.value as BookingStatus)}
                          className="rounded-sm border px-2 py-1 text-xs"
                          style={{ borderColor: 'var(--border)', backgroundColor: 'var(--bg-canvas)', color: 'var(--text-primary)' }}
                        >
                          <option value="pending">Pending</option>
                          <option value="confirmed">Confirmed</option>
                          <option value="completed">Completed</option>
                          <option value="cancelled">Cancelled</option>
                        </select>
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          )}
        </div>
      )}

      {/* SECTION 4: TEAM & ACCOUNTS */}
      {section === 'team' && (
        <div className="space-y-4">
          <div>
            <h2 className="font-display text-2xl font-semibold" style={{ color: 'var(--text-primary)' }}>
              Registered Login IDs &amp; Showroom Roles
            </h2>
            <p className="text-xs" style={{ color: 'var(--text-secondary)' }}>
              Promote staff Login IDs to Showroom Admin or keep shopper accounts as Member. At least one Admin account is always protected.
            </p>
          </div>

          <div className="overflow-x-auto border" style={{ borderColor: 'var(--border)', backgroundColor: 'var(--bg-surface)' }}>
            <table className="w-full text-left text-xs">
              <thead className="border-b uppercase tracking-wider" style={{ borderColor: 'var(--border)', color: 'var(--text-muted)', backgroundColor: 'var(--bg-elevated)' }}>
                <tr>
                  <th className="px-4 py-3">Login ID</th>
                  <th className="px-4 py-3">Name</th>
                  <th className="px-4 py-3">Created</th>
                  <th className="px-4 py-3">Role</th>
                </tr>
              </thead>
              <tbody className="divide-y" style={{ borderColor: 'var(--border)' }}>
                {accounts.map((acc) => (
                  <tr key={acc.id}>
                    <td className="px-4 py-3 font-mono-tabular font-semibold" style={{ color: 'var(--text-primary)' }}>
                      @{acc.loginId}
                      {acc.id === user.id && (
                        <span className="ml-2 text-[10px] uppercase" style={{ color: 'var(--gold)' }}>
                          (You)
                        </span>
                      )}
                    </td>
                    <td className="px-4 py-3" style={{ color: 'var(--text-primary)' }}>
                      {acc.displayName}
                    </td>
                    <td className="px-4 py-3 font-mono-tabular" style={{ color: 'var(--text-secondary)' }}>
                      {acc.createdAt.slice(0, 10)}
                    </td>
                    <td className="px-4 py-3">
                      <select
                        aria-label={`Role for ${acc.loginId}`}
                        value={acc.role}
                        disabled={roleUpdatingId === acc.id}
                        onChange={(e) => void handleRoleChange(acc.id, e.target.value as UserRole)}
                        className="rounded-sm border px-2.5 py-1 text-xs"
                        style={{ borderColor: 'var(--border)', backgroundColor: 'var(--bg-canvas)', color: 'var(--text-primary)' }}
                      >
                        <option value="admin">Showroom Admin</option>
                        <option value="member">Member</option>
                      </select>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </div>
      )}

      {/* SECTION 5: ANALYTICS & QUOTA */}
      {section === 'analytics' && (
        <div className="space-y-6">
          <div className="grid grid-cols-1 gap-4 md:grid-cols-3">
            <div className="border p-5 space-y-2" style={{ borderColor: 'var(--border)', backgroundColor: 'var(--bg-surface)' }}>
              <p className="text-[11px] font-semibold uppercase tracking-[0.16em]" style={{ color: 'var(--gold)' }}>
                MONTHLY TRY-ON QUOTA ({currentMonthKey})
              </p>
              <p className="font-mono-tabular text-3xl font-semibold" style={{ color: 'var(--text-primary)' }}>
                {analytics.monthCount} <span className="text-base font-normal" style={{ color: 'var(--text-secondary)' }}>/ {analytics.monthlyQuota}</span>
              </p>
              <div className="h-2 w-full overflow-hidden" style={{ backgroundColor: 'var(--bg-subtle)' }}>
                <div
                  className="h-full transition-all"
                  style={{ width: `${analytics.percentUsed}%`, backgroundColor: 'var(--accent)' }}
                />
              </div>
              <p className="text-xs" style={{ color: 'var(--text-secondary)' }}>
                {analytics.remaining.toLocaleString('en-IN')} try-ons remaining this month
              </p>
            </div>

            <div className="border p-5 space-y-2" style={{ borderColor: 'var(--border)', backgroundColor: 'var(--bg-surface)' }}>
              <p className="text-[11px] font-semibold uppercase tracking-[0.16em]" style={{ color: 'var(--gold)' }}>
                CHANNEL BREAKDOWN
              </p>
              <div className="space-y-1.5 text-sm font-mono-tabular">
                <div className="flex justify-between">
                  <span style={{ color: 'var(--text-secondary)' }}>Web Studio</span>
                  <strong style={{ color: 'var(--text-primary)' }}>{analytics.bySource.studio}</strong>
                </div>
                <div className="flex justify-between">
                  <span style={{ color: 'var(--text-secondary)' }}>9:16 Kiosk TV</span>
                  <strong style={{ color: 'var(--text-primary)' }}>{analytics.bySource.kiosk}</strong>
                </div>
                <div className="flex justify-between">
                  <span style={{ color: 'var(--text-secondary)' }}>Salesman Remote</span>
                  <strong style={{ color: 'var(--text-primary)' }}>{analytics.bySource.remote}</strong>
                </div>
              </div>
            </div>

            <div className="border p-5 space-y-2" style={{ borderColor: 'var(--border)', backgroundColor: 'var(--bg-surface)' }}>
              <p className="text-[11px] font-semibold uppercase tracking-[0.16em]" style={{ color: 'var(--gold)' }}>
                DPDP PRIVACY COMPLIANCE
              </p>
              <p className="text-sm font-semibold" style={{ color: 'var(--text-primary)' }}>
                Zero Customer Photos Persisted
              </p>
              <p className="text-xs leading-relaxed" style={{ color: 'var(--text-secondary)' }}>
                Only garment SKU IDs, drape style counts, and timestamps are logged for showroom metering. Guest portraits stay ephemeral in browser memory.
              </p>
            </div>
          </div>

          <div className="grid grid-cols-1 gap-6 md:grid-cols-2">
            <div className="border p-5 space-y-3" style={{ borderColor: 'var(--border)', backgroundColor: 'var(--bg-surface)' }}>
              <h3 className="font-display text-xl font-semibold" style={{ color: 'var(--text-primary)' }}>
                Top Tried-On Outfits
              </h3>
              {analytics.topGarments.length === 0 ? (
                <p className="text-xs" style={{ color: 'var(--text-secondary)' }}>
                  Try-on popularity will populate as showroom sessions run.
                </p>
              ) : (
                <ul className="divide-y text-xs" style={{ borderColor: 'var(--border)' }}>
                  {analytics.topGarments.map((item) => (
                    <li key={item.title} className="flex items-center justify-between py-2">
                      <span style={{ color: 'var(--text-primary)' }}>{item.title}</span>
                      <span className="font-mono-tabular font-semibold" style={{ color: 'var(--accent)' }}>{item.count}</span>
                    </li>
                  ))}
                </ul>
              )}
            </div>

            <div className="border p-5 space-y-3" style={{ borderColor: 'var(--border)', backgroundColor: 'var(--bg-surface)' }}>
              <h3 className="font-display text-xl font-semibold" style={{ color: 'var(--text-primary)' }}>
                Popular Regional Saree Drapes
              </h3>
              {analytics.topDrapes.length === 0 ? (
                <p className="text-xs" style={{ color: 'var(--text-secondary)' }}>
                  Drape preferences (Nivi, Gujarati Seedha, Bengali Atpoure, Nauvari) appear here once try-ons run.
                </p>
              ) : (
                <ul className="divide-y text-xs" style={{ borderColor: 'var(--border)' }}>
                  {analytics.topDrapes.map((item) => (
                    <li key={item.drape} className="flex items-center justify-between py-2">
                      <span className="capitalize" style={{ color: 'var(--text-primary)' }}>
                        {item.drape.replace(/-/g, ' ')}
                      </span>
                      <span className="font-mono-tabular font-semibold" style={{ color: 'var(--accent)' }}>{item.count}</span>
                    </li>
                  ))}
                </ul>
              )}
            </div>
          </div>

          {connectorsSnap && (
            <div className="border p-5 space-y-3" style={{ borderColor: 'var(--border)', backgroundColor: 'var(--bg-surface)' }}>
              <div className="flex flex-wrap items-center justify-between gap-2">
                <h3 className="font-display text-xl font-semibold" style={{ color: 'var(--text-primary)' }}>
                  AI Connectors &amp; Colab GPU Worker
                </h3>
                <span className="font-mono-tabular text-[11px] font-semibold uppercase" style={{ color: 'var(--gold)' }}>
                  ALLOW_NANO_BANANA_FALLBACK: {connectorsSnap.allowNanoBananaFallback ? 'ON' : 'OFF (Protected)'}
                </span>
              </div>
              {connectorsSnap.colabWorker.url && (
                <p className="text-xs font-mono-tabular" style={{ color: 'var(--text-secondary)' }}>
                  Colab Worker: {connectorsSnap.colabWorker.gpu_name || 'GPU'} ·{' '}
                  {connectorsSnap.colabWorker.online ? 'ONLINE' : 'OFFLINE'} · Heartbeats:{' '}
                  {connectorsSnap.colabWorker.heartbeat_count} · Jobs: {connectorsSnap.colabWorker.jobs_served}
                </p>
              )}
              <div className="grid grid-cols-1 gap-2 sm:grid-cols-2 lg:grid-cols-4">
                {connectorsSnap.connectors.map((c) => (
                  <div
                    key={c.id}
                    className="border px-3 py-2 text-xs"
                    style={{ borderColor: 'var(--border)', backgroundColor: 'var(--bg-canvas)' }}
                  >
                    <p className="font-semibold" style={{ color: 'var(--text-primary)' }}>
                      {c.label}
                    </p>
                    <p className="mt-1 flex items-center justify-between text-[11px]" style={{ color: 'var(--text-secondary)' }}>
                      <span>{c.costHint}</span>
                      <span style={{ color: c.online ? 'var(--accent)' : 'var(--text-muted)' }}>
                        {c.online ? '● LIVE' : c.configured ? 'Configured' : 'Unconfigured'}
                      </span>
                    </p>
                  </div>
                ))}
              </div>
            </div>
          )}
        </div>
      )}

      <AddSkuModal
        open={addSkuOpen}
        onClose={() => setAddSkuOpen(false)}
        onCreated={(item) => onCustomOutfitAdded(item)}
      />
    </div>
  );
};
