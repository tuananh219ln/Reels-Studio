// Cảnh Intro trước Hook ở tập 1 (docs/decisions/2026-12-08-sansale-intro.md). Mốc giờ viết theo độ dài tối thiểu của nhịp
// (frame "chuẩn"); giọng dài hơn thì cả nhịp giãn đều. Không nhắc tên sàn nào.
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
const STRIKE = '#ff2a3d';

// Mốc (frame chuẩn) của các cú đập và ô sáng, để âm thanh đi đúng hình.
const SLAM = 5;
const TILES = {intro3: {from: 12, step: 4.8}, intro: {from: 36, step: 3.6}};
const STAMP = {intro3: 69, intro: 66};

const real = (beat: IntroBeat, n: number) => beat.from + Math.round((n * beat.frames) / INTRO_FRAMES[beat.key]);

export type IntroSound = {file: string; at: number; vol: number};
export const introSounds = (beats: IntroBeat[]): IntroSound[] => {
  const out: IntroSound[] = [];
  for (const beat of beats) {
    out.push({file: 'whoosh.wav', at: beat.from, vol: 0.7});
    if (beat.key === 'intro1' || beat.key === 'intro') out.push({file: 'boom.wav', at: real(beat, SLAM), vol: 1});
    if (beat.key === 'intro3' || beat.key === 'intro') {
      const t = TILES[beat.key];
      SLOTS.forEach((_, i) => out.push({file: 'ting.wav', at: real(beat, t.from + i * t.step), vol: 0.3}));
      out.push({file: 'boom.wav', at: real(beat, STAMP[beat.key]), vol: 1});
    }
  }
  return out;
};

const Backdrop: React.FC<{t: Theme}> = ({t}) => {
  const f = useCurrentFrame();
  const S = 2600;
  const mask = 'radial-gradient(circle, transparent 4%, black 18%, black 34%, transparent 66%)';
  return (
    <AbsoluteFill style={{background: t.bg, overflow: 'hidden'}}>
      <AbsoluteFill style={{backgroundImage: 'linear-gradient(rgba(255,255,255,0.045) 1px, transparent 1px), linear-gradient(90deg, rgba(255,255,255,0.045) 1px, transparent 1px)', backgroundSize: '72px 72px'}} />
      <div style={{position: 'absolute', left: 540 - S / 2, top: 800 - S / 2, width: S, height: S, maskImage: mask, WebkitMaskImage: mask}}>
        <div style={{position: 'absolute', inset: 0, background: `repeating-conic-gradient(from ${f * 0.2}deg, ${rgba(t.primary, 0.16)} 0deg 6deg, transparent 6deg 18deg)`}} />
        <div style={{position: 'absolute', inset: 0, background: `repeating-conic-gradient(from ${f * 0.2 + 9}deg, ${rgba(t.secondary, 0.08)} 0deg 4deg, transparent 4deg 18deg)`}} />
      </div>
      {new Array(36).fill(0).map((_, i) => {
        const angle = random(`ia${i}`) * 360;
        const far = 160 + ((random(`id${i}`) * 1000 + f * (7 + random(`is${i}`) * 9)) % 1000);
        const c = i % 2 ? t.secondary : t.primary;
        return <div key={i} style={{position: 'absolute', left: 540, top: 800, width: 40 + random(`il${i}`) * 90, height: 3, borderRadius: 2, transformOrigin: '0 50%', transform: `rotate(${angle}deg) translateX(${far}px)`, background: `linear-gradient(90deg, transparent, ${c})`, opacity: interpolate(far, [160, 360, 1160], [0, 0.6, 0], clamp)}} />;
      })}
      <AbsoluteFill style={{background: `radial-gradient(ellipse 90% 40% at 50% 100%, ${rgba(t.primary, 0.42)} 0%, ${rgba(t.primary, 0.12)} 50%, transparent 78%)`}} />
    </AbsoluteFill>
  );
};

const row = (top: number): React.CSSProperties => ({position: 'absolute', top, left: 0, width: 1080, textAlign: 'center', fontFamily: BIG, color: '#fff', lineHeight: 1.12, whiteSpace: 'nowrap'});

const Grad: React.FC<{t: Theme; children: React.ReactNode}> = ({t, children}) => (
  <span style={{display: 'inline-block', filter: `drop-shadow(0 0 26px ${rgba(t.primary, 0.75)})`}}>
    <span style={{display: 'inline-block', backgroundImage: `linear-gradient(90deg, ${t.primary} 8%, ${t.secondary} 92%)`, WebkitBackgroundClip: 'text', backgroundClip: 'text', WebkitTextFillColor: 'transparent', color: 'transparent'}}>{children}</span>
  </span>
);

// Đập vào: phóng từ to về 1 lần, tách màu hai bên rồi nhập lại, kèm 4 nhịp rung.
const slam = (t: Theme, n: number, at: number, from = 2.4): React.CSSProperties => {
  const d = n - at;
  const split = interpolate(d, [0, 14], [26, 0], clamp);
  const jolt = d >= 8 && d < 16 ? (Math.floor((d - 8) / 2) % 2 ? -1 : 1) * (16 - d) * 1.6 : 0;
  return {
    opacity: d < 0 ? 0 : 1,
    transform: `translateX(${jolt}px) scale(${interpolate(d, [0, 8], [from, 1], {...clamp, easing: Easing.out(Easing.cubic)})})`,
    textShadow: split > 0.5 ? `${split}px 0 ${rgba(t.primary, 0.85)}, ${-split}px 0 ${rgba(t.secondary, 0.85)}` : 'none',
  };
};

const rise = (n: number, at: number, by = 70): React.CSSProperties => {
  const p = interpolate(n - at, [0, 9], [0, 1], {...clamp, easing: Easing.out(Easing.cubic)});
  return {opacity: p, transform: `translateY(${(1 - p) * by}px)`};
};

const Board: React.FC<{t: Theme; n: number; top: number; from: number; step: number}> = ({t, n, top, from, step}) => (
  <div style={{position: 'absolute', top, left: 80, width: 920, display: 'grid', gridTemplateColumns: 'repeat(4, 1fr)', gap: 18, ...rise(n, from - 8, 40)}}>
    {SLOTS.map((slot, i) => {
      const on = n >= from + i * step;
      return (
        <div key={slot} style={{height: 118, borderRadius: 18, display: 'flex', alignItems: 'center', justifyContent: 'center', fontFamily: FONT, fontWeight: 800, fontSize: 30, color: on ? '#fff' : 'rgba(255,255,255,0.45)', background: on ? rgba(t.secondary, 0.12) : 'rgba(255,255,255,0.04)', border: `3px solid ${on ? t.secondary : 'rgba(255,255,255,0.14)'}`, boxShadow: on ? `0 0 26px ${rgba(t.secondary, 0.55)}` : 'none'}}>{slot}</div>
      );
    })}
  </div>
);

const Stamp: React.FC<{t: Theme; n: number; at: number; top: number}> = ({t, n, at, top}) => {
  const shape = slam(t, n, at, 3);
  return (
    <div style={{position: 'absolute', top, left: 0, width: 1080, display: 'flex', justifyContent: 'center', opacity: shape.opacity, transform: shape.transform}}>
      <div style={{transform: 'rotate(-5deg)', display: 'flex', alignItems: 'center', gap: 20, border: `6px solid ${t.highlight}`, borderRadius: 14, padding: '14px 34px', fontFamily: BIG, fontSize: 60, color: t.highlight, whiteSpace: 'nowrap', boxShadow: `0 0 30px ${rgba(t.highlight, 0.6)}, inset 0 0 20px ${rgba(t.highlight, 0.3)}`}}>
        <Star size={46} color={t.highlight} />
        <span style={{textShadow: `3px 0 ${rgba(t.primary, 0.8)}, -3px 0 ${rgba(t.secondary, 0.8)}`}}>8 MÓN · 8 TẬP</span>
        <Star size={46} color={t.highlight} />
      </div>
    </div>
  );
};

const Beat1: React.FC<{t: Theme; n: number}> = ({t, n}) => {
  const out = interpolate(n, [INTRO_FRAMES.intro1 - 8, INTRO_FRAMES.intro1], [0, 1], clamp);
  return (
    <AbsoluteFill style={{opacity: 1 - out, transform: `translateY(${-140 * out}px)`}}>
      <div style={{...row(590), fontSize: 150, ...slam(t, n, SLAM)}}>SĂN SALE</div>
      <div style={{...row(776), fontSize: 110, ...rise(n, 24)}}>BUILD PC</div>
      <div style={{position: 'absolute', top: 940, left: 0, width: 1080, display: 'flex', justifyContent: 'center', ...rise(n, 48, 30)}}>
        <div style={{transform: `rotate(-4deg) scale(${interpolate(n, [48, 53, 58], [0.4, 1.15, 1], clamp)})`, background: t.highlight, color: t.bg, borderRadius: 14, padding: '10px 34px', fontFamily: BIG, fontSize: 66, boxShadow: `0 0 40px ${rgba(t.highlight, 0.65)}`}}>ĐANG HOT</div>
      </div>
    </AbsoluteFill>
  );
};

// `strike`, `hunt`: frame chuẩn giọng đọc tới "mua nguyên bộ" và "săn sale từng món".
const Beat2: React.FC<{t: Theme; n: number; strike: number; hunt: number}> = ({t, n, strike, hunt}) => {
  const line = interpolate(n - strike, [0, 8], [0, 1], clamp);
  return (
    <AbsoluteFill>
      <div style={{...row(570), fontSize: 120, ...rise(n, 0)}}>
        <span style={{position: 'relative', display: 'inline-block'}}>
          <span style={{opacity: 1 - 0.65 * line}}>MUA CẢ BỘ?</span>
          <span style={{position: 'absolute', left: -14, top: '50%', height: 13, borderRadius: 7, width: `calc(${line * 100}% + ${line * 28}px)`, background: STRIKE, boxShadow: `0 0 24px ${STRIKE}`}} />
        </span>
      </div>
      <div style={{...row(764), fontSize: 112, ...rise(n, hunt)}}><Grad t={t}>SĂN TỪNG MÓN</Grad></div>
      <div style={{...row(920), fontSize: 78, ...rise(n, hunt + 14)}}>
        <svg width={86} height={60} viewBox="0 0 86 60" style={{marginRight: 22}} aria-hidden="true">
          <path d="M4 30 H76 M54 8 L78 30 L54 52" fill="none" stroke="#fff" strokeWidth={11} strokeLinecap="round" strokeLinejoin="round" />
        </svg>
        TỰ RÁP
      </div>
      <div style={{position: 'absolute', top: 1140, left: 0, width: 1080, display: 'flex', justifyContent: 'center', gap: 40}}>
        {CHIPS.map((chip, i) => (
          <div key={chip} style={rise(n, hunt + 16 + i * 3.6, 320)}>
            <div style={{transform: `rotate(${[-6, 4, -4, 6][i]}deg)`, border: `4px solid ${t.secondary}`, borderRadius: 14, padding: '16px 28px', fontFamily: FONT, fontWeight: 800, fontSize: 38, color: '#fff', background: rgba(t.secondary, 0.14), boxShadow: `0 0 24px ${rgba(t.secondary, 0.55)}`}}>{chip}</div>
          </div>
        ))}
      </div>
    </AbsoluteFill>
  );
};

const Beat3: React.FC<{t: Theme; n: number}> = ({t, n}) => {
  const {from, step} = TILES.intro3;
  const lit = SLOTS.filter((_, i) => n >= from + i * step).length;
  const bar = interpolate(n, [from, from + SLOTS.length * step], [0, 1], clamp);
  return (
    <AbsoluteFill>
      <div style={{...row(470), fontSize: 94, transform: `scale(${interpolate(n, [0, 6, 10], [0.5, 1.08, 1], clamp)})`}}>
        <div><Grad t={t}>TIẾT KIỆM ĐƯỢC</Grad></div>
        <div><Grad t={t}>BAO NHIÊU?</Grad></div>
      </div>
      <Board t={t} n={n} top={920} from={from} step={step} />
      <div style={{position: 'absolute', top: 1204, left: 80, width: 920, ...rise(n, 4, 30)}}>
        <div style={{display: 'flex', justifyContent: 'space-between', fontFamily: BIG, fontSize: 36, color: '#fff', marginBottom: 14}}>
          <span>NHIỆM VỤ: BUILD PC</span><span style={{color: t.highlight}}>{lit}/8</span>
        </div>
        <div style={{height: 24, borderRadius: 12, background: 'rgba(255,255,255,0.1)', overflow: 'hidden'}}>
          <div style={{height: '100%', width: `${bar * 100}%`, background: `linear-gradient(90deg, ${t.primary}, ${t.secondary})`}} />
        </div>
      </div>
      <Stamp t={t} n={n} at={STAMP.intro3} top={1348} />
    </AbsoluteFill>
  );
};

const ShortBeat: React.FC<{t: Theme; n: number}> = ({t, n}) => (
  <AbsoluteFill>
    <div style={{...row(430), fontSize: 150, ...slam(t, n, SLAM)}}>SĂN SALE</div>
    <div style={{...row(616), fontSize: 100, ...rise(n, 16)}}>BUILD PC</div>
    <div style={{...row(752), fontSize: 150, ...rise(n, 27)}}><Grad t={t}>GIÁ RẺ</Grad></div>
    <Board t={t} n={n} top={998} from={TILES.intro.from} step={TILES.intro.step} />
    <Stamp t={t} n={n} at={STAMP.intro} top={1312} />
  </AbsoluteFill>
);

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
  return (
    <AbsoluteFill>
      <Backdrop t={t} />
      <div style={{position: 'absolute', top: 258, width: '100%', textAlign: 'center', fontFamily: FONT, fontWeight: 800, fontSize: 38, color: t.primary, whiteSpace: 'nowrap', letterSpacing: interpolate(first, [1.5, 14], [26, 10], clamp), opacity: interpolate(first, [1.5, 9], [0, 1], clamp)}}>{ep.intro?.header}</div>
      {beat.key === 'intro1' && <Beat1 t={t} n={n} />}
      {beat.key === 'intro2' && <Beat2 t={t} n={n} strike={said('mua', 27)} hunt={said('săn', 41)} />}
      {beat.key === 'intro3' && <Beat3 t={t} n={n} />}
      {beat.key === 'intro' && <ShortBeat t={t} n={n} />}
    </AbsoluteFill>
  );
};
