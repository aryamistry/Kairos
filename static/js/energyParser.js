/**
 * energyParser.js — Converts natural language energy input to 1-10 number.
 */

export function parseEnergy(userInput) {
  if (!userInput) return 5;
  const s = userInput.toLowerCase().trim();

  // Rule 1: digit 1-10
  const numMatch = s.match(/^(\d+)$/);
  if (numMatch) {
    const n = parseInt(numMatch[1], 10);
    if (n >= 1 && n <= 10) return n;
  }

  // Rule 2: TIER 1 — high energy → 2
  const tier1 = ['great', 'amazing', 'energized', 'fresh', 'pumped', 'ready',
    'motivated', 'fired up', 'feeling good', 'on fire', 'rested'];
  if (tier1.some(w => s.includes(w))) return 2;

  // Rule 3: TIER 2 — okay → 5
  const tier2 = ['okay', 'fine', 'decent', 'normal', 'alright', 'average',
    'not bad', 'could be worse', 'manageable', 'so-so', 'so so'];
  if (tier2.some(w => s.includes(w))) return 5;

  // Rule 4: TIER 3 — tired → 7
  const tier3 = ['tired', 'meh', 'low', 'drained', 'a bit tired',
    'not great', 'sluggish', 'slow', 'fatigued'];
  if (tier3.some(w => s.includes(w))) return 7;

  // Rule 5: TIER 4 — exhausted → 9
  const tier4 = ['exhausted', 'dead', 'burned out', 'burnt out', 'very tired',
    'destroyed', "can't focus", 'terrible', 'horrible', 'wiped out'];
  if (tier4.some(w => s.includes(w))) return 9;

  // Rule 6: uncertain
  if (s.includes("don't know") || s.includes('not sure') || s.includes('idk')) return 6;

  // Rule 7: negative tone
  const negTone = ['stressed', 'rough', 'hard', 'difficult', 'struggling'];
  if (negTone.some(w => s.includes(w))) return 7;

  // Rule 8: positive tone
  const posTone = ['woke up', 'morning', 'excited', 'happy', 'good'];
  if (posTone.some(w => s.includes(w))) return 3;

  // Rule 9: default
  return 5;
}

export function parseTime(userInput) {
  if (!userInput) return 0;
  const s = userInput.toLowerCase().trim();

  // "an hour" / "1 hour" / "one hour"
  if (s.includes('an hour') || s.match(/\bone\s+hour\b/)) return 60;
  if (s.match(/(\d+)\s*hour/)) {
    const h = parseInt(s.match(/(\d+)\s*hour/)[1], 10);
    return h * 60;
  }
  // "1.5 hours"
  if (s.match(/(\d+\.?\d*)\s*hour/)) {
    return Math.round(parseFloat(s.match(/(\d+\.?\d*)\s*hour/)[1]) * 60);
  }
  // "45 min" / "45 minutes"
  if (s.match(/(\d+)\s*min/)) {
    return parseInt(s.match(/(\d+)\s*min/)[1], 10);
  }
  // bare number
  if (s.match(/^(\d+)$/)) {
    const n = parseInt(s, 10);
    // heuristic: if <= 10 treat as hours, else minutes
    return n <= 10 ? n * 60 : n;
  }
  return 0;
}
