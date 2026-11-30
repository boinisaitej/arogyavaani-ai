'use client';
import { useState, useEffect, useRef } from 'react';
import Link from 'next/link';
import Navbar from '@/components/Navbar';
import DemoPanel from '@/components/DemoPanel';
import { loadUserSettings, saveUserSettings, SETTINGS_CHANGE_EVENT, UserSettings } from '@/lib/settings';
import { getTranslations, SupportedLanguage } from '@/lib/i18n';
import { startWavRecorder, WavRecordingSession } from '@/lib/audioRecorder';
import {
  playVoiceAudioUrl,
  stopAllBrowserAudio,
  synthesizeSpeechUrl,
  unlockBrowserAudio,
} from '@/lib/voicePlayer';

const API_BASE = '/api';

interface RagSource {
  title: string;
  source: string;
  relevance: number;
}

interface AgentStep {
  agent: string;
  status: string;
  detail?: string;
}

interface Message {
  id: string;
  role: 'user' | 'assistant';
  content: string;
  language?: string;
  providerUsed?: string;
  ragSources?: RagSource[];
  agentPipeline?: AgentStep[];
  audioUrl?: string | null;
  audioLoading?: boolean;
}

export default function Home() {
  const [language, setLanguage] = useState<SupportedLanguage>('en');
  const [consultationId, setConsultationId] = useState<string | null>(null);
  const [messages, setMessages] = useState<Message[]>([]);
  const [suggestions, setSuggestions] = useState<string[]>([]);
  const [symptoms, setSymptoms] = useState<any[]>([]);
  const [summaryText, setSummaryText] = useState<string | null>(null);
  const [isEmergency, setIsEmergency] = useState(false);
  const [isListening, setIsListening] = useState(false);
  const [micActive, setMicActive] = useState(false);
  const [idleCountdown, setIdleCountdown] = useState(40);
  const [isProcessing, setIsProcessing] = useState(false);
  const [isSpeaking, setIsSpeaking] = useState(false);
  const [interimText, setInterimText] = useState('');
  const [inputText, setInputText] = useState('');
  const [voiceNotice, setVoiceNotice] = useState('');
  const [sarvamConfigured, setSarvamConfigured] = useState<boolean | null>(null);
  const [autoSpeak, setAutoSpeak] = useState(true);
  const [llmProvider, setLlmProvider] = useState<'auto' | 'gemini' | 'sarvam'>('auto');
  const [showDemo, setShowDemo] = useState(false);
  const [modeLabel, setModeLabel] = useState('');
  const [isDemo, setIsDemo] = useState(false);
  const [latestPipeline, setLatestPipeline] = useState<AgentStep[]>([]);
  const [latestRagSources, setLatestRagSources] = useState<RagSource[]>([]);

  const recognitionRef = useRef<any>(null);
  const wavRecorderRef = useRef<WavRecordingSession | null>(null);
  const micActiveRef = useRef(false);
  const isDemoRef = useRef(false);
  const idleDeadlineRef = useRef<number>(0);
  const resumeTimerRef = useRef<ReturnType<typeof setTimeout> | null>(null);
  const speechWatchdogRef = useRef<ReturnType<typeof setInterval> | null>(null);
  const blobUrlsRef = useRef<string[]>([]);
  const latestTranscriptRef = useRef<string>('');
  const consultationIdRef = useRef<string | null>(null);

  useEffect(() => {
    const prefs = loadUserSettings();
    setLanguage(prefs.language || 'en');
    setLlmProvider(prefs.llmProvider || 'auto');

    const onSettingsChange = (e: any) => {
      const detail: UserSettings = e.detail;
      if (detail?.language) {
        setLanguage(detail.language);
      }
      if (detail?.llmProvider) {
        setLlmProvider(detail.llmProvider);
      }
    };
    window.addEventListener(SETTINGS_CHANGE_EVENT, onSettingsChange);

    fetch(`${API_BASE}/config/status`)
      .then((r) => (r.ok ? r.json() : null))
      .then((cfg) => {
        if (cfg) {
          const demo = cfg.mode === 'demo';
          isDemoRef.current = demo;
          setIsDemo(demo);
          setModeLabel(cfg.mode_label || '');
          setSarvamConfigured(Boolean(cfg.services?.sarvam?.configured));
        } else {
          setSarvamConfigured(false);
        }
      })
      .catch(() => setSarvamConfigured(false));

    return () => {
      window.removeEventListener(SETTINGS_CHANGE_EVENT, onSettingsChange);
      micActiveRef.current = false;
      if (resumeTimerRef.current) clearTimeout(resumeTimerRef.current);
      if (speechWatchdogRef.current) clearInterval(speechWatchdogRef.current);
      if (wavRecorderRef.current) wavRecorderRef.current.stop(false);
      if (recognitionRef.current) {
        try {
          recognitionRef.current.stop();
        } catch {}
      }
      stopAllBrowserAudio();
      blobUrlsRef.current.forEach((url) => URL.revokeObjectURL(url));
      blobUrlsRef.current = [];
    };
  }, []);

  function handleLanguageChange(next: SupportedLanguage) {
    setLanguage(next);
    saveUserSettings({ language: next });
  }

  async function ensureConsultation(langOverride?: SupportedLanguage): Promise<string | null> {
    if (consultationIdRef.current) return consultationIdRef.current;
    const activeLang = langOverride || language;
    const res = await fetch(`${API_BASE}/consultations`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({
        language: activeLang,
        is_demo: isDemoRef.current,
        llm_provider: llmProvider,
      }),
    });
    if (!res.ok) return null;
    const data = await res.json();
    const cid = data.consultation.id as string;
    consultationIdRef.current = cid;
    setConsultationId(cid);
    saveUserSettings({ lastConsultationId: cid });
    return cid;
  }

  function clearMicTimers() {
    if (resumeTimerRef.current) {
      clearTimeout(resumeTimerRef.current);
      resumeTimerRef.current = null;
    }
    if (speechWatchdogRef.current) {
      clearInterval(speechWatchdogRef.current);
      speechWatchdogRef.current = null;
    }
  }

  function turnOffMicAfterIdle() {
    clearMicTimers();
    micActiveRef.current = false;
    setMicActive(false);
    setIsListening(false);
    if (wavRecorderRef.current) {
      wavRecorderRef.current.stop(false);
      wavRecorderRef.current = null;
    }
    if (recognitionRef.current) {
      try {
        recognitionRef.current.stop();
      } catch {}
      recognitionRef.current = null;
    }
    const t = getTranslations(language);
    setVoiceNotice(t.home.autoOffNotice.replace('{s}', '40'));
  }

  function scheduleMicResume() {
    if (!micActiveRef.current) return;
    if (wavRecorderRef.current || recognitionRef.current) return;
    const remaining = idleDeadlineRef.current - Date.now();
    if (remaining <= 0) {
      turnOffMicAfterIdle();
      return;
    }
    if (resumeTimerRef.current) clearTimeout(resumeTimerRef.current);
    resumeTimerRef.current = setTimeout(() => {
      resumeTimerRef.current = null;
      if (micActiveRef.current && !wavRecorderRef.current && !recognitionRef.current) {
        void beginListeningSegment();
      }
    }, 300);
  }

  function stopSpeaking() {
    stopAllBrowserAudio();
    setIsSpeaking(false);
  }

  async function playPreparedAudio(
    audioUrl: string | null | undefined,
    text: string,
    langCode: string,
    resumeMicOnFinish = false
  ) {
    const prefs = loadUserSettings();
    setVoiceNotice('');
    const played = await playVoiceAudioUrl(audioUrl, {
      text,
      language: langCode,
      rate: prefs.speechRate,
      onStart: () => setIsSpeaking(true),
      onEnd: () => {
        setIsSpeaking(false);
        if (resumeMicOnFinish && micActiveRef.current) {
          scheduleMicResume();
        }
      },
      onAutoplayBlocked: () => {
        setIsSpeaking(false);
        setVoiceNotice('Voice reply ready — press Play on the audio bar below to listen.');
        if (resumeMicOnFinish && micActiveRef.current) {
          scheduleMicResume();
        }
      },
    });
    if (!played && resumeMicOnFinish && micActiveRef.current) {
      scheduleMicResume();
    }
  }

  async function deliverAssistantVoice(msgId: string, text: string, langCode: string) {
    if (!text) return;
    const prefs = loadUserSettings();
    let audioUrl: string | null = null;

    if (sarvamConfigured !== false) {
      const synth = await synthesizeSpeechUrl(API_BASE, text, langCode, prefs.speechRate);
      audioUrl = synth.audioUrl;
      if (audioUrl) {
        blobUrlsRef.current.push(audioUrl);
      }
    }

    setMessages((prev) =>
      prev.map((m) => (m.id === msgId ? { ...m, audioUrl, audioLoading: false } : m))
    );

    if (autoSpeak) {
      await playPreparedAudio(audioUrl, text, langCode, true);
    } else if (micActiveRef.current) {
      scheduleMicResume();
    }
  }

  async function speakText(text: string, langCode: string) {
    if (!text) return;
    unlockBrowserAudio();
    const prefs = loadUserSettings();
    let audioUrl: string | null = null;
    if (sarvamConfigured !== false) {
      const synth = await synthesizeSpeechUrl(API_BASE, text, langCode, prefs.speechRate);
      audioUrl = synth.audioUrl;
      if (audioUrl) {
        blobUrlsRef.current.push(audioUrl);
      }
    }
    await playPreparedAudio(audioUrl, text, langCode, false);
  }

  async function replayMessageVoice(message: Message) {
    unlockBrowserAudio();
    const msgLang = (message.language as SupportedLanguage) || language;
    if (message.audioUrl) {
      await playPreparedAudio(message.audioUrl, message.content, msgLang, false);
      return;
    }
    setMessages((prev) =>
      prev.map((m) => (m.id === message.id ? { ...m, audioLoading: true } : m))
    );
    const prefs = loadUserSettings();
    let audioUrl: string | null = null;
    if (sarvamConfigured !== false) {
      const synth = await synthesizeSpeechUrl(API_BASE, message.content, msgLang, prefs.speechRate);
      audioUrl = synth.audioUrl;
      if (audioUrl) {
        blobUrlsRef.current.push(audioUrl);
      }
    }
    setMessages((prev) =>
      prev.map((m) => (m.id === message.id ? { ...m, audioUrl, audioLoading: false } : m))
    );
    await playPreparedAudio(audioUrl, message.content, msgLang, false);
  }

  async function sendVoiceOrText(spokenText: string) {
    const trimmed = spokenText.trim();
    if (!trimmed || isProcessing) return;

    unlockBrowserAudio();
    idleDeadlineRef.current = Date.now() + 40000;
    setIdleCountdown(40);
    const userMsgId = `u-${Date.now()}-${Math.random().toString(36).slice(2, 7)}`;
    setMessages((prev) => [...prev, { id: userMsgId, role: 'user', content: trimmed, language }]);
    setInputText('');
    setInterimText('');
    setVoiceNotice('');
    setIsProcessing(true);

    try {
      const cid = await ensureConsultation(language);
      if (!cid) {
        setVoiceNotice('Unable to reach backend. Check server status.');
        setIsProcessing(false);
        if (micActiveRef.current) scheduleMicResume();
        return;
      }

      const res = await fetch(`${API_BASE}/consultations/${cid}/message`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          content: trimmed,
          language,
          llm_provider: llmProvider,
        }),
      });

      if (res.ok) {
        const data = await res.json();
        const replyLang = data.consultation?.language || language;
        if (replyLang !== language && ['en', 'hi', 'te'].includes(replyLang)) {
          handleLanguageChange(replyLang as SupportedLanguage);
        }
        setIsEmergency(Boolean(data.is_emergency));
        setSymptoms(data.consultation?.symptoms || []);
        setSummaryText(data.consultation?.summary_text || null);
        setSuggestions(data.suggestions || []);
        if (Array.isArray(data.agent_pipeline)) setLatestPipeline(data.agent_pipeline);
        if (Array.isArray(data.rag_sources)) setLatestRagSources(data.rag_sources);

        if (data.assistant_response) {
          const asstMsgId = `a-${Date.now()}-${Math.random().toString(36).slice(2, 7)}`;
          setMessages((prev) => [
            ...prev,
            {
              id: asstMsgId,
              role: 'assistant',
              content: data.assistant_response,
              language: replyLang,
              providerUsed: data.provider_used,
              ragSources: data.rag_sources || [],
              agentPipeline: data.agent_pipeline || [],
              audioUrl: null,
              audioLoading: sarvamConfigured !== false,
            },
          ]);
          void deliverAssistantVoice(asstMsgId, data.assistant_response, replyLang);
        } else if (micActiveRef.current) {
          scheduleMicResume();
        }
      } else {
        setVoiceNotice('Could not process message. Please try again.');
        if (micActiveRef.current) scheduleMicResume();
      }
    } catch {
      setVoiceNotice('Connection issue. Dial 112 for emergencies.');
      if (micActiveRef.current) scheduleMicResume();
    }
    setIsProcessing(false);
  }

  async function beginListeningSegment() {
    if (!micActiveRef.current) return;
    stopSpeaking();

    const remainingMs = Math.max(1000, idleDeadlineRef.current - Date.now());
    if (remainingMs <= 1000 && Date.now() >= idleDeadlineRef.current) {
      turnOffMicAfterIdle();
      return;
    }

    if (sarvamConfigured && typeof navigator.mediaDevices?.getUserMedia === 'function') {
      const session = await startWavRecorder(
        async (wavBlob) => {
          wavRecorderRef.current = null;
          setIsListening(false);
          const fd = new FormData();
          fd.append('audio', wavBlob, 'speech.wav');
          fd.append('language', language);
          setIsProcessing(true);
          try {
            const sttRes = await fetch(`${API_BASE}/voice/stt`, { method: 'POST', body: fd });
            const sttData = await sttRes.json();
            if (sttData.transcript && sttData.transcript.trim()) {
              setIsProcessing(false);
              await sendVoiceOrText(sttData.transcript);
              return;
            }
          } catch {}
          setIsProcessing(false);
          if (micActiveRef.current) {
            scheduleMicResume();
          } else {
            setVoiceNotice('Could not hear clearly. Please speak again or type below.');
          }
        },
        (errMsg) => {
          wavRecorderRef.current = null;
          micActiveRef.current = false;
          setMicActive(false);
          setIsListening(false);
          setVoiceNotice(errMsg);
        },
        {
          idleTimeoutMs: remainingMs,
          silenceAfterSpeechMs: 2000,
          maxUtteranceMs: 40000,
          onTick: ({ spokeOnce, remainingIdleSeconds }) => {
            if (!spokeOnce) setIdleCountdown(remainingIdleSeconds);
          },
          onTimeout: () => {
            wavRecorderRef.current = null;
            turnOffMicAfterIdle();
          },
        }
      );
      if (session) {
        wavRecorderRef.current = session;
        setIsListening(true);
        return;
      }
    }

    const SpeechRecognition =
      (window as any).SpeechRecognition || (window as any).webkitSpeechRecognition;
    if (!SpeechRecognition) {
      micActiveRef.current = false;
      setMicActive(false);
      setVoiceNotice('Browser voice input not available here — please use Chrome/Edge or type below.');
      return;
    }

    const recognition = new SpeechRecognition();
    recognition.lang = language === 'te' ? 'te-IN' : language === 'hi' ? 'hi-IN' : 'en-IN';
    recognition.continuous = false;
    recognition.interimResults = true;
    recognition.maxAlternatives = 1;
    latestTranscriptRef.current = '';

    clearMicTimers();
    speechWatchdogRef.current = setInterval(() => {
      const left = Math.max(0, Math.ceil((idleDeadlineRef.current - Date.now()) / 1000));
      setIdleCountdown(left);
      if (left <= 0) {
        turnOffMicAfterIdle();
      }
    }, 1000);

    recognition.onstart = () => setIsListening(true);
    recognition.onresult = (event: any) => {
      const idx = event.results.length - 1;
      const result = event.results[idx];
      if (result && result[0]) {
        const text = result[0].transcript;
        latestTranscriptRef.current = text;
        setInterimText(text);
        idleDeadlineRef.current = Date.now() + 40000;
        setIdleCountdown(40);
      }
    };
    recognition.onerror = (ev: any) => {
      recognitionRef.current = null;
      setIsListening(false);
      setInterimText('');
      if (ev.error === 'not-allowed') {
        clearMicTimers();
        micActiveRef.current = false;
        setMicActive(false);
        setVoiceNotice('Microphone permission denied. Please allow mic access or type below.');
      } else if (ev.error === 'no-speech' && micActiveRef.current) {
        scheduleMicResume();
      } else if (ev.error !== 'aborted') {
        if (micActiveRef.current) {
          scheduleMicResume();
        } else {
          setVoiceNotice('Did not catch that clearly. Please tap the mic and speak again.');
        }
      }
    };
    recognition.onend = () => {
      recognitionRef.current = null;
      clearMicTimers();
      setIsListening(false);
      const captured = latestTranscriptRef.current.trim();
      setInterimText('');
      if (captured) {
        latestTranscriptRef.current = '';
        void sendVoiceOrText(captured);
      } else if (micActiveRef.current) {
        scheduleMicResume();
      }
    };

    recognitionRef.current = recognition;
    recognition.start();
  }

  async function startListening() {
    unlockBrowserAudio();
    stopSpeaking();
    setVoiceNotice('');
    micActiveRef.current = true;
    setMicActive(true);
    idleDeadlineRef.current = Date.now() + 40000;
    setIdleCountdown(40);
    await beginListeningSegment();
  }

  function stopListening(emitIfSpoken = false) {
    clearMicTimers();
    micActiveRef.current = false;
    setMicActive(false);
    if (wavRecorderRef.current) {
      wavRecorderRef.current.stop(emitIfSpoken);
      wavRecorderRef.current = null;
    }
    if (recognitionRef.current) {
      try {
        recognitionRef.current.stop();
      } catch {}
      recognitionRef.current = null;
    }
    setIsListening(false);
  }

  function resetVoiceSession() {
    stopSpeaking();
    stopListening(false);
    blobUrlsRef.current.forEach((url) => URL.revokeObjectURL(url));
    blobUrlsRef.current = [];
    consultationIdRef.current = null;
    setConsultationId(null);
    setMessages([]);
    setSymptoms([]);
    setSuggestions([]);
    setSummaryText(null);
    setIsEmergency(false);
    setLatestPipeline([]);
    setLatestRagSources([]);
    setVoiceNotice('');
  }

  if (showDemo) {
    return <DemoPanel language={language} onBack={() => setShowDemo(false)} />;
  }

  const t = getTranslations(language);

  const activePipelineIdx = isListening
    ? 0
    : isProcessing
    ? 3
    : isSpeaking
    ? 5
    : latestPipeline.length > 0
    ? 5
    : -1;

  return (
    <div className="min-h-screen flex flex-col bg-white text-black">
      <Navbar
        language={language}
        onLanguageChange={handleLanguageChange}
        modeLabel={modeLabel}
        isDemo={isDemo}
      />

      <main className="flex-1 flex flex-col items-center justify-center px-4 py-8 max-w-3xl w-full mx-auto space-y-7">
        {/* Voice Hero Section */}
        <div className="flex flex-col items-center text-center space-y-5 w-full">
          <div className="flex flex-col items-center gap-2.5">
            <h1 className="text-2xl sm:text-3xl font-extrabold tracking-tight text-black">
              {t.home.title}
            </h1>
            <button
              type="button"
              onClick={() => speakText(t.home.title, language)}
              className="inline-flex items-center gap-1.5 px-3.5 py-1.5 rounded-full bg-white hover:bg-black hover:text-white border border-black text-xs font-semibold text-black transition-colors"
            >
              <svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2.2">
                <polygon points="11 5 6 9 2 9 2 15 6 15 11 19 11 5" />
                <path d="M15.54 8.46a5 5 0 0 1 0 7.07" />
              </svg>
              <span>{t.home.hearPrompt}</span>
            </button>
          </div>

          {/* Voice Mic Orb */}
          <button
            type="button"
            onClick={micActive ? () => stopListening(true) : startListening}
            aria-label={micActive ? t.home.turnOffMic : t.home.tapToSpeak}
            className={`relative w-40 h-40 rounded-full flex flex-col items-center justify-center transition-all border-2 border-black ${
              micActive
                ? 'bg-white text-black mic-pulse scale-105 shadow-2xl'
                : 'bg-black hover:bg-neutral-900 text-white voice-orb-idle'
            }`}
          >
            {isListening ? (
              <div className="flex gap-1.5 items-end h-10">
                {[1, 2, 3, 4, 5].map((i) => (
                  <div key={i} className="wave-bar" style={{ animationDelay: `${i * 0.1}s` }} />
                ))}
              </div>
            ) : micActive ? (
              <svg width="42" height="42" viewBox="0 0 24 24" fill="currentColor">
                <rect x="6" y="6" width="12" height="12" rx="2" />
              </svg>
            ) : (
              <svg width="46" height="46" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2">
                <rect x="9" y="2" width="6" height="12" rx="3" />
                <path d="M5 10a7 7 0 0 0 14 0" />
                <line x1="12" y1="17" x2="12" y2="22" />
                <line x1="8" y1="22" x2="16" y2="22" />
              </svg>
            )}
          </button>

          <div className="flex flex-col items-center gap-2">
            <span className="text-sm font-semibold text-black">
              {micActive
                ? isListening
                  ? `${t.home.listening} • ${t.home.autoOffNotice.replace('{s}', String(idleCountdown))}`
                  : isProcessing
                  ? t.home.micProcessing
                  : isSpeaking
                  ? t.home.speakingVoice
                  : `${t.home.micActivePrompt} (${idleCountdown}s)`
                : `${t.home.tapToSpeak} (${t.home.autoOffNotice.replace('{s}', '40')})`}
            </span>
            <div className="flex items-center gap-2">
              {micActive && (
                <button
                  type="button"
                  onClick={() => stopListening(false)}
                  className="px-3.5 py-1 rounded-full border border-black bg-white hover:bg-black hover:text-white text-black text-xs font-bold transition-colors"
                >
                  {t.home.turnOffMic}
                </button>
              )}
              {isSpeaking && (
                <button
                  type="button"
                  onClick={stopSpeaking}
                  className="px-3.5 py-1 rounded-full bg-black text-white text-xs font-bold hover:bg-neutral-800 transition-colors"
                >
                  {t.home.stopVoice}
                </button>
              )}
            </div>
          </div>

          {interimText && (
            <div className="bg-neutral-50 border border-black rounded-2xl px-4 py-2 text-sm text-black font-medium">
              &ldquo;{interimText}&rdquo;
            </div>
          )}

          {voiceNotice && (
            <div className="bg-neutral-100 border border-neutral-400 rounded-xl px-4 py-2 text-xs text-black font-medium">
              {voiceNotice}
            </div>
          )}
        </div>

        {/* Multi-Agent & Agentic RAG Pipeline Bar */}
        <div className="w-full border border-neutral-200 rounded-2xl p-3 bg-neutral-50/70 space-y-2">
          <div className="flex items-center justify-between text-[11px] font-bold uppercase tracking-wider text-neutral-600">
            <span>{t.home.pipelineTitle}</span>
            <span>
              {isProcessing
                ? t.home.pipelineSubtitle
                : isSpeaking
                ? 'Voice Output'
                : messages.length > 0
                ? 'Turn Complete'
                : 'Ready'}
            </span>
          </div>
          <div className="grid grid-cols-3 sm:grid-cols-6 gap-1.5">
            {t.home.pipelineStages.map((stage, idx) => {
              const highlighted = activePipelineIdx >= idx;
              return (
                <div
                  key={stage}
                  className={`px-2 py-1.5 rounded-xl text-[11px] font-semibold text-center border transition-all ${
                    highlighted
                      ? 'bg-black text-white border-black'
                      : 'bg-white text-neutral-600 border-neutral-200'
                  }`}
                >
                  {stage}
                </div>
              );
            })}
          </div>
          {latestPipeline.length > 0 && (
            <div className="flex flex-wrap gap-1.5 pt-1">
              {latestPipeline.map((step, i) => (
                <span
                  key={i}
                  className="px-2 py-0.5 rounded-full bg-white border border-neutral-300 text-[10px] font-mono text-black"
                >
                  {step.agent}: {step.detail || step.status}
                </span>
              ))}
            </div>
          )}
          {latestRagSources.length > 0 && (
            <div className="flex flex-wrap items-center gap-1.5 pt-1 border-t border-neutral-200">
              <span className="text-[10px] font-bold uppercase tracking-wide text-neutral-600">
                {t.home.ragSourcesHeader}
              </span>
              {latestRagSources.map((src, idx) => (
                <span
                  key={idx}
                  className="px-2 py-0.5 rounded-full bg-white border border-black text-[10px] font-semibold text-black"
                >
                  {src.title} ({Math.round((src.relevance || 0) * 100)}%)
                </span>
              ))}
            </div>
          )}
        </div>

        {/* Emergency Alert Banner - Vivid Hospital Red Accent */}
        {isEmergency && (
          <div className="w-full bg-[#dc2626] text-white rounded-2xl p-4 text-center font-bold border-2 border-[#b91c1c] emergency-flash flex items-center justify-center flex-wrap gap-3 shadow-lg">
            <span className="text-sm">{t.home.emergencyAlert}</span>
            <a
              href="tel:112"
              className="inline-flex items-center gap-1.5 bg-white text-[#dc2626] hover:bg-neutral-100 px-4 py-1.5 rounded-xl text-xs font-extrabold shadow-md active:scale-95 transition-all"
            >
              <span className="w-2 h-2 rounded-full bg-[#dc2626] animate-pulse"></span>
              {t.home.call112}
            </a>
          </div>
        )}

        {/* Live Conversation Box */}
        {messages.length > 0 && (
          <div className="w-full bg-white rounded-3xl border border-black p-4 sm:p-5 space-y-3 shadow-sm">
            {symptoms.length > 0 && (
              <div className="flex flex-wrap items-center gap-1.5 pb-2.5 border-b border-neutral-200">
                <span className="text-xs font-bold text-neutral-600 mr-1">{t.home.symptomsIdentified}:</span>
                {symptoms.map((s) => (
                  <span
                    key={s.id}
                    className="px-2.5 py-0.5 rounded-full bg-neutral-100 border border-black text-black text-xs font-semibold capitalize"
                  >
                    {s.name}
                    {s.onset ? ` • ${s.onset}` : ''}
                    {s.severity ? ` • ${s.severity}` : ''}
                  </span>
                ))}
              </div>
            )}

            <div className="space-y-3 max-h-80 overflow-y-auto pr-1">
              {messages.map((m) => (
                <div key={m.id} className={`flex ${m.role === 'user' ? 'justify-end' : 'justify-start'}`}>
                  <div
                    className={`max-w-[85%] rounded-2xl px-4 py-3 text-sm ${
                      m.role === 'user'
                        ? 'bg-black text-white rounded-br-sm'
                        : 'bg-neutral-100 text-black border border-neutral-300 rounded-bl-sm'
                    }`}
                  >
                    <p className="whitespace-pre-wrap leading-relaxed">{m.content}</p>
                    {m.role === 'assistant' && (
                      <div className="mt-2.5 pt-2 border-t border-neutral-300 space-y-1.5">
                        {m.audioLoading && (
                          <div className="text-[11px] text-neutral-700 font-medium animate-pulse">
                            {t.home.generatingVoice}
                          </div>
                        )}
                        {m.audioUrl && (
                          <audio
                            controls
                            src={m.audioUrl}
                            preload="metadata"
                            onPlay={() => stopAllBrowserAudio()}
                            className="w-full h-8 max-w-xs"
                          />
                        )}
                        <div className="flex items-center justify-between gap-2 flex-wrap">
                          <button
                            type="button"
                            onClick={() => replayMessageVoice(m)}
                            className="text-[11px] text-black font-semibold hover:underline inline-flex items-center gap-1"
                          >
                            {m.audioUrl ? t.home.replayVoice : t.home.listenVoice}
                          </button>
                          {m.ragSources && m.ragSources.length > 0 && (
                            <span className="text-[10px] text-neutral-600 font-medium">
                              {m.ragSources.length} {t.home.citedSources}
                            </span>
                          )}
                        </div>
                      </div>
                    )}
                  </div>
                </div>
              ))}
            </div>

            {suggestions.length > 0 && (
              <div className="flex flex-wrap gap-2 pt-1">
                {suggestions.map((s, i) => (
                  <button
                    key={i}
                    type="button"
                    onClick={() => {
                      unlockBrowserAudio();
                      sendVoiceOrText(s);
                    }}
                    className="px-3.5 py-1.5 rounded-full bg-white hover:bg-black hover:text-white border border-black text-xs font-semibold text-black transition-colors"
                  >
                    {s}
                  </button>
                ))}
              </div>
            )}

            <div className="flex items-center justify-between flex-wrap gap-2 pt-2 border-t border-neutral-200 text-xs">
              <div className="flex gap-2">
                {consultationId && (
                  <>
                    <Link
                      href={`/summary?id=${consultationId}`}
                      className="px-3 py-1.5 rounded-lg border border-black bg-white text-black hover:bg-black hover:text-white font-semibold transition-colors"
                    >
                      {t.home.summaryButton}
                    </Link>
                    {summaryText && (
                      <a
                        href={`${API_BASE}/consultations/${consultationId}/summary/pdf`}
                        className="px-3 py-1.5 rounded-lg bg-black text-white hover:bg-neutral-800 font-semibold transition-colors"
                      >
                        {t.home.downloadPdf}
                      </a>
                    )}
                  </>
                )}
              </div>
              <div className="flex items-center gap-2">
                <button
                  type="button"
                  onClick={() => {
                    unlockBrowserAudio();
                    setAutoSpeak((v) => !v);
                  }}
                  className={`px-3 py-1.5 rounded-lg font-semibold border ${
                    autoSpeak ? 'bg-black text-white border-black' : 'bg-white text-neutral-700 border-neutral-300'
                  }`}
                >
                  {autoSpeak ? t.home.autoVoiceOn : t.home.autoVoiceOff}
                </button>
                <button
                  type="button"
                  onClick={resetVoiceSession}
                  className="px-3 py-1.5 rounded-lg border border-neutral-300 text-black hover:border-black font-semibold"
                >
                  {t.home.newChat}
                </button>
              </div>
            </div>
          </div>
        )}

        {/* Fallback Text Input */}
        <form
          onSubmit={(e) => {
            e.preventDefault();
            unlockBrowserAudio();
            sendVoiceOrText(inputText);
          }}
          className="w-full flex items-center gap-2 bg-white p-2 rounded-2xl border border-black"
        >
          <input
            type="text"
            value={inputText}
            onChange={(e) => setInputText(e.target.value)}
            placeholder={t.home.inputPlaceholder}
            disabled={isProcessing}
            className="flex-1 px-3 py-2 text-sm text-black placeholder:text-neutral-400 outline-none bg-transparent"
          />
          <button
            type="submit"
            disabled={!inputText.trim() || isProcessing}
            className="px-5 py-2 bg-black hover:bg-neutral-800 disabled:bg-neutral-200 disabled:text-neutral-500 text-white rounded-xl text-xs font-bold transition-colors"
          >
            {t.home.send}
          </button>
        </form>

        {/* Footer */}
        <div className="flex items-center justify-center gap-4 text-[11px] text-neutral-600 flex-wrap">
          <span>{t.home.disclaimer}</span>
          <button
            type="button"
            onClick={() => setShowDemo(true)}
            className="text-black font-semibold underline hover:text-neutral-600"
          >
            {t.home.demoScenarios}
          </button>
        </div>
      </main>
    </div>
  );
}
