// Cảnh Intro trước Hook ở tập 1 (docs/decisions/2026-12-08-sansale-intro.md). Mốc giờ viết theo độ dài tối thiểu của nhịp
// (frame "chuẩn"); giọng dài hơn thì cả nhịp giãn đều. Không nhắc tên sàn nào. Mốc, cỡ chữ, vị trí và độ nảy lấy từ nguồn
// của demo đã duyệt (intro10.html, GSAP): power2/3/4 của GSAP là Easing mũ 3/4/5.
import React from 'react';
import {AbsoluteFill, useCurrentFrame, interpolate, random, Easing} from 'remotion';
import {FONT, HEAD_FONTS} from './font';
import {Theme, rgba} from './themes';
import {INTRO_FRAMES} from './episodes';
import type {Episode, IntroBeat} from './episodes';
import {Star} from './Glyphs';

const clamp = {extrapolateLeft: 'clamp', extrapolateRight: 'clamp'} as const;
const BIG = `${HEAD_FONTS.bungee.family}, ${FONT}`; // chữ lớn của intro luôn là Bungee, mẫu nào cũng vậy
const SLOTS = ['MAIN', 'CPU', 'RAM', 'SSD', 'GPU', 'PSU', 'COOLER', 'CASE'];
const CHIPS = ['MAIN', 'CPU', 'RAM', 'GPU'];
const STRIKE = '#ff2b4a';

// Mốc (frame chuẩn, 30 = 1 giây). `SLAM` là lúc "SĂN SALE" bắt đầu lao vào, chạm sau 8 frame; con dấu chạm sau 7 frame.
const SLAM = 4.5;
const TILES = {intro3: {from: 18, step: 4.8}, intro: {from: 36, step: 3.6}};
const STAMP = {intro3: 60, intro: 62};
const HIT = {slam: 12, stamp: 7};

// Tiến độ 0→1 của một hiệu ứng bắt đầu ở frame chuẩn `at`, dài `seconds` giây.
const tween = (n: number, at: number, seconds: number, easing: (x: number) => number = Easing.out(Easing.quad)) =>
  interpolate(n, [at, at + seconds * 30], [0, 1], {...clamp, easing});
const OUT3 = Easing.out(Easing.poly(4));
const IN4 = Easing.in(Easing.poly(5));
const back = (k: number) => Easing.out(Easing.back(k));

const real = (beat: IntroBeat, n: number) => beat.from + Math.round((n * beat.frames) / INTRO_FRAMES[beat.key]);

export type IntroSound = {file: string; at: number; vol: number};
export const introSounds = (beats: IntroBeat[]): IntroSound[] => {
  const out: IntroSound[] = [];
  for (const beat of beats) {
    out.push({file: 'whoosh.wav', at: beat.from, vol: 0.7});
    if (beat.key === 'intro1' || beat.key === 'intro') out.push({file: 'boom.wav', at: real(beat, HIT.slam), vol: 1});
    if (beat.key === 'intro3' || beat.key === 'intro') {
      const t = TILES[beat.key];
      SLOTS.forEach((_, i) => out.push({file: 'ting.wav', at: real(beat, t.from + i * t.step), vol: 0.3}));
      out.push({file: 'boom.wav', at: real(beat, STAMP[beat.key] + HIT.stamp), vol: 1});
    }
  }
  return out;
};

// Tia sáng bay ra từ tâm: cùng bộ số ngẫu nhiên với demo.
const RAYS = (() => {
  let seed = 7;
  const rnd = () => (seed = (seed * 16807) % 2147483647) / 2147483647;
  return new Array(46).fill(0).map(() => ({second: rnd() >= 0.5, width: 80 + rnd() * 160, angle: rnd() * 360, speed: 500 + rnd() * 900, offset: rnd()}));
})();

const Backdrop: React.FC<{t: Theme}> = ({t}) => {
  const s = useCurrentFrame() / 30;
  const S = 3000;
  const mask = 'radial-gradient(circle, transparent 0 160px, #000 340px, #000 700px, transparent 1150px)';
  return (
    <AbsoluteFill style={{background: t.bg, overflow: 'hidden'}}>
      <div style={{position: 'absolute', left: 540 - S / 2, top: 820 - S / 2, width: S, height: S, borderRadius: '50%', transform: `rotate(${s * 6}deg) scale(${1 + 0.04 * Math.sin(s * 2)})`, maskImage: mask, WebkitMaskImage: mask,
        background: `repeating-conic-gradient(from 0deg, ${rgba(t.primary, 0.16)} 0deg 5deg, transparent 5deg 12deg, ${rgba(t.secondary, 0.08)} 12deg 15deg, transparent 15deg 22deg)`}} />
      <AbsoluteFill style={{backgroundImage: 'linear-gradient(rgba(255,255,255,0.045) 2px, transparent 2px), linear-gradient(90deg, rgba(255,255,255,0.045) 2px, transparent 2px)', backgroundSize: '72px 72px'}} />
      <div style={{position: 'absolute', left: -324, width: 1728, bottom: -420, height: 1200, background: `radial-gradient(ellipse at 50% 100%, ${rgba(t.primary, 0.55)}, ${rgba(t.primary, 0.22)} 45%, transparent 72%)`}} />
      {RAYS.map((r, i) => {
        const p = ((s * r.speed) / 700 + r.offset) % 1;
        const c = r.second ? t.secondary : t.primary;
        return <div key={i} style={{position: 'absolute', left: 540, top: 820, width: r.width, height: 4, borderRadius: 4, transformOrigin: '0 50%', transform: `rotate(${r.angle}deg) translateX(${60 + p * 900}px)`, background: `linear-gradient(90deg, ${rgba(c, 0)}, ${rgba(c, 0.9)})`, opacity: Math.min(1, s / 0.4) * Math.min(1, p * 3) * (1 - p)}} />;
      })}
    </AbsoluteFill>
  );
};

const row = (top: number): React.CSSProperties => ({position: 'absolute', top, left: 0, width: 1080, textAlign: 'center', fontFamily: BIG, color: '#fff', lineHeight: 1.05, whiteSpace: 'nowrap'});

// Hồng → tím nhạt → xanh ngọc: điểm giữa pha trong oklab nên đổi theo mẫu mà vẫn sáng.
const Grad: React.FC<{t: Theme; children: React.ReactNode}> = ({t, children}) => (
  <span style={{display: 'inline-block', filter: `drop-shadow(0 0 18px ${rgba(t.primary, 0.55)})`}}>
    <span style={{display: 'inline-block', backgroundImage: `linear-gradient(90deg, ${t.primary}, color-mix(in oklab, ${t.primary}, ${t.secondary}) 50%, ${t.secondary})`, WebkitBackgroundClip: 'text', backgroundClip: 'text', WebkitTextFillColor: 'transparent', color: 'transparent'}}>{children}</span>
  </span>
);

// Chữ đi lên (hoặc từ bên) vào chỗ.
const rise = (n: number, at: number, by = 80, seconds = 0.3): React.CSSProperties => {
  const p = tween(n, at, seconds, OUT3);
  return {opacity: p, transform: `translateY(${(1 - p) * by}px)`};
};

// "SĂN SALE": lao từ 2,4 lần về 1 lần, chạm rồi hai lớp màu lệch hai bên mới nhập lại.
const Slam: React.FC<{t: Theme; n: number; top: number}> = ({t, n, top}) => {
  const p = tween(n, SLAM, 0.26, IN4);
  const split = 26 * (1 - tween(n, HIT.slam, 0.35));
  const layer: React.CSSProperties = {position: 'absolute', left: 0, right: 0, mixBlendMode: 'screen'};
  return (
    <div style={{...row(top), fontSize: 150, height: 160, opacity: p, transform: `scale(${2.4 - 1.4 * p})`}}>
      <span style={{...layer, color: t.primary, transform: `translateX(${-split}px)`}}>SĂN SALE</span>
      <span style={{...layer, color: t.secondary, transform: `translateX(${split}px)`}}>SĂN SALE</span>
      <span style={layer}>SĂN SALE</span>
    </div>
  );
};

// Khung rung 4 nhịp lúc chữ chạm.
const jolt = (n: number) => {
  const steps = [[-12, 8], [10, -8], [-5, 3]];
  const [x, y] = steps[Math.floor((n - HIT.slam) / 1.2)] ?? [0, 0];
  return `translate(${x}px, ${y}px)`;
};

const Board: React.FC<{t: Theme; n: number; top: number; from: number; step: number}> = ({t, n, top, from, step}) => (
  <div style={{position: 'absolute', top, left: 80, width: 920, display: 'grid', gridTemplateColumns: 'repeat(4, 1fr)', gap: 20, ...rise(n, from - 9, 60)}}>
    {SLOTS.map((slot, i) => {
      const on = n >= from + i * step;
      return (
        <div key={slot} style={{height: 112, boxSizing: 'border-box', borderRadius: 16, display: 'flex', alignItems: 'center', justifyContent: 'center', fontFamily: FONT, fontWeight: 800, fontSize: 30, color: on ? '#fff' : 'rgba(255,255,255,0.55)', background: on ? rgba(t.secondary, 0.12) : 'rgba(255,255,255,0.04)', border: `3px solid ${on ? t.secondary : 'rgba(255,255,255,0.16)'}`, boxShadow: on ? `0 0 26px ${rgba(t.secondary, 0.55)}` : 'none'}}>{slot}</div>
      );
    })}
  </div>
);

const Stamp: React.FC<{t: Theme; n: number; at: number; top: number}> = ({t, n, at, top}) => {
  const p = tween(n, at, 0.22, IN4);
  return (
    <div style={{position: 'absolute', top, left: 0, width: 1080, display: 'flex', justifyContent: 'center', opacity: p}}>
      <div style={{transform: `rotate(-5deg) scale(${2.2 - 1.2 * p})`, display: 'flex', alignItems: 'center', gap: 18, border: `6px solid ${t.highlight}`, borderRadius: 18, padding: '16px 40px', fontFamily: BIG, fontSize: 60, color: t.highlight, whiteSpace: 'nowrap', boxShadow: `0 0 30px ${rgba(t.highlight, 0.6)}, inset 0 0 20px ${rgba(t.highlight, 0.35)}`}}>
        <Star size={48} color={t.highlight} />
        <span style={{textShadow: `4px 0 ${t.primary}, -4px 0 ${t.secondary}`}}>8 MÓN · 8 TẬP</span>
        <Star size={48} color={t.highlight} />
      </div>
    </div>
  );
};

// Cuối nhịp 1 và 2: cả cụm trượt lên và mờ trong 0,25 giây.
const leave = (n: number, length: number): React.CSSProperties => {
  const p = tween(n, length - 7.5, 0.25, Easing.in(Easing.cubic));
  return {opacity: 1 - p, transform: `translateY(${-80 * p}px)`};
};

const Beat1: React.FC<{t: Theme; n: number}> = ({t, n}) => {
  const hot = tween(n, 48, 0.35, back(3));
  return (
    <AbsoluteFill style={leave(n, INTRO_FRAMES.intro1)}>
      <Slam t={t} n={n} top={600} />
      <div style={{...row(780), fontSize: 110, ...rise(n, 24, 60)}}>BUILD PC</div>
      <div style={{position: 'absolute', top: 944, left: 0, width: 1080, display: 'flex', justifyContent: 'center', opacity: Math.min(1, tween(n, 48, 0.2))}}>
        <div style={{transform: `scale(${hot}) rotate(${-12 + 8 * hot}deg)`, background: t.highlight, color: '#111', borderRadius: 14, padding: '10px 34px', fontFamily: BIG, fontSize: 56, boxShadow: `0 0 30px ${rgba(t.highlight, 0.6)}`}}>ĐANG HOT</div>
      </div>
    </AbsoluteFill>
  );
};

// `strike`, `hunt`: frame chuẩn giọng đọc tới "mua nguyên bộ" và "săn sale từng món".
const Beat2: React.FC<{t: Theme; n: number; strike: number; hunt: number}> = ({t, n, strike, hunt}) => {
  const first = tween(n, 0, 0.25, OUT3);
  const line = tween(n, strike, 0.2, Easing.out(Easing.cubic));
  const build = tween(n, hunt + 18, 0.3, OUT3);
  return (
    <AbsoluteFill style={leave(n, INTRO_FRAMES.intro2)}>
      <div style={{...row(560), fontSize: 120, opacity: first * (1 - 0.65 * tween(n, strike + 3, 0.2)), transform: `scale(${1.6 - 0.6 * first})`}}>MUA CẢ BỘ?</div>
      <div style={{position: 'absolute', left: 250, top: 620, width: 580, height: 12, borderRadius: 6, background: STRIKE, boxShadow: `0 0 20px ${STRIKE}`, transformOrigin: '0 50%', transform: `scaleX(${line})`}} />
      <div style={{...row(760), fontSize: 118, ...rise(n, hunt)}}><Grad t={t}>SĂN TỪNG MÓN</Grad></div>
      <div style={{...row(920), fontSize: 84, opacity: build, transform: `translateX(${-120 * (1 - build)}px)`}}>
        <svg width={90} height={62} viewBox="0 0 86 60" style={{marginRight: 24}} aria-hidden="true">
          <path d="M4 30 H76 M54 8 L78 30 L54 52" fill="none" stroke="#fff" strokeWidth={11} strokeLinecap="round" strokeLinejoin="round" />
        </svg>
        TỰ RÁP
      </div>
      {CHIPS.map((chip, i) => {
        const at = hunt + 9 + i * 3.6;
        const p = tween(n, at, 0.35, back(2));
        const from = [-15, 10, -8, 14][i], to = [-5, 4, -3, 6][i];
        return <div key={chip} style={{position: 'absolute', left: [90, 330, 540, 760][i], top: 1150, opacity: Math.min(1, tween(n, at, 0.2)), transform: `translateY(${200 * (1 - p)}px) rotate(${from + (to - from) * p}deg)`, border: `3px solid ${t.secondary}`, borderRadius: 14, padding: '16px 28px', fontFamily: FONT, fontWeight: 800, fontSize: 34, color: '#fff', background: rgba(t.secondary, 0.12), boxShadow: `0 0 20px ${rgba(t.secondary, 0.45)}`}}>{chip}</div>;
      })}
    </AbsoluteFill>
  );
};

const Beat3: React.FC<{t: Theme; n: number}> = ({t, n}) => {
  const {from, step} = TILES.intro3;
  const lit = SLOTS.filter((_, i) => n >= from + i * step).length;
  const bar = interpolate(n, [from, from + 39], [0, 1], clamp);
  const title = tween(n, 0, 0.35, back(2.5));
  return (
    <AbsoluteFill>
      <div style={{...row(470), fontSize: 96, opacity: Math.min(1, tween(n, 0, 0.2)), transform: `scale(${0.4 + 0.6 * title})`}}>
        <div><Grad t={t}>TIẾT KIỆM ĐƯỢC</Grad></div>
        <div><Grad t={t}>BAO NHIÊU?</Grad></div>
      </div>
      <Board t={t} n={n} top={880} from={from} step={step} />
      <div style={{position: 'absolute', top: 1155, left: 80, width: 920, display: 'flex', justifyContent: 'space-between', fontFamily: BIG, fontSize: 34, color: '#fff', ...rise(n, from - 7.5, 60)}}>
        <span>NHIỆM VỤ: BUILD PC</span><span style={{color: t.highlight}}>{lit}/8</span>
      </div>
      <div style={{position: 'absolute', top: 1215, left: 80, width: 920, height: 26, borderRadius: 13, background: 'rgba(255,255,255,0.08)', overflow: 'hidden', ...rise(n, from - 6, 60)}}>
        <div style={{height: '100%', width: `${bar * 100}%`, background: `linear-gradient(90deg, ${t.primary}, ${t.secondary})`}} />
      </div>
      <Stamp t={t} n={n} at={STAMP.intro3} top={1300} />
    </AbsoluteFill>
  );
};

const ShortBeat: React.FC<{t: Theme; n: number}> = ({t, n}) => (
  <AbsoluteFill>
    <Slam t={t} n={n} top={430} />
    <div style={{...row(610), fontSize: 110, ...rise(n, 18, 60)}}>BUILD PC</div>
    <div style={{...row(750), fontSize: 150, ...rise(n, 27)}}><Grad t={t}>GIÁ RẺ</Grad></div>
    <Board t={t} n={n} top={990} from={TILES.intro.from} step={TILES.intro.step} />
    <Stamp t={t} n={n} at={STAMP.intro} top={1310} />
  </AbsoluteFill>
);

// Chuyển cảnh sọc sang Hook (mẫu có transition 'stripes'): 14 sọc màu chủ đạo/tím đen phủ xuống trong 0,41 giây cuối intro,
// rồi rút tiếp xuống để lộ Hook. `at` là frame đầu của Hook.
export const IntroStripes: React.FC<{t: Theme; at: number}> = ({t, at}) => {
  const f = useCurrentFrame();
  if (f < at - 13 || f > at + 10) return null;
  return (
    <AbsoluteFill style={{overflow: 'hidden', pointerEvents: 'none'}}>
      <div style={{position: 'absolute', inset: -400, display: 'flex', transform: 'rotate(-30deg)'}}>
        {new Array(14).fill(0).map((_, i) => {
          const cover = tween(f, at - 13 + i * 0.36, 0.25, Easing.in(Easing.cubic));
          const clear = tween(f, at + i * 0.2, 0.22, Easing.out(Easing.cubic));
          return <div key={i} style={{flex: 1, background: i % 2 ? `color-mix(in srgb, ${t.primary} 7%, ${t.bg})` : t.primary, transformOrigin: f < at ? '50% 0' : '50% 100%', transform: `scaleY(${f < at ? cover : 1 - clear})`}} />;
        })}
      </div>
    </AbsoluteFill>
  );
};

export const Intro: React.FC<{ep: Episode; t: Theme; beats: IntroBeat[]}> = ({ep, t, beats}) => {
  const f = useCurrentFrame();
  const beat = beats.find((b) => f >= b.from && f < b.from + b.frames) ?? beats[beats.length - 1];
  const k = INTRO_FRAMES[beat.key] / beat.frames;
  const n = (f - beat.from) * k;
  // Frame chuẩn lúc giọng đọc tới một từ của phụ đề; không có giọng thì mốc cố định.
  const said = (word: string, fallback: number) => {
    const clip = ep.voiceClips?.find((c) => c.key === beat.key);
    const i = (ep.intro?.captions[beat.key] ?? '').toLowerCase().split(/\s+/).indexOf(word);
    return clip && i >= 0 && clip.times[i] ? (clip.from + clip.times[i][0] * 30 - beat.from) * k : fallback;
  };
  const first = (f * INTRO_FRAMES[beats[0].key]) / beats[0].frames;
  const header = tween(first, 1.5, 0.35);
  return (
    <AbsoluteFill style={{transform: beat.key === 'intro1' || beat.key === 'intro' ? jolt(n) : 'none'}}>
      <Backdrop t={t} />
      <div style={{position: 'absolute', top: 250, width: '100%', textAlign: 'center', fontFamily: FONT, fontWeight: 800, fontSize: 40, color: t.primary, whiteSpace: 'nowrap', letterSpacing: 40 - 30 * header, opacity: header}}>{ep.intro?.header}</div>
      {beat.key === 'intro1' && <Beat1 t={t} n={n} />}
      {beat.key === 'intro2' && <Beat2 t={t} n={n} strike={said('mua', 30)} hunt={said('săn', 48)} />}
      {beat.key === 'intro3' && <Beat3 t={t} n={n} />}
      {beat.key === 'intro' && <ShortBeat t={t} n={n} />}
    </AbsoluteFill>
  );
};
