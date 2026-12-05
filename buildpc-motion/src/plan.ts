// The one place that says WHEN things happen. Components animate from it and the sound cues are made from it,
// so a picture and its sound can never drift apart. Pure: no React, no clock.
import type {BlockId, Ev, EventType, Resolved} from './types';

export const FPS = 30;
export const OVERLAP = 8; // a block stays this long under the next one so it can leave with exitBlur
export const OUTRO_FRAMES = 24; // 0.8 s logo tail

export type Plan = {
  events: Ev[];
  byId: Record<string, Ev>;
  starts: Record<BlockId, number>;
  ends: Record<BlockId, number>;
};

export const buildPlan = (ep: Resolved): Plan => {
  const total = ep.durationInFrames;
  const starts = {} as Record<BlockId, number>;
  const ends = {} as Record<BlockId, number>;
  ep.blocks.forEach((b, i) => {
    starts[b.id] = b.from;
    const next = ep.blocks[i + 1];
    ends[b.id] = next ? next.from + OVERLAP : total;
  });

  const events: Ev[] = [];
  const add = (block: BlockId, id: string, type: EventType, at: number, dur: number) => {
    events.push({id, type, at: Math.max(0, Math.round(at)), dur, block});
  };
  const a = (name: string, fallback: number) => ep.anchors[name] ?? fallback;

  let s = starts.hook;
  add('hook', 'hook.draw', 'draw', s, 22);
  add('hook', 'hook.title', 'slideIn', s + 8, 10);
  add('hook', 'hook.parts', 'popIn', s + 22, 9);
  add('hook', 'hook.type', 'typeOn', s + 30, 18);

  s = starts.problem;
  add('problem', 'prob.morph', 'morph', s, 15);
  add('problem', 'prob.cart', 'popIn', s + 6, 9);
  add('problem', 'prob.q', 'popIn', s + 18, 9);
  add('problem', 'prob.strike', 'strike', a('probStrike', s + 45), 8);
  add('problem', 'prob.board', 'morph', a('probBoard', s + 70), 15);
  add('problem', 'prob.cells', 'popIn', a('probBoard', s + 70) + 15, 9); // 8 cells, 3 frames apart
  ['pw1', 'pw2', 'pw3'].forEach((k, i) => add('problem', `prob.${k}`, 'popIn', a(k, s + 100 + i * 20), 9));

  s = starts.series;
  add('series', 'ser.zoom', 'zoomThrough', s - 6, 14);
  add('series', 'ser.glitch', 'glitch', s + 8, 5);
  add('series', 'ser.logo', 'popIn', s + 8, 9);
  add('series', 'ser.bar', 'popIn', s + 18, 9);
  add('series', 'ser.budget', 'countUp', s + 28, 24);

  s = starts.tease;
  add('tease', 'tea.morph', 'morph', s, 15);
  add('tease', 'tea.riser', 'riser', starts.reveal - 30, 30);

  s = starts.reveal;
  add('reveal', 'rev.zoom', 'zoomThrough', s - 8, 14);
  add('reveal', 'rev.hero', 'reveal', s, 12);
  add('reveal', 'rev.model', 'slideIn', s + 6, 10);

  s = starts.refprice;
  add('refprice', 'ref.shrink', 'morph', s, 14);
  add('refprice', 'ref.cards', 'popIn', s + 10, 9); // 3 cards, 3 frames apart
  add('refprice', 'ref.merge', 'morph', a('refMerge', s + 70), 14);

  s = starts.deal;
  add('deal', 'deal.strike', 'strike', s, 8);
  add('deal', 'deal.count', 'countUp', s + 10, 24);
  add('deal', 'deal.save', 'popIn', s + 40, 9);
  ['chip1', 'chip2', 'chip3'].forEach((k, i) => add('deal', `deal.${k}`, 'popIn', a(k, s + 60 + i * 20), 9));

  s = starts.specs;
  add('specs', 'spec.scan', 'scan', s, 18);
  ep.product.callouts.forEach((c, i) => add('specs', `spec.c${i}`, 'highlight', c.at, 18));

  s = starts.cons;
  add('cons', 'con.io', 'slideIn', s, 10);
  const conAt = ep.product.cons[0]?.at ?? s + 20;
  add('cons', 'con.wifi', 'popIn', conAt, 9);
  add('cons', 'con.glitch', 'glitch', conAt + 12, 5);
  add('cons', 'con.strike', 'strike', conAt + 12, 8);
  add('cons', 'con.clock', 'popIn', a('conClock', s + 80), 9);

  s = starts.outro;
  add('outro', 'out.morph', 'morph', s, 16);
  add('outro', 'out.tick', 'tick', s + 16, 6);
  add('outro', 'out.bar', 'popIn', s + 20, 9);
  add('outro', 'out.link', 'popIn', a('link', s + 50), 9);
  add('outro', 'out.next', 'popIn', a('next', s + 100), 9);
  add('outro', 'out.logo', 'logo', total - OUTRO_FRAMES, OUTRO_FRAMES);

  events.sort((x, y) => x.at - y.at);
  const byId: Record<string, Ev> = {};
  for (const e of events) byId[e.id] = e;
  return {events, byId, starts, ends};
};

/** The event's frame relative to its block, so a block can read its own timeline with useCurrentFrame(). */
export const local = (plan: Plan, id: string) => {
  const e = plan.byId[id];
  if (!e) throw new Error(`no event ${id}`);
  return {at: e.at - plan.starts[e.block], dur: e.dur};
};
