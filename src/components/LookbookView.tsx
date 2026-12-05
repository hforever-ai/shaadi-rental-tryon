import React, { useState } from 'react';
import { Calendar, Download, Loader2, Scissors, Sparkles, Trash2, Users } from 'lucide-react';
import type { AppLang, BookingInquiry, OutfitItem, StoreConfig, TryOnResultRecord } from '../types';
import { t } from '../i18n/translations';
import { createFamilyPollApi } from '../lib/apiClient';
import { MasterjiCardModal } from './MasterjiCardModal';

interface LookbookViewProps {
  savedLooks: TryOnResultRecord[];
  onRemoveLook: (id: string) => void;
  wishlistItems: OutfitItem[];
  onTryOutfit: (outfit: OutfitItem) => void;
  onRemoveWishlist: (id: string) => void;
  bookings: BookingInquiry[];
  storeConfig: StoreConfig;
  onOpenPoll: (pollId: string) => void;
  lang: AppLang;
}

export const LookbookView: React.FC<LookbookViewProps> = ({
  savedLooks,
  onRemoveLook,
  wishlistItems,
  onTryOutfit,
  onRemoveWishlist,
  bookings,
  storeConfig,
  onOpenPoll,
  lang,
}) => {
  const [creatingPoll, setCreatingPoll] = useState(false);
  const [pollError, setPollError] = useState<string | null>(null);
  const [masterjiOutfit, setMasterjiOutfit] = useState<OutfitItem | null>(null);

  const canStartPoll = savedLooks.length >= 2 || wishlistItems.length >= 2;

  const handleStartFamilyVote = async () => {
    setCreatingPoll(true);
    setPollError(null);
    try {
      const options =
        savedLooks.length >= 2
          ? savedLooks.slice(0, 4).map((look, idx) => ({
              id: `opt-${idx + 1}`,
              outfitId: look.outfitId,
              title: look.outfitTitle,
              subtitle: `${look.drapeStyle.replace(/-/g, ' ')} drape`,
              price: wishlistItems.find((w) => w.id === look.outfitId)?.buyPrice ?? 0,
              imageUrl: look.resultDataUrl,
            }))
          : wishlistItems.slice(0, 4).map((item, idx) => ({
              id: `opt-${idx + 1}`,
              outfitId: item.id,
              title: item.title,
              subtitle: `${item.garmentType} · ${item.fabric}`,
              price: item.buyPrice,
              imageUrl: item.imageUrl,
            }));

      const poll = await createFamilyPollApi({
        title: `${storeConfig.storeName} — Family Lookbook Vote`,
        occasion: wishlistItems[0]?.occasion || 'Wedding & Festive',
        createdByLabel: 'Showroom Family Shortlist',
        options,
      });
      onOpenPoll(poll.id);
    } catch (err) {
      setPollError(err instanceof Error ? err.message : 'Could not create Family Vote poll.');
    } finally {
      setCreatingPoll(false);
    }
  };

  return (
    <div className="space-y-10">
      <div className="flex flex-wrap items-end justify-between gap-4 border-b pb-5" style={{ borderColor: 'var(--border)' }}>
        <div>
          <p className="text-[11px] font-semibold uppercase tracking-[0.2em]" style={{ color: 'var(--gold)' }}>
            PERSONAL BRIDAL &amp; FAMILY SHORTLIST
          </p>
          <h1 className="font-display text-4xl font-semibold" style={{ color: 'var(--text-primary)' }}>
            {t(lang, 'lookbookTitle')}
          </h1>
        </div>

        <button
          type="button"
          onClick={handleStartFamilyVote}
          disabled={!canStartPoll || creatingPoll}
          className="inline-flex items-center gap-2 rounded-sm px-4 py-2.5 text-xs font-semibold uppercase tracking-wider disabled:opacity-50"
          style={{ backgroundColor: 'var(--accent)', color: 'var(--accent-ink)' }}
        >
          {creatingPoll ? <Loader2 className="h-4 w-4 animate-spin" /> : <Users className="h-4 w-4" />}
          Start WhatsApp Family Vote
        </button>
      </div>

      {pollError && (
        <div
          role="alert"
          className="border px-4 py-2.5 text-xs"
          style={{ borderColor: 'var(--accent)', backgroundColor: 'var(--accent-soft)', color: 'var(--text-primary)' }}
        >
          {pollError}
        </div>
      )}

      {/* Saved Virtual Try-On Looks */}
      <section className="space-y-4">
        <h2 className="font-display text-2xl font-semibold" style={{ color: 'var(--text-primary)' }}>
          Saved Virtual Try-On Looks ({savedLooks.length})
        </h2>

        {savedLooks.length === 0 ? (
          <div className="border p-8 text-center" style={{ borderColor: 'var(--border)', backgroundColor: 'var(--bg-surface)' }}>
            <p className="text-sm" style={{ color: 'var(--text-secondary)' }}>
              No rendered looks saved yet. Generate a try-on in the Studio and tap Save to Lookbook to review looks with family.
            </p>
          </div>
        ) : (
          <div className="grid grid-cols-1 gap-6 sm:grid-cols-2 lg:grid-cols-3">
            {savedLooks.map((look) => (
              <div key={look.id} className="border" style={{ borderColor: 'var(--border)', backgroundColor: 'var(--bg-surface)' }}>
                <div className="aspect-[3/4] overflow-hidden bg-[var(--bg-subtle)]">
                  <img src={look.resultDataUrl} alt={look.outfitTitle} className="h-full w-full object-cover object-top" />
                </div>
                <div className="space-y-2 p-4">
                  <p className="font-display text-lg font-semibold" style={{ color: 'var(--text-primary)' }}>
                    {look.outfitTitle}
                  </p>
                  <p className="text-xs" style={{ color: 'var(--text-secondary)' }}>
                    {look.modelName} · {look.drapeStyle}
                  </p>
                  <div className="flex items-center justify-between pt-2">
                    <a
                      href={look.resultDataUrl}
                      download={`shaadivastra-${look.id}.png`}
                      className="inline-flex items-center gap-1 text-xs font-semibold uppercase tracking-wider"
                      style={{ color: 'var(--accent)' }}
                    >
                      <Download className="h-3.5 w-3.5" />
                      Download
                    </a>
                    <button
                      type="button"
                      onClick={() => onRemoveLook(look.id)}
                      aria-label={`Remove ${look.outfitTitle}`}
                      className="text-xs"
                      style={{ color: 'var(--text-muted)' }}
                    >
                      <Trash2 className="h-4 w-4" />
                    </button>
                  </div>
                </div>
              </div>
            ))}
          </div>
        )}
      </section>

      {/* Shortlisted Outfits */}
      <section className="space-y-4">
        <h2 className="font-display text-2xl font-semibold" style={{ color: 'var(--text-primary)' }}>
          Shortlisted Showroom Pieces ({wishlistItems.length})
        </h2>
        {wishlistItems.length === 0 ? (
          <div className="border p-8 text-center" style={{ borderColor: 'var(--border)', backgroundColor: 'var(--bg-surface)' }}>
            <p className="text-sm" style={{ color: 'var(--text-secondary)' }}>
              Bookmark outfits from the Catalog to build a family shortlist for your wedding functions.
            </p>
          </div>
        ) : (
          <div className="grid grid-cols-1 gap-5 sm:grid-cols-2 lg:grid-cols-4">
            {wishlistItems.map((item) => (
              <div key={item.id} className="border" style={{ borderColor: 'var(--border)', backgroundColor: 'var(--bg-surface)' }}>
                <div className="aspect-[3/4] overflow-hidden bg-[var(--bg-subtle)]">
                  <img src={item.imageUrl} alt={item.title} className="h-full w-full object-cover object-top" />
                </div>
                <div className="p-3 space-y-2">
                  <p className="truncate text-sm font-semibold" style={{ color: 'var(--text-primary)' }}>
                    {item.title}
                  </p>
                  <p className="font-mono-tabular text-xs" style={{ color: 'var(--gold)' }}>
                    ₹{item.buyPrice.toLocaleString('en-IN')}
                  </p>
                  <div className="flex items-center justify-between pt-1">
                    <div className="flex items-center gap-3">
                      <button
                        type="button"
                        onClick={() => onTryOutfit(item)}
                        className="inline-flex items-center gap-1 text-xs font-semibold uppercase tracking-wider"
                        style={{ color: 'var(--accent)' }}
                      >
                        <Sparkles className="h-3.5 w-3.5" />
                        Try On
                      </button>
                      <button
                        type="button"
                        onClick={() => setMasterjiOutfit(item)}
                        className="inline-flex items-center gap-1 text-xs font-medium"
                        style={{ color: 'var(--text-secondary)' }}
                      >
                        <Scissors className="h-3.5 w-3.5" style={{ color: 'var(--gold)' }} />
                        Masterji
                      </button>
                    </div>
                    <button
                      type="button"
                      onClick={() => onRemoveWishlist(item.id)}
                      aria-label={`Remove ${item.title} from shortlist`}
                      style={{ color: 'var(--text-muted)' }}
                    >
                      <Trash2 className="h-3.5 w-3.5" />
                    </button>
                  </div>
                </div>
              </div>
            ))}
          </div>
        )}
      </section>

      {/* Showroom Bookings & Inquiries */}
      <section className="space-y-4">
        <h2 className="font-display text-2xl font-semibold" style={{ color: 'var(--text-primary)' }}>
          Showroom Bookings &amp; Rental Reservations ({bookings.length})
        </h2>
        {bookings.length === 0 ? (
          <div className="border p-8 text-center" style={{ borderColor: 'var(--border)', backgroundColor: 'var(--bg-surface)' }}>
            <p className="text-sm" style={{ color: 'var(--text-secondary)' }}>
              No reservations confirmed yet. Use Reserve / Buy on any Catalog item to hold a piece for your wedding date.
            </p>
          </div>
        ) : (
          <div className="divide-y border" style={{ borderColor: 'var(--border)', backgroundColor: 'var(--bg-surface)' }}>
            {bookings.map((bk) => (
              <div key={bk.id} className="flex flex-wrap items-center justify-between gap-4 p-4">
                <div>
                  <p className="font-mono-tabular text-xs font-semibold" style={{ color: 'var(--gold)' }}>
                    {bk.id} · {bk.mode.toUpperCase()}
                  </p>
                  <p className="font-display text-xl font-semibold" style={{ color: 'var(--text-primary)' }}>
                    {bk.outfitTitle}
                  </p>
                  <p className="text-xs" style={{ color: 'var(--text-secondary)' }}>
                    {bk.customerName} · {bk.phone} · Size {bk.size}
                  </p>
                </div>
                <div className="text-right">
                  <p className="font-mono-tabular text-sm font-semibold" style={{ color: 'var(--accent)' }}>
                    ₹{bk.totalAmount.toLocaleString('en-IN')}
                  </p>
                  <p className="inline-flex items-center gap-1 font-mono-tabular text-xs" style={{ color: 'var(--text-secondary)' }}>
                    <Calendar className="h-3.5 w-3.5" />
                    {bk.eventDate}
                  </p>
                </div>
              </div>
            ))}
          </div>
        )}
      </section>

      <MasterjiCardModal
        open={masterjiOutfit !== null}
        onClose={() => setMasterjiOutfit(null)}
        outfit={masterjiOutfit}
        drapeStyle="nivi"
        storeConfig={storeConfig}
      />
    </div>
  );
};
