'use client';
import { useState, useEffect } from 'react';
import Navbar from '@/components/Navbar';
import { SupportedLanguage } from '@/lib/i18n';

const API_BASE = '/api';

interface DemoScenario {
  id: string;
  name: string;
  description: string;
  language: string;
  step_count: number;
}

interface Props {
  language: SupportedLanguage;
  onBack: () => void;
}

export default function DemoPanel({ language, onBack }: Props) {
  const [scenarios, setScenarios] = useState<DemoScenario[]>([]);
  const [selectedScenario, setSelectedScenario] = useState<string | null>(null);
  const [consultationId, setConsultationId] = useState<string | null>(null);
  const [scenarioData, setScenarioData] = useState<any>(null);
  const [currentStep, setCurrentStep] = useState(0);
  const [messages, setMessages] = useState<{ role: string; content: string }[]>([]);
  const [symptoms, setSymptoms] = useState<any[]>([]);
  const [isEmergency, setIsEmergency] = useState(false);
  const [isProcessing, setIsProcessing] = useState(false);

  useEffect(() => {
    fetch(`${API_BASE}/demo/scenarios`)
      .then((r) => (r.ok ? r.json() : []))
      .then((d) => setScenarios(d))
      .catch(() => {});
  }, []);

  async function startScenario(scenarioId: string) {
    try {
      setIsProcessing(true);
      const startRes = await fetch(
        `${API_BASE}/demo/start?scenario_id=${encodeURIComponent(scenarioId)}`,
        { method: 'POST' }
      );
      if (startRes.ok) {
        const data = await startRes.json();
        setConsultationId(data.consultation_id);
        setScenarioData(data.scenario);
        setSelectedScenario(scenarioId);
        setCurrentStep(0);
        setSymptoms([]);
        setIsEmergency(false);
        setMessages([
          {
            role: 'system',
            content: `Demo: ${data.scenario.name}\n${data.scenario.description}`,
          },
        ]);
      }
    } catch {}
    setIsProcessing(false);
  }

  async function playNextStep(simulateFailure = false) {
    if (!consultationId || !scenarioData || currentStep >= scenarioData.steps.length) return;
    const step = scenarioData.steps[currentStep];
    setIsProcessing(true);
    setMessages((prev) => [...prev, { role: 'user', content: step.user_input }]);

    try {
      const res = await fetch(`${API_BASE}/consultations/${consultationId}/message`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          content: step.user_input,
          language: scenarioData.language,
          simulate_failure: simulateFailure,
        }),
      });
      if (res.ok) {
        const data = await res.json();
        setIsEmergency(Boolean(data.is_emergency));
        if (data.consultation?.symptoms) setSymptoms(data.consultation.symptoms);
        if (data.assistant_response) {
          setMessages((prev) => [...prev, { role: 'assistant', content: data.assistant_response }]);
        }
      }
    } catch {}
    setCurrentStep((prev) => prev + 1);
    setIsProcessing(false);
  }

  if (selectedScenario && scenarioData) {
    return (
      <div className="min-h-screen bg-white text-black pb-44">
        <header className="bg-white border-b border-neutral-200 px-4 py-3 flex items-center justify-between sticky top-0 z-30">
          <button
            onClick={() => {
              setSelectedScenario(null);
              setMessages([]);
            }}
            className="px-3 py-1.5 bg-white border border-black text-black hover:bg-black hover:text-white rounded-xl text-xs font-semibold transition-colors"
          >
            All Scenarios
          </button>
          <h2 className="font-bold text-black text-sm">{scenarioData.name}</h2>
          <span className="text-xs font-semibold px-2.5 py-1 rounded-full bg-black text-white">
            Step {currentStep}/{scenarioData.steps.length}
          </span>
        </header>

        <div className="h-1.5 bg-neutral-200">
          <div
            className="h-full bg-black transition-all duration-500"
            style={{ width: `${(currentStep / scenarioData.steps.length) * 100}%` }}
          />
        </div>

        {isEmergency && (
          <div className="bg-[#dc2626] text-white px-4 py-2.5 text-center text-xs font-bold border-b border-[#b91c1c] flex items-center justify-center flex-wrap gap-2 shadow-md">
            <span>EMERGENCY ESCALATION TRIGGERED — Call 112 / 108 Immediately</span>
            <a
              href="tel:112"
              className="inline-flex items-center gap-1 bg-white text-[#dc2626] hover:bg-neutral-100 px-3 py-0.5 rounded-lg text-xs font-extrabold shadow-sm active:scale-95"
            >
              <span className="w-1.5 h-1.5 rounded-full bg-[#dc2626] animate-pulse"></span>
              Call 112
            </a>
          </div>
        )}

        {symptoms.length > 0 && (
          <div className="bg-white border-b border-neutral-200 px-4 py-2.5 flex flex-wrap gap-2 max-w-3xl mx-auto">
            <span className="text-xs font-bold text-black">Extracted:</span>
            {symptoms.map((s, idx) => (
              <span
                key={idx}
                className="px-2.5 py-0.5 rounded-full bg-neutral-100 border border-black text-black text-xs font-medium"
              >
                {s.name}
                {s.onset ? ` (${s.onset})` : ''}
                {s.severity ? ` [${s.severity}]` : ''}
              </span>
            ))}
          </div>
        )}

        <div className="p-4 space-y-3 max-w-3xl mx-auto">
          {messages.map((msg, i) => (
            <div key={i} className={`flex ${msg.role === 'user' ? 'justify-end' : 'justify-start'}`}>
              <div
                className={`max-w-[85%] rounded-2xl px-4 py-3 text-sm leading-relaxed ${
                  msg.role === 'user'
                    ? 'bg-black text-white rounded-br-sm'
                    : msg.role === 'system'
                    ? 'bg-neutral-100 border border-black text-black w-full max-w-none'
                    : 'bg-neutral-50 border border-neutral-300 text-black rounded-bl-sm'
                }`}
              >
                <p className="whitespace-pre-wrap">{msg.content}</p>
              </div>
            </div>
          ))}
        </div>

        <div className="fixed bottom-0 left-0 right-0 bg-white/95 backdrop-blur-md border-t border-neutral-200 p-4">
          <div className="max-w-3xl mx-auto">
            {currentStep < scenarioData.steps.length ? (
              <div>
                <p className="text-xs font-semibold text-neutral-600 mb-1">
                  Next Turn: {scenarioData.steps[currentStep].description}
                </p>
                <p className="text-sm text-black mb-3 font-mono bg-neutral-50 border border-neutral-300 p-2.5 rounded-xl">
                  &ldquo;{scenarioData.steps[currentStep].user_input}&rdquo;
                </p>
                <div className="flex gap-2">
                  <button
                    onClick={() => playNextStep(false)}
                    disabled={isProcessing}
                    className="flex-1 py-3 bg-black hover:bg-neutral-800 disabled:bg-neutral-300 text-white rounded-xl font-bold text-sm transition-colors"
                  >
                    {isProcessing ? 'Processing...' : `Play Step ${currentStep + 1}`}
                  </button>
                  <button
                    onClick={() => playNextStep(true)}
                    disabled={isProcessing}
                    className="px-4 py-3 bg-white border border-black hover:bg-neutral-100 text-black rounded-xl font-semibold text-xs transition-colors"
                  >
                    Simulate Provider Timeout
                  </button>
                </div>
              </div>
            ) : (
              <div className="text-center space-y-2">
                <p className="text-black font-bold text-sm">Demo Scenario Complete</p>
                <button
                  onClick={() => {
                    setSelectedScenario(null);
                    setMessages([]);
                  }}
                  className="px-6 py-2.5 bg-black text-white rounded-xl text-sm font-bold"
                >
                  Choose Another Scenario
                </button>
              </div>
            )}
          </div>
        </div>
      </div>
    );
  }

  return (
    <div className="min-h-screen bg-white text-black">
      <Navbar language={language} isDemo={true} />
      <main className="max-w-5xl mx-auto p-4 sm:p-6 space-y-6">
        <div className="flex items-center justify-between flex-wrap gap-3 pb-3 border-b border-neutral-200">
          <div className="flex items-center gap-3">
            <div className="w-10 h-10 rounded-xl bg-black flex items-center justify-center border border-black shadow-sm">
              <svg width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="#dc2626" strokeWidth="3.2" strokeLinecap="round">
                <path d="M12 3v18M3 12h18" />
              </svg>
            </div>
            <div>
              <h1 className="text-2xl font-extrabold text-black tracking-tight">Interactive Healthcare Scenarios</h1>
              <p className="text-xs text-neutral-600">
                Deterministic clinical test suite: Telugu-English code-switching, noisy speech, and emergency escalation.
              </p>
            </div>
          </div>
          <button
            onClick={onBack}
            className="px-4 py-2 bg-white border border-black text-black hover:bg-black hover:text-white rounded-xl text-xs font-bold transition-colors"
          >
            ← Home
          </button>
        </div>

        <div className="grid md:grid-cols-2 gap-4">
          {scenarios.map((scenario) => (
            <div
              key={scenario.id}
              className="bg-white rounded-2xl border border-neutral-300 p-5 hover:border-black transition-all flex flex-col justify-between gap-4"
            >
              <div>
                <div className="flex items-center justify-between gap-2 mb-2">
                  <h3 className="font-bold text-black">{scenario.name}</h3>
                  <span className="px-2.5 py-0.5 bg-neutral-100 border border-neutral-300 text-black rounded-full text-xs font-semibold uppercase">
                    {scenario.language}
                  </span>
                </div>
                <p className="text-sm text-neutral-600">{scenario.description}</p>
              </div>
              <div className="flex items-center justify-between pt-2 border-t border-neutral-200">
                <span className="text-xs text-neutral-600 font-medium">{scenario.step_count} guided steps</span>
                <button
                  onClick={() => startScenario(scenario.id)}
                  className="px-4 py-2 bg-black hover:bg-neutral-800 text-white rounded-xl text-xs font-bold transition-colors"
                >
                  Run Scenario
                </button>
              </div>
            </div>
          ))}
        </div>
      </main>
    </div>
  );
}
