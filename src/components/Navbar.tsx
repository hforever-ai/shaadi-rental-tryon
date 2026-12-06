import React, { useState } from 'react';
import { Menu, X } from 'lucide-react';
import type { AppLang, AppTab } from '../types';
import { t } from '../i18n/translations';
import { PWAInstallButton } from './PWAInstallButton';

interface NavbarProps {
  activeTab: AppTab;
  onTabChange: (tab: AppTab) => void;
  lang: AppLang;
  onLangChange: (lang: AppLang) => void;
  savedCount: number;
  storeName?: string;
  accountLabel?: string;
  onOpenTvMirror?: () => void;
}

export const Navbar: React.FC<NavbarProps> = ({
  activeTab,
  onTabChange,
  lang,
  onLangChange,
  savedCount,
  storeName = 'ShaadiVastra',
  accountLabel = 'Sign In / Admin',
  onOpenTvMirror,
}) => {
  const [mobileOpen, setMobileOpen] = useState(false);

  const navItems: { id: AppTab; label: string }[] = [
    { id: 'home', label: t(lang, 'navHome') },
    { id: 'studio', label: t(lang, 'navStudio') },
    { id: 'catalog', label: t(lang, 'navCatalog') },
    { id: 'counter', label: t(lang, 'navCounter') },
    {
      id: 'lookbook',
      label: savedCount > 0 ? `${t(lang, 'navLookbook')} (${savedCount})` : t(lang, 'navLookbook'),
    },
  ];

  const handleSelect = (id: AppTab) => {
    onTabChange(id);
    setMobileOpen(false);
  };

  return (
    <header
      className="sticky top-0 z-40 border-b backdrop-blur-md"
      style={{
        backgroundColor: 'color-mix(in srgb, var(--bg-canvas) 94%, transparent)',
        borderColor: 'var(--border)',
      }}
    >
      <div className="mx-auto flex h-[52px] md:h-16 max-w-[1440px] items-center justify-between gap-8 px-4 sm:px-6 lg:px-8">
        {/* Zone 1: Single-line Brand Wordmark */}
        <button
          type="button"
          onClick={() => handleSelect('home')}
          className="font-display text-2xl sm:text-[28px] font-semibold tracking-tight whitespace-nowrap shrink-0 focus-visible:outline-2 focus-visible:outline-offset-4"
          style={{ color: 'var(--text-primary)' }}
        >
          {storeName}
        </button>

        {/* Zone 2: 5 Concise Single-Line Navigation Links */}
        <nav aria-label="Primary navigation" className="hidden md:flex items-center gap-7">
          {navItems.map((item) => {
            const isActive = activeTab === item.id;
            return (
              <button
                key={item.id}
                type="button"
                onClick={() => handleSelect(item.id)}
                aria-current={isActive ? 'page' : undefined}
                className="relative py-5 text-sm font-medium whitespace-nowrap shrink-0 transition-colors hover:opacity-100 focus-visible:outline-2 focus-visible:outline-offset-2"
                style={{
                  color: isActive ? 'var(--accent)' : 'var(--text-secondary)',
                }}
              >
                {item.label}
                {isActive && (
                  <span
                    className="absolute inset-x-0 bottom-0 h-0.5"
                    style={{ backgroundColor: 'var(--accent)' }}
                  />
                )}
              </button>
            );
          })}
        </nav>

        {/* Zone 3: Single Primary Action */}
        <div className="flex items-center gap-2.5 shrink-0">
          {activeTab !== 'studio' && (
            <button
              type="button"
              onClick={() => handleSelect('studio')}
              className="hidden sm:inline-flex items-center justify-center rounded-sm px-4 py-2 text-xs font-semibold uppercase tracking-wider whitespace-nowrap shrink-0 transition-colors focus-visible:outline-2 focus-visible:outline-offset-2"
              style={{
                backgroundColor: 'var(--accent)',
                color: 'var(--accent-ink)',
              }}
            >
              {t(lang, 'startTryOn')}
            </button>
          )}

          <button
            type="button"
            onClick={() => setMobileOpen((prev) => !prev)}
            className="inline-flex md:hidden h-10 w-10 items-center justify-center rounded-sm border"
            style={{ borderColor: 'var(--border)', color: 'var(--text-primary)' }}
            aria-label={mobileOpen ? 'Close navigation menu' : 'Open navigation menu'}
            aria-expanded={mobileOpen}
          >
            {mobileOpen ? <X className="h-5 w-5" /> : <Menu className="h-5 w-5" />}
          </button>
        </div>
      </div>

      {/* Mobile Navigation Drawer */}
      {mobileOpen && (
        <div
          className="md:hidden border-t px-4 py-4 space-y-1.5"
          style={{
            backgroundColor: 'var(--bg-surface)',
            borderColor: 'var(--border)',
          }}
        >
          {navItems.map((item) => {
            const isActive = activeTab === item.id;
            return (
              <button
                key={item.id}
                type="button"
                onClick={() => handleSelect(item.id)}
                className="flex w-full items-center justify-between rounded-sm px-3 py-2.5 text-sm font-medium"
                style={{
                  backgroundColor: isActive ? 'var(--accent-soft)' : 'transparent',
                  color: isActive ? 'var(--accent)' : 'var(--text-primary)',
                }}
              >
                <span>{item.label}</span>
              </button>
            );
          })}

          <div className="grid grid-cols-2 gap-2 pt-2 border-t" style={{ borderColor: 'var(--border)' }}>
            <button
              type="button"
              onClick={() => handleSelect('kiosk')}
              className="rounded-sm border px-3 py-2.5 text-xs font-medium text-left"
              style={{ borderColor: 'var(--border)', color: 'var(--text-primary)' }}
            >
              9:16 Kiosk TV
            </button>
            <button
              type="button"
              onClick={() => handleSelect('admin')}
              className="rounded-sm border px-3 py-2.5 text-xs font-medium text-left truncate"
              style={{ borderColor: 'var(--border)', color: 'var(--text-primary)' }}
            >
              {accountLabel}
            </button>
          </div>

          <div className="pt-1">
            <PWAInstallButton
              lang={lang}
              variant="drawer"
              onOpenTvMirror={() => {
                setMobileOpen(false);
                onOpenTvMirror?.();
              }}
            />
          </div>

          <div className="flex items-center justify-between pt-2">
            <div className="inline-flex border p-0.5" style={{ borderColor: 'var(--border)' }}>
              <button
                type="button"
                onClick={() => onLangChange('en')}
                className="px-3 py-1 text-xs font-semibold"
                style={{
                  backgroundColor: lang === 'en' ? 'var(--accent)' : 'transparent',
                  color: lang === 'en' ? 'var(--accent-ink)' : 'var(--text-secondary)',
                }}
              >
                English
              </button>
              <button
                type="button"
                onClick={() => onLangChange('hi')}
                className="px-3 py-1 text-xs font-semibold"
                style={{
                  backgroundColor: lang === 'hi' ? 'var(--accent)' : 'transparent',
                  color: lang === 'hi' ? 'var(--accent-ink)' : 'var(--text-secondary)',
                }}
              >
                हिंदी
              </button>
            </div>

            {activeTab !== 'studio' && (
              <button
                type="button"
                onClick={() => handleSelect('studio')}
                className="rounded-sm px-4 py-2 text-xs font-semibold uppercase tracking-wider"
                style={{ backgroundColor: 'var(--accent)', color: 'var(--accent-ink)' }}
              >
                {t(lang, 'startTryOn')}
              </button>
            )}
          </div>
        </div>
      )}
    </header>
  );
};

