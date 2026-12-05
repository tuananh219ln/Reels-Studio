// Turns "word:<text>" anchors of an episode into frames, using the word timestamps of the narration.
import type {EpisodeInput, Resolved, Word, WordsFile} from '../src/types';

export const FPS = 30;
export const TAIL_SECONDS = 0.8;

const tokens = (s: string) =>
  s
    .normalize('NFC')
    .toLowerCase()
    .replace(/[^\p{L}\p{N}\s]/gu, ' ')
    .split(/\s+/)
    .filter(Boolean);

/** "word:khe" or "word:săn sale#2" (the second time it is said). Returns seconds, or null. */
export const findWord = (words: Word[], spec: string): number | null => {
  const m = /^word:(.+?)(?:#(\d+))?$/.exec(spec.trim());
  if (!m) throw new Error(`not a word anchor: ${spec}`);
  const want = tokens(m[1]!);
  const nth = Number(m[2] ?? 1);
  if (want.length === 0) throw new Error(`empty word anchor: ${spec}`);
  const have = words.map((w) => tokens(w.word).join(' '));
  let seen = 0;
  for (let i = 0; i + want.length <= have.length; i++) {
    if (want.every((t, k) => have[i + k] === t) && ++seen === nth) return words[i]!.start;
  }
  return null;
};

export type ResolveOptions = {estimate?: boolean; fps?: number};

export const resolveEpisode = (ep: EpisodeInput, voice: WordsFile, opt: ResolveOptions = {}): Resolved => {
  const fps = opt.fps ?? FPS;
  const missing: string[] = [];
  const frame = (v: string | number): number => {
    if (typeof v === 'number') return Math.round(v);
    let sec = findWord(voice.words, v);
    if (sec === null && opt.estimate) sec = ep.estimate?.[v] ?? null;
    if (sec === null) {
      missing.push(v);
      return 0;
    }
    return Math.round(sec * fps);
  };

  const end = voice.duration ?? Math.max(0, ...voice.words.map((w) => w.end));
  const durationInFrames = Math.ceil((end + TAIL_SECONDS) * fps);

  const anchors: Record<string, number> = {};
  for (const [k, v] of Object.entries(ep.anchors)) anchors[k] = frame(v);
  const blocks = ep.blocks.map((b) => ({id: b.id, from: frame(b.from)}));
  const product = {
    ...ep.product,
    callouts: ep.product.callouts.map((c) => ({...c, at: frame(c.at)})),
    cons: ep.product.cons.map((c) => ({...c, at: frame(c.at)})),
  };

  if (missing.length) {
    throw new Error(
      `words not found in the narration (run with --estimate to use the storyboard seconds):\n  ${missing.join('\n  ')}`,
    );
  }
  if (blocks[0]) blocks[0].from = 0;
  blocks.forEach((b, i) => {
    const prev = blocks[i - 1];
    if (prev && b.from <= prev.from) {
      throw new Error(`block "${b.id}" starts at frame ${b.from}, not after "${prev.id}" (${prev.from})`);
    }
    if (b.from >= durationInFrames) throw new Error(`block "${b.id}" starts after the end of the narration`);
  });

  return {...ep, product, anchors, blocks, fps, durationInFrames};
};
