export interface UserSettings {
  language: 'en' | 'hi' | 'te';
  llmProvider: 'auto' | 'gemini' | 'sarvam';
  speechRate: number;
  largeText: boolean;
  highContrast: boolean;
  transcriptVisible: boolean;
  lastConsultationId: string | null;
}

export const DEFAULT_SETTINGS: UserSettings = {
  language: 'en',
  llmProvider: 'auto',
  speechRate: 1.0,
  largeText: false,
  highContrast: false,
  transcriptVisible: true,
  lastConsultationId: null,
};

const STORAGE_KEY = 'arogyavaani_settings_v1';
export const SETTINGS_CHANGE_EVENT = 'arogyavaani_settings_changed';

export function loadUserSettings(): UserSettings {
  if (typeof window === 'undefined') return DEFAULT_SETTINGS;
  try {
    const raw = window.localStorage.getItem(STORAGE_KEY);
    if (!raw) return DEFAULT_SETTINGS;
    return { ...DEFAULT_SETTINGS, ...JSON.parse(raw) };
  } catch {
    return DEFAULT_SETTINGS;
  }
}

export function saveUserSettings(partial: Partial<UserSettings>): UserSettings {
  const current = loadUserSettings();
  const next = { ...current, ...partial };
  if (typeof window !== 'undefined') {
    try {
      window.localStorage.setItem(STORAGE_KEY, JSON.stringify(next));
      window.dispatchEvent(new CustomEvent(SETTINGS_CHANGE_EVENT, { detail: next }));
    } catch {}
  }
  return next;
}
