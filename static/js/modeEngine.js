/**
 * modeEngine.js — Resolves learning mode from exhaustion + time.
 */

export function resolveMode(exhaustion, timeMinutes) {
  if (timeMinutes < 15) return 'SKIP';
  if (exhaustion >= 9) return 'REST';

  if (exhaustion <= 3) {
    if (timeMinutes >= 90) return 'DEEP_WORK';
    if (timeMinutes >= 45) return 'FOCUSED';
    return 'SPRINT';
  }
  if (exhaustion <= 6) {
    if (timeMinutes >= 60) return 'BALANCED';
    if (timeMinutes >= 30) return 'LIGHT_LEARN';
    return 'MICRO_NEW';
  }
  // exhaustion 7-8
  if (timeMinutes >= 30) return 'REVISION';
  return 'MICRO_REVISION';
}

export function getWhyToday(mode) {
  const map = {
    DEEP_WORK:      "You've got energy and time. Let's make it count.",
    FOCUSED:        "Solid focus window. One topic, done right.",
    SPRINT:         "Short on time but you're sharp — quick overview.",
    BALANCED:       "Mid-energy day. One new + one revision is the sweet spot.",
    LIGHT_LEARN:    "Not your peak — something light to keep the streak alive.",
    REVISION:       "You're tired. No new load. Just solidify what you know.",
    MICRO_NEW:      "Small session is still a session. That matters.",
    MICRO_REVISION: "Small session is still a session. That matters.",
    REST:           "The best thing you can do today is rest.",
    SKIP:           "Under 15 minutes isn't enough. Rest up.",
  };
  return map[mode] ?? "Let's keep the momentum going.";
}

export function getTopicCountForMode(mode) {
  if (mode === 'DEEP_WORK' || mode === 'BALANCED') return 2;
  if (mode === 'REVISION') return 3;
  if (mode === 'REST' || mode === 'SKIP') return 0;
  return 1;
}

export function isNewContentMode(mode) {
  return !['REVISION', 'MICRO_REVISION', 'REST', 'SKIP'].includes(mode);
}
