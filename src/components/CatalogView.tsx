import React, { useEffect, useMemo, useState } from 'react';
import { Bookmark, Check, Crown, Search, Sparkles, X } from 'lucide-react';
import type { AppLang, AppTheme, BookingInquiry, OutfitItem } from '../types';
import { t } from '../i18n/translations';
import { createBookingApi } from '../lib/apiClient';
import { calculateOrderTotal, filterCatalog, getShowroomWorldData } from '../server/pureLogic';

interface CatalogViewProps {
  catalog: OutfitItem[];
  theme: AppTheme;
  wishlistIds: string[];
  onToggleWishlist: (outfitId: string) => void;
  onTryOutfit: (outfit: OutfitItem) => void;
  onBookingCreated: (booking: BookingInquiry) => void;
  lang: AppLang;
}

export const CatalogView: React.FC<CatalogViewProps> = ({
  catalog,
  theme,
  wishlistIds,
  onToggleWishlist,
  onTryOutfit,
  onBookingCreated,
  lang,
}) => {
  const [gender, setGender] = useState<'all' | 'Women' | 'Men'>('all');
  const [categoryTab, setCategoryTab] = useState<string>('all');
  const [onlyPackets, setOnlyPackets] = useState(false);
  const [search, setSearch] = useState('');

  const [bookingOutfit, setBookingOutfit] = useState<OutfitItem | null>(null);
  const [bookingMode, setBookingMode] = useState<'buy' | 'rent' | 'stitch'>('buy');
  const [customerName, setCustomerName] = useState('');
  const [phone, setPhone] = useState('');
  const [eventDate, setEventDate] = useState('2026-12-20');
  const [selectedSize, setSelectedSize] = useState('');
  const [bookingError, setBookingError] = useState<string | null>(null);
  const [bookingSuccess, setBookingSuccess] = useState<string | null>(null);
  const [submitting, setSubmitting] = useState(false);

  useEffect(() => {
    setGender('all');
    setCategoryTab('all');
    setOnlyPackets(false);
  }, [theme]);

  const worldOutfits = useMemo(
    () => getShowroomWorldData(theme, [], catalog).outfits,
    [theme, catalog],
  );

  const filtered = useMemo(() => {
    const base = filterCatalog(worldOutfits, {
      gender,
      onlyCounterPackets: onlyPackets,
      search,
    });
    if (categoryTab === 'all') return base;
    if (categoryTab === 'Saree') return base.filter((i) => i.garmentType === 'Saree');
    if (categoryTab === 'Lehenga') return base.filter((i) => i.garmentType === 'Lehenga' || i.garmentType === 'Gown');
    if (categoryTab === 'Groom') return base.filter((i) => ['Sherwani', 'Bandhgala', 'Suit & Tuxedo'].includes(i.garmentType));
    if (categoryTab === 'Kids') return base.filter((i) => i.garmentType.includes('Kids'));
    if (categoryTab === 'Elders') return base.filter((i) => !i.garmentType.includes('Kids'));
    return base;
  }, [worldOutfits, gender, onlyPackets, search, categoryTab]);

  const openBooking = (item: OutfitItem) => {
    setBookingOutfit(item);
    setBookingMode(item.rentPrice > 0 ? 'rent' : 'buy');
    setSelectedSize(item.sizes[0] || 'Free Size');
    setBookingError(null);
    setBookingSuccess(null);
  };

  const handleSubmitBooking = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!bookingOutfit) return;
    setBookingError(null);
    setBookingSuccess(null);

    if (!customerName.trim() || !phone.trim()) {
      setBookingError('Please enter guest full name and mobile number.');
      return;
    }

    setSubmitting(true);
    try {
      const data = await createBookingApi({
        outfitId: bookingOutfit.id,
        customerName: customerName.trim(),
        phone: phone.trim(),
        mode: bookingMode,
        eventDate,
        size: selectedSize,
      });
      onBookingCreated(data.booking);
      setBookingSuccess(`Confirmed ${data.booking.id} · Total ₹${data.booking.totalAmount.toLocaleString('en-IN')}`);
      setCustomerName('');
      setPhone('');
    } catch (err) {
      setBookingError(err instanceof Error ? err.message : 'Unable to confirm showroom reservation.');
    } finally {
      setSubmitting(false);
    }
  };

  const activePricing = bookingOutfit ? calculateOrderTotal(bookingOutfit, bookingMode) : null;

  const categoryButtons =
    theme === 'wedding'
      ? [
          { id: 'all', label: lang === 'hi' ? 'सभी शादी जोड़े' : 'All Wedding Couture' },
          { id: 'Saree', label: lang === 'hi' ? 'शाही साड़ियां' : 'Bridal Sarees' },
          { id: 'Lehenga', label: lang === 'hi' ? 'लहंगे व गाउन' : 'Lehengas & Gowns' },
          { id: 'Groom', label: lang === 'hi' ? 'शेरवानी व बंदगला' : 'Sherwani & Groom' },
        ]
      : theme === 'mirror'
        ? [
            { id: 'all', label: lang === 'hi' ? 'पूरा परिवार कलेक्शन' : 'All Family & Kids' },
            { id: 'Elders', label: lang === 'hi' ? 'माता-पिता व बुज़ुर्ग' : 'Elders & Family' },
            { id: 'Kids', label: lang === 'hi' ? 'बच्चों के कपड़े' : 'Kids Wear' },
          ]
        : [
            { id: 'all', label: lang === 'hi' ? 'सभी डेली व फॉर्मल' : 'All Daily & Formal' },
            { id: 'Saree', label: lang === 'hi' ? 'कॉटन साड़ी' : 'Cotton Sarees' },
          ];

  return (
    <div className="space-y-6">
      {theme === 'wedding' ? (
        <div
          className="royal-velvet-stage flex flex-col gap-4 border p-6 sm:p-7 md:flex-row md:items-end md:justify-between"
          style={{ borderColor: 'var(--gold)' }}
        >
          <div className="space-y-1.5">
            <p className="inline-flex items-center gap-1.5 text-[11px] font-semibold uppercase tracking-[0.2em]" style={{ color: 'var(--gold-bright)' }}>
              <Crown className="h-3.5 w-3.5" />
              {t(lang, 'heroEyebrowWedding')}
            </p>
            <h1 className="font-display text-4xl font-semibold" style={{ color: 'var(--royal-ink)' }}>
              {lang === 'hi' ? 'रॉयल शादी ब्राइडल व दूल्हा कलेक्शन' : 'Royal Shaadi Bridal & Groom Couture'}
            </h1>
            <p className="max-w-2xl text-xs sm:text-sm" style={{ color: 'var(--royal-muted)' }}>
              {worldOutfits.length} {lang === 'hi' ? 'चयनित शादी परिधान · खरीदें या 3-दिन के लिए किराये पर बुक करें' : 'curated bridal sarees, lehengas, reception gowns & zardosi sherwanis — Buy or 3-Day Wedding Rent'}
            </p>
          </div>

          <div className="relative w-full md:w-72">
            <Search className="pointer-events-none absolute left-3 top-1/2 h-4 w-4 -translate-y-1/2" style={{ color: 'var(--text-muted)' }} />
            <label htmlFor="catalog-search" className="sr-only">
              Search royal wedding collection
            </label>
            <input
              id="catalog-search"
              type="search"
              value={search}
              onChange={(e) => setSearch(e.target.value)}
              placeholder="Search Kanjeevaram, Lehenga, Sherwani..."
              className="w-full rounded-sm border py-2 pl-9 pr-3 text-sm"
              style={{
                borderColor: 'var(--gold)',
                backgroundColor: 'var(--bg-surface)',
                color: 'var(--text-primary)',
              }}
            />
          </div>
        </div>
      ) : (
        <div
          className={`flex flex-col gap-4 md:flex-row md:items-end md:justify-between ${
            theme === 'mirror' ? 'border p-6' : 'border-b pb-5'
          }`}
          style={{
            borderColor: theme === 'mirror' ? 'var(--gold)' : 'var(--border)',
            backgroundColor: theme === 'mirror' ? 'var(--bg-elevated)' : 'transparent',
          }}
        >
          <div className="space-y-1">
            <p className="text-[11px] font-semibold uppercase tracking-[0.2em]" style={{ color: 'var(--gold)' }}>
              {theme === 'mirror' ? t(lang, 'heroEyebrowMirror') : t(lang, 'heroEyebrowGeneral')}
            </p>
            <h1 className="font-display text-4xl font-semibold" style={{ color: 'var(--text-primary)' }}>
              {theme === 'mirror'
                ? lang === 'hi'
                  ? 'परिवार (50+) व किड्स कलेक्शन'
                  : 'Rajwada Family Elders & Kids Collection'
                : lang === 'hi'
                  ? 'डेली वियर, ऑफिस व फॉर्मल कलेक्शन'
                  : 'Daily, Office & Tailored Formal Collection'}
            </h1>
            <p className="max-w-2xl text-xs sm:text-sm" style={{ color: 'var(--text-secondary)' }}>
              {theme === 'mirror'
                ? `${worldOutfits.length} ${lang === 'hi' ? 'बड़े-बुज़ुर्गों व बच्चों के खास परिधान' : 'graceful sarees, kurtas & festive kids ensembles'}`
                : `${worldOutfits.length} ${lang === 'hi' ? 'सामान्य डेली कुर्ती, कॉटन साड़ी, शर्ट-पैंट, सूट व थान' : 'comfortable daily kurtis, cotton sarees, formal shirts, suits & unstitched thaans'}`}
            </p>
          </div>

          <div className="relative w-full md:w-72">
            <Search className="pointer-events-none absolute left-3 top-1/2 h-4 w-4 -translate-y-1/2" style={{ color: 'var(--text-muted)' }} />
            <label htmlFor="catalog-search" className="sr-only">
              Search collection
            </label>
            <input
              id="catalog-search"
              type="search"
              value={search}
              onChange={(e) => setSearch(e.target.value)}
              placeholder={theme === 'mirror' ? 'Search Paithani, Kasavu, Kids...' : 'Search Kurti, Shirt, Suit, Cotton...'}
              className="w-full rounded-sm border py-2 pl-9 pr-3 text-sm"
              style={{
                borderColor: 'var(--border)',
                backgroundColor: 'var(--bg-surface)',
                color: 'var(--text-primary)',
              }}
            />
          </div>
        </div>
      )}

      {/* Clean Filter Rail */}
      <div className="flex flex-wrap items-center justify-between gap-4 border-b pb-3" style={{ borderColor: 'var(--border)' }}>
        <div className="flex flex-wrap items-center gap-5">
          {categoryButtons.map((cat) => (
            <button
              key={cat.id}
              type="button"
              onClick={() => setCategoryTab(cat.id)}
              className="text-xs font-semibold uppercase tracking-wider transition-colors"
              style={{ color: categoryTab === cat.id ? 'var(--accent)' : 'var(--text-secondary)' }}
            >
              {cat.label}
            </button>
          ))}

          <span aria-hidden="true" style={{ color: 'var(--border-strong)' }}>|</span>

          {(['all', 'Women', 'Men'] as const).map((g) => (
            <button
              key={g}
              type="button"
              onClick={() => setGender(g)}
              className="text-xs font-medium"
              style={{ color: gender === g ? 'var(--accent)' : 'var(--text-secondary)' }}
            >
              {g === 'all'
                ? lang === 'hi'
                  ? 'सभी'
                  : 'All Genders'
                : g === 'Women'
                  ? lang === 'hi'
                    ? 'महिलाएं'
                    : 'Women'
                  : lang === 'hi'
                    ? 'पुरुष'
                    : 'Men'}
            </button>
          ))}
        </div>

        <label className="flex items-center gap-2 text-xs font-medium" style={{ color: 'var(--text-primary)' }}>
          <input
            type="checkbox"
            checked={onlyPackets}
            onChange={(e) => setOnlyPackets(e.target.checked)}
          />
          {lang === 'hi' ? 'सिर्फ फोल्डेड साड़ी / थान' : 'Folded Counter Packets Only'}
        </label>
      </div>

      {/* 3-Column Editorial Product Grid */}
      <div className="grid grid-cols-1 gap-7 sm:grid-cols-2 lg:grid-cols-3">
        {filtered.map((item) => {
          const wishlisted = wishlistIds.includes(item.id);
          return (
            <article
              key={item.id}
              className="group flex flex-col border transition-shadow hover:shadow-md"
              style={{
                backgroundColor: 'var(--bg-surface)',
                borderColor: 'var(--border)',
              }}
            >
              <div className="relative aspect-[3/4] w-full overflow-hidden bg-[var(--bg-subtle)]">
                <img
                  src={item.imageUrl}
                  alt={item.title}
                  className="h-full w-full object-cover object-top transition-transform duration-500 group-hover:scale-[1.03]"
                  loading="lazy"
                />
                <button
                  type="button"
                  onClick={() => onToggleWishlist(item.id)}
                  aria-label={wishlisted ? `Remove ${item.title} from shortlist` : `Shortlist ${item.title}`}
                  className="absolute right-3 top-3 flex h-8 w-8 items-center justify-center rounded-full border bg-white/90 text-neutral-900 backdrop-blur-xs transition-transform hover:scale-105"
                  style={{ borderColor: 'rgba(0,0,0,0.12)' }}
                >
                  <Bookmark className={`h-4 w-4 ${wishlisted ? 'fill-current text-[#7e1d2f]' : ''}`} />
                </button>
              </div>

              <div className="flex flex-1 flex-col justify-between p-4">
                <div className="space-y-1.5">
                  <p className="text-[11px] uppercase tracking-[0.14em]" style={{ color: 'var(--gold)' }}>
                    {item.designer} · {item.garmentType}
                  </p>
                  <h2 className="font-display text-xl font-semibold leading-snug" style={{ color: 'var(--text-primary)' }}>
                    {item.title}
                  </h2>
                  <p className="text-xs leading-relaxed" style={{ color: 'var(--text-secondary)' }}>
                    {item.fabric}
                  </p>
                </div>

                <div className="mt-4 space-y-3 border-t pt-3" style={{ borderColor: 'var(--border)' }}>
                  <div className="flex items-baseline justify-between font-mono-tabular text-xs">
                    <span style={{ color: 'var(--text-primary)' }}>
                      {t(lang, 'buyLabel')} <strong>₹{item.buyPrice.toLocaleString('en-IN')}</strong>
                    </span>
                    {item.rentPrice > 0 && (
                      <span style={{ color: 'var(--text-secondary)' }}>
                        {t(lang, 'rentLabel')} ₹{item.rentPrice.toLocaleString('en-IN')}
                      </span>
                    )}
                  </div>

                  <div className="grid grid-cols-2 gap-2">
                    <button
                      type="button"
                      onClick={() => onTryOutfit(item)}
                      className="inline-flex items-center justify-center gap-1.5 rounded-sm px-3 py-2 text-xs font-semibold uppercase tracking-wider"
                      style={{ backgroundColor: 'var(--accent)', color: 'var(--accent-ink)' }}
                    >
                      <Sparkles className="h-3.5 w-3.5" />
                      {lang === 'hi' ? 'पहनकर देखें' : 'Try On'}
                    </button>
                    <button
                      type="button"
                      onClick={() => openBooking(item)}
                      className="rounded-sm border px-3 py-2 text-xs font-semibold uppercase tracking-wider"
                      style={{ borderColor: 'var(--border-strong)', color: 'var(--text-primary)' }}
                    >
                      {lang === 'hi' ? 'बुक / खरीदें' : 'Reserve / Buy'}
                    </button>
                  </div>
                </div>
              </div>
            </article>
          );
        })}
      </div>

      {filtered.length === 0 && (
        <div className="border p-10 text-center" style={{ borderColor: 'var(--border)', backgroundColor: 'var(--bg-surface)' }}>
          <p className="font-display text-2xl font-semibold" style={{ color: 'var(--text-primary)' }}>
            No outfits match these filters
          </p>
          <button
            type="button"
            onClick={() => {
              setCategoryTab('all');
              setGender('all');
              setOnlyPackets(false);
              setSearch('');
            }}
            className="mt-3 text-xs font-semibold uppercase tracking-wider underline"
            style={{ color: 'var(--accent)' }}
          >
            Reset All Filters
          </button>
        </div>
      )}

      {/* Reserve / Buy / Custom Stitch Modal */}
      {bookingOutfit && (
        <div
          role="dialog"
          aria-modal="true"
          aria-label={`Reserve or purchase ${bookingOutfit.title}`}
          className="fixed inset-0 z-50 flex items-center justify-center bg-black/65 p-4 backdrop-blur-sm"
        >
          <div
            className="w-full max-w-md rounded-sm border shadow-2xl"
            style={{ backgroundColor: 'var(--bg-surface)', borderColor: 'var(--border)' }}
          >
            <div className="flex items-center justify-between border-b px-5 py-4" style={{ borderColor: 'var(--border)' }}>
              <div>
                <p className="text-[11px] font-semibold uppercase tracking-[0.16em]" style={{ color: 'var(--gold)' }}>
                  Showroom Reservation
                </p>
                <h2 className="font-display text-xl font-semibold" style={{ color: 'var(--text-primary)' }}>
                  {bookingOutfit.title}
                </h2>
              </div>
              <button type="button" onClick={() => setBookingOutfit(null)} aria-label="Close reservation dialog" style={{ color: 'var(--text-secondary)' }}>
                <X className="h-5 w-5" />
              </button>
            </div>

            <form onSubmit={handleSubmitBooking} className="space-y-4 p-5">
              <div className="flex flex-wrap gap-2">
                {(
                  [
                    ['buy', t(lang, 'buyLabel')],
                    ...(bookingOutfit.rentPrice > 0 ? [['rent', t(lang, 'rentLabel')] as const] : []),
                    ...(bookingOutfit.stitchingPrice > 0 || bookingOutfit.garmentPhotoType !== 'standard'
                      ? [['stitch', t(lang, 'stitchLabel')] as const]
                      : []),
                  ] as ['buy' | 'rent' | 'stitch', string][]
                ).map(([m, label]) => (
                  <button
                    key={m}
                    type="button"
                    onClick={() => setBookingMode(m)}
                    className="flex-1 rounded-sm border px-3 py-2 text-xs font-semibold"
                    style={{
                      borderColor: bookingMode === m ? 'var(--accent)' : 'var(--border)',
                      backgroundColor: bookingMode === m ? 'var(--accent-soft)' : 'transparent',
                      color: bookingMode === m ? 'var(--accent)' : 'var(--text-primary)',
                    }}
                  >
                    {label}
                  </button>
                ))}
              </div>

              <div className="grid grid-cols-2 gap-3">
                <div>
                  <label htmlFor="bk-name" className="block text-xs font-semibold" style={{ color: 'var(--text-secondary)' }}>
                    Guest Name
                  </label>
                  <input
                    id="bk-name"
                    type="text"
                    value={customerName}
                    onChange={(e) => setCustomerName(e.target.value)}
                    placeholder="e.g., Ananya Sharma"
                    className="mt-1 w-full rounded-sm border px-3 py-2 text-sm"
                    style={{ borderColor: 'var(--border)', backgroundColor: 'var(--bg-canvas)', color: 'var(--text-primary)' }}
                  />
                </div>
                <div>
                  <label htmlFor="bk-phone" className="block text-xs font-semibold" style={{ color: 'var(--text-secondary)' }}>
                    WhatsApp / Phone
                  </label>
                  <input
                    id="bk-phone"
                    type="tel"
                    value={phone}
                    onChange={(e) => setPhone(e.target.value)}
                    placeholder="9876543210"
                    className="mt-1 w-full rounded-sm border px-3 py-2 text-sm font-mono-tabular"
                    style={{ borderColor: 'var(--border)', backgroundColor: 'var(--bg-canvas)', color: 'var(--text-primary)' }}
                  />
                </div>
              </div>

              <div className="grid grid-cols-2 gap-3">
                <div>
                  <label htmlFor="bk-date" className="block text-xs font-semibold" style={{ color: 'var(--text-secondary)' }}>
                    Function / Pickup Date
                  </label>
                  <input
                    id="bk-date"
                    type="date"
                    value={eventDate}
                    onChange={(e) => setEventDate(e.target.value)}
                    className="mt-1 w-full rounded-sm border px-3 py-2 text-sm font-mono-tabular"
                    style={{ borderColor: 'var(--border)', backgroundColor: 'var(--bg-canvas)', color: 'var(--text-primary)' }}
                  />
                </div>
                <div>
                  <label htmlFor="bk-size" className="block text-xs font-semibold" style={{ color: 'var(--text-secondary)' }}>
                    Size / Fit
                  </label>
                  <select
                    id="bk-size"
                    value={selectedSize}
                    onChange={(e) => setSelectedSize(e.target.value)}
                    className="mt-1 w-full rounded-sm border px-3 py-2 text-sm"
                    style={{ borderColor: 'var(--border)', backgroundColor: 'var(--bg-canvas)', color: 'var(--text-primary)' }}
                  >
                    {bookingOutfit.sizes.map((s) => (
                      <option key={s} value={s}>
                        {s}
                      </option>
                    ))}
                  </select>
                </div>
              </div>

              {activePricing && (
                <div className="border p-3 font-mono-tabular text-xs space-y-1" style={{ borderColor: 'var(--border)', backgroundColor: 'var(--bg-subtle)' }}>
                  <div className="flex justify-between">
                    <span style={{ color: 'var(--text-secondary)' }}>Subtotal</span>
                    <span style={{ color: 'var(--text-primary)' }}>₹{activePricing.subtotal.toLocaleString('en-IN')}</span>
                  </div>
                  {activePricing.deposit > 0 && (
                    <div className="flex justify-between">
                      <span style={{ color: 'var(--text-secondary)' }}>Refundable Security Deposit</span>
                      <span style={{ color: 'var(--text-primary)' }}>₹{activePricing.deposit.toLocaleString('en-IN')}</span>
                    </div>
                  )}
                  <div className="flex justify-between border-t pt-1 font-semibold" style={{ borderColor: 'var(--border)', color: 'var(--accent)' }}>
                    <span>Total Payable</span>
                    <span>₹{activePricing.total.toLocaleString('en-IN')}</span>
                  </div>
                </div>
              )}

              {bookingError && (
                <p role="alert" className="border px-3 py-2 text-xs" style={{ borderColor: 'var(--accent)', backgroundColor: 'var(--accent-soft)', color: 'var(--accent)' }}>
                  {bookingError}
                </p>
              )}

              {bookingSuccess && (
                <p className="flex items-center gap-1.5 border px-3 py-2 text-xs font-medium" style={{ borderColor: 'var(--gold)', backgroundColor: 'var(--gold-soft)', color: 'var(--text-primary)' }}>
                  <Check className="h-4 w-4 shrink-0" style={{ color: 'var(--gold)' }} />
                  {bookingSuccess}
                </p>
              )}

              <div className="flex justify-end gap-2">
                <button
                  type="button"
                  onClick={() => setBookingOutfit(null)}
                  className="rounded-sm border px-4 py-2 text-xs font-semibold uppercase tracking-wider"
                  style={{ borderColor: 'var(--border)', color: 'var(--text-primary)' }}
                >
                  Close
                </button>
                <button
                  type="submit"
                  disabled={submitting}
                  className="rounded-sm px-5 py-2 text-xs font-semibold uppercase tracking-wider disabled:opacity-50"
                  style={{ backgroundColor: 'var(--accent)', color: 'var(--accent-ink)' }}
                >
                  {submitting ? 'Confirming...' : 'Confirm Inquiry'}
                </button>
              </div>
            </form>
          </div>
        </div>
      )}
    </div>
  );
};
