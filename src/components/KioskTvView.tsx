import React, { useEffect, useMemo, useState } from 'react';
import {
  Check,
  Copy,
  Loader2,
  Maximize2,
  Minimize2,
  MonitorSmartphone,
  ShieldCheck,
  Smartphone,
  Trash2,
  Tv,
} from 'lucide-react';
import type { AppLang, AppTheme, KioskSessionState, OutfitItem, StudioModel } from '../types';
import { t } from '../i18n/translations';
import { getShowroomWorldData } from '../server/pureLogic';
import { RemoteControllerView } from './RemoteControllerView';

interface KioskTvViewProps {
  models: StudioModel[];
  catalog: OutfitItem[];
  theme: AppTheme;
  lang: AppLang;
  storeName?: string;
  tvFullscreen?: boolean;
  onToggleTvFullscreen?: (next: boolean) => void;
  onSelectTheme?: (next: AppTheme) => void;
}

export const KioskTvView: React.FC<KioskTvViewProps> = ({
  models,
  catalog,
  theme,
  lang,
  storeName = 'ShaadiVastra',
  tvFullscreen = false,
  onToggleTvFullscreen,
  onSelectTheme,
}) => {
  const [session, setSession] = useState<KioskSessionState | null>(null);
  const [qrDataUrl, setQrDataUrl] = useState<string>('');
  const [remoteUrl, setRemoteUrl] = useState<string>('');
  const [splitDemo, setSplitDemo] = useState(true);
  const [attractIndex, setAttractIndex] = useState(0);
  const [copiedTvUrl, setCopiedTvUrl] = useState(false);

  const isHi = lang === 'hi';
  const directTvUrl =
    typeof window !== 'undefined' ? `${window.location.origin}/kiosk?tv=1` : '/kiosk?tv=1';

  useEffect(() => {
    let active = true;
    let eventSource: EventSource | null = null;

    async function initKioskSession() {
      try {
        const res = await fetch('/api/v1/kiosk/sessions', {
          method: 'POST',
          headers: { 'Content-Type': 'application/json' },
          body: JSON.stringify({ theme, origin: window.location.origin }),
        });
        const data = await res.json();
        if (!active || !res.ok) return;

        setSession(data.session);
        setQrDataUrl(data.qrDataUrl);
        setRemoteUrl(data.remoteUrl);

        eventSource = new EventSource(`/api/v1/kiosk/sessions/${data.session.code}/stream`);
        eventSource.onmessage = (ev) => {
          try {
            const nextState = JSON.parse(ev.data) as KioskSessionState;
            setSession(nextState);
          } catch {
            // ignore heartbeat parse
          }
        };
      } catch {
        // ignore startup failure
      }
    }

    initKioskSession();
    return () => {
      active = false;
      eventSource?.close();
    };
  }, []);

  // Keep showroom TV screen awake when running in Real TV Mirror Mode
  useEffect(() => {
    if (!tvFullscreen) return;
    let wakeLock: { release?: () => Promise<void> } | null = null;
    const nav = navigator as Navigator & {
      wakeLock?: { request: (type: 'screen') => Promise<{ release?: () => Promise<void> }> };
    };
    nav.wakeLock
      ?.request('screen')
      .then((sentinel) => {
        wakeLock = sentinel;
      })
      .catch(() => {
        // WakeLock unsupported or blocked in preview iframe
      });

    return () => {
      wakeLock?.release?.().catch(() => {});
    };
  }, [tvFullscreen]);

  const worldData = useMemo(
    () => getShowroomWorldData(theme, models, catalog),
    [theme, models, catalog],
  );

  useEffect(() => {
    setAttractIndex(0);
  }, [theme]);

  // Gentle attract-screen rotation when kiosk is idle
  useEffect(() => {
    if (session && session.status !== 'idle') return;
    const timer = window.setInterval(() => {
      setAttractIndex((idx) => (idx + 1) % Math.min(6, worldData.outfits.length || 1));
    }, 4500);
    return () => window.clearInterval(timer);
  }, [session?.status, worldData.outfits.length]);

  const handleWipe = async () => {
    if (!session) return;
    await fetch(`/api/v1/kiosk/sessions/${session.code}/wipe`, { method: 'POST' });
  };

  const handleEnterTvMode = () => {
    onToggleTvFullscreen?.(true);
    try {
      document.documentElement.requestFullscreen?.().catch(() => {});
    } catch {
      // Fullscreen API optional inside sandboxed iframe
    }
  };

  const handleExitTvMode = () => {
    onToggleTvFullscreen?.(false);
    try {
      if (document.fullscreenElement) {
        document.exitFullscreen?.().catch(() => {});
      }
    } catch {
      // ignore
    }
  };

  const handleCopyTvUrl = async () => {
    try {
      await navigator.clipboard.writeText(directTvUrl);
      setCopiedTvUrl(true);
      window.setTimeout(() => setCopiedTvUrl(false), 1800);
    } catch {
      // ignore
    }
  };

  const featuredAttract = worldData.outfits[attractIndex] ?? worldData.outfits[0] ?? catalog[0];

  const renderMirrorStageContent = (largeTv = false) => (
    <div className="relative flex-1 overflow-hidden p-4 sm:p-6 flex flex-col justify-center">
      {session?.status === 'processing' ? (
        <div className="flex flex-col items-center justify-center gap-3 text-center">
          <Loader2
            className={largeTv ? 'h-14 w-14 animate-spin' : 'h-10 w-10 animate-spin'}
            style={{ color: largeTv ? 'var(--gold-bright)' : 'var(--accent)' }}
          />
          <p
            className={largeTv ? 'font-display text-4xl font-semibold text-[#faf6ef]' : 'font-display text-2xl font-semibold'}
            style={largeTv ? undefined : { color: 'var(--text-primary)' }}
          >
            {isHi ? `साड़ी ड्रेप हो रही है: ${session.selectedOutfitTitle}` : `Draping ${session.selectedOutfitTitle}`}
          </p>
          <p
            className="text-xs sm:text-sm"
            style={{ color: largeTv ? 'rgba(250,246,239,0.76)' : 'var(--text-secondary)' }}
          >
            {isHi ? 'चेहरे की पहचान और ज़री बॉर्डर सुरक्षित रखा जा रहा है...' : 'Preserving guest identity & weave luster...'}
          </p>
        </div>
      ) : session?.status === 'compare' && session.compareList.length >= 2 ? (
        <div className="grid h-full grid-cols-2 gap-3">
          {session.compareList.slice(0, 2).map((item) => (
            <div
              key={item.id}
              className="flex flex-col overflow-hidden border"
              style={{ borderColor: largeTv ? 'rgba(224,183,100,0.4)' : 'var(--border)' }}
            >
              <img
                src={item.resultDataUrl}
                alt={item.outfitTitle}
                referrerPolicy="no-referrer"
                className="h-full w-full flex-1 object-cover object-top"
              />
              <p
                className="truncate p-2 text-xs font-medium"
                style={{ color: largeTv ? '#faf6ef' : 'var(--text-primary)' }}
              >
                {item.outfitTitle}
              </p>
            </div>
          ))}
        </div>
      ) : session?.status === 'result' && session.activeResult ? (
        <div className="flex h-full flex-col gap-2.5">
          <div
            className="flex-1 overflow-hidden border"
            style={{ borderColor: largeTv ? 'rgba(224,183,100,0.45)' : 'var(--border)' }}
          >
            <img
              src={session.activeResult.resultDataUrl}
              alt={session.activeResult.outfitTitle}
              referrerPolicy="no-referrer"
              className="h-full w-full object-cover object-top"
            />
          </div>
          <div className="flex items-center justify-between text-xs sm:text-sm">
            <span
              className="truncate font-semibold"
              style={{ color: largeTv ? '#faf6ef' : 'var(--text-primary)' }}
            >
              {session.activeResult.outfitTitle}
            </span>
            <span className="font-mono-tabular text-xs" style={{ color: 'var(--gold-bright)' }}>
              {session.activeResult.drapeStyle}
            </span>
          </div>
        </div>
      ) : session?.status === 'ready' && (session.customerImageUrl || session.garmentImageUrl) ? (
        <div className="space-y-4">
          <div className="grid grid-cols-2 gap-3 max-w-2xl mx-auto w-full">
            {session.customerImageUrl && (
              <div
                className="aspect-[3/4] overflow-hidden border"
                style={{ borderColor: largeTv ? 'rgba(224,183,100,0.4)' : 'var(--border)' }}
              >
                <img
                  src={session.customerImageUrl}
                  alt={session.customerLabel}
                  referrerPolicy="no-referrer"
                  className="h-full w-full object-cover object-top"
                />
              </div>
            )}
            {session.garmentImageUrl && (
              <div
                className="aspect-[3/4] overflow-hidden border"
                style={{ borderColor: largeTv ? 'rgba(224,183,100,0.4)' : 'var(--border)' }}
              >
                <img
                  src={session.garmentImageUrl}
                  alt={session.selectedOutfitTitle || 'Selected garment'}
                  referrerPolicy="no-referrer"
                  className="h-full w-full object-cover object-top"
                />
              </div>
            )}
          </div>
          <div className="text-center">
            <p
              className={largeTv ? 'font-display text-3xl font-semibold text-[#faf6ef]' : 'font-display text-xl font-semibold'}
              style={largeTv ? undefined : { color: 'var(--text-primary)' }}
            >
              {session.selectedOutfitTitle || 'Paired with Salesman Phone'}
            </p>
            <p
              className="text-xs sm:text-sm"
              style={{ color: largeTv ? 'rgba(250,246,239,0.78)' : 'var(--text-secondary)' }}
            >
              {isHi
                ? `ग्राहक: ${session.customerLabel} · स्टाफ रिमोट से "Push to Kiosk TV" दबाएँ`
                : `Guest: ${session.customerLabel} · Tap "Push to Kiosk TV" on Staff Remote to drape live`}
            </p>
          </div>
        </div>
      ) : (
        /* Idle Attract Loop Showcase */
        <div className="flex h-full flex-col justify-between gap-3">
          {featuredAttract && (
            <div
              className="relative mx-auto flex-1 w-full max-w-xl overflow-hidden border"
              style={{ borderColor: largeTv ? 'rgba(224,183,100,0.45)' : 'var(--border)' }}
            >
              <img
                src={featuredAttract.imageUrl}
                alt={featuredAttract.title}
                referrerPolicy="no-referrer"
                className="h-full w-full object-cover object-top transition-opacity duration-500"
              />
              <div className="absolute inset-x-0 bottom-0 bg-gradient-to-t from-black/85 via-black/45 to-transparent p-5 text-white">
                <p className="text-xs font-semibold tracking-wider text-amber-200">
                  {featuredAttract.occasion} · {featuredAttract.fabric}
                </p>
                <p className={largeTv ? 'font-display text-3xl sm:text-4xl font-semibold leading-tight mt-0.5' : 'font-display text-2xl font-semibold leading-tight'}>
                  {featuredAttract.title}
                </p>
                <p className="mt-1 font-mono-tabular text-xs sm:text-sm text-white/90">
                  Buy ₹{featuredAttract.buyPrice.toLocaleString('en-IN')} · Rent ₹{featuredAttract.rentPrice.toLocaleString('en-IN')}
                </p>
              </div>
            </div>
          )}
        </div>
      )}

      {session?.errorMessage && (
        <div
          role="alert"
          className="mt-2 border px-3 py-2 text-xs"
          style={{
            borderColor: 'var(--accent)',
            backgroundColor: 'var(--accent-soft)',
            color: 'var(--accent)',
          }}
        >
          {session.errorMessage}
        </div>
      )}
    </div>
  );

  /* ==========================================================================
     REAL TV CHROMELESS FULLSCREEN SMART MIRROR MODE (/kiosk?tv=1)
     ========================================================================== */
  if (tvFullscreen) {
    return (
      <div
        data-testid="real-tv-fullscreen-mirror"
        className="flex min-h-dvh w-full flex-col justify-between border-[6px]"
        style={{
          backgroundColor: 'var(--royal-velvet)',
          borderColor: 'var(--gold)',
          color: '#faf6ef',
        }}
      >
        {/* TV Top Crown Bar */}
        <div
          className="flex flex-wrap items-center justify-between gap-4 border-b px-5 py-3.5"
          style={{ borderColor: 'rgba(224,183,100,0.28)' }}
        >
          <div>
            <p className="font-display text-2xl sm:text-3xl font-semibold leading-none text-[#faf6ef]">
              {storeName} Smart Mirror
            </p>
            <p className="mt-1 text-xs" style={{ color: 'var(--gold-bright)' }}>
              {!session || session.status === 'idle'
                ? isHi
                  ? 'ग्राहक का स्वागत है · QR स्कैन करके साड़ी ट्राई करें'
                  : 'Welcome · Scan QR with Staff Phone to Start Virtual Fitting'
                : session.status === 'processing'
                  ? isHi
                    ? 'लाइव साड़ी ड्रेपिंग चालू...'
                    : 'Live Draping in Progress...'
                  : `${isHi ? 'ग्राहक' : 'Guest'} · ${session.customerLabel}`}
            </p>
          </div>

          <div className="flex flex-wrap items-center gap-3">
            {onSelectTheme && (
              <div
                className="hidden sm:inline-flex border p-0.5"
                style={{ borderColor: 'rgba(224,183,100,0.35)', backgroundColor: 'rgba(255,255,255,0.05)' }}
              >
                {[
                  { id: 'wedding' as AppTheme, label: t(lang, 'themeWedding') },
                  { id: 'general' as AppTheme, label: t(lang, 'themeGeneral') },
                  { id: 'mirror' as AppTheme, label: t(lang, 'themeMirror') },
                ].map((opt) => (
                  <button
                    key={opt.id}
                    type="button"
                    onClick={() => onSelectTheme(opt.id)}
                    className="px-2.5 py-1 text-[11px] font-semibold whitespace-nowrap"
                    style={{
                      backgroundColor: theme === opt.id ? 'var(--accent)' : 'transparent',
                      color: theme === opt.id ? '#faf6ef' : 'rgba(250,246,239,0.78)',
                    }}
                  >
                    {opt.label}
                  </button>
                ))}
              </div>
            )}

            {session && (
              <div className="border px-3 py-1 text-right" style={{ borderColor: 'rgba(224,183,100,0.45)' }}>
                <span className="block text-[10px]" style={{ color: 'rgba(250,246,239,0.7)' }}>
                  {isHi ? 'TV पेयर कोड' : 'TV Pair Code'}
                </span>
                <span
                  data-testid="kiosk-pair-code"
                  className="font-mono-tabular text-xl font-bold tracking-widest"
                  style={{ color: 'var(--gold-bright)' }}
                >
                  {session.code}
                </span>
              </div>
            )}

            {session && (
              <button
                type="button"
                onClick={handleWipe}
                className="inline-flex items-center gap-1.5 border px-3 py-2 text-xs font-semibold whitespace-nowrap"
                style={{ borderColor: 'rgba(224,183,100,0.45)', color: '#faf6ef' }}
              >
                <Trash2 className="h-3.5 w-3.5" />
                {t(lang, 'kioskNextCustomer')}
              </button>
            )}

            <button
              type="button"
              onClick={handleExitTvMode}
              className="inline-flex items-center gap-1.5 border px-3 py-2 text-xs font-semibold whitespace-nowrap"
              style={{ borderColor: 'rgba(250,246,239,0.3)', color: 'rgba(250,246,239,0.88)' }}
            >
              <Minimize2 className="h-3.5 w-3.5" />
              {isHi ? 'TV मोड से बाहर आएँ' : 'Exit TV Mode'}
            </button>
          </div>
        </div>

        {/* Full-Height Mirror Stage */}
        {renderMirrorStageContent(true)}

        {/* TV Bottom QR Pairing Dock */}
        <div
          className="flex items-center justify-between gap-4 border-t px-5 py-3.5"
          style={{ borderColor: 'rgba(224,183,100,0.28)', backgroundColor: 'rgba(0,0,0,0.28)' }}
        >
          <div className="space-y-1">
            <p className="text-sm font-semibold text-[#faf6ef]">
              {isHi
                ? `सेल्समैन अपने मोबाइल कैमरे से QR स्कैन करें (कोड: ${session?.code || '....'})`
                : `${t(lang, 'kioskPairPrompt')} (Code: ${session?.code || '....'})`}
            </p>
            <p className="flex items-center gap-1.5 text-xs" style={{ color: 'rgba(250,246,239,0.75)' }}>
              <ShieldCheck className="h-4 w-4" style={{ color: 'var(--gold-bright)' }} />
              {isHi
                ? 'प्राइवेसी सुरक्षा: 15 मिनट बाद ग्राहक की फोटो अपने-आप साफ़ हो जाती है'
                : 'Privacy Protected: Guest photo auto-wipes after 15 minutes'}
            </p>
          </div>
          {qrDataUrl && (
            <img
              src={qrDataUrl}
              alt="Scan QR code to pair salesman phone with Kiosk TV"
              className="h-20 w-20 shrink-0 border bg-white p-1"
            />
          )}
        </div>
      </div>
    );
  }

  /* ==========================================================================
     STANDARD KIOSK OVERVIEW + SIDE-BY-SIDE REMOTE SIMULATOR (/kiosk)
     ========================================================================== */
  return (
    <div className="space-y-6">
      {/* Header Bar */}
      <div className="flex flex-wrap items-end justify-between gap-4 border-b pb-5" style={{ borderColor: 'var(--border)' }}>
        <div>
          <p className="text-xs font-semibold tracking-wider" style={{ color: 'var(--gold)' }}>
            {isHi
              ? '9:16 स्मार्ट मिरर TV · सीधे ब्राउज़र URL व QR फ़ोन रिमोट से चलता है'
              : '9:16 Vertical Smart Mirror · Direct TV URL & QR Staff Remote'}
          </p>
          <h1 className="font-display text-3xl sm:text-4xl font-semibold" style={{ color: 'var(--text-primary)' }}>
            {t(lang, 'kioskTitle')}
          </h1>
          <p className="mt-1 max-w-2xl text-sm" style={{ color: 'var(--text-secondary)' }}>
            {isHi
              ? 'अपने शो-रूम के किसी भी Smart TV / Android TV के ब्राउज़र में सीधे TV URL खोलें — कोई अलग हार्डवेयर बॉक्स या Play Store ऐप की ज़रूरत नहीं।'
              : 'Open the direct TV URL inside any 43"–55" Smart TV browser or Chrome Kiosk PC. Customers see themselves in full height while staff control sarees from their phone.'}
          </p>
        </div>

        <div className="flex flex-wrap items-center gap-2">
          <button
            type="button"
            onClick={handleEnterTvMode}
            className="inline-flex items-center gap-2 rounded-sm px-4 py-2 text-xs font-semibold uppercase tracking-wider whitespace-nowrap"
            style={{ backgroundColor: 'var(--accent)', color: 'var(--accent-ink)' }}
          >
            <Tv className="h-3.5 w-3.5" />
            {isHi ? 'असली TV फुल-स्क्रीन मिरर खोलें' : 'Launch Real TV Fullscreen'}
          </button>

          <button
            type="button"
            onClick={() => setSplitDemo((prev) => !prev)}
            className="inline-flex items-center gap-2 rounded-sm border px-4 py-2 text-xs font-semibold uppercase tracking-wider whitespace-nowrap"
            style={{ borderColor: 'var(--gold)', color: 'var(--text-primary)' }}
          >
            {splitDemo ? <Maximize2 className="h-3.5 w-3.5" /> : <Minimize2 className="h-3.5 w-3.5" />}
            {splitDemo
              ? isHi
                ? 'रिमोट पैनल छुपाएँ'
                : 'Hide Remote Simulator'
              : isHi
                ? 'सेल्समैन रिमोट दिखाएँ'
                : 'Show Paired Remote'}
          </button>

          {session && (
            <button
              type="button"
              onClick={handleWipe}
              className="inline-flex items-center gap-1.5 rounded-sm border px-4 py-2 text-xs font-semibold uppercase tracking-wider whitespace-nowrap"
              style={{ borderColor: 'var(--accent)', color: 'var(--accent)' }}
            >
              <Trash2 className="h-3.5 w-3.5" />
              {t(lang, 'kioskNextCustomer')}
            </button>
          )}
        </div>
      </div>

      {/* 3-Step "How to Connect Any Showroom TV" Bar */}
      <section
        className="grid grid-cols-1 gap-4 border p-4 md:grid-cols-3"
        style={{ borderColor: 'var(--border)', backgroundColor: 'var(--bg-surface)' }}
      >
        <div className="space-y-1.5">
          <p className="font-mono-tabular text-xs font-semibold" style={{ color: 'var(--gold)' }}>
            {isHi ? '01 · TV में सीधे यह URL खोलें' : '01 · Open Direct URL on Smart TV'}
          </p>
          <p className="text-xs leading-relaxed" style={{ color: 'var(--text-secondary)' }}>
            {isHi
              ? 'Android TV / Smart TV के Chrome या ब्राउज़र में नीचे दिया URL खोलें। बिना नेवबार-फ़ुटर के पूरा TV स्मार्ट मिरर बन जाएगा:'
              : 'Open this URL directly in any Smart TV browser or Chrome Kiosk PC — Navbar & Footer hide automatically:'}
          </p>
          <div className="flex items-center gap-2 pt-1">
            <code
              className="flex-1 truncate border px-2.5 py-1 font-mono-tabular text-[11px]"
              style={{ borderColor: 'var(--border)', backgroundColor: 'var(--bg-canvas)', color: 'var(--text-primary)' }}
            >
              {directTvUrl}
            </code>
            <button
              type="button"
              onClick={() => void handleCopyTvUrl()}
              className="inline-flex items-center gap-1 border px-2.5 py-1 text-[11px] font-semibold whitespace-nowrap"
              style={{ borderColor: 'var(--border)', color: 'var(--accent)' }}
            >
              {copiedTvUrl ? <Check className="h-3 w-3" /> : <Copy className="h-3 w-3" />}
              {copiedTvUrl ? (isHi ? 'कॉपी' : 'Copied') : isHi ? 'कॉपी' : 'Copy'}
            </button>
          </div>
        </div>

        <div className="space-y-1.5">
          <p className="font-mono-tabular text-xs font-semibold" style={{ color: 'var(--gold)' }}>
            {isHi ? '02 · स्टाफ फ़ोन से QR स्कैन करें' : '02 · Pair Any Staff Phone via QR'}
          </p>
          <p className="text-xs leading-relaxed" style={{ color: 'var(--text-secondary)' }}>
            {isHi
              ? 'TV स्क्रीन के कोने में दिख रहे QR को सेल्समैन अपने मोबाइल से स्कैन करेगा — मोबाइल पर तुरंत रिमोट खुल जाएगा (या PWA ऐप की तरह इंस्टॉल कर लें)।'
              : 'Sales staff scan the QR corner on the TV with their phone camera to open the mobile remote PWA — capture customers and push sarees live.'}
          </p>
        </div>

        <div className="space-y-1.5">
          <p className="font-mono-tabular text-xs font-semibold" style={{ color: 'var(--gold)' }}>
            {isHi ? '03 · एक दुकान में कई TV लगाएँ' : '03 · Unlimited Multi-TV Floors'}
          </p>
          <p className="text-xs leading-relaxed" style={{ color: 'var(--text-secondary)' }}>
            {isHi
              ? 'साड़ी फ्लोर, लहंगा फ्लोर या ट्रायल रूम में जितने चाहें TV खोलें — हर TV को अलग 4-अंकों का पेयरिंग कोड मिलता है, आपस में कभी मिक्स नहीं होते।'
              : 'Open /kiosk?tv=1 on 1 TV or 10 TVs across Bridal, Saree & Menswear floors — every TV gets an isolated 4-digit pairing session.'}
          </p>
        </div>
      </section>

      {/* Main Showroom Stage: 9:16 Vertical Kiosk TV + Optional Paired Salesman Remote */}
      <div className={`grid gap-8 ${splitDemo ? 'lg:grid-cols-12 items-start' : 'max-w-md mx-auto'}`}>
        {/* 9:16 Vertical Kiosk TV Bezel */}
        <div className={splitDemo ? 'lg:col-span-6 xl:col-span-5' : 'w-full'}>
          <div
            data-testid="kiosk-tv-frame"
            className="mx-auto flex aspect-[9/16] max-h-[820px] w-full max-w-[440px] flex-col justify-between overflow-hidden rounded-md border-[6px] shadow-xl"
            style={{
              backgroundColor: 'var(--bg-surface)',
              borderColor: 'var(--gold)',
            }}
          >
            {/* TV Top Strip */}
            <div
              className="flex items-center justify-between border-b px-4 py-3"
              style={{ borderColor: 'var(--border)' }}
            >
              <div>
                <p className="font-display text-lg font-semibold leading-none" style={{ color: 'var(--text-primary)' }}>
                  {storeName} Mirror
                </p>
                <p className="mt-0.5 text-[10px] uppercase tracking-[0.16em]" style={{ color: 'var(--gold)' }}>
                  {!session || session.status === 'idle'
                    ? 'Awaiting Showroom Guest'
                    : session.status === 'processing'
                      ? 'Draping Outfit Live'
                      : `Guest · ${session.customerLabel}`}
                </p>
              </div>
              {session && (
                <div className="text-right">
                  <p className="text-[10px] uppercase tracking-wider" style={{ color: 'var(--text-muted)' }}>
                    Pair Code
                  </p>
                  <p
                    data-testid="kiosk-pair-code"
                    className="font-mono-tabular text-lg font-bold tracking-widest"
                    style={{ color: 'var(--accent)' }}
                  >
                    {session.code}
                  </p>
                </div>
              )}
            </div>

            {/* TV Main Vertical Mirror Content */}
            {renderMirrorStageContent(false)}

            {/* TV Bottom Pairing Dock */}
            <div
              className="flex items-center justify-between gap-3 border-t px-4 py-3"
              style={{ borderColor: 'var(--border)', backgroundColor: 'var(--bg-elevated)' }}
            >
              <div className="space-y-1">
                <p className="text-xs font-semibold" style={{ color: 'var(--text-primary)' }}>
                  {t(lang, 'kioskPairPrompt')}
                </p>
                <p className="flex items-center gap-1 text-[11px]" style={{ color: 'var(--text-secondary)' }}>
                  <ShieldCheck className="h-3.5 w-3.5" style={{ color: 'var(--gold)' }} />
                  Auto-wipes guest photo after 15 min
                </p>
              </div>
              {qrDataUrl && (
                <img
                  src={qrDataUrl}
                  alt="Scan QR code to pair salesman phone with Kiosk TV"
                  className="h-16 w-16 shrink-0 border bg-white p-1"
                />
              )}
            </div>
          </div>
        </div>

        {/* Paired Salesman Remote Live Side-by-Side Demo */}
        {splitDemo && (
          <div className="space-y-4 lg:col-span-6 xl:col-span-7">
            <div
              className="flex items-start gap-3 border p-4"
              style={{ borderColor: 'var(--border)', backgroundColor: 'var(--bg-elevated)' }}
            >
              <Smartphone className="mt-0.5 h-5 w-5 shrink-0" style={{ color: 'var(--accent)' }} />
              <div className="space-y-1 text-xs" style={{ color: 'var(--text-secondary)' }}>
                <p className="font-semibold" style={{ color: 'var(--text-primary)' }}>
                  {isHi ? 'लाइव सेल्समैन फ़ोन रिमोट डेमो' : 'Live Paired Showroom Simulation'}
                </p>
                <p>
                  {isHi ? (
                    <>
                      यह पैनल दिखाता है कि सेल्समैन के मोबाइल फ़ोन पर क्या खुलता है। लाइव कोड{' '}
                      <strong className="font-mono-tabular" style={{ color: 'var(--accent)' }}>
                        {session?.code || '....'}
                      </strong>{' '}
                      जुड़ा हुआ है — <strong>Preview on TV</strong> या <strong>Push to Kiosk TV</strong> दबाकर बगल वाली TV स्क्रीन को लाइव बदलते देखें।
                    </>
                  ) : (
                    <>
                      This panel mirrors what your counter salesman holds on their mobile phone. Connected to live code{' '}
                      <strong className="font-mono-tabular" style={{ color: 'var(--accent)' }}>
                        {session?.code || '....'}
                      </strong>{' '}
                      — press <strong>Preview on TV</strong> or <strong>Push to Kiosk TV</strong> to watch the 9:16 TV update in real time.
                    </>
                  )}
                </p>
                {remoteUrl && (
                  <p className="truncate font-mono-tabular text-[11px]" style={{ color: 'var(--gold)' }}>
                    Direct Phone URL: {remoteUrl}
                  </p>
                )}
              </div>
            </div>

            {session ? (
              <RemoteControllerView
                key={`${session.code}-${theme}`}
                initialPairCode={session.code}
                models={worldData.models}
                catalog={worldData.outfits}
                lang={lang}
                compact
              />
            ) : (
              <div className="flex items-center gap-2 p-6 text-sm" style={{ color: 'var(--text-secondary)' }}>
                <MonitorSmartphone className="h-4 w-4" />
                Initializing Kiosk TV pairing session...
              </div>
            )}
          </div>
        )}
      </div>
    </div>
  );
};
