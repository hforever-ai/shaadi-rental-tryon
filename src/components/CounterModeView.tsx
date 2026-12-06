import React, { useEffect, useMemo, useRef, useState } from 'react';
import {
  Camera,
  Check,
  Loader2,
  MessageCircle,
  Scissors,
  ShieldCheck,
  Sparkles,
  Sun,
  Upload,
  Users,
} from 'lucide-react';
import type {
  AppLang,
  AppTheme,
  OutfitItem,
  SareeDrapeStyle,
  StoreConfig,
  StudioModel,
  TryOnConnectorId,
  TryOnResultRecord,
  VenueLighting,
} from '../types';
import { readAndCompressFile } from '../utils/imageTools';
import { buildDigitalParchiWhatsAppUrl, getShowroomWorldData } from '../server/pureLogic';
import { createFamilyPollApi } from '../lib/apiClient';
import { CameraModal } from './CameraModal';
import { MasterjiCardModal } from './MasterjiCardModal';

interface CounterModeViewProps {
  models: StudioModel[];
  catalog: OutfitItem[];
  theme: AppTheme;
  storeConfig: StoreConfig;
  lang: AppLang;
  onSaveLook: (look: TryOnResultRecord) => void;
  onOpenPoll: (pollId: string) => void;
}

const DRAPES: { id: SareeDrapeStyle; en: string; hi: string }[] = [
  { id: 'nivi', en: 'Classic Nivi', hi: 'क्लासिक निवी' },
  { id: 'gujarati-seedha', en: 'Gujarati Seedha', hi: 'गुजराती सीधा पल्लू' },
  { id: 'bengali-atpoure', en: 'Bengali Atpoure', hi: 'बंगाली आठपौरे' },
  { id: 'maharashtrian-nauvari', en: 'Nauvari', hi: 'नऊवारी' },
  { id: 'open-pallu', en: 'Open Pallu', hi: 'ओपन पल्लू' },
];

const LIGHTINGS: { id: VenueLighting; en: string; hi: string }[] = [
  { id: 'showroom-neutral', en: 'Showroom', hi: 'शोरूम लाइट' },
  { id: 'haldi-daylight', en: 'Haldi Sun', hi: 'हल्दी धूप' },
  { id: 'mandap-gold', en: 'Mandap Gold', hi: 'मंडप गोल्ड' },
  { id: 'reception-spotlight', en: 'Reception', hi: 'रिसेप्शन नाइट' },
];

export const CounterModeView: React.FC<CounterModeViewProps> = ({
  models,
  catalog,
  theme,
  storeConfig,
  lang,
  onSaveLook,
  onOpenPoll,
}) => {
  const boxUploadRef = useRef<HTMLInputElement | null>(null);

  const worldData = useMemo(
    () => getShowroomWorldData(theme, models, catalog),
    [theme, models, catalog],
  );

  const foldedPackets = useMemo(
    () => [
      ...worldData.outfits.filter((c) => c.garmentPhotoType !== 'standard'),
      ...worldData.outfits.filter((c) => c.garmentPhotoType === 'standard'),
    ],
    [worldData.outfits],
  );

  const quickModels = useMemo(() => worldData.models.slice(0, 6), [worldData.models]);

  const [selectedModelId, setSelectedModelId] = useState<string>(worldData.defaultModelId);
  const [selectedOutfitId, setSelectedOutfitId] = useState<string>(
    foldedPackets[0]?.id || worldData.defaultOutfitId,
  );
  const [scannedBoxPhoto, setScannedBoxPhoto] = useState<string | null>(null);
  const [uploadedPhotoKind, setUploadedPhotoKind] = useState<'folded-saree' | 'standard'>('folded-saree');
  const [counterTitle, setCounterTitle] = useState('Counter Box Saree #108');
  const [counterPrice, setCounterPrice] = useState('6500');
  const [customerPhone, setCustomerPhone] = useState('');
  const [drapeStyle, setDrapeStyle] = useState<SareeDrapeStyle>('nivi');
  const [venueLighting, setVenueLighting] = useState<VenueLighting>(worldData.defaultLighting);
  const [connector, setConnector] = useState<TryOnConnectorId>('auto');

  const [cameraOpen, setCameraOpen] = useState(false);
  const [masterjiOpen, setMasterjiOpen] = useState(false);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [result, setResult] = useState<TryOnResultRecord | null>(null);
  const [shortlist, setShortlist] = useState<TryOnResultRecord[]>([]);
  const [pollCreating, setPollCreating] = useState(false);

  useEffect(() => {
    const nextPackets = [
      ...worldData.outfits.filter((c) => c.garmentPhotoType !== 'standard'),
      ...worldData.outfits.filter((c) => c.garmentPhotoType === 'standard'),
    ];
    setSelectedModelId(worldData.defaultModelId);
    setSelectedOutfitId(nextPackets[0]?.id || worldData.defaultOutfitId);
    setVenueLighting(worldData.defaultLighting);
    setResult(null);
  }, [theme, worldData]);

  const activeModel = worldData.models.find((m) => m.id === selectedModelId) || quickModels[0];
  const activeOutfit = worldData.outfits.find((o) => o.id === selectedOutfitId) || foldedPackets[0];

  const handleBoxUpload = async (e: React.ChangeEvent<HTMLInputElement>) => {
    const file = e.target.files?.[0];
    if (!file) return;
    setError(null);
    try {
      const compressed = await readAndCompressFile(file, { maxDimension: 1200, quality: 0.85 });
      setScannedBoxPhoto(compressed);
    } catch {
      setError('Could not read folded box photo.');
    }
  };

  const handleRunCounterTryOn = async () => {
    setLoading(true);
    setError(null);
    try {
      const res = await fetch('/api/v1/tryon', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          modelId: activeModel?.id,
          customerLabel: activeModel?.name,
          outfitId: scannedBoxPhoto ? undefined : activeOutfit?.id,
          garmentImageBase64: scannedBoxPhoto || undefined,
          outfitTitle: scannedBoxPhoto ? counterTitle.trim() || 'Counter Box Saree' : activeOutfit?.title,
          garmentType: scannedBoxPhoto ? 'Saree' : activeOutfit?.garmentType,
          garmentPhotoType: scannedBoxPhoto ? uploadedPhotoKind : activeOutfit?.garmentPhotoType,
          drapeStyle,
          blouseStyle: 'matching-elbow',
          fitScope: 'full-outfit',
          venueLighting,
          connector,
        }),
      });
      const data = await res.json();
      if (!res.ok) {
        setError(data.error || 'Could not generate counter preview.');
        return;
      }
      setResult(data.result);
      onSaveLook(data.result);
      setShortlist((prev) => [data.result, ...prev.filter((r) => r.id !== data.result.id)].slice(0, 4));
    } catch {
      setError('Could not connect to try-on engine.');
    } finally {
      setLoading(false);
    }
  };

  const handleStartFamilyVoteFromCounter = async () => {
    setPollCreating(true);
    setError(null);
    try {
      const options =
        shortlist.length >= 2
          ? shortlist.map((r, i) => ({
              id: `opt_${i + 1}`,
              outfitId: r.outfitId,
              title: r.outfitTitle,
              subtitle: `${r.drapeStyle.replace(/-/g, ' ')} · ${r.modelName}`,
              price: Number(counterPrice) || activeOutfit?.buyPrice || 6500,
              imageUrl: r.resultDataUrl,
            }))
          : foldedPackets.slice(0, 3).map((item, i) => ({
              id: `opt_${i + 1}`,
              outfitId: item.id,
              title: item.title,
              subtitle: `${item.fabric} · ${item.garmentType}`,
              price: item.buyPrice,
              imageUrl: item.imageUrl,
            }));

      const poll = await createFamilyPollApi({
        title: `${storeConfig.storeName} Counter Shortlist`,
        occasion: 'Wedding & Family Selection',
        createdByLabel: `${storeConfig.storeName} Counter`,
        options,
      });
      onOpenPoll(poll.id);
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Unable to start Family Vote.');
    } finally {
      setPollCreating(false);
    }
  };

  const effectivePrice = scannedBoxPhoto ? Number(counterPrice) || 6500 : activeOutfit?.buyPrice || 6500;
  const effectiveTitle = scannedBoxPhoto ? counterTitle || 'Counter Saree' : activeOutfit?.title || 'Showroom Saree';
  const effectiveSku = scannedBoxPhoto ? 'COUNTER-BOX' : activeOutfit?.id || 'SV-110';
  const shareUrl =
    typeof window !== 'undefined'
      ? `${window.location.origin}/?tab=studio&outfit=${activeOutfit?.id || 'SV-110'}`
      : '/';

  const parchiWaUrl = buildDigitalParchiWhatsAppUrl({
    customerPhone,
    storeName: storeConfig.storeName,
    city: storeConfig.city,
    storeWhatsapp: storeConfig.whatsappNumber,
    outfitTitle: effectiveTitle,
    skuId: effectiveSku,
    price: effectivePrice,
    drapeStyle,
    shareUrl,
  });

  return (
    <div className="space-y-6">
      {/* Header */}
      <section
        className={`flex flex-wrap items-end justify-between gap-4 ${
          theme === 'wedding'
            ? 'royal-velvet-stage border p-6 sm:p-7'
            : theme === 'mirror'
              ? 'border p-6'
              : 'border-b pb-5'
        }`}
        style={{
          borderColor: theme === 'wedding' || theme === 'mirror' ? 'var(--gold)' : 'var(--border)',
          backgroundColor: theme === 'mirror' ? 'var(--bg-elevated)' : undefined,
        }}
      >
        <div className="space-y-1">
          <p
            className="text-[11px] font-semibold uppercase tracking-[0.2em]"
            style={{ color: theme === 'wedding' ? 'var(--gold-bright)' : 'var(--gold)' }}
          >
            {theme === 'wedding'
              ? lang === 'hi'
                ? 'रॉयल शादी काउंटर डेस्क · बिना साड़ी खोले दिखाएं'
                : 'ROYAL SHAADI COUNTER DESK · BRIDAL & GROOM BOXES'
              : theme === 'mirror'
                ? lang === 'hi'
                  ? 'परिवार व किड्स काउंटर · बड़े-बुज़ुर्ग और बच्चे'
                  : 'RAJWADA FAMILY COUNTER · ELDERS 50+ & KIDS'
                : lang === 'hi'
                  ? 'डेली व फॉर्मल काउंटर · शर्टिंग बॉक्स और कुर्ती थान'
                  : 'DAILY & FORMAL COUNTER · SHIRTING BOXES & KURTI THAANS'}
          </p>
          <h1
            className="font-display text-4xl font-semibold"
            style={{ color: theme === 'wedding' ? 'var(--royal-ink)' : 'var(--text-primary)' }}
          >
            {theme === 'wedding'
              ? lang === 'hi'
                ? 'शाही साड़ी और जोड़ा बॉक्स — बिना खोले ट्राई-ऑन'
                : 'Unfold Bridal Saree Boxes Live on Counter'
              : theme === 'mirror'
                ? lang === 'hi'
                  ? 'माता-पिता, दादा-दादी व बच्चों का तुरंत काउंटर प्रीव्यू'
                  : 'Family Elders & Kids Instant Counter Preview'
                : lang === 'hi'
                  ? 'शर्ट-पैंट बॉक्स और ड्रेस मटेरियल थान — 1-टैप प्रीव्यू'
                  : 'Shirting Combos, Cotton Thaans & Daily Kurtis'}
          </h1>
          <p
            className="max-w-2xl text-xs sm:text-sm"
            style={{ color: theme === 'wedding' ? 'var(--royal-muted)' : 'var(--text-secondary)' }}
          >
            {lang === 'hi'
              ? 'ग्राहक की फोटो लिए बिना उनके बॉडी-ट्विन मॉडल पर साड़ी या थान पहनाकर दिखाएं, और दुकान के नाम वाली व्हाट्सएप पर्ची भेजें।'
              : 'Built for single-phone or tablet counters: snap an unopened packet, drape on a privacy-safe Indian body twin (no customer photo needed), and send a branded WhatsApp Parchi.'}
          </p>
        </div>

        <div
          className="flex items-center gap-2 text-xs"
          style={{ color: theme === 'wedding' ? 'var(--gold-bright)' : 'var(--text-secondary)' }}
        >
          <ShieldCheck className="h-4 w-4" style={{ color: theme === 'wedding' ? 'var(--gold-bright)' : 'var(--gold)' }} />
          <span>{lang === 'hi' ? 'ग्राहक फोटो के बिना भी 100% प्राइवेट' : 'Privacy-First: No Customer Photo Required'}</span>
        </div>
      </section>

      <div className="grid grid-cols-1 gap-6 lg:grid-cols-12">
        {/* LEFT: 3-Tap Fast Shopkeeper Controls */}
        <div className="space-y-5 lg:col-span-7">
          {/* 1. Snap Folded Box or Pick Counter Stock */}
          <div className="border p-5 space-y-4" style={{ borderColor: 'var(--border)', backgroundColor: 'var(--bg-surface)' }}>
            <div className="flex flex-wrap items-center justify-between gap-2">
              <h2 className="font-display text-xl font-semibold" style={{ color: 'var(--text-primary)' }}>
                {lang === 'hi' ? '1. साड़ी / ड्रेस की फोटो अपलोड करें या स्टॉक चुनें' : '1. Upload Saree / Dress Photo or Pick Stock'}
              </h2>
              <div className="flex flex-wrap items-center gap-2">
                <button
                  type="button"
                  onClick={() => boxUploadRef.current?.click()}
                  className="inline-flex items-center gap-1.5 rounded-sm px-3 py-1.5 text-xs font-semibold uppercase tracking-wider"
                  style={{ backgroundColor: 'var(--accent)', color: 'var(--accent-ink)' }}
                >
                  <Upload className="h-3.5 w-3.5" />
                  {lang === 'hi' ? 'साड़ी / ड्रेस फोटो अपलोड' : 'Upload Saree / Dress Photo'}
                </button>
                <button
                  type="button"
                  onClick={() => setCameraOpen(true)}
                  className="inline-flex items-center gap-1.5 rounded-sm border px-3 py-1.5 text-xs font-semibold uppercase tracking-wider"
                  style={{ borderColor: 'var(--border-strong)', color: 'var(--text-primary)' }}
                >
                  <Camera className="h-3.5 w-3.5" />
                  {lang === 'hi' ? 'कैमरा से खींचें' : 'Camera Photo'}
                </button>
                <input ref={boxUploadRef} type="file" accept="image/*" onChange={handleBoxUpload} className="hidden" />
              </div>
            </div>

            {scannedBoxPhoto && (
              <div className="grid grid-cols-1 gap-3 border p-3 sm:grid-cols-12" style={{ borderColor: 'var(--gold)', backgroundColor: 'var(--gold-soft)' }}>
                <img src={scannedBoxPhoto} alt="Uploaded saree or counter garment" className="h-20 w-16 object-cover border sm:col-span-2" />
                <div className="grid grid-cols-1 gap-2 sm:col-span-8 sm:grid-cols-2">
                  <div>
                    <label htmlFor="cm-title" className="block text-[11px] font-semibold uppercase" style={{ color: 'var(--text-secondary)' }}>
                      {lang === 'hi' ? 'साड़ी / पोशाक का नाम' : 'Saree / Outfit Name'}
                    </label>
                    <input
                      id="cm-title"
                      type="text"
                      value={counterTitle}
                      onChange={(e) => setCounterTitle(e.target.value)}
                      className="mt-0.5 w-full rounded-sm border px-2.5 py-1.5 text-xs"
                      style={{ borderColor: 'var(--border)', backgroundColor: 'var(--bg-canvas)', color: 'var(--text-primary)' }}
                    />
                  </div>
                  <div>
                    <label htmlFor="cm-price" className="block text-[11px] font-semibold uppercase" style={{ color: 'var(--text-secondary)' }}>
                      Counter Price (₹)
                    </label>
                    <input
                      id="cm-price"
                      type="number"
                      value={counterPrice}
                      onChange={(e) => setCounterPrice(e.target.value)}
                      className="mt-0.5 w-full rounded-sm border px-2.5 py-1.5 font-mono-tabular text-xs"
                      style={{ borderColor: 'var(--border)', backgroundColor: 'var(--bg-canvas)', color: 'var(--text-primary)' }}
                    />
                  </div>
                  <div className="sm:col-span-2 flex flex-wrap gap-1.5 pt-1">
                    {(
                      [
                        ['folded-saree', lang === 'hi' ? 'तह की हुई साड़ी / बॉक्स' : 'Folded Saree / Box'],
                        ['standard', lang === 'hi' ? 'पूरी खुली साड़ी / मॉडल फोटो' : 'Full Saree / Dress Photo'],
                      ] as const
                    ).map(([kindId, label]) => {
                      const active = uploadedPhotoKind === kindId;
                      return (
                        <button
                          key={kindId}
                          type="button"
                          onClick={() => setUploadedPhotoKind(kindId)}
                          className="rounded-sm border px-2.5 py-1 text-[11px] font-medium"
                          style={{
                            borderColor: active ? 'var(--accent)' : 'var(--border)',
                            backgroundColor: active ? 'var(--accent-soft)' : 'var(--bg-canvas)',
                            color: active ? 'var(--accent)' : 'var(--text-primary)',
                          }}
                        >
                          {label}
                        </button>
                      );
                    })}
                  </div>
                </div>
                <div className="flex items-center justify-end sm:col-span-2">
                  <button
                    type="button"
                    onClick={() => setScannedBoxPhoto(null)}
                    className="text-xs font-semibold underline"
                    style={{ color: 'var(--accent)' }}
                  >
                    Clear
                  </button>
                </div>
              </div>
            )}

            <div className="grid grid-cols-3 gap-2.5 sm:grid-cols-6">
              {foldedPackets.slice(0, 6).map((item) => {
                const active = !scannedBoxPhoto && activeOutfit?.id === item.id;
                return (
                  <button
                    key={item.id}
                    type="button"
                    onClick={() => {
                      setScannedBoxPhoto(null);
                      setSelectedOutfitId(item.id);
                    }}
                    className="text-left focus:outline-none"
                  >
                    <div
                      className="aspect-[3/4] overflow-hidden border"
                      style={{
                        borderColor: active ? 'var(--accent)' : 'var(--border)',
                        boxShadow: active ? '0 0 0 2px var(--accent)' : 'none',
                      }}
                    >
                      <img src={item.imageUrl} alt={item.title} className="h-full w-full object-cover object-top" />
                    </div>
                    <p className="mt-1 truncate text-[11px] font-medium" style={{ color: active ? 'var(--accent)' : 'var(--text-primary)' }}>
                      {item.title}
                    </p>
                    <p className="font-mono-tabular text-[10px]" style={{ color: 'var(--text-secondary)' }}>
                      ₹{item.buyPrice.toLocaleString('en-IN')}
                    </p>
                  </button>
                );
              })}
            </div>
          </div>

          {/* 2. Privacy-Safe Body Twin Picker */}
          <div className="border p-5 space-y-3" style={{ borderColor: 'var(--border)', backgroundColor: 'var(--bg-surface)' }}>
            <h2 className="font-display text-xl font-semibold" style={{ color: 'var(--text-primary)' }}>
              {lang === 'hi' ? '2. ग्राहक जैसा भारतीय मॉडल चुनें (बिना फोटो लिए)' : '2. Pick Customer Body-Twin Model (Zero Photo Awkwardness)'}
            </h2>
            <div className="grid grid-cols-3 gap-2.5 sm:grid-cols-6">
              {quickModels.map((m) => {
                const active = activeModel?.id === m.id;
                return (
                  <button
                    key={m.id}
                    type="button"
                    onClick={() => setSelectedModelId(m.id)}
                    className="text-left focus:outline-none"
                  >
                    <div
                      className="aspect-[3/4] overflow-hidden border"
                      style={{
                        borderColor: active ? 'var(--accent)' : 'var(--border)',
                        boxShadow: active ? '0 0 0 2px var(--accent)' : 'none',
                      }}
                    >
                      <img src={m.url} alt={m.name} className="h-full w-full object-cover object-top" />
                    </div>
                    <p className="mt-1 truncate text-[11px] font-semibold" style={{ color: active ? 'var(--accent)' : 'var(--text-primary)' }}>
                      {lang === 'hi' ? m.nameHi : m.name}
                    </p>
                    <p className="truncate text-[10px]" style={{ color: 'var(--text-secondary)' }}>
                      {m.size} · {m.ageGroup}
                    </p>
                  </button>
                );
              })}
            </div>
          </div>

          {/* 3. Drape + Venue Lighting + Generate */}
          <div className="border p-5 space-y-4" style={{ borderColor: 'var(--border)', backgroundColor: 'var(--bg-surface)' }}>
            <div className="grid grid-cols-1 gap-4 sm:grid-cols-2">
              <div>
                <p className="text-xs font-semibold uppercase tracking-wider" style={{ color: 'var(--text-secondary)' }}>
                  {lang === 'hi' ? 'साड़ी ड्रेप स्टाइल' : 'Regional Drape Style'}
                </p>
                <div className="mt-2 flex flex-wrap gap-1.5">
                  {DRAPES.map((d) => (
                    <button
                      key={d.id}
                      type="button"
                      onClick={() => setDrapeStyle(d.id)}
                      className="rounded-sm border px-2.5 py-1.5 text-xs font-medium"
                      style={{
                        borderColor: drapeStyle === d.id ? 'var(--accent)' : 'var(--border)',
                        backgroundColor: drapeStyle === d.id ? 'var(--accent-soft)' : 'transparent',
                        color: drapeStyle === d.id ? 'var(--accent)' : 'var(--text-primary)',
                      }}
                    >
                      {lang === 'hi' ? d.hi : d.en}
                    </button>
                  ))}
                </div>
              </div>

              <div>
                <p className="flex items-center gap-1.5 text-xs font-semibold uppercase tracking-wider" style={{ color: 'var(--text-secondary)' }}>
                  <Sun className="h-3.5 w-3.5" style={{ color: 'var(--gold)' }} />
                  {lang === 'hi' ? 'वेन्यू लाइटिंग चुनें' : 'Venue Lighting Preview'}
                </p>
                <div className="mt-2 grid grid-cols-2 gap-1.5">
                  {LIGHTINGS.map((l) => (
                    <button
                      key={l.id}
                      type="button"
                      onClick={() => setVenueLighting(l.id)}
                      className="rounded-sm border px-2.5 py-1.5 text-xs font-medium"
                      style={{
                        borderColor: venueLighting === l.id ? 'var(--accent)' : 'var(--border)',
                        backgroundColor: venueLighting === l.id ? 'var(--accent-soft)' : 'transparent',
                        color: venueLighting === l.id ? 'var(--accent)' : 'var(--text-primary)',
                      }}
                    >
                      {lang === 'hi' ? l.hi : l.en}
                    </button>
                  ))}
                </div>
              </div>
            </div>

            {error && (
              <p role="alert" className="border px-3 py-2 text-xs" style={{ borderColor: 'var(--accent)', backgroundColor: 'var(--accent-soft)', color: 'var(--accent)' }}>
                {error}
              </p>
            )}

            <button
              type="button"
              onClick={handleRunCounterTryOn}
              disabled={loading}
              className="flex w-full items-center justify-center gap-2 rounded-sm px-6 py-3.5 text-sm font-semibold uppercase tracking-wider disabled:opacity-55"
              style={{ backgroundColor: 'var(--accent)', color: 'var(--accent-ink)' }}
            >
              {loading ? <Loader2 className="h-4 w-4 animate-spin" /> : <Sparkles className="h-4 w-4" />}
              {loading
                ? lang === 'hi'
                  ? 'लाइव प्रीव्यू बन रहा है...'
                  : 'Unfolding & Draping...'
                : lang === 'hi'
                  ? 'अभी पहनाकर दिखाएं'
                  : 'Generate Instant Counter Preview'}
            </button>
          </div>
        </div>

        {/* RIGHT: Live Preview + Digital WhatsApp Parchi + Masterji + Family Vote */}
        <div className="lg:col-span-5 space-y-5">
          <div className="border p-5 space-y-4" style={{ borderColor: 'var(--border)', backgroundColor: 'var(--bg-surface)' }}>
            <div className="flex items-center justify-between">
              <p className="text-[11px] font-semibold uppercase tracking-[0.16em]" style={{ color: 'var(--gold)' }}>
                {lang === 'hi' ? 'ग्राहक प्रीव्यू और डिजिटल पर्ची' : 'LIVE COUNTER PREVIEW & DIGITAL PARCHI'}
              </p>
              <span className="font-mono-tabular text-xs font-semibold" style={{ color: 'var(--accent)' }}>
                ₹{effectivePrice.toLocaleString('en-IN')}
              </span>
            </div>

            {result ? (
              <div className="aspect-[3/4] w-full overflow-hidden border bg-[var(--bg-subtle)]" style={{ borderColor: 'var(--border)' }}>
                <img src={result.resultDataUrl} alt={result.outfitTitle} className="h-full w-full object-cover object-top" />
              </div>
            ) : (
              <div className="grid grid-cols-2 gap-3">
                <div className="aspect-[3/4] overflow-hidden border bg-[var(--bg-subtle)]" style={{ borderColor: 'var(--border)' }}>
                  <img src={activeModel?.url} alt={activeModel?.name} className="h-full w-full object-cover object-top" />
                </div>
                <div className="aspect-[3/4] overflow-hidden border bg-[var(--bg-subtle)]" style={{ borderColor: 'var(--border)' }}>
                  <img src={scannedBoxPhoto || activeOutfit?.imageUrl} alt={effectiveTitle} className="h-full w-full object-cover object-top" />
                </div>
              </div>
            )}

            {/* Customer WhatsApp Digital Parchi Box */}
            {result ? (
              <div className="space-y-3 border-t pt-4" style={{ borderColor: 'var(--border)' }}>
                <div>
                  <label htmlFor="cm-cust-wa" className="block text-xs font-semibold uppercase tracking-wider" style={{ color: 'var(--text-secondary)' }}>
                    {lang === 'hi' ? 'ग्राहक का व्हाट्सएप नंबर (वैकल्पिक)' : 'Customer WhatsApp Number (Optional)'}
                  </label>
                  <input
                    id="cm-cust-wa"
                    type="tel"
                    value={customerPhone}
                    onChange={(e) => setCustomerPhone(e.target.value)}
                    placeholder="919876543210"
                    className="mt-1 w-full rounded-sm border px-3 py-2 font-mono-tabular text-sm"
                    style={{ borderColor: 'var(--border)', backgroundColor: 'var(--bg-canvas)', color: 'var(--text-primary)' }}
                  />
                </div>

                <div className="grid grid-cols-1 gap-2 sm:grid-cols-2">
                  <a
                    href={parchiWaUrl}
                    target="_blank"
                    rel="noopener noreferrer"
                    className="inline-flex items-center justify-center gap-1.5 rounded-sm px-4 py-2.5 text-xs font-semibold uppercase tracking-wider"
                    style={{ backgroundColor: 'var(--accent)', color: 'var(--accent-ink)' }}
                  >
                    <MessageCircle className="h-3.5 w-3.5" />
                    {lang === 'hi' ? 'व्हाट्सएप पर्ची भेजें' : 'Send WhatsApp Parchi'}
                  </a>

                  <button
                    type="button"
                    onClick={() => setMasterjiOpen(true)}
                    className="inline-flex items-center justify-center gap-1.5 rounded-sm border px-4 py-2.5 text-xs font-semibold uppercase tracking-wider"
                    style={{ borderColor: 'var(--border-strong)', color: 'var(--text-primary)' }}
                  >
                    <Scissors className="h-3.5 w-3.5" />
                    {lang === 'hi' ? 'मास्टरजी स्लिप' : 'Masterji Slip'}
                  </button>
                </div>

                <button
                  type="button"
                  onClick={() => void handleStartFamilyVoteFromCounter()}
                  disabled={pollCreating}
                  className="flex w-full items-center justify-center gap-1.5 rounded-sm border px-4 py-2.5 text-xs font-semibold uppercase tracking-wider disabled:opacity-50"
                  style={{ borderColor: 'var(--gold)', color: 'var(--text-primary)' }}
                >
                  <Users className="h-3.5 w-3.5" style={{ color: 'var(--gold)' }} />
                  {pollCreating
                    ? lang === 'hi'
                      ? 'परिवार वोट बन रहा है...'
                      : 'Creating Family Vote...'
                    : shortlist.length >= 2
                      ? lang === 'hi'
                        ? `परिवार वोट शुरू करें (${shortlist.length} लुक)`
                        : `Start Family Vote (${shortlist.length} Tried Looks)`
                      : lang === 'hi'
                        ? 'काउंटर स्टॉक से परिवार वोट शुरू करें'
                        : 'Start Family Vote Poll from Counter Stock'}
                </button>

                {shortlist.length > 0 && (
                  <p className="flex items-center gap-1.5 text-[11px]" style={{ color: 'var(--text-muted)' }}>
                    <Check className="h-3.5 w-3.5" style={{ color: 'var(--gold)' }} />
                    {shortlist.length} counter preview{shortlist.length > 1 ? 's' : ''} ready for Family Vote comparison.
                  </p>
                )}
              </div>
            ) : (
              <p className="border-t pt-3 text-xs leading-relaxed" style={{ borderColor: 'var(--border)', color: 'var(--text-secondary)' }}>
                {lang === 'hi'
                  ? 'ग्राहक को ड्रेप दिखाने और WhatsApp पर्ची भेजने के लिए बाईं ओर "अभी पहनाकर दिखाएं" दबाएँ।'
                  : 'First tap "Generate Instant Counter Preview" on the left to drape this saree onto the selected body-twin model.'}
              </p>
            )}
          </div>
        </div>
      </div>

      <CameraModal
        open={cameraOpen}
        mode="garment"
        onClose={() => setCameraOpen(false)}
        onCapture={(dataUrl) => setScannedBoxPhoto(dataUrl)}
      />

      <MasterjiCardModal
        open={masterjiOpen}
        onClose={() => setMasterjiOpen(false)}
        outfit={
          scannedBoxPhoto
            ? {
                ...(activeOutfit || catalog[0]),
                id: 'COUNTER-BOX',
                title: counterTitle || 'Counter Box Saree',
                imageUrl: scannedBoxPhoto,
                buyPrice: Number(counterPrice) || 6500,
              }
            : activeOutfit || null
        }
        drapeStyle={drapeStyle}
        storeConfig={storeConfig}
      />
    </div>
  );
};
