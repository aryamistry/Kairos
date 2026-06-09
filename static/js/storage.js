/**
 * storage.js — localStorage persistence layer
 * All Kairos data lives under kairos_user, kairos_progress, kairos_session.
 */

const KEYS = {
  USER:     'kairos_user',
  PROGRESS: 'kairos_progress',
  SESSION:  'kairos_session',
};

function safeRead(key, fallback) {
  try {
    const raw = localStorage.getItem(key);
    return raw ? JSON.parse(raw) : fallback;
  } catch {
    return fallback;
  }
}

function safeWrite(key, data) {
  try {
    localStorage.setItem(key, JSON.stringify(data));
  } catch (e) {
    console.warn('kairos storage write failed:', e);
  }
}

// ── Default shapes ──────────────────────────────────────────────────────────

const DEFAULT_USER = {
  name: '',
  roadmap: 'frontend',
  goal: 'curiosity',
  daily_baseline: 45,
};

const DEFAULT_PROGRESS = {
  completed_topics: [],
  mastered_topics: [],
  needs_review: [],
  snoozed_topics: [],
  permanently_skipped: [],
  quiz_history: [],
};

const DEFAULT_SESSION = {
  last_session_date: null,
  streak_count: 0,
  grace_day_used: false,
  consecutive_high_exhaustion: 0,
  state: 'GREET',
  onboarding_complete: false,
};

// ── Public API ───────────────────────────────────────────────────────────────

export function loadProfile() {
  return { ...DEFAULT_USER, ...safeRead(KEYS.USER, {}) };
}

export function saveProfile(data) {
  safeWrite(KEYS.USER, { ...loadProfile(), ...data });
}

export function loadProgress() {
  const saved = safeRead(KEYS.PROGRESS, {});
  return { ...DEFAULT_PROGRESS, ...saved };
}

export function saveProgress(data) {
  safeWrite(KEYS.PROGRESS, { ...loadProgress(), ...data });
}

export function loadSession() {
  const saved = safeRead(KEYS.SESSION, {});
  return { ...DEFAULT_SESSION, ...saved };
}

export function saveSession(data) {
  safeWrite(KEYS.SESSION, { ...loadSession(), ...data });
}

export function clearAll() {
  Object.values(KEYS).forEach(k => localStorage.removeItem(k));
}
