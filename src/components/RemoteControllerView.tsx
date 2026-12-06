import React, { useMemo, useRef, useState } from 'react';
import {
  Camera,
  CheckCircle2,
  Link2,
  Loader2,
  Send,
  Sparkles,
  Trash2,
  Upload,
} from 'lucide-react';
import type {
  AppLang,
  OutfitItem,
  SareeDrapeStyle,
  StudioModel,
  TryOnConnectorId,
} from '../types';
import { t } from '../i18n/translations';
import { readAndCompressFile } from '../utils/imageTools';
import { CameraModal } from './CameraModal';
import { ConnectorSelect } from './ConnectorSelect';

interface RemoteControllerViewProps {
  initialPairCode?: string;
  models: StudioModel[];
  catalog: OutfitItem[];
  lang: AppLang;
  compact?: boolean;
}

export const RemoteControllerView: React.FC<RemoteControllerViewProps> = ({
  initialPairCode = '',
  models,
  catalog,
  lang,
  compact = false,
}) => {
  const fileRef = useRef<HTMLInputElement | null>(null);
  const garmentFileRef = useRef<HTMLInputElement | null>(null);
  const [pairCode, setPairCode] = useState(initialPairCode);
  const [pairedCode, setPairedCode] = useState<string | null>(initialPairCode || null);
  const [statusMessage, setStatusMessage] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);

  const [selectedModelId, setSelectedModelId] = useState<string>(models[0]?.id || 'f4');
  const [customGuestPhoto, setCustomGuestPhoto] = useState<string | null>(null);
  const [selectedOutfitId, setSelectedOutfitId] = useState<string>(catalog[0]?.id || 'SV-110');
  const [customGarmentPhoto, setCustomGarmentPhoto] = useState<string | null>(null);
  const [drapeStyle, setDrapeStyle] = useState<SareeDrapeStyle>('nivi');
  const [connector, setConnector] = useState<TryOnConnectorId>('auto');
  const [pinToCompare, setPinToCompare] = useState(false);

  const [cameraOpen, setCameraOpen] = useState(false);
  const [sending, setSending] = useState(false);

  const activeModel = useMemo(
    () => models.find((m) => m.id === selectedModelId) ?? models[0],
    [models, selectedModelId],
  );
  const activeOutfit = useMemo(
    () => catalog.find((o) => o.id === selectedOutfitId) ?? catalog[0],
    [catalog, selectedOutfitId],
  );

  const handlePair = async (e: React.FormEvent) => {
    e.preventDefault();
    setError(null);
    setStatusMessage(null);
    const cleaned = pairCode.trim();
    if (cleaned.length !== 4) {
      setError('Enter the 4-digit pairing code shown on the Showroom Kiosk TV.');
      return;
    }
    try {
      const res = await fetch(`/api/v1/kiosk/sessions/${cleaned}/pair`, { method: 'POST' });
      const data = await res.json();
      if (!res.ok) {
        setError(data.error || 'Could not pair to Kiosk TV.');
        return;
      }
      setPairedCode(cleaned);
      setStatusMessage(`Connected live to Kiosk TV #${cleaned}`);
    } catch {
      setError('Network error while connecting to Kiosk TV.');
    }
  };

  const handlePushSelectionToTv = async () => {
    if (!pairedCode) {
      setError('Connect to a 4-digit Kiosk TV code first.');
      return;
    }
    setError(null);
    try {
      const res = await fetch(`/api/v1/kiosk/sessions/${pairedCode}/update`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          status: 'ready',
          customerLabel: customGuestPhoto ? 'Showroom Guest' : activeModel?.name || 'Guest',
          customerImageUrl: customGuestPhoto || activeModel?.url || null,
          selectedOutfitId: customGarmentPhoto ? null : activeOutfit?.id || null,
          selectedOutfitTitle: customGarmentPhoto ? 'Uploaded Saree / Dress' : activeOutfit?.title || null,
          garmentImageUrl: customGarmentPhoto || activeOutfit?.imageUrl || null,
          errorMessage: null,
        }),
      });
      if (!res.ok) {
        const data = await res.json();
        setError(data.error || 'Failed to sync selection to TV.');
        return;
      }
      setStatusMessage(`Synced ${activeModel?.name} + ${activeOutfit?.title} to Kiosk TV #${pairedCode}`);
    } catch {
      setError('Network error syncing selection to TV.');
    }
  };

  const handleTriggerTryOnOnTv = async () => {
    if (!pairedCode) {
      setError('Connect to a 4-digit Kiosk TV code first.');
      return;
    }
    setSending(true);
    setError(null);
    setStatusMessage(null);
    try {
      const res = await fetch('/api/v1/tryon', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          modelId: customGuestPhoto ? undefined : activeModel?.id,
          customerImageBase64: customGuestPhoto || undefined,
          customerLabel: customGuestPhoto ? 'Showroom Guest' : activeModel?.name,
          outfitId: customGarmentPhoto ? undefined : activeOutfit?.id,
          garmentImageBase64: customGarmentPhoto || undefined,
          outfitTitle: customGarmentPhoto ? 'Uploaded Saree / Dress' : activeOutfit?.title,
          garmentType: customGarmentPhoto ? 'Saree' : activeOutfit?.garmentType,
          garmentPhotoType: customGarmentPhoto ? 'standard' : activeOutfit?.garmentPhotoType,
          drapeStyle,
          blouseStyle: 'matching-elbow',
          fitScope: 'full-outfit',
          kioskCode: pairedCode,
          pinToCompare,
          connector,
        }),
      });
      const data = await res.json();
      if (!res.ok) {
        setError(data.error || 'Try-on failed on Kiosk TV.');
        return;
      }
      setStatusMessage(`Live try-on rendered on Kiosk TV #${pairedCode}`);
    } catch {
      setError('Network error sending try-on to Kiosk TV.');
    } finally {
      setSending(false);
    }
  };

  const handleWipeTv = async () => {
    if (!pairedCode) return;
    setError(null);
    await fetch(`/api/v1/kiosk/sessions/${pairedCode}/wipe`, { method: 'POST' });
    setCustomGuestPhoto(null);
    setStatusMessage(`Guest photo wiped on Kiosk TV #${pairedCode}. Ready for next customer.`);
  };

  return (
    <div
      className={`border ${compact ? 'p-4' : 'mx-auto max-w-xl p-6'}`}
      style={{
        backgroundColor: 'var(--bg-surface)',
        borderColor: 'var(--border)',
        boxShadow: 'var(--shadow-card)',
      }}
    >
      <div className="flex items-center justify-between gap-2 border-b pb-3" style={{ borderColor: 'var(--border)' }}>
        <div>
          <p className="text-[11px] font-semibold uppercase tracking-[0.18em]" style={{ color: 'var(--gold)' }}>
            Salesman Phone Controller
          </p>
          <h2 className="font-display text-2xl font-semibold" style={{ color: 'var(--text-primary)' }}>
            {t(lang, 'remoteTitle')}
          </h2>
        </div>
        {pairedCode && (
          <span
            className="inline-flex items-center gap-1.5 font-mono-tabular text-xs font-semibold"
            style={{ color: 'var(--accent)' }}
          >
            <CheckCircle2 className="h-4 w-4" />
            TV #{pairedCode}
          </span>
        )}
      </div>

      {/* Pairing Input */}
      <form onSubmit={handlePair} className="mt-4 flex gap-2">
        <label htmlFor="kiosk-pair-code" className="sr-only">
          4-digit Kiosk TV Pairing Code
        </label>
        <input
          id="kiosk-pair-code"
          type="text"
          maxLength={4}
          value={pairCode}
          onChange={(e) => setPairCode(e.target.value.replace(/\D/g, ''))}
          placeholder="4-digit TV Code"
          className="w-40 rounded-sm border px-3 py-2 font-mono-tabular text-sm tracking-widest"
          style={{
            borderColor: 'var(--border-strong)',
            backgroundColor: 'var(--bg-canvas)',
            color: 'var(--text-primary)',
          }}
        />
        <button
          type="submit"
          className="inline-flex items-center gap-1.5 rounded-sm px-4 py-2 text-xs font-semibold uppercase tracking-wider"
          style={{ backgroundColor: 'var(--accent)', color: 'var(--accent-ink)' }}
        >
          <Link2 className="h-3.5 w-3.5" />
          {t(lang, 'remotePairBtn')}
        </button>
      </form>

      {/* Step A: Guest or Indian Model */}
      <div className="mt-5 space-y-2">
        <div className="flex items-center justify-between">
          <p className="text-xs font-semibold uppercase tracking-wider" style={{ color: 'var(--text-secondary)' }}>
            1. Guest Photo / Body Twin
          </p>
          <div className="flex gap-1.5">
            <button
              type="button"
              onClick={() => setCameraOpen(true)}
              className="inline-flex items-center gap-1 rounded-sm border px-2 py-1 text-[11px] font-medium"
              style={{ borderColor: 'var(--border)', color: 'var(--text-primary)' }}
            >
              <Camera className="h-3 w-3" />
              Snap Guest
            </button>
            <button
              type="button"
              onClick={() => fileRef.current?.click()}
              className="inline-flex items-center gap-1 rounded-sm border px-2 py-1 text-[11px] font-medium"
              style={{ borderColor: 'var(--border)', color: 'var(--text-primary)' }}
            >
              <Upload className="h-3 w-3" />
              Upload
            </button>
            <input
              ref={fileRef}
              type="file"
              accept="image/*"
              onChange={(e) => {
                const file = e.target.files?.[0];
                if (!file) return;
                const reader = new FileReader();
                reader.onload = () => {
                  if (typeof reader.result === 'string') setCustomGuestPhoto(reader.result);
                };
                reader.readAsDataURL(file);
              }}
              className="hidden"
            />
          </div>
        </div>

        <select
          aria-label="Select Indian studio model for Kiosk TV"
          value={selectedModelId}
          onChange={(e) => {
            setCustomGuestPhoto(null);
            setSelectedModelId(e.target.value);
          }}
          className="w-full rounded-sm border px-3 py-2 text-sm"
          style={{
            borderColor: 'var(--border)',
            backgroundColor: 'var(--bg-canvas)',
            color: 'var(--text-primary)',
          }}
        >
          {models.map((m) => (
            <option key={m.id} value={m.id}>
              {m.name} — {m.modelArea} ({m.bodyType}, {m.size})
            </option>
          ))}
        </select>
      </div>

      {/* Step B: Garment & Drape */}
      <div className="mt-4 space-y-2">
        <div className="flex items-center justify-between gap-2">
          <p className="text-xs font-semibold uppercase tracking-wider" style={{ color: 'var(--text-secondary)' }}>
            2. Counter Outfit &amp; Saree Photo
          </p>
          <div className="flex items-center gap-1.5">
            <button
              type="button"
              onClick={() => garmentFileRef.current?.click()}
              className="inline-flex items-center gap-1 rounded-sm border px-2 py-1 text-[11px] font-medium"
              style={{ borderColor: 'var(--border)', color: 'var(--text-primary)' }}
            >
              <Upload className="h-3 w-3" />
              {lang === 'hi' ? 'साड़ी फोटो' : 'Upload Saree'}
            </button>
            {customGarmentPhoto && (
              <button
                type="button"
                onClick={() => setCustomGarmentPhoto(null)}
                className="text-[11px] font-semibold underline"
                style={{ color: 'var(--accent)' }}
              >
                Clear
              </button>
            )}
            <input
              ref={garmentFileRef}
              type="file"
              accept="image/*"
              onChange={async (e) => {
                const file = e.target.files?.[0];
                e.target.value = '';
                if (!file) return;
                try {
                  const compressed = await readAndCompressFile(file, { maxDimension: 1200, quality: 0.85 });
                  setCustomGarmentPhoto(compressed);
                } catch {
                  setError('Could not read uploaded saree image.');
                }
              }}
              className="hidden"
            />
          </div>
        </div>
        <select
          aria-label="Select garment for Kiosk TV"
          value={selectedOutfitId}
          onChange={(e) => {
            setCustomGarmentPhoto(null);
            setSelectedOutfitId(e.target.value);
          }}
          className="w-full rounded-sm border px-3 py-2 text-sm"
          style={{
            borderColor: 'var(--border)',
            backgroundColor: 'var(--bg-canvas)',
            color: 'var(--text-primary)',
          }}
        >
          {catalog.map((o) => (
            <option key={o.id} value={o.id}>
              [{o.id}] {o.title} — ₹{o.buyPrice.toLocaleString('en-IN')}
            </option>
          ))}
        </select>

        <div className="grid grid-cols-2 gap-2">
          <select
            aria-label="Select regional saree drape for Kiosk TV"
            value={drapeStyle}
            onChange={(e) => setDrapeStyle(e.target.value as SareeDrapeStyle)}
            className="rounded-sm border px-3 py-2 text-xs"
            style={{
              borderColor: 'var(--border)',
              backgroundColor: 'var(--bg-canvas)',
              color: 'var(--text-primary)',
            }}
          >
            <option value="nivi">Classic Nivi Drape</option>
            <option value="gujarati-seedha">Gujarati Seedha Pallu</option>
            <option value="bengali-atpoure">Bengali Atpoure</option>
            <option value="maharashtrian-nauvari">Maharashtrian Nauvari</option>
            <option value="open-pallu">Open Floating Pallu</option>
          </select>

          <label className="flex items-center gap-2 rounded-sm border px-3 py-2 text-xs" style={{ borderColor: 'var(--border)', color: 'var(--text-primary)' }}>
            <input
              type="checkbox"
              checked={pinToCompare}
              onChange={(e) => setPinToCompare(e.target.checked)}
            />
            Pin to TV Compare
          </label>
        </div>

        <ConnectorSelect value={connector} onChange={setConnector} compact />
      </div>

      {/* Action Buttons */}
      <div className="mt-5 grid grid-cols-1 gap-2 sm:grid-cols-2">
        <button
          type="button"
          onClick={handlePushSelectionToTv}
          className="inline-flex items-center justify-center gap-1.5 rounded-sm border px-3 py-2.5 text-xs font-semibold uppercase tracking-wider"
          style={{ borderColor: 'var(--gold)', color: 'var(--text-primary)' }}
        >
          <Send className="h-3.5 w-3.5" />
          Preview on TV
        </button>

        <button
          type="button"
          onClick={handleTriggerTryOnOnTv}
          disabled={sending}
          className="inline-flex items-center justify-center gap-1.5 rounded-sm px-3 py-2.5 text-xs font-semibold uppercase tracking-wider disabled:opacity-55"
          style={{ backgroundColor: 'var(--accent)', color: 'var(--accent-ink)' }}
        >
          {sending ? <Loader2 className="h-3.5 w-3.5 animate-spin" /> : <Sparkles className="h-3.5 w-3.5" />}
          {t(lang, 'remoteSendTv')}
        </button>
      </div>

      <button
        type="button"
        onClick={handleWipeTv}
        disabled={!pairedCode}
        className="mt-2 flex w-full items-center justify-center gap-1.5 rounded-sm border px-3 py-2 text-xs font-medium disabled:opacity-45"
        style={{ borderColor: 'var(--border)', color: 'var(--text-secondary)' }}
      >
        <Trash2 className="h-3.5 w-3.5" />
        {t(lang, 'kioskNextCustomer')}
      </button>

      {statusMessage && (
        <p className="mt-3 text-xs font-medium" style={{ color: 'var(--gold)' }}>
          {statusMessage}
        </p>
      )}
      {error && (
        <p role="alert" className="mt-3 border px-3 py-2 text-xs" style={{ borderColor: 'var(--accent)', backgroundColor: 'var(--accent-soft)', color: 'var(--accent)' }}>
          {error}
        </p>
      )}

      <CameraModal
        open={cameraOpen}
        mode="customer"
        onClose={() => setCameraOpen(false)}
        onCapture={(dataUrl) => setCustomGuestPhoto(dataUrl)}
      />
    </div>
  );
};
