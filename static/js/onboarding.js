/**
 * onboarding.js — Streamlined onboarding flow.
 * Only asks questions ONCE. Remembers everything.
 * Returns bot messages and handles user responses for each step.
 */

import { getRoadmapList, getTopicsForRoadmap } from './kb.js';
import { saveProfile, saveProgress, saveSession, loadProfile, loadProgress, loadSession } from './storage.js';

const ROADMAP_LABELS = {
  'frontend':   'Frontend',
  'backend':    'Backend',
  'devops':     'DevOps',
  'full-stack': 'Full Stack',
  'react':      'React',
};

export function getOnboardingStep1() {
  return {
    type: 'text',
    text: "Welcome to Kairos! 👋\n\nWhich roadmap are you following?",
    options: getRoadmapList().map(k => ROADMAP_LABELS[k] || k),
    option_values: getRoadmapList(),
    step: 1,
  };
}

export function getOnboardingStep2() {
  return {
    type: 'text',
    text: "Are you starting fresh or have you covered some topics already?",
    options: ['Starting fresh', 'Covered some already'],
    option_values: ['fresh', 'covered'],
    step: 2,
  };
}

export async function getOnboardingStep2b(roadmap) {
  const topics = await getTopicsForRoadmap(roadmap);
  return {
    type: 'checklist',
    text: "Check off the topics you've already covered:",
    topics: topics.map(t => ({ slug: t.slug, title: t.title })),
    step: '2b',
  };
}

export function getOnboardingStep3() {
  return {
    type: 'text',
    text: "What's your main goal?",
    options: ['Get a job', 'Build a project', 'Learn for fun', 'Crack interviews'],
    option_values: ['career', 'practical', 'curiosity', 'interview'],
    step: 3,
  };
}

export function getOnboardingStep4() {
  return {
    type: 'text',
    text: "How much time can you give daily on average?",
    options: ['15–30 min', '30–60 min', '1–2 hours', '2+ hours'],
    option_values: ['22', '45', '90', '120'],
    step: 4,
  };
}

export function getOnboardingStep5() {
  return {
    type: 'text',
    text: "Last one — what should I call you? (or tap Skip)",
    options: ['Skip'],
    option_values: ['skip'],
    step: 5,
    free_input: true,
  };
}

export async function processOnboardingMessage(msg, onboardingState, tempData) {
  const step = onboardingState;
  const lower = (msg || '').toLowerCase().trim();
  let nextStep = step;
  let botResponse = null;
  let updatedTemp = { ...tempData };

  if (step === 'ONBOARDING_1') {
    // Roadmap selection
    const roadmapKeys = getRoadmapList();
    const labelMap = Object.fromEntries(
      roadmapKeys.map(k => [ROADMAP_LABELS[k].toLowerCase(), k])
    );
    const chosen = labelMap[lower] || roadmapKeys.find(k => lower.includes(k)) || 'frontend';
    updatedTemp.roadmap = chosen;
    nextStep = 'ONBOARDING_2';
    botResponse = getOnboardingStep2();
  }
  else if (step === 'ONBOARDING_2') {
    if (lower.includes('covered') || lower === 'covered') {
      nextStep = 'ONBOARDING_2B';
      botResponse = await getOnboardingStep2b(updatedTemp.roadmap || 'frontend');
    } else {
      updatedTemp.completed_topics = [];
      nextStep = 'ONBOARDING_3';
      botResponse = getOnboardingStep3();
    }
  }
  else if (step === 'ONBOARDING_2B') {
    // msg is a JSON array of checked slugs from the checklist component
    try {
      const checked = JSON.parse(msg);
      updatedTemp.completed_topics = Array.isArray(checked) ? checked : [];
    } catch {
      updatedTemp.completed_topics = [];
    }
    nextStep = 'ONBOARDING_3';
    botResponse = getOnboardingStep3();
  }
  else if (step === 'ONBOARDING_3') {
    const goalMap = {
      'get a job': 'career', 'career': 'career',
      'build a project': 'practical', 'practical': 'practical',
      'learn for fun': 'curiosity', 'curiosity': 'curiosity',
      'crack interviews': 'interview', 'interview': 'interview',
    };
    updatedTemp.goal = goalMap[lower] || 'curiosity';
    nextStep = 'ONBOARDING_4';
    botResponse = getOnboardingStep4();
  }
  else if (step === 'ONBOARDING_4') {
    const timeMap = { '22': 22, '45': 45, '90': 90, '120': 120 };
    const baseline = timeMap[msg] || parseInt(msg, 10) || 45;
    updatedTemp.daily_baseline = baseline;
    nextStep = 'ONBOARDING_5';
    botResponse = getOnboardingStep5();
  }
  else if (step === 'ONBOARDING_5') {
    const name = (lower === 'skip' || lower === '') ? '' : msg.trim();
    updatedTemp.name = name;

    // ✅ PERSIST EVERYTHING - This is saved permanently
    saveProfile({
      name: updatedTemp.name || '',
      roadmap: updatedTemp.roadmap || 'frontend',
      goal: updatedTemp.goal || 'curiosity',
      daily_baseline: updatedTemp.daily_baseline || 45,
    });
    saveProgress({
      completed_topics: updatedTemp.completed_topics || [],
    });
    saveSession({ onboarding_complete: true, state: 'ENERGY_CHECK' });

    // Go straight to session start
    nextStep = 'ENERGY_CHECK';
    const greeting = name
      ? `Nice to meet you, ${name}! 🎉`
      : "You're all set! 🎉";
    botResponse = {
      type: 'text',
      text: `${greeting}\n\nReady for your first session?\n\nHow exhausted are you right now?`,
      options: ['Fresh 💚', 'A bit tired 🟡', 'Tired 🟠', 'Very exhausted 🔴'],
      option_values: ['1', '4', '7', '9'],
    };
  }

  return { nextStep, botResponse, updatedTemp };
}

