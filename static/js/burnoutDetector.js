/**
 * burnoutDetector.js — Detects burnout and returns appropriate responses.
 */

export function checkBurnout(session, progress, userMessage) {
  const msg = (userMessage || '').toLowerCase();

  // A: 3+ consecutive high-exhaustion days
  if ((session.consecutive_high_exhaustion ?? 0) >= 3) return true;

  // B: burnout keywords in message
  const burnoutWords = ['burnout', 'burn out', 'quit', 'give up',
    "can't do this", 'hate this', 'done with this', 'i give up'];
  if (burnoutWords.some(w => msg.includes(w))) return true;

  // C: last 4 quiz entries all skipped
  const history = progress.quiz_history ?? [];
  if (history.length >= 4) {
    const last4 = history.slice(-4);
    if (last4.every(h => h.result === 'skipped')) return true;
  }

  // D: 10+ day gap AND had a streak > 3
  if (session.last_session_date && session.streak_count > 3) {
    const last = new Date(session.last_session_date);
    const now = new Date();
    const diffDays = Math.floor((now - last) / (1000 * 60 * 60 * 24));
    if (diffDays > 10) return true;
  }

  return false;
}

export function getBurnoutResponse() {
  return `Hey — I noticed things might be feeling heavy right now. That's completely okay. 💙

Before we do anything else, I want to check in. What's going on?`;
}

export function getBurnoutFollowup(choice) {
  const responses = {
    too_hard: `Got it. Let's dial it back — I'll find you something lighter and we can re-explain anything that felt confusing. No pressure to rush through anything.`,
    too_busy: `Life gets busy — that's real. How about this: for the next 5 days, we do just 10-minute micro sessions. One small thing each day. That's it. You in?`,
    lost_motivation: `You've come further than you think. Let me show you what you've already covered — sometimes seeing the progress helps. You didn't start from zero.`,
    rough_patch: `Take today off. Seriously. Rest is part of the process, not a break from it. I'll be right here when you're ready to come back. No guilt, no pressure. 🌱`,
  };
  return responses[choice] ?? responses.rough_patch;
}
