// Các kiểu chuyển động bổ sung: hook scramble/depth, product orbit/blueprint, price tag, chuyển cảnh blinds.
import React from 'react';
import {AbsoluteFill, useCurrentFrame, useVideoConfig, interpolate, spring, random, Easing} from 'remotion';
import {FONT, HF, hk} from './font';
import {Theme, rgba} from './themes';
import type {Episode as Ep} from './episodes';
import {Art, bare} from './Art';
import {PointerLine, onPicture} from './Pointer';
import {Rays, Sparks} from './Fx';
import {Caret} from './Glyphs';

const clamp = {extrapolateLeft: 'clamp', extrapolateRight: 'clamp'} as const;
const vnd = (n: number) => n.toLocaleString('vi-VN').replace(/,/g, '.') + 'đ';
const big: React.CSSProperties = {fontFamily: HF, fontWeight: 900, color: '#fff', textAlign: 'center', lineHeight: 1};
type P = {ep: Ep; t: Theme; fx: {rays?: boolean; sparks?: boolean}};

// Chữ gradient: lớp ngoài giữ glow (filter), lớp trong cắt gradient theo chữ.
// KHÔNG gộp filter/transform với background-clip:text trên cùng 1 phần tử — khi render video Chrome sẽ vẽ thành khối màu.
const G: React.FC<{a: string; b: string; children: React.ReactNode}> = ({a, b, children}) => (
  <span style={{display: 'inline-block', filter: `drop-shadow(0 0 24px ${rgba(a, 0.6)})`}}>
    <span style={{display: 'inline-block', backgroundImage: `linear-gradient(100deg, ${a} 15%, ${b} 90%)`, WebkitBackgroundClip: 'text', backgroundClip: 'text', WebkitTextFillColor: 'transparent', color: 'transparent', isolation: 'isolate'}}>{children}</span>
  </span>
);

const Tag: React.FC<{ep: Ep; t: Theme}> = ({ep, t}) => {
  const f = useCurrentFrame();
  return <div style={{position: 'absolute', top: 260, width: '100%', textAlign: 'center', fontFamily: FONT, fontWeight: 800, fontSize: 34, letterSpacing: 10, color: t.primary, opacity: interpolate(f, [0, 8], [0, 1], clamp)}}>{ep.series === 'review' ? 'SĂN DEAL · REVIEW NHANH' : `SĂN SALE BUILD PC · TẬP ${String(ep.tap).padStart(2, '0')}`}</div>;
};

// ---------- HOOK: giải mã chữ kiểu hacker + khung HUD ----------
const SC = 'ABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789#$%&@';
const scramble = (text: string, start: number, f: number, dur = 10) => {
  if (f < start) return '';
  const n = text.length;
  const rev = Math.floor(interpolate(f - start, [0, dur], [0, n], clamp));
  return text.split('').map((c, i) => (i < rev || c === ' ' ? c : SC[Math.floor(random(`${i}-${f}`) * SC.length)])).join('');
};
export const HookScramble: React.FC<P> = ({ep, t}) => {
  const f = useCurrentFrame();
  const k = interpolate(f, [0, 14], [0, 1], {...clamp, easing: Easing.out(Easing.cubic)});
  const W = 940, H = 660, off = (1 - k) * 200;
  const corner = (x: number, y: number, sx: number, sy: number) => (
    <div style={{position: 'absolute', left: x, top: y, width: 70, height: 70, borderLeft: sx > 0 ? `8px solid ${t.primary}` : 'none', borderRight: sx < 0 ? `8px solid ${t.primary}` : 'none', borderTop: sy > 0 ? `8px solid ${t.primary}` : 'none', borderBottom: sy < 0 ? `8px solid ${t.primary}` : 'none', boxShadow: `0 0 20px ${rgba(t.primary, 0.5)}`}} />
  );
  return (
    <AbsoluteFill>
      <Tag ep={ep} t={t} />
      <div style={{position: 'absolute', left: 540 - W / 2, top: 960 - H / 2, width: W, height: H}}>
        {corner(-off, -off, 1, 1)}{corner(W - 70 + off, -off, -1, 1)}{corner(-off, H - 70 + off, 1, -1)}{corner(W - 70 + off, H - 70 + off, -1, -1)}
        <div style={{position: 'absolute', left: 0, right: 0, top: interpolate(f, [0, 70], [0, H]), height: 3, background: rgba(t.secondary, 0.6), boxShadow: `0 0 20px ${t.secondary}`}} />
      </div>
      <AbsoluteFill style={{justifyContent: 'center', alignItems: 'center', gap: 24}}>
        <div style={{...big, fontSize: hk(140), height: 140}}>{scramble(ep.hook[0], 5, f)}</div>
        <div style={{...big, fontSize: hk(96), height: 96, color: t.secondary, letterSpacing: 12}}>{scramble(ep.hook[1], 22, f, 6)}</div>
        <div style={{...big, fontSize: hk(170), height: 175}}><G a={t.primary} b={t.highlight}>{scramble(ep.hook[2], 38, f, 12) || '\u00a0'}</G></div>
      </AbsoluteFill>
    </AbsoluteFill>
  );
};

// ---------- HOOK: chữ bay từ xa + vệt tốc độ ----------
export const HookDepth: React.FC<P> = ({ep, t}) => {
  const f = useCurrentFrame();
  const {fps} = useVideoConfig();
  const line = (txt: string, at: number, size: number, style: React.CSSProperties = {}, gr?: [string, string]) => {
    const p = spring({frame: f - at, fps, config: {damping: 10, stiffness: 120}});
    return <div style={{...big, fontSize: hk(size), transform: `scale(${interpolate(p, [0, 1], [0.05, 1])})`, opacity: f < at ? 0 : Math.min(1, p * 1.5), filter: `blur(${(1 - Math.min(p, 1)) * 18}px)`, ...style}}>{gr ? <G a={gr[0]} b={gr[1]}>{txt}</G> : txt}</div>;
  };
  return (
    <AbsoluteFill>
      {new Array(48).fill(0).map((_, i) => {
        const a = (i / 48) * 360 + random(`da${i}`) * 6;
        const r = (f * 38 + random(`dr${i}`) * 900) % 1100;
        const o = interpolate(f, [0, 6, 55, 70], [0, 0.8, 0.8, 0], clamp);
        return <div key={i} style={{position: 'absolute', left: 540, top: 960, width: 60 + r * 0.25, height: 3, transformOrigin: '0 50%', transform: `rotate(${a}deg) translateX(${r}px)`, background: i % 2 ? t.primary : t.secondary, opacity: o * (r / 1100), boxShadow: `0 0 8px ${i % 2 ? t.primary : t.secondary}`}} />;
      })}
      <Tag ep={ep} t={t} />
      <AbsoluteFill style={{justifyContent: 'center', alignItems: 'center', gap: 22}}>
        {line(ep.hook[0], 5, 140)}
        {line(ep.hook[1], 22, 100, {color: 'rgba(255,255,255,0.8)'})}
        {line(ep.hook[2], 38, 150, {}, [t.primary, t.secondary])}
      </AbsoluteFill>
    </AbsoluteFill>
  );
};

const Typed: React.FC<{ep: Ep; t: Theme; top: number}> = ({ep, t, top}) => {
  const f = useCurrentFrame();
  const plain = ep.brand.replace(/\*/g, '');
  const n = Math.floor(interpolate(f, [15, 45], [0, plain.length], clamp));
  const parts = ep.brand.split('*');
  let used = 0;
  return (
    <div style={{position: 'absolute', top, width: '100%', textAlign: 'center', fontFamily: HF, fontWeight: 900, fontSize: hk(54), letterSpacing: 3}}>
      {parts.map((p, i) => {
        const take = Math.max(0, Math.min(p.length, n - used));
        used += take;
        return <span key={i} style={{color: i % 2 ? t.secondary : '#fff'}}>{p.slice(0, take)}</span>;
      })}
      <Caret color={t.primary} on={f % 10 < 5} />
    </div>
  );
};

// ---------- PRODUCT: thông số bay vòng quanh sản phẩm ----------
export const ProductOrbit: React.FC<P> = ({ep, t, fx}) => {
  const f = useCurrentFrame();
  const {fps} = useVideoConfig();
  const enter = spring({frame: f, fps, config: {damping: 13}});
  const S = 560;
  return (
    <AbsoluteFill>
      {fx.rays && <Rays cx={540} cy={800} color={t.primary} color2={t.secondary} />}
      <svg width={1080} height={1920} style={{position: 'absolute'}}>
        <ellipse cx={540} cy={800} rx={300} ry={190} fill="none" stroke={rgba(t.secondary, 0.5)} strokeWidth={3} strokeDasharray="14 12" strokeDashoffset={-f * 3} />
      </svg>
      {ep.specs.map((s, i) => {
        const a = f * 0.035 + (i * Math.PI * 2) / 3;
        const sin = Math.sin(a);
        const p = spring({frame: f - 30 - i * 8, fps, config: {damping: 12}});
        const c = i % 2 ? t.secondary : t.primary;
        return (
          <div key={i} style={{position: 'absolute', left: 540 + Math.cos(a) * 300, top: 800 + sin * 190, zIndex: sin > 0 ? 3 : 1, transform: `translate(-50%,-50%) scale(${p * (0.75 + 0.3 * (sin + 1) / 2)})`, opacity: (0.55 + 0.45 * (sin + 1) / 2) * Math.min(1, p), whiteSpace: 'nowrap', padding: '14px 24px', borderRadius: 40, background: rgba(t.bg, 0.9), border: `3px solid ${c}`, boxShadow: `0 0 26px ${rgba(c, 0.6)}`, fontFamily: HF, fontWeight: 900, fontSize: hk(32), color: '#fff'}}>{s}</div>
        );
      })}
      <div style={{position: 'absolute', zIndex: 2, left: 540 - S / 2, top: 800 - S / 2 + interpolate(enter, [0, 1], [700, 0]) + Math.sin(f / 14) * 12, width: S, height: S, perspective: 1400}}>
        <div style={bare(ep.photoTransparent, {width: '100%', height: '100%', transform: `rotateY(${Math.sin(f / 22) * 16}deg) rotateZ(${Math.sin(f / 30) * 3}deg)`, borderRadius: 16, overflow: 'hidden', boxShadow: `0 30px 70px rgba(0,0,0,0.8), 0 0 70px ${rgba(t.primary, 0.55)}`})}>
          <Art kind={ep.art} slot={ep.slot} photo={ep.photo} transparent={ep.photoTransparent} accent={t.primary} size={S} />
        </div>
      </div>
      <Typed ep={ep} t={t} top={1330} />
    </AbsoluteFill>
  );
};

// ---------- PRODUCT: bản vẽ kỹ thuật, quét hiện dần + đường đo ----------
export const ProductBlueprint: React.FC<P> = ({ep, t, fx}) => {
  const f = useCurrentFrame();
  const L = 190, T0 = 400, S = 700;
  const rev = interpolate(f, [4, 44], [0, 100], {...clamp, easing: Easing.inOut(Easing.cubic)});
  const dimW = interpolate(f, [48, 62], [0, 1], {...clamp, easing: Easing.out(Easing.cubic)});
  const dimH = interpolate(f, [56, 70], [0, 1], {...clamp, easing: Easing.out(Easing.cubic)});
  const lab = interpolate(f, [62, 72], [0, 1], clamp);
  const gridO = interpolate(f, [0, 10, 50, 70], [0, 0.6, 0.6, 0.18], clamp);
  const spot = ep.point && ep.photoAspect ? onPicture(ep.point, ep.photoAspect, S, S) : null;
  return (
    <AbsoluteFill>
      {fx.rays && <Rays cx={540} cy={750} color={t.primary} color2={t.secondary} />}
      <div style={{position: 'absolute', left: L - 40, top: T0 - 40, width: S + 80, height: S + 80, opacity: gridO, backgroundImage: `linear-gradient(${rgba(t.secondary, 0.5)} 1px, transparent 1px), linear-gradient(90deg, ${rgba(t.secondary, 0.5)} 1px, transparent 1px)`, backgroundSize: '35px 35px', border: `2px solid ${t.secondary}`}} />
      <div style={bare(ep.photoTransparent, {position: 'absolute', left: L, top: T0, width: S, height: S, clipPath: `inset(0 0 ${100 - rev}% 0)`, boxShadow: `0 0 60px ${rgba(t.primary, 0.5)}`})}>
        <Art kind={ep.art} slot={ep.slot} photo={ep.photo} transparent={ep.photoTransparent} accent={t.primary} size={S} />
        <div style={{position: 'absolute', inset: 0, background: `linear-gradient(180deg, transparent ${Math.max(0, rev - 12)}%, ${rgba(t.secondary, 0.45)} ${rev}%)`, mixBlendMode: 'screen'}} />
      </div>
      {rev < 100 && <div style={{position: 'absolute', left: L - 60, width: S + 120, top: T0 + (S * rev) / 100 - 2, height: 4, background: '#fff', boxShadow: `0 0 30px 8px ${t.secondary}`}} />}
      {/* đo ngang */}
      <div style={{position: 'absolute', left: L, top: T0 + S + 40, width: S * dimW, height: 3, background: t.primary}} />
      <div style={{position: 'absolute', left: L, top: T0 + S + 28, width: 3, height: 28, background: t.primary, opacity: dimW}} />
      <div style={{position: 'absolute', left: L + S - 3, top: T0 + S + 28, width: 3, height: 28, background: t.primary, opacity: dimW >= 1 ? 1 : 0}} />
      <div style={{position: 'absolute', left: L, width: S, top: T0 + S + 52, textAlign: 'center', fontFamily: FONT, fontWeight: 800, fontSize: 30, letterSpacing: 6, color: t.primary, opacity: lab}}>{ep.dims?.[0] ?? ''}</div>
      {/* đo dọc */}
      <div style={{position: 'absolute', left: L + S + 40, top: T0, width: 3, height: S * dimH, background: t.primary}} />
      <div style={{position: 'absolute', left: L + S + 60, top: T0 + S / 2, transform: 'rotate(90deg)', transformOrigin: '0 0', fontFamily: FONT, fontWeight: 800, fontSize: 30, letterSpacing: 6, color: t.primary, opacity: lab, whiteSpace: 'nowrap'}}>{ep.dims?.[1] ?? ''}</div>
      {spot && <PointerLine path={[{x: L + S / 2 + spot.x, y: T0 + S / 2 + spot.y}, {x: 330, y: 345}, {x: 110, y: 345}]} progress={interpolate(f, [50, 68], [0, 1], clamp)} color={t.secondary} />}
      {/* nhãn */}
      <div style={{position: 'absolute', left: 120, top: 220, opacity: interpolate(f, [50, 62], [0, 1], clamp), transform: `translateX(${interpolate(f, [50, 62], [-60, 0], clamp)}px)`, borderLeft: `6px solid ${t.secondary}`, paddingLeft: 18}}>
        <div style={{fontFamily: HF, fontWeight: 900, fontSize: hk(52), color: '#fff'}}>{ep.callout.label}</div>
        <div style={{fontFamily: FONT, fontWeight: 600, fontSize: 28, color: 'rgba(255,255,255,0.6)', letterSpacing: 4}}>{ep.callout.sub}</div>
      </div>
      <Typed ep={ep} t={t} top={1260} />
    </AbsoluteFill>
  );
};

// ---------- PRICE: thẻ giá treo đung đưa, lật mặt ra giá deal ----------
export const PriceTag: React.FC<P & {after: React.ReactNode}> = ({ep, t, fx, after}) => {
  const f = useCurrentFrame();
  const {fps} = useVideoConfig();
  const drop = spring({frame: f, fps, config: {damping: 9, stiffness: 90}});
  const swing = 16 * Math.exp(-f / 30) * Math.sin(f / 4.5) + (f >= 46 ? 10 * Math.exp(-(f - 46) / 12) * Math.sin((f - 46) / 3) : 0);
  const flip = interpolate(f, [46, 60], [0, 180], {...clamp, easing: Easing.inOut(Easing.cubic)});
  const strike = interpolate(f, [26, 36], [0, 1], clamp);
  const W = 660, H = 600, top = 330;
  const pct = Math.round((1 - ep.dealPrice / ep.oldPrice) * 100);
  const face: React.CSSProperties = {position: 'absolute', inset: 0, borderRadius: 40, backfaceVisibility: 'hidden', WebkitBackfaceVisibility: 'hidden', display: 'flex', flexDirection: 'column', justifyContent: 'center', alignItems: 'center', gap: 10};
  return (
    <AbsoluteFill>
      <div style={{position: 'absolute', left: 540 - W / 2, top: top + interpolate(drop, [0, 1], [-1100, 0]), width: W, height: H, transformOrigin: '50% -150px', transform: `rotate(${swing}deg)`, perspective: 1600}}>
        <div style={{position: 'absolute', left: W / 2 - 2, top: -150, width: 4, height: 150, background: 'rgba(255,255,255,0.6)'}} />
        <div style={{position: 'absolute', inset: 0, transformStyle: 'preserve-3d', transform: `rotateY(${flip}deg)`}}>
          <div style={{...face, background: 'linear-gradient(160deg, #2a2d33, #14161a)', border: '4px solid rgba(255,255,255,0.3)'}}>
            <div style={{position: 'absolute', top: 30, width: 46, height: 46, borderRadius: '50%', background: t.bg, border: '4px solid rgba(255,255,255,0.4)'}} />
            <div style={{fontFamily: FONT, fontWeight: 700, fontSize: 34, letterSpacing: 8, color: 'rgba(255,255,255,0.6)'}}>GIÁ SÀN KHÁC</div>
            <div style={{position: 'relative', fontFamily: HF, fontWeight: 900, fontSize: hk(84), color: '#fff'}}>
              {vnd(ep.oldPrice)}
              <div style={{position: 'absolute', left: -10, top: '52%', height: 12, width: `${strike * 106}%`, background: t.primary, transform: 'rotate(-6deg)', boxShadow: `0 0 20px ${t.primary}`}} />
            </div>
          </div>
          <div style={{...face, transform: 'rotateY(180deg)', background: `linear-gradient(160deg, ${rgba(t.secondary, 0.25)}, ${rgba(t.primary, 0.25)}), ${t.bg}`, border: `5px solid ${t.secondary}`, boxShadow: `0 0 60px ${rgba(t.secondary, 0.6)}`}}>
            <div style={{position: 'absolute', top: 30, width: 46, height: 46, borderRadius: '50%', background: t.bg, border: `4px solid ${t.secondary}`}} />
            <div style={{fontFamily: FONT, fontWeight: 800, fontSize: 36, letterSpacing: 10, color: t.secondary}}>GIÁ DEAL</div>
            <div style={{fontFamily: HF, fontWeight: 900, fontSize: hk(84)}}><G a={t.secondary} b={t.highlight}>{vnd(ep.dealPrice)}</G></div>
            <div style={{fontFamily: HF, fontWeight: 900, fontSize: hk(54), color: '#fff', background: t.primary, padding: '4px 26px', borderRadius: 14}}>-{pct}%</div>
          </div>
        </div>
      </div>
      {fx.sparks && <Sparks at={76} x={540} y={630} colors={[t.secondary, t.primary, t.highlight]} n={60} />}
      {after}
    </AbsoluteFill>
  );
};

// ---------- CHUYỂN CẢNH: rèm ngang ----------
export const BlindsWipe: React.FC<{at: number; colors: string[]}> = ({at, colors}) => {
  const f = useCurrentFrame();
  const t = f - at;
  if (t < -8 || t > 12) return null;
  const N = 10, h = 1920 / N;
  return (
    <AbsoluteFill style={{pointerEvents: 'none'}}>
      {new Array(N).fill(0).map((_, i) => {
        const d = i * 0.6;
        const inn = interpolate(t, [-8 + d, -1 + d], [0, 1], {...clamp, easing: Easing.out(Easing.cubic)});
        const out = interpolate(t, [1 + d, 7 + d], [0, 1], {...clamp, easing: Easing.in(Easing.cubic)});
        const fromLeft = i % 2 === 0;
        const w = (inn - out) * 1080;
        const left = fromLeft ? out * 1080 : 1080 - inn * 1080;
        const c = colors[i % colors.length];
        return <div key={i} style={{position: 'absolute', top: i * h, height: h + 1, left, width: Math.max(0, w), background: c, boxShadow: `0 0 30px ${c}`}} />;
      })}
    </AbsoluteFill>
  );
};
