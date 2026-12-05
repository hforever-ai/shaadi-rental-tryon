import React, { useMemo, useState } from 'react';
import { ArrowRight, Sparkles, Store, Sun, Tv, Users } from 'lucide-react';
import type { AppLang, AppTab, OutfitItem, StudioModel, VenueLighting } from '../types';
import { CompareSlider } from './CompareSlider';

interface HomeViewProps {
  catalog: OutfitItem[];
  models: StudioModel[];
  storeName: string;
  city: string;
  lang: AppLang;
  onNavigate: (tab: AppTab) => void;
  onTryOutfit: (outfit: OutfitItem) => void;
  onSelectModelAndOpenStudio: (modelId: string) => void;
}

const HERO_BRIDAL_PORTRAIT = '/src/assets/images/royal_bridal_draped_portrait_1796415635439.jpg';
const HERO_FOLDED_BOX = '/src/assets/images/royal_folded_banarasi_box_1796415636102.jpg';
const PALACE_COUPLE_BANNER = '/src/assets/images/royal_couple_palace_banner_1796415638200.jpg';
const SHOWROOM_MIRROR_PHOTO = '/src/assets/images/showroom_smart_mirror_experience_1796415639778.jpg';
const DUKAAN_COUNTER_PHOTO = '/src/assets/images/dukaan_counter_saree_tablet_1796415639305.jpg';

const LIGHTING_PREVIEW_MODES: {
  id: VenueLighting;
  labelEn: string;
  labelHi: string;
  filterCss: string;
  captionEn: string;
  captionHi: string;
}[] = [
  {
    id: 'mandap-gold',
    labelEn: 'Mandap',
    labelHi: 'मंडप',
    filterCss: 'sepia(0.14) saturate(1.14) contrast(1.04) brightness(1.02)',
    captionEn: 'Warm 3200K wedding mandap chandelier & diya luster on antique gold zari',
    captionHi: 'शादी के मंडप और झूमर की सुनहरी रोशनी में ज़री की असली चमक',
  },
  {
    id: 'haldi-daylight',
    labelEn: 'Haldi',
    labelHi: 'हल्दी',
    filterCss: 'brightness(1.08) saturate(1.1) contrast(1.01)',
    captionEn: 'Crisp morning courtyard sunlight for daytime Haldi, Mehendi & pheras',
    captionHi: 'सुबह की खुली धूप में हल्दी और दिन के फंक्शन का सटीक रंग',
  },
  {
    id: 'reception-spotlight',
    labelEn: 'Reception',
    labelHi: 'रिसेप्शन',
    filterCss: 'contrast(1.12) brightness(0.95) saturate(1.08)',
    captionEn: 'High-contrast evening banquet stage spotlight with deep crimson velvet tones',
    captionHi: 'शाम के रिसेप्शन स्टेज स्पॉटलाइट में गहरा रॉयल लुक',
  },
  {
    id: 'showroom-neutral',
    labelEn: 'Showroom',
    labelHi: 'शोरूम',
    filterCss: 'none',
    captionEn: 'Balanced daylight-calibrated showroom mirror for true silk & border inspection',
    captionHi: 'शोरूम की संतुलित रोशनी में असली रेशम और बॉर्डर की परख',
  },
];

type CuratedFilter = 'featured' | 'sarees' | 'lehengas' | 'groom' | 'counter';

export const HomeView: React.FC<HomeViewProps> = ({
  catalog,
  models,
  storeName,
  city,
  lang,
  onNavigate,
  onTryOutfit,
  onSelectModelAndOpenStudio,
}) => {
  const [heroLighting, setHeroLighting] = useState<VenueLighting>('mandap-gold');
  const [curatedFilter, setCuratedFilter] = useState<CuratedFilter>('featured');

  const activeLightingMeta = useMemo(
    () => LIGHTING_PREVIEW_MODES.find((m) => m.id === heroLighting) ?? LIGHTING_PREVIEW_MODES[0],
    [heroLighting],
  );

  const curatedItems = useMemo(() => {
    const featuredIds = ['SV-110', 'SV-102', 'SV-101', 'SV-113', 'SV-106', 'SV-117'];
    if (curatedFilter === 'featured') {
      const picked = featuredIds
        .map((id) => catalog.find((item) => item.id === id))
        .filter((item): item is OutfitItem => Boolean(item));
      return picked.length >= 6 ? picked.slice(0, 6) : catalog.slice(0, 6);
    }
    if (curatedFilter === 'sarees') {
      return catalog.filter((i) => i.garmentType === 'Saree' && i.garmentPhotoType === 'standard').slice(0, 6);
    }
    if (curatedFilter === 'lehengas') {
      return catalog.filter((i) => ['Lehenga', 'Anarkali', 'Gown'].includes(i.garmentType)).slice(0, 6);
    }
    if (curatedFilter === 'groom') {
      return catalog.filter((i) => i.gender === 'Men' && i.garmentPhotoType === 'standard').slice(0, 6);
    }
    return catalog.filter((i) => i.garmentPhotoType !== 'standard').slice(0, 6);
  }, [catalog, curatedFilter]);

  const spotlightModels = useMemo(() => {
    const ids = ['f4', 'f3', 'f2', 'm2', 's3', 'k3'];
    return ids
      .map((id) => models.find((m) => m.id === id))
      .filter((m): m is StudioModel => Boolean(m));
  }, [models]);

  return (
    <div className="space-y-20 pb-12">
      {/* SECTION 1: FULL-BLEED ROYAL SINDOOR VELVET HERO WITH INTERACTIVE 3D SMART MIRROR */}
      <section className="royal-velvet-stage relative -mx-4 sm:-mx-6 lg:-mx-8 px-4 sm:px-6 lg:px-8 py-12 sm:py-16 lg:py-20 border-b" style={{ borderColor: 'var(--royal-velvet-border)' }}>
        <div className="mx-auto max-w-[1360px] grid grid-cols-1 lg:grid-cols-12 gap-10 lg:gap-12 items-center">
          {/* Left 7 Cols: Editorial Bridal Couture Proposition */}
          <div className="lg:col-span-7 space-y-6">
            <p className="text-xs sm:text-sm font-medium tracking-wide" style={{ color: 'var(--gold-bright)' }}>
              {lang === 'hi'
                ? `${storeName} · ${city} · रॉयल भारतीय ब्राइडल एवं साड़ी वर्चुअल फिटिंग हाउस`
                : `${storeName} · ${city} · Indian Bridal & Ethnic Virtual Fitting House`}
            </p>

            <h1
              className="font-display font-semibold leading-[1.07] tracking-tight"
              style={{
                fontSize: 'clamp(2.4rem, 4.5vw, 4.1rem)',
                color: 'var(--royal-ink)',
                textWrap: 'balance',
              }}
            >
              {lang === 'hi'
                ? 'गद्दी खुलने से पहले हर बनारसी साड़ी, लहंगा और शेरवानी खुद पर पहनकर देखें'
                : 'See Every Banarasi Drape, Bridal Lehenga & Sherwani on You Before a Single Box Opens'}
            </h1>

            <p
              className="max-w-2xl text-base sm:text-lg leading-relaxed"
              style={{ color: 'var(--royal-muted)' }}
            >
              {lang === 'hi'
                ? 'चाहे आप अपनी शादी की शॉपिंग कर रहे परिवार हों या साड़ी व ब्राइडल शोरूम — अपनी फोटो या 15 भारतीय कद-काठी मॉडल्स पर 5 पारंपरिक ड्रेप, मंडप लाइटिंग और लाइव WhatsApp फैमिली वोट के साथ सही जोड़ा चुनें।'
                : 'Designed for wedding families and Indian ethnic showrooms alike. Drape unopened counter sarees, bridal lehengas, and zardosi sherwanis onto your own photo or 15 authentic Indian body twins—complete with Mandap lighting preview and live WhatsApp family voting.'}
            </p>

            {/* Primary & Secondary Action Pair */}
            <div className="flex flex-wrap items-center gap-4 pt-2">
              <button
                type="button"
                onClick={() => onNavigate('studio')}
                className="inline-flex items-center gap-2.5 rounded-sm px-7 py-4 text-sm font-semibold tracking-wide whitespace-nowrap shrink-0 transition-transform active:scale-[0.99]"
                style={{
                  backgroundColor: 'var(--gold-bright)',
                  color: '#1b090d',
                }}
              >
                <Sparkles className="h-4 w-4" aria-hidden="true" />
                {lang === 'hi' ? 'वर्चुअल ट्राई-ऑन शुरू करें' : 'Try On Outfits Now'}
                <ArrowRight className="h-4 w-4" aria-hidden="true" />
              </button>

              <button
                type="button"
                onClick={() => onNavigate('counter')}
                className="inline-flex items-center gap-2 rounded-sm border px-6 py-4 text-sm font-medium whitespace-nowrap shrink-0 transition-colors"
                style={{
                  borderColor: 'rgba(224, 183, 100, 0.45)',
                  backgroundColor: 'rgba(255, 255, 255, 0.04)',
                  color: 'var(--royal-ink)',
                }}
              >
                <Store className="h-4 w-4" style={{ color: 'var(--gold-bright)' }} aria-hidden="true" />
                {lang === 'hi' ? 'दुकानदार काउंटर मोड खोलें' : 'For Saree Shops & Showrooms'}
              </button>
            </div>

            {/* Clean Unboxed Trust Metadata (Zero Pill Clutter) */}
            <div
              className="flex flex-wrap items-center gap-x-3 gap-y-1 pt-4 text-xs sm:text-sm border-t"
              style={{ borderColor: 'rgba(224, 183, 100, 0.18)', color: 'var(--royal-muted)' }}
            >
              <span>{lang === 'hi' ? '15 भारतीय बॉडी-ट्विन मॉडल' : '15 Authentic Indian Body Twins'}</span>
              <span aria-hidden="true">·</span>
              <span>{lang === 'hi' ? '5 क्षेत्रीय साड़ी ड्रेप' : '5 Regional Saree Drapes'}</span>
              <span aria-hidden="true">·</span>
              <span>{lang === 'hi' ? 'बंद साड़ी बॉक्स अनफोल्ड AI' : 'Unopened Saree Box Unfold'}</span>
              <span aria-hidden="true">·</span>
              <span>{lang === 'hi' ? 'DPDP प्राइवेसी सुरक्षित' : 'DPDP Privacy-Safe'}</span>
            </div>
          </div>

          {/* Right 5 Cols: Interactive 3D Brass-Framed Smart Mirror (Folded Box <-> Draped Bride + Live Lighting) */}
          <div className="lg:col-span-5">
            <div
              className="mirror-3d-frame mx-auto max-w-[440px] rounded-sm border-2 p-3 sm:p-4"
              style={{
                borderColor: 'var(--gold-bright)',
                backgroundColor: 'var(--royal-velvet-surface)',
                boxShadow: '0 24px 60px -16px rgba(0, 0, 0, 0.65)',
              }}
            >
              <div className="flex items-center justify-between gap-2 pb-2.5 text-xs" style={{ color: 'var(--royal-muted)' }}>
                <span className="font-medium" style={{ color: 'var(--gold-bright)' }}>
                  {lang === 'hi' ? 'लाइव स्मार्ट मिरर डेमो — स्लाइडर खिसकाएँ' : 'Live Smart Mirror — Drag Slider'}
                </span>
                <span className="font-mono-tabular">Banarasi Katan · ₹24,500</span>
              </div>

              <div style={{ filter: activeLightingMeta.filterCss }} className="transition-[filter] duration-200">
                <CompareSlider
                  beforeUrl={HERO_FOLDED_BOX}
                  afterUrl={HERO_BRIDAL_PORTRAIT}
                  beforeLabel={lang === 'hi' ? 'बंद साड़ी बॉक्स' : 'Folded Box'}
                  afterLabel={lang === 'hi' ? 'पहनने के बाद' : 'Draped on Bride'}
                  altText="Folded Banarasi crimson silk saree box unfolded onto an Indian bride"
                />
              </div>

              {/* Interactive Venue Lighting Preview Bar inside the Hero Mirror */}
              <div className="mt-3 space-y-2">
                <div className="flex items-center justify-between text-[11px]" style={{ color: 'var(--royal-muted)' }}>
                  <span className="inline-flex items-center gap-1.5 font-medium" style={{ color: 'var(--royal-ink)' }}>
                    <Sun className="h-3.5 w-3.5" style={{ color: 'var(--gold-bright)' }} aria-hidden="true" />
                    {lang === 'hi' ? 'मंडप / फंक्शन लाइट बदलकर देखें:' : 'Test Wedding Venue Lighting:'}
                  </span>
                </div>

                <div className="grid grid-cols-4 gap-1.5" role="group" aria-label="Preview venue lighting on bridal portrait">
                  {LIGHTING_PREVIEW_MODES.map((mode) => {
                    const active = heroLighting === mode.id;
                    return (
                      <button
                        key={mode.id}
                        type="button"
                        onClick={() => setHeroLighting(mode.id)}
                        aria-pressed={active}
                        className="rounded-sm border px-2 py-1.5 text-[11px] font-medium whitespace-nowrap truncate transition-colors"
                        style={{
                          borderColor: active ? 'var(--gold-bright)' : 'rgba(255,255,255,0.14)',
                          backgroundColor: active ? 'rgba(224, 183, 100, 0.2)' : 'rgba(255,255,255,0.03)',
                          color: active ? 'var(--gold-bright)' : 'var(--royal-muted)',
                        }}
                      >
                        {lang === 'hi' ? mode.labelHi : mode.labelEn}
                      </button>
                    );
                  })}
                </div>

                <p className="text-[11px] leading-snug" style={{ color: 'var(--royal-muted)' }}>
                  {lang === 'hi' ? activeLightingMeta.captionHi : activeLightingMeta.captionEn}
                </p>
              </div>
            </div>
          </div>
        </div>
      </section>

      {/* SECTION 2: THREE CLEAR DOORWAYS — ZERO VISITOR CONFUSION */}
      <section className="space-y-8">
        <div className="flex flex-wrap items-end justify-between gap-4 border-b pb-5" style={{ borderColor: 'var(--border)' }}>
          <div className="space-y-1.5 max-w-2xl">
            <p className="text-xs font-semibold tracking-wide" style={{ color: 'var(--gold)' }}>
              {lang === 'hi' ? 'आप किसके लिए उपयोग करना चाहते हैं?' : 'Choose Your Experience'}
            </p>
            <h2 className="font-display text-3xl sm:text-4xl font-semibold" style={{ color: 'var(--text-primary)', textWrap: 'balance' }}>
              {lang === 'hi'
                ? 'शादी के परिवारों, साड़ी की दुकानों और बड़े शोरूम — तीनों के लिए अलग-अलग खास अनुभव'
                : 'One Couture Platform, Tailored for Shoppers, Saree Counters & Flagship Showrooms'}
            </h2>
          </div>
        </div>

        <div className="grid grid-cols-1 md:grid-cols-3 gap-7">
          {/* Doorway 01: Brides, Grooms & Families */}
          <article
            className="couture-card flex flex-col justify-between border"
            style={{ backgroundColor: 'var(--bg-surface)', borderColor: 'var(--border)' }}
          >
            <div>
              <div className="aspect-[4/3] w-full overflow-hidden bg-[var(--bg-subtle)]">
                <img
                  src={PALACE_COUPLE_BANNER}
                  alt="Indian bride in maroon lehenga and groom in ivory sherwani"
                  referrerPolicy="no-referrer"
                  className="h-full w-full object-cover"
                />
              </div>
              <div className="p-6 space-y-2.5">
                <p className="text-xs font-medium" style={{ color: 'var(--gold)' }}>
                  {lang === 'hi' ? '01. दुल्हन, दूल्हा और परिवार' : '01. For Brides, Grooms & Families'}
                </p>
                <h3 className="font-display text-2xl font-semibold" style={{ color: 'var(--text-primary)' }}>
                  {lang === 'hi' ? 'वर्चुअल फिटिंग रूम और फैमिली वोट' : 'Personal Virtual Fitting & Family Vote'}
                </h3>
                <p className="text-sm leading-relaxed" style={{ color: 'var(--text-secondary)' }}>
                  {lang === 'hi'
                    ? 'अपनी फोटो अपलोड करें या अपनी जैसी कद-काठी वाला मॉडल चुनें। निवी, गुजराती या बंगाली साड़ी ड्रेप ट्राई करें और WhatsApp ग्रुप में रिश्तेदारों से वोट करवाएँ।'
                    : 'Upload your full-length photo or choose an authentic Indian body twin. Test 5 regional saree drapes and share a live WhatsApp poll with parents and sisters.'}
                </p>
              </div>
            </div>
            <div className="px-6 pb-6 pt-2">
              <button
                type="button"
                onClick={() => onNavigate('studio')}
                className="inline-flex w-full items-center justify-between rounded-sm px-4 py-3 text-xs font-semibold uppercase tracking-wider transition-colors"
                style={{ backgroundColor: 'var(--accent)', color: 'var(--accent-ink)' }}
              >
                <span className="inline-flex items-center gap-2 whitespace-nowrap">
                  <Users className="h-4 w-4" aria-hidden="true" />
                  {lang === 'hi' ? 'ट्राई-ऑन स्टूडियो खोलें' : 'Enter Virtual Try-On Studio'}
                </span>
                <ArrowRight className="h-4 w-4" aria-hidden="true" />
              </button>
            </div>
          </article>

          {/* Doorway 02: Saree Dukaan Counter Mode */}
          <article
            className="couture-card flex flex-col justify-between border"
            style={{ backgroundColor: 'var(--bg-surface)', borderColor: 'var(--border)' }}
          >
            <div>
              <div className="aspect-[4/3] w-full overflow-hidden bg-[var(--bg-subtle)]">
                <img
                  src={DUKAAN_COUNTER_PHOTO}
                  alt="Indian silk saree shopkeeper showing draped saree on counter tablet"
                  referrerPolicy="no-referrer"
                  className="h-full w-full object-cover"
                />
              </div>
              <div className="p-6 space-y-2.5">
                <p className="text-xs font-medium" style={{ color: 'var(--gold)' }}>
                  {lang === 'hi' ? '02. साड़ी दुकान और बाज़ार काउंटर' : '02. For Saree Shops & Bazaar Counters'}
                </p>
                <h3 className="font-display text-2xl font-semibold" style={{ color: 'var(--text-primary)' }}>
                  {lang === 'hi' ? 'बिना गड्डी खोले साड़ी दिखाएँ (दुकान मोड)' : 'Show Folded Sarees Without Unfolding'}
                </h3>
                <p className="text-sm leading-relaxed" style={{ color: 'var(--text-secondary)' }}>
                  {lang === 'hi'
                    ? 'ग्राहक की फोटो लिए बिना काउंटर के बंद साड़ी डिब्बे की फोटो खींचें, मॉडल पर ड्रेप दिखाएँ और 1-टैप में ग्राहक को ब्रांडेड WhatsApp पर्ची व मास्टरजी नाप भेजें।'
                    : 'Zero customer photo awkwardness. Snap any unopened saree packet on your phone or tablet, preview the drape on a body twin, and send a branded WhatsApp Parchi.'}
                </p>
              </div>
            </div>
            <div className="px-6 pb-6 pt-2">
              <button
                type="button"
                onClick={() => onNavigate('counter')}
                className="inline-flex w-full items-center justify-between rounded-sm border px-4 py-3 text-xs font-semibold uppercase tracking-wider transition-colors"
                style={{ borderColor: 'var(--accent)', color: 'var(--accent)' }}
              >
                <span className="inline-flex items-center gap-2 whitespace-nowrap">
                  <Store className="h-4 w-4" aria-hidden="true" />
                  {lang === 'hi' ? 'दुकान काउंटर मोड खोलें' : 'Open Dukaan Counter Mode'}
                </span>
                <ArrowRight className="h-4 w-4" aria-hidden="true" />
              </button>
            </div>
          </article>

          {/* Doorway 03: Flagship 9:16 Showroom Smart Mirror */}
          <article
            className="couture-card flex flex-col justify-between border"
            style={{ backgroundColor: 'var(--bg-surface)', borderColor: 'var(--border)' }}
          >
            <div>
              <div className="aspect-[4/3] w-full overflow-hidden bg-[var(--bg-subtle)]">
                <img
                  src={SHOWROOM_MIRROR_PHOTO}
                  alt="Luxury Indian bridal showroom with 9:16 vertical brass smart mirror"
                  referrerPolicy="no-referrer"
                  className="h-full w-full object-cover"
                />
              </div>
              <div className="p-6 space-y-2.5">
                <p className="text-xs font-medium" style={{ color: 'var(--gold)' }}>
                  {lang === 'hi' ? '03. बड़े ब्राइडल शोरूम और मॉल' : '03. For Flagship Bridal Showrooms'}
                </p>
                <h3 className="font-display text-2xl font-semibold" style={{ color: 'var(--text-primary)' }}>
                  {lang === 'hi' ? '9:16 टीवी स्मार्ट मिरर और सेल्समैन रिमोट' : '9:16 TV Smart Mirror & Phone Remote'}
                </h3>
                <p className="text-sm leading-relaxed" style={{ color: 'var(--text-secondary)' }}>
                  {lang === 'hi'
                    ? 'किसी भी 43–55 इंच वर्टिकल टीवी को स्मार्ट मिरर बनाएँ। सेल्समैन अपने फोन से 4-अंकों का कोड जोड़कर ग्राहक को बड़े पर्दे पर लहंगे और साड़ियाँ दिखा सकता है।'
                    : 'Turn any vertical 43–55 inch display into a full-length luxury mirror controlled from your salesman’s phone via instant 4-digit QR pairing.'}
                </p>
              </div>
            </div>
            <div className="px-6 pb-6 pt-2">
              <button
                type="button"
                onClick={() => onNavigate('kiosk')}
                className="inline-flex w-full items-center justify-between rounded-sm border px-4 py-3 text-xs font-semibold uppercase tracking-wider transition-colors"
                style={{ borderColor: 'var(--border-strong)', color: 'var(--text-primary)' }}
              >
                <span className="inline-flex items-center gap-2 whitespace-nowrap">
                  <Tv className="h-4 w-4" style={{ color: 'var(--gold)' }} aria-hidden="true" />
                  {lang === 'hi' ? '9:16 स्मार्ट मिरर चलाएँ' : 'Launch 9:16 Kiosk Mirror'}
                </span>
                <ArrowRight className="h-4 w-4" aria-hidden="true" />
              </button>
            </div>
          </article>
        </div>
      </section>

      {/* SECTION 3: CURATED ROYAL SHAADI & FESTIVE EDIT */}
      <section className="space-y-8">
        <div className="flex flex-wrap items-end justify-between gap-4 border-b pb-5" style={{ borderColor: 'var(--border)' }}>
          <div className="space-y-1.5">
            <p className="text-xs font-semibold tracking-wide" style={{ color: 'var(--gold)' }}>
              {lang === 'hi' ? 'शादी व उत्सव कलेक्शन — 1-क्लिक वर्चुअल ट्राई-ऑन' : 'Royal Wedding & Counter Edit'}
            </p>
            <h2 className="font-display text-3xl sm:text-4xl font-semibold" style={{ color: 'var(--text-primary)' }}>
              {lang === 'hi' ? 'पसंदीदा जोड़ा चुनें और तुरंत खुद पर ट्राई करें' : 'Select Any Couture Piece to Try On Instantly'}
            </h2>
          </div>

          {/* Interactive Category Filter Controls */}
          <div
            className="inline-flex flex-wrap items-center gap-1 border p-1"
            style={{ borderColor: 'var(--border)', backgroundColor: 'var(--bg-surface)' }}
            role="tablist"
            aria-label="Filter featured collection"
          >
            {(
              [
                ['featured', lang === 'hi' ? 'रॉयल खास' : 'Royal Edit'],
                ['sarees', lang === 'hi' ? 'बनारसी व सिल्क साड़ी' : 'Silk Sarees'],
                ['lehengas', lang === 'hi' ? 'ब्राइडल लहंगे' : 'Bridal Lehengas'],
                ['groom', lang === 'hi' ? 'दूल्हा शेरवानी' : 'Groom Sherwani'],
                ['counter', lang === 'hi' ? 'बंद काउंटर पैकेट' : 'Folded Boxes'],
              ] as [CuratedFilter, string][]
            ).map(([id, label]) => {
              const active = curatedFilter === id;
              return (
                <button
                  key={id}
                  type="button"
                  role="tab"
                  aria-selected={active}
                  onClick={() => setCuratedFilter(id)}
                  className="rounded-sm px-3 py-1.5 text-xs font-medium whitespace-nowrap shrink-0 transition-colors"
                  style={{
                    backgroundColor: active ? 'var(--accent)' : 'transparent',
                    color: active ? 'var(--accent-ink)' : 'var(--text-secondary)',
                  }}
                >
                  {label}
                </button>
              );
            })}
          </div>
        </div>

        <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-3 gap-7">
          {curatedItems.map((item) => (
            <article
              key={item.id}
              className="couture-card group flex flex-col justify-between border"
              style={{ backgroundColor: 'var(--bg-surface)', borderColor: 'var(--border)' }}
            >
              <div>
                <div className="relative aspect-[3/4] w-full overflow-hidden bg-[var(--bg-subtle)]">
                  <img
                    src={item.imageUrl}
                    alt={item.title}
                    loading="lazy"
                    decoding="async"
                    referrerPolicy="no-referrer"
                    className="h-full w-full object-cover object-top transition-transform duration-200 group-hover:scale-[1.02]"
                  />
                </div>

                <div className="p-5 space-y-1.5">
                  <p className="text-xs" style={{ color: 'var(--text-muted)' }}>
                    {item.garmentType} · {item.fabric}
                  </p>
                  <h3 className="font-display text-2xl font-semibold leading-snug" style={{ color: 'var(--text-primary)' }}>
                    {item.title}
                  </h3>
                  <div className="flex items-baseline justify-between gap-2 pt-1">
                    <span className="font-mono-tabular text-base font-semibold" style={{ color: 'var(--accent)' }}>
                      ₹{item.buyPrice.toLocaleString('en-IN')}
                    </span>
                    <span className="font-mono-tabular text-xs" style={{ color: 'var(--text-muted)' }}>
                      {lang === 'hi' ? `किराया ₹${item.rentPrice.toLocaleString('en-IN')}` : `Rent ₹${item.rentPrice.toLocaleString('en-IN')}`}
                    </span>
                  </div>
                </div>
              </div>

              <div className="px-5 pb-5">
                <button
                  type="button"
                  onClick={() => onTryOutfit(item)}
                  className="inline-flex w-full items-center justify-center gap-2 rounded-sm px-4 py-2.5 text-xs font-semibold uppercase tracking-wider whitespace-nowrap transition-colors"
                  style={{ backgroundColor: 'var(--accent)', color: 'var(--accent-ink)' }}
                >
                  <Sparkles className="h-3.5 w-3.5" aria-hidden="true" />
                  {lang === 'hi' ? 'इसे खुद पर ट्राई करें' : 'Try This Look in Mirror'}
                </button>
              </div>
            </article>
          ))}
        </div>

        <div className="flex justify-center pt-2">
          <button
            type="button"
            onClick={() => onNavigate('catalog')}
            className="inline-flex items-center gap-2 rounded-sm border px-6 py-3 text-xs font-semibold uppercase tracking-wider whitespace-nowrap transition-colors"
            style={{ borderColor: 'var(--border-strong)', color: 'var(--text-primary)', backgroundColor: 'var(--bg-surface)' }}
          >
            {lang === 'hi'
              ? `पूरा शोरूम कलेक्शन देखें (${catalog.length} परिधान)`
              : `Explore Complete Collection (${catalog.length} Pieces)`}
            <ArrowRight className="h-4 w-4" aria-hidden="true" />
          </button>
        </div>
      </section>

      {/* SECTION 4: AUTHENTIC INDIAN BODY TWINS — EVERY AGE, SKIN TONE & PROPORTION */}
      <section
        className="border p-6 sm:p-10 space-y-8"
        style={{ backgroundColor: 'var(--bg-surface)', borderColor: 'var(--border)' }}
      >
        <div className="flex flex-wrap items-end justify-between gap-4">
          <div className="space-y-1.5 max-w-2xl">
            <p className="text-xs font-semibold tracking-wide" style={{ color: 'var(--gold)' }}>
              {lang === 'hi' ? 'फोटो न देना चाहें? अपनी कद-काठी का मॉडल चुनें' : 'No Selfie Needed · Authentic Indian Proportions'}
            </p>
            <h2 className="font-display text-3xl sm:text-4xl font-semibold" style={{ color: 'var(--text-primary)', textWrap: 'balance' }}>
              {lang === 'hi'
                ? 'दुल्हन, दूल्हा, माता-पिता (50+) और बच्चों के लिए असली भारतीय मॉडल्स'
                : 'Try Outfits on Real Indian Body Twins Across Every Size, Complexion & Generation'}
            </h2>
          </div>

          <button
            type="button"
            onClick={() => onNavigate('studio')}
            className="inline-flex items-center gap-2 text-xs font-semibold uppercase tracking-wider whitespace-nowrap"
            style={{ color: 'var(--accent)' }}
          >
            {lang === 'hi' ? 'सभी 15 मॉडल देखें' : 'View All 15 Studio Models'}
            <ArrowRight className="h-4 w-4" aria-hidden="true" />
          </button>
        </div>

        <div className="grid grid-cols-2 sm:grid-cols-3 lg:grid-cols-6 gap-4">
          {spotlightModels.map((model) => (
            <button
              key={model.id}
              type="button"
              onClick={() => onSelectModelAndOpenStudio(model.id)}
              className="couture-card group text-left border focus-visible:outline-2 focus-visible:outline-offset-2"
              style={{ borderColor: 'var(--border)', backgroundColor: 'var(--bg-canvas)' }}
            >
              <div className="aspect-[3/4] w-full overflow-hidden bg-[var(--bg-subtle)]">
                <img
                  src={model.url}
                  alt={`${model.name} — ${model.bodyType}`}
                  loading="lazy"
                  decoding="async"
                  referrerPolicy="no-referrer"
                  className="h-full w-full object-cover object-top transition-transform duration-200 group-hover:scale-[1.03]"
                />
              </div>
              <div className="p-3 space-y-0.5">
                <p className="font-display text-lg font-semibold leading-tight" style={{ color: 'var(--text-primary)' }}>
                  {lang === 'hi' ? model.nameHi : model.name}
                </p>
                <p className="text-[11px] truncate" style={{ color: 'var(--text-secondary)' }}>
                  {model.size} · {model.height}
                </p>
                <p className="text-[11px] truncate" style={{ color: 'var(--gold)' }}>
                  {model.bodyType}
                </p>
              </div>
            </button>
          ))}
        </div>
      </section>
    </div>
  );
};
