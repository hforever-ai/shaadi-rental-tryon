import React, { useEffect, useMemo, useRef, useState } from 'react';
import {
  Bookmark,
  Camera,
  ChevronDown,
  ChevronUp,
  Columns2,
  Download,
  Loader2,
  MessageCircle,
  QrCode,
  Scissors,
  ShieldCheck,
  Sparkles,
  Sun,
  Trash2,
  Upload,
  Users,
  Wand2,
} from 'lucide-react';
import type {
  AppLang,
  AppTheme,
  BlouseStyle,
  FitScope,
  GarmentPhotoType,
  OutfitItem,
  SareeDrapeStyle,
  StoreConfig,
  StudioModel,
  TryOnConnectorId,
  TryOnResultRecord,
  VenueLighting,
} from '../types';
import { t } from '../i18n/translations';
import { CompareSlider } from './CompareSlider';
import { CameraModal } from './CameraModal';
import { MasterjiCardModal } from './MasterjiCardModal';
import { applyShowroomWatermark, readAndCompressFile } from '../utils/imageTools';
import { buildWhatsAppShareUrl, getShowroomWorldData } from '../server/pureLogic';
import { createFamilyPollApi } from '../lib/apiClient';

interface StudioViewProps {
  models: StudioModel[];
  catalog: OutfitItem[];
  selectedModelId: string;
  onSelectModelId: (id: string) => void;
  customGuestPhoto: string | null;
  onSetCustomGuestPhoto: (dataUrl: string | null) => void;
  selectedOutfitId: string;
  onSelectOutfitId: (id: string) => void;
  customGarmentPhoto: string | null;
  onSetCustomGarmentPhoto: (dataUrl: string | null) => void;
  onAddCustomSku: (item: OutfitItem) => void;
  savedLooks: TryOnResultRecord[];
  onSaveLook: (look: TryOnResultRecord) => void;
  theme: AppTheme;
  lang: AppLang;
  geminiConfigured: boolean;
  storeConfig: StoreConfig;
  onOpenPoll: (pollId: string) => void;
}

const DRAPE_OPTIONS: { id: SareeDrapeStyle; label: string; labelHi: string }[] = [
  { id: 'nivi', label: 'Classic Nivi', labelHi: 'क्लासिक निवी' },
  { id: 'gujarati-seedha', label: 'Gujarati Seedha Pallu', labelHi: 'गुजराती सीधा पल्लू' },
  { id: 'bengali-atpoure', label: 'Bengali Atpoure', labelHi: 'बंगाली आठपौरे' },
  { id: 'maharashtrian-nauvari', label: 'Nauvari', labelHi: 'नऊवारी' },
  { id: 'open-pallu', label: 'Open Floating Pallu', labelHi: 'ओपन पल्लू' },
];

const BLOUSE_OPTIONS: { id: BlouseStyle; label: string; labelHi: string }[] = [
  { id: 'matching-elbow', label: 'Matching Elbow Sleeve', labelHi: 'मैचिंग कोहनी बाजू ब्लाउज़' },
  { id: 'contrast-zari', label: 'Contrast Zari Brocade', labelHi: 'कंट्रास्ट ज़री ब्रोकेड ब्लाउज़' },
  { id: 'sleeveless-modern', label: 'Modern Sleeveless', labelHi: 'मॉडर्न स्लीवलेस ब्लाउज़' },
  { id: 'high-neck-bridal', label: 'High-Neck Bridal', labelHi: 'हाई-नेक ब्राइडल ब्लाउज़' },
];

const VENUE_LIGHTING_OPTIONS: { id: VenueLighting; label: string; labelHi: string }[] = [
  { id: 'showroom-neutral', label: 'Showroom', labelHi: 'शोरूम लाइट' },
  { id: 'haldi-daylight', label: 'Haldi Sun', labelHi: 'हल्दी धूप' },
  { id: 'mandap-gold', label: 'Mandap Gold', labelHi: 'मंडप गोल्ड' },
  { id: 'reception-spotlight', label: 'Reception Night', labelHi: 'रिसेप्शन नाइट' },
];

type UploadedGarmentKind =
  | 'saree-draped'
  | 'saree-folded'
  | 'lehenga-dress'
  | 'kurta-sherwani'
  | 'unstitched-suit';

const UPLOADED_GARMENT_KINDS: {
  id: UploadedGarmentKind;
  label: string;
  labelHi: string;
  garmentType: string;
  garmentPhotoType: GarmentPhotoType;
  titleFallback: string;
}[] = [
  {
    id: 'saree-draped',
    label: 'Saree Photo (Model / Open)',
    labelHi: 'साड़ी फोटो (मॉडल / खुली हुई)',
    garmentType: 'Saree',
    garmentPhotoType: 'standard',
    titleFallback: 'Uploaded Saree Photo',
  },
  {
    id: 'saree-folded',
    label: 'Folded Saree / Shop Box',
    labelHi: 'तह की हुई साड़ी / बॉक्स',
    garmentType: 'Saree',
    garmentPhotoType: 'folded-saree',
    titleFallback: 'Folded Counter Saree',
  },
  {
    id: 'lehenga-dress',
    label: 'Lehenga / Gown / Anarkali',
    labelHi: 'लहंगा / गाउन / अनारकली',
    garmentType: 'Lehenga',
    garmentPhotoType: 'standard',
    titleFallback: 'Uploaded Lehenga / Gown',
  },
  {
    id: 'kurta-sherwani',
    label: 'Kurti / Suit / Sherwani',
    labelHi: 'कुर्ती / सूट / शेरवानी',
    garmentType: 'Kurta Set',
    garmentPhotoType: 'standard',
    titleFallback: 'Uploaded Kurta / Sherwani',
  },
  {
    id: 'unstitched-suit',
    label: 'Unstitched Suit Cloth',
    labelHi: 'अनस्टिच्ड सूट थान',
    garmentType: 'Salwar Suit',
    garmentPhotoType: 'folded-salwar',
    titleFallback: 'Uploaded Unstitched Suit',
  },
];

export const StudioView: React.FC<StudioViewProps> = ({
  models,
  catalog,
  selectedModelId,
  onSelectModelId,
  customGuestPhoto,
  onSetCustomGuestPhoto,
  selectedOutfitId,
  onSelectOutfitId,
  customGarmentPhoto,
  onSetCustomGarmentPhoto,
  onAddCustomSku,
  savedLooks,
  onSaveLook,
  theme,
  lang,
  geminiConfigured,
  storeConfig,
  onOpenPoll,
}) => {
  const guestUploadRef = useRef<HTMLInputElement | null>(null);
  const garmentUploadRef = useRef<HTMLInputElement | null>(null);
  const mirrorStageRef = useRef<HTMLDivElement | null>(null);

  const [modelSubFilter, setModelSubFilter] = useState<string>('all');
  const [garmentFilter, setGarmentFilter] = useState<string>('all');
  const [drapeStyle, setDrapeStyle] = useState<SareeDrapeStyle>('nivi');
  const [blouseStyle, setBlouseStyle] = useState<BlouseStyle>('matching-elbow');
  const [fitScope, setFitScope] = useState<FitScope>('full-outfit');
  const [connector, setConnector] = useState<TryOnConnectorId>('auto');
  const [venueLighting, setVenueLighting] = useState<VenueLighting>(() =>
    theme === 'general' ? 'showroom-neutral' : theme === 'mirror' ? 'haldi-daylight' : 'mandap-gold',
  );
  const [unstitchedStyle, setUnstitchedStyle] = useState('Straight Salwar Kameez with Dupatta');

  const [personSourceTab, setPersonSourceTab] = useState<'model' | 'self'>(() =>
    customGuestPhoto ? 'self' : 'model',
  );
  const [garmentSourceTab, setGarmentSourceTab] = useState<'catalog' | 'upload'>(() =>
    customGarmentPhoto ? 'upload' : 'catalog',
  );
  const [uploadedGarmentKind, setUploadedGarmentKind] = useState<UploadedGarmentKind>('saree-draped');
  const [showStylingOptions, setShowStylingOptions] = useState(false);

  const [cameraMode, setCameraMode] = useState<'customer' | 'garment' | null>(null);
  const [masterjiOpen, setMasterjiOpen] = useState(false);
  const [creatingPoll, setCreatingPoll] = useState(false);
  const [uploadConsentGranted, setUploadConsentGranted] = useState(true);

  const [loadingTryOn, setLoadingTryOn] = useState(false);
  const [tryOnError, setTryOnError] = useState<string | null>(null);
  const [guardrailWarnings, setGuardrailWarnings] = useState<string[]>([]);
  const [activeResult, setActiveResult] = useState<TryOnResultRecord | null>(null);
  const [viewMode, setViewMode] = useState<'single' | 'slider' | 'compare'>('slider');
  const [comparePins, setComparePins] = useState<TryOnResultRecord[]>([]);

  const [stylistLoading, setStylistLoading] = useState(false);
  const [stylistAdvice, setStylistAdvice] = useState<string | null>(null);
  const [stylistError, setStylistError] = useState<string | null>(null);

  const [shareQrUrl, setShareQrUrl] = useState<string | null>(null);
  const [shareTargetUrl, setShareTargetUrl] = useState<string>('');

  const worldData = useMemo(
    () => getShowroomWorldData(theme, models, catalog, selectedOutfitId),
    [theme, models, catalog, selectedOutfitId],
  );

  useEffect(() => {
    setModelSubFilter('all');
    setGarmentFilter('all');
    setActiveResult(null);
    setStylistAdvice(null);
    setTryOnError(null);
    setVenueLighting(
      theme === 'general' ? 'showroom-neutral' : theme === 'mirror' ? 'haldi-daylight' : 'mandap-gold',
    );
  }, [theme]);

  useEffect(() => {
    if (customGuestPhoto) setPersonSourceTab('self');
  }, [customGuestPhoto]);

  useEffect(() => {
    if (customGarmentPhoto) setGarmentSourceTab('upload');
  }, [customGarmentPhoto]);

  const allOrderedModels = useMemo(() => {
    const primaryIds = new Set(worldData.models.map((m) => m.id));
    return [...worldData.models, ...models.filter((m) => !primaryIds.has(m.id))];
  }, [worldData.models, models]);

  const allOrderedOutfits = useMemo(() => {
    const primaryIds = new Set(worldData.outfits.map((o) => o.id));
    return [...worldData.outfits, ...catalog.filter((o) => !primaryIds.has(o.id))];
  }, [worldData.outfits, catalog]);

  const activeModel = useMemo(
    () => allOrderedModels.find((m) => m.id === selectedModelId) ?? allOrderedModels[0] ?? models[0],
    [allOrderedModels, models, selectedModelId],
  );

  const activeOutfit = useMemo(
    () => allOrderedOutfits.find((o) => o.id === selectedOutfitId) ?? allOrderedOutfits[0] ?? catalog[0],
    [allOrderedOutfits, catalog, selectedOutfitId],
  );

  const modelSubTabs = useMemo(
    () => [
      { id: 'all', label: lang === 'hi' ? `सभी (${allOrderedModels.length})` : `All (${allOrderedModels.length})` },
      { id: 'women', label: lang === 'hi' ? 'महिलाएं' : 'Women' },
      { id: 'men', label: lang === 'hi' ? 'पुरुष' : 'Men' },
      { id: 'seniors', label: lang === 'hi' ? '50+ बुज़ुर्ग' : '50+ Elders' },
      { id: 'kids', label: lang === 'hi' ? 'बच्चे' : 'Kids' },
    ],
    [lang, allOrderedModels.length],
  );

  const filteredModels = useMemo(() => {
    return allOrderedModels.filter((m) => {
      if (modelSubFilter === 'all') return true;
      if (modelSubFilter === 'women') return m.gender === 'Women' && m.modelArea !== 'Kids' && m.modelArea !== '50+ & Seniors';
      if (modelSubFilter === 'men') return m.gender === 'Men' && m.modelArea !== 'Kids' && m.modelArea !== '50+ & Seniors';
      if (modelSubFilter === 'seniors') return m.modelArea === '50+ & Seniors';
      if (modelSubFilter === 'kids') return m.modelArea === 'Kids';
      return true;
    });
  }, [allOrderedModels, modelSubFilter]);

  const garmentSubTabs = useMemo(
    () => [
      { id: 'all', label: lang === 'hi' ? 'इस विभाग के' : 'Featured' },
      { id: 'Saree', label: lang === 'hi' ? 'साड़ियाँ' : 'Sarees' },
      { id: 'Counter', label: lang === 'hi' ? 'तह की हुई साड़ी / थान' : 'Folded Boxes' },
      { id: 'Lehenga', label: lang === 'hi' ? 'लहंगे, सूट व कुर्ती' : 'Lehengas & Suits' },
      { id: 'MenWear', label: lang === 'hi' ? 'पुरुष परिधान' : "Men's Wear" },
      { id: 'Kids', label: lang === 'hi' ? 'बच्चों के कपड़े' : 'Kids' },
    ],
    [lang],
  );

  const filteredOutfits = useMemo(() => {
    if (garmentFilter === 'all') return worldData.outfits;
    return allOrderedOutfits.filter((item) => {
      if (garmentFilter === 'Saree') return item.garmentType === 'Saree';
      if (garmentFilter === 'Counter') return item.garmentPhotoType !== 'standard';
      if (garmentFilter === 'Lehenga') {
        return ['Lehenga', 'Gown', 'Anarkali', 'Salwar Suit', 'Daily Kurti'].includes(item.garmentType);
      }
      if (garmentFilter === 'MenWear') return item.gender === 'Men' && !item.garmentType.includes('Kids');
      if (garmentFilter === 'Kids') return item.garmentType.includes('Kids');
      return true;
    });
  }, [worldData.outfits, allOrderedOutfits, garmentFilter]);

  const uploadedKindMeta = useMemo(
    () => UPLOADED_GARMENT_KINDS.find((k) => k.id === uploadedGarmentKind) ?? UPLOADED_GARMENT_KINDS[0],
    [uploadedGarmentKind],
  );

  const isSareeSelected = customGarmentPhoto
    ? uploadedKindMeta.garmentType === 'Saree'
    : activeOutfit?.garmentType.toLowerCase().includes('saree') ||
      activeOutfit?.garmentPhotoType === 'folded-saree';

  const isUnstitchedSalwar = customGarmentPhoto
    ? uploadedKindMeta.garmentPhotoType === 'folded-salwar'
    : activeOutfit?.garmentPhotoType === 'folded-salwar';

  const currentGuestPreview = customGuestPhoto || activeModel?.url || '';
  const currentGarmentPreview = customGarmentPhoto || activeOutfit?.imageUrl || '';

  const handleCompressedFileUpload = async (file: File, onReady: (dataUrl: string) => void) => {
    try {
      const compressed = await readAndCompressFile(file, { maxDimension: 1280, quality: 0.85 });
      onReady(compressed);
    } catch {
      setTryOnError('Could not read the uploaded photo. Please try a JPG or PNG image.');
    }
  };

  const handleTriggerGuestUpload = () => {
    if (!uploadConsentGranted) {
      setTryOnError(
        lang === 'hi'
          ? 'कृपया अपनी फोटो अपलोड करने से पहले DPDP प्राइवेसी सहमति बॉक्स को टिक करें।'
          : 'Please tick the DPDP privacy assurance checkbox before uploading your photo.',
      );
      return;
    }
    setTryOnError(null);
    guestUploadRef.current?.click();
  };

  const handleRunTryOn = async () => {
    setLoadingTryOn(true);
    setTryOnError(null);
    setGuardrailWarnings([]);
    setStylistAdvice(null);

    if (typeof window !== 'undefined' && window.innerWidth < 1024) {
      mirrorStageRef.current?.scrollIntoView({ behavior: 'smooth', block: 'start' });
    }

    try {
      const response = await fetch('/api/v1/tryon', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          modelId: customGuestPhoto ? undefined : activeModel?.id,
          customerImageBase64: customGuestPhoto || undefined,
          customerLabel: customGuestPhoto ? 'Showroom Guest' : activeModel?.name,
          outfitId: customGarmentPhoto ? undefined : activeOutfit?.id,
          garmentImageBase64: customGarmentPhoto || undefined,
          outfitTitle: customGarmentPhoto ? uploadedKindMeta.titleFallback : activeOutfit?.title,
          garmentType: customGarmentPhoto ? uploadedKindMeta.garmentType : activeOutfit?.garmentType,
          garmentPhotoType: customGarmentPhoto
            ? uploadedKindMeta.garmentPhotoType
            : activeOutfit?.garmentPhotoType,
          drapeStyle,
          blouseStyle,
          fitScope,
          venueLighting,
          unstitchedStyle,
          connector,
        }),
      });
      const data = await response.json();
      if (!response.ok) {
        setTryOnError(data.error || 'Virtual try-on could not be completed.');
        return;
      }
      setActiveResult(data.result);
      setViewMode('slider');
      if (data.guardrail?.warnings?.length) {
        setGuardrailWarnings(data.guardrail.warnings);
      }
    } catch {
      setTryOnError('Could not reach the try-on server. Please check your connection and retry.');
    } finally {
      setLoadingTryOn(false);
    }
  };

  const handleStartFamilyVote = async () => {
    setCreatingPoll(true);
    setTryOnError(null);
    try {
      const options =
        comparePins.length >= 2
          ? comparePins.slice(0, 4).map((pin, idx) => ({
              id: `opt-${idx + 1}`,
              outfitId: pin.outfitId,
              title: pin.outfitTitle,
              subtitle: `${pin.drapeStyle.replace(/-/g, ' ')} drape`,
              price: catalog.find((c) => c.id === pin.outfitId)?.buyPrice ?? 0,
              imageUrl: pin.resultDataUrl,
            }))
          : savedLooks.length >= 2
            ? savedLooks.slice(0, 4).map((look, idx) => ({
                id: `opt-${idx + 1}`,
                outfitId: look.outfitId,
                title: look.outfitTitle,
                subtitle: `${look.drapeStyle.replace(/-/g, ' ')} drape`,
                price: catalog.find((c) => c.id === look.outfitId)?.buyPrice ?? 0,
                imageUrl: look.resultDataUrl,
              }))
            : [
                ...(activeResult
                  ? [
                      {
                        id: 'opt-1',
                        outfitId: activeResult.outfitId,
                        title: activeResult.outfitTitle,
                        subtitle: `${activeResult.drapeStyle.replace(/-/g, ' ')} drape`,
                        price: activeOutfit?.buyPrice ?? 0,
                        imageUrl: activeResult.resultDataUrl,
                      },
                    ]
                  : activeOutfit
                    ? [
                        {
                          id: 'opt-1',
                          outfitId: activeOutfit.id,
                          title: activeOutfit.title,
                          subtitle: isSareeSelected ? `${drapeStyle.replace(/-/g, ' ')} drape` : activeOutfit.garmentType,
                          price: activeOutfit.buyPrice,
                          imageUrl: customGarmentPhoto || activeOutfit.imageUrl,
                        },
                      ]
                    : []),
                ...catalog
                  .filter((o) => o.id !== activeOutfit?.id)
                  .slice(0, 2)
                  .map((o, idx) => ({
                    id: `opt-${idx + 2}`,
                    outfitId: o.id,
                    title: o.title,
                    subtitle: `${o.garmentType} · ${o.fabric}`,
                    price: o.buyPrice,
                    imageUrl: o.imageUrl,
                  })),
              ];

      const poll = await createFamilyPollApi({
        title: `${storeConfig.storeName} — Family Outfit Shortlist`,
        occasion: activeOutfit?.occasion || 'Wedding & Festive',
        createdByLabel: customGuestPhoto ? 'Showroom Guest' : activeModel?.name || 'Showroom Shopper',
        options,
      });
      onOpenPoll(poll.id);
    } catch (err) {
      setTryOnError(err instanceof Error ? err.message : 'Could not create Family Vote poll.');
    } finally {
      setCreatingPoll(false);
    }
  };

  const handleAskStylist = async () => {
    setStylistLoading(true);
    setStylistError(null);
    try {
      const res = await fetch('/api/v1/stylist', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          outfitTitle: customGarmentPhoto ? 'Counter Saree' : activeOutfit?.title,
          garmentType: customGarmentPhoto ? 'Saree' : activeOutfit?.garmentType,
          occasion: activeOutfit?.occasion || 'Wedding & Festive',
          modelSummary: customGuestPhoto
            ? 'Showroom Guest'
            : `${activeModel?.name} (${activeModel?.bodyType}, ${activeModel?.complexionLabel})`,
          drapeStyle,
          lang,
        }),
      });
      const data = await res.json();
      if (!res.ok) {
        setStylistError(data.error || 'Stylist unavailable right now.');
        return;
      }
      setStylistAdvice(data.advice);
    } catch {
      setStylistError('Unable to reach stylist service.');
    } finally {
      setStylistLoading(false);
    }
  };

  const handlePinCompare = () => {
    if (!activeResult) return;
    setComparePins((prev) => {
      if (prev.some((item) => item.id === activeResult.id)) return prev;
      return [activeResult, ...prev].slice(0, 3);
    });
    setViewMode('compare');
  };

  const handleDownload = async () => {
    if (!activeResult) return;
    const watermarked = await applyShowroomWatermark(
      activeResult.resultDataUrl,
      storeConfig.watermarkText || storeConfig.storeName,
      activeResult.outfitTitle,
    );
    const link = document.createElement('a');
    link.href = watermarked;
    link.download = `${storeConfig.storeName.toLowerCase().replace(/[^a-z0-9]+/g, '-')}-${activeResult.outfitId || 'look'}.jpg`;
    link.click();
  };

  const handleOpenShareQr = async () => {
    const shareTarget = `${window.location.origin}/?tab=studio&outfit=${activeOutfit?.id || 'SV-110'}`;
    setShareTargetUrl(shareTarget);
    try {
      const res = await fetch(`/api/v1/qr?text=${encodeURIComponent(shareTarget)}`);
      const data = await res.json();
      if (data.dataUrl) setShareQrUrl(data.dataUrl);
    } catch {
      // ignore
    }
  };

  const isSaved = Boolean(activeResult && savedLooks.some((l) => l.id === activeResult.id));

  return (
    <div className="space-y-5">
      {/* Ultra-Clean 1-Line Showroom Header so Step 1 starts immediately above the fold */}
      <section
        className={`flex flex-wrap items-center justify-between gap-2 border px-4 py-3 ${
          theme === 'wedding' ? 'royal-velvet-stage' : ''
        }`}
        style={{
          borderColor: theme === 'wedding' ? 'var(--gold)' : 'var(--border)',
          backgroundColor: theme === 'wedding' ? undefined : 'var(--bg-surface)',
        }}
      >
        <div className="min-w-0">
          <h1
            className="font-display text-2xl font-semibold leading-tight sm:text-3xl"
            style={{ color: theme === 'wedding' ? 'var(--royal-ink)' : 'var(--text-primary)' }}
          >
            {theme === 'wedding'
              ? lang === 'hi'
                ? 'रॉयल शादी वर्चुअल मिरर'
                : 'Royal Shaadi Virtual Fitting'
              : theme === 'mirror'
                ? lang === 'hi'
                  ? 'परिवार व किड्स वर्चुअल मिरर'
                  : 'Family & Kids Virtual Fitting'
                : lang === 'hi'
                  ? 'डेली व फॉर्मल ट्राई-ऑन'
                  : 'Daily & Formal Try-On'}
          </h1>
        </div>
        <p
          className="text-xs font-medium"
          style={{ color: theme === 'wedding' ? 'var(--gold-bright)' : 'var(--text-secondary)' }}
        >
          {lang === 'hi'
            ? '1. फोटो चुनें → 2. साड़ी / ड्रेस चुनें → 3. पहनकर देखें'
            : '1. Pick Photo → 2. Pick Saree / Dress → 3. See Look'}
        </p>
      </section>

      {/* Main 2-Column Fitting Atelier */}
      <div className="grid grid-cols-1 gap-8 lg:grid-cols-12 lg:items-start">
        {/* LEFT COLUMN (5 cols): Customer Model + Garment + Indian Drape Controls */}
        <div className="space-y-6 lg:col-span-5">
          {/* STEP 1: My Own Photo or Authentic Indian Full-Body Models */}
          <section
            className="border p-5"
            style={{
              backgroundColor: 'var(--bg-surface)',
              borderColor: 'var(--border)',
              boxShadow: 'var(--shadow-card)',
            }}
          >
            <div className="space-y-3">
              <h2 className="font-display text-xl font-semibold" style={{ color: 'var(--text-primary)' }}>
                {t(lang, 'step1Title')}
              </h2>

              {/* Prominent 2-Tab Mode Switcher: Model vs My Own Photo */}
              <div
                className="grid grid-cols-2 gap-2 rounded-sm p-1 border"
                style={{ borderColor: 'var(--border)', backgroundColor: 'var(--bg-elevated)' }}
                role="tablist"
                aria-label={lang === 'hi' ? 'अपनी फोटो या मॉडल चुनें' : 'Choose your photo or an Indian model'}
              >
                <button
                  type="button"
                  role="tab"
                  aria-selected={personSourceTab === 'self'}
                  onClick={() => setPersonSourceTab('self')}
                  className="flex items-center justify-center gap-1.5 rounded-sm px-3 py-2 text-xs font-semibold transition-colors"
                  style={{
                    backgroundColor: personSourceTab === 'self' ? 'var(--accent)' : 'transparent',
                    color: personSourceTab === 'self' ? 'var(--accent-ink)' : 'var(--text-primary)',
                  }}
                >
                  <Upload className="h-3.5 w-3.5 shrink-0" />
                  <span>{lang === 'hi' ? 'मेरी खुद की फोटो' : 'My Own Photo'}</span>
                </button>
                <button
                  type="button"
                  role="tab"
                  aria-selected={personSourceTab === 'model'}
                  onClick={() => setPersonSourceTab('model')}
                  className="flex items-center justify-center gap-1.5 rounded-sm px-3 py-2 text-xs font-semibold transition-colors"
                  style={{
                    backgroundColor: personSourceTab === 'model' ? 'var(--accent)' : 'transparent',
                    color: personSourceTab === 'model' ? 'var(--accent-ink)' : 'var(--text-primary)',
                  }}
                >
                  <Users className="h-3.5 w-3.5 shrink-0" />
                  <span>{lang === 'hi' ? `भारतीय मॉडल (${allOrderedModels.length})` : `Indian Models (${allOrderedModels.length})`}</span>
                </button>
              </div>
            </div>

            <input
              ref={guestUploadRef}
              type="file"
              accept="image/*"
              onChange={(e) => {
                const file = e.target.files?.[0];
                e.target.value = '';
                if (file) {
                  void handleCompressedFileUpload(file, (url) => {
                    onSetCustomGuestPhoto(url);
                    setPersonSourceTab('self');
                  });
                }
              }}
              className="hidden"
            />

            {customGuestPhoto && (
              <div
                className="mt-3 flex items-center justify-between border px-3 py-2.5"
                style={{ backgroundColor: 'var(--accent-soft)', borderColor: 'var(--accent)' }}
              >
                <div className="flex items-center gap-2.5 min-w-0">
                  <img
                    src={customGuestPhoto}
                    alt="Uploaded guest full-body photo"
                    className="h-14 w-11 shrink-0 object-cover object-top border"
                    style={{ borderColor: 'var(--border)' }}
                  />
                  <div className="min-w-0">
                    <p className="text-xs font-semibold" style={{ color: 'var(--accent)' }}>
                      {lang === 'hi' ? 'आपकी फोटो तैयार है' : 'Your Photo Is Active'}
                    </p>
                    <p className="text-[11px]" style={{ color: 'var(--text-secondary)' }}>
                      {lang === 'hi'
                        ? 'सिर्फ इसी ब्राउज़र सेशन में — डेटाबेस में सेव नहीं होती'
                        : 'Private to this browser session — never stored in DB'}
                    </p>
                  </div>
                </div>
                <div className="flex items-center gap-1.5 shrink-0">
                  <button
                    type="button"
                    onClick={handleTriggerGuestUpload}
                    className="rounded-sm border px-2 py-1 text-[11px] font-medium"
                    style={{ borderColor: 'var(--border-strong)', color: 'var(--text-primary)' }}
                  >
                    {lang === 'hi' ? 'बदलें' : 'Change'}
                  </button>
                  <button
                    type="button"
                    onClick={() => onSetCustomGuestPhoto(null)}
                    className="inline-flex items-center gap-1 rounded-sm border px-2 py-1 text-[11px] font-medium"
                    style={{ borderColor: 'var(--accent)', color: 'var(--accent)' }}
                  >
                    <Trash2 className="h-3 w-3" />
                    {t(lang, 'clearPrivacy')}
                  </button>
                </div>
              </div>
            )}

            {personSourceTab === 'self' ? (
              <div
                className="mt-4 space-y-3 border-2 border-dashed p-4 text-center"
                style={{ borderColor: 'var(--gold)', backgroundColor: 'var(--bg-elevated)' }}
                onDragOver={(e) => e.preventDefault()}
                onDrop={(e) => {
                  e.preventDefault();
                  if (!uploadConsentGranted) {
                    handleTriggerGuestUpload();
                    return;
                  }
                  const file = e.dataTransfer.files?.[0];
                  if (file) {
                    void handleCompressedFileUpload(file, (url) => {
                      onSetCustomGuestPhoto(url);
                      setPersonSourceTab('self');
                    });
                  }
                }}
              >
                <p className="text-xs font-semibold" style={{ color: 'var(--text-primary)' }}>
                  {lang === 'hi'
                    ? 'अपनी सीधी खड़ी फुल-लेंथ फोटो डालें या ड्रैग करें'
                    : 'Upload or drop a clear front-facing photo of yourself'}
                </p>

                <div className="grid grid-cols-1 gap-2 sm:grid-cols-2">
                  <button
                    type="button"
                    onClick={handleTriggerGuestUpload}
                    className="inline-flex items-center justify-center gap-2 rounded-sm px-3 py-2.5 text-xs font-semibold uppercase tracking-wider"
                    style={{ backgroundColor: 'var(--accent)', color: 'var(--accent-ink)' }}
                  >
                    <Upload className="h-4 w-4" />
                    {t(lang, 'uploadPhoto')}
                  </button>
                  <button
                    type="button"
                    onClick={() => setCameraMode('customer')}
                    className="inline-flex items-center justify-center gap-2 rounded-sm border px-3 py-2.5 text-xs font-semibold uppercase tracking-wider"
                    style={{ borderColor: 'var(--border-strong)', color: 'var(--text-primary)' }}
                  >
                    <Camera className="h-4 w-4" />
                    {t(lang, 'takePhoto')}
                  </button>
                </div>

                <ul className="space-y-1 text-left text-[11px] leading-relaxed" style={{ color: 'var(--text-secondary)' }}>
                  <li>
                    •{' '}
                    {lang === 'hi'
                      ? 'सीधे सामने देखकर घुटने या पैर तक की साफ़ फोटो लें'
                      : 'Best result: straight front-facing full-length or knee-length photo'}
                  </li>
                  <li>
                    •{' '}
                    {lang === 'hi'
                      ? 'अच्छी रोशनी रखें और फोटो में केवल 1 व्यक्ति हो'
                      : 'Good room or daylight lighting with a single person in frame'}
                  </li>
                </ul>

                <label
                  className="flex items-start gap-2 border-t pt-2.5 text-left text-[11px] leading-relaxed cursor-pointer"
                  style={{ borderColor: 'var(--border)', color: 'var(--text-secondary)' }}
                >
                  <input
                    type="checkbox"
                    checked={uploadConsentGranted}
                    onChange={(e) => setUploadConsentGranted(e.target.checked)}
                    className="mt-0.5 shrink-0"
                  />
                  <span>
                    <strong style={{ color: 'var(--accent)' }}>DPDP Privacy:</strong>{' '}
                    {lang === 'hi'
                      ? 'मेरी फोटो केवल अस्थायी ट्राई-ऑन के लिए उपयोग होगी और डेटाबेस में सेव नहीं होगी।'
                      : 'Temporary try-on only. Photo stays compressed in session, never saved to database, 1-tap delete anytime.'}
                  </span>
                </label>
              </div>
            ) : (
              <>
                <div
                  className="mt-3 flex items-center justify-between gap-2 border px-3 py-2 text-[11px]"
                  style={{ borderColor: 'var(--border)', backgroundColor: 'var(--bg-elevated)' }}
                >
                  <span style={{ color: 'var(--text-secondary)' }}>
                    {lang === 'hi' ? 'खुद पर ट्राई करना है?' : 'Want to see it on yourself?'}
                  </span>
                  <button
                    type="button"
                    onClick={() => setPersonSourceTab('self')}
                    className="font-semibold underline underline-offset-2"
                    style={{ color: 'var(--accent)' }}
                  >
                    {lang === 'hi' ? 'अपनी फोटो अपलोड करें →' : 'Upload My Photo →'}
                  </button>
                </div>

                {/* Wrapping Model Category Filter Pills */}
                <div
                  role="tablist"
                  aria-label="Filter studio models"
                  className="mt-3 flex flex-wrap gap-1.5"
                >
                  {modelSubTabs.map((tabItem) => {
                    const selected = modelSubFilter === tabItem.id;
                    return (
                      <button
                        key={tabItem.id}
                        role="tab"
                        aria-selected={selected}
                        type="button"
                        onClick={() => setModelSubFilter(tabItem.id)}
                        className="rounded-sm border px-2.5 py-1 text-[11px] font-semibold whitespace-nowrap transition-colors"
                        style={{
                          borderColor: selected ? 'var(--accent)' : 'var(--border)',
                          backgroundColor: selected ? 'var(--accent-soft)' : 'transparent',
                          color: selected ? 'var(--accent)' : 'var(--text-secondary)',
                        }}
                      >
                        {tabItem.label}
                      </button>
                    );
                  })}
                </div>

                {/* Clean 3:4 Full-Body Portrait Grid */}
                <div className="mt-4 grid grid-cols-2 gap-3 sm:grid-cols-4 lg:grid-cols-2 xl:grid-cols-4">
                  {filteredModels.map((model) => {
                    const isSelected = !customGuestPhoto && activeModel?.id === model.id;
                    return (
                      <button
                        key={model.id}
                        type="button"
                        onClick={() => {
                          onSetCustomGuestPhoto(null);
                          onSelectModelId(model.id);
                        }}
                        className="group text-left transition-all focus:outline-none"
                        aria-pressed={isSelected}
                      >
                        <div
                          className="relative aspect-[3/4] w-full overflow-hidden border transition-all"
                          style={{
                            borderColor: isSelected ? 'var(--accent)' : 'var(--border)',
                            boxShadow: isSelected ? '0 0 0 2px var(--accent)' : 'none',
                            backgroundColor: 'var(--bg-subtle)',
                          }}
                        >
                          <img
                            src={model.url}
                            alt={`${model.name} — ${model.bodyType}`}
                            className="h-full w-full object-cover object-top transition-transform duration-300 group-hover:scale-[1.03]"
                            loading="lazy"
                          />
                        </div>
                        <div className="mt-2 space-y-0.5">
                          <div className="flex items-center gap-1.5">
                            <span
                              className="inline-block h-2.5 w-2.5 shrink-0 rounded-full border border-black/15"
                              style={{ backgroundColor: model.complexionHex }}
                              aria-hidden="true"
                            />
                            <span
                              className="truncate text-xs font-semibold"
                              style={{ color: isSelected ? 'var(--accent)' : 'var(--text-primary)' }}
                            >
                              {lang === 'hi' ? model.nameHi : model.name}
                            </span>
                          </div>
                          <p className="truncate text-[11px]" style={{ color: 'var(--text-secondary)' }}>
                            {model.size} · {model.height}
                          </p>
                        </div>
                      </button>
                    );
                  })}
                </div>
              </>
            )}
          </section>

          {/* STEP 2: Choose Outfit or Upload Saree / Dress Photo */}
          <section
            className="border p-5"
            style={{
              backgroundColor: 'var(--bg-surface)',
              borderColor: 'var(--border)',
              boxShadow: 'var(--shadow-card)',
            }}
          >
            <div className="space-y-3">
              <h2 className="font-display text-xl font-semibold" style={{ color: 'var(--text-primary)' }}>
                {t(lang, 'step2Title')}
              </h2>

              {/* Prominent 2-Tab Switcher: Showroom Collection vs Upload Any Saree / Dress Photo */}
              <div
                className="grid grid-cols-2 gap-2 rounded-sm p-1 border"
                style={{ borderColor: 'var(--border)', backgroundColor: 'var(--bg-elevated)' }}
                role="tablist"
                aria-label={lang === 'hi' ? 'कलेक्शन या साड़ी फोटो अपलोड' : 'Showroom collection or upload saree photo'}
              >
                <button
                  type="button"
                  role="tab"
                  aria-selected={garmentSourceTab === 'catalog'}
                  onClick={() => setGarmentSourceTab('catalog')}
                  className="flex items-center justify-center gap-1.5 rounded-sm px-3 py-2 text-xs font-semibold transition-colors"
                  style={{
                    backgroundColor: garmentSourceTab === 'catalog' ? 'var(--accent)' : 'transparent',
                    color: garmentSourceTab === 'catalog' ? 'var(--accent-ink)' : 'var(--text-primary)',
                  }}
                >
                  <Sparkles className="h-3.5 w-3.5 shrink-0" />
                  <span>{lang === 'hi' ? 'शोरूम ड्रेसेस' : 'Showroom Dresses'}</span>
                </button>
                <button
                  type="button"
                  role="tab"
                  aria-selected={garmentSourceTab === 'upload'}
                  onClick={() => setGarmentSourceTab('upload')}
                  className="flex items-center justify-center gap-1.5 rounded-sm px-3 py-2 text-xs font-semibold transition-colors"
                  style={{
                    backgroundColor: garmentSourceTab === 'upload' ? 'var(--accent)' : 'transparent',
                    color: garmentSourceTab === 'upload' ? 'var(--accent-ink)' : 'var(--text-primary)',
                  }}
                >
                  <Upload className="h-3.5 w-3.5 shrink-0" />
                  <span>{lang === 'hi' ? 'साड़ी / ड्रेस फोटो अपलोड' : 'Upload Saree / Dress'}</span>
                </button>
              </div>
            </div>

            <input
              ref={garmentUploadRef}
              type="file"
              accept="image/*"
              onChange={(e) => {
                const file = e.target.files?.[0];
                e.target.value = '';
                if (file) {
                  void handleCompressedFileUpload(file, (url) => {
                    onSetCustomGarmentPhoto(url);
                    setGarmentSourceTab('upload');
                  });
                }
              }}
              className="hidden"
            />

            {customGarmentPhoto && (
              <div
                className="mt-3 flex items-center justify-between border px-3 py-2.5"
                style={{ backgroundColor: 'var(--gold-soft)', borderColor: 'var(--gold)' }}
              >
                <div className="flex items-center gap-2.5 min-w-0">
                  <img
                    src={customGarmentPhoto}
                    alt="Uploaded saree or outfit photo"
                    className="h-14 w-11 shrink-0 object-cover border"
                    style={{ borderColor: 'var(--border)' }}
                  />
                  <div className="min-w-0">
                    <p className="text-xs font-semibold truncate" style={{ color: 'var(--text-primary)' }}>
                      {lang === 'hi' ? uploadedKindMeta.labelHi : uploadedKindMeta.label}
                    </p>
                    <p className="text-[11px]" style={{ color: 'var(--text-secondary)' }}>
                      {lang === 'hi'
                        ? 'नीचे "पहनकर देखें" दबाकर इसे तुरंत ट्राई करें'
                        : 'Tap Try On This Look to drape it automatically'}
                    </p>
                  </div>
                </div>
                <button
                  type="button"
                  onClick={() => onSetCustomGarmentPhoto(null)}
                  className="shrink-0 text-xs font-semibold underline"
                  style={{ color: 'var(--accent)' }}
                >
                  {lang === 'hi' ? 'हटाएँ' : 'Clear'}
                </button>
              </div>
            )}

            {garmentSourceTab === 'upload' ? (
              <div
                className="mt-4 space-y-3 border-2 border-dashed p-4"
                style={{ borderColor: 'var(--gold)', backgroundColor: 'var(--bg-elevated)' }}
                onDragOver={(e) => e.preventDefault()}
                onDrop={(e) => {
                  e.preventDefault();
                  const file = e.dataTransfer.files?.[0];
                  if (file) {
                    void handleCompressedFileUpload(file, (url) => {
                      onSetCustomGarmentPhoto(url);
                      setGarmentSourceTab('upload');
                    });
                  }
                }}
              >
                <p className="text-xs leading-relaxed" style={{ color: 'var(--text-primary)' }}>
                  {lang === 'hi'
                    ? 'व्हाट्सएप, शॉपिंग ऐप स्क्रीनशॉट, अलमारी या दुकान की तह की हुई किसी भी साड़ी, लहंगे या सूट की फोटो अपलोड करें:'
                    : 'Upload any Saree, Lehenga, Suit, Kurti, or Sherwani photo — from WhatsApp, shopping screenshots, your wardrobe, or a folded shop packet:'}
                </p>

                <div className="grid grid-cols-1 gap-2 sm:grid-cols-2">
                  <button
                    type="button"
                    onClick={() => garmentUploadRef.current?.click()}
                    className="inline-flex items-center justify-center gap-2 rounded-sm px-3 py-2.5 text-xs font-semibold uppercase tracking-wider"
                    style={{ backgroundColor: 'var(--accent)', color: 'var(--accent-ink)' }}
                  >
                    <Upload className="h-4 w-4" />
                    {t(lang, 'scanGarment')}
                  </button>
                  <button
                    type="button"
                    onClick={() => setCameraMode('garment')}
                    className="inline-flex items-center justify-center gap-2 rounded-sm border px-3 py-2.5 text-xs font-semibold uppercase tracking-wider"
                    style={{ borderColor: 'var(--border-strong)', color: 'var(--text-primary)' }}
                  >
                    <Camera className="h-4 w-4" />
                    {lang === 'hi' ? 'कैमरे से फोटो लें' : 'Camera Photo'}
                  </button>
                </div>

                <div>
                  <p
                    className="text-[11px] font-semibold uppercase tracking-wider"
                    style={{ color: 'var(--text-secondary)' }}
                  >
                    {lang === 'hi' ? 'आपकी फोटो किस तरह की है?' : 'What did you upload?'}
                  </p>
                  <div className="mt-1.5 flex flex-wrap gap-1.5">
                    {UPLOADED_GARMENT_KINDS.map((kind) => {
                      const active = uploadedGarmentKind === kind.id;
                      return (
                        <button
                          key={kind.id}
                          type="button"
                          onClick={() => setUploadedGarmentKind(kind.id)}
                          aria-pressed={active}
                          className="rounded-sm border px-2.5 py-1.5 text-[11px] font-medium transition-colors"
                          style={{
                            borderColor: active ? 'var(--accent)' : 'var(--border)',
                            backgroundColor: active ? 'var(--accent-soft)' : 'var(--bg-canvas)',
                            color: active ? 'var(--accent)' : 'var(--text-primary)',
                          }}
                        >
                          {lang === 'hi' ? kind.labelHi : kind.label}
                        </button>
                      );
                    })}
                  </div>
                </div>
              </div>
            ) : (
              <>
                <div
                  className="mt-3 flex items-center justify-between gap-2 border px-3 py-2 text-[11px]"
                  style={{ borderColor: 'var(--border)', backgroundColor: 'var(--bg-elevated)' }}
                >
                  <span style={{ color: 'var(--text-secondary)' }}>
                    {lang === 'hi' ? 'अपनी साड़ी या ड्रेस की फोटो है?' : 'Have your own saree or dress photo?'}
                  </span>
                  <button
                    type="button"
                    onClick={() => setGarmentSourceTab('upload')}
                    className="font-semibold underline underline-offset-2"
                    style={{ color: 'var(--accent)' }}
                  >
                    {lang === 'hi' ? 'फोटो अपलोड करें →' : 'Upload Saree Photo →'}
                  </button>
                </div>

                {/* Wrapping Garment Category Pills (Zero Clipping / Zero Scrollbar) */}
                <div className="mt-3 flex flex-wrap gap-1.5">
                  {garmentSubTabs.map((f) => {
                    const active = garmentFilter === f.id;
                    return (
                      <button
                        key={f.id}
                        type="button"
                        onClick={() => setGarmentFilter(f.id)}
                        className="rounded-sm border px-2.5 py-1 text-[11px] font-semibold whitespace-nowrap transition-colors"
                        style={{
                          borderColor: active ? 'var(--accent)' : 'var(--border)',
                          backgroundColor: active ? 'var(--accent-soft)' : 'transparent',
                          color: active ? 'var(--accent)' : 'var(--text-secondary)',
                        }}
                      >
                        {f.label}
                      </button>
                    );
                  })}
                </div>

                {/* Clean 3-Column Garment Picker */}
                <div className="mt-3 grid max-h-[340px] grid-cols-3 gap-2.5 overflow-y-auto pr-1 thin-scroll">
                  {filteredOutfits.map((outfit) => {
                    const isSelected = !customGarmentPhoto && activeOutfit?.id === outfit.id;
                    return (
                      <button
                        key={outfit.id}
                        type="button"
                        onClick={() => {
                          onSetCustomGarmentPhoto(null);
                          onSelectOutfitId(outfit.id);
                        }}
                        aria-pressed={isSelected}
                        className="group text-left focus:outline-none"
                      >
                        <div
                          className="relative aspect-[3/4] w-full overflow-hidden border"
                          style={{
                            borderColor: isSelected ? 'var(--accent)' : 'var(--border)',
                            boxShadow: isSelected ? '0 0 0 2px var(--accent)' : 'none',
                            backgroundColor: 'var(--bg-subtle)',
                          }}
                        >
                          <img
                            src={outfit.imageUrl}
                            alt={outfit.title}
                            className="h-full w-full object-cover object-top transition-transform duration-300 group-hover:scale-[1.03]"
                            loading="lazy"
                          />
                        </div>
                        <p
                          className="mt-1.5 line-clamp-1 text-xs font-medium"
                          style={{ color: isSelected ? 'var(--accent)' : 'var(--text-primary)' }}
                        >
                          {outfit.title}
                        </p>
                        <p className="font-mono-tabular text-[11px]" style={{ color: 'var(--text-secondary)' }}>
                          ₹{outfit.buyPrice.toLocaleString('en-IN')}
                        </p>
                      </button>
                    );
                  })}
                </div>
              </>
            )}
          </section>

          {/* STEP 3: Primary Try-On CTA + Clean Collapsible Styling Options */}
          <section
            className="border p-5 space-y-4"
            style={{
              backgroundColor: 'var(--bg-surface)',
              borderColor: 'var(--border)',
              boxShadow: 'var(--shadow-card)',
            }}
          >
            {/* Primary CTA Right Upfront */}
            <button
              type="button"
              onClick={handleRunTryOn}
              disabled={loadingTryOn}
              className="flex w-full items-center justify-center gap-2 rounded-sm px-6 py-4 text-sm font-semibold uppercase tracking-[0.14em] transition-colors disabled:opacity-60"
              style={{
                backgroundColor: 'var(--accent)',
                color: 'var(--accent-ink)',
              }}
            >
              {loadingTryOn ? (
                <>
                  <Loader2 className="h-4 w-4 animate-spin" />
                  {t(lang, 'generatingLook')}
                </>
              ) : (
                <>
                  <Sparkles className="h-4 w-4" />
                  {t(lang, 'tryOnNow')}
                </>
              )}
            </button>

            <button
              type="button"
              onClick={() => setShowStylingOptions((prev) => !prev)}
              aria-expanded={showStylingOptions}
              className="flex w-full items-center justify-between gap-2 rounded-sm border px-3 py-2 text-xs font-medium"
              style={{ borderColor: 'var(--border)', backgroundColor: 'var(--bg-elevated)', color: 'var(--text-primary)' }}
            >
              <span className="inline-flex items-center gap-1.5">
                <Sun className="h-3.5 w-3.5" style={{ color: 'var(--gold)' }} />
                {isSareeSelected
                  ? lang === 'hi'
                    ? 'साड़ी ड्रेप, ब्लाउज़ व लाइट बदलें (ऐच्छिक)'
                    : 'Change Saree Drape, Blouse & Lighting (Optional)'
                  : lang === 'hi'
                    ? 'फिट व लाइट बदलें (ऐच्छिक)'
                    : 'Change Fit & Lighting (Optional)'}
              </span>
              {showStylingOptions ? <ChevronUp className="h-4 w-4" /> : <ChevronDown className="h-4 w-4" />}
            </button>

            {showStylingOptions && (
              <div className="space-y-4 border-t pt-3" style={{ borderColor: 'var(--border)' }}>
                {isSareeSelected ? (
                  <div className="space-y-4">
                    <div>
                      <label className="block text-xs font-semibold uppercase tracking-wider" style={{ color: 'var(--text-secondary)' }}>
                        {lang === 'hi' ? 'साड़ी पहनने का अंदाज़ (ड्रेप)' : 'Saree Drape Style'}
                      </label>
                      <div className="mt-2 grid grid-cols-2 gap-2 sm:grid-cols-3">
                        {DRAPE_OPTIONS.map((opt) => {
                          const active = drapeStyle === opt.id;
                          return (
                            <button
                              key={opt.id}
                              type="button"
                              onClick={() => setDrapeStyle(opt.id)}
                              aria-pressed={active}
                              className="rounded-sm border px-2.5 py-2 text-left text-xs font-medium transition-colors"
                              style={{
                                borderColor: active ? 'var(--accent)' : 'var(--border)',
                                backgroundColor: active ? 'var(--accent-soft)' : 'transparent',
                                color: active ? 'var(--accent)' : 'var(--text-primary)',
                              }}
                            >
                              {lang === 'hi' ? opt.labelHi : opt.label}
                            </button>
                          );
                        })}
                      </div>
                    </div>

                    <div>
                      <label htmlFor="blouse-select" className="block text-xs font-semibold uppercase tracking-wider" style={{ color: 'var(--text-secondary)' }}>
                        {lang === 'hi' ? 'ब्लाउज़ स्टाइल' : 'Blouse Style'}
                      </label>
                      <select
                        id="blouse-select"
                        value={blouseStyle}
                        onChange={(e) => setBlouseStyle(e.target.value as BlouseStyle)}
                        className="mt-1.5 w-full rounded-sm border px-3 py-2 text-sm"
                        style={{
                          borderColor: 'var(--border)',
                          backgroundColor: 'var(--bg-canvas)',
                          color: 'var(--text-primary)',
                        }}
                      >
                        {BLOUSE_OPTIONS.map((b) => (
                          <option key={b.id} value={b.id}>
                            {lang === 'hi' ? b.labelHi : b.label}
                          </option>
                        ))}
                      </select>
                    </div>
                  </div>
                ) : isUnstitchedSalwar ? (
                  <div>
                    <label htmlFor="unstitched-style" className="block text-xs font-semibold uppercase tracking-wider" style={{ color: 'var(--text-secondary)' }}>
                      {lang === 'hi' ? 'सिलाई का डिज़ाइन चुनें' : 'Suit Stitching Style'}
                    </label>
                    <select
                      id="unstitched-style"
                      value={unstitchedStyle}
                      onChange={(e) => setUnstitchedStyle(e.target.value)}
                      className="mt-1.5 w-full rounded-sm border px-3 py-2 text-sm"
                      style={{
                        borderColor: 'var(--border)',
                        backgroundColor: 'var(--bg-canvas)',
                        color: 'var(--text-primary)',
                      }}
                    >
                      <option value="Straight Salwar Kameez with Dupatta">
                        {lang === 'hi' ? 'सीधा सलवार सूट व दुपट्टा' : 'Straight Salwar Kameez + Dupatta'}
                      </option>
                      <option value="Flared Anarkali Suit with Dupatta">
                        {lang === 'hi' ? 'घेरदार अनारकली व दुपट्टा' : 'Flared Anarkali + Dupatta'}
                      </option>
                      <option value="A-Line Kurti with Wide Palazzo">
                        {lang === 'hi' ? 'ए-लाइन कुर्ती व पलाज़ो' : 'A-Line Kurti + Wide Palazzo'}
                      </option>
                      <option value="Patiala Suit with Pleated Salwar">
                        {lang === 'hi' ? 'पंजाबी पटियाला सूट' : 'Punjabi Patiala Suit'}
                      </option>
                    </select>
                  </div>
                ) : (
                  <div>
                    <label className="block text-xs font-semibold uppercase tracking-wider" style={{ color: 'var(--text-secondary)' }}>
                      {lang === 'hi' ? 'कपड़ा फिट करने का तरीका' : 'Fit Scope'}
                    </label>
                    <div className="mt-2 grid grid-cols-3 gap-2">
                      {(
                        [
                          ['full-outfit', lang === 'hi' ? 'पूरा सेट' : 'Full Outfit'],
                          ['top-only', lang === 'hi' ? 'सिर्फ टॉप / कुर्ता' : 'Top Only'],
                          ['bottom-only', lang === 'hi' ? 'सिर्फ बॉटम' : 'Bottom Only'],
                        ] as [FitScope, string][]
                      ).map(([scopeId, label]) => {
                        const active = fitScope === scopeId;
                        return (
                          <button
                            key={scopeId}
                            type="button"
                            onClick={() => setFitScope(scopeId)}
                            className="rounded-sm border px-2.5 py-2 text-xs font-medium"
                            style={{
                              borderColor: active ? 'var(--accent)' : 'var(--border)',
                              backgroundColor: active ? 'var(--accent-soft)' : 'transparent',
                              color: active ? 'var(--accent)' : 'var(--text-primary)',
                            }}
                          >
                            {label}
                          </button>
                        );
                      })}
                    </div>
                  </div>
                )}

                <div>
                  <label className="flex items-center gap-1.5 text-xs font-semibold uppercase tracking-wider" style={{ color: 'var(--text-secondary)' }}>
                    <Sun className="h-3.5 w-3.5" style={{ color: 'var(--gold)' }} />
                    {lang === 'hi' ? 'फंक्शन लाइटिंग देखें' : 'Event Lighting'}
                  </label>
                  <div className="mt-2 grid grid-cols-2 gap-1.5">
                    {VENUE_LIGHTING_OPTIONS.map((v) => {
                      const active = venueLighting === v.id;
                      return (
                        <button
                          key={v.id}
                          type="button"
                          onClick={() => setVenueLighting(v.id)}
                          aria-pressed={active}
                          className="rounded-sm border px-2.5 py-2 text-left text-xs font-medium transition-colors"
                          style={{
                            borderColor: active ? 'var(--gold)' : 'var(--border)',
                            backgroundColor: active ? 'var(--gold-soft)' : 'transparent',
                            color: active ? 'var(--text-primary)' : 'var(--text-secondary)',
                          }}
                        >
                          {lang === 'hi' ? v.labelHi : v.label}
                        </button>
                      );
                    })}
                  </div>
                </div>
              </div>
            )}

            <p className="flex items-center gap-1.5 text-[11px]" style={{ color: 'var(--text-muted)' }}>
              <ShieldCheck className="h-3.5 w-3.5 shrink-0" style={{ color: 'var(--gold)' }} />
              {lang === 'hi'
                ? 'आपका असली चेहरा, रंग और कद-काठी बिल्कुल वैसी ही रहती है।'
                : 'Keeps your real face, skin tone, and natural body proportions intact.'}
            </p>
          </section>
        </div>

        {/* RIGHT COLUMN (7 cols): Full-Height Virtual Showroom Mirror Stage */}
        <div ref={mirrorStageRef} className="lg:col-span-7 lg:sticky lg:top-20">
          <section
            className="border"
            style={{
              backgroundColor: 'var(--bg-surface)',
              borderColor: theme === 'wedding' ? 'var(--gold)' : 'var(--border)',
              boxShadow: 'var(--shadow-card)',
            }}
          >
            {/* Mirror Stage Toolbar */}
            <div
              className="flex flex-wrap items-center justify-between gap-3 border-b px-5 py-3.5"
              style={{
                borderColor: theme === 'wedding' ? 'var(--royal-velvet-border)' : 'var(--border)',
                backgroundColor: theme === 'wedding' ? 'var(--royal-velvet)' : 'transparent',
              }}
            >
              <div className="min-w-0">
                <p
                  className="text-[11px] font-semibold uppercase tracking-[0.16em]"
                  style={{ color: theme === 'wedding' ? 'var(--gold-bright)' : 'var(--gold)' }}
                >
                  {theme === 'wedding'
                    ? lang === 'hi'
                      ? 'रॉयल ब्राइडल मिरर स्टेज'
                      : 'Royal Bridal Mirror Stage'
                    : theme === 'mirror'
                      ? lang === 'hi'
                        ? 'परिवार व किड्स वर्चुअल मिरर'
                        : 'Family & Kids Virtual Mirror'
                      : lang === 'hi'
                        ? 'डेली व फॉर्मल शोरूम मिरर'
                        : 'Daily & Formal Showroom Mirror'}
                  {activeResult?.cached ? ' · Instant Showroom Cache' : ''}
                </p>
                <p
                  className="truncate text-sm font-semibold"
                  style={{ color: theme === 'wedding' ? 'var(--royal-ink)' : 'var(--text-primary)' }}
                >
                  {customGuestPhoto ? (lang === 'hi' ? 'आपकी फोटो' : 'Your Photo') : lang === 'hi' ? activeModel?.nameHi : activeModel?.name} ·{' '}
                  {customGarmentPhoto ? (lang === 'hi' ? uploadedKindMeta.labelHi : uploadedKindMeta.titleFallback) : activeOutfit?.title}
                </p>
              </div>

              <div className="flex flex-wrap items-center gap-1.5">
                {activeResult && (
                  <>
                    <button
                      type="button"
                      onClick={() => setViewMode('slider')}
                      className="rounded-sm border px-2.5 py-1.5 text-xs font-medium"
                      style={{
                        borderColor:
                          viewMode === 'slider'
                            ? theme === 'wedding'
                              ? 'var(--gold-bright)'
                              : 'var(--accent)'
                            : theme === 'wedding'
                              ? 'var(--royal-velvet-border)'
                              : 'var(--border)',
                        color:
                          viewMode === 'slider'
                            ? theme === 'wedding'
                              ? 'var(--gold-bright)'
                              : 'var(--accent)'
                            : theme === 'wedding'
                              ? 'var(--royal-ink)'
                              : 'var(--text-secondary)',
                      }}
                    >
                      {lang === 'hi' ? 'पहले / बाद में' : 'Before / After'}
                    </button>
                    <button
                      type="button"
                      onClick={() => setViewMode('single')}
                      className="rounded-sm border px-2.5 py-1.5 text-xs font-medium"
                      style={{
                        borderColor:
                          viewMode === 'single'
                            ? theme === 'wedding'
                              ? 'var(--gold-bright)'
                              : 'var(--accent)'
                            : theme === 'wedding'
                              ? 'var(--royal-velvet-border)'
                              : 'var(--border)',
                        color:
                          viewMode === 'single'
                            ? theme === 'wedding'
                              ? 'var(--gold-bright)'
                              : 'var(--accent)'
                            : theme === 'wedding'
                              ? 'var(--royal-ink)'
                              : 'var(--text-secondary)',
                      }}
                    >
                      {lang === 'hi' ? 'पूरा लुक' : 'Full Look'}
                    </button>
                    {comparePins.length > 0 && (
                      <button
                        type="button"
                        onClick={() => setViewMode('compare')}
                        className="inline-flex items-center gap-1 rounded-sm border px-2.5 py-1.5 text-xs font-medium"
                        style={{
                          borderColor:
                            viewMode === 'compare'
                              ? theme === 'wedding'
                                ? 'var(--gold-bright)'
                                : 'var(--accent)'
                              : theme === 'wedding'
                                ? 'var(--royal-velvet-border)'
                                : 'var(--border)',
                          color:
                            viewMode === 'compare'
                              ? theme === 'wedding'
                                ? 'var(--gold-bright)'
                                : 'var(--accent)'
                              : theme === 'wedding'
                                ? 'var(--royal-ink)'
                                : 'var(--text-secondary)',
                        }}
                      >
                        <Columns2 className="h-3.5 w-3.5" />
                        {t(lang, 'compareLooks')} ({comparePins.length})
                      </button>
                    )}
                  </>
                )}

                <button
                  type="button"
                  onClick={handleRunTryOn}
                  disabled={loadingTryOn}
                  className="hidden lg:inline-flex items-center gap-1.5 rounded-sm px-4 py-2 text-xs font-semibold uppercase tracking-wider transition-colors disabled:opacity-60"
                  style={{
                    backgroundColor: 'var(--accent)',
                    color: 'var(--accent-ink)',
                  }}
                >
                  {loadingTryOn ? (
                    <Loader2 className="h-3.5 w-3.5 animate-spin" />
                  ) : (
                    <Sparkles className="h-3.5 w-3.5" />
                  )}
                  {t(lang, 'tryOnNow')}
                </button>
              </div>
            </div>

            {/* Mirror Viewport */}
            <div className="p-5">
              {tryOnError && (
                <div
                  role="alert"
                  className="mb-4 border px-4 py-3 text-sm"
                  style={{
                    borderColor: 'var(--accent)',
                    backgroundColor: 'var(--accent-soft)',
                    color: 'var(--text-primary)',
                  }}
                >
                  <p className="font-semibold" style={{ color: 'var(--accent)' }}>
                    Live Try-On Notice
                  </p>
                  <p className="mt-0.5 text-xs leading-relaxed">{tryOnError}</p>
                </div>
              )}

              {guardrailWarnings.length > 0 && (
                <div
                  className="mb-4 border px-4 py-2.5 text-xs"
                  style={{
                    borderColor: 'var(--gold)',
                    backgroundColor: 'var(--gold-soft)',
                    color: 'var(--text-primary)',
                  }}
                >
                  {guardrailWarnings.map((w) => (
                    <p key={w}>{w}</p>
                  ))}
                </div>
              )}

              {loadingTryOn ? (
                <div
                  className="flex aspect-[3/4] max-h-[680px] w-full flex-col items-center justify-center gap-4 border text-center"
                  style={{ borderColor: 'var(--border)', backgroundColor: 'var(--bg-subtle)' }}
                >
                  <Loader2 className="h-10 w-10 animate-spin" style={{ color: 'var(--accent)' }} />
                  <div className="space-y-1 px-6">
                    <p className="font-display text-2xl font-semibold" style={{ color: 'var(--text-primary)' }}>
                      {t(lang, 'generatingLook')}
                    </p>
                    <p className="text-xs" style={{ color: 'var(--text-secondary)' }}>
                      Tailoring weave, zari border &amp; {drapeStyle.replace('-', ' ')} drape onto your exact frame
                    </p>
                  </div>
                </div>
              ) : viewMode === 'compare' && comparePins.length > 0 ? (
                <div className="space-y-4">
                  <div className="grid grid-cols-1 gap-4 sm:grid-cols-2 md:grid-cols-3">
                    {comparePins.map((pin) => (
                      <div key={pin.id} className="border" style={{ borderColor: 'var(--border)' }}>
                        <div className="aspect-[3/4] w-full overflow-hidden bg-[var(--bg-subtle)]">
                          <img
                            src={pin.resultDataUrl}
                            alt={pin.outfitTitle}
                            className="h-full w-full object-cover object-top"
                          />
                        </div>
                        <div className="p-2.5">
                          <p className="truncate text-xs font-semibold" style={{ color: 'var(--text-primary)' }}>
                            {pin.outfitTitle}
                          </p>
                          <p className="text-[11px]" style={{ color: 'var(--text-secondary)' }}>
                            {pin.drapeStyle} · {(pin.latencyMs / 1000).toFixed(1)}s
                          </p>
                        </div>
                      </div>
                    ))}
                  </div>
                  <button
                    type="button"
                    onClick={() => setComparePins([])}
                    className="text-xs font-medium underline"
                    style={{ color: 'var(--text-secondary)' }}
                  >
                    Clear pinned comparisons
                  </button>
                </div>
              ) : activeResult ? (
                <div className="mx-auto max-w-lg">
                  {viewMode === 'slider' ? (
                    <CompareSlider
                      beforeUrl={activeResult.beforeImageUrl || currentGuestPreview}
                      afterUrl={activeResult.resultDataUrl}
                      beforeLabel={t(lang, 'beforeLabel')}
                      afterLabel={t(lang, 'afterLabel')}
                      altText={activeResult.outfitTitle}
                    />
                  ) : (
                    <div className="aspect-[3/4] w-full overflow-hidden bg-[var(--bg-subtle)]">
                      <img
                        src={activeResult.resultDataUrl}
                        alt={activeResult.outfitTitle}
                        className="h-full w-full object-cover object-top"
                      />
                    </div>
                  )}
                </div>
              ) : (
                /* Live Pre-Try-On Paired Preview Stage (High Visibility) */
                <div className="space-y-4">
                  <div className="grid grid-cols-2 gap-4">
                    <div className="space-y-2">
                      <div
                        className="aspect-[3/4] w-full overflow-hidden border"
                        style={{ borderColor: 'var(--border)', backgroundColor: 'var(--bg-subtle)' }}
                      >
                        <img
                          src={currentGuestPreview}
                          alt={customGuestPhoto ? 'Selected guest photo' : activeModel?.name || 'Indian studio model'}
                          className="h-full w-full object-cover object-top"
                        />
                      </div>
                      <div className="flex items-baseline justify-between gap-2">
                        <span className="text-xs font-semibold" style={{ color: 'var(--text-primary)' }}>
                          {customGuestPhoto ? (lang === 'hi' ? 'आपकी फोटो' : 'Your Photo') : lang === 'hi' ? activeModel?.nameHi : activeModel?.name}
                        </span>
                        {!customGuestPhoto && activeModel && (
                          <span className="text-[11px]" style={{ color: 'var(--text-secondary)' }}>
                            {activeModel.bodyType}
                          </span>
                        )}
                      </div>
                    </div>

                    <div className="space-y-2">
                      <div
                        className="aspect-[3/4] w-full overflow-hidden border"
                        style={{ borderColor: 'var(--border)', backgroundColor: 'var(--bg-subtle)' }}
                      >
                        <img
                          src={currentGarmentPreview}
                          alt={customGarmentPhoto ? 'Selected counter garment' : activeOutfit?.title || 'Selected outfit'}
                          className="h-full w-full object-cover object-top"
                        />
                      </div>
                      <div className="flex items-baseline justify-between gap-2">
                        <span className="truncate text-xs font-semibold" style={{ color: 'var(--text-primary)' }}>
                          {customGarmentPhoto
                            ? lang === 'hi'
                              ? uploadedKindMeta.labelHi
                              : uploadedKindMeta.titleFallback
                            : activeOutfit?.title}
                        </span>
                        {!customGarmentPhoto && activeOutfit && (
                          <span className="font-mono-tabular shrink-0 text-[11px]" style={{ color: 'var(--gold)' }}>
                            ₹{activeOutfit.buyPrice.toLocaleString('en-IN')}
                          </span>
                        )}
                      </div>
                    </div>
                  </div>

                  <div
                    className="border-t pt-4"
                    style={{ borderColor: 'var(--border)' }}
                  >
                    <p className="font-display text-lg font-semibold" style={{ color: 'var(--text-primary)' }}>
                      {t(lang, 'emptyMirrorTitle')}
                    </p>
                    <p className="text-xs" style={{ color: 'var(--text-secondary)' }}>
                      {t(lang, 'emptyMirrorHint')}
                    </p>
                  </div>
                </div>
              )}

              {/* Action Bar Below Mirror — Revealed cleanly only after a try-on result renders */}
              {activeResult && (
                <div
                  className="mt-5 flex flex-wrap items-center justify-between gap-2 border-t pt-4"
                  style={{ borderColor: 'var(--border)' }}
                >
                  <div className="flex flex-wrap items-center gap-2">
                    <button
                      type="button"
                      onClick={handleAskStylist}
                      disabled={stylistLoading}
                      className="inline-flex items-center gap-1.5 rounded-sm border px-3 py-2 text-xs font-medium"
                      style={{ borderColor: 'var(--gold)', color: 'var(--text-primary)' }}
                    >
                      {stylistLoading ? <Loader2 className="h-3.5 w-3.5 animate-spin" /> : <Wand2 className="h-3.5 w-3.5" />}
                      {t(lang, 'askStylist')}
                    </button>

                    <button
                      type="button"
                      onClick={handlePinCompare}
                      className="inline-flex items-center gap-1.5 rounded-sm border px-3 py-2 text-xs font-medium"
                      style={{ borderColor: 'var(--border-strong)', color: 'var(--text-primary)' }}
                    >
                      <Columns2 className="h-3.5 w-3.5" />
                      {t(lang, 'pinToCompare')}
                    </button>
                    <button
                      type="button"
                      onClick={() => onSaveLook(activeResult)}
                      disabled={isSaved}
                      className="inline-flex items-center gap-1.5 rounded-sm border px-3 py-2 text-xs font-medium disabled:opacity-60"
                      style={{ borderColor: 'var(--border-strong)', color: 'var(--text-primary)' }}
                    >
                      <Bookmark className="h-3.5 w-3.5" />
                      {isSaved ? (lang === 'hi' ? 'सेव्ड' : 'Saved') : t(lang, 'saveLookbook')}
                    </button>
                    <button
                      type="button"
                      onClick={handleDownload}
                      className="inline-flex items-center gap-1.5 rounded-sm border px-3 py-2 text-xs font-medium"
                      style={{ borderColor: 'var(--border-strong)', color: 'var(--text-primary)' }}
                    >
                      <Download className="h-3.5 w-3.5" />
                      {t(lang, 'downloadHd')}
                    </button>
                    <button
                      type="button"
                      onClick={() => setMasterjiOpen(true)}
                      className="inline-flex items-center gap-1.5 rounded-sm border px-3 py-2 text-xs font-medium"
                      style={{ borderColor: 'var(--border-strong)', color: 'var(--text-primary)' }}
                    >
                      <Scissors className="h-3.5 w-3.5" style={{ color: 'var(--gold)' }} />
                      {lang === 'hi' ? 'मास्टरजी नाप पर्ची' : 'Masterji Slip'}
                    </button>

                    <button
                      type="button"
                      onClick={handleStartFamilyVote}
                      disabled={creatingPoll}
                      className="inline-flex items-center gap-1.5 rounded-sm border px-3 py-2 text-xs font-medium disabled:opacity-60"
                      style={{ borderColor: 'var(--gold)', color: 'var(--text-primary)' }}
                    >
                      {creatingPoll ? <Loader2 className="h-3.5 w-3.5 animate-spin" /> : <Users className="h-3.5 w-3.5" style={{ color: 'var(--gold)' }} />}
                      {lang === 'hi' ? 'परिवार वोट' : 'Family Vote'}
                    </button>
                  </div>

                  <button
                    type="button"
                    onClick={handleOpenShareQr}
                    className="inline-flex items-center gap-1.5 rounded-sm border px-3 py-2 text-xs font-medium"
                    style={{ borderColor: 'var(--border-strong)', color: 'var(--text-primary)' }}
                  >
                    <QrCode className="h-3.5 w-3.5" />
                    {t(lang, 'shareWhatsApp')}
                  </button>
                </div>
              )}

              {/* AI Master Stylist Advice Drawer */}
              {(stylistAdvice || stylistError) && (
                <div
                  className="mt-4 border p-4"
                  style={{
                    borderColor: 'var(--border)',
                    backgroundColor: 'var(--bg-elevated)',
                  }}
                >
                  <p className="text-[11px] font-semibold uppercase tracking-[0.16em]" style={{ color: 'var(--gold)' }}>
                    Showroom Master Stylist
                  </p>
                  {stylistError ? (
                    <p className="mt-1 text-xs" style={{ color: 'var(--accent)' }}>{stylistError}</p>
                  ) : (
                    <p className="mt-1.5 whitespace-pre-line text-sm leading-relaxed" style={{ color: 'var(--text-primary)' }}>
                      {stylistAdvice}
                    </p>
                  )}
                </div>
              )}

              {/* Share QR & 1-Tap WhatsApp Handoff Popover */}
              {shareQrUrl && (
                <div
                  className="mt-4 flex flex-wrap items-center justify-between gap-4 border p-4"
                  style={{ borderColor: 'var(--border)', backgroundColor: 'var(--bg-elevated)' }}
                >
                  <div className="flex items-center gap-4">
                    <img src={shareQrUrl} alt="Scan to open look on mobile phone" className="h-24 w-24 border bg-white p-1" />
                    <div className="space-y-1.5">
                      <p className="text-sm font-semibold" style={{ color: 'var(--text-primary)' }}>
                        Share via WhatsApp or Scan on Phone
                      </p>
                      <p className="text-xs" style={{ color: 'var(--text-secondary)' }}>
                        Send directly to family or {storeConfig.storeName} showroom desk. Downloaded HD looks include your subtle {storeConfig.watermarkText} ribbon.
                      </p>
                      <div className="flex flex-wrap items-center gap-2 pt-1">
                        <a
                          href={buildWhatsAppShareUrl({
                            whatsappNumber: storeConfig.whatsappNumber,
                            storeName: storeConfig.storeName,
                            outfitTitle: customGarmentPhoto ? 'Counter Saree / Garment' : activeOutfit?.title || 'Showroom Ensemble',
                            shareUrl: shareTargetUrl || window.location.href,
                            drapeStyle: isSareeSelected ? drapeStyle : undefined,
                          })}
                          target="_blank"
                          rel="noopener noreferrer"
                          className="inline-flex items-center gap-1.5 rounded-sm px-3.5 py-1.5 text-xs font-semibold uppercase tracking-wider"
                          style={{ backgroundColor: 'var(--accent)', color: 'var(--accent-ink)' }}
                        >
                          <MessageCircle className="h-3.5 w-3.5" />
                          Open WhatsApp Share
                        </a>
                      </div>
                    </div>
                  </div>
                  <button
                    type="button"
                    onClick={() => setShareQrUrl(null)}
                    className="text-xs font-semibold underline"
                    style={{ color: 'var(--accent)' }}
                  >
                    Dismiss
                  </button>
                </div>
              )}
            </div>
          </section>
        </div>
      </div>

      <CameraModal
        open={cameraMode !== null}
        mode={cameraMode ?? 'customer'}
        onClose={() => setCameraMode(null)}
        onCapture={(dataUrl) => {
          if (cameraMode === 'customer') onSetCustomGuestPhoto(dataUrl);
          else onSetCustomGarmentPhoto(dataUrl);
        }}
      />

      <MasterjiCardModal
        open={masterjiOpen}
        onClose={() => setMasterjiOpen(false)}
        outfit={activeOutfit || null}
        drapeStyle={drapeStyle}
        storeConfig={storeConfig}
        defaultCustomerName={customGuestPhoto ? 'Showroom Guest' : activeModel?.name || ''}
      />
    </div>
  );
};
