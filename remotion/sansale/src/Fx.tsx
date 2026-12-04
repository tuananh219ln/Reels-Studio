// Hiệu ứng "kiểu After Effects" làm bằng code: tia sáng, tia lửa, lens flare, chuyển cảnh shape, tách màu.
import React from 'react';
import {AbsoluteFill, useCurrentFrame, interpolate, random} from 'remotion';
import {rgba} from './themes';

const clamp = {extrapolateLeft: 'clamp', extrapolateRight: 'clamp'} as const;

// Tia sáng thể tích xoay sau sản phẩm
export const Rays: React.FC<{cx: number; cy: number; color: string; color2: string}> = ({cx, cy, color, color2}) => {
  const f = useCurrentFrame();
  const S = 1700;
  const pulse = 0.75 + 0.25 * Math.sin(f / 8);
  return (
    <div style={{position: 'absolute', left: cx - S / 2, top: cy - S / 2, width: S, height: S, opacity: pulse * interpolate(f, [0, 12], [0, 1], clamp),
      WebkitMaskImage: 'radial-gradient(circle, black 8%, transparent 62%)', maskImage: 'radial-gradient(circle, black 8%, transparent 62%)'}}>
      <div style={{position: 'absolute', inset: 0, background: `repeating-conic-gradient(from ${f * 0.8}deg, ${rgba(color, 0.32)} 0deg 5deg, transparent 5deg 17deg)`}} />
      <div style={{position: 'absolute', inset: 0, background: `repeating-conic-gradient(from ${-f * 0.5}deg, ${rgba(color2, 0.18)} 0deg 3deg, transparent 3deg 23deg)`, mixBlendMode: 'screen'}} />
    </div>
  );
};

// Tia lửa bung ra có trọng lực + vệt kéo
export const Sparks: React.FC<{at: number; x: number; y: number; colors: string[]; n?: number; power?: number}> = ({at, x, y, colors, n = 46, power = 1}) => {
  const f = useCurrentFrame();
  const t = f - at;
  if (t < 0 || t > 40) return null;
  return (
    <>
      {new Array(n).fill(0).map((_, i) => {
        const a = random(`sa${at}${i}`) * Math.PI * 2;
        const sp = (14 + random(`ss${at}${i}`) * 26) * power;
        const drag = Math.pow(0.9, t);
        const dist = (sp * (1 - drag)) / 0.1;
        const px = x + Math.cos(a) * dist;
        const py = y + Math.sin(a) * dist + 0.5 * 1.1 * t * t;
        const vx = Math.cos(a) * sp * drag;
        const vy = Math.sin(a) * sp * drag + 1.1 * t;
        const ang = (Math.atan2(vy, vx) * 180) / Math.PI;
        const len = Math.min(90, Math.hypot(vx, vy) * 2.2) + 6;
        const life = 1 - t / (24 + random(`sl${at}${i}`) * 16);
        if (life <= 0) return null;
        const c = colors[i % colors.length];
        return <div key={i} style={{position: 'absolute', left: px, top: py, width: len, height: 5, borderRadius: 3, transformOrigin: '0 50%', transform: `rotate(${ang + 180}deg)`, background: `linear-gradient(90deg, #fff, ${c}, transparent)`, opacity: life, boxShadow: `0 0 12px ${c}`}} />;
      })}
    </>
  );
};

// Lens flare anamorphic quét ngang
export const Flare: React.FC<{at: number; y: number; color: string}> = ({at, y, color}) => {
  const f = useCurrentFrame();
  const t = f - at;
  if (t < 0 || t > 24) return null;
  const o = interpolate(t, [0, 3, 24], [0, 1, 0]);
  const x = interpolate(t, [0, 24], [200, 880]);
  return (
    <AbsoluteFill style={{mixBlendMode: 'screen', pointerEvents: 'none'}}>
      <div style={{position: 'absolute', left: 0, top: y - 4, width: 1080, height: 8, background: `linear-gradient(90deg, transparent, ${rgba(color, 0.9)} ${(x / 1080) * 100}%, transparent)`, opacity: o, filter: 'blur(2px)'}} />
      <div style={{position: 'absolute', left: x - 90, top: y - 90, width: 180, height: 180, borderRadius: '50%', background: `radial-gradient(circle, #fff 0%, ${rgba(color, 0.8)} 25%, transparent 70%)`, opacity: o}} />
      {[0.35, 0.6, 1.3].map((k, i) => {
        const gx = 540 + (540 - x) * k, gy = 960 + (960 - y) * k;
        const r = [60, 110, 40][i];
        return <div key={i} style={{position: 'absolute', left: gx - r, top: gy - r, width: r * 2, height: r * 2, borderRadius: '50%', border: `2px solid ${rgba(color, 0.35)}`, background: rgba(color, 0.08), opacity: o}} />;
      })}
    </AbsoluteFill>
  );
};

// Chuyển cảnh shape layer: các dải chéo nhiều màu quét qua
export const StripeWipe: React.FC<{at: number; colors: string[]}> = ({at, colors}) => {
  const f = useCurrentFrame();
  const t = f - at;
  if (t < -8 || t > 10) return null;
  return (
    <AbsoluteFill style={{overflow: 'hidden', pointerEvents: 'none'}}>
      {colors.map((c, i) => {
        const p = interpolate(t, [-8 + i * 1.5, 10 - (colors.length - i) * 1.5], [-1, 1], clamp);
        return <div key={i} style={{position: 'absolute', top: -600, left: 540 - 900 + p * 2300, width: 1100 - i * 220, height: 3200, transform: 'rotate(25deg)', background: c, boxShadow: `0 0 60px ${c}`}} />;
      })}
    </AbsoluteFill>
  );
};

// Chuyển cảnh mống mắt: vòng tròn nở ra
export const IrisWipe: React.FC<{at: number; colors: string[]}> = ({at, colors}) => {
  const f = useCurrentFrame();
  const t = f - at;
  if (t < -6 || t > 10) return null;
  return (
    <AbsoluteFill style={{pointerEvents: 'none'}}>
      {colors.map((c, i) => {
        const r = interpolate(t, [-6 + i * 2, 4 + i * 2], [0, 1300], clamp);
        const w = interpolate(t, [-6 + i * 2, 4 + i * 2, 10], [0, 260, 0], clamp);
        return <div key={i} style={{position: 'absolute', left: 540 - r, top: 960 - r, width: r * 2, height: r * 2, borderRadius: '50%', border: `${w}px solid ${c}`, boxShadow: `0 0 40px ${c}`}} />;
      })}
    </AbsoluteFill>
  );
};

// Tách màu RGB khi va chạm (chromatic aberration)
export const chroma = (f: number, hits: number[]) => {
  let k = 0;
  for (const h of hits) if (f >= h && f < h + 8) k = Math.max(k, 1 - (f - h) / 8);
  if (k <= 0) return 'none';
  const d = 10 * k;
  return `drop-shadow(${d}px 0 0 rgba(255,0,60,0.7)) drop-shadow(${-d}px 0 0 rgba(0,230,255,0.7))`;
};
