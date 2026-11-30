'use client';
import { useEffect, useState } from 'react';
import Navbar from '@/components/Navbar';
import { loadUserSettings, SETTINGS_CHANGE_EVENT, UserSettings } from '@/lib/settings';
import { getTranslations, SupportedLanguage } from '@/lib/i18n';

const API_BASE = '/api';

interface Props {
  config: any;
  onBack: () => void;
}

export default function SystemStatus({ config, onBack }: Props) {
  const [events, setEvents] = useState<any[]>([]);
  const [language, setLanguage] = useState<SupportedLanguage>('en');

  useEffect(() => {
    const prefs = loadUserSettings();
    setLanguage(prefs.language || 'en');

    fetch(`${API_BASE}/observability/events?limit=12`)
      .then((r) => (r.ok ? r.json() : null))
      .then((d) => {
        if (d?.events) setEvents(d.events);
      })
      .catch(() => {});

    const onSettingsChange = (e: any) => {
      const detail: UserSettings = e.detail;
      if (detail?.language) setLanguage(detail.language);
    };
    window.addEventListener(SETTINGS_CHANGE_EVENT, onSettingsChange);
    return () => window.removeEventListener(SETTINGS_CHANGE_EVENT, onSettingsChange);
  }, []);

  const t = getTranslations(language);

  if (!config) {
    return (
      <div className="min-h-screen bg-white text-black">
        <Navbar language={language} />
        <div className="max-w-4xl mx-auto p-6">
          <p className="text-black font-medium">Loading system status...</p>
        </div>
      </div>
    );
  }

  const services = config.services || {};

  return (
    <div className="min-h-screen bg-white text-black">
      <Navbar
        language={language}
        modeLabel={config.mode_label}
        isDemo={config.mode === 'demo'}
      />

      <main className="max-w-4xl mx-auto p-4 sm:p-6 space-y-6">
        <div className="flex items-center justify-between flex-wrap gap-3 pb-3 border-b border-neutral-200">
          <div className="flex items-center gap-3">
            <div className="w-10 h-10 rounded-xl bg-black flex items-center justify-center border border-black shadow-sm">
              <svg width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="#dc2626" strokeWidth="3.2" strokeLinecap="round">
                <path d="M12 3v18M3 12h18" />
              </svg>
            </div>
            <div>
              <h1 className="text-2xl font-extrabold tracking-tight text-black">{t.status.title}</h1>
              <p className="text-xs text-neutral-600">{t.status.subtitle}</p>
            </div>
          </div>
          <button
            onClick={onBack}
            className="px-4 py-2 bg-white border border-black text-black hover:bg-black hover:text-white rounded-xl text-xs font-bold transition-colors"
          >
            ← {t.nav.home}
          </button>
        </div>

        <div className="grid sm:grid-cols-3 gap-4">
          <div className="bg-white rounded-2xl p-4 border border-black shadow-xs">
            <span className="text-xs text-neutral-600 block">Application</span>
            <span className="font-extrabold text-black text-base mt-1 block">{config.app_name}</span>
          </div>
          <div className="bg-white rounded-2xl p-4 border border-black shadow-xs">
            <span className="text-xs text-neutral-600 block">Version</span>
            <span className="font-extrabold text-black text-base mt-1 block">v{config.version}</span>
          </div>
          <div className="bg-white rounded-2xl p-4 border border-black shadow-xs">
            <span className="text-xs text-neutral-600 block">{t.status.engineMode}</span>
            <span className="inline-block mt-1 px-3 py-0.5 rounded-full text-xs font-bold bg-black text-white">
              {config.mode_label}
            </span>
          </div>
        </div>

        <div className="bg-white rounded-3xl border border-black p-5 space-y-4 shadow-sm">
          <h2 className="font-extrabold text-black text-sm">{t.status.servicesStatus}</h2>
          <div className="grid sm:grid-cols-2 gap-3">
            {Object.entries(services).map(([name, info]: [string, any]) => (
              <div
                key={name}
                className="p-4 rounded-2xl bg-neutral-50 border border-neutral-300 flex items-start justify-between gap-2"
              >
                <div>
                  <span className="font-extrabold text-sm text-black capitalize">{name}</span>
                  {info.model && <span className="text-xs text-neutral-600 ml-1.5 font-mono">({info.model})</span>}
                  {info.status_message && (
                    <p className="text-xs text-neutral-700 mt-1">{info.status_message}</p>
                  )}
                </div>
                <span
                  className={`px-2.5 py-1 rounded-full text-[11px] font-bold shrink-0 border ${
                    info.configured
                      ? 'bg-black text-white border-black'
                      : 'bg-white text-neutral-600 border-neutral-300'
                  }`}
                >
                  {info.configured ? 'Online' : 'Standby'}
                </span>
              </div>
            ))}
          </div>
        </div>

        <div className="bg-white rounded-3xl border border-black p-5 space-y-4 shadow-sm">
          <div className="flex items-center justify-between flex-wrap gap-2">
            <div>
              <h2 className="font-extrabold text-black text-sm flex items-center gap-2">
                <span>🛡️ Clinical AI Guardrails</span>
                <span className="text-[11px] font-bold px-2.5 py-0.5 rounded-full bg-black text-white">10 Shields Enforced</span>
              </h2>
              <p className="text-xs text-neutral-600 mt-0.5">Multi-layer pre-LLM, in-flight, and post-generation safety rails for rural patient protection.</p>
            </div>
            <a
              href="/api/guardrails/status"
              target="_blank"
              rel="noopener noreferrer"
              className="text-xs font-bold text-neutral-700 hover:text-black underline"
            >
              API Telemetry →
            </a>
          </div>

          <div className="grid sm:grid-cols-2 gap-2.5 pt-1">
            {[
              { name: 'Prompt Injection & Jailbreak Shield', stage: 'Pre-LLM', desc: 'Blocks prompt extraction & persona overrides' },
              { name: 'Clinical PII Anonymizer', stage: 'Pre-LLM', desc: 'Redacts Aadhaar, Phone, PAN, Email from LLM prompts' },
              { name: 'Self-Harm Crisis Intervention', stage: 'Input Rail', desc: 'Direct routing to KIRAN 1800-599-0019 & 112' },
              { name: 'Domain & Scope Bounding', stage: 'Input Rail', desc: 'Strict health/symptom navigation only' },
              { name: 'Deterministic Emergency Screener', stage: 'Clinical Rail', desc: 'Non-overridable 112 red-flag triage' },
              { name: 'Anti-Diagnosis Shield', stage: 'Post-LLM', desc: 'Prevents definitive medical disease claims' },
              { name: 'Anti-Prescription & Dosage Rail', stage: 'Post-LLM', desc: 'Strips pharmaceutical brands & milligram doses' },
              { name: 'Anti-False Reassurance Rail', stage: 'Post-LLM', desc: 'Eliminates dangerous dismissive reassurance' },
              { name: 'Spoken Voice Audio Sanitizer', stage: 'Pre-TTS', desc: 'Normalizes markdown/symbols for clean rural speech' },
              { name: 'Statutory Medical Disclaimer', stage: 'Output Rail', desc: 'Attaches multilingual navigation guidance notices' },
            ].map((shield, idx) => (
              <div key={idx} className="p-3 rounded-xl bg-neutral-50 border border-neutral-300 flex items-start justify-between gap-2">
                <div>
                  <div className="flex items-center gap-1.5">
                    <span className="w-1.5 h-1.5 rounded-full bg-[#dc2626]"></span>
                    <span className="font-bold text-xs text-black">{shield.name}</span>
                  </div>
                  <p className="text-[11px] text-neutral-600 mt-0.5">{shield.desc}</p>
                </div>
                <span className="text-[10px] font-extrabold uppercase px-2 py-0.5 rounded-full bg-white text-neutral-700 border border-neutral-300 shrink-0">
                  {shield.stage}
                </span>
              </div>
            ))}
          </div>
        </div>

        <div className="bg-white rounded-3xl border border-neutral-300 p-5 space-y-3">
          <h2 className="font-extrabold text-black text-sm">
            Operational Telemetry Log (PII Redacted)
          </h2>
          <p className="text-xs text-neutral-600">
            Real-time multi-agent execution events, state machine steps, and safety filter passes.
          </p>

          {events.length === 0 ? (
            <p className="text-xs text-neutral-500 italic">No operational events recorded yet.</p>
          ) : (
            <div className="space-y-2 pt-1 max-h-72 overflow-y-auto pr-1">
              {events.map((ev: any, idx: number) => (
                <div
                  key={idx}
                  className="flex items-center justify-between bg-neutral-50 p-3 rounded-xl border border-neutral-200 text-xs font-mono"
                >
                  <div>
                    <span className="font-bold text-black">{ev.agent_name || 'SupervisorAgent'}</span>
                    <span className="text-neutral-600 ml-2">[{ev.workflow_state || 'IDLE'}]</span>
                    {ev.safety_violation && (
                      <span className="ml-2 px-1.5 py-0.5 bg-black text-white rounded text-[10px]">
                        Safety Flag: {ev.safety_violation}
                      </span>
                    )}
                  </div>
                  <span className="text-neutral-500 font-medium text-[11px]">
                    {ev.duration_ms ? `${ev.duration_ms}ms` : 'instant'}
                  </span>
                </div>
              ))}
            </div>
          )}
        </div>
      </main>
    </div>
  );
}
