'use client';

const SILENT_WAV_URI =
  'data:audio/wav;base64,UklGRiQAAABXQVZFZm10IBAAAAABAAEAQB8AAEAfAAABAAgAZGF0YQAAAAA=';

let sharedAudio: HTMLAudioElement | null = null;
let sharedAudioCtx: AudioContext | null = null;
let activeBufferSource: AudioBufferSourceNode | null = null;
let audioUnlocked = false;
let playbackToken = 0;

export function cleanTextForSpeech(text: string): string {
  return text
    .replace(/[*_`#]+/g, ' ')
    .replace(/[\r\n]+/g, '. ')
    .replace(/\s+/g, ' ')
    .trim();
}

/**
 * Unlock browser audio playback synchronously inside a user gesture handler
 * (click, submit, keydown) so delayed async TTS responses can play automatically
 * even after multi-second LLM + STT/TTS round-trips.
 */
export function unlockBrowserAudio(): void {
  if (typeof window === 'undefined') return;

  try {
    const AudioCtx =
      window.AudioContext ||
      (window as unknown as { webkitAudioContext?: typeof AudioContext }).webkitAudioContext;
    if (AudioCtx) {
      if (!sharedAudioCtx) {
        sharedAudioCtx = new AudioCtx();
      }
      if (sharedAudioCtx.state === 'suspended') {
        sharedAudioCtx.resume().catch(() => {});
      }
      const buf = sharedAudioCtx.createBuffer(1, 1, 22050);
      const src = sharedAudioCtx.createBufferSource();
      src.buffer = buf;
      src.connect(sharedAudioCtx.destination);
      src.start(0);
    }
  } catch {}

  try {
    if (!sharedAudio) {
      sharedAudio = new Audio();
    }
    if (!audioUnlocked && sharedAudio.paused) {
      sharedAudio.muted = true;
      sharedAudio.src = SILENT_WAV_URI;
      const playPromise = sharedAudio.play();
      if (playPromise && typeof playPromise.then === 'function') {
        playPromise
          .then(() => {
            audioUnlocked = true;
            if (sharedAudio && sharedAudio.src === SILENT_WAV_URI) {
              sharedAudio.pause();
              sharedAudio.currentTime = 0;
              sharedAudio.muted = false;
            }
          })
          .catch(() => {
            if (sharedAudio) {
              sharedAudio.muted = false;
            }
          });
      }
    }
  } catch {}
}

export function base64ToBlobUrl(base64Audio: string, format = 'wav'): string | null {
  if (typeof window === 'undefined' || !base64Audio) return null;
  try {
    const binary = window.atob(base64Audio);
    const bytes = new Uint8Array(binary.length);
    for (let i = 0; i < binary.length; i += 1) {
      bytes[i] = binary.charCodeAt(i);
    }
    const mime = format === 'mp3' ? 'audio/mpeg' : 'audio/wav';
    const blob = new Blob([bytes], { type: mime });
    return URL.createObjectURL(blob);
  } catch {
    return null;
  }
}

export function stopAllBrowserAudio(): void {
  playbackToken += 1;

  if (sharedAudio) {
    try {
      sharedAudio.onended = null;
      sharedAudio.onerror = null;
      sharedAudio.pause();
      sharedAudio.currentTime = 0;
    } catch {}
  }

  if (activeBufferSource) {
    try {
      activeBufferSource.onended = null;
      activeBufferSource.stop();
    } catch {}
    activeBufferSource = null;
  }

  if (typeof window !== 'undefined' && 'speechSynthesis' in window) {
    try {
      window.speechSynthesis.cancel();
    } catch {}
  }
}

export interface SynthesisResult {
  audioUrl: string | null;
  provider: string;
}

export async function synthesizeSpeechUrl(
  apiBase: string,
  text: string,
  language: string,
  speed = 1.0
): Promise<SynthesisResult> {
  const cleaned = cleanTextForSpeech(text);
  if (!cleaned) {
    return { audioUrl: null, provider: 'none' };
  }

  try {
    const res = await fetch(`${apiBase}/voice/tts`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({
        text: cleaned,
        language,
        speed: Math.max(0.5, Math.min(2.0, speed)),
      }),
    });

    if (!res.ok) {
      return { audioUrl: null, provider: 'browser_fallback' };
    }

    const data = await res.json();
    if (data.audio) {
      const url = base64ToBlobUrl(data.audio, data.format || 'wav');
      if (url) {
        return { audioUrl: url, provider: data.provider || 'sarvam' };
      }
    }

    return { audioUrl: null, provider: data.provider || 'browser_fallback' };
  } catch {
    return { audioUrl: null, provider: 'browser_fallback' };
  }
}

export interface PlayVoiceOptions {
  text: string;
  language: string;
  rate?: number;
  onStart?: () => void;
  onEnd?: () => void;
  onAutoplayBlocked?: () => void;
}

function speakWithBrowserSynthesis(
  text: string,
  language: string,
  rate: number,
  token: number,
  options: PlayVoiceOptions
): boolean {
  if (typeof window === 'undefined' || !('speechSynthesis' in window)) {
    options.onEnd?.();
    return false;
  }

  const cleaned = cleanTextForSpeech(text);
  if (!cleaned) {
    options.onEnd?.();
    return false;
  }

  try {
    const utterance = new SpeechSynthesisUtterance(cleaned);
    utterance.lang = language === 'te' ? 'te-IN' : language === 'hi' ? 'hi-IN' : 'en-IN';
    utterance.rate = Math.max(0.5, Math.min(2.0, rate));
    utterance.pitch = 1;
    utterance.onstart = () => {
      if (playbackToken === token) {
        options.onStart?.();
      }
    };
    utterance.onend = () => {
      if (playbackToken === token) {
        options.onEnd?.();
      }
    };
    utterance.onerror = () => {
      if (playbackToken === token) {
        options.onEnd?.();
      }
    };
    window.speechSynthesis.speak(utterance);
    if (playbackToken === token) {
      options.onStart?.();
    }
    return true;
  } catch {
    options.onEnd?.();
    return false;
  }
}

export async function playVoiceAudioUrl(
  audioUrl: string | null | undefined,
  options: PlayVoiceOptions
): Promise<boolean> {
  stopAllBrowserAudio();
  const token = playbackToken;
  const rate = options.rate ?? 1.0;

  if (audioUrl && typeof window !== 'undefined') {
    try {
      if (!sharedAudio) {
        sharedAudio = new Audio();
      }
      const audio = sharedAudio;
      audio.muted = false;
      audio.src = audioUrl;
      audio.playbackRate = Math.max(0.5, Math.min(2.0, rate));
      audio.onended = () => {
        if (playbackToken === token) {
          options.onEnd?.();
        }
      };
      audio.onerror = () => {
        if (playbackToken === token) {
          options.onEnd?.();
        }
      };

      await audio.play();
      if (playbackToken === token) {
        audioUnlocked = true;
        options.onStart?.();
      }
      return true;
    } catch {
      // Fallback 1: try unlocked AudioContext decode + playback
      if (sharedAudioCtx && sharedAudioCtx.state === 'running') {
        try {
          const resp = await fetch(audioUrl);
          const arrBuf = await resp.arrayBuffer();
          const audioBuf = await sharedAudioCtx.decodeAudioData(arrBuf);
          if (playbackToken !== token) return false;
          const src = sharedAudioCtx.createBufferSource();
          src.buffer = audioBuf;
          src.playbackRate.value = Math.max(0.5, Math.min(2.0, rate));
          src.connect(sharedAudioCtx.destination);
          activeBufferSource = src;
          src.onended = () => {
            if (activeBufferSource === src) activeBufferSource = null;
            if (playbackToken === token) options.onEnd?.();
          };
          src.start(0);
          if (playbackToken === token) options.onStart?.();
          return true;
        } catch {}
      }

      // Fallback 2: browser speech synthesis if audio playback was blocked by browser policy
      if (playbackToken === token) {
        options.onEnd?.();
        options.onAutoplayBlocked?.();
      }
      return false;
    }
  }

  return speakWithBrowserSynthesis(options.text, options.language, rate, token, options);
}
