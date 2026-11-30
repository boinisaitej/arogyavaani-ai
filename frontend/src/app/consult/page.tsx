'use client';
import { Suspense, useEffect, useState } from 'react';
import { useRouter, useSearchParams } from 'next/navigation';
import ConsultationView from '@/components/ConsultationView';
import { loadUserSettings, saveUserSettings } from '@/lib/settings';

const API_BASE = '/api';

function ConsultInner() {
  const router = useRouter();
  const searchParams = useSearchParams();
  const [consultationId, setConsultationId] = useState<string | null>(null);
  const [language, setLanguage] = useState<'en' | 'hi' | 'te'>('en');
  const [isDemo, setIsDemo] = useState(true);
  const [error, setError] = useState('');
  const quickPrompt = searchParams.get('quick') || '';

  useEffect(() => {
    const prefs = loadUserSettings();
    setLanguage(prefs.language);
    const paramId = searchParams.get('id');

    async function init() {
      try {
        const cfgRes = await fetch(`${API_BASE}/config/status`);
        const cfg = cfgRes.ok ? await cfgRes.json() : null;
        const demoMode = cfg ? cfg.mode === 'demo' : true;
        setIsDemo(demoMode);

        if (paramId) {
          const check = await fetch(`${API_BASE}/consultations/${paramId}`);
          if (check.ok) {
            setConsultationId(paramId);
            saveUserSettings({ lastConsultationId: paramId });
            return;
          }
        }

        const res = await fetch(`${API_BASE}/consultations`, {
          method: 'POST',
          headers: { 'Content-Type': 'application/json' },
          body: JSON.stringify({ language: prefs.language, is_demo: demoMode }),
        });
        if (!res.ok) throw new Error('Could not start consultation');
        const data = await res.json();
        setConsultationId(data.consultation.id);
        saveUserSettings({ lastConsultationId: data.consultation.id });
      } catch {
        setError('Unable to reach backend consultation service.');
      }
    }
    init();
  }, [searchParams]);

  if (error) {
    return (
      <div className="min-h-screen bg-white text-black flex flex-col items-center justify-center p-6 text-center">
        <p className="text-black font-semibold mb-4">{error}</p>
        <button onClick={() => router.push('/')} className="px-5 py-2 bg-black text-white rounded-xl font-semibold">
          Return Home
        </button>
      </div>
    );
  }

  if (!consultationId) {
    return (
      <div className="min-h-screen bg-white text-black flex items-center justify-center">
        <p className="text-black font-medium">Starting ArogyaVaani Voice Consultation...</p>
      </div>
    );
  }

  return (
    <ConsultationView
      consultationId={consultationId}
      language={language}
      onBack={() => router.push('/')}
      onLanguageChange={(l) => {
        const next = l as 'en' | 'hi' | 'te';
        setLanguage(next);
        saveUserSettings({ language: next });
      }}
      isDemo={isDemo}
      quickPrompt={quickPrompt}
    />
  );
}

export default function ConsultPage() {
  return (
    <Suspense fallback={<div className="min-h-screen bg-white text-black flex items-center justify-center">Loading consultation...</div>}>
      <ConsultInner />
    </Suspense>
  );
}
