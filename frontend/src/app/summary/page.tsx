'use client';
import { Suspense, useEffect, useState } from 'react';
import { useSearchParams } from 'next/navigation';
import Link from 'next/link';
import Navbar from '@/components/Navbar';
import { loadUserSettings, SETTINGS_CHANGE_EVENT, UserSettings } from '@/lib/settings';
import { getTranslations, SupportedLanguage } from '@/lib/i18n';

const API_BASE = '/api';

function SummaryInner() {
  const searchParams = useSearchParams();
  const [cid, setCid] = useState<string | null>(null);
  const [consultation, setConsultation] = useState<any>(null);
  const [navigation, setNavigation] = useState<any>(null);
  const [shareNote, setShareNote] = useState('');
  const [corrField, setCorrField] = useState<'onset' | 'severity' | 'duration'>('onset');
  const [corrValue, setCorrValue] = useState('');
  const [loading, setLoading] = useState(true);
  const [language, setLanguage] = useState<SupportedLanguage>('en');

  useEffect(() => {
    const prefs = loadUserSettings();
    setLanguage(prefs.language || 'en');
    const id = searchParams.get('id') || prefs.lastConsultationId;
    setCid(id);
    if (id) {
      loadSummaryData(id);
    } else {
      setLoading(false);
    }

    const onSettingsChange = (e: any) => {
      const detail: UserSettings = e.detail;
      if (detail?.language) {
        setLanguage(detail.language);
      }
    };
    window.addEventListener(SETTINGS_CHANGE_EVENT, onSettingsChange);
    return () => {
      window.removeEventListener(SETTINGS_CHANGE_EVENT, onSettingsChange);
    };
  }, [searchParams]);

  async function loadSummaryData(id: string) {
    setLoading(true);
    try {
      const [cRes, nRes] = await Promise.all([
        fetch(`${API_BASE}/consultations/${id}`),
        fetch(`${API_BASE}/consultations/${id}/navigation`),
      ]);
      if (cRes.ok) setConsultation(await cRes.json());
      if (nRes.ok) setNavigation(await nRes.json());
    } catch {}
    setLoading(false);
  }

  async function handleConfirm() {
    if (!cid) return;
    const res = await fetch(`${API_BASE}/consultations/${cid}/confirm`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ confirmed: true }),
    });
    if (res.ok) {
      const data = await res.json();
      setConsultation(data.consultation);
    }
  }

  async function handleCorrect(e: React.FormEvent) {
    e.preventDefault();
    if (!cid || !corrValue.trim()) return;
    const res = await fetch(`${API_BASE}/consultations/${cid}/correct`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ field: corrField, corrected_value: corrValue }),
    });
    if (res.ok) {
      const data = await res.json();
      setConsultation(data.consultation);
      setCorrValue('');
    }
  }

  function speakSummary() {
    if (!consultation?.summary_text || typeof window === 'undefined' || !('speechSynthesis' in window)) return;
    window.speechSynthesis.cancel();
    const u = new SpeechSynthesisUtterance(consultation.summary_text);
    u.lang = consultation.language === 'te' ? 'te-IN' : consultation.language === 'hi' ? 'hi-IN' : 'en-IN';
    window.speechSynthesis.speak(u);
  }

  async function shareSummary() {
    const text = consultation?.summary_text || '';
    if (!text) return;
    if (navigator.share) {
      try {
        await navigator.share({ title: 'ArogyaVaani Consultation Summary', text });
        return;
      } catch {}
    }
    try {
      await navigator.clipboard.writeText(text);
      setShareNote('Summary copied to clipboard to share with health officer.');
    } catch {
      setShareNote('Please use Download PDF to export your summary.');
    }
  }

  const t = getTranslations(language);

  return (
    <div className="min-h-screen bg-white text-black">
      <Navbar language={language} />
      <main className="max-w-4xl mx-auto p-4 sm:p-6 space-y-6">
        <div className="flex items-center justify-between flex-wrap gap-3 pb-3 border-b border-neutral-200">
          <div className="flex items-center gap-3">
            {/* Hospital Red Cross Badge */}
            <div className="w-10 h-10 rounded-xl bg-black flex items-center justify-center border border-black shadow-sm">
              <svg width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="#dc2626" strokeWidth="3.2" strokeLinecap="round">
                <path d="M12 3v18M3 12h18" />
              </svg>
            </div>
            <div>
              <h1 className="text-2xl font-extrabold text-black tracking-tight">{t.summary.title}</h1>
              <p className="text-xs text-neutral-600">{t.summary.subtitle}</p>
            </div>
          </div>

          {cid && (
            <div className="flex gap-2 flex-wrap">
              <button
                onClick={speakSummary}
                className="px-3.5 py-2 bg-white border border-black hover:bg-black hover:text-white text-black rounded-xl text-xs font-bold transition-colors"
              >
                Listen
              </button>
              <a
                href={`${API_BASE}/consultations/${cid}/summary/pdf`}
                className="px-3.5 py-2 bg-black hover:bg-neutral-800 text-white rounded-xl text-xs font-bold transition-colors"
              >
                {t.summary.downloadPdf}
              </a>
              <button
                onClick={shareSummary}
                className="px-3.5 py-2 bg-neutral-100 border border-neutral-300 hover:border-black text-black rounded-xl text-xs font-bold"
              >
                Share
              </button>
            </div>
          )}
        </div>

        {shareNote && (
          <div className="bg-neutral-100 border border-black text-black p-3 rounded-xl text-xs font-semibold">
            {shareNote}
          </div>
        )}

        {loading ? (
          <p className="text-black text-sm">Loading...</p>
        ) : !consultation ? (
          <div className="bg-white border border-neutral-300 rounded-3xl p-10 text-center space-y-4">
            <p className="text-neutral-600 text-sm">No active consultation found.</p>
            <Link
              href="/"
              className="inline-block px-5 py-2.5 bg-black text-white rounded-xl text-sm font-bold hover:bg-neutral-800 transition-colors"
            >
              {t.summary.newConsult}
            </Link>
          </div>
        ) : (
          <>
            <div className="grid sm:grid-cols-3 gap-4">
              <div className="bg-white rounded-2xl p-4 border border-black">
                <p className="text-xs text-neutral-600">{t.summary.patientDetails}</p>
                <p className="font-bold text-black text-sm capitalize mt-1">
                  {consultation.patient_relationship || 'Self'} • {consultation.patient_age_group || 'Adult'}
                </p>
              </div>
              <div className="bg-white rounded-2xl p-4 border border-black">
                <p className="text-xs text-neutral-600">{t.summary.recommendedTier}</p>
                <p className="font-bold text-black text-sm mt-1">
                  {navigation?.care_level_label || (consultation.care_level || 'Pending').replace(/_/g, ' ')}
                </p>
              </div>
              <div className="bg-white rounded-2xl p-4 border border-black">
                <p className="text-xs text-neutral-600">Confirmation</p>
                <p className="font-bold text-sm text-black mt-1">
                  {consultation.summary_confirmed ? 'Confirmed by Patient' : 'Awaiting Confirmation'}
                </p>
              </div>
            </div>

            {consultation.is_emergency && (
              <div className="bg-[#dc2626] text-white rounded-2xl p-4 font-bold text-sm border-2 border-[#b91c1c] emergency-flash flex items-center justify-between flex-wrap gap-3 shadow-lg">
                <span className="flex items-center gap-2">
                  <span className="w-2.5 h-2.5 rounded-full bg-white animate-pulse"></span>
                  {t.summary.emergencyRedFlags} — {t.summary.dialEmergency}
                </span>
                <a
                  href="tel:112"
                  className="bg-white text-[#dc2626] hover:bg-neutral-100 px-4 py-1.5 rounded-xl text-xs font-extrabold shadow-md active:scale-95 transition-all inline-flex items-center gap-1.5"
                >
                  <span className="w-2 h-2 rounded-full bg-[#dc2626] animate-pulse"></span>
                  Dial 112
                </a>
              </div>
            )}

            <div className="bg-white rounded-3xl p-5 border border-black space-y-4">
              <div className="flex items-center justify-between flex-wrap gap-2">
                <h2 className="font-extrabold text-black text-sm">{t.summary.reportedSymptoms}</h2>
                {!consultation.summary_confirmed && (
                  <button
                    onClick={handleConfirm}
                    className="px-3.5 py-1.5 bg-black text-white rounded-xl text-xs font-bold hover:bg-neutral-800"
                  >
                    Confirm Summary
                  </button>
                )}
              </div>
              {consultation.symptoms?.length ? (
                <div className="space-y-2">
                  {consultation.symptoms.map((s: any) => (
                    <div
                      key={s.id}
                      className="p-3.5 rounded-2xl bg-neutral-50 border border-neutral-300 text-sm flex flex-wrap justify-between items-center gap-2"
                    >
                      <div>
                        <span className="font-bold text-black capitalize">{s.name}</span>
                        <span className="text-xs text-neutral-600 block mt-0.5">
                          Onset: <strong>{s.onset || 'Unspecified'}</strong> • Severity: <strong>{s.severity || 'Unspecified'}</strong> • Duration: <strong>{s.duration || 'Unspecified'}</strong>
                        </span>
                      </div>
                      <span
                        className={`px-3 py-1 rounded-full text-xs font-bold border ${
                          s.confirmed ? 'bg-black text-white border-black' : 'bg-white text-black border-neutral-400'
                        }`}
                      >
                        {s.confirmed ? 'Confirmed' : 'Draft'}
                      </span>
                    </div>
                  ))}
                </div>
              ) : (
                <p className="text-sm text-neutral-600">{t.summary.noSymptomsRecorded}</p>
              )}

              <form
                onSubmit={handleCorrect}
                className="pt-3 border-t border-neutral-200 flex flex-wrap gap-2 items-center"
              >
                <select
                  value={corrField}
                  onChange={(e) => setCorrField(e.target.value as 'onset' | 'severity' | 'duration')}
                  className="px-3 py-2 rounded-xl border border-neutral-300 text-xs bg-white text-black font-semibold"
                >
                  <option value="onset">Correct Onset</option>
                  <option value="severity">Correct Severity</option>
                  <option value="duration">Correct Duration</option>
                </select>
                <input
                  type="text"
                  value={corrValue}
                  onChange={(e) => setCorrValue(e.target.value)}
                  placeholder="Enter corrected value (e.g. yesterday evening)"
                  className="flex-1 min-w-[200px] px-3.5 py-2 rounded-xl border border-neutral-300 text-xs text-black bg-neutral-50"
                />
                <button
                  type="submit"
                  className="px-4 py-2 bg-black text-white rounded-xl text-xs font-bold hover:bg-neutral-800 transition-colors"
                >
                  Update
                </button>
              </form>
            </div>

            {navigation && (
              <div className="bg-neutral-50 border border-black rounded-3xl p-5 space-y-3 text-sm">
                <div className="flex items-center justify-between flex-wrap gap-2">
                  <h3 className="font-extrabold text-black text-sm">{t.summary.recommendedActions}</h3>
                  <Link href={`/navigation?id=${cid}`} className="text-black underline text-xs font-bold">
                    Open Facility Navigation →
                  </Link>
                </div>
                <p className="text-neutral-800 font-medium leading-relaxed">{navigation.description}</p>
                {navigation.next_steps?.length > 0 && (
                  <ul className="list-disc pl-5 text-xs text-neutral-800 space-y-1">
                    {navigation.next_steps.map((st: string, i: number) => (
                      <li key={i}>{st}</li>
                    ))}
                  </ul>
                )}
              </div>
            )}

            <div className="text-[11px] text-neutral-500 text-center leading-relaxed px-4 pt-2">
              {t.summary.disclaimer}
            </div>
          </>
        )}
      </main>
    </div>
  );
}

export default function SummaryPage() {
  return (
    <Suspense
      fallback={
        <div className="min-h-screen bg-white text-black flex items-center justify-center">
          Loading summary...
        </div>
      }
    >
      <SummaryInner />
    </Suspense>
  );
}
