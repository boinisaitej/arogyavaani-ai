'use client';
import { useEffect, useState } from 'react';
import Link from 'next/link';
import Navbar from '@/components/Navbar';
import { loadUserSettings, SETTINGS_CHANGE_EVENT, UserSettings } from '@/lib/settings';
import { getTranslations, SupportedLanguage } from '@/lib/i18n';

const API_BASE = '/api';

export default function HistoryPage() {
  const [items, setItems] = useState<any[]>([]);
  const [expandedId, setExpandedId] = useState<string | null>(null);
  const [loading, setLoading] = useState(true);
  const [language, setLanguage] = useState<SupportedLanguage>('en');

  useEffect(() => {
    const prefs = loadUserSettings();
    setLanguage(prefs.language || 'en');
    loadHistory();

    const onSettingsChange = (e: any) => {
      const detail: UserSettings = e.detail;
      if (detail?.language) setLanguage(detail.language);
    };
    window.addEventListener(SETTINGS_CHANGE_EVENT, onSettingsChange);
    return () => window.removeEventListener(SETTINGS_CHANGE_EVENT, onSettingsChange);
  }, []);

  async function loadHistory() {
    setLoading(true);
    try {
      const res = await fetch(`${API_BASE}/consultations`);
      if (res.ok) {
        const data = await res.json();
        setItems(data.consultations || []);
      }
    } catch {}
    setLoading(false);
  }

  async function deleteItem(id: string) {
    try {
      const res = await fetch(`${API_BASE}/consultations/${id}`, { method: 'DELETE' });
      if (res.ok) setItems((prev) => prev.filter((x) => x.id !== id));
    } catch {}
  }

  const t = getTranslations(language);

  return (
    <div className="min-h-screen bg-white text-black">
      <Navbar language={language} />
      <main className="max-w-4xl mx-auto p-4 sm:p-6 space-y-5">
        <div className="flex items-center justify-between flex-wrap gap-3 pb-3 border-b border-neutral-200">
          <div className="flex items-center gap-3">
            <div className="w-10 h-10 rounded-xl bg-black flex items-center justify-center border border-black shadow-sm">
              <svg width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="#dc2626" strokeWidth="3.2" strokeLinecap="round">
                <path d="M12 3v18M3 12h18" />
              </svg>
            </div>
            <div>
              <h1 className="text-2xl font-extrabold text-black tracking-tight">{t.history.title}</h1>
              <p className="text-xs text-neutral-600">{t.history.subtitle}</p>
            </div>
          </div>
          <Link
            href="/"
            className="px-4 py-2 bg-black text-white rounded-xl text-xs font-bold hover:bg-neutral-800 transition-colors"
          >
            + {t.history.startNew}
          </Link>
        </div>

        {loading ? (
          <p className="text-sm text-neutral-600">Loading history...</p>
        ) : items.length === 0 ? (
          <div className="bg-white border border-neutral-300 rounded-3xl p-10 text-center space-y-3">
            <h3 className="font-bold text-black text-base">{t.history.emptyTitle}</h3>
            <p className="text-neutral-600 text-xs max-w-md mx-auto">{t.history.emptyDesc}</p>
            <div className="pt-2">
              <Link
                href="/"
                className="px-5 py-2.5 bg-black text-white rounded-xl text-xs font-bold hover:bg-neutral-800"
              >
                {t.history.startNew}
              </Link>
            </div>
          </div>
        ) : (
          <div className="space-y-3">
            {items.map((item) => (
              <div
                key={item.id}
                className="bg-white border border-black rounded-3xl p-5 space-y-3 shadow-xs hover:shadow-sm transition-shadow"
              >
                <div className="flex items-start justify-between flex-wrap gap-3">
                  <div className="space-y-1">
                    <p className="font-extrabold text-black text-sm capitalize">
                      {item.symptoms?.length
                        ? item.symptoms.map((s: any) => s.name).join(', ')
                        : `Voice Session (${item.state})`}
                    </p>
                    <p className="text-xs text-neutral-600">
                      {item.created_at ? new Date(item.created_at).toLocaleString() : ''} • Care Level:{' '}
                      <span className="font-semibold text-black">
                        {(item.care_level || 'pending').replace(/_/g, ' ')}
                      </span>{' '}
                      • Lang: {item.language?.toUpperCase()}
                    </p>
                  </div>
                  <div className="flex gap-2 flex-wrap items-center">
                    <button
                      onClick={() => setExpandedId(expandedId === item.id ? null : item.id)}
                      className="px-3 py-1.5 bg-neutral-100 border border-neutral-300 hover:border-black text-black rounded-xl text-xs font-bold"
                    >
                      {expandedId === item.id ? 'Hide' : t.history.viewDetails}
                    </button>
                    <a
                      href={`${API_BASE}/consultations/${item.id}/summary/pdf`}
                      className="px-3.5 py-1.5 bg-black text-white rounded-xl text-xs font-bold hover:bg-neutral-800"
                    >
                      {t.history.downloadPdf}
                    </a>
                    <button
                      onClick={() => deleteItem(item.id)}
                      className="px-3 py-1.5 bg-white border border-neutral-300 text-neutral-600 hover:text-black rounded-xl text-xs font-bold"
                    >
                      Delete
                    </button>
                  </div>
                </div>

                {expandedId === item.id && (
                  <div className="pt-3 border-t border-neutral-200">
                    <pre className="text-xs bg-neutral-50 p-4 rounded-2xl whitespace-pre-wrap text-black border border-neutral-200 font-sans leading-relaxed">
                      {item.summary_text || 'Consultation summary is in progress.'}
                    </pre>
                  </div>
                )}
              </div>
            ))}
          </div>
        )}
      </main>
    </div>
  );
}
