// Event -> sound table (spec section 5). Pure: the cues are data, mix.py turns them into audio.
import {FPS, type Plan} from './plan';
import type {Ev} from './types';

export type Cue = {t: number; file: string; db: number; pitch?: number};

/** Length of each sound in seconds, used to keep at most two playing at once. */
export const LENGTH: Record<string, number> = {
  whoosh_short: 0.35, whoosh_deep: 0.6, pop_click: 0.08, ui_sweep: 0.5, type_tick: 0.03, riser_1s: 1,
  impact_boom: 1, sub_drop: 0.8, counter_tick: 0.03, cash_kaching: 0.5, swipe_cut: 0.15, scan_beep: 0.12,
  glitch_zap: 0.15, success_ding: 0.5, logo_sting: 0.8,
};

export const MIN_GAP_FRAMES = 4;
export const MAX_OVERLAP = 2;
const WHOOSH_LEAD = 2;
const BIG_SLIDES = /^(hook\.title|rev\.model|con\.io)$/;

// Fixed-seed generator so the same episode always gets the same pop pitches.
const rng = (seed: number) => () => {
  seed = (seed + 0x6d2b79f5) | 0;
  let t = Math.imul(seed ^ (seed >>> 15), 1 | seed);
  t = (t + Math.imul(t ^ (t >>> 7), 61 | t)) ^ t;
  return ((t ^ (t >>> 14)) >>> 0) / 4294967296;
};

const sec = (frame: number) => frame / FPS;

export const rawCues = (events: Ev[]): Cue[] => {
  const rand = rng(1337);
  let whooshN = 0;
  const out: Cue[] = [];
  const push = (frame: number, file: string, db: number, pitch?: number) =>
    out.push({t: Math.max(0, sec(frame)), file, db, ...(pitch === undefined ? {} : {pitch})});
  for (const e of events) {
    switch (e.type) {
      case 'morph':
      case 'zoomThrough':
      case 'slideIn':
        // only the big moves get a whoosh; small word slides stay quiet
        if (e.type === 'slideIn' && !BIG_SLIDES.test(e.id)) break;
        push(e.at - WHOOSH_LEAD, whooshN++ % 2 ? 'whoosh_deep' : 'whoosh_short', -14);
        break;
      case 'popIn':
        push(e.at, 'pop_click', -18, Math.round((rand() * 4 - 2) * 10) / 10);
        break;
      case 'draw':
        push(e.at, 'ui_sweep', -22);
        break;
      case 'typeOn':
        for (let i = 0; i < e.dur; i += 2) push(e.at + i, 'type_tick', -24);
        break;
      case 'riser':
        push(e.at, 'riser_1s', -16);
        break;
      case 'reveal':
        push(e.at, 'impact_boom', -10);
        push(e.at, 'sub_drop', -10);
        break;
      case 'countUp':
        for (let i = 0; i < e.dur - 4; i += 4) push(e.at + i, 'counter_tick', -20);
        push(e.at + e.dur, 'cash_kaching', -12);
        break;
      case 'strike':
        push(e.at, 'swipe_cut', -16);
        break;
      case 'scan':
      case 'highlight':
        push(e.at, 'scan_beep', -20);
        break;
      case 'glitch':
        push(e.at, 'glitch_zap', -16);
        break;
      case 'tick':
        push(e.at, 'success_ding', -14);
        break;
      case 'logo':
        push(e.at, 'logo_sting', -12);
        break;
    }
  }
  return out.sort((x, y) => x.t - y.t);
};

/**
 * Keeps cues at least 4 frames apart and at most two playing together. A cue that would
 * have to wait more than a quarter second is dropped instead of landing late. The layered
 * impact + sub drop (same instant, same event) are exempt from both rules.
 */
export const sfxCues = (plan: Plan): Cue[] => {
  const gap = MIN_GAP_FRAMES / FPS;
  const kept: Cue[] = [];
  for (const c of rawCues(plan.events)) {
    const prev = kept[kept.length - 1];
    const layered = prev !== undefined && prev.t === c.t && c.file === 'sub_drop';
    let t = c.t;
    if (!layered) {
      if (prev && t - prev.t < gap) t = prev.t + gap;
      const live = () => kept.filter((k) => k.t + (LENGTH[k.file] ?? 0.2) > t);
      let guard = 0;
      while (live().length >= MAX_OVERLAP && guard++ < 8) {
        t = Math.min(...live().map((k) => k.t + (LENGTH[k.file] ?? 0.2)));
      }
      if (t - c.t > 0.25) continue;
    }
    kept.push({...c, t: Math.round(t * 1000) / 1000});
  }
  return kept;
};
