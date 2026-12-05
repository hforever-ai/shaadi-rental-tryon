import React, { useState } from 'react';
import { MessageCircle, Printer, Scissors, X } from 'lucide-react';
import type { MasterjiSpecCard, OutfitItem, SareeDrapeStyle, StoreConfig } from '../types';
import { buildMasterjiWhatsAppUrl } from '../server/pureLogic';

interface MasterjiCardModalProps {
  open: boolean;
  onClose: () => void;
  outfit: OutfitItem | null;
  drapeStyle: SareeDrapeStyle;
  storeConfig: StoreConfig;
  defaultCustomerName?: string;
}

const BACK_NECK_STYLES = [
  'Deep Potli Button Back with Dori Latkan',
  'Temple Arch Keyhole Back',
  'Classic Round Deep Back',
  'Royal Boat Neck with Zari Border',
  'Sweetheart Bridal Back',
  'High-Neck Embroidered Bridal',
  'Mandarin Collar (Kurta / Sherwani)',
];

const SLEEVE_STYLES = [
  'Elbow Length with Zari Patti',
  '3/4th Traditional Bridal Sleeve',
  'Short Cap Sleeve',
  'Modern Sleeveless',
  'Full Sleeve Churidar Cuff',
];

export const MasterjiCardModal: React.FC<MasterjiCardModalProps> = ({
  open,
  onClose,
  outfit,
  drapeStyle,
  storeConfig,
  defaultCustomerName = '',
}) => {
  const [customerName, setCustomerName] = useState(defaultCustomerName);
  const [tailorPhone, setTailorPhone] = useState(storeConfig.whatsappNumber || '');
  const [blouseBackNeck, setBlouseBackNeck] = useState(BACK_NECK_STYLES[0]);
  const [sleeveStyle, setSleeveStyle] = useState(SLEEVE_STYLES[0]);
  const [bustInches, setBustInches] = useState('36');
  const [waistInches, setWaistInches] = useState('30');
  const [lengthInches, setLengthInches] = useState('14.5');
  const [shoulderInches, setShoulderInches] = useState('14');
  const [deliveryDate, setDeliveryDate] = useState('2026-12-18');
  const [notes, setNotes] = useState('Add soft cotton lining (astar), padded cups, and matching silk dori.');

  if (!open || !outfit) return null;

  const spec: MasterjiSpecCard = {
    storeName: storeConfig.storeName,
    customerName: customerName.trim() || 'Showroom Guest',
    outfitTitle: outfit.title,
    outfitId: outfit.id,
    garmentType: outfit.garmentType,
    fabric: outfit.fabric,
    blouseBackNeck,
    sleeveStyle,
    drapeOrSilhouette: `${drapeStyle.replace(/-/g, ' ')} style`,
    bustInches,
    waistInches,
    lengthInches,
    shoulderInches,
    deliveryDate,
    notes,
  };

  const whatsappUrl = buildMasterjiWhatsAppUrl(spec, tailorPhone);

  return (
    <div
      role="dialog"
      aria-modal="true"
      aria-label="Masterji Tailoring & Blouse Spec Card"
      className="fixed inset-0 z-50 flex items-center justify-center bg-black/65 p-4 backdrop-blur-sm overflow-y-auto"
    >
      <div
        className="my-auto w-full max-w-2xl rounded-sm border shadow-2xl"
        style={{ backgroundColor: 'var(--bg-surface)', borderColor: 'var(--border)' }}
      >
        <div className="flex items-center justify-between border-b px-5 py-4" style={{ borderColor: 'var(--border)' }}>
          <div className="flex items-center gap-2.5">
            <Scissors className="h-5 w-5" style={{ color: 'var(--gold)' }} />
            <div>
              <p className="text-[11px] font-semibold uppercase tracking-[0.16em]" style={{ color: 'var(--gold)' }}>
                MASTERJI TAILORING PARCHI · {storeConfig.storeName}
              </p>
              <h2 className="font-display text-2xl font-semibold" style={{ color: 'var(--text-primary)' }}>
                Blouse &amp; Tailoring Spec Card
              </h2>
            </div>
          </div>
          <button type="button" onClick={onClose} aria-label="Close Masterji Spec Card" style={{ color: 'var(--text-secondary)' }}>
            <X className="h-5 w-5" />
          </button>
        </div>

        <div className="space-y-4 p-5 max-h-[82vh] overflow-y-auto">
          {/* Outfit Summary Strip */}
          <div className="flex items-center gap-3 border p-3" style={{ borderColor: 'var(--border)', backgroundColor: 'var(--bg-elevated)' }}>
            <img src={outfit.imageUrl} alt={outfit.title} className="h-16 w-12 object-cover object-top border" style={{ borderColor: 'var(--border)' }} />
            <div className="min-w-0">
              <p className="font-mono-tabular text-[11px]" style={{ color: 'var(--gold)' }}>
                {outfit.id} · {outfit.garmentType}
              </p>
              <p className="truncate font-semibold text-sm" style={{ color: 'var(--text-primary)' }}>
                {outfit.title}
              </p>
              <p className="truncate text-xs" style={{ color: 'var(--text-secondary)' }}>
                {outfit.fabric}
              </p>
            </div>
          </div>

          <div className="grid grid-cols-1 gap-3 sm:grid-cols-2">
            <div>
              <label htmlFor="mj-guest" className="block text-xs font-semibold uppercase tracking-wider" style={{ color: 'var(--text-secondary)' }}>
                Customer Name
              </label>
              <input
                id="mj-guest"
                type="text"
                value={customerName}
                onChange={(e) => setCustomerName(e.target.value)}
                placeholder="e.g. Ananya Verma"
                className="mt-1 w-full rounded-sm border px-3 py-2 text-sm"
                style={{ borderColor: 'var(--border)', backgroundColor: 'var(--bg-canvas)', color: 'var(--text-primary)' }}
              />
            </div>
            <div>
              <label htmlFor="mj-phone" className="block text-xs font-semibold uppercase tracking-wider" style={{ color: 'var(--text-secondary)' }}>
                Masterji / Guest WhatsApp
              </label>
              <input
                id="mj-phone"
                type="tel"
                value={tailorPhone}
                onChange={(e) => setTailorPhone(e.target.value)}
                placeholder="919876543210"
                className="mt-1 w-full rounded-sm border px-3 py-2 font-mono-tabular text-sm"
                style={{ borderColor: 'var(--border)', backgroundColor: 'var(--bg-canvas)', color: 'var(--text-primary)' }}
              />
            </div>
          </div>

          <div className="grid grid-cols-1 gap-3 sm:grid-cols-2">
            <div>
              <label htmlFor="mj-neck" className="block text-xs font-semibold uppercase tracking-wider" style={{ color: 'var(--text-secondary)' }}>
                Blouse Back-Neck / Collar Cut
              </label>
              <select
                id="mj-neck"
                value={blouseBackNeck}
                onChange={(e) => setBlouseBackNeck(e.target.value)}
                className="mt-1 w-full rounded-sm border px-3 py-2 text-sm"
                style={{ borderColor: 'var(--border)', backgroundColor: 'var(--bg-canvas)', color: 'var(--text-primary)' }}
              >
                {BACK_NECK_STYLES.map((s) => (
                  <option key={s} value={s}>
                    {s}
                  </option>
                ))}
              </select>
            </div>
            <div>
              <label htmlFor="mj-sleeve" className="block text-xs font-semibold uppercase tracking-wider" style={{ color: 'var(--text-secondary)' }}>
                Sleeve Tailoring
              </label>
              <select
                id="mj-sleeve"
                value={sleeveStyle}
                onChange={(e) => setSleeveStyle(e.target.value)}
                className="mt-1 w-full rounded-sm border px-3 py-2 text-sm"
                style={{ borderColor: 'var(--border)', backgroundColor: 'var(--bg-canvas)', color: 'var(--text-primary)' }}
              >
                {SLEEVE_STYLES.map((s) => (
                  <option key={s} value={s}>
                    {s}
                  </option>
                ))}
              </select>
            </div>
          </div>

          {/* Standard Indian Inch Measurements */}
          <div className="grid grid-cols-2 gap-3 sm:grid-cols-4">
            {[
              ['Chest / Bust (in)', bustInches, setBustInches, 'mj-bust'],
              ['Waist (in)', waistInches, setWaistInches, 'mj-waist'],
              ['Length (in)', lengthInches, setLengthInches, 'mj-len'],
              ['Shoulder (in)', shoulderInches, setShoulderInches, 'mj-sh'],
            ].map(([label, val, setter, id]) => (
              <div key={id as string}>
                <label htmlFor={id as string} className="block text-[11px] font-semibold uppercase tracking-wider" style={{ color: 'var(--text-secondary)' }}>
                  {label as string}
                </label>
                <input
                  id={id as string}
                  type="text"
                  value={val as string}
                  onChange={(e) => (setter as React.Dispatch<React.SetStateAction<string>>)(e.target.value)}
                  className="mt-1 w-full rounded-sm border px-2.5 py-1.5 font-mono-tabular text-sm"
                  style={{ borderColor: 'var(--border)', backgroundColor: 'var(--bg-canvas)', color: 'var(--text-primary)' }}
                />
              </div>
            ))}
          </div>

          <div className="grid grid-cols-1 gap-3 sm:grid-cols-3">
            <div>
              <label htmlFor="mj-date" className="block text-xs font-semibold uppercase tracking-wider" style={{ color: 'var(--text-secondary)' }}>
                Trial / Delivery Date
              </label>
              <input
                id="mj-date"
                type="date"
                value={deliveryDate}
                onChange={(e) => setDeliveryDate(e.target.value)}
                className="mt-1 w-full rounded-sm border px-3 py-2 font-mono-tabular text-sm"
                style={{ borderColor: 'var(--border)', backgroundColor: 'var(--bg-canvas)', color: 'var(--text-primary)' }}
              />
            </div>
            <div className="sm:col-span-2">
              <label htmlFor="mj-notes" className="block text-xs font-semibold uppercase tracking-wider" style={{ color: 'var(--text-secondary)' }}>
                Masterji Instructions (Astar / Padding / Latkan / Fall-Pico)
              </label>
              <input
                id="mj-notes"
                type="text"
                value={notes}
                onChange={(e) => setNotes(e.target.value)}
                className="mt-1 w-full rounded-sm border px-3 py-2 text-sm"
                style={{ borderColor: 'var(--border)', backgroundColor: 'var(--bg-canvas)', color: 'var(--text-primary)' }}
              />
            </div>
          </div>

          <div className="flex flex-wrap items-center justify-end gap-2 border-t pt-4" style={{ borderColor: 'var(--border)' }}>
            <button
              type="button"
              onClick={() => window.print()}
              className="inline-flex items-center gap-1.5 rounded-sm border px-4 py-2 text-xs font-semibold uppercase tracking-wider"
              style={{ borderColor: 'var(--border-strong)', color: 'var(--text-primary)' }}
            >
              <Printer className="h-3.5 w-3.5" />
              Print Parchi
            </button>
            <a
              href={whatsappUrl}
              target="_blank"
              rel="noopener noreferrer"
              className="inline-flex items-center gap-1.5 rounded-sm px-5 py-2 text-xs font-semibold uppercase tracking-wider"
              style={{ backgroundColor: 'var(--accent)', color: 'var(--accent-ink)' }}
            >
              <MessageCircle className="h-3.5 w-3.5" />
              WhatsApp to Masterji
            </a>
          </div>
        </div>
      </div>
    </div>
  );
};
