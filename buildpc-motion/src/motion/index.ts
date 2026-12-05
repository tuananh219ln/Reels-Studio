// The motion library (spec section 4). Every function is frame -> style: no state, no clock, no Math.random.
import type {CSSProperties} from 'react';
import {Easing, interpolate, random, spring} from 'remotion';

export const FPS = 30;
const clamp = {extrapolateLeft: 'clamp', extrapolateRight: 'clamp'} as const;

/** 0..1 over `dur` frames starting at `start`. */
export const prog = (f: number, start: number, dur: number, easing?: (t: number) => number) =>
  interpolate(f, [start, start + dur], [0, 1], {...clamp, ...(easing ? {easing} : {})});

export const easeOutExpo = Easing.out(Easing.exp);
export const easeInOutCubic = Easing.inOut(Easing.cubic);
export const easeSlide = Easing.bezier(0.16, 1, 0.3, 1);
export const lerp = (a: number, b: number, t: number) => a + (b - a) * t;

/** scale 0.6 -> 1.08 -> 1.0 (spring), opacity 0 -> 1 in 4 frames. */
export const popIn = (f: number, start: number): CSSProperties => {
  const s = spring({frame: f - start, fps: FPS, config: {damping: 12, stiffness: 180}, durationInFrames: 9});
  return {opacity: prog(f, start, 4), transform: `scale(${lerp(0.6, 1, s)})`};
};

/** x +-120 -> 0 over 10 frames with a motion blur that fades out. */
export const slideIn = (f: number, start: number, dir: 1 | -1 = 1): CSSProperties => {
  const t = prog(f, start, 10, easeSlide);
  return {
    opacity: prog(f, start, 4),
    transform: `translateX(${dir * 120 * (1 - t)}px)`,
    filter: t < 1 ? `blur(${(1 - t) * 6}px)` : undefined,
  };
};

/** One character per frame, at most 18 frames in all. */
export const typeOn = (text: string, f: number, start: number) => {
  const perFrame = Math.max(1, Math.ceil(text.length / 18));
  const n = Math.max(0, Math.min(text.length, Math.floor((f - start) * perFrame)));
  return {text: text.slice(0, n), cursor: f >= start && Math.floor((f - start) / 8) % 2 === 0, done: n >= text.length};
};

/** stroke-dashoffset for a path with pathLength 100. */
export const drawStroke = (f: number, start: number, dur = 20) => 100 * (1 - prog(f, start, dur, Easing.out(Easing.cubic)));

/** The leaving element: opacity -> 0, blur 0 -> 8, y -30 over 8 frames. */
export const exitBlur = (f: number, start: number): CSSProperties => {
  const t = prog(f, start, 8);
  return {opacity: 1 - t, filter: t > 0 ? `blur(${8 * t}px)` : undefined, transform: `translateY(${-30 * t}px)`};
};

/** Reference price -> deal price, easeOutExpo, steps of 1,000 d. */
export const countUp = (f: number, start: number, from: number, to: number, dur = 22) =>
  Math.round(lerp(from, to, prog(f, start, dur, easeOutExpo)) / 1000) * 1000;

/** The red diagonal (0..1 of its length) and what happens to the old price after it. */
export const strike = (f: number, start: number) => ({
  line: prog(f, start, 8),
  old: {
    opacity: 1 - 0.6 * prog(f, start + 8, 6),
    transform: `translateY(${-20 * prog(f, start + 8, 6)}px)`,
  } as CSSProperties,
});

/** An element rect moving to another (position, size) with easeInOutCubic: the morph. */
export type Rect = {x: number; y: number; w: number; h: number};
export const morphRect = (f: number, start: number, from: Rect, to: Rect, dur = 15): Rect => {
  const t = prog(f, start, dur, easeInOutCubic);
  return {x: lerp(from.x, to.x, t), y: lerp(from.y, to.y, t), w: lerp(from.w, to.w, t), h: lerp(from.h, to.h, t)};
};

/** Zoom into one point up to 6x with blur 0 -> 12 -> 0, then the next block takes over. */
export const zoomThrough = (f: number, start: number, dur = 14) => {
  const t = prog(f, start, dur, Easing.in(Easing.cubic));
  return {scale: lerp(1, 6, t), blur: 12 * Math.sin(Math.PI * Math.min(1, t)), opacity: 1 - prog(f, start + dur * 0.55, dur * 0.45)};
};

/** The red zone laid over a part: 10 frames in, held, 8 frames out. */
export const highlight = (f: number, start: number, hold: number) =>
  prog(f, start, 10) * (1 - prog(f, start + 10 + hold, 8));

/** Hold layer L1: grows 1.00 -> 1.03 linearly while the element is held. */
export const holdScale = (f: number, start: number, end: number) => 1 + 0.03 * prog(f, start, Math.max(1, end - start));
export const floatY = (f: number, amp = 6) => Math.sin((f / FPS / 3) * 2 * Math.PI) * amp;
export const borderPulse = (f: number) => 0.55 + 0.45 * Math.sin((f / FPS / 1.5) * 2 * Math.PI);

/** Accents (layer L3). `at` is the first frame of the effect. */
export const shake = (f: number, at: number, px = 6, frames = 8) => {
  const k = f - at;
  if (k < 0 || k >= frames) return {x: 0, y: 0};
  const decay = 1 - k / frames;
  return {x: (random(`sx${k}`) * 2 - 1) * px * decay, y: (random(`sy${k}`) * 2 - 1) * px * decay};
};
export const flash = (f: number, at: number, frames = 2) => (f >= at && f < at + frames ? 0.25 : 0);
export const glitch = (f: number, at: number, strength = 1, frames = 5) => {
  const k = f - at;
  if (k < 0 || k >= frames) return {on: false, dx: 0, skew: 0};
  return {on: true, dx: (random(`g${k}`) * 2 - 1) * 14 * strength, skew: (random(`k${k}`) * 2 - 1) * 4 * strength};
};
