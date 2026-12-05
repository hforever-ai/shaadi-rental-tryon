import React, { useState } from 'react';
import { Download, MonitorSmartphone, Smartphone, Tv, WifiOff, X } from 'lucide-react';
import type { AppLang } from '../types';
import { useOnlineStatus, usePWAInstall } from '../hooks/usePWAInstall';

interface PWAInstallButtonProps {
  lang?: AppLang;
  onOpenTvMirror?: () => void;
  variant?: 'toolbar' | 'drawer';
}

export const PWAInstallButton: React.FC<PWAInstallButtonProps> = ({
  lang = 'en',
  onOpenTvMirror,
  variant = 'toolbar',
}) => {
  const { isInstallable, isInstalled, isIOS, install } = usePWAInstall();
  const [guideOpen, setGuideOpen] = useState(false);
  const isHi = lang === 'hi';

  // Suppress install CTA automatically when already running as an installed standalone PWA
  if (isInstalled) {
    return null;
  }

  const handleClick = async () => {
    if (isInstallable) {
      const accepted = await install();
      if (!accepted) {
        setGuideOpen(true);
      }
      return;
    }
    setGuideOpen(true);
  };

  const label = isHi ? 'ऐप इंस्टॉल करें' : 'Install App';

  return (
    <>
      <button
        type="button"
        onClick={() => void handleClick()}
        className={
          variant === 'drawer'
            ? 'inline-flex w-full items-center justify-center gap-2 rounded-sm border px-3 py-2.5 text-xs font-semibold whitespace-nowrap'
            : 'inline-flex items-center gap-1.5 rounded-sm border px-2.5 py-1 text-[11px] font-semibold uppercase tracking-wider whitespace-nowrap transition-colors'
        }
        style={{
          borderColor: 'var(--gold)',
          color: 'var(--accent)',
          backgroundColor: 'var(--bg-surface)',
        }}
      >
        <Download className="h-3.5 w-3.5" />
        {label}
      </button>

      {guideOpen && (
        <div
          className="fixed inset-0 z-50 flex items-center justify-center bg-black/65 p-4"
          role="dialog"
          aria-modal="true"
          aria-labelledby="pwa-install-dialog-title"
        >
          <div
            className="w-full max-w-lg border p-6 shadow-2xl space-y-5"
            style={{
              borderColor: 'var(--gold)',
              backgroundColor: 'var(--bg-surface)',
              color: 'var(--text-primary)',
            }}
          >
            <div className="flex items-start justify-between gap-4 border-b pb-3" style={{ borderColor: 'var(--border)' }}>
              <div>
                <p className="text-xs font-semibold" style={{ color: 'var(--gold)' }}>
                  {isHi ? 'PWA मोबाइल ऐप व स्मार्ट TV मोड' : 'PWA Mobile App & Smart TV Mode'}
                </p>
                <h2 id="pwa-install-dialog-title" className="font-display text-2xl font-semibold">
                  {isHi
                    ? 'फ़ोन, टैबलेट या शो-रूम TV पर ऐप की तरह चलाएँ'
                    : 'Install on Phone, Tablet, or Showroom TV'}
                </h2>
              </div>
              <button
                type="button"
                onClick={() => setGuideOpen(false)}
                aria-label={isHi ? 'बंद करें' : 'Close dialog'}
                className="flex h-9 w-9 items-center justify-center border"
                style={{ borderColor: 'var(--border)', color: 'var(--text-primary)' }}
              >
                <X className="h-4 w-4" />
              </button>
            </div>

            <div className="space-y-3 text-xs leading-relaxed" style={{ color: 'var(--text-secondary)' }}>
              {isIOS ? (
                <div className="border p-3.5 space-y-1" style={{ borderColor: 'var(--gold)', backgroundColor: 'var(--bg-canvas)' }}>
                  <p className="flex items-center gap-2 font-semibold" style={{ color: 'var(--text-primary)' }}>
                    <Smartphone className="h-4 w-4" style={{ color: 'var(--accent)' }} />
                    {isHi ? 'iPhone / iPad (Safari में खोलें)' : 'iPhone / iPad (Safari)'}
                  </p>
                  <p>
                    {isHi
                      ? '1. नीचे Safari के Share (↑) बटन पर टैप करें · 2. "Add to Home Screen" चुनें। अब यह बिना ब्राउज़र बार के पूरे स्क्रीन ऐप की तरह खुलेगा।'
                      : '1. Tap the Share button in Safari toolbar · 2. Select "Add to Home Screen" to launch full-screen without browser bars.'}
                  </p>
                </div>
              ) : (
                <div className="border p-3.5 space-y-1" style={{ borderColor: 'var(--border)', backgroundColor: 'var(--bg-canvas)' }}>
                  <p className="flex items-center gap-2 font-semibold" style={{ color: 'var(--text-primary)' }}>
                    <Smartphone className="h-4 w-4" style={{ color: 'var(--accent)' }} />
                    {isHi ? 'Android फ़ोन / काउंटर टैबलेट (PWA App)' : 'Android Phone / Counter Tablet (PWA App)'}
                  </p>
                  <p>
                    {isHi
                      ? 'अपने लाइव HTTPS डोमेन पर Chrome का ⋮ मेनू खोलकर "Install app / Add to Home screen" दबाएँ। होम-स्क्रीन पर ShaadiVastra आइकन आ जाएगा और यह बिल्कुल नेटिव ऐप जैसा चलेगा।'
                      : 'On your live HTTPS domain in Chrome, tap the browser menu (⋮) and choose "Install app" or "Add to Home screen" for a full standalone mobile app experience.'}
                  </p>
                </div>
              )}

              <div className="border p-3.5 space-y-1" style={{ borderColor: 'var(--border)', backgroundColor: 'var(--bg-canvas)' }}>
                <p className="flex items-center gap-2 font-semibold" style={{ color: 'var(--text-primary)' }}>
                  <MonitorSmartphone className="h-4 w-4" style={{ color: 'var(--accent)' }} />
                  {isHi ? 'iPhone (Safari) होम-स्क्रीन ऐप' : 'iPhone / iPad Home Screen App'}
                </p>
                <p>
                  {isHi
                    ? 'Safari में खोलकर Share -> "Add to Home Screen" दबाएँ।'
                    : 'Open in Safari, tap Share, then tap "Add to Home Screen".'}
                </p>
              </div>

              <div className="border p-3.5 space-y-2" style={{ borderColor: 'var(--border)', backgroundColor: 'var(--bg-canvas)' }}>
                <p className="flex items-center gap-2 font-semibold" style={{ color: 'var(--text-primary)' }}>
                  <Tv className="h-4 w-4" style={{ color: 'var(--accent)' }} />
                  {isHi ? '43"–55" शो-रूम Smart TV / Kiosk जोड़ने का तरीका' : '43"–55" Showroom Smart TV / Kiosk Setup'}
                </p>
                <p>
                  {isHi
                    ? 'TV में कोई अलग ऐप डाउनलोड करने की ज़रूरत नहीं है — बस TV के ब्राउज़र (या Mini-PC Chrome) में सीधे /kiosk?tv=1 खोलें। हर TV पर अलग 4-अंकों का कोड और QR आ जाएगा जिसे स्टाफ अपने फ़ोन से स्कैन करके कंट्रोल करेगा।'
                    : 'No Play Store install required on the TV — open /kiosk?tv=1 directly in any Smart TV browser or Chrome Kiosk Mode. Each TV generates its own 4-digit pairing QR for staff phones.'}
                </p>
                {onOpenTvMirror && (
                  <button
                    type="button"
                    onClick={() => {
                      setGuideOpen(false);
                      onOpenTvMirror();
                    }}
                    className="inline-flex items-center gap-1.5 rounded-sm px-3 py-1.5 text-xs font-semibold"
                    style={{ backgroundColor: 'var(--accent)', color: 'var(--accent-ink)' }}
                  >
                    <Tv className="h-3.5 w-3.5" />
                    {isHi ? 'फुल-स्क्रीन TV मिरर खोलें' : 'Open Full-Screen TV Mirror'}
                  </button>
                )}
              </div>
            </div>

            <div className="flex justify-end">
              <button
                type="button"
                onClick={() => setGuideOpen(false)}
                className="rounded-sm border px-4 py-2 text-xs font-semibold"
                style={{ borderColor: 'var(--border-strong)', color: 'var(--text-primary)' }}
              >
                {isHi ? 'ठीक है' : 'Done'}
              </button>
            </div>
          </div>
        </div>
      )}
    </>
  );
};

export const OfflineIndicator: React.FC<{ lang?: AppLang }> = ({ lang = 'en' }) => {
  const isOnline = useOnlineStatus();
  if (isOnline) return null;

  return (
    <div
      role="status"
      className="fixed bottom-16 md:bottom-4 left-4 z-50 flex items-center gap-2 border px-3.5 py-2 text-xs font-semibold shadow-lg"
      style={{
        backgroundColor: 'var(--royal-velvet)',
        borderColor: 'var(--gold)',
        color: '#faf6ef',
      }}
    >
      <WifiOff className="h-3.5 w-3.5" style={{ color: 'var(--gold-bright)' }} />
      {lang === 'hi'
        ? 'ऑफ़लाइन मोड — कैश किया हुआ कैटलॉग दिख रहा है'
        : 'Offline Mode — Showing cached showroom catalog'}
    </div>
  );
};
