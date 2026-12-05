import React from 'react';
import { Bookmark, Grid, Home, Sparkles, Store } from 'lucide-react';
import type { AppLang, AppTab } from '../types';

interface MobileBottomNavProps {
  activeTab: AppTab;
  onTabChange: (tab: AppTab) => void;
  lang: AppLang;
  savedCount: number;
}

export const MobileBottomNav: React.FC<MobileBottomNavProps> = ({
  activeTab,
  onTabChange,
  lang,
  savedCount,
}) => {
  const isHi = lang === 'hi';

  const items: { id: AppTab; label: string; icon: React.ReactNode }[] = [
    {
      id: 'home',
      label: isHi ? 'होम' : 'Home',
      icon: <Home className="h-[18px] w-[18px]" />,
    },
    {
      id: 'studio',
      label: isHi ? 'ट्राई-ऑन' : 'Studio',
      icon: <Sparkles className="h-[18px] w-[18px]" />,
    },
    {
      id: 'counter',
      label: isHi ? 'दुकान' : 'Dukaan',
      icon: <Store className="h-[18px] w-[18px]" />,
    },
    {
      id: 'catalog',
      label: isHi ? 'कलेक्शन' : 'Catalog',
      icon: <Grid className="h-[18px] w-[18px]" />,
    },
    {
      id: 'lookbook',
      label:
        savedCount > 0
          ? `${isHi ? 'सेव्ड' : 'Saved'} (${savedCount})`
          : isHi
            ? 'सेव्ड'
            : 'Saved',
      icon: <Bookmark className="h-[18px] w-[18px]" />,
    },
  ];

  return (
    <nav
      aria-label={isHi ? 'मोबाइल ऐप नेविगेशन' : 'Mobile app navigation'}
      className="fixed bottom-0 left-0 right-0 z-40 border-t backdrop-blur-md md:hidden"
      style={{
        backgroundColor: 'color-mix(in srgb, var(--bg-surface) 95%, transparent)',
        borderColor: 'var(--border)',
        paddingBottom: 'env(safe-area-inset-bottom)',
      }}
    >
      <div className="grid h-14 grid-cols-5 items-center">
        {items.map((item) => {
          const active = activeTab === item.id;
          return (
            <button
              key={item.id}
              type="button"
              onClick={() => onTabChange(item.id)}
              aria-current={active ? 'page' : undefined}
              className="relative flex min-h-[44px] min-w-[44px] flex-col items-center justify-center gap-0.5 px-1 transition-colors"
              style={{
                color: active ? 'var(--accent)' : 'var(--text-secondary)',
              }}
            >
              {active && (
                <span
                  className="absolute inset-x-3 top-0 h-0.5"
                  style={{ backgroundColor: 'var(--accent)' }}
                />
              )}
              {item.icon}
              <span className="max-w-full truncate text-[10px] font-semibold tracking-tight whitespace-nowrap">
                {item.label}
              </span>
            </button>
          );
        })}
      </div>
    </nav>
  );
};
