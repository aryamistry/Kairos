/**
 * stateMachine.js — Chat state machine for the Kairos learning bot.
 * Processes one user message at a time and returns the next bot response.
 */

import { parseEnergy, parseTime } from './energyParser.js';
import { resolveMode, getWhyToday, getTopicCountForMode, isNewContentMode } from './modeEngine.js';
import { checkBurnout, getBurnoutResponse, getBurnoutFollowup } from './burnoutDetector.js';
import {
  getTopicsForRoadmap, getNextTopic, getRevisionTopics, estimateTime
} from './kb.js';

// ── Helpers ──────────────────────────────────────────────────────────────────

function today() {
  return new Date().toISOString().split('T')[0];
}

function daysSince(dateStr) {
  if (!dateStr) return 999;
  const diff = new Date() - new Date(dateStr);
  return Math.floor(diff / (1000 * 60 * 60 * 24));
}

function closingLines() {
  return [
    "You showed up. That's the whole game.",
    "Small session or big — consistency beats intensity.",
    "Rest well. Tomorrow you go again.",
    "That's one more topic than yesterday.",
    "The people who win are just the ones who don't stop.",
  ];
}

function randomClosing() {
  const lines = closingLines();
  return lines[Math.floor(Math.random() * lines.length)];
}

// Was this slug suggested in the last 7 days?
function recentlyUsed(slug, quizHistory) {
  const cutoff = new Date();
  cutoff.setDate(cutoff.getDate() - 7);
  return (quizHistory || []).some(h =>
    h.slug === slug && new Date(h.date) >= cutoff
  );
}

// Apply goal-based bias to topic ordering
function applyGoalBias(topics, goal) {
  if (goal === 'career') {
    return [...topics].sort((a, b) => {
      const aMatch = (a.description || '').toLowerCase().includes('interview') ? 0 : 1;
      const bMatch = (b.description || '').toLowerCase().includes('interview') ? 0 : 1;
      return aMatch - bMatch;
    });
  }
  if (goal === 'practical') {
    return [...topics].sort((a, b) => {
      const aHas = Object.values(a.resources || {}).flat().length > 0 ? 0 : 1;
      const bHas = Object.values(b.resources || {}).flat().length > 0 ? 0 : 1;
      return aHas - bHas;
    });
  }
  if (goal === 'interview') {
    return [...topics].sort((a, b) => {
      const foundational = ['html', 'css', 'javascript', 'http', 'git', 'array', 'object'];
      const aF = foundational.some(f => (a.slug || '').includes(f)) ? 0 : 1;
      const bF = foundational.some(f => (b.slug || '').includes(f)) ? 0 : 1;
      return aF - bF;
    });
  }
  // curiosity → pure sequential (no sort)
  return topics;
}

// ── Main export ───────────────────────────────────────────────────────────────

export async function processMessage(userMessage, currentState, profile, progress, session) {
  const msg = (userMessage || '').trim();
  let nextState = currentState;
  let botResponse = null;
  let updatedSession = { ...session };
  let updatedProgress = { ...progress };
  let sideEffect = null;

  // ── GREET ──────────────────────────────────────────────────────────────────
  if (currentState === 'GREET') {
    if (!session.onboarding_complete) {
      nextState = 'ONBOARDING_1';
      botResponse = {
        type: 'text',
        text: "Hey! I'm Kairos — your personal learning coach. 👋\n\nLet's get you set up. Which roadmap are you following?",
      };
      return { nextState, botResponse, updatedSession, updatedProgress, sideEffect: 'SAVE' };
    }

    // Returning user
    const days = daysSince(session.last_session_date);
    let greeting = '';
    let forcedMode = null;

    if (days === 0) {
      // Same day — offer quiz-only
      nextState = 'SAME_DAY';
      botResponse = {
        type: 'text',
        text: `Hey ${profile.name || 'there'}! You already had a session today. 🎯\n\nWant to do a quick quiz on something you've covered?`,
        options: ['Yes, quiz me!', 'No thanks'],
      };
      return { nextState, botResponse, updatedSession, updatedProgress, sideEffect: null };
    } else if (days <= 1) {
      greeting = `Hey ${profile.name || 'there'}! Day ${session.streak_count > 0 ? session.streak_count : ''} 🔥 How are you feeling today?`;
    } else if (days <= 3) {
      greeting = `Hey ${profile.name || 'there'}! Been a couple of days. No guilt — let's just pick up. How are you feeling?`;
    } else if (days <= 7) {
      greeting = `Welcome back${profile.name ? ', ' + profile.name : ''}. It's been a while, but you're here now. That's what counts.\n\nHow are you feeling?`;
      forcedMode = 'REVISION';
    } else {
      greeting = `Long time no see${profile.name ? ', ' + profile.name : ''}. Let's start small today.\n\nHow are you feeling?`;
      forcedMode = 'MICRO_REVISION';
    }

    if (forcedMode) {
      updatedSession.forced_mode = forcedMode;
    }

    nextState = 'ENERGY_CHECK';
    botResponse = { type: 'text', text: greeting };
    return { nextState, botResponse, updatedSession, updatedProgress, sideEffect: 'SAVE' };
  }

  // ── SAME_DAY ───────────────────────────────────────────────────────────────
  if (currentState === 'SAME_DAY') {
    if (msg.toLowerCase().includes('yes') || msg.toLowerCase().includes('quiz')) {
      // Pick a completed topic for quiz
      const completed = progress.completed_topics || [];
      if (completed.length === 0) {
        nextState = 'GREET';
        botResponse = { type: 'text', text: "You haven't completed any topics yet — come back after your first session! 😊" };
      } else {
        const slug = completed[Math.floor(Math.random() * completed.length)];
        updatedSession.quiz_topic_slug = slug;
        updatedSession.quiz_mode = 'FOCUSED';
        nextState = 'QUIZ';
        botResponse = { type: 'quiz_request', slug, mode: 'FOCUSED' };
      }
    } else {
      nextState = 'GREET';
      botResponse = { type: 'text', text: "No problem! See you next session. Keep it up! 💪" };
    }
    return { nextState, botResponse, updatedSession, updatedProgress, sideEffect: null };
  }

  // ── ENERGY_CHECK ───────────────────────────────────────────────────────────
  if (currentState === 'ENERGY_CHECK') {
    // Check burnout first
    if (checkBurnout(session, progress, msg)) {
      nextState = 'BURNOUT_CHECK';
      botResponse = {
        type: 'text',
        text: getBurnoutResponse(),
        options: ["It's too hard", "I'm too busy", "Lost motivation", "Just a rough patch"],
        option_values: ['too_hard', 'too_busy', 'lost_motivation', 'rough_patch'],
      };
      return { nextState, botResponse, updatedSession, updatedProgress, sideEffect: 'SAVE' };
    }

    const exhaustion = parseEnergy(msg);
    updatedSession.exhaustion = exhaustion;

    if (exhaustion >= 7) {
      updatedSession.consecutive_high_exhaustion = (session.consecutive_high_exhaustion || 0) + 1;
    } else {
      updatedSession.consecutive_high_exhaustion = 0;
    }

    nextState = 'TIME_CHECK';
    botResponse = {
      type: 'text',
      text: exhaustion <= 3
        ? "Love the energy! ⚡ How much time do you have today?"
        : exhaustion <= 6
          ? "Got it. How much time do you have today?"
          : "Understood — we'll keep it light. How much time do you have?",
      options: ['15–30 min', '30–60 min', '1–2 hours', '2+ hours'],
      option_values: ['22', '45', '90', '120'],
    };
    return { nextState, botResponse, updatedSession, updatedProgress, sideEffect: 'SAVE' };
  }

  // ── TIME_CHECK ─────────────────────────────────────────────────────────────
  if (currentState === 'TIME_CHECK') {
    const timeMinutes = parseTime(msg) || parseInt(msg, 10) || 0;

    if (timeMinutes < 15) {
      nextState = 'GREET';
      botResponse = {
        type: 'text',
        text: "Under 15 minutes isn't quite enough for a proper session. Rest up and come back when you have a bit more time. 🌙",
      };
      return { nextState, botResponse, updatedSession, updatedProgress, sideEffect: 'SESSION_DONE' };
    }

    updatedSession.time_minutes = timeMinutes;

    // MODE_RESOLVE (internal)
    const mode = updatedSession.forced_mode || resolveMode(updatedSession.exhaustion || 5, timeMinutes);
    updatedSession.current_mode = mode;
    delete updatedSession.forced_mode;

    if (mode === 'REST') {
      nextState = 'GREET';
      botResponse = {
        type: 'text',
        text: "The best thing you can do today is rest. 💤\n\nSeriously — recovery is part of learning. See you tomorrow.",
      };
      return { nextState, botResponse, updatedSession, updatedProgress, sideEffect: 'SESSION_DONE' };
    }

    // Check burnout again after mode resolve
    if (checkBurnout(updatedSession, progress, '')) {
      nextState = 'BURNOUT_CHECK';
      botResponse = {
        type: 'text',
        text: getBurnoutResponse(),
        options: ["It's too hard", "I'm too busy", "Lost motivation", "Just a rough patch"],
        option_values: ['too_hard', 'too_busy', 'lost_motivation', 'rough_patch'],
      };
      return { nextState, botResponse, updatedSession, updatedProgress, sideEffect: 'SAVE' };
    }

    nextState = 'SUGGEST';
    // Fall through to SUGGEST immediately
    return await _handleSuggest(nextState, profile, updatedProgress, updatedSession);
  }

  // ── SUGGEST ────────────────────────────────────────────────────────────────
  if (currentState === 'SUGGEST') {
    return await _handleSuggest(nextState, profile, updatedProgress, updatedSession);
  }

  // ── COMPLETION_CHECK ───────────────────────────────────────────────────────
  if (currentState === 'COMPLETION_CHECK') {
    const lower = msg.toLowerCase();

    if (lower.includes('done') || lower.includes('finished') || lower.includes('complete') || lower === '✓') {
      const slug = session.current_topic_slug;
      if (slug && !updatedProgress.completed_topics.includes(slug)) {
        updatedProgress.completed_topics = [...updatedProgress.completed_topics, slug];
      }
      updatedSession.quiz_topic_slug = slug;
      nextState = 'QUIZ';
      botResponse = { type: 'quiz_request', slug, mode: session.current_mode };
      return { nextState, botResponse, updatedSession, updatedProgress, sideEffect: 'SAVE' };
    }

    if (lower.includes('snooze') || lower.includes('later') || lower.includes('skip')) {
      nextState = 'SNOOZE_OPTIONS';
      botResponse = {
        type: 'text',
        text: "No problem! When should I bring this back?",
        options: ['Tomorrow', 'In 3 days', 'Next week', 'Skip it entirely'],
        option_values: ['1', '3', '7', 'permanent'],
      };
      return { nextState, botResponse, updatedSession, updatedProgress, sideEffect: null };
    }

    // User might be asking a question — just acknowledge
    botResponse = {
      type: 'text',
      text: "Take your time! Let me know when you're done with the topic, or if you'd like to snooze it.",
      options: ['Mark as Done ✓', 'Snooze for Later'],
      option_values: ['done', 'snooze'],
    };
    return { nextState: 'COMPLETION_CHECK', botResponse, updatedSession, updatedProgress, sideEffect: null };
  }

  // ── SNOOZE_OPTIONS ─────────────────────────────────────────────────────────
  if (currentState === 'SNOOZE_OPTIONS') {
    const slug = session.current_topic_slug;
    const lower = msg.toLowerCase();
    let days = 1;

    if (lower.includes('3')) days = 3;
    else if (lower.includes('week') || lower.includes('7')) days = 7;
    else if (lower.includes('permanent') || lower.includes('entirely') || lower.includes('skip')) {
      // Permanently skip
      if (slug && !updatedProgress.permanently_skipped.includes(slug)) {
        updatedProgress.permanently_skipped = [...updatedProgress.permanently_skipped, slug];
      }
      nextState = 'WRAP';
      botResponse = { type: 'text', text: "Got it — skipped permanently. On to the next one!" };
      return { nextState, botResponse, updatedSession, updatedProgress, sideEffect: 'SAVE' };
    }

    const resurface = new Date();
    resurface.setDate(resurface.getDate() + days);
    const snoozed = updatedProgress.snoozed_topics.filter(s => s.slug !== slug);
    snoozed.push({ slug, resurface_date: resurface.toISOString() });
    updatedProgress.snoozed_topics = snoozed;

    nextState = 'WRAP';
    botResponse = {
      type: 'text',
      text: `Snoozed! I'll bring "${slug}" back in ${days} day${days > 1 ? 's' : ''}. 📅`,
    };
    return { nextState, botResponse, updatedSession, updatedProgress, sideEffect: 'SAVE' };
  }

  // ── QUIZ (handled externally via API — state machine just routes) ──────────
  if (currentState === 'QUIZ') {
    // Quiz answers come back as structured objects from the UI
    // msg format: "correct", "wrong", "skip"
    const slug = session.quiz_topic_slug;
    const result = msg; // 'correct' | 'wrong' | 'skip'

    const historyEntry = { slug, result, date: new Date().toISOString() };
    updatedProgress.quiz_history = [...(updatedProgress.quiz_history || []), historyEntry];

    if (result === 'correct') {
      const mastered = updatedProgress.mastered_topics.filter(m => m.slug !== slug);
      mastered.push({ slug, mastered_at: new Date().toISOString() });
      updatedProgress.mastered_topics = mastered;
      updatedProgress.needs_review = updatedProgress.needs_review.filter(s => s !== slug);
    } else if (result === 'wrong' || result === 'skip') {
      if (!updatedProgress.needs_review.includes(slug)) {
        updatedProgress.needs_review = [...updatedProgress.needs_review, slug];
      }
    }

    // Check if more topics in session
    const sessionTopics = session.session_topics || [];
    const doneIdx = sessionTopics.indexOf(slug);
    const remaining = sessionTopics.slice(doneIdx + 1);

    if (remaining.length > 0) {
      updatedSession.current_topic_slug = remaining[0];
      updatedSession.session_topics = remaining;
      nextState = 'COMPLETION_CHECK';
      botResponse = {
        type: 'quiz_request',
        slug: remaining[0],
        mode: session.current_mode,
      };
    } else {
      nextState = 'WRAP';
      return await _handleWrap(nextState, profile, updatedProgress, updatedSession);
    }

    return { nextState, botResponse, updatedSession, updatedProgress, sideEffect: 'SAVE' };
  }

  // ── WRAP ───────────────────────────────────────────────────────────────────
  if (currentState === 'WRAP') {
    return await _handleWrap('GREET', profile, updatedProgress, updatedSession);
  }

  // ── BURNOUT_CHECK ──────────────────────────────────────────────────────────
  if (currentState === 'BURNOUT_CHECK') {
    const choiceMap = {
      "it's too hard": 'too_hard',
      'too hard': 'too_hard',
      "i'm too busy": 'too_busy',
      'too busy': 'too_busy',
      'lost motivation': 'lost_motivation',
      'rough patch': 'rough_patch',
      'just a rough patch': 'rough_patch',
    };
    const lower = msg.toLowerCase();
    let choice = 'rough_patch';
    for (const [k, v] of Object.entries(choiceMap)) {
      if (lower.includes(k)) { choice = v; break; }
    }
    // Also handle option_values directly
    if (['too_hard', 'too_busy', 'lost_motivation', 'rough_patch'].includes(msg)) {
      choice = msg;
    }

    const followup = getBurnoutFollowup(choice);
    nextState = 'GREET';
    botResponse = { type: 'text', text: followup };
    return { nextState, botResponse, updatedSession, updatedProgress, sideEffect: 'SESSION_DONE' };
  }

  // ── ONBOARDING states (handled by onboarding.js, routed here) ─────────────
  if (currentState.startsWith('ONBOARDING_')) {
    // Delegate to onboarding module — return a signal
    return {
      nextState: currentState,
      botResponse: { type: 'onboarding_delegate', message: msg },
      updatedSession,
      updatedProgress,
      sideEffect: null,
    };
  }

  // Fallback
  return {
    nextState: 'GREET',
    botResponse: { type: 'text', text: "Let's start fresh. How are you feeling today?" },
    updatedSession,
    updatedProgress,
    sideEffect: null,
  };
}

// ── Internal helpers ──────────────────────────────────────────────────────────

async function _handleSuggest(nextState, profile, progress, session) {
  const mode = session.current_mode || 'FOCUSED';
  const count = getTopicCountForMode(mode);
  const roadmap = profile.roadmap || 'frontend';
  const goal = profile.goal || 'curiosity';

  if (count === 0) {
    return {
      nextState: 'GREET',
      botResponse: { type: 'text', text: getWhyToday(mode) },
      updatedSession: session,
      updatedProgress: progress,
      sideEffect: 'SESSION_DONE',
    };
  }

  const completedSlugs = progress.completed_topics || [];
  const snoozedSlugs = (progress.snoozed_topics || [])
    .filter(s => new Date(s.resurface_date) > new Date())
    .map(s => s.slug);
  const permanentlySkipped = progress.permanently_skipped || [];
  const quizHistory = progress.quiz_history || [];

  let topics = [];

  if (isNewContentMode(mode)) {
    // New content: get next unseen topics
    const allTopics = await getTopicsForRoadmap(roadmap);
    const excluded = new Set([...completedSlugs, ...snoozedSlugs, ...permanentlySkipped]);
    let candidates = allTopics.filter(t =>
      !excluded.has(t.slug) && !recentlyUsed(t.slug, quizHistory)
    );
    candidates = applyGoalBias(candidates, goal);
    topics = candidates.slice(0, count);
  } else {
    // Revision: pick from completed
    topics = await getRevisionTopics(roadmap, completedSlugs, count, quizHistory);
  }

  if (topics.length === 0) {
    return {
      nextState: 'WRAP',
      botResponse: {
        type: 'text',
        text: isNewContentMode(mode)
          ? "🎉 You've covered all the topics in this roadmap! Time to review or switch to a new one."
          : "No topics to revise yet — complete some topics first!",
      },
      updatedSession: session,
      updatedProgress: progress,
      sideEffect: 'SESSION_DONE',
    };
  }

  const updatedSession = {
    ...session,
    session_topics: topics.map(t => t.slug),
    current_topic_slug: topics[0].slug,
  };

  return {
    nextState: 'COMPLETION_CHECK',
    botResponse: {
      type: 'topic_cards',
      topics: topics.map(t => ({
        ...t,
        mode,
        why_today: getWhyToday(mode),
        estimated_minutes: estimateTime(t),
      })),
    },
    updatedSession,
    updatedProgress: progress,
    sideEffect: 'SAVE',
  };
}

async function _handleWrap(nextState, profile, progress, session) {
  const roadmap = profile.roadmap || 'frontend';
  const completedSlugs = progress.completed_topics || [];
  const snoozedSlugs = (progress.snoozed_topics || [])
    .filter(s => new Date(s.resurface_date) > new Date())
    .map(s => s.slug);

  const nextTopic = await getNextTopic(roadmap, completedSlugs, snoozedSlugs);
  const sessionTopics = session.session_topics || [];
  const quizHistory = progress.quiz_history || [];
  const sessionQuizzes = quizHistory.filter(h =>
    sessionTopics.includes(h.slug) &&
    new Date(h.date) > new Date(Date.now() - 2 * 60 * 60 * 1000)
  );

  const correct = sessionQuizzes.filter(h => h.result === 'correct').length;
  const wrong = sessionQuizzes.filter(h => h.result === 'wrong').length;
  const skipped = sessionQuizzes.filter(h => h.result === 'skipped').length;

  return {
    nextState,
    botResponse: {
      type: 'session_wrap',
      topics_covered: sessionTopics.length,
      quiz_correct: correct,
      quiz_wrong: wrong,
      quiz_skipped: skipped,
      streak: session.streak_count || 0,
      next_topic: nextTopic ? nextTopic.title : null,
      closing_line: randomClosing(),
    },
    updatedSession: { ...session, state: 'GREET' },
    updatedProgress: progress,
    sideEffect: 'SESSION_DONE',
  };
}
