import React, { useState } from 'react';
import { Check, Copy, MonitorSmartphone, Terminal, X } from 'lucide-react';

interface PartnerApiModalProps {
  open: boolean;
  onClose: () => void;
  onOpenKiosk: () => void;
}

export const PartnerApiModal: React.FC<PartnerApiModalProps> = ({
  open,
  onClose,
  onOpenKiosk,
}) => {
  const [copied, setCopied] = useState(false);

  if (!open) return null;

  const origin = typeof window !== 'undefined' ? window.location.origin : 'https://your-showroom-host';

  const curlSnippet = `curl -X POST "${origin}/api/v1/tryon" \\
  -F "customer_photo=@guest_full_body.jpg" \\
  -F "garment_photo=@folded_banarasi_saree.jpg" \\
  -F "garment_type=Saree" \\
  -F "garmentPhotoType=folded-saree" \\
  -F "drape_style=gujarati-seedha" \\
  -F "blouse_style=matching-elbow"`;

  const copySnippet = async () => {
    try {
      await navigator.clipboard.writeText(curlSnippet);
      setCopied(true);
      window.setTimeout(() => setCopied(false), 1800);
    } catch {
      // ignore clipboard restriction
    }
  };

  return (
    <div
      role="dialog"
      aria-modal="true"
      aria-label="Showroom Kiosk and Partner API Guide"
      className="fixed inset-0 z-50 flex items-center justify-center bg-black/65 p-4 backdrop-blur-sm"
    >
      <div
        className="max-h-[90vh] w-full max-w-2xl overflow-y-auto rounded-sm border shadow-2xl"
        style={{
          backgroundColor: 'var(--bg-surface)',
          borderColor: 'var(--border)',
        }}
      >
        <div
          className="flex items-center justify-between border-b px-6 py-4"
          style={{ borderColor: 'var(--border)' }}
        >
          <div>
            <p className="text-[11px] font-semibold uppercase tracking-[0.18em]" style={{ color: 'var(--gold)' }}>
              Showroom Hardware &amp; API Integration
            </p>
            <h2 className="font-display text-2xl font-semibold" style={{ color: 'var(--text-primary)' }}>
              Connect Your Showroom Kiosk TV or Store App
            </h2>
          </div>
          <button
            type="button"
            onClick={onClose}
            aria-label="Close Partner API dialog"
            className="rounded-sm p-1.5"
            style={{ color: 'var(--text-secondary)' }}
          >
            <X className="h-5 w-5" />
          </button>
        </div>

        <div className="space-y-6 p-6">
          {/* 3-step Kiosk TV Hardware Setup */}
          <div className="grid gap-4 sm:grid-cols-3">
            <div className="border p-4" style={{ borderColor: 'var(--border)', backgroundColor: 'var(--bg-elevated)' }}>
              <p className="font-mono-tabular text-xs font-semibold" style={{ color: 'var(--gold)' }}>01 · VERTICAL TV</p>
              <h3 className="mt-1 text-sm font-semibold" style={{ color: 'var(--text-primary)' }}>
                Mount 43&quot;–55&quot; TV (9:16)
              </h3>
              <p className="mt-1 text-xs leading-relaxed" style={{ color: 'var(--text-secondary)' }}>
                Open the Kiosk TV tab in fullscreen Chrome on an Android TV, mini-PC, or smart mirror display.
              </p>
            </div>
            <div className="border p-4" style={{ borderColor: 'var(--border)', backgroundColor: 'var(--bg-elevated)' }}>
              <p className="font-mono-tabular text-xs font-semibold" style={{ color: 'var(--gold)' }}>02 · PAIR PHONE</p>
              <h3 className="mt-1 text-sm font-semibold" style={{ color: 'var(--text-primary)' }}>
                Scan QR on Salesman Phone
              </h3>
              <p className="mt-1 text-xs leading-relaxed" style={{ color: 'var(--text-secondary)' }}>
                Staff scans the live 4-digit pairing QR to control the TV mirror from the saree counter.
              </p>
            </div>
            <div className="border p-4" style={{ borderColor: 'var(--border)', backgroundColor: 'var(--bg-elevated)' }}>
              <p className="font-mono-tabular text-xs font-semibold" style={{ color: 'var(--gold)' }}>03 · INSTANT WIPE</p>
              <h3 className="mt-1 text-sm font-semibold" style={{ color: 'var(--text-primary)' }}>
                Take-Home QR &amp; Privacy
              </h3>
              <p className="mt-1 text-xs leading-relaxed" style={{ color: 'var(--text-secondary)' }}>
                Customers compare 3 sarees side-by-side, save their look, and wipe their photo in one tap.
              </p>
            </div>
          </div>

          {/* REST API Endpoint */}
          <div className="space-y-2">
            <div className="flex items-center justify-between">
              <div className="flex items-center gap-2 text-xs font-semibold uppercase tracking-wider" style={{ color: 'var(--text-primary)' }}>
                <Terminal className="h-4 w-4" style={{ color: 'var(--accent)' }} />
                Partner Try-On REST API (`POST /api/v1/tryon`)
              </div>
              <button
                type="button"
                onClick={copySnippet}
                className="inline-flex items-center gap-1.5 border px-2.5 py-1 text-xs font-medium"
                style={{ borderColor: 'var(--border)', color: 'var(--text-primary)' }}
              >
                {copied ? <Check className="h-3.5 w-3.5" /> : <Copy className="h-3.5 w-3.5" />}
                {copied ? 'Copied' : 'Copy cURL'}
              </button>
            </div>
            <pre
              className="overflow-x-auto border p-4 font-mono-tabular text-xs leading-relaxed"
              style={{
                backgroundColor: 'var(--bg-subtle)',
                borderColor: 'var(--border)',
                color: 'var(--text-primary)',
              }}
            >
              {curlSnippet}
            </pre>
            <p className="text-xs" style={{ color: 'var(--text-secondary)' }}>
              Also supports Kiosk pairing sync via <span className="font-mono-tabular">POST /api/v1/kiosk/sessions</span> and real-time TV streaming at <span className="font-mono-tabular">GET /api/v1/kiosk/sessions/:code/stream</span>.
            </p>
          </div>

          <div className="flex flex-wrap items-center justify-end gap-3 border-t pt-4" style={{ borderColor: 'var(--border)' }}>
            <button
              type="button"
              onClick={onClose}
              className="rounded-sm border px-4 py-2 text-xs font-semibold uppercase tracking-wider"
              style={{ borderColor: 'var(--border)', color: 'var(--text-primary)' }}
            >
              Close
            </button>
            <button
              type="button"
              onClick={() => {
                onClose();
                onOpenKiosk();
              }}
              className="inline-flex items-center gap-2 rounded-sm px-5 py-2 text-xs font-semibold uppercase tracking-wider"
              style={{ backgroundColor: 'var(--accent)', color: 'var(--accent-ink)' }}
            >
              <MonitorSmartphone className="h-4 w-4" />
              Launch Kiosk TV Mode
            </button>
          </div>
        </div>
      </div>
    </div>
  );
};
