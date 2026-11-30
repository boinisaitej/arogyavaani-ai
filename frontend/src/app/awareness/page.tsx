'use client';
import { useEffect, useState } from 'react';
import Navbar from '@/components/Navbar';
import { loadUserSettings, SETTINGS_CHANGE_EVENT, UserSettings } from '@/lib/settings';
import { getTranslations, SupportedLanguage } from '@/lib/i18n';

const API_BASE = '/api';

export default function AwarenessPage() {
  const [language, setLanguage] = useState<SupportedLanguage>('en');
  const [topics, setTopics] = useState<any[]>([]);
  const [query, setQuery] = useState('');
  const [kbResults, setKbResults] = useState<any[]>([]);
  const [kbTrace, setKbTrace] = useState<string[]>([]);
  const [searching, setSearching] = useState(false);

  useEffect(() => {
    const prefs = loadUserSettings();
    setLanguage(prefs.language || 'en');

    const onSettingsChange = (e: any) => {
      const detail: UserSettings = e.detail;
      if (detail?.language) setLanguage(detail.language);
    };
    window.addEventListener(SETTINGS_CHANGE_EVENT, onSettingsChange);
    return () => window.removeEventListener(SETTINGS_CHANGE_EVENT, onSettingsChange);
  }, []);

  useEffect(() => {
    fetch(`${API_BASE}/awareness?language=${language}`)
      .then((r) => (r.ok ? r.json() : null))
      .then((d) => {
        if (d?.topics) setTopics(d.topics);
      })
      .catch(() => {});
  }, [language]);

  async function searchKnowledge(e: React.FormEvent) {
    e.preventDefault();
    if (!query.trim()) return;
    setSearching(true);
    try {
      const res = await fetch(
        `${API_BASE}/knowledge/search?query=${encodeURIComponent(query)}&language=${language}`
      );
      if (res.ok) {
        const d = await res.json();
        setKbResults(d.results || []);
        setKbTrace(d.agent_trace || []);
      }
    } catch {}
    setSearching(false);
  }

  function speakText(text: string) {
    if (typeof window !== 'undefined' && 'speechSynthesis' in window) {
      window.speechSynthesis.cancel();
      const u = new SpeechSynthesisUtterance(text);
      u.lang = language === 'te' ? 'te-IN' : language === 'hi' ? 'hi-IN' : 'en-IN';
      window.speechSynthesis.speak(u);
    }
  }

  const t = getTranslations(language);

  return (
    <div className="min-h-screen bg-white text-black">
      <Navbar language={language} onLanguageChange={setLanguage} />
      <main className="max-w-4xl mx-auto p-4 sm:p-6 space-y-6">
        <div className="flex items-center gap-3 pb-3 border-b border-neutral-200">
          <div className="w-10 h-10 rounded-xl bg-black flex items-center justify-center border border-black shadow-sm">
            <svg width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="#dc2626" strokeWidth="3.2" strokeLinecap="round">
              <path d="M12 3v18M3 12h18" />
            </svg>
          </div>
          <div>
            <h1 className="text-2xl font-extrabold text-black tracking-tight">{t.awareness.title}</h1>
            <p className="text-xs text-neutral-600">{t.awareness.subtitle}</p>
          </div>
        </div>

        {/* Search Bar */}
        <form onSubmit={searchKnowledge} className="bg-white border border-black rounded-2xl p-2.5 flex gap-2">
          <input
            type="text"
            value={query}
            onChange={(e) => setQuery(e.target.value)}
            placeholder={t.awareness.searchPlaceholder}
            className="flex-1 px-3.5 py-2 border-0 text-sm text-black bg-transparent outline-none placeholder:text-neutral-400"
          />
          <button
            type="submit"
            disabled={searching || !query.trim()}
            className="px-5 py-2 bg-black hover:bg-neutral-800 disabled:bg-neutral-200 disabled:text-neutral-400 text-white rounded-xl text-xs font-bold transition-colors"
          >
            {searching ? 'Searching...' : 'Search RAG'}
          </button>
        </form>

        {kbResults.length > 0 && (
          <div className="bg-neutral-50 border border-black rounded-3xl p-5 space-y-3">
            <div className="flex justify-between items-center">
              <h2 className="font-extrabold text-black text-sm">Agentic RAG Retrieved Clinical Guidelines</h2>
              <button
                onClick={() => {
                  setKbResults([]);
                  setKbTrace([]);
                }}
                className="text-xs text-black font-semibold underline"
              >
                Clear Results
              </button>
            </div>
            {kbTrace.length > 0 && (
              <div className="flex flex-wrap gap-1.5 pt-1">
                {kbTrace.map((tr, idx) => (
                  <span
                    key={idx}
                    className="px-2.5 py-0.5 rounded-full bg-white border border-neutral-300 text-[10px] font-mono text-black"
                  >
                    {tr}
                  </span>
                ))}
              </div>
            )}
            <div className="space-y-2 pt-2">
              {kbResults.map((r, i) => (
                <div key={i} className="bg-white border border-neutral-300 rounded-2xl p-4 text-xs space-y-1.5">
                  <div className="flex justify-between items-center">
                    <span className="font-bold text-black text-sm">{r.title}</span>
                    <span className="text-[11px] font-semibold px-2 py-0.5 bg-neutral-100 rounded-full text-black">
                      Score: {Math.round(r.relevance * 100)}%
                    </span>
                  </div>
                  <p className="whitespace-pre-wrap text-neutral-800 leading-relaxed">{r.content}</p>
                  <p className="text-[10px] text-neutral-500 font-medium">Source: {r.source}</p>
                </div>
              ))}
            </div>
          </div>
        )}

        <div className="grid md:grid-cols-2 gap-4">
          {topics.map((topic) => (
            <div
              key={topic.id}
              className="bg-white rounded-3xl p-5 border border-black flex flex-col justify-between gap-3 shadow-xs hover:shadow-sm transition-shadow"
            >
              <div>
                <div className="flex items-start justify-between gap-2 mb-2">
                  <h3 className="font-bold text-black text-base">{topic.title}</h3>
                  <button
                    onClick={() => speakText(`${topic.title}. ${topic.summary}`)}
                    className="px-3 py-1 bg-white border border-black hover:bg-black hover:text-white text-black rounded-lg text-xs font-bold shrink-0 transition-colors"
                  >
                    Listen
                  </button>
                </div>
                <p className="text-xs text-neutral-700 leading-relaxed font-medium">{topic.summary}</p>
              </div>
              <div className="pt-2 border-t border-neutral-100 flex items-center justify-between text-[11px] text-neutral-500">
                <span>Source: {topic.source}</span>
                <span className="capitalize text-black font-semibold">{topic.category}</span>
              </div>
            </div>
          ))}
        </div>
      </main>
    </div>
  );
}
