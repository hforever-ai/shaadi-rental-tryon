import React, { useEffect, useState } from 'react';
import { Cpu } from 'lucide-react';
import type { TryOnConnectorId, TryOnConnectorStatus } from '../types';
import { fetchConnectorsApi } from '../lib/apiClient';

interface ConnectorSelectProps {
  value: TryOnConnectorId;
  onChange: (next: TryOnConnectorId) => void;
  compact?: boolean;
}

const FALLBACK_OPTIONS: Array<{
  id: Exclude<TryOnConnectorId, 'auto'>;
  label: string;
  costHint: string;
}> = [
  { id: 'colab-gpu', label: 'Colab Dedicated GPU (FASHN v1.5)', costHint: '₹0 (Colab)' },
  { id: 'fashn-serverless', label: 'Serverless FASHN v1.5 (Modal / RunPod)', costHint: '~₹0.12' },
  { id: 'pruna', label: 'Pruna AI Turbo (p-image-edit)', costHint: '$0.008' },
  { id: 'byteplus-seedream', label: 'BytePlus Seedream 5.0/5.5', costHint: '$0.018' },
  { id: 'novita-qwen', label: 'Novita Qwen-Image-Edit', costHint: '$0.020' },
  { id: 'qwen-dashscope', label: 'Alibaba Qwen-Image (DashScope)', costHint: '$0.030' },
  { id: 'fal-klein', label: 'fal.ai FLUX.2 Klein / FASHN', costHint: '$0.009' },
  { id: 'nano-banana', label: 'Gemini Nano Banana (Explicit Opt-In)', costHint: '~₹2.85' },
];

export const ConnectorSelect: React.FC<ConnectorSelectProps> = ({ value, onChange, compact = false }) => {
  const [connectors, setConnectors] = useState<TryOnConnectorStatus[]>([]);
  const [allowBananaFallback, setAllowBananaFallback] = useState(false);

  useEffect(() => {
    let active = true;
    fetchConnectorsApi()
      .then((res) => {
        if (!active) return;
        setConnectors(res.connectors);
        setAllowBananaFallback(res.allowNanoBananaFallback);
      })
      .catch(() => {
        // Keep fallback options if endpoint temporarily unreachable
      });
    return () => {
      active = false;
    };
  }, []);

  const items = connectors.length
    ? connectors
    : FALLBACK_OPTIONS.map((o) => ({
        ...o,
        configured: false,
        online: false,
        supportsFoldedPacket: true,
        isPaidGemini: o.id === 'nano-banana',
      }));

  const liveCount = items.filter((c) => !c.isPaidGemini && c.online).length;

  return (
    <div>
      <div className="flex items-center justify-between gap-2">
        <label
          className="flex items-center gap-1.5 text-xs font-semibold uppercase tracking-wider"
          style={{ color: 'var(--text-secondary)' }}
        >
          <Cpu className="h-3.5 w-3.5" style={{ color: 'var(--gold)' }} />
          {compact ? 'AI Connector' : 'Try-On AI Connector'}
        </label>
        <span className="text-[10px] font-medium" style={{ color: liveCount > 0 ? 'var(--accent)' : 'var(--text-muted)' }}>
          {liveCount > 0 ? `${liveCount} Live Free/Cheap` : allowBananaFallback ? 'Chain Active' : 'No Banana Fallback'}
        </span>
      </div>
      <select
        aria-label="Select Virtual Try-On AI Connector"
        value={value}
        onChange={(e) => onChange(e.target.value as TryOnConnectorId)}
        className="mt-1.5 w-full rounded-sm border px-3 py-2 text-xs"
        style={{
          borderColor: 'var(--border)',
          backgroundColor: 'var(--bg-canvas)',
          color: 'var(--text-primary)',
        }}
      >
        <option value="auto">
          Auto — Free &amp; Cheap Connectors Only ({allowBananaFallback ? 'Banana Fallback ON' : 'Zero Banana Fallback'})
        </option>
        {items.map((c) => {
          const badge = c.online ? '● LIVE' : c.configured ? 'Configured' : 'Setup Needed';
          return (
            <option key={c.id} value={c.id}>
              {c.label} · {c.costHint} [{badge}]
            </option>
          );
        })}
      </select>
    </div>
  );
};
