'use client';
import { useState, useEffect, useRef } from 'react';
import Link from 'next/link';
import { loadUserSettings, saveUserSettings } from '@/lib/settings';
import { getTranslations, SupportedLanguage } from '@/lib/i18n';
import { startWavRecorder, WavRecordingSession } from '@/lib/audioRecorder';
import {
  playVoiceAudioUrl,
  stopAllBrowserAudio,
  synthesizeSpeechUrl,
  unlockBrowserAudio,
} from '@/lib/voicePlayer';

const API_BASE = '/api';

interface Symptom {
  id: string;
  name: string;
  original_expression: string;
  onset: string;
  duration: string;
  severity: string;
  confirmed: boolean;
  is_warning_sign: boolean;
}

interface BackendMessage {
  id: string;
  role: 'user' | 'assistant' | 'system';
  content: string;
  language: string;
  timestamp: string | null;
}

interface ConsultationData {
  id: string;
  state: string;
  language: string;
  consent_given: boolean;
  patient_relationship: string;
  patient_age_group: string;
  is_demo: boolean;
  is_emergency: boolean;
  care_level: string | null;
  care_urgency: string | null;
  care_reason: string | null;
  symptoms: Symptom[];
  messages?: BackendMessage[];
  summary_text: string | null;
  summary_confirmed: boolean;
}

interface NavigationData {
  care_level: string;
  care_level_label: string;
  urgency: string;
  reason: string;
  description: string;
  next_steps: string[];
  warning_signs: string[];
  map_search_url: string;
  emergency_numbers: { general: string; ambulance: string };
}

interface Message {
  id: string;
  role: 'user' | 'assistant';
  content: string;
  timestamp: Date;
  language?: string;
  providerUsed?: string;
  audioUrl?: string | null;
  audioLoading?: boolean;
}

interface Props {
  consultationId: string;
  language: string;
  onBack: () => void;
  onLanguageChange: (lang: string) => void;
  isDemo: boolean;
  quickPrompt?: string;
}

const PROGRESS_STEPS = [
  { key: 'CONSENT', label: 'Consent' },
  { key: 'PATIENT_IDENTIFICATION', label: 'Patient' },
  { key: 'SYMPTOM_COLLECTION', label: 'Symptoms' },
  { key: 'CLARIFICATION', label: 'Clarify' },
  { key: 'CONFIRMATION', label: 'Confirm' },
  { key: 'COMPLETED', label: 'Care Plan' },
];

export default function ConsultationView({
  consultationId,
  language,
  onBack,
  onLanguageChange,
  isDemo,
  quickPrompt,
}: Props) {
  const [consultation, setConsultation] = useState<ConsultationData | null>(null);
  const [messages, setMessages] = useState<Message[]>([]);
  const [inputText, setInputText] = useState('');
  const [isListening, setIsListening] = useState(false);
  const [isSpeaking, setIsSpeaking] = useState(false);
  const [isMuted, setIsMuted] = useState(false);
  const [isPaused, setIsPaused] = useState(false);
  const [isOnline, setIsOnline] = useState(true);
  const [transcriptVisible, setTranscriptVisible] = useState(true);
  const [largeText, setLargeText] = useState(false);
  const [highContrast, setHighContrast] = useState(false);
  const [interimText, setInterimText] = useState('');
  const [speechRate, setSpeechRate] = useState(1.0);
  const [isProcessing, setIsProcessing] = useState(false);
  const [suggestions, setSuggestions] = useState<string[]>([]);
  const [isEmergency, setIsEmergency] = useState(false);
  const [showSummary, setShowSummary] = useState(false);
  const [navigation, setNavigation] = useState<NavigationData | null>(null);
  const [locationHint, setLocationHint] = useState('');
  const [speechSupported, setSpeechSupported] = useState(false);
  const [ttsSupported, setTtsSupported] = useState(false);
  const [sarvamConfigured, setSarvamConfigured] = useState<boolean | null>(null);
  const [micActive, setMicActive] = useState(false);
  const [idleCountdown, setIdleCountdown] = useState(40);
  const [llmProvider, setLlmProvider] = useState<'auto' | 'gemini' | 'sarvam'>('auto');
  const [voiceNotice, setVoiceNotice] = useState('');
  const [correctionMode, setCorrectionMode] = useState(false);
  const [corrField, setCorrField] = useState<'onset' | 'severity' | 'duration'>('onset');
  const [corrValue, setCorrValue] = useState('');
  const [lastAssistantText, setLastAssistantText] = useState('');
  const [usedQuickPrompt, setUsedQuickPrompt] = useState(false);

  const messagesEndRef = useRef<HTMLDivElement>(null);
  const recognitionRef = useRef<any>(null);
  const wavRecorderRef = useRef<WavRecordingSession | null>(null);
  const sarvamConfiguredRef = useRef<boolean | null>(null);
  const isMutedRef = useRef(false);
  const micActiveRef = useRef(false);
  const isPausedRef = useRef(false);
  const idleDeadlineRef = useRef<number>(0);
  const resumeTimerRef = useRef<ReturnType<typeof setTimeout> | null>(null);
  const speechWatchdogRef = useRef<ReturnType<typeof setInterval> | null>(null);
  const blobUrlsRef = useRef<string[]>([]);
  const initSpokenIdRef = useRef<string | null>(null);
  const synthRef = useRef<SpeechSynthesis | null>(null);
  const latestTranscriptRef = useRef<string>('');

  useEffect(() => {
    isMutedRef.current = isMuted;
  }, [isMuted]);

  useEffect(() => {
    isPausedRef.current = isPaused;
  }, [isPaused]);

  useEffect(() => {
    const prefs = loadUserSettings();
    setSpeechRate(prefs.speechRate);
    setLlmProvider(prefs.llmProvider || 'auto');
    setTranscriptVisible(prefs.transcriptVisible);
    setLargeText(prefs.largeText);
    setHighContrast(prefs.highContrast);
    saveUserSettings({ lastConsultationId: consultationId });
    setIsOnline(typeof navigator !== 'undefined' ? navigator.onLine : true);
    const goOnline = () => setIsOnline(true);
    const goOffline = () => setIsOnline(false);
    window.addEventListener('online', goOnline);
    window.addEventListener('offline', goOffline);

    const SpeechRecognition =
      (window as any).SpeechRecognition || (window as any).webkitSpeechRecognition;
    setSpeechSupported(!!SpeechRecognition || !!navigator.mediaDevices?.getUserMedia);
    setTtsSupported('speechSynthesis' in window);
    if ('speechSynthesis' in window) {
      synthRef.current = window.speechSynthesis;
    }

    fetch(`${API_BASE}/voice/status`)
      .then((r) => (r.ok ? r.json() : null))
      .then((data) => {
        if (data) {
          const configured = Boolean(data.sarvam_configured);
          sarvamConfiguredRef.current = configured;
          setSarvamConfigured(configured);
          if (!configured) {
            setVoiceNotice('Sarvam AI key not set — browser speech & text fallback active.');
          }
        } else {
          sarvamConfiguredRef.current = false;
          setSarvamConfigured(false);
        }
      })
      .catch(() => {
        sarvamConfiguredRef.current = false;
        setSarvamConfigured(false);
      });

    return () => {
      micActiveRef.current = false;
      if (resumeTimerRef.current) clearTimeout(resumeTimerRef.current);
      if (speechWatchdogRef.current) clearInterval(speechWatchdogRef.current);
      if (wavRecorderRef.current) wavRecorderRef.current.stop(false);
      if (recognitionRef.current) {
        try { recognitionRef.current.stop(); } catch {}
      }
      window.removeEventListener('online', goOnline);
      window.removeEventListener('offline', goOffline);
      stopAllBrowserAudio();
      blobUrlsRef.current.forEach((url) => URL.revokeObjectURL(url));
      blobUrlsRef.current = [];
    };
  }, [consultationId]);

  useEffect(() => {
    messagesEndRef.current?.scrollIntoView({ behavior: 'smooth' });
  }, [messages]);

  useEffect(() => {
    loadConsultation();
  }, [consultationId]);

  async function loadConsultation() {
    try {
      const res = await fetch(`${API_BASE}/consultations/${consultationId}`);
      if (res.ok) {
        const data: ConsultationData = await res.json();
        setConsultation(data);
        setIsEmergency(data.is_emergency);
        if (data.messages && data.messages.length > 0) {
          const mapped: Message[] = data.messages.map((m, idx) => ({
            id: m.id || `init-${idx}`,
            role: m.role === 'user' ? 'user' : 'assistant',
            content: m.content,
            timestamp: m.timestamp ? new Date(m.timestamp) : new Date(),
            language: m.language || data.language || language,
          }));
          setMessages(mapped);
          const lastAsst = [...mapped].reverse().find((m) => m.role === 'assistant');
          if (lastAsst) {
            setLastAssistantText(lastAsst.content);
            if (initSpokenIdRef.current !== lastAsst.id) {
              initSpokenIdRef.current = lastAsst.id;
              void deliverAssistantVoice(
                lastAsst.id,
                lastAsst.content,
                lastAsst.language || data.language || language
              );
            }
          }
        }
        if (data.state === 'CONSENT') {
          setSuggestions(['Yes, I agree', 'No']);
        }
        if (data.state === 'COMPLETED' || data.state === 'CARE_NAVIGATION' || data.is_emergency) {
          setShowSummary(true);
          fetchNavigation();
        }
      }
    } catch (err) {
      console.error('Failed to load consultation:', err);
    }
  }

  async function fetchNavigation(customLoc?: string) {
    try {
      const query = customLoc ? `?location=${encodeURIComponent(customLoc)}` : '';
      const res = await fetch(`${API_BASE}/consultations/${consultationId}/navigation${query}`);
      if (res.ok) {
        const data: NavigationData = await res.json();
        setNavigation(data);
      }
    } catch {}
  }

  function addAssistantMessage(content: string, replyLang = language, providerUsed?: string): string {
    const id = `a-${Date.now()}-${Math.random().toString(36).slice(2, 7)}`;
    setLastAssistantText(content);
    setMessages((prev) => [
      ...prev,
      {
        id,
        role: 'assistant',
        content,
        timestamp: new Date(),
        language: replyLang,
        providerUsed,
        audioUrl: null,
        audioLoading: sarvamConfiguredRef.current !== false,
      },
    ]);
    return id;
  }

  function addUserMessage(content: string) {
    const id = `u-${Date.now()}-${Math.random().toString(36).slice(2, 7)}`;
    setMessages((prev) => [...prev, { id, role: 'user', content, timestamp: new Date(), language }]);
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
      try { recognitionRef.current.stop(); } catch {}
      recognitionRef.current = null;
    }
    setVoiceNotice('🎤 Mic turned off automatically after 40 seconds of silence.');
  }

  function scheduleMicResume() {
    if (!micActiveRef.current || isPausedRef.current) return;
    if (wavRecorderRef.current || recognitionRef.current) return;
    const remaining = idleDeadlineRef.current - Date.now();
    if (remaining <= 0) {
      turnOffMicAfterIdle();
      return;
    }
    if (resumeTimerRef.current) clearTimeout(resumeTimerRef.current);
    resumeTimerRef.current = setTimeout(() => {
      resumeTimerRef.current = null;
      if (micActiveRef.current && !isPausedRef.current && !wavRecorderRef.current && !recognitionRef.current) {
        void beginListeningSegment();
      }
    }, 300);
  }

  async function beginListeningSegment() {
    if (!micActiveRef.current || isPausedRef.current) return;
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
          const formData = new FormData();
          formData.append('audio', wavBlob, 'recording.wav');
          formData.append('language', language);
          setIsProcessing(true);
          try {
            const sttRes = await fetch(`${API_BASE}/voice/stt`, { method: 'POST', body: formData });
            const sttData = await sttRes.json();
            if (sttData.transcript && sttData.transcript.trim()) {
              setIsProcessing(false);
              await sendMessage(sttData.transcript);
              return;
            }
          } catch {}
          setIsProcessing(false);
          if (micActiveRef.current) {
            scheduleMicResume();
          } else {
            setVoiceNotice('Could not transcribe audio. Please repeat or type below.');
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
      setVoiceNotice('Voice recognition not supported in this browser. Please type or use quick buttons.');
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
        setInputText(text);
        idleDeadlineRef.current = Date.now() + 40000;
        setIdleCountdown(40);
      }
    };

    recognition.onerror = (event: any) => {
      recognitionRef.current = null;
      setIsListening(false);
      setInterimText('');
      if (event.error === 'not-allowed') {
        clearMicTimers();
        micActiveRef.current = false;
        setMicActive(false);
        setVoiceNotice('Microphone access denied. You can continue safely with text input.');
      } else if (event.error === 'no-speech' && micActiveRef.current) {
        scheduleMicResume();
      } else if (event.error !== 'aborted') {
        if (micActiveRef.current) {
          scheduleMicResume();
        } else {
          setVoiceNotice('Speech recognition unavailable or noisy. Try again or type below.');
        }
      }
    };

    recognition.onend = () => {
      recognitionRef.current = null;
      clearMicTimers();
      setIsListening(false);
      setInterimText('');
      const captured = latestTranscriptRef.current.trim();
      if (captured) {
        latestTranscriptRef.current = '';
        void sendMessage(captured);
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
      try { recognitionRef.current.stop(); } catch {}
      recognitionRef.current = null;
    }
    setIsListening(false);
  }

  async function playPreparedAudio(
    audioUrl: string | null | undefined,
    text: string,
    langCode = language,
    resumeMicOnFinish = false
  ) {
    if (isMutedRef.current || !text) {
      if (resumeMicOnFinish && micActiveRef.current) scheduleMicResume();
      return;
    }
    setVoiceNotice('');
    const played = await playVoiceAudioUrl(audioUrl, {
      text,
      language: langCode,
      rate: speechRate,
      onStart: () => setIsSpeaking(true),
      onEnd: () => {
        setIsSpeaking(false);
        if (resumeMicOnFinish && micActiveRef.current) {
          scheduleMicResume();
        }
      },
      onAutoplayBlocked: () => {
        setIsSpeaking(false);
        setVoiceNotice('🔊 Voice reply is ready — tap ▶ Play on the message below to listen.');
        if (resumeMicOnFinish && micActiveRef.current) {
          scheduleMicResume();
        }
      },
    });
    if (!played && resumeMicOnFinish && micActiveRef.current) {
      scheduleMicResume();
    }
  }

  async function deliverAssistantVoice(msgId: string, text: string, langCode = language) {
    if (!text) return;
    let audioUrl: string | null = null;

    if (sarvamConfiguredRef.current !== false) {
      setMessages((prev) =>
        prev.map((m) => (m.id === msgId && !m.audioUrl ? { ...m, audioLoading: true } : m))
      );
      const synth = await synthesizeSpeechUrl(API_BASE, text, langCode, speechRate);
      audioUrl = synth.audioUrl;
      if (audioUrl) {
        blobUrlsRef.current.push(audioUrl);
      }
    }

    setMessages((prev) =>
      prev.map((m) => (m.id === msgId ? { ...m, audioUrl: audioUrl ?? m.audioUrl ?? null, audioLoading: false } : m))
    );

    if (!isMutedRef.current) {
      await playPreparedAudio(audioUrl, text, langCode, true);
    } else if (micActiveRef.current) {
      scheduleMicResume();
    }
  }

  async function replayMessageVoice(msg: Message) {
    unlockBrowserAudio();
    const msgLang = msg.language || language;
    if (msg.audioUrl) {
      await playVoiceAudioUrl(msg.audioUrl, {
        text: msg.content,
        language: msgLang,
        rate: speechRate,
        onStart: () => setIsSpeaking(true),
        onEnd: () => setIsSpeaking(false),
      });
      return;
    }
    setMessages((prev) =>
      prev.map((m) => (m.id === msg.id ? { ...m, audioLoading: sarvamConfiguredRef.current !== false } : m))
    );
    let audioUrl: string | null = null;
    if (sarvamConfiguredRef.current !== false) {
      const synth = await synthesizeSpeechUrl(API_BASE, msg.content, msgLang, speechRate);
      audioUrl = synth.audioUrl;
      if (audioUrl) {
        blobUrlsRef.current.push(audioUrl);
      }
    }
    setMessages((prev) =>
      prev.map((m) => (m.id === msg.id ? { ...m, audioUrl, audioLoading: false } : m))
    );
    await playVoiceAudioUrl(audioUrl, {
      text: msg.content,
      language: msgLang,
      rate: speechRate,
      onStart: () => setIsSpeaking(true),
      onEnd: () => setIsSpeaking(false),
    });
  }

  async function speakText(text: string, langCode = language) {
    if (!text) return;
    unlockBrowserAudio();
    const existing = [...messages].reverse().find((m) => m.role === 'assistant' && m.content === text);
    if (existing) {
      await replayMessageVoice(existing);
      return;
    }
    let audioUrl: string | null = null;
    if (sarvamConfiguredRef.current !== false) {
      const synth = await synthesizeSpeechUrl(API_BASE, text, langCode, speechRate);
      audioUrl = synth.audioUrl;
      if (audioUrl) blobUrlsRef.current.push(audioUrl);
    }
    await playPreparedAudio(audioUrl, text, langCode);
  }

  function stopSpeaking() {
    stopAllBrowserAudio();
    if (synthRef.current) {
      synthRef.current.cancel();
    }
    setIsSpeaking(false);
  }

  async function sendMessage(text: string, simulateFailure = false) {
    if (!text.trim() || isProcessing) return;

    unlockBrowserAudio();
    idleDeadlineRef.current = Date.now() + 40000;
    setIdleCountdown(40);
    addUserMessage(text);
    setInputText('');
    setIsProcessing(true);
    setSuggestions([]);

    try {
      const res = await fetch(`${API_BASE}/consultations/${consultationId}/message`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          content: text,
          language,
          simulate_failure: simulateFailure,
          llm_provider: llmProvider,
        }),
      });

      if (res.ok) {
        const data = await res.json();
        const replyLang = data.consultation?.language || language;
        setConsultation(data.consultation);
        setIsEmergency(data.is_emergency);

        if (data.assistant_response) {
          const msgId = addAssistantMessage(data.assistant_response, replyLang, data.provider_used);
          void deliverAssistantVoice(msgId, data.assistant_response, replyLang);
        } else if (micActiveRef.current) {
          scheduleMicResume();
        }

        if (data.suggestions) {
          setSuggestions(data.suggestions);
        }

        if (
          data.consultation.state === 'COMPLETED' ||
          data.consultation.state === 'CARE_NAVIGATION' ||
          data.consultation.state === 'CONFIRMATION' ||
          data.is_emergency
        ) {
          setShowSummary(true);
          fetchNavigation(locationHint || undefined);
        }
      } else {
        const msgId = addAssistantMessage('Could not process your message. Please try again.');
        void deliverAssistantVoice(msgId, 'Could not process your message. Please try again.');
      }
    } catch {
      const errMsg =
        'Connection issue detected. Your confirmed details are saved. For emergencies, call 112 immediately.';
      const msgId = addAssistantMessage(errMsg);
      void deliverAssistantVoice(msgId, errMsg);
    }
    setIsProcessing(false);
  }

  async function downloadSummaryPdf() {
    try {
      const res = await fetch(`${API_BASE}/consultations/${consultationId}/summary/pdf`);
      if (res.ok) {
        const blob = await res.blob();
        const url = URL.createObjectURL(blob);
        const a = document.createElement('a');
        a.href = url;
        a.download = `arogyavaani-summary-${consultationId.slice(0, 8)}.pdf`;
        a.click();
        URL.revokeObjectURL(url);
      }
    } catch {}
  }

  async function submitCorrection(e: React.FormEvent) {
    e.preventDefault();
    if (!corrValue.trim()) return;
    unlockBrowserAudio();
    try {
      const res = await fetch(`${API_BASE}/consultations/${consultationId}/correct`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          field: corrField,
          corrected_value: corrValue,
          llm_provider: llmProvider,
        }),
      });
      if (res.ok) {
        const data = await res.json();
        const replyLang = data.consultation?.language || language;
        setConsultation(data.consultation);
        if (data.assistant_response) {
          const msgId = addAssistantMessage(data.assistant_response, replyLang, data.provider_used);
          void deliverAssistantVoice(msgId, data.assistant_response, replyLang);
        }
        setSuggestions(data.suggestions || []);
        setCorrValue('');
      }
    } catch {}
    setCorrectionMode(false);
  }

  async function confirmSummary(confirmed: boolean) {
    unlockBrowserAudio();
    try {
      const res = await fetch(`${API_BASE}/consultations/${consultationId}/confirm`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ confirmed, llm_provider: llmProvider }),
      });
      if (res.ok) {
        const data = await res.json();
        const replyLang = data.consultation?.language || language;
        setConsultation(data.consultation);
        if (data.assistant_response) {
          const msgId = addAssistantMessage(data.assistant_response, replyLang, data.provider_used);
          void deliverAssistantVoice(msgId, data.assistant_response, replyLang);
        }
        setSuggestions(data.suggestions || []);
        if (confirmed) fetchNavigation(locationHint || undefined);
      }
    } catch {}
  }

  const currentStepIdx = Math.max(
    0,
    PROGRESS_STEPS.findIndex((s) => s.key === consultation?.state)
  );
  const voiceStateLabel = !isOnline
    ? 'Disconnected'
    : isPaused
    ? 'Paused'
    : isListening
    ? 'Listening'
    : isProcessing
    ? 'Thinking'
    : isSpeaking
    ? 'Speaking'
    : 'Ready';

  function togglePause() {
    if (!isPaused) {
      stopListening();
      stopSpeaking();
      setIsPaused(true);
    } else {
      setIsPaused(false);
    }
  }

  const activeSuggestions =
    quickPrompt && !usedQuickPrompt && consultation?.state === 'SYMPTOM_COLLECTION'
      ? [quickPrompt, ...suggestions]
      : suggestions;

  const t = getTranslations((language as SupportedLanguage) || 'en');

  return (
    <div
      className={`min-h-screen flex flex-col ${
        highContrast ? 'bg-black text-white' : 'bg-white text-black'
      } ${largeText ? 'text-base' : ''}`}
    >
      {/* Top Studio Header */}
      <header className="bg-white/95 backdrop-blur-md border-b border-neutral-200 px-4 py-2.5 sticky top-0 z-50">
        <div className="max-w-7xl mx-auto flex items-center justify-between flex-wrap gap-2">
          <div className="flex items-center gap-3">
            <button
              onClick={() => {
                stopSpeaking();
                stopListening();
                onBack();
              }}
              className="px-3 py-1.5 rounded-xl bg-white border border-black hover:bg-black hover:text-white text-black font-semibold text-xs transition-colors"
            >
              {t.consult.homeButton}
            </button>
            <div className="w-8 h-8 rounded-xl bg-black flex items-center justify-center border border-black shadow-xs shrink-0">
              <svg width="17" height="17" viewBox="0 0 24 24" fill="none" stroke="#dc2626" strokeWidth="3.2" strokeLinecap="round">
                <path d="M12 3v18M3 12h18" />
              </svg>
            </div>
            <div>
              <div className="flex items-center gap-2">
                <h1 className="font-extrabold text-black text-base">{t.consult.title}</h1>
                <span
                  className={`px-2.5 py-0.5 rounded-full text-[11px] font-bold border ${
                    !isOnline
                      ? 'bg-black text-white border-black'
                      : isListening
                      ? 'bg-black text-white border-black animate-pulse'
                      : isSpeaking
                      ? 'bg-neutral-900 text-white border-black'
                      : isPaused
                      ? 'bg-neutral-200 text-black border-neutral-400'
                      : 'bg-neutral-100 text-black border-neutral-300'
                  }`}
                >
                  ● {voiceStateLabel}
                </span>
              </div>
              <p className="text-[11px] text-neutral-600">
                {isDemo ? 'Demo Mode Active' : 'Gemini ADK + Sarvam Voice'} • Session{' '}
                {consultationId.slice(0, 8)}
              </p>
            </div>
          </div>

          <div className="flex items-center gap-1.5 flex-wrap justify-end">
            <button
              onClick={togglePause}
              className={`px-2.5 py-1.5 rounded-xl text-xs font-semibold border ${
                isPaused
                  ? 'bg-black text-white border-black'
                  : 'bg-white border-neutral-300 text-black hover:border-black'
              }`}
            >
              {isPaused ? t.consult.resume : t.consult.pause}
            </button>
            <button
              onClick={() => {
                const next = !transcriptVisible;
                setTranscriptVisible(next);
                saveUserSettings({ transcriptVisible: next });
              }}
              className="px-2.5 py-1.5 rounded-xl text-xs font-semibold border border-neutral-300 bg-white text-black hover:border-black"
            >
              {transcriptVisible ? t.consult.hideText : t.consult.showText}
            </button>
            <select
              aria-label="Speech Speed"
              value={speechRate}
              onChange={(e) => {
                const r = parseFloat(e.target.value);
                setSpeechRate(r);
                saveUserSettings({ speechRate: r });
              }}
              className="px-2 py-1.5 rounded-xl border border-neutral-300 text-xs bg-white text-black font-medium"
            >
              <option value={0.8}>{t.consult.slow}</option>
              <option value={1.0}>{t.consult.normal}</option>
              <option value={1.2}>{t.consult.fast}</option>
            </select>
            <select
              aria-label="Language"
              value={language}
              onChange={(e) => onLanguageChange(e.target.value)}
              className="px-2 py-1.5 rounded-xl border border-neutral-300 text-xs bg-white text-black font-semibold"
            >
              <option value="en">EN</option>
              <option value="hi">हिन्दी</option>
              <option value="te">తెలుగు</option>
            </select>
            <select
              aria-label="Agent LLM"
              value={llmProvider}
              onChange={(e) => {
                const next = e.target.value as 'auto' | 'gemini' | 'sarvam';
                setLlmProvider(next);
                saveUserSettings({ llmProvider: next });
              }}
              className="px-2 py-1.5 rounded-xl border border-neutral-300 text-xs bg-white text-black font-semibold"
            >
              <option value="auto">Auto LLM</option>
              <option value="gemini">Gemini ADK</option>
              <option value="sarvam">Sarvam AI</option>
            </select>
            <button
              onClick={() => {
                unlockBrowserAudio();
                speakText(lastAssistantText);
              }}
              disabled={!lastAssistantText}
              className="px-2.5 py-1.5 bg-white border border-black text-black hover:bg-black hover:text-white rounded-xl text-xs font-semibold disabled:opacity-40 transition-colors"
            >
              {t.consult.repeat}
            </button>
            <button
              onClick={() => {
                unlockBrowserAudio();
                if (!isMuted) stopSpeaking();
                setIsMuted(!isMuted);
              }}
              className={`px-2.5 py-1.5 rounded-xl text-xs font-semibold border ${
                isMuted
                  ? 'bg-neutral-200 border-neutral-400 text-black'
                  : 'bg-black border-black text-white'
              }`}
            >
              {isMuted ? t.consult.muted : t.consult.sound}
            </button>
            <a
              href="tel:112"
              className="px-3 py-1.5 bg-[#dc2626] hover:bg-[#b91c1c] text-white rounded-xl text-xs font-extrabold flex items-center gap-1 shadow-sm active:scale-95 transition-all"
              aria-label="Call Emergency 112"
            >
              <span className="w-1.5 h-1.5 rounded-full bg-white animate-pulse"></span>
              <span>112</span>
            </a>
          </div>
        </div>

        {/* Visual Step Stepper */}
        <div className="max-w-7xl mx-auto mt-2.5 pt-2 border-t border-neutral-200 flex items-center gap-1.5 overflow-x-auto">
          {PROGRESS_STEPS.map((st, idx) => {
            const isDone = idx < currentStepIdx || consultation?.state === 'COMPLETED';
            const isCurrent = st.key === consultation?.state;
            const stepLabel = t.consult.stepLabels[idx] || st.label;
            return (
              <div
                key={st.key}
                className={`px-3 py-1 rounded-full text-[11px] font-semibold whitespace-nowrap transition-all border ${
                  isEmergency
                    ? 'bg-black text-white border-black'
                    : isCurrent
                    ? 'bg-black text-white border-black'
                    : isDone
                    ? 'bg-neutral-200 text-black border-neutral-400'
                    : 'bg-white text-neutral-500 border-neutral-200'
                }`}
              >
                {idx + 1}. {stepLabel}
              </div>
            );
          })}
        </div>
      </header>

      {voiceNotice && (
        <div className="bg-neutral-100 border-b border-neutral-300 px-4 py-1.5 text-center text-xs text-black font-medium">
          {voiceNotice}
        </div>
      )}

      {isEmergency && (
        <div className="bg-[#dc2626] text-white px-4 py-3 text-center font-bold border-b border-[#b91c1c] emergency-flash flex items-center justify-center flex-wrap gap-3">
          <span className="text-sm">{t.home.emergencyAlert}</span>
          <a
            href="tel:112"
            className="inline-flex items-center gap-1.5 bg-white text-[#dc2626] hover:bg-neutral-100 px-4 py-1.5 rounded-xl font-extrabold text-xs shadow-md active:scale-95 transition-all"
          >
            <span className="w-2 h-2 rounded-full bg-[#dc2626] animate-pulse"></span>
            {t.home.call112}
          </a>
        </div>
      )}

      {/* Main Two-Column Studio */}
      <div className="flex-1 max-w-7xl w-full mx-auto px-4 py-4 grid lg:grid-cols-12 gap-5">
        {/* Left/Center: Conversation + Voice Input */}
        <div className="lg:col-span-8 flex flex-col bg-white rounded-3xl border border-black overflow-hidden min-h-[70vh]">
          {/* Messages */}
          <div className="flex-1 overflow-y-auto p-4 sm:p-5 space-y-4 bg-white">
            {!isOnline && (
              <div className="bg-neutral-100 border border-black text-black rounded-xl p-3 text-xs font-medium">
                {t.consult.offlineWarning}
              </div>
            )}
            {isPaused && (
              <div className="bg-neutral-100 border border-black text-black rounded-xl p-3 text-xs font-semibold text-center">
                {t.consult.pausedWarning}
              </div>
            )}
            {!transcriptVisible ? (
              <div className="bg-neutral-50 rounded-2xl p-8 text-center text-sm text-black border border-neutral-300 space-y-3">
                <p>{t.consult.hiddenTranscriptNotice}</p>
                {(() => {
                  const latestAsst = [...messages].reverse().find((m) => m.role === 'assistant');
                  if (!latestAsst) return null;
                  return (
                    <div className="flex flex-col items-center gap-2 pt-2">
                      {latestAsst.audioUrl && (
                        <audio
                          controls
                          src={latestAsst.audioUrl}
                          preload="metadata"
                          onPlay={() => stopAllBrowserAudio()}
                          className="w-full max-w-xs h-8"
                        />
                      )}
                      <button
                        type="button"
                        onClick={() => replayMessageVoice(latestAsst)}
                        className="px-4 py-1.5 rounded-full bg-black text-white text-xs font-semibold"
                      >
                        {t.consult.hearLatest}
                      </button>
                    </div>
                  );
                })()}
              </div>
            ) : (
              messages.map((msg) => (
                <div
                  key={msg.id}
                  className={`flex ${msg.role === 'user' ? 'justify-end' : 'justify-start'}`}
                >
                  <div
                    className={`max-w-[85%] rounded-2xl px-4 py-3 ${
                      msg.role === 'user'
                        ? 'bg-black text-white rounded-br-sm'
                        : isEmergency && msg.content.includes('EMERGENCY')
                        ? 'bg-neutral-900 border-2 border-black text-white rounded-bl-sm'
                        : 'bg-neutral-100 text-black rounded-bl-sm border border-neutral-300'
                    }`}
                  >
                    <p className={`${largeText ? 'text-base' : 'text-sm'} whitespace-pre-wrap leading-relaxed`}>
                      {msg.content}
                    </p>
                    {msg.role === 'assistant' && (
                      <div className="mt-2 pt-2 border-t border-neutral-300 space-y-1.5">
                        {msg.audioLoading && (
                          <div className="text-[11px] text-neutral-700 font-medium animate-pulse">
                            {t.home.generatingVoice}
                          </div>
                        )}
                        {msg.audioUrl && (
                          <audio
                            controls
                            src={msg.audioUrl}
                            preload="metadata"
                            onPlay={() => stopAllBrowserAudio()}
                            className="w-full h-8 max-w-xs"
                          />
                        )}
                        <div className="flex items-center justify-between gap-2 flex-wrap">
                          <button
                            type="button"
                            onClick={() => replayMessageVoice(msg)}
                            className="text-[11px] font-semibold underline inline-flex items-center gap-1"
                          >
                            {msg.audioUrl ? t.home.replayVoice : t.home.listenVoice}
                          </button>
                          {msg.providerUsed && msg.providerUsed !== 'deterministic' && (
                            <span className="text-[10px] px-2 py-0.5 rounded-full bg-white text-black border border-neutral-400 font-medium">
                              {msg.providerUsed === 'sarvam_llm'
                                ? 'Sarvam AI LLM'
                                : msg.providerUsed === 'google_adk'
                                ? 'Gemini ADK'
                                : 'Gemini AI'}
                            </span>
                          )}
                        </div>
                      </div>
                    )}
                    <span className="text-[10px] opacity-60 mt-1 block">
                      {msg.timestamp.toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' })}
                    </span>
                  </div>
                </div>
              ))
            )}

            {isProcessing && (
              <div className="flex justify-start">
                <div className="bg-neutral-100 border border-neutral-300 rounded-2xl px-4 py-3 rounded-bl-sm flex items-center gap-2">
                  <span className="text-xs font-medium text-black">{t.consult.evaluatingSafely}</span>
                  <div className="flex gap-1">
                    <div className="w-2 h-2 bg-black rounded-full animate-bounce"></div>
                    <div
                      className="w-2 h-2 bg-black rounded-full animate-bounce"
                      style={{ animationDelay: '0.12s' }}
                    ></div>
                    <div
                      className="w-2 h-2 bg-black rounded-full animate-bounce"
                      style={{ animationDelay: '0.24s' }}
                    ></div>
                  </div>
                </div>
              </div>
            )}

            <div ref={messagesEndRef} />
          </div>

          {/* Quick Suggestion Chips */}
          {activeSuggestions.length > 0 && (
            <div className="px-4 py-2.5 bg-neutral-50 border-t border-neutral-200 flex gap-2 overflow-x-auto">
              {activeSuggestions.map((s, i) => (
                <button
                  key={i}
                  onClick={() => {
                    unlockBrowserAudio();
                    if (s === quickPrompt) setUsedQuickPrompt(true);
                    sendMessage(s);
                  }}
                  className="px-4 py-2 bg-white hover:bg-black hover:text-white border border-black rounded-full text-xs sm:text-sm font-semibold text-black whitespace-nowrap transition-all"
                >
                  {s}
                </button>
              ))}
            </div>
          )}

          {/* Voice Orb + Input Dock */}
          <div className="p-4 bg-white border-t border-neutral-200 space-y-2">
            <div className="flex items-center gap-3">
              <button
                onClick={micActive ? () => stopListening(true) : startListening}
                disabled={(!speechSupported && !micActive) || isPaused}
                aria-label={micActive ? t.home.turnOffMic : t.home.tapToSpeak}
                className={`relative w-16 h-16 rounded-full flex items-center justify-center transition-all shrink-0 border-2 border-black ${
                  micActive
                    ? 'bg-white text-black mic-pulse scale-105'
                    : speechSupported
                    ? 'bg-black hover:bg-neutral-900 text-white voice-orb-idle'
                    : 'bg-neutral-200 text-neutral-500 border-neutral-300 cursor-not-allowed'
                }`}
              >
                {isListening ? (
                  <div className="flex gap-1 items-end h-6">
                    {[1, 2, 3, 4, 5].map((i) => (
                      <div key={i} className="wave-bar" style={{ animationDelay: `${i * 0.1}s` }} />
                    ))}
                  </div>
                ) : micActive ? (
                  <svg width="20" height="20" viewBox="0 0 24 24" fill="currentColor">
                    <rect x="6" y="6" width="12" height="12" rx="2" />
                  </svg>
                ) : (
                  <svg width="24" height="24" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2">
                    <rect x="9" y="2" width="6" height="12" rx="3" />
                    <path d="M5 10a7 7 0 0 0 14 0" />
                    <line x1="12" y1="17" x2="12" y2="22" />
                    <line x1="8" y1="22" x2="16" y2="22" />
                  </svg>
                )}
              </button>

              <div className="flex-1">
                <input
                  type="text"
                  value={inputText}
                  onChange={(e) => setInputText(e.target.value)}
                  onKeyDown={(e) => {
                    if (e.key === 'Enter') {
                      unlockBrowserAudio();
                      sendMessage(inputText);
                    }
                  }}
                  placeholder={t.consult.inputPlaceholder}
                  className="w-full px-4 py-3.5 rounded-2xl border border-neutral-400 focus:border-black outline-none text-sm bg-white text-black"
                  disabled={isProcessing || isPaused}
                />
              </div>

              <button
                onClick={() => {
                  unlockBrowserAudio();
                  sendMessage(inputText);
                }}
                disabled={!inputText.trim() || isProcessing || isPaused}
                className="px-5 h-12 bg-black hover:bg-neutral-800 disabled:bg-neutral-200 disabled:text-neutral-500 text-white rounded-2xl font-bold text-sm transition-colors shrink-0"
              >
                {t.consult.send}
              </button>

              {(ttsSupported || sarvamConfigured !== false) && isSpeaking && (
                <button
                  onClick={stopSpeaking}
                  title="Stop speaking"
                  className="h-12 px-3 rounded-2xl text-sm font-semibold bg-neutral-200 border border-black text-black shrink-0"
                >
                  {t.consult.stopSpeaking}
                </button>
              )}
            </div>

            {micActive && (
              <div className="bg-neutral-100 border border-black rounded-xl px-3 py-1.5 text-xs text-black font-medium flex items-center justify-between gap-2 flex-wrap">
                <span>
                  {isListening
                    ? `${t.home.listening} — ${
                        interimText
                          ? `"${interimText}"`
                          : t.home.autoOffNotice.replace('{s}', String(idleCountdown))
                      }`
                    : isProcessing
                    ? t.home.micProcessing
                    : isSpeaking
                    ? t.home.speakingVoice
                    : `${t.home.micActivePrompt} (${idleCountdown}s)`}
                </span>
                <button
                  type="button"
                  onClick={() => stopListening(false)}
                  className="px-2.5 py-0.5 rounded-lg bg-black text-white text-[11px] font-bold"
                >
                  {t.home.turnOffMic}
                </button>
              </div>
            )}
          </div>
        </div>

        {/* Right Sidebar: Doctor Intake & Care Summary Card */}
        <aside className="lg:col-span-4 space-y-4">
          {/* Patient Intake Card */}
          <div className="bg-white rounded-3xl p-5 border border-black space-y-4">
            <div className="flex items-center justify-between">
              <h2 className="font-bold text-black text-sm">{t.consult.clinicalIntake}</h2>
              <span className="text-[11px] px-2 py-0.5 rounded-full bg-neutral-100 border border-neutral-400 text-black font-semibold">
                {consultation?.consent_given ? t.consult.consentGiven : t.consult.awaitingConsent}
              </span>
            </div>

            <div className="grid grid-cols-2 gap-2 text-xs">
              <div className="p-2.5 rounded-xl bg-neutral-50 border border-neutral-200">
                <span className="text-neutral-600 block text-[11px]">{t.consult.patientLabel}</span>
                <span className="font-bold text-black capitalize">
                  {consultation?.patient_relationship || '—'}
                </span>
              </div>
              <div className="p-2.5 rounded-xl bg-neutral-50 border border-neutral-200">
                <span className="text-neutral-600 block text-[11px]">{t.consult.ageGroupLabel}</span>
                <span className="font-bold text-black capitalize">
                  {consultation?.patient_age_group || '—'}
                </span>
              </div>
            </div>

            {/* Extracted Symptoms */}
            <div className="space-y-2">
              <div className="flex items-center justify-between">
                <span className="text-xs font-bold text-black">{t.consult.symptomsTitle}</span>
                {consultation?.symptoms?.length ? (
                  <button
                    onClick={() => setCorrectionMode(!correctionMode)}
                    className="text-xs text-black font-semibold underline"
                  >
                    {t.consult.edit}
                  </button>
                ) : null}
              </div>

              {!consultation?.symptoms?.length ? (
                <p className="text-xs text-neutral-500 italic">{t.consult.noSymptoms}</p>
              ) : (
                <div className="space-y-2">
                  {consultation.symptoms.map((s) => (
                    <div
                      key={s.id}
                      className={`p-3 rounded-2xl border text-xs space-y-1 ${
                        s.is_warning_sign
                          ? 'bg-black text-white border-black'
                          : s.confirmed
                          ? 'bg-neutral-100 border-black'
                          : 'bg-neutral-50 border-neutral-300'
                      }`}
                    >
                      <div className="flex items-center justify-between">
                        <span className="font-bold capitalize">{s.name}</span>
                        <span className="text-[10px] font-semibold px-2 py-0.5 rounded-full bg-white text-black border border-neutral-300">
                          {s.confirmed ? 'Confirmed' : 'Draft'}
                        </span>
                      </div>
                      <p className={s.is_warning_sign ? 'text-neutral-200' : 'text-neutral-600'}>
                        Onset: <strong>{s.onset || '?'}</strong> • Severity:{' '}
                        <strong>{s.severity || '?'}</strong>
                      </p>
                    </div>
                  ))}
                </div>
              )}

              {correctionMode && (
                <form
                  onSubmit={submitCorrection}
                  className="bg-neutral-50 border border-black rounded-2xl p-3 space-y-2"
                >
                  <select
                    value={corrField}
                    onChange={(e) => setCorrField(e.target.value as 'onset' | 'severity' | 'duration')}
                    className="w-full px-2.5 py-1.5 rounded-lg border border-neutral-400 text-xs bg-white text-black"
                  >
                    <option value="onset">{t.consult.correctOnset}</option>
                    <option value="severity">{t.consult.correctSeverity}</option>
                    <option value="duration">{t.consult.correctDuration}</option>
                  </select>
                  <input
                    type="text"
                    value={corrValue}
                    onChange={(e) => setCorrValue(e.target.value)}
                    placeholder="e.g. yesterday evening"
                    className="w-full px-2.5 py-1.5 rounded-lg border border-neutral-400 text-xs bg-white text-black"
                  />
                  <div className="flex gap-2">
                    <button
                      type="submit"
                      className="flex-1 py-1.5 bg-black text-white rounded-lg text-xs font-semibold"
                    >
                      {t.consult.save}
                    </button>
                    <button
                      type="button"
                      onClick={() => setCorrectionMode(false)}
                      className="px-3 py-1.5 text-xs text-black border border-neutral-400 rounded-lg"
                    >
                      {t.consult.cancel}
                    </button>
                  </div>
                </form>
              )}
            </div>
          </div>

          {/* Summary & Care Navigation Card */}
          {(showSummary || consultation?.summary_text || navigation) && (
            <div className="bg-white rounded-3xl p-5 border border-black space-y-3">
              <div className="flex items-center justify-between">
                <h3 className="font-bold text-black text-sm">{t.consult.summaryCareGuide}</h3>
                {!consultation?.summary_confirmed && consultation?.state === 'CONFIRMATION' && (
                  <button
                    onClick={() => confirmSummary(true)}
                    className="px-2.5 py-1 bg-black text-white rounded-lg text-xs font-bold"
                  >
                    {t.consult.confirm}
                  </button>
                )}
              </div>

              {navigation && (
                <div className="p-3 rounded-2xl bg-neutral-50 border border-neutral-300 text-xs space-y-1.5">
                  <div className="font-bold text-black">
                    {navigation.care_level_label} ({navigation.urgency})
                  </div>
                  <p className="text-neutral-700">{navigation.description}</p>
                  <div className="flex gap-2 pt-1">
                    <input
                      type="text"
                      value={locationHint}
                      onChange={(e) => setLocationHint(e.target.value)}
                      placeholder="Village / PIN"
                      className="flex-1 px-2.5 py-1 rounded-lg border border-neutral-400 text-xs bg-white text-black"
                    />
                    <button
                      onClick={() => fetchNavigation(locationHint)}
                      className="px-2.5 py-1 bg-black text-white rounded-lg text-xs font-semibold"
                    >
                      {t.consult.mapButton}
                    </button>
                  </div>
                  <a
                    href={navigation.map_search_url}
                    target="_blank"
                    rel="noopener noreferrer"
                    className="inline-block text-black font-semibold underline pt-1"
                  >
                    {t.consult.openMaps}
                  </a>
                </div>
              )}

              <div className="grid grid-cols-2 gap-2 pt-1">
                <button
                  onClick={downloadSummaryPdf}
                  className="py-2 bg-black hover:bg-neutral-800 text-white rounded-xl text-xs font-bold"
                >
                  {t.consult.downloadPdf}
                </button>
                <Link
                  href={`/summary?id=${consultationId}`}
                  className="py-2 bg-white border border-black hover:bg-neutral-100 text-black rounded-xl text-xs font-bold text-center"
                >
                  {t.consult.fullSummary}
                </Link>
              </div>
            </div>
          )}
        </aside>
      </div>
    </div>
  );
}
