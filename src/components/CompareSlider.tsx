import React, { useState } from 'react';
import { MoveHorizontal } from 'lucide-react';

interface CompareSliderProps {
  beforeUrl: string;
  afterUrl: string;
  beforeLabel: string;
  afterLabel: string;
  altText: string;
}

export const CompareSlider: React.FC<CompareSliderProps> = ({
  beforeUrl,
  afterUrl,
  beforeLabel,
  afterLabel,
  altText,
}) => {
  const [position, setPosition] = useState(52);

  return (
    <div className="relative aspect-[3/4] w-full overflow-hidden select-none bg-[var(--bg-subtle)]">
      {/* After (Virtual Try-On) base layer */}
      <img
        src={afterUrl}
        alt={`${altText} — ${afterLabel}`}
        className="h-full w-full object-cover object-top"
        draggable={false}
      />

      {/* Before (Original Guest / Model) clipped layer */}
      <div
        className="absolute inset-0 overflow-hidden"
        style={{ clipPath: `inset(0 ${100 - position}% 0 0)` }}
      >
        <img
          src={beforeUrl}
          alt={`${altText} — ${beforeLabel}`}
          className="h-full w-full object-cover object-top"
          draggable={false}
        />
      </div>

      {/* Vertical Divider Line + Handle */}
      <div
        className="pointer-events-none absolute inset-y-0 w-0.5 bg-white/90 shadow"
        style={{ left: `${position}%` }}
      >
        <div
          className="absolute top-1/2 -translate-x-1/2 -translate-y-1/2 flex h-9 w-9 items-center justify-center rounded-full border shadow-lg"
          style={{
            backgroundColor: 'var(--bg-surface)',
            borderColor: 'var(--gold)',
            color: 'var(--accent)',
          }}
        >
          <MoveHorizontal className="h-4 w-4" />
        </div>
      </div>

      {/* Corner Labels */}
      <span className="pointer-events-none absolute left-3 top-3 bg-black/60 px-2.5 py-1 text-[11px] font-medium tracking-wide text-white backdrop-blur-xs">
        {beforeLabel}
      </span>
      <span className="pointer-events-none absolute right-3 top-3 bg-black/60 px-2.5 py-1 text-[11px] font-medium tracking-wide text-white backdrop-blur-xs">
        {afterLabel}
      </span>

      {/* Accessible full-surface range input */}
      <input
        type="range"
        min={5}
        max={95}
        value={position}
        onChange={(e) => setPosition(Number(e.target.value))}
        aria-label="Compare original photo and virtual try-on result"
        className="absolute inset-0 h-full w-full cursor-ew-resize opacity-0"
      />
    </div>
  );
};
