/**
 * kb.js — Knowledge Base utilities
 * All topic data comes from /static/data/kb.json — never hardcoded here.
 */

let _kb = null;

export async function loadKB() {
  if (_kb) return _kb;
  const resp = await fetch('/static/data/kb.json');
  _kb = await resp.json();
  return _kb;
}

export function getRoadmapList() {
  return ['frontend', 'backend', 'devops', 'full-stack', 'react'];
}

export async function getTopicsForRoadmap(roadmapKey) {
  const kb = await loadKB();
  return kb.roadmaps?.[roadmapKey]?.topics ?? [];
}

export async function getTopicBySlug(roadmapKey, slug) {
  const topics = await getTopicsForRoadmap(roadmapKey);
  return topics.find(t => t.slug === slug) ?? null;
}

export async function getNextTopic(roadmapKey, completedSlugs, snoozedSlugs) {
  const topics = await getTopicsForRoadmap(roadmapKey);
  const completedSet = new Set(completedSlugs);
  const snoozedSet = new Set(snoozedSlugs);
  return topics.find(t => !completedSet.has(t.slug) && !snoozedSet.has(t.slug)) ?? null;
}

export async function getRevisionTopics(roadmapKey, completedSlugs, count, quizHistory) {
  const topics = await getTopicsForRoadmap(roadmapKey);
  const completedSet = new Set(completedSlugs);

  // Prefer topics where last quiz result was "wrong"
  const wrongSlugs = new Set(
    (quizHistory || [])
      .filter(h => h.result === 'wrong')
      .map(h => h.slug)
  );

  let pool = topics.filter(t => completedSet.has(t.slug));

  // Sort: wrong-answer topics first
  pool.sort((a, b) => {
    const aWrong = wrongSlugs.has(a.slug) ? 0 : 1;
    const bWrong = wrongSlugs.has(b.slug) ? 0 : 1;
    return aWrong - bWrong;
  });

  // Shuffle within each tier
  const wrong = pool.filter(t => wrongSlugs.has(t.slug));
  const others = pool.filter(t => !wrongSlugs.has(t.slug));
  const shuffle = arr => arr.sort(() => Math.random() - 0.5);

  return [...shuffle(wrong), ...shuffle(others)].slice(0, count);
}

export function estimateTime(topic) {
  const res = topic.resources ?? {};
  const hasCourses = (res.courses?.length ?? 0) > 0;
  const hasVideos = (res.videos?.length ?? 0) > 0;
  const hasArticles = (res.articles?.length ?? 0) > 0;

  if (hasCourses) return 52;           // 45-60 min midpoint
  if (hasVideos && hasArticles) return 37; // 30-45 min midpoint
  if (hasVideos) return 25;            // 20-30 min midpoint
  if (hasArticles) return 17;          // 15-20 min midpoint
  return 15;                           // default
}
