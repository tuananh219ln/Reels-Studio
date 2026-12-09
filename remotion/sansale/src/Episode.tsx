import React, {createContext, useContext} from 'react';
import {
  AbsoluteFill, Sequence, Audio, staticFile, useCurrentFrame,
  useVideoConfig, interpolate, spring, random, Easing,
} from 'remotion';
import {FONT, HF, hk, headVars} from './font';
import {THEMES, Theme, rgba} from './themes';
import type {Episode as Ep} from './episodes';
import {extraScenes, introBeats, introFrames, layout} from './episodes';
import {Intro, IntroStripes, introSounds} from './Intro';
import {FeatureScene, FitScene, OwnFeatureScene, OWN_LABEL_AT} from './Features';
import {Art, bare} from './Art';
import {PointerLine, onPicture} from './Pointer';
import {Star, Tick, Caret} from './Glyphs';
import {Rays, Sparks, Flare, StripeWipe, IrisWipe, chroma} from './Fx';
import {ReviewVerdict, OutroCta} from './Review';
import {HookScramble, HookDepth, ProductOrbit, ProductBlueprint, PriceTag, BlindsWipe} from './Variants';
const FX = createContext<NonNullable<Ep['fx']>>({transition: 'glitch'});
const useFx = () => useContext(FX);

const clamp = {extrapolateLeft: 'clamp', extrapolateRight: 'clamp'} as const;
const T = createContext<Theme>(THEMES.doNeon);
const useT = () => useContext(T);
const vnd = (n: number) => n.toLocaleString('vi-VN').replace(/,/g, '.') + '₫';
const SLOTS = ['MAINBOARD', 'CPU', 'GPU', 'RAM', 'SSD', 'PSU', 'COOLER', 'CASE'];


const shake = (f: number, hits: number[], amp = 18) => {
  let x = 0, y = 0;
  for (const h of hits) {
    const d = f - h;
    if (d >= 0 && d < 10) {
      const k = amp * (1 - d / 10);
      x += k * Math.sin(d * 2.7 + h);
      y += k * Math.cos(d * 3.1 + h);
    }
  }
  return {x, y};
};

const Pop: React.FC<{at: number; children: React.ReactNode; from?: number; style?: React.CSSProperties}> = ({at, children, from = 2.6, style}) => {
  const f = useCurrentFrame();
  const {fps} = useVideoConfig();
  const s = spring({frame: f - at, fps, config: {damping: 11, stiffness: 180}});
  return (
    <div style={{transform: `scale(${interpolate(s, [0, 1], [from, 1])})`, opacity: f < at ? 0 : interpolate(f - at, [0, 3], [0, 1], clamp), ...style}}>
      {children}
    </div>
  );
};

// chữ chuyển màu 2 tông (phối màu)
const GradText: React.FC<{children: React.ReactNode; style?: React.CSSProperties; a?: string; b?: string}> = ({children, style, a, b}) => {
  const t = useT();
  const f = useCurrentFrame();
  const c1 = a ?? t.primary, c2 = b ?? t.secondary;
  return (
    <span style={{display: 'inline-block', filter: `drop-shadow(0 0 24px ${rgba(c1, 0.6)})`, ...style}}>
      <span style={{display: 'inline-block', backgroundImage: `linear-gradient(${100 + Math.sin(f / 20) * 30}deg, ${c1} 20%, ${c2} 90%)`, WebkitBackgroundClip: 'text', backgroundClip: 'text', WebkitTextFillColor: 'transparent', color: 'transparent', isolation: 'isolate'}}>{children}</span>
    </span>
  );
};

// tên có *từ nhấn*
const Marked: React.FC<{text: string; n?: number}> = ({text, n}) => {
  const t = useT();
  const chars = n === undefined ? text.replace(/\*/g, '') : text.replace(/\*/g, '').slice(0, n);
  const parts = text.split('*');
  const out: React.ReactNode[] = [];
  let used = 0;
  parts.forEach((p, i) => {
    const take = Math.max(0, Math.min(p.length, chars.length - used));
    used += take;
    if (take > 0) out.push(<span key={i} style={{color: i % 2 ? t.secondary : '#fff'}}>{p.slice(0, take)}</span>);
  });
  return <>{out}</>;
};

// ---------- nền ----------
const Background: React.FC = () => {
  const t = useT();
  const f = useCurrentFrame();
  const beat = Math.exp(-((f % 15) / 5));
  const grid = 72;
  return (
    <AbsoluteFill style={{background: t.bg, overflow: 'hidden'}}>
      <AbsoluteFill style={{backgroundImage: `linear-gradient(rgba(255,255,255,0.07) 1px, transparent 1px), linear-gradient(90deg, rgba(255,255,255,0.07) 1px, transparent 1px)`, backgroundSize: `${grid}px ${grid}px`, backgroundPosition: `0px ${(f * 1.2) % grid}px`}} />
      <AbsoluteFill style={{background: `radial-gradient(ellipse 90% 45% at 50% 100%, ${rgba(t.primary, 0.32 + 0.25 * beat)} 0%, ${rgba(t.primary, 0.12)} 45%, transparent 75%)`}} />
      <AbsoluteFill style={{background: `radial-gradient(ellipse 70% 30% at 100% 0%, ${rgba(t.secondary, 0.14)} 0%, transparent 70%)`}} />
      <div style={{position: 'absolute', left: 0, right: 0, top: ((f * 9) % 2400) - 240, height: 3, background: rgba(t.primary, 0.35), boxShadow: `0 0 40px 10px ${rgba(t.primary, 0.25)}`}} />
      {new Array(45).fill(0).map((_, i) => {
        const x = random(`x${i}`) * 1080;
        const speed = 0.8 + random(`s${i}`) * 2.2;
        const y = 1920 - ((random(`y${i}`) * 1920 + f * speed) % 1960);
        const size = 2 + random(`z${i}`) * 5;
        const c = i % 3 === 0 ? t.secondary : t.primary;
        return <div key={i} style={{position: 'absolute', left: x + Math.sin(f / 30 + i) * 20, top: y, width: size, height: size, borderRadius: '50%', background: i % 5 === 0 ? '#fff' : c, opacity: 0.6 * (0.3 + 0.7 * Math.abs(Math.sin(f / 10 + i))), boxShadow: `0 0 ${size * 3}px ${c}`}} />;
      })}
    </AbsoluteFill>
  );
};

const Glitch: React.FC<{at: number[]}> = ({at}) => {
  const t = useT();
  const f = useCurrentFrame();
  const g = at.find((h) => f >= h && f < h + 7);
  if (g === undefined) return null;
  const d = f - g;
  return (
    <AbsoluteFill>
      <AbsoluteFill style={{background: '#fff', opacity: d < 2 ? 0.5 : 0}} />
      {new Array(9).fill(0).map((_, i) => (
        <div key={i} style={{position: 'absolute', top: random(`gt${g}${d}${i}`) * 1920, left: (random(`go${g}${d}${i}`) - 0.5) * 260, width: 1080, height: 10 + random(`gh${g}${d}${i}`) * 90, background: rgba(i % 2 ? t.primary : t.secondary, 0.5), mixBlendMode: 'screen'}} />
      ))}
    </AbsoluteFill>
  );
};

// ---------- phụ đề karaoke ----------
// Một phụ đề một cửa sổ frame: bốn câu của tập (hook, sản phẩm, giá, tiến độ) và, giữa giá và tiến độ, câu của từng cảnh chèn.
// Có giọng (`times`: giây [bắt đầu, kết thúc] của từng từ so với frame `at`, đo từ audio thật) chữ sáng đúng lúc từ được đọc;
// không có thì các từ chia đều cửa sổ như trước.
type Win = {from: number; to: number; text: string; at?: number; times?: number[][]};
// Đọc chữ nào hiện chữ đó (docs/decisions/2026-12-09-sansale-word-captions.md): câu dài chia thành cụm tối đa 5 chữ, ngắt ở dấu câu;
// chỉ cụm đang đọc hiện, trong cụm chữ nào chưa đọc thì chưa hiện, cụm mới thay cụm cũ.
const CHUNK_WORDS = 5;
const chunksOf = (words: string[]): number[][] => {
  const chunks: number[][] = [];
  let cur: number[] = [];
  words.forEach((w, i) => {
    cur.push(i);
    if (cur.length >= CHUNK_WORDS || (cur.length >= 3 && /[,.;:!?…]$/.test(w))) {
      chunks.push(cur);
      cur = [];
    }
  });
  if (cur.length) chunks.push(cur);
  return chunks;
};

const Captions: React.FC<{wins: Win[]}> = ({wins}) => {
  const t = useT();
  const f = useCurrentFrame();
  const win = wins.find((w) => w.text.trim() && f >= w.from && f < w.to);
  if (!win) return null;
  const {from, to} = win;
  const words = win.text.split(' ').filter(Boolean);
  const per = (to - from - 10) / words.length;
  const timed = win.times && win.times.length === words.length && win.at !== undefined;
  const startOf = (i: number) => (timed ? win.at! + win.times![i][0] * 30 : from + i * per);
  const endOf = (i: number) => (timed ? win.at! + win.times![i][1] * 30 : startOf(i) + per);
  const chunks = chunksOf(words);
  // Cụm đang hiện: cụm cuối đã có chữ đầu được đọc (chữ đầu của cả câu chưa đọc thì chưa có phụ đề).
  const chunk = [...chunks].reverse().find((c) => f >= startOf(c[0]));
  if (!chunk) return null;
  const since = f - startOf(chunk[0]);
  return (
    <div style={{position: 'absolute', bottom: 200, left: 60, right: 60, textAlign: 'center', transform: `translateY(${interpolate(since, [0, 6], [30, 0], clamp)}px)`, opacity: interpolate(since, [0, 6], [0, 1], clamp)}}>
      <span style={{display: 'inline-block', maxWidth: 900, background: 'rgba(0,0,0,0.6)', padding: '12px 26px', borderRadius: 22, lineHeight: 1.35}}>
        {chunk.map((i) => {
          const shown = f >= startOf(i);
          const active = shown && f < endOf(i);
          return <span key={i} style={{fontFamily: FONT, fontWeight: 800, fontSize: 48, color: active ? t.highlight : '#fff', display: 'inline-block', opacity: shown ? 1 : 0, transform: `scale(${active ? 1.12 : 1})`, margin: '0 7px'}}>{words[i]}</span>;
        })}
      </span>
    </div>
  );
};

// ================= HOOK =================
const big: React.CSSProperties = {fontFamily: HF, fontWeight: 900, color: '#fff', textAlign: 'center', lineHeight: 1};
const TopTag: React.FC<{ep: Ep}> = ({ep}) => {
  const t = useT();
  const f = useCurrentFrame();
  return <div style={{position: 'absolute', top: 260, width: '100%', textAlign: 'center', fontFamily: FONT, fontWeight: 800, fontSize: 34, letterSpacing: 10, color: t.primary, opacity: interpolate(f, [0, 8], [0, 1], clamp)}}>{ep.series === 'review' ? 'SĂN DEAL · REVIEW NHANH' : `SĂN SALE BUILD PC · TẬP ${String(ep.tap).padStart(2, '0')}`}</div>;
};

const HookSlam: React.FC<{ep: Ep}> = ({ep}) => (
  <AbsoluteFill style={{justifyContent: 'center', alignItems: 'center', gap: 20}}>
    <TopTag ep={ep} />
    <Pop at={5}><div style={{...big, fontSize: hk(140)}}>{ep.hook[0]}</div></Pop>
    <Pop at={22}><div style={{...big, fontSize: hk(100), color: 'rgba(255,255,255,0.8)'}}>{ep.hook[1]}</div></Pop>
    <Pop at={38} from={3.4}><div style={{...big, fontSize: hk(170)}}><GradText>{ep.hook[2]}</GradText></div></Pop>
  </AbsoluteFill>
);

const HookSlide: React.FC<{ep: Ep}> = ({ep}) => {
  const t = useT();
  const f = useCurrentFrame();
  const {fps} = useVideoConfig();
  const a = spring({frame: f - 5, fps, config: {damping: 13}});
  const c = spring({frame: f - 38, fps, config: {damping: 12}});
  const bar = interpolate(f, [30, 46], [0, 1], {...clamp, easing: Easing.out(Easing.cubic)});
  return (
    <AbsoluteFill style={{justifyContent: 'center', alignItems: 'center'}}>
      <TopTag ep={ep} />
      <div style={{...big, fontSize: hk(140), transform: `translateX(${(1 - a) * -1200}px) skewX(${(1 - a) * -20}deg)`}}>{ep.hook[0]}</div>
      <div style={{position: 'relative', margin: '30px 0', height: 120, width: 900, display: 'flex', justifyContent: 'center', alignItems: 'center'}}>
        <div style={{position: 'absolute', left: 0, height: 120, width: `${bar * 100}%`, background: `linear-gradient(90deg, ${t.primary}, ${t.secondary})`, transform: 'skewX(-12deg)', boxShadow: `0 0 50px ${rgba(t.primary, 0.6)}`}} />
        <Pop at={22}><div style={{...big, fontSize: hk(90), color: f >= 32 ? t.bg : '#fff', position: 'relative'}}>{ep.hook[1]}</div></Pop>
      </div>
      <div style={{...big, fontSize: hk(160), transform: `translateX(${(1 - c) * 1300}px) skewX(${(1 - c) * 20}deg)`}}><GradText a={t.secondary} b={t.highlight}>{ep.hook[2]}</GradText></div>
    </AbsoluteFill>
  );
};

// ================= PRODUCT =================
const Ring: React.FC<{y: number}> = ({y}) => {
  const t = useT();
  const f = useCurrentFrame();
  return (
    <svg width={1080} height={400} style={{position: 'absolute', top: y}}>
      <ellipse cx={540} cy={200} rx={430} ry={95} fill="none" stroke={t.primary} strokeWidth={5} strokeDasharray="60 26" strokeDashoffset={-f * 6} style={{filter: `drop-shadow(0 0 12px ${t.primary})`}} />
      <ellipse cx={540} cy={200} rx={340} ry={70} fill="none" stroke={t.secondary} strokeWidth={2} strokeDasharray="8 14" strokeDashoffset={f * 4} opacity={0.7} />
    </svg>
  );
};

const TypedTitle: React.FC<{ep: Ep; top: number}> = ({ep, top}) => {
  const t = useT();
  const f = useCurrentFrame();
  const len = ep.brand.replace(/\*/g, '').length;
  const n = Math.floor(interpolate(f, [15, 45], [0, len], clamp));
  return (
    <div style={{position: 'absolute', top, width: '100%', textAlign: 'center', fontFamily: HF, fontWeight: 900, fontSize: hk(54), letterSpacing: 3}}>
      <Marked text={ep.brand} n={n} /><Caret color={t.primary} on={f % 10 < 5} />
    </div>
  );
};

const ProductTilt: React.FC<{ep: Ep}> = ({ep}) => {
  const t = useT();
  const f = useCurrentFrame();
  const {fps} = useVideoConfig();
  const enter = spring({frame: f, fps, config: {damping: 14}});
  const floatY = Math.sin(f / 14) * 12;
  const sweep = interpolate(f % 60, [0, 40], [-500, 1300], clamp);
  const line = interpolate(f, [50, 68], [0, 1], clamp);
  const turn = interpolate(f, [0, 105], [-22, 14]);
  const tilt = 8 + Math.sin(f / 20) * 3;
  // Có `point` thì đường chỉ trỏ đúng chỗ đó, kể cả khi khung ảnh đang xoay: cùng phép rotateY·rotateX và phối cảnh 1600 như CSS bên dưới.
  let aim: {x: number; y: number} | null = null;
  if (ep.point && ep.photoAspect) {
    const at = onPicture(ep.point, ep.photoAspect, 740, 740);
    const a = (turn * Math.PI) / 180, b = (tilt * Math.PI) / 180;
    const y = at.y * Math.cos(b), z0 = at.y * Math.sin(b);
    const x = at.x * Math.cos(a) + z0 * Math.sin(a), z = -at.x * Math.sin(a) + z0 * Math.cos(a);
    const k = 1600 / (1600 - z);
    aim = {x: 540 + x * k, y: 750 + interpolate(enter, [0, 1], [900, 0]) + floatY + y * k};
  }
  return (
    <AbsoluteFill>
      {useFx().rays && <Rays cx={540} cy={750} color={t.primary} color2={t.secondary} />}
      <Ring y={1050 + floatY * 0.3} />
      <div style={{position: 'absolute', left: 170, top: 380 + interpolate(enter, [0, 1], [900, 0]) + floatY, width: 740, height: 740, perspective: 1600}}>
        <div style={bare(ep.photoTransparent, {width: '100%', height: '100%', transform: `rotateY(${turn}deg) rotateX(${tilt}deg)`, position: 'relative', overflow: 'hidden', borderRadius: 14, boxShadow: `0 40px 80px rgba(0,0,0,0.8), 0 0 60px ${rgba(t.primary, 0.5)}`})}>
          <Art kind={ep.art} slot={ep.slot} photo={ep.photo} transparent={ep.photoTransparent} accent={t.primary} size={740} />
          {!ep.photoTransparent && <div style={{position: 'absolute', top: -200, left: sweep, width: 180, height: 1200, transform: 'rotate(20deg)', background: 'linear-gradient(90deg, transparent, rgba(255,255,255,0.45), transparent)', mixBlendMode: 'overlay'}} />}
        </div>
      </div>
      {aim ? <PointerLine path={[aim, {x: 330, y: 345}, {x: 110, y: 345}]} progress={line} color={t.secondary} /> : (
        <svg width={1080} height={1920} style={{position: 'absolute', top: 0, left: 0}}>
          <circle cx={540} cy={720 + floatY} r={14 * line} fill={t.secondary} style={{filter: `drop-shadow(0 0 10px ${t.secondary})`}} />
          <polyline points={`540,${720 + floatY} 330,345 110,345`} fill="none" stroke="#fff" strokeWidth={3} strokeDasharray={700} strokeDashoffset={700 * (1 - line)} />
        </svg>
      )}
      <div style={{position: 'absolute', left: 120, top: 220, opacity: line, borderLeft: `6px solid ${t.secondary}`, paddingLeft: 18}}>
        <div style={{fontFamily: HF, fontWeight: 900, fontSize: hk(52), color: '#fff'}}>{ep.callout.label}</div>
        <div style={{fontFamily: FONT, fontWeight: 600, fontSize: 28, color: 'rgba(255,255,255,0.6)', letterSpacing: 4}}>{ep.callout.sub}</div>
      </div>
      <TypedTitle ep={ep} top={1310} />
    </AbsoluteFill>
  );
};

const ProductSpecs: React.FC<{ep: Ep}> = ({ep}) => {
  const t = useT();
  const f = useCurrentFrame();
  const {fps} = useVideoConfig();
  const z = interpolate(f, [0, 30], [2.4, 1], {...clamp, easing: Easing.out(Easing.cubic)});
  const rot = interpolate(f, [0, 30], [-12, 0], clamp) + Math.sin(f / 18) * 2;
  const pos: {x?: number; r?: number; y: number; side: number}[] = [{x: 60, y: 250, side: -1}, {r: 60, y: 385, side: 1}, {x: 250, y: 1090, side: -1}];
  return (
    <AbsoluteFill>
      {useFx().rays && <Rays cx={540} cy={790} color={t.primary} color2={t.secondary} />}
      <Ring y={1000} />
      <div style={bare(ep.photoTransparent, {position: 'absolute', left: 280, top: 530 + Math.sin(f / 14) * 10, width: 520, height: 520, transform: `scale(${z}) rotate(${rot}deg)`, borderRadius: 24, overflow: 'hidden', boxShadow: `0 0 0 4px ${rgba(t.primary, 0.7)}, 0 0 80px ${rgba(t.primary, 0.55)}, 0 0 160px ${rgba(t.secondary, 0.25)}`})}>
        <Art kind={ep.art} slot={ep.slot} photo={ep.photo} transparent={ep.photoTransparent} accent={t.primary} size={520} />
        {!ep.photoTransparent && <div style={{position: 'absolute', top: -200, left: interpolate(f % 50, [0, 35], [-400, 1000], clamp), width: 160, height: 1000, transform: 'rotate(20deg)', background: 'linear-gradient(90deg, transparent, rgba(255,255,255,0.4), transparent)', mixBlendMode: 'overlay'}} />}
      </div>
      {ep.specs.map((s, i) => {
        const at = 40 + i * 10;
        const p = spring({frame: f - at, fps, config: {damping: 13}});
        const P = pos[i];
        const flip = interpolate(p, [0, 1], [90, 0]);
        return (
          <div key={i} style={{position: 'absolute', left: P.x, right: P.r, top: P.y, whiteSpace: 'nowrap', padding: '18px 28px', borderRadius: 18, background: rgba(t.bg, 0.85), border: `3px solid ${i % 2 ? t.secondary : t.primary}`, boxShadow: `0 0 30px ${rgba(i % 2 ? t.secondary : t.primary, 0.45)}`, transform: `translateX(${(1 - p) * 600 * P.side}px) perspective(800px) rotateY(${flip * P.side}deg)`, opacity: f < at ? 0 : 1}}>
            <div style={{fontFamily: FONT, fontWeight: 700, fontSize: 24, letterSpacing: 6, color: i % 2 ? t.secondary : t.primary}}>THÔNG SỐ 0{i + 1}</div>
            <div style={{fontFamily: HF, fontWeight: 900, fontSize: hk(40), color: '#fff'}}>{s}</div>
          </div>
        );
      })}
      <TypedTitle ep={ep} top={1340} />
    </AbsoluteFill>
  );
};

// ================= PRICE (local f: 0 = frame 180) =================
const Digit: React.FC<{target: number; stopAt: number; w: number; h: number}> = ({target, stopAt, w, h}) => {
  const f = useCurrentFrame();
  const spinning = f < stopAt;
  const pos = spinning ? (f * 2.3 + target) % 10 : target;
  const bounce = spinning ? 0 : Math.exp(-(f - stopAt) / 3) * Math.sin((f - stopAt) * 1.5) * 25;
  return (
    <div style={{height: h, overflow: 'hidden', display: 'inline-block', width: `calc(${w}px * var(--hk, 1))`}}>
      <div style={{transform: `translateY(${-pos * h + bounce}px)`, filter: spinning ? 'blur(3px)' : 'none'}}>
        {new Array(11).fill(0).map((_, i) => <div key={i} style={{height: h, lineHeight: `${h}px`, textAlign: 'center'}}>{i % 10}</div>)}
      </div>
    </div>
  );
};

const SavingsAndStamp: React.FC<{ep: Ep; top: number; xpStart?: number; xpRise?: number}> = ({ep, top, xpStart, xpRise = 2}) => {
  const t = useT();
  const f = useCurrentFrame();
  const saved = ep.oldPrice - ep.dealPrice;
  const bar = interpolate(f, [82, 112], [0, 1], {...clamp, easing: Easing.out(Easing.cubic)});
  const xp = f - 86;
  return (
    <>
      <div style={{position: 'absolute', top, left: 120, right: 120, opacity: interpolate(f, [78, 84], [0, 1], clamp)}}>
        <div style={{display: 'flex', justifyContent: 'space-between', fontFamily: FONT, fontWeight: 800, fontSize: 34, color: '#fff', marginBottom: 14}}>
          <span>TIẾT KIỆM</span><span style={{color: t.secondary}}>{vnd(Math.round((bar * saved) / 1000) * 1000)}</span>
        </div>
        <div style={{height: 40, borderRadius: 20, background: 'rgba(255,255,255,0.1)', border: '2px solid rgba(255,255,255,0.2)', overflow: 'hidden'}}>
          <div style={{height: '100%', width: `${bar * 100}%`, background: `linear-gradient(90deg, ${t.primary}, ${t.secondary})`, boxShadow: `0 0 30px ${t.secondary}`}} />
        </div>
      </div>
      {xp >= 0 && xp < 40 && (
        <div style={{position: 'absolute', right: 130, top: (xpStart ?? top - 70) - xp * xpRise, fontFamily: HF, fontWeight: 900, fontSize: hk(70), color: t.highlight, opacity: interpolate(xp, [0, 5, 30, 40], [0, 1, 1, 0]), textShadow: `0 0 20px ${t.highlight}`}}>+{Math.round(saved / 1000)}K</div>
      )}
      <div style={{position: 'absolute', top: top + 160, width: '100%', display: 'flex', justifyContent: 'center'}}>
        <Pop at={92} from={3}>
          <div style={{transform: 'rotate(-8deg)', border: `6px solid ${t.highlight}`, color: t.highlight, padding: '12px 36px', borderRadius: 14, fontFamily: HF, fontWeight: 900, fontSize: hk(62), letterSpacing: 6, boxShadow: `0 0 30px ${rgba(t.highlight, 0.6)}, inset 0 0 20px ${rgba(t.highlight, 0.3)}`}}><span style={{display: 'inline-flex', alignItems: 'center', gap: 18}}><Star size={44} color={t.highlight} />{ep.stamp}<Star size={44} color={t.highlight} /></span></div>
        </Pop>
      </div>
    </>
  );
};

const PriceSlot: React.FC<{ep: Ep}> = ({ep}) => {
  const t = useT();
  const f = useCurrentFrame();
  const {fps} = useVideoConfig();
  const strike = interpolate(f, [28, 38], [0, 1], clamp);
  const fall = interpolate(f, [44, 70], [0, 1], {...clamp, easing: Easing.in(Easing.quad)});
  const priceIn = spring({frame: f - 42, fps, config: {damping: 13}});
  const chars = vnd(ep.dealPrice).split('');
  const digitIdx = chars.map((c, i) => (/\d/.test(c) ? i : -1)).filter((i) => i >= 0);
  const burst = f - 76;
  return (
    <AbsoluteFill>
      <div style={{position: 'absolute', top: 330, width: '100%', textAlign: 'center', transform: `translateY(${fall * 1300}px) rotate(${fall * -25}deg)`, opacity: 1 - fall}}>
        <div style={{fontFamily: FONT, fontWeight: 700, fontSize: 34, letterSpacing: 8, color: 'rgba(255,255,255,0.6)'}}>GIÁ SÀN KHÁC</div>
        <div style={{position: 'relative', display: 'inline-block', fontFamily: HF, fontWeight: 900, fontSize: hk(120), color: '#fff'}}>
          {vnd(ep.oldPrice)}
          <div style={{position: 'absolute', left: -10, top: '52%', height: 14, width: `${strike * 104}%`, background: t.primary, transform: 'rotate(-6deg)', boxShadow: `0 0 20px ${t.primary}`}} />
        </div>
      </div>
      <div style={{position: 'absolute', top: 640, width: '100%', textAlign: 'center', transform: `scale(${interpolate(priceIn, [0, 1], [0.3, 1])})`, opacity: f < 42 ? 0 : 1}}>
        <div style={{fontFamily: FONT, fontWeight: 800, fontSize: 38, letterSpacing: 10, color: t.secondary}}>GIÁ DEAL</div>
        <div style={{fontFamily: HF, fontWeight: 900, fontSize: hk(140), color: t.secondary, textShadow: `0 0 40px ${rgba(t.secondary, 0.7)}`, display: 'flex', justifyContent: 'center'}}>
          {chars.map((c, i) => {
            const k = digitIdx.indexOf(i);
            return k >= 0 ? <Digit key={i} target={+c} stopAt={55 + k * 3} w={92} h={150} /> : <span key={i} style={{lineHeight: '150px'}}>{c}</span>;
          })}
        </div>
      </div>
      {useFx().sparks && <Sparks at={76} x={540} y={790} colors={[t.secondary, t.primary, t.highlight]} n={60} />}
      {burst >= 0 && burst < 25 && [0, 6, 12].map((d) => {
        const r = burst - d;
        if (r < 0) return null;
        return <div key={d} style={{position: 'absolute', left: 540 - r * 30, top: 760 - r * 30, width: r * 60, height: r * 60, borderRadius: '50%', border: `6px solid ${d === 6 ? t.primary : t.secondary}`, opacity: 1 - r / 18}} />;
      })}
      <SavingsAndStamp ep={ep} top={1010} />
    </AbsoluteFill>
  );
};

const PriceBars: React.FC<{ep: Ep}> = ({ep}) => {
  const t = useT();
  const f = useCurrentFrame();
  const grow = interpolate(f, [10, 45], [0, 1], {...clamp, easing: Easing.out(Easing.cubic)});
  const dealGrow = interpolate(f, [40, 72], [0, 1], {...clamp, easing: Easing.out(Easing.back(1.6))});
  const H = 560;
  const hDeal = H * (ep.dealPrice / ep.oldPrice);
  const pct = Math.round((1 - ep.dealPrice / ep.oldPrice) * 100);
  const flash = f >= 76 && f < 84 ? 1 - (f - 76) / 8 : 0;
  const base = 960;
  const label = (n: number, g: number) => vnd(Math.round((n * g) / 10000) * 10000);
  return (
    <AbsoluteFill>
      <div style={{position: 'absolute', top: 230, width: '100%', textAlign: 'center', fontFamily: HF, fontWeight: 900, fontSize: hk(64), color: '#fff', opacity: interpolate(f, [0, 8], [0, 1], clamp)}}>SO GIÁ <GradText>NHANH</GradText></div>
      {/* cột sàn khác */}
      <div style={{position: 'absolute', left: 170, top: base - H * grow, width: 300, height: H * grow, borderRadius: '20px 20px 0 0', background: `linear-gradient(180deg, ${rgba('#ffffff', 0.25)}, ${rgba('#ffffff', 0.05)})`, border: '3px solid rgba(255,255,255,0.35)'}}>
        <div style={{position: 'absolute', top: -80, width: '100%', textAlign: 'center', fontFamily: HF, fontWeight: 900, fontSize: hk(50), color: '#fff'}}>{label(ep.oldPrice, grow)}</div>
      </div>
      {/* cột deal */}
      <div style={{position: 'absolute', left: 610, top: base - hDeal * dealGrow, width: 300, height: hDeal * dealGrow, borderRadius: '20px 20px 0 0', background: `linear-gradient(180deg, ${t.secondary}, ${rgba(t.primary, 0.6)})`, boxShadow: `0 0 ${40 + flash * 80}px ${rgba(t.secondary, 0.6 + flash * 0.4)}`}}>
        <div style={{position: 'absolute', top: -80, width: '100%', textAlign: 'center', fontFamily: HF, fontWeight: 900, fontSize: hk(50), color: t.secondary, opacity: f < 42 ? 0 : 1}}>{label(ep.dealPrice, dealGrow)}</div>
      </div>
      <div style={{position: 'absolute', top: base + 20, left: 170, width: 300, textAlign: 'center', fontFamily: FONT, fontWeight: 800, fontSize: 32, letterSpacing: 4, color: 'rgba(255,255,255,0.7)'}}>SÀN KHÁC</div>
      <div style={{position: 'absolute', top: base + 20, left: 610, width: 300, textAlign: 'center', fontFamily: FONT, fontWeight: 800, fontSize: 32, letterSpacing: 4, color: t.secondary}}>DEAL NÀY</div>
      {/* % giảm */}
      <div style={{position: 'absolute', left: 440, top: base - H * 0.62, width: 200, display: 'flex', justifyContent: 'center'}}>
        {useFx().sparks && <Sparks at={76} x={100} y={100} colors={[t.secondary, t.primary]} />}
        <Pop at={76} from={3}>
          <div style={{width: 200, height: 200, borderRadius: '50%', background: t.primary, display: 'flex', alignItems: 'center', justifyContent: 'center', fontFamily: HF, fontWeight: 900, fontSize: hk(64), color: '#fff', boxShadow: `0 0 50px ${t.primary}`, transform: `rotate(${Math.sin(f / 6) * 6}deg)`}}>-{pct}%</div>
        </Pop>
      </div>
      <SavingsAndStamp ep={ep} top={1080} />
    </AbsoluteFill>
  );
};

// ================= PROGRESS (local f: 0 = frame 300) =================
const LockIcon: React.FC<{open?: boolean}> = ({open}) => (
  <svg width={34} height={40} viewBox="0 0 34 40">
    <path d={open ? 'M9 18 V11 a8 8 0 0 1 16 0' : 'M9 18 V11 a8 8 0 0 1 16 0 V18'} fill="none" stroke="#fff" strokeWidth={4} transform={open ? 'translate(-6,-6) rotate(-20 17 18)' : ''} />
    <rect x={3} y={17} width={28} height={21} rx={4} fill="#fff" />
  </svg>
);

const Progress: React.FC<{ep: Ep}> = ({ep}) => {
  const t = useT();
  const f = useCurrentFrame();
  const {fps} = useVideoConfig();
  const UNLOCK = 55;
  const unlocked = f >= UNLOCK;
  const lockShake = f >= 33 && f < UNLOCK ? Math.sin(f * 3) * (f - 33) * 0.6 : 0;
  const quest = interpolate(f, [68, 92], [0, 1], {...clamp, easing: Easing.out(Easing.cubic)});
  const outro = f >= 118;
  const dim = outro ? interpolate(f, [118, 126], [1, 0.08], clamp) : 1;
  const ownedCount = ep.owned.length;
  const totalSaved = ep.owned.reduce((a, o) => a + o.saved, 0) + (ep.oldPrice - ep.dealPrice) * quest;
  const items = [...ep.owned, {slot: ep.slot, name: ep.shortName, price: ep.dealPrice, saved: 0, art: ep.art}];
  return (
    <AbsoluteFill>
      <div style={{position: 'absolute', top: 230, width: '100%', textAlign: 'center', opacity: interpolate(f, [0, 10], [0, 1], clamp) * dim}}>
        <div style={{fontFamily: FONT, fontWeight: 700, fontSize: 30, letterSpacing: 10, color: 'rgba(255,255,255,0.6)'}}>SĂN SALE BUILD PC</div>
        <div style={{fontFamily: HF, fontWeight: 900, fontSize: hk(72), color: '#fff'}}>TIẾN ĐỘ SĂN LINH KIỆN</div>
      </div>
      <div style={{position: 'absolute', top: 430, left: 90, right: 90, display: 'grid', gridTemplateColumns: '1fr 1fr', gap: 24, opacity: dim}}>
        {SLOTS.map((s, i) => {
          const sIn = spring({frame: f - 2 - i * 3, fps, config: {damping: 14}});
          const item = items.find((x) => x.slot === s);
          const isCur = s === ep.slot;
          const on = item && (!isCur || unlocked);
          const c = isCur ? t.secondary : t.primary;
          const br = f - UNLOCK;
          return (
            <div key={s} style={{position: 'relative', height: 150, borderRadius: 20, background: on ? rgba(c, 0.12) : 'rgba(255,255,255,0.05)', border: `3px solid ${on ? c : 'rgba(255,255,255,0.15)'}`, boxShadow: on ? `0 0 ${isCur ? 30 + 15 * Math.sin(f / 4) : 18}px ${rgba(c, 0.55)}` : 'none', transform: `scale(${sIn}) translateX(${isCur ? lockShake : 0}px)`, display: 'flex', alignItems: 'center', padding: '0 22px', gap: 18}}>
              {on && item && <div style={{width: 96, height: 96, borderRadius: 10, overflow: 'hidden', flexShrink: 0}}><Art kind={item.art} slot={item.slot} accent={c} size={96} photo={isCur && ep.boardPhoto ? ep.photo : undefined} transparent={isCur && ep.boardPhoto ? ep.photoTransparent : undefined} /></div>}
              <div>
                <div style={{fontFamily: FONT, fontWeight: 800, fontSize: on ? 30 : 36, color: on ? '#fff' : 'rgba(255,255,255,0.75)'}}>{on && item ? item.name : s}</div>
                {on && item && <div style={{fontFamily: HF, fontWeight: 900, fontSize: hk(27), color: c}}>{vnd(item.price)}<Tick size={26} color={c} /></div>}
              </div>
              {!on && <div style={{position: 'absolute', right: 22, top: 20, opacity: 0.6}}><LockIcon /></div>}
              {isCur && unlocked && br < 18 && <div style={{position: 'absolute', right: 22 - br * 8, top: 20 - br * 10 + br * br * 1.2, transform: `rotate(${-br * 20}deg)`, opacity: 1 - br / 18}}><LockIcon open /></div>}
              {isCur && br >= 0 && br < 7 && <div style={{position: 'absolute', inset: 0, background: c, opacity: 1 - br / 7, borderRadius: 20, filter: 'blur(8px)'}} />}
            </div>
          );
        })}
      </div>
      <div style={{position: 'absolute', top: 1170, left: 90, right: 90, opacity: interpolate(f, [64, 70], [0, 1], clamp) * dim}}>
        <div style={{display: 'flex', justifyContent: 'space-between', fontFamily: HF, fontWeight: 900, fontSize: hk(40), color: '#fff', marginBottom: 14}}>
          <span>NHIỆM VỤ: BUILD PC</span><span style={{color: t.highlight}}>{ownedCount + (quest > 0.99 ? 1 : 0)}/8</span>
        </div>
        <div style={{height: 34, borderRadius: 17, background: 'rgba(255,255,255,0.1)', display: 'flex', gap: 4, padding: 4}}>
          {SLOTS.map((_, i) => (
            <div key={i} style={{flex: 1, borderRadius: 12, background: i < ownedCount ? t.primary : i === ownedCount ? `linear-gradient(90deg, ${t.secondary} ${quest * 100}%, rgba(255,255,255,0.08) ${quest * 100}%)` : 'rgba(255,255,255,0.08)'}} />
          ))}
        </div>
        <div style={{marginTop: 22, fontFamily: FONT, fontWeight: 800, fontSize: 34, color: 'rgba(255,255,255,0.8)', textAlign: 'right'}}>
          TỔNG ĐÃ TIẾT KIỆM: <span style={{color: t.secondary}}>{vnd(Math.round(totalSaved / 1000) * 1000)}</span>
        </div>
      </div>
      {useFx().sparks && (() => {
        const i = SLOTS.indexOf(ep.slot);
        const cx = 90 + (i % 2) * 462 + 219, cy = 430 + Math.floor(i / 2) * 174 + 75;
        return <Sparks at={UNLOCK} x={cx} y={cy} colors={[t.secondary, t.highlight, t.primary]} n={50} power={0.8} />;
      })()}
      {outro && (ep.variants.outro === 'teaser' ? <OutroTeaser ep={ep} /> : ep.variants.outro === 'cta' ? <OutroCta ep={ep} t={t} /> : <OutroPoll ep={ep} />)}
    </AbsoluteFill>
  );
};

const OutroTeaser: React.FC<{ep: Ep}> = ({ep}) => (
  <AbsoluteFill style={{justifyContent: 'center', alignItems: 'center'}}>
    <Pop at={122} from={3}>
      <div style={{textAlign: 'center', fontFamily: HF, fontWeight: 900, lineHeight: 1.05}}>
        <div style={{fontSize: hk(80), color: '#fff'}}>TẬP {String(ep.tap + 1).padStart(2, '0')} SĂN</div>
        <div style={{fontSize: hk(200)}}><GradText>{ep.next}?</GradText></div>
      </div>
    </Pop>
  </AbsoluteFill>
);

const OutroPoll: React.FC<{ep: Ep}> = ({ep}) => {
  const t = useT();
  const f = useCurrentFrame();
  const {fps} = useVideoConfig();
  return (
    <AbsoluteFill style={{justifyContent: 'center', alignItems: 'center'}}>
      <Pop at={120} from={2}><div style={{fontFamily: HF, fontWeight: 900, fontSize: hk(84), color: '#fff', textAlign: 'center'}}>TẬP SAU SĂN GÌ?</div></Pop>
      <div style={{display: 'flex', gap: 40, marginTop: 50}}>
        {ep.poll.map((p, i) => {
          const s = spring({frame: f - 124 - i * 4, fps, config: {damping: 12}});
          const c = i ? t.secondary : t.primary;
          return (
            <div key={p} style={{width: 380, padding: '30px 0', borderRadius: 26, border: `5px solid ${c}`, background: rgba(c, 0.15), textAlign: 'center', boxShadow: `0 0 ${30 + 20 * Math.sin(f / 5 + i * 3)}px ${rgba(c, 0.6)}`, transform: `translateY(${(1 - s) * 500}px)`}}>
              <div style={{fontFamily: HF, fontWeight: 900, fontSize: hk(60), color: c}}>{i + 1}</div>
              <div style={{fontFamily: HF, fontWeight: 900, fontSize: hk(90), color: '#fff'}}>{p}</div>
            </div>
          );
        })}
      </div>
      <div style={{marginTop: 40, fontFamily: FONT, fontWeight: 800, fontSize: 40, color: t.highlight, opacity: interpolate(f, [130, 136], [0, 1], clamp)}}>BÌNH LUẬN 1 HOẶC 2 NHÉ!</div>
    </AbsoluteFill>
  );
};

// ================= MAIN =================
// Âm thanh khi có giọng (docs/decisions/2026-12-07-sansale-voice-music.md): nhạc hạ xuống `duck` khi đang đọc (xuống 6 frame trước câu,
// lên lại 12 frame sau), hiệu ứng âm thanh nhỏ đi 3,5 dB, nhạc nhỏ dần 0,8 giây cuối video. Không có giọng và không chọn nhạc thì
// là bài cài sẵn lặp ở BEAT_VOLUME.
const SFX_DUCK = 0.668;
const FADE_OUT = 24;
const BEAT_VOLUME = 0.6; // nền nhạc cài sẵn (trước 0,45): hiệu ứng đã hạ đỉnh nên nền lên được
const BEAT_FRAMES = 480; // beat.wav dài 16 giây, ghép liền được: các vòng nối nhau không giật

export const EpisodeVideo: React.FC<{ep: Ep}> = ({ep}) => {
  const theme = THEMES[ep.theme] ?? THEMES.doNeon;
  const f = useCurrentFrame();
  // Intro (tập 1) chiếm O frame đầu. Mọi mốc từ Hook trở đi tính từ cuối intro; không có intro thì O = 0.
  const beats = introBeats(ep);
  const O = introFrames(ep);
  const g = f - O;
  const zoom = 1 + 0.03 * Math.sin(g / 40) + 0.02 * Math.exp(-((Math.max(0, g) % 15) / 4));
  const V = ep.variants;
  // Mốc từng cảnh: cố định 0–77–180–300 khi không có giọng; có giọng thì mỗi cảnh dài theo audio của nó (`ep.timing`), mọi mốc sau dời theo.
  // Cảnh chèn sau cảnh giá (docs/decisions/2026-12-06-sansale-features.md) nằm giữa cảnh giá và cảnh tiến độ.
  const L = layout(ep);
  const extras = extraScenes(ep);
  const E = L.outroFrom - L.priceEnd;
  const edges = extras.map((x) => x.from);
  // Review: các mốc trong cảnh Đánh giá giãn theo độ dài câu đọc (`rk`), cảnh kết bắt đầu ở `cta`; không giọng thì y hệt trước (118).
  const isReview = ep.series === 'review';
  const rk = (x: number) => (isReview ? Math.round((x * L.verdict) / 118) : x);
  const cta = isReview ? L.verdict : 118;
  const IMP = [5, 22, 38, L.priceFrom + 76, L.priceFrom + 92, L.outroFrom + rk(55), L.outroFrom + cta + 4];
  const s = shake(g, IMP);
  const GLT = [L.productFrom - 5, L.priceFrom - 3, L.priceEnd - 3, ...edges.slice(1).map((x) => x - 3), ...(E ? [L.outroFrom - 3] : []), L.outroFrom + cta];
  const clips = ep.voiceClips ?? [];
  const clipOf = (key: string) => clips.find((c) => c.key === key);
  const timed = (key: string, from: number, to: number, text: string): Win => {
    const c = clipOf(key);
    return {from: c ? Math.min(from, c.from - 1) : from, to, text, at: c?.from, times: c?.times};
  };
  const win = (key: string, from: number, to: number, text: string) => timed(key, O + from, O + to, text);
  const wins: Win[] = [
    ...beats.map((b) => timed(b.key, b.from + 2, b.from + b.frames - 3, ep.intro!.captions[b.key])),
    win('hook', 2, L.hook - 3, ep.captions[0]),
    win('product', L.productFrom + 3, L.priceFrom - 4, ep.captions[1]),
    win('price', L.priceFrom + 4, L.priceEnd - 4, ep.captions[2]),
    ...extras.map((x): Win => win(x.kind === 'feature' ? `f${x.index + 1}` : 'fit', x.from + 4, x.from + x.frames - 4, x.kind === 'feature' ? ep.features![x.index].caption : ep.fit!.caption)),
    win('outro', L.outroFrom + (isReview && clipOf('verdict') ? L.verdict : 0) + 4, L.total - 4, ep.captions[3]), // có câu Đánh giá thì phụ đề kết chỉ hiện ở cảnh kết
  ];
  const fx = ep.fx ?? {transition: 'glitch' as const};
  const cols = [theme.primary, theme.secondary, theme.highlight, theme.bg];
  // 0 → 1 quanh các câu đọc: 1 khi đang đọc.
  const presence = (fr: number) => clips.reduce((m, c) => Math.max(m, Math.min(interpolate(fr, [c.from - 6, c.from], [0, 1], clamp), interpolate(fr, [c.from + c.frames, c.from + c.frames + 12], [1, 0], clamp))), 0);
  // `at` tính từ Hook.
  const sfx = (file: string, at: number, vol = 1) => (
    <Sequence from={O + at} key={`${file}${at}`}>
      <Audio src={staticFile(file)} volume={clips.length ? (fr) => vol * (1 - presence(O + at + fr) * (1 - SFX_DUCK)) : vol} />
    </Sequence>
  );
  const m = ep.music;
  const musicVol = (at: number) => (fr: number) => {
    const base = m ? m.volume : BEAT_VOLUME;
    const level = base + presence(at + fr) * ((m?.duck ?? base) - base);
    return m ? level * interpolate(at + fr, [O + L.total - FADE_OUT, O + L.total], [1, 0], clamp) : level;
  };
  // Bài cài sẵn vào Hook đúng pha như khi không có intro (nhịp khớp cú đập, đỉnh tiếng không chồng lên nhau): vòng đầu bắt đầu trước 0.
  const lead = O % BEAT_FRAMES ? (O % BEAT_FRAMES) - BEAT_FRAMES : 0;
  const cuts = O ? [-5, ...GLT] : GLT; // thêm một chuyển cảnh từ intro sang Hook
  return (
    <T.Provider value={theme}><FX.Provider value={fx}>
      <AbsoluteFill style={headVars(theme.font)}>
        <Background />
        <AbsoluteFill style={{transform: `translate(${s.x}px, ${s.y}px) scale(${zoom})`, filter: fx.chroma ? chroma(g, IMP) : 'none'}}>
          <Sequence from={O} durationInFrames={L.hook}>{V.hook === 'slam' ? <HookSlam ep={ep} /> : V.hook === 'slide' ? <HookSlide ep={ep} /> : V.hook === 'scramble' ? <HookScramble ep={ep} t={theme} fx={fx} /> : <HookDepth ep={ep} t={theme} fx={fx} />}</Sequence>
          <Sequence from={O + L.productFrom} durationInFrames={L.product}>{V.product === 'tilt' ? <ProductTilt ep={ep} /> : V.product === 'specs' ? <ProductSpecs ep={ep} /> : V.product === 'orbit' ? <ProductOrbit ep={ep} t={theme} fx={fx} /> : <ProductBlueprint ep={ep} t={theme} fx={fx} />}</Sequence>
          <Sequence from={O + L.priceFrom} durationInFrames={L.price}>{V.price === 'slot' ? <PriceSlot ep={ep} /> : V.price === 'bars' ? <PriceBars ep={ep} /> : <PriceTag ep={ep} t={theme} fx={fx} after={<SavingsAndStamp ep={ep} top={1070} xpStart={985} xpRise={1.2} />} />}</Sequence>
          {extras.map((x) => (
            <Sequence key={x.from} from={O + x.from} durationInFrames={x.frames}>
              {x.kind === 'feature' ? (ep.feature_mode === 'own_photo'
                  ? <OwnFeatureScene feat={ep.features![x.index]} t={theme} frames={x.frames} index={x.index} />
                  : <FeatureScene ep={ep} feat={ep.features![x.index]} t={theme} frames={x.frames} index={x.index} />) : <FitScene ep={ep} t={theme} frames={x.frames} />}
            </Sequence>
          ))}
          <Sequence from={O + L.outroFrom} durationInFrames={L.outro}>{ep.series === 'review' ? <ReviewVerdict ep={ep} t={theme} fx={fx} at={L.verdict} /> : <Progress ep={ep} />}</Sequence>
        </AbsoluteFill>
        {O > 0 && <Sequence from={0} durationInFrames={O}><Intro ep={ep} t={theme} beats={beats} /></Sequence>}
        <Captions wins={wins} />
        {fx.flare && [38, L.productFrom + 83, L.priceFrom + 76, L.outroFrom + rk(55)].map((a, i) => <Flare key={a} at={O + a} y={[960, 330, 790, 505][i]} color={i % 2 ? theme.secondary : theme.primary} />)}
        {fx.transition === 'glitch' && <Glitch at={cuts.map((x) => O + x)} />}
        {fx.transition === 'stripes' && GLT.map((x) => <StripeWipe key={x} at={O + x + 1} colors={cols} />)}
        {fx.transition === 'stripes' && O > 0 && <IntroStripes t={theme} at={O} />}
        {fx.transition === 'blinds' && cuts.map((x) => <BlindsWipe key={x} at={O + x + 1} colors={[theme.primary, theme.secondary]} />)}
        {fx.transition === 'iris' && cuts.map((x) => <IrisWipe key={x} at={O + x + 1} colors={cols.slice(0, 3)} />)}
        {m && !m.loop
          ? <Sequence from={0} durationInFrames={O + L.total}><Audio src={staticFile(m.file)} volume={musicVol(0)} /></Sequence>
          : new Array(Math.ceil((O + L.total - lead) / BEAT_FRAMES)).fill(0).map((_, k) => (
              <Sequence key={`beat${k}`} from={lead + k * BEAT_FRAMES} durationInFrames={BEAT_FRAMES}><Audio src={staticFile(m?.file ?? 'beat.wav')} volume={m || clips.length ? musicVol(Math.max(0, lead + k * BEAT_FRAMES)) : BEAT_VOLUME} /></Sequence>
            ))}
        {clips.map((c) => <Sequence key={c.key} from={c.from} durationInFrames={c.frames + 3}><Audio src={staticFile(c.file)} /></Sequence>)}
        {[5, 22, 38].map((x) => sfx('boom.wav', x))}
        {introSounds(beats).map((x) => sfx(x.file, x.at - O, x.vol))}
        {cuts.map((x) => sfx('whoosh.wav', x - 4, 0.8))}
        {V.product !== 'specs' ? sfx('ting.wav', L.productFrom + 50) : [40, 50, 60].map((x) => sfx('ting.wav', L.productFrom + x, 0.6))}
        {V.price === 'slot' ? [sfx('ticks.wav', L.priceFrom + 42), sfx('kaching.wav', L.priceFrom + 76)] : [sfx('ticks.wav', L.priceFrom + 10), sfx('kaching.wav', L.priceFrom + 76)]}
        {sfx('boom.wav', L.priceFrom + 92)}
        {extras.map((x) => (x.kind === 'feature'
          ? [sfx('ting.wav', x.from + (ep.feature_mode === 'own_photo' ? OWN_LABEL_AT : 34), 0.6)]
          : ep.fit!.tags.map((_, i) => sfx('click.wav', x.from + 14 + i * 8))))}
        {ep.series === 'review' ? [10, 20, 30].map((x) => sfx('click.wav', L.outroFrom + rk(x))) : [35, 43, 50].map((x) => sfx('click.wav', L.outroFrom + x))}
        {sfx('boom.wav', L.outroFrom + rk(55))}{sfx('kaching.wav', L.outroFrom + rk(57), 0.7)}
        {sfx('ting.wav', L.outroFrom + rk(90))}
        {sfx('boom.wav', L.outroFrom + cta + 4)}
      </AbsoluteFill>
    </FX.Provider></T.Provider>
  );
};
