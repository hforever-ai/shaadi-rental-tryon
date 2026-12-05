import React, { Suspense, lazy, useCallback, useEffect, useMemo, useState } from 'react';
import { Globe, Loader2, Palette, ShieldCheck, Tv } from 'lucide-react';
import { INITIAL_CATALOG, STUDIO_MODELS } from './data/catalog';
import type {
  AppLang,
  AppTab,
  AppTheme,
  AuthUser,
  BookingInquiry,
  OutfitItem,
  StoreConfig,
  StudioModel,
  TryOnResultRecord,
} from './types';
import { t } from './i18n/translations';
import {
  DEFAULT_STORE_CONFIG,
  fetchBookingsApi,
  restoreSessionAccount,
  seedConnectorsSnapshot,
} from './lib/apiClient';
import {
  getShowroomModeForModel,
  getShowroomModeForOutfit,
  getShowroomWorldData,
} from './server/pureLogic';
import { Navbar } from './components/Navbar';
import { HomeView } from './components/HomeView';
import { StudioView } from './components/StudioView';
import { CatalogView } from './components/CatalogView';
import { PartnerApiModal } from './components/PartnerApiModal';
import { MobileBottomNav } from './components/MobileBottomNav';
import { OfflineIndicator, PWAInstallButton } from './components/PWAInstallButton';

const KioskTvView = lazy(() =>
  import('./components/KioskTvView').then((m) => ({ default: m.KioskTvView })),
);
const RemoteControllerView = lazy(() =>
  import('./components/RemoteControllerView').then((m) => ({ default: m.RemoteControllerView })),
);
const LookbookView = lazy(() =>
  import('./components/LookbookView').then((m) => ({ default: m.LookbookView })),
);
const HowItWorksView = lazy(() =>
  import('./components/HowItWorksView').then((m) => ({ default: m.HowItWorksView })),
);
const AdminPortalView = lazy(() =>
  import('./components/AdminPortalView').then((m) => ({ default: m.AdminPortalView })),
);
const CounterModeView = lazy(() =>
  import('./components/CounterModeView').then((m) => ({ default: m.CounterModeView })),
);
const FamilyVoteView = lazy(() =>
  import('./components/FamilyVoteView').then((m) => ({ default: m.FamilyVoteView })),
);

const STORAGE_KEYS = {
  lang: 'shaadivastra_lang_v1',
  wishlist: 'shaadivastra_wishlist_v1',
  savedLooks: 'shaadivastra_saved_looks_v1',
};

function readStoredJson<T>(key: string, fallback: T): T {
  try {
    if (typeof window === 'undefined') return fallback;
    const raw = window.localStorage.getItem(key);
    if (!raw) return fallback;
    return JSON.parse(raw) as T;
  } catch {
    return fallback;
  }
}

function writeStoredJson<T>(key: string, value: T): void {
  try {
    if (typeof window !== 'undefined') {
      window.localStorage.setItem(key, JSON.stringify(value));
    }
  } catch {
    // Ignore quota or sandboxed storage restrictions
  }
}

function getPageTitle(tab: AppTab, storeName: string): string {
  const map: Record<AppTab, string> = {
    home: `${storeName} — Royal Indian Bridal, Saree & Showroom Virtual Fitting House`,
    studio: `Virtual Try-On Studio — ${storeName}`,
    catalog: `Curated Bridal & Daily Ethnic Collection — ${storeName}`,
    kiosk: `9:16 Showroom Kiosk TV Smart Mirror — ${storeName}`,
    remote: `Salesman Counter Remote — ${storeName}`,
    lookbook: `Saved Lookbook & Showroom Bookings — ${storeName}`,
    'how-it-works': `How It Works & Showroom Architecture — ${storeName}`,
    admin: `Account & Showroom Admin Portal — ${storeName}`,
    counter: `Dukaan Counter Mode — ${storeName}`,
    vote: `WhatsApp Family Vote — ${storeName}`,
  };
  return map[tab] || map.home;
}

function parseLocationRoute(): {
  tab: AppTab;
  theme: AppTheme;
  explicitTheme: boolean;
  pairCode: string;
  outfitId: string | null;
  pollId: string | null;
  guideSection: 'production' | 'playbook';
  tvFullscreen: boolean;
} {
  if (typeof window === 'undefined') {
    return {
      tab: 'home',
      theme: 'wedding',
      explicitTheme: false,
      pairCode: '',
      outfitId: null,
      pollId: null,
      guideSection: 'production',
      tvFullscreen: false,
    };
  }
  const rawPath = window.location.pathname.replace(/\/+$/, '');
  const path = rawPath.toLowerCase();
  const params = new URLSearchParams(window.location.search);
  const rawTab = params.get('tab');
  const outfitParam = params.get('outfit');
  const validTabs: AppTab[] = [
    'home',
    'studio',
    'catalog',
    'kiosk',
    'lookbook',
    'remote',
    'how-it-works',
    'admin',
    'counter',
    'vote',
  ];

  let tab: AppTab = 'home';
  let theme: AppTheme = 'wedding';
  let explicitTheme = false;
  let pollId: string | null = params.get('poll');

  const voteMatch = rawPath.match(/^\/vote\/([a-zA-Z0-9_-]+)$/i);

  if (voteMatch) {
    tab = 'vote';
    pollId = voteMatch[1];
  } else if (rawTab && validTabs.includes(rawTab as AppTab)) {
    tab = rawTab as AppTab;
  } else if (outfitParam && (!path || path === '/')) {
    tab = 'studio';
    const matched = INITIAL_CATALOG.find((o) => o.id === outfitParam);
    if (matched) {
      theme = getShowroomModeForOutfit(matched);
      explicitTheme = true;
    }
  } else if (path === '/studio' || path === '/wedding') {
    tab = 'studio';
    theme = 'wedding';
    explicitTheme = path === '/wedding';
  } else if (path === '/daily') {
    tab = 'studio';
    theme = 'general';
    explicitTheme = true;
  } else if (path === '/family') {
    tab = 'studio';
    theme = 'mirror';
    explicitTheme = true;
  } else if (path === '/catalog') {
    tab = 'catalog';
  } else if (path === '/kiosk') {
    tab = 'kiosk';
  } else if (path === '/remote') {
    tab = 'remote';
  } else if (path === '/lookbook') {
    tab = 'lookbook';
  } else if (path === '/how-it-works') {
    tab = 'how-it-works';
  } else if (path === '/setup') {
    tab = 'how-it-works';
  } else if (path === '/admin') {
    tab = 'admin';
  } else if (path === '/counter') {
    tab = 'counter';
  }

  const rawTheme = params.get('theme');
  if (rawTheme === 'wedding' || rawTheme === 'general' || rawTheme === 'mirror') {
    theme = rawTheme;
    explicitTheme = true;
  }

  const guideSection: 'production' | 'playbook' =
    params.get('section') === 'playbook' ? 'playbook' : 'production';
  const tvFullscreen = params.get('tv') === '1' || params.get('fullscreen') === '1';
  if (tvFullscreen && tab === 'home') {
    tab = 'kiosk';
  }

  return {
    tab,
    theme,
    explicitTheme,
    pairCode: params.get('pair') || '',
    outfitId: outfitParam,
    pollId,
    guideSection,
    tvFullscreen,
  };
}

function buildRoutePath(tab: AppTab, theme: AppTheme, activePollId: string | null): string {
  const pathMap: Record<AppTab, string> = {
    home: '/',
    studio: theme === 'general' ? '/daily' : theme === 'mirror' ? '/family' : '/studio',
    catalog: '/catalog',
    kiosk: '/kiosk',
    remote: '/remote',
    lookbook: '/lookbook',
    'how-it-works': '/how-it-works',
    admin: '/admin',
    counter: '/counter',
    vote: activePollId ? `/vote/${activePollId}` : '/lookbook',
  };
  return pathMap[tab] || '/';
}

export default function App() {
  const initial = useMemo(() => parseLocationRoute(), []);

  const [activeTab, setActiveTab] = useState<AppTab>(initial.tab);
  const [activePollId, setActivePollId] = useState<string | null>(initial.pollId);
  const [guideSection, setGuideSection] = useState<'production' | 'playbook'>(initial.guideSection);
  const [tvFullscreen, setTvFullscreen] = useState<boolean>(initial.tvFullscreen);
  const [theme, setTheme] = useState<AppTheme>(initial.theme);
  const [lang, setLang] = useState<AppLang>(() => {
    const saved = readStoredJson<string>(STORAGE_KEYS.lang, 'en');
    return saved === 'hi' ? 'hi' : 'en';
  });
  const [apiModalOpen, setApiModalOpen] = useState(false);

  const [user, setUser] = useState<AuthUser | null>(null);
  const [hasAnyUsers, setHasAnyUsers] = useState(true);

  const [storeConfig, setStoreConfig] = useState<StoreConfig>(DEFAULT_STORE_CONFIG);
  const [models, setModels] = useState<StudioModel[]>(STUDIO_MODELS);
  const [baseCatalog, setBaseCatalog] = useState<OutfitItem[]>(INITIAL_CATALOG);
  const [customCatalog, setCustomCatalog] = useState<OutfitItem[]>([]);
  const [sessionBookings, setSessionBookings] = useState<BookingInquiry[]>([]);
  const [dbBookings, setDbBookings] = useState<BookingInquiry[]>([]);
  const [geminiConfigured, setGeminiConfigured] = useState(false);

  const initialWorld = useMemo(
    () => getShowroomWorldData(initial.theme, STUDIO_MODELS, INITIAL_CATALOG),
    [initial.theme],
  );

  const [selectedModelId, setSelectedModelId] = useState<string>(initialWorld.defaultModelId);
  const [customGuestPhoto, setCustomGuestPhoto] = useState<string | null>(null);
  const [selectedOutfitId, setSelectedOutfitId] = useState<string>(
    initial.outfitId || initialWorld.defaultOutfitId,
  );
  const [customGarmentPhoto, setCustomGarmentPhoto] = useState<string | null>(null);

  const [savedLooks, setSavedLooks] = useState<TryOnResultRecord[]>(() =>
    readStoredJson<TryOnResultRecord[]>(STORAGE_KEYS.savedLooks, []),
  );
  const [wishlistIds, setWishlistIds] = useState<string[]>(() =>
    readStoredJson<string[]>(STORAGE_KEYS.wishlist, ['SV-110', 'SV-102']),
  );

  const applyModeDefaults = useCallback(
    (nextMode: AppTheme, currentModels: StudioModel[], currentCatalog: OutfitItem[]) => {
      const world = getShowroomWorldData(nextMode, currentModels, currentCatalog);
      setCustomGarmentPhoto(null);
      setSelectedModelId(world.defaultModelId);
      setSelectedOutfitId(world.defaultOutfitId);
    },
    [],
  );

  const navigateTab = useCallback(
    (
      nextTab: AppTab,
      options?: {
        pollId?: string;
        preferredTheme?: AppTheme;
        skipModeReset?: boolean;
        guideSection?: 'production' | 'playbook';
      },
    ) => {
      const resolvedTheme = options?.preferredTheme ?? theme;
      const resolvedPollId = options?.pollId ?? activePollId;
      if (options?.preferredTheme && options.preferredTheme !== theme) {
        setTheme(options.preferredTheme);
        if (!options.skipModeReset) {
          applyModeDefaults(options.preferredTheme, models, [...customCatalog, ...baseCatalog]);
        }
      }
      if (options?.pollId) setActivePollId(options.pollId);
      if (options?.guideSection) setGuideSection(options.guideSection);
      if (nextTab !== 'kiosk') setTvFullscreen(false);
      setActiveTab(nextTab);

      if (typeof window !== 'undefined' && !window.location.search.includes('pair=')) {
        const nextPath = buildRoutePath(nextTab, resolvedTheme, resolvedPollId);
        if (window.location.pathname !== nextPath) {
          window.history.pushState({ tab: nextTab, pollId: resolvedPollId }, '', nextPath);
        }
        window.scrollTo({ top: 0, behavior: 'smooth' });
      }
    },
    [theme, activePollId, applyModeDefaults, models, customCatalog, baseCatalog],
  );

  // Browser Back / Forward support via popstate
  useEffect(() => {
    const onPopState = () => {
      const parsed = parseLocationRoute();
      setActiveTab(parsed.tab);
      setTvFullscreen(parsed.tvFullscreen);
      if (parsed.pollId) setActivePollId(parsed.pollId);
      if (parsed.explicitTheme) setTheme(parsed.theme);
      if (parsed.outfitId) setSelectedOutfitId(parsed.outfitId);
    };
    window.addEventListener('popstate', onPopState);
    return () => window.removeEventListener('popstate', onPopState);
  }, []);

  // Persist shopper preferences across browser refreshes
  useEffect(() => {
    writeStoredJson(STORAGE_KEYS.lang, lang);
  }, [lang]);

  useEffect(() => {
    writeStoredJson(STORAGE_KEYS.wishlist, wishlistIds);
  }, [wishlistIds]);

  useEffect(() => {
    // Keep up to 12 most recent rendered looks persisted cleanly
    writeStoredJson(STORAGE_KEYS.savedLooks, savedLooks.slice(0, 12));
  }, [savedLooks]);

  const catalog = useMemo(() => {
    const seen = new Set<string>();
    const merged: OutfitItem[] = [];
    for (const item of [...customCatalog, ...baseCatalog]) {
      if (!seen.has(item.id)) {
        seen.add(item.id);
        merged.push(item);
      }
    }
    return merged;
  }, [customCatalog, baseCatalog]);

  const bookings = useMemo(() => {
    const map = new Map<string, BookingInquiry>();
    for (const b of dbBookings) map.set(b.id, b);
    for (const b of sessionBookings) {
      if (!map.has(b.id)) map.set(b.id, b);
    }
    return [...map.values()].sort((a, b) => b.createdAt.localeCompare(a.createdAt));
  }, [dbBookings, sessionBookings]);

  useEffect(() => {
    document.documentElement.setAttribute('data-theme', theme);
  }, [theme]);

  useEffect(() => {
    document.title = getPageTitle(activeTab, storeConfig.storeName);
    const nextPath = buildRoutePath(activeTab, theme, activePollId);
    let canonical = document.querySelector<HTMLLinkElement>('link[rel="canonical"]');
    if (!canonical) {
      canonical = document.createElement('link');
      canonical.rel = 'canonical';
      document.head.appendChild(canonical);
    }
    canonical.href = `${window.location.origin}${nextPath}`;
  }, [activeTab, activePollId, theme, storeConfig.storeName]);

  // Bootstrap public models, catalog, custom counter SKUs, branding & restore signed-in session
  useEffect(() => {
    let mounted = true;
    fetch('/api/v1/bootstrap')
      .then((res) => (res.ok ? res.json() : null))
      .then((data) => {
        if (!mounted || !data) return;
        if (Array.isArray(data.models) && data.models.length > 0) setModels(data.models);
        if (Array.isArray(data.catalog) && data.catalog.length > 0) setBaseCatalog(data.catalog);
        if (Array.isArray(data.customCatalog)) setCustomCatalog(data.customCatalog);
        if (data.storeConfig) {
          setStoreConfig(data.storeConfig);
          if (!initial.explicitTheme && !initial.outfitId && data.storeConfig.defaultTheme) {
            const nextTheme = data.storeConfig.defaultTheme as AppTheme;
            setTheme(nextTheme);
            const loadedModels = Array.isArray(data.models) && data.models.length > 0 ? data.models : STUDIO_MODELS;
            const loadedCatalog = Array.isArray(data.catalog) && data.catalog.length > 0 ? data.catalog : INITIAL_CATALOG;
            const world = getShowroomWorldData(nextTheme, loadedModels, loadedCatalog);
            setSelectedModelId(world.defaultModelId);
            setSelectedOutfitId(world.defaultOutfitId);
          }
        }
        if (typeof data.hasAnyUsers === 'boolean') setHasAnyUsers(data.hasAnyUsers);
        setGeminiConfigured(Boolean(data.geminiConfigured));
        if (Array.isArray(data.connectors)) {
          seedConnectorsSnapshot(data);
        }
      })
      .catch(() => {
        // Bundled fallback already loaded
      });

    restoreSessionAccount().then((restored) => {
      if (mounted && restored) {
        setUser(restored);
      }
    });

    return () => {
      mounted = false;
    };
  }, [initial.explicitTheme, initial.outfitId]);

  // Load authenticated user's bookings whenever session changes
  useEffect(() => {
    if (!user) {
      setDbBookings([]);
      return;
    }
    let mounted = true;
    fetchBookingsApi()
      .then((list) => {
        if (mounted) setDbBookings(list);
      })
      .catch(() => {
        // ignore transient errors
      });
    return () => {
      mounted = false;
    };
  }, [user]);

  const handleSelectShowroomMode = useCallback(
    (nextMode: AppTheme) => {
      setTheme(nextMode);
      applyModeDefaults(nextMode, models, catalog);
      if (typeof window !== 'undefined' && activeTab === 'studio' && !window.location.search.includes('pair=')) {
        const nextPath = buildRoutePath('studio', nextMode, activePollId);
        if (window.location.pathname !== nextPath) {
          window.history.pushState({ tab: 'studio', pollId: activePollId }, '', nextPath);
        }
      }
    },
    [applyModeDefaults, models, catalog, activeTab, activePollId],
  );

  const handleTryOutfit = (outfit: OutfitItem) => {
    const targetMode = getShowroomModeForOutfit(outfit);
    const world = getShowroomWorldData(targetMode, models, catalog, outfit.id);
    setCustomGarmentPhoto(null);
    setSelectedOutfitId(outfit.id);
    if (!customGuestPhoto) {
      const recInWorld = outfit.recommendedModelId && world.models.some((m) => m.id === outfit.recommendedModelId);
      setSelectedModelId(recInWorld ? outfit.recommendedModelId! : world.defaultModelId);
    }
    navigateTab('studio', { preferredTheme: targetMode, skipModeReset: true });
  };

  const handleSelectModelAndOpenStudio = (modelId: string) => {
    const targetMode = getShowroomModeForModel(modelId);
    const world = getShowroomWorldData(targetMode, models, catalog);
    setCustomGuestPhoto(null);
    setSelectedModelId(modelId);
    if (!world.outfits.some((o) => o.id === selectedOutfitId)) {
      setSelectedOutfitId(world.defaultOutfitId);
    }
    navigateTab('studio', { preferredTheme: targetMode, skipModeReset: true });
  };

  const handleToggleWishlist = (outfitId: string) => {
    setWishlistIds((prev) =>
      prev.includes(outfitId) ? prev.filter((id) => id !== outfitId) : [outfitId, ...prev],
    );
  };

  const handleBookingCreated = (bk: BookingInquiry) => {
    setSessionBookings((prev) => [bk, ...prev]);
    if (user) {
      setDbBookings((prev) => [bk, ...prev.filter((item) => item.id !== bk.id)]);
    }
  };

  const handleOpenPoll = (pollId: string) => {
    navigateTab('vote', { pollId });
  };

  const wishlistItems = useMemo(
    () => catalog.filter((item) => wishlistIds.includes(item.id)),
    [catalog, wishlistIds],
  );

  const themeOptions: { id: AppTheme; label: string }[] = [
    { id: 'wedding', label: t(lang, 'themeWedding') },
    { id: 'general', label: t(lang, 'themeGeneral') },
    { id: 'mirror', label: t(lang, 'themeMirror') },
  ];

  const accountButtonLabel = user
    ? user.role === 'admin'
      ? `Admin · @${user.loginId}`
      : `@${user.loginId}`
    : 'Sign In / Admin';

  const handleOpenTvFullscreenMirror = useCallback(() => {
    setActiveTab('kiosk');
    setTvFullscreen(true);
    if (typeof window !== 'undefined') {
      window.history.pushState({ tab: 'kiosk' }, '', '/kiosk?tv=1');
    }
  }, []);

  const handleToggleTvFullscreen = useCallback((next: boolean) => {
    setTvFullscreen(next);
    if (typeof window !== 'undefined') {
      window.history.replaceState({ tab: 'kiosk' }, '', next ? '/kiosk?tv=1' : '/kiosk');
    }
  }, []);

  const isChromelessTv = activeTab === 'kiosk' && tvFullscreen;

  return (
    <div className="min-h-screen flex flex-col">
      {!isChromelessTv && (
        <Navbar
          activeTab={activeTab}
          onTabChange={(next) => navigateTab(next)}
          lang={lang}
          onLangChange={setLang}
          savedCount={savedLooks.length + wishlistIds.length}
          storeName={storeConfig.storeName}
          accountLabel={accountButtonLabel}
          onOpenTvMirror={handleOpenTvFullscreenMirror}
        />
      )}

      {/* Workspace Appearance & Account Toolbar — Shown ONLY inside tool/workspace views so Homepage stays pure luxury */}
      {!isChromelessTv && activeTab !== 'home' && (
        <div
          className="border-b"
          style={{
            backgroundColor: 'var(--bg-elevated)',
            borderColor: 'var(--border)',
          }}
        >
          <div className="mx-auto flex max-w-[1440px] items-center justify-between gap-2 px-4 py-2 sm:px-6 lg:px-8">
            <div className="flex items-center gap-2 min-w-0 overflow-x-auto thin-scroll">
              <span className="hidden sm:inline-flex items-center gap-1.5 text-[11px] font-semibold uppercase tracking-[0.14em]" style={{ color: 'var(--text-muted)' }}>
                <Palette className="h-3.5 w-3.5" style={{ color: 'var(--gold)' }} />
                {t(lang, 'themeLabel')}
              </span>
              <div className="inline-flex border p-0.5 shrink-0" style={{ borderColor: 'var(--border)', backgroundColor: 'var(--bg-canvas)' }}>
                {themeOptions.map((opt) => {
                  const active = theme === opt.id;
                  return (
                    <button
                      key={opt.id}
                      type="button"
                      onClick={() => handleSelectShowroomMode(opt.id)}
                      aria-pressed={active}
                      className="whitespace-nowrap px-2.5 py-1 text-[11px] sm:px-3 sm:text-xs font-semibold transition-colors"
                      style={{
                        backgroundColor: active ? 'var(--accent)' : 'transparent',
                        color: active ? 'var(--accent-ink)' : 'var(--text-secondary)',
                      }}
                    >
                      {opt.label}
                    </button>
                  );
                })}
              </div>
            </div>

            <div className="flex items-center gap-2.5 shrink-0">
              <div className="hidden lg:block">
                <PWAInstallButton lang={lang} onOpenTvMirror={handleOpenTvFullscreenMirror} />
              </div>

              <button
                type="button"
                onClick={() => navigateTab('kiosk')}
                aria-current={activeTab === 'kiosk' ? 'page' : undefined}
                className="hidden sm:inline-flex items-center gap-1 text-[11px] font-semibold uppercase tracking-wider whitespace-nowrap transition-colors"
                style={{ color: activeTab === 'kiosk' ? 'var(--accent)' : 'var(--text-secondary)' }}
              >
                <Tv className="h-3.5 w-3.5" style={{ color: 'var(--gold)' }} />
                {t(lang, 'navKiosk')}
              </button>

              <button
                type="button"
                onClick={() => navigateTab('admin')}
                aria-current={activeTab === 'admin' ? 'page' : undefined}
                className="hidden sm:inline-flex items-center gap-1 text-[11px] font-semibold uppercase tracking-wider whitespace-nowrap transition-colors"
                style={{ color: activeTab === 'admin' ? 'var(--accent)' : 'var(--text-secondary)' }}
              >
                <ShieldCheck className="h-3.5 w-3.5" style={{ color: 'var(--gold)' }} />
                {accountButtonLabel}
              </button>

              <div className="flex items-center gap-1.5">
                <Globe className="hidden sm:block h-3.5 w-3.5" style={{ color: 'var(--text-muted)' }} aria-hidden="true" />
                <div className="inline-flex border p-0.5" style={{ borderColor: 'var(--border)', backgroundColor: 'var(--bg-canvas)' }}>
                  <button
                    type="button"
                    onClick={() => setLang('en')}
                    aria-pressed={lang === 'en'}
                    className="px-2 py-0.5 text-[11px] sm:text-xs font-semibold"
                    style={{
                      backgroundColor: lang === 'en' ? 'var(--accent)' : 'transparent',
                      color: lang === 'en' ? 'var(--accent-ink)' : 'var(--text-secondary)',
                    }}
                  >
                    EN
                  </button>
                  <button
                    type="button"
                    onClick={() => setLang('hi')}
                    aria-pressed={lang === 'hi'}
                    className="px-2 py-0.5 text-[11px] sm:text-xs font-semibold"
                    style={{
                      backgroundColor: lang === 'hi' ? 'var(--accent)' : 'transparent',
                      color: lang === 'hi' ? 'var(--accent-ink)' : 'var(--text-secondary)',
                    }}
                  >
                    हिंदी
                  </button>
                </div>
              </div>
            </div>
          </div>
        </div>
      )}

      <main
        className={
          isChromelessTv
            ? 'w-full flex-1'
            : `mx-auto w-full max-w-[1440px] flex-1 px-4 sm:px-6 lg:px-8 ${
                activeTab === 'home' ? 'pt-0 pb-8' : 'py-6 lg:py-8'
              }`
        }
      >
        {activeTab === 'home' && (
          <HomeView
            catalog={catalog}
            models={models}
            storeName={storeConfig.storeName}
            city={storeConfig.city}
            lang={lang}
            onNavigate={(next) => navigateTab(next)}
            onTryOutfit={handleTryOutfit}
            onSelectModelAndOpenStudio={handleSelectModelAndOpenStudio}
          />
        )}

        {activeTab === 'studio' && (
          <StudioView
            models={models}
            catalog={catalog}
            selectedModelId={selectedModelId}
            onSelectModelId={setSelectedModelId}
            customGuestPhoto={customGuestPhoto}
            onSetCustomGuestPhoto={setCustomGuestPhoto}
            selectedOutfitId={selectedOutfitId}
            onSelectOutfitId={setSelectedOutfitId}
            customGarmentPhoto={customGarmentPhoto}
            onSetCustomGarmentPhoto={setCustomGarmentPhoto}
            onAddCustomSku={(item) => setCustomCatalog((prev) => [item, ...prev.filter((x) => x.id !== item.id)])}
            savedLooks={savedLooks}
            onSaveLook={(look) => setSavedLooks((prev) => [look, ...prev.filter((x) => x.id !== look.id)])}
            theme={theme}
            lang={lang}
            geminiConfigured={geminiConfigured}
            storeConfig={storeConfig}
            onOpenPoll={handleOpenPoll}
          />
        )}

        {activeTab === 'catalog' && (
          <CatalogView
            catalog={catalog}
            theme={theme}
            wishlistIds={wishlistIds}
            onToggleWishlist={handleToggleWishlist}
            onTryOutfit={handleTryOutfit}
            onBookingCreated={handleBookingCreated}
            lang={lang}
          />
        )}

        <Suspense
          fallback={
            <div className="flex min-h-[320px] items-center justify-center gap-2 text-sm" style={{ color: 'var(--text-secondary)' }}>
              <Loader2 className="h-5 w-5 animate-spin" style={{ color: 'var(--accent)' }} />
              Loading showroom view...
            </div>
          }
        >
          {activeTab === 'kiosk' && (
            <KioskTvView
              models={models}
              catalog={catalog}
              theme={theme}
              lang={lang}
              storeName={storeConfig.storeName}
              tvFullscreen={tvFullscreen}
              onToggleTvFullscreen={handleToggleTvFullscreen}
              onSelectTheme={handleSelectShowroomMode}
            />
          )}

          {activeTab === 'remote' && (
            <RemoteControllerView
              initialPairCode={initial.pairCode}
              models={models}
              catalog={catalog}
              lang={lang}
            />
          )}

          {activeTab === 'counter' && (
            <CounterModeView
              models={models}
              catalog={catalog}
              theme={theme}
              storeConfig={storeConfig}
              lang={lang}
              onSaveLook={(look) => setSavedLooks((prev) => [look, ...prev.filter((x) => x.id !== look.id)])}
              onOpenPoll={handleOpenPoll}
            />
          )}

          {activeTab === 'vote' && activePollId && (
            <FamilyVoteView
              pollId={activePollId}
              storeConfig={storeConfig}
              onBackToStudio={() => navigateTab('studio')}
            />
          )}

          {activeTab === 'lookbook' && (
            <LookbookView
              savedLooks={savedLooks}
              onRemoveLook={(id) => setSavedLooks((prev) => prev.filter((l) => l.id !== id))}
              wishlistItems={wishlistItems}
              onTryOutfit={handleTryOutfit}
              onRemoveWishlist={handleToggleWishlist}
              bookings={bookings}
              storeConfig={storeConfig}
              onOpenPoll={handleOpenPoll}
              lang={lang}
            />
          )}

          {activeTab === 'how-it-works' && (
            <HowItWorksView
              onNavigate={(tab, preferredTheme) => navigateTab(tab, { preferredTheme })}
              onOpenApiModal={() => setApiModalOpen(true)}
              lang={lang}
              initialSection={guideSection}
            />
          )}

          {activeTab === 'admin' && (
            <AdminPortalView
              user={user}
              hasAnyUsers={hasAnyUsers}
              storeConfig={storeConfig}
              onAuthenticated={(nextUser) => {
                setUser(nextUser);
                setHasAnyUsers(true);
              }}
              onLoggedOut={() => {
                setUser(null);
                setDbBookings([]);
              }}
              onStoreConfigSaved={(next) => setStoreConfig(next)}
              customOutfits={customCatalog}
              onCustomOutfitAdded={(item) => {
                setCustomCatalog((prev) => [item, ...prev.filter((x) => x.id !== item.id)]);
              }}
              onCustomOutfitDeleted={(id) => {
                setCustomCatalog((prev) => prev.filter((x) => x.id !== id));
              }}
              sessionBookings={sessionBookings}
              onApplyDefaultTheme={(nextTheme) => handleSelectShowroomMode(nextTheme)}
              onOpenSetupGuide={() => navigateTab('how-it-works', { guideSection: 'production' })}
            />
          )}
        </Suspense>
      </main>

      {!isChromelessTv && (
        <footer
          className="border-t py-8 pb-24 md:pb-8 text-xs"
          style={{ borderColor: 'var(--border)', backgroundColor: 'var(--bg-surface)', color: 'var(--text-muted)' }}
        >
          <div className="mx-auto flex max-w-[1440px] flex-wrap items-center justify-between gap-4 px-4 sm:px-6 lg:px-8">
            <div className="space-y-1">
              <p className="font-display text-lg font-semibold" style={{ color: 'var(--text-primary)' }}>
                {storeConfig.storeName}
              </p>
              <p>{storeConfig.city} · Indian Bridal, Saree &amp; Showroom Virtual Fitting House</p>
            </div>

            <div className="flex flex-wrap items-center gap-4">
              <PWAInstallButton lang={lang} onOpenTvMirror={handleOpenTvFullscreenMirror} />

              <div className="inline-flex border p-0.5" style={{ borderColor: 'var(--border)', backgroundColor: 'var(--bg-canvas)' }}>
                <button
                  type="button"
                  onClick={() => setLang('en')}
                  aria-pressed={lang === 'en'}
                  className="px-2 py-0.5 text-[11px] font-semibold"
                  style={{
                    backgroundColor: lang === 'en' ? 'var(--accent)' : 'transparent',
                    color: lang === 'en' ? 'var(--accent-ink)' : 'var(--text-secondary)',
                  }}
                >
                  EN
                </button>
                <button
                  type="button"
                  onClick={() => setLang('hi')}
                  aria-pressed={lang === 'hi'}
                  className="px-2 py-0.5 text-[11px] font-semibold"
                  style={{
                    backgroundColor: lang === 'hi' ? 'var(--accent)' : 'transparent',
                    color: lang === 'hi' ? 'var(--accent-ink)' : 'var(--text-secondary)',
                  }}
                >
                  हिंदी
                </button>
              </div>

              <button
                type="button"
                onClick={() => navigateTab('kiosk')}
                className="font-medium underline-offset-4 hover:underline whitespace-nowrap"
                style={{ color: 'var(--text-primary)' }}
              >
                9:16 Kiosk TV
              </button>

              <button
                type="button"
                onClick={() => navigateTab('counter')}
                className="font-medium underline-offset-4 hover:underline whitespace-nowrap"
                style={{ color: 'var(--text-primary)' }}
              >
                Dukaan Counter Mode
              </button>

              <button
                type="button"
                onClick={() => navigateTab('how-it-works', { guideSection: 'production' })}
                className="font-medium underline-offset-4 hover:underline whitespace-nowrap"
                style={{ color: 'var(--text-primary)' }}
              >
                {lang === 'hi' ? 'PostgreSQL व सेटअप गाइड' : 'Setup & PostgreSQL Guide'}
              </button>

              <button
                type="button"
                onClick={() => setApiModalOpen(true)}
                className="font-medium underline-offset-4 hover:underline whitespace-nowrap"
                style={{ color: 'var(--text-primary)' }}
              >
                Partner API
              </button>

              <button
                type="button"
                onClick={() => navigateTab('admin')}
                className="font-medium underline-offset-4 hover:underline whitespace-nowrap"
                style={{ color: 'var(--text-primary)' }}
              >
                {accountButtonLabel}
              </button>
            </div>
          </div>
        </footer>
      )}

      {!isChromelessTv && (
        <MobileBottomNav
          activeTab={activeTab}
          onTabChange={(next) => navigateTab(next)}
          lang={lang}
          savedCount={savedLooks.length + wishlistIds.length}
        />
      )}

      <OfflineIndicator lang={lang} />

      <PartnerApiModal
        open={apiModalOpen}
        onClose={() => setApiModalOpen(false)}
        onOpenKiosk={() => navigateTab('kiosk')}
      />
    </div>
  );
}
