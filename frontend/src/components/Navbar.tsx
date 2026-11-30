'use client';
import { useEffect, useState } from 'react';
import Link from 'next/link';
import { usePathname } from 'next/navigation';
import { loadUserSettings, saveUserSettings, SETTINGS_CHANGE_EVENT, UserSettings } from '@/lib/settings';
import { getTranslations, SupportedLanguage } from '@/lib/i18n';

interface NavbarProps {
  language?: SupportedLanguage;
  onLanguageChange?: (lang: SupportedLanguage) => void;
  modeLabel?: string;
  isDemo?: boolean;
}

export default function Navbar({
  language: controlledLang,
  onLanguageChange,
  modeLabel,
  isDemo,
}: NavbarProps) {
  const pathname = usePathname();
  const [lang, setLang] = useState<SupportedLanguage>('en');
  const [isOnline, setIsOnline] = useState(true);
  const [highContrast, setHighContrast] = useState(false);
  const [mobileOpen, setMobileOpen] = useState(false);

  useEffect(() => {
    const prefs = loadUserSettings();
    const initialLang = controlledLang || prefs.language || 'en';
    setLang(initialLang);
    setHighContrast(prefs.highContrast);
    setIsOnline(typeof navigator !== 'undefined' ? navigator.onLine : true);

    const onOnline = () => setIsOnline(true);
    const onOffline = () => setIsOnline(false);
    const onSettingsChange = (e: any) => {
      const detail: UserSettings = e.detail;
      if (detail?.language && detail.language !== lang) {
        setLang(detail.language);
      }
      if (typeof detail?.highContrast === 'boolean') {
        setHighContrast(detail.highContrast);
      }
    };

    window.addEventListener('online', onOnline);
    window.addEventListener('offline', onOffline);
    window.addEventListener(SETTINGS_CHANGE_EVENT, onSettingsChange);

    return () => {
      window.removeEventListener('online', onOnline);
      window.removeEventListener('offline', onOffline);
      window.removeEventListener(SETTINGS_CHANGE_EVENT, onSettingsChange);
    };
  }, [controlledLang]);

  function handleLangChange(next: SupportedLanguage) {
    setLang(next);
    saveUserSettings({ language: next });
    onLanguageChange?.(next);
  }

  const t = getTranslations(lang);

  const NAV_ITEMS = [
    { href: '/', label: t.nav.home },
    { href: '/consult', label: t.nav.consult },
    { href: '/summary', label: t.nav.summary },
    { href: '/navigation', label: t.nav.careGuide },
    { href: '/history', label: t.nav.history },
    { href: '/awareness', label: t.nav.knowledge },
    { href: '/settings', label: t.nav.settings },
    { href: '/status', label: t.nav.status },
  ];

  return (
    <>
      <header
        className={`sticky top-0 z-50 border-b backdrop-blur-md transition-colors ${
          highContrast
            ? 'bg-black text-white border-white'
            : 'bg-white/95 text-black border-neutral-200'
        }`}
      >
        <div className="max-w-7xl mx-auto px-4 py-2.5 flex items-center justify-between gap-3">
          {/* Brand Logo with Hospital Red Cross */}
          <Link href="/" className="flex items-center gap-2.5 shrink-0 group">
            <div
              className={`w-9 h-9 rounded-xl flex items-center justify-center border transition-transform group-hover:scale-105 ${
                highContrast
                  ? 'bg-neutral-900 border-white'
                  : 'bg-black border-black shadow-sm'
              }`}
            >
              {/* Universal Hospital Red Cross */}
              <svg
                width="19"
                height="19"
                viewBox="0 0 24 24"
                fill="none"
                stroke="#dc2626"
                strokeWidth="3.2"
                strokeLinecap="round"
                className="drop-shadow-sm"
              >
                <path d="M12 3v18M3 12h18" />
              </svg>
            </div>
            <div>
              <span className="font-extrabold text-base tracking-tight block leading-tight text-black">
                ArogyaVaani AI
              </span>
              <span className={`text-[11px] block ${highContrast ? 'text-neutral-300' : 'text-neutral-600'}`}>
                {t.nav.brandSubtitle}
              </span>
            </div>
          </Link>

          {/* Desktop Nav Items Translated */}
          <nav className="hidden lg:flex items-center gap-1">
            {NAV_ITEMS.map((item) => {
              const active = pathname === item.href;
              return (
                <Link
                  key={item.href}
                  href={item.href}
                  className={`px-3 py-1.5 rounded-xl text-xs font-semibold transition-all border ${
                    active
                      ? highContrast
                        ? 'bg-white text-black border-white'
                        : 'bg-black text-white border-black'
                      : highContrast
                      ? 'text-neutral-200 border-transparent hover:border-neutral-600 hover:bg-neutral-900'
                      : 'text-neutral-700 border-transparent hover:text-black hover:bg-neutral-100'
                  }`}
                >
                  {item.label}
                </Link>
              );
            })}
          </nav>

          {/* Right Action Controls: Language Switcher & Emergency Call */}
          <div className="flex items-center gap-2">
            {/* Global Language Selector */}
            <div className="flex bg-neutral-100 border border-neutral-300 rounded-xl p-0.5">
              {(
                [
                  { code: 'en', label: 'EN' },
                  { code: 'hi', label: 'हिन्दी' },
                  { code: 'te', label: 'తెలుగు' },
                ] as const
              ).map(({ code, label }) => (
                <button
                  key={code}
                  type="button"
                  onClick={() => handleLangChange(code)}
                  className={`px-2.5 py-1 rounded-lg text-xs font-bold transition-all ${
                    lang === code
                      ? 'bg-black text-white shadow-xs'
                      : 'text-neutral-700 hover:text-black hover:bg-white'
                  }`}
                >
                  {label}
                </button>
              ))}
            </div>

            {/* Emergency 112 Button - Hospital Red Accent */}
            <a
              href="tel:112"
              className="px-3.5 py-2 rounded-xl text-xs font-extrabold border transition-all flex items-center gap-1.5 bg-[#dc2626] text-white border-[#dc2626] hover:bg-[#b91c1c] shadow-sm hover:shadow active:scale-95"
              aria-label="Call Emergency 112"
            >
              <span className="w-2 h-2 rounded-full bg-white animate-pulse"></span>
              <svg width="13" height="13" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2.5">
                <path d="M22 16.92v3a2 2 0 0 1-2.18 2 19.86 19.86 0 0 1-8.63-3.07 19.5 19.5 0 0 1-6-6A19.86 19.86 0 0 1 2.12 4.18 2 2 0 0 1 4.11 2h3a2 2 0 0 1 2 1.72c.12.96.36 1.9.7 2.81a2 2 0 0 1-.45 2.11L8.09 9.91a16 16 0 0 0 6 6l1.27-1.27a2 2 0 0 1 2.11-.45c.91.34 1.85.58 2.81.7A2 2 0 0 1 22 16.92z" />
              </svg>
              <span>{t.nav.emergency}</span>
            </a>

            {/* Mobile Menu Button */}
            <button
              type="button"
              onClick={() => setMobileOpen(!mobileOpen)}
              aria-label="Toggle Menu"
              className="lg:hidden px-2.5 py-1.5 rounded-xl border border-neutral-300 text-xs font-bold text-black"
            >
              {mobileOpen ? t.nav.close : t.nav.menu}
            </button>
          </div>
        </div>

        {/* Mobile Nav Drawer */}
        {mobileOpen && (
          <div className="lg:hidden border-t border-neutral-200 px-4 py-3 bg-white text-black grid grid-cols-2 sm:grid-cols-4 gap-2">
            {NAV_ITEMS.map((item) => {
              const active = pathname === item.href;
              return (
                <Link
                  key={item.href}
                  href={item.href}
                  onClick={() => setMobileOpen(false)}
                  className={`px-3 py-2 rounded-xl text-xs font-semibold text-center border ${
                    active ? 'bg-black text-white border-black' : 'bg-neutral-50 text-black border-neutral-200'
                  }`}
                >
                  {item.label}
                </Link>
              );
            })}
          </div>
        )}
      </header>

      {!isOnline && (
        <div className="bg-black text-white px-4 py-2 text-center text-xs font-semibold border-b border-neutral-800">
          {t.nav.offline}
        </div>
      )}

      {isDemo && pathname !== '/' && (
        <div className="bg-neutral-100 border-b border-neutral-300 px-4 py-1 text-center text-[11px] text-black font-medium">
          {modeLabel || 'Demo Mode — External AI services are not configured.'}
        </div>
      )}
    </>
  );
}
