'use client';
import { Suspense, useEffect, useState } from 'react';
import { useSearchParams } from 'next/navigation';
import Navbar from '@/components/Navbar';
import { loadUserSettings, SETTINGS_CHANGE_EVENT, UserSettings } from '@/lib/settings';
import { getTranslations, SupportedLanguage } from '@/lib/i18n';

const API_BASE = '/api';

function NavigationInner() {
  const searchParams = useSearchParams();
  const [cid, setCid] = useState<string | null>(null);
  const [location, setLocation] = useState('');
  const [nav, setNav] = useState<any>(null);
  const [language, setLanguage] = useState<SupportedLanguage>('en');

  useEffect(() => {
    const prefs = loadUserSettings();
    setLanguage(prefs.language || 'en');
    const id = searchParams.get('id') || prefs.lastConsultationId;
    setCid(id);
    if (id) loadNav(id, '');

    const onSettingsChange = (e: any) => {
      const detail: UserSettings = e.detail;
      if (detail?.language) setLanguage(detail.language);
    };
    window.addEventListener(SETTINGS_CHANGE_EVENT, onSettingsChange);
    return () => window.removeEventListener(SETTINGS_CHANGE_EVENT, onSettingsChange);
  }, [searchParams]);

  async function loadNav(id: string, loc: string) {
    try {
      const q = loc ? `?location=${encodeURIComponent(loc)}` : '';
      const res = await fetch(`${API_BASE}/consultations/${id}/navigation${q}`);
      if (res.ok) setNav(await res.json());
    } catch {}
  }

  const t = getTranslations(language);
  const fallbackMapUrl = `https://www.google.com/maps/search/${encodeURIComponent(
    `${nav?.care_level_label || 'Primary Health Centre'} ${location || 'near me'}`
  )}`;

  return (
    <div className="min-h-screen bg-white text-black">
      <Navbar language={language} />
      <main className="max-w-4xl mx-auto p-4 sm:p-6 space-y-6">
        <div className="flex items-center gap-3 pb-3 border-b border-neutral-200">
          <div className="w-10 h-10 rounded-xl bg-black flex items-center justify-center border border-black shadow-sm">
            <svg width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="#dc2626" strokeWidth="3.2" strokeLinecap="round">
              <path d="M12 3v18M3 12h18" />
            </svg>
          </div>
          <div>
            <h1 className="text-2xl font-extrabold text-black tracking-tight">{t.navigation.title}</h1>
            <p className="text-xs text-neutral-600">{t.navigation.subtitle}</p>
          </div>
        </div>

        {/* Recommended Destination Card */}
        <div className="bg-white rounded-3xl p-5 border border-black space-y-4 shadow-sm">
          <div className="flex items-center justify-between flex-wrap gap-2">
            <div>
              <p className="text-xs font-bold text-neutral-500 uppercase tracking-wide">
                Destination Tier
              </p>
              <h2 className="text-xl font-extrabold text-black mt-0.5">
                {nav?.care_level_label || 'Primary Health Centre (PHC)'}
              </h2>
            </div>
            <span className="px-3.5 py-1 rounded-full text-xs font-bold bg-black text-white uppercase border border-black">
              Urgency: {(nav?.urgency || 'within 1-2 days').replace(/_/g, ' ')}
            </span>
          </div>

          {nav?.reason && (
            <p className="text-xs text-neutral-700 bg-neutral-50 p-2.5 rounded-xl border border-neutral-200">
              <strong>Clinical Justification:</strong> {nav.reason}
            </p>
          )}

          {nav?.description && (
            <p className="text-sm text-black leading-relaxed font-medium">
              {nav.description}
            </p>
          )}

          <div className="pt-3 border-t border-neutral-200 flex flex-wrap gap-2 items-center">
            <input
              type="text"
              value={location}
              onChange={(e) => setLocation(e.target.value)}
              placeholder={t.navigation.searchPlaceholder}
              className="flex-1 min-w-[220px] px-3.5 py-2.5 border border-neutral-300 rounded-xl text-sm text-black bg-neutral-50 outline-none focus:border-black"
            />
            {cid && (
              <button
                onClick={() => loadNav(cid, location)}
                className="px-4 py-2.5 bg-white border border-black hover:bg-black hover:text-white text-black rounded-xl text-xs font-bold transition-colors"
              >
                Update Pin
              </button>
            )}
            <a
              href={nav?.map_search_url || fallbackMapUrl}
              target="_blank"
              rel="noopener noreferrer"
              className="px-5 py-2.5 bg-black hover:bg-neutral-800 text-white rounded-xl text-xs font-bold transition-colors"
            >
              {t.navigation.findFacilities} →
            </a>
          </div>

          <p className="text-[11px] text-neutral-500 italic">
            Zero Hallucination Guarantee: ArogyaVaani navigates to verified facility categories without fabricating clinic names or doctors.
          </p>
        </div>

        {/* Rural Healthcare Escalation Ladder */}
        <div className="bg-white rounded-3xl p-5 border border-neutral-300 space-y-4">
          <div className="flex items-center justify-between flex-wrap gap-2">
            <h3 className="font-extrabold text-black text-sm">{t.navigation.levelsTitle}</h3>
            <a
              href="tel:112"
              className="inline-flex items-center gap-1.5 px-3 py-1 rounded-full bg-[#dc2626] text-white text-[11px] font-extrabold hover:bg-[#b91c1c] shadow-sm transition-all active:scale-95"
            >
              <span className="w-2 h-2 rounded-full bg-white animate-pulse"></span>
              <span>{t.navigation.emergencyContacts}</span>
            </a>
          </div>

          <div className="grid sm:grid-cols-2 gap-3.5">
            {t.navigation.levels.map((tier, idx) => (
              <div
                key={idx}
                className="p-4 rounded-2xl border border-neutral-200 bg-neutral-50/70 hover:border-black transition-all space-y-2"
              >
                <div className="flex items-center justify-between">
                  <span className="font-extrabold text-xs text-black uppercase">{tier.tier}</span>
                  <span className="text-[10px] font-semibold px-2 py-0.5 rounded-full bg-white text-neutral-700 border border-neutral-300">
                    {tier.coverage}
                  </span>
                </div>
                <h4 className="font-bold text-sm text-black">{tier.name}</h4>
                <p className="text-xs text-neutral-700 leading-relaxed">{tier.description}</p>
                <div className="pt-2 border-t border-neutral-200 text-[11px] text-neutral-600 space-y-1">
                  <p><strong>Services:</strong> {tier.capabilities}</p>
                  <p><strong>When to visit:</strong> {tier.whenToVisit}</p>
                </div>
              </div>
            ))}
          </div>
        </div>
      </main>
    </div>
  );
}

export default function NavigationPage() {
  return (
    <Suspense
      fallback={
        <div className="min-h-screen bg-white text-black flex items-center justify-center">
          Loading care navigation...
        </div>
      }
    >
      <NavigationInner />
    </Suspense>
  );
}
