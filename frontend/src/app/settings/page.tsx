'use client';
import { useEffect, useState } from 'react';
import Navbar from '@/components/Navbar';
import { loadUserSettings, saveUserSettings, UserSettings, DEFAULT_SETTINGS, SETTINGS_CHANGE_EVENT } from '@/lib/settings';
import { getTranslations, SupportedLanguage } from '@/lib/i18n';

const API_BASE = '/api';

export default function SettingsPage() {
  const [prefs, setPrefs] = useState<UserSettings>(DEFAULT_SETTINGS);
  const [config, setConfig] = useState<any>(null);
  const [notice, setNotice] = useState('');

  useEffect(() => {
    setPrefs(loadUserSettings());
    fetch(`${API_BASE}/config/status`)
      .then((r) => (r.ok ? r.json() : null))
      .then((d) => {
        if (d) setConfig(d);
      })
      .catch(() => {});

    const onSettingsChange = (e: any) => {
      const detail: UserSettings = e.detail;
      if (detail) setPrefs(detail);
    };
    window.addEventListener(SETTINGS_CHANGE_EVENT, onSettingsChange);
    return () => window.removeEventListener(SETTINGS_CHANGE_EVENT, onSettingsChange);
  }, []);

  function updatePref<K extends keyof UserSettings>(key: K, val: UserSettings[K]) {
    const next = saveUserSettings({ [key]: val });
    setPrefs(next);
    const t = getTranslations(next.language);
    setNotice(t.settings.savedNotice);
  }

  async function purgeAllData() {
    try {
      const res = await fetch(`${API_BASE}/consultations`, { method: 'DELETE' });
      const data = res.ok ? await res.json() : { deleted_count: 0 };
      saveUserSettings({ lastConsultationId: null });
      setPrefs((p) => ({ ...p, lastConsultationId: null }));
      setNotice(`Cleared ${data.deleted_count ?? 0} locally stored consultation(s).`);
    } catch {
      setNotice('Could not reach backend to clear consultations.');
    }
  }

  const t = getTranslations(prefs.language);

  return (
    <div className={`min-h-screen ${prefs.highContrast ? 'bg-black text-white' : 'bg-white text-black'}`}>
      <Navbar language={prefs.language} onLanguageChange={(l) => updatePref('language', l)} />
      <main className="max-w-3xl mx-auto p-4 sm:p-6 space-y-6">
        <div className="flex items-center gap-3 pb-3 border-b border-neutral-200">
          <div className="w-10 h-10 rounded-xl bg-black flex items-center justify-center border border-black shadow-sm">
            <svg width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="#dc2626" strokeWidth="3.2" strokeLinecap="round">
              <path d="M12 3v18M3 12h18" />
            </svg>
          </div>
          <div>
            <h1 className="text-2xl font-extrabold tracking-tight">{t.settings.title}</h1>
            <p className="text-xs text-neutral-600">{t.settings.subtitle}</p>
          </div>
        </div>

        {notice && (
          <div className="bg-neutral-100 border border-black text-black px-4 py-2.5 rounded-2xl text-xs font-semibold">
            {notice}
          </div>
        )}

        <div className="bg-white text-black rounded-3xl border border-black p-5 space-y-4 shadow-sm">
          <h2 className="font-extrabold text-black text-sm">{t.settings.languageSection}</h2>
          <div className="flex items-center justify-between gap-4 flex-wrap">
            <span className="text-xs text-neutral-600">{t.settings.languageDesc}</span>
            <select
              value={prefs.language}
              onChange={(e) => updatePref('language', e.target.value as SupportedLanguage)}
              className="px-3.5 py-2 rounded-xl border border-neutral-300 text-xs bg-white text-black font-bold outline-none focus:border-black"
            >
              <option value="en">English (English)</option>
              <option value="hi">हिन्दी (Hindi)</option>
              <option value="te">తెలుగు (Telugu)</option>
            </select>
          </div>

          <div className="pt-3 border-t border-neutral-200 flex items-center justify-between gap-4 flex-wrap">
            <div>
              <span className="font-bold text-xs text-black block">{t.settings.speedLabel}</span>
              <span className="text-[11px] text-neutral-600">Current playback: {prefs.speechRate}x</span>
            </div>
            <select
              value={prefs.speechRate}
              onChange={(e) => updatePref('speechRate', parseFloat(e.target.value))}
              className="px-3.5 py-2 rounded-xl border border-neutral-300 text-xs bg-white text-black font-semibold outline-none focus:border-black"
            >
              <option value={0.8}>0.8x (Slower for clarity)</option>
              <option value={1.0}>1.0x (Standard speed)</option>
              <option value={1.2}>1.2x (Faster)</option>
            </select>
          </div>

          <div className="pt-3 border-t border-neutral-200 flex items-center justify-between gap-4 flex-wrap">
            <div>
              <span className="font-bold text-xs text-black block">{t.settings.llmSection}</span>
              <span className="text-[11px] text-neutral-600">{t.settings.llmDesc}</span>
            </div>
            <select
              value={prefs.llmProvider}
              onChange={(e) => updatePref('llmProvider', e.target.value as 'auto' | 'gemini' | 'sarvam')}
              className="px-3.5 py-2 rounded-xl border border-neutral-300 text-xs bg-white text-black font-semibold outline-none focus:border-black"
            >
              <option value="auto">Auto Router (ADK + Sarvam)</option>
              <option value="gemini">Google Gemini ADK</option>
              <option value="sarvam">Sarvam AI LLM</option>
            </select>
          </div>
        </div>

        <div className="bg-white text-black rounded-3xl border border-neutral-300 p-5 space-y-4">
          <h2 className="font-extrabold text-black text-sm">{t.settings.accessibilitySection}</h2>
          <label className="flex items-center justify-between cursor-pointer py-1">
            <span className="text-xs font-semibold text-black">{t.settings.largeTextLabel}</span>
            <input
              type="checkbox"
              checked={prefs.largeText}
              onChange={(e) => updatePref('largeText', e.target.checked)}
              className="w-4 h-4 accent-black cursor-pointer"
            />
          </label>
          <label className="flex items-center justify-between cursor-pointer py-1 border-t border-neutral-200 pt-3">
            <span className="text-xs font-semibold text-black">{t.settings.highContrastLabel}</span>
            <input
              type="checkbox"
              checked={prefs.highContrast}
              onChange={(e) => updatePref('highContrast', e.target.checked)}
              className="w-4 h-4 accent-black cursor-pointer"
            />
          </label>
          <label className="flex items-center justify-between cursor-pointer py-1 border-t border-neutral-200 pt-3">
            <span className="text-xs font-semibold text-black">{t.settings.showTranscriptLabel}</span>
            <input
              type="checkbox"
              checked={prefs.transcriptVisible}
              onChange={(e) => updatePref('transcriptVisible', e.target.checked)}
              className="w-4 h-4 accent-black cursor-pointer"
            />
          </label>
        </div>

        <div className="bg-white text-black rounded-3xl border border-neutral-300 p-5 space-y-3">
          <h2 className="font-extrabold text-black text-sm">Privacy &amp; Data Security</h2>
          <p className="text-xs text-neutral-600">
            System Mode: <strong className="text-black">{config?.mode_label || 'Standard'}</strong>
          </p>
          <p className="text-xs text-neutral-600">
            Voice STT/TTS: <strong className="text-black">{config?.services?.sarvam?.configured ? 'Sarvam AI Online' : 'Local Browser Engine'}</strong>
          </p>
          <p className="text-xs text-neutral-600 leading-relaxed">
            Patient PII is never logged or exposed. Raw audio streams are processed in memory and never stored permanently on disk.
          </p>
          <div className="pt-2">
            <button
              type="button"
              onClick={purgeAllData}
              className="px-4 py-2 border border-black bg-white hover:bg-black hover:text-white text-black text-xs font-bold rounded-xl transition-colors"
            >
              Clear Stored Consultations
            </button>
          </div>
        </div>
      </main>
    </div>
  );
}
