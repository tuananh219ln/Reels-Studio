import React from 'react';
import {Img, staticFile} from 'remotion';
import {assetPath, useEpisode} from '../context';
import {borderPulse, glitch, highlight, popIn, prog, type Rect} from '../motion';
import {color, font, glow, PART_ICON, PARTS, vnd} from '../theme';
import {WireIcon} from './WireIcon';

export const abs = (r: Rect): React.CSSProperties => ({position: 'absolute', left: r.x, top: r.y, width: r.w, height: r.h});

/** Product photo, or a labelled box while the file is not supplied yet (never an empty hole). */
export const Photo: React.FC<{file: string | null; label: string; fit?: 'contain' | 'cover'; style?: React.CSSProperties}> = ({
  file,
  label,
  fit = 'contain',
  style,
}) => {
  const {ep} = useEpisode();
  if (file) return <Img src={staticFile(assetPath(ep.episode, file))} style={{width: '100%', height: '100%', objectFit: fit, ...style}} />;
  return (
    <div
      style={{
        width: '100%', height: '100%', border: `3px dashed ${color.redDim}`, borderRadius: 24, display: 'flex',
        alignItems: 'center', justifyContent: 'center', color: color.text2, fontFamily: font.family, ...font.small, fontSize: 28, ...style,
      }}
    >
      ẢNH {label}
    </div>
  );
};

export const Chip: React.FC<{text: string; tone?: 'red' | 'deal' | 'neutral'; size?: number; style?: React.CSSProperties}> = ({
  text,
  tone = 'neutral',
  size = 32,
  style,
}) => {
  const c = tone === 'red' ? color.red : tone === 'deal' ? color.deal : color.text;
  return (
    <div
      style={{
        display: 'inline-block', padding: `${size * 0.3}px ${size * 0.8}px`, borderRadius: 999, border: `3px solid ${c}`, color: c,
        fontFamily: font.family, ...font.label, fontSize: size, whiteSpace: 'nowrap',
        boxShadow: tone === 'deal' ? glow(color.deal) : undefined, background: 'rgba(5,0,0,0.6)', ...style,
      }}
    >
      {text}
    </div>
  );
};

/** HUD frame: four corner brackets. */
export const Corners: React.FC<{r: Rect; len?: number; stroke?: string}> = ({r, len = 40, stroke = color.red}) => {
  const b = `4px solid ${stroke}`;
  const base: React.CSSProperties = {position: 'absolute', width: len, height: len};
  return (
    <div style={abs(r)}>
      <div style={{...base, left: 0, top: 0, borderLeft: b, borderTop: b}} />
      <div style={{...base, right: 0, top: 0, borderRight: b, borderTop: b}} />
      <div style={{...base, left: 0, bottom: 0, borderLeft: b, borderBottom: b}} />
      <div style={{...base, right: 0, bottom: 0, borderRight: b, borderBottom: b}} />
    </div>
  );
};

export const LogoCard: React.FC<{r: Rect; style?: React.CSSProperties}> = ({r, style}) => {
  const {ep} = useEpisode();
  const ch = ep.channel;
  return (
    <div style={{...abs(r), ...style}}>
      <Corners r={{x: 0, y: 0, w: r.w, h: r.h}} />
      <div style={{position: 'absolute', inset: 0, display: 'flex', flexDirection: 'column', alignItems: 'center', justifyContent: 'center', gap: 18}}>
        {ch.logo ? (
          <Img src={staticFile(ch.logo)} style={{height: r.h * 0.4, objectFit: 'contain'}} />
        ) : (
          <div style={{fontFamily: font.family, ...font.title, fontSize: 96, color: color.red, textShadow: glow(color.red)}}>{ch.name}</div>
        )}
        <div style={{fontFamily: font.family, ...font.title, fontSize: 52, color: color.text}}>SĂN SALE BUILD PC</div>
        <div style={{fontFamily: font.family, ...font.small, fontSize: 26, color: color.redDim}}>
          EPISODE {String(ep.episode).padStart(2, '0')}
        </div>
      </div>
    </div>
  );
};

export const ProgressBar: React.FC<{r: Rect; value: number; total?: number}> = ({r, value, total = 8}) => (
  <div style={abs(r)}>
    <div style={{display: 'flex', justifyContent: 'space-between', fontFamily: font.family, ...font.small, fontSize: 22, color: color.text2}}>
      <span>TIẾN ĐỘ BUILD PC</span>
      <span style={{color: color.text}}>{Math.round(value)}/{total}</span>
    </div>
    <div style={{marginTop: 14, height: 14, borderRadius: 14, background: 'rgba(255,255,255,0.12)', overflow: 'hidden'}}>
      <div style={{width: `${(value / total) * 100}%`, height: '100%', background: color.red, boxShadow: glow(color.red, 12)}} />
    </div>
  </div>
);

export type BoardProps = {
  f: number;
  r: Rect;
  popAt: number; // first cell pops in here, the others 3 frames apart
  active?: number; // index lit red and blinking
  dim?: number; // opacity of the other cells when one is active
  done?: string[];
  prices?: Record<string, number>;
  activeScale?: number;
};

/** 8 cells, 2 x 4, each with its icon, name and a lock. */
export const PartsBoard: React.FC<BoardProps> = ({f, r, popAt, active, dim = 1, done = [], prices = {}, activeScale = 1}) => {
  const gap = 24;
  const cw = (r.w - gap) / 2;
  const ch = (r.h - gap * 3) / 4;
  return (
    <div style={abs(r)}>
      {PARTS.map((name, i) => {
        const isActive = active === i;
        const isDone = done.includes(name);
        const pop = popIn(f, popAt + i * 3);
        const ring = isActive ? color.red : isDone ? color.deal : color.panelLine;
        return (
          <div
            key={name}
            style={{
              position: 'absolute', left: (i % 2) * (cw + gap), top: Math.floor(i / 2) * (ch + gap), width: cw, height: ch,
              background: color.panel, border: `3px solid ${ring}`, borderRadius: 20, display: 'flex', alignItems: 'center', gap: 22,
              padding: '0 26px', boxSizing: 'border-box', opacity: Number(pop.opacity) * (active !== undefined && !isActive ? dim : 1) * (isActive ? 0.6 + 0.4 * borderPulse(f) : 1),
              transform: `${pop.transform} scale(${isActive ? activeScale : 1})`, zIndex: isActive ? 2 : 1,
              boxShadow: isActive ? glow(color.red, 30) : undefined,
            }}
          >
            <WireIcon name={PART_ICON[name] ?? 'cpu'} size={ch * 0.55} stroke={isDone ? color.deal : color.red} />
            <div style={{fontFamily: font.family, ...font.label, fontSize: 32, color: color.text, lineHeight: 1.15}}>
              {name}
              {isDone && prices[name] !== undefined && (
                <div style={{...font.price, fontSize: 26, color: color.deal}}>✓ {vnd(prices[name]!)}</div>
              )}
            </div>
          </div>
        );
      })}
    </div>
  );
};

export const ScanLine: React.FC<{f: number; at: number; area: Rect; dur?: number}> = ({f, at, area, dur = 18}) => {
  const t = prog(f, at, dur);
  if (t <= 0 || t >= 1) return null;
  return (
    <div
      style={{
        position: 'absolute', left: area.x, width: area.w, top: area.y + t * area.h, height: 4, background: color.red,
        boxShadow: `0 0 40px 10px ${color.red}`,
      }}
    />
  );
};

/** Red zone over a part of the photo, a leader line drawn after it, and a two-line label. */
export const Callout: React.FC<{f: number; at: number; hold: number; area: Rect; box: [number, number, number, number]; label: string; sub: string; side?: 'left' | 'right'}> = ({
  f, at, hold, area, box, label, sub, side = 'right',
}) => {
  const z: Rect = {x: area.x + box[0] * area.w, y: area.y + box[1] * area.h, w: box[2] * area.w, h: box[3] * area.h};
  const a = highlight(f, at, hold);
  if (a <= 0) return null;
  const lx = side === 'right' ? area.x + area.w - 40 : area.x + 40;
  const ly = Math.min(Math.max(z.y + z.h + 90, area.y + 60), area.y + area.h - 120);
  const draw = prog(f, at + 10, 8);
  const ex = z.x + z.w / 2;
  const ey = z.y + z.h;
  return (
    <>
      <div style={{...abs(z), background: `rgba(245,38,61,${0.35 * a})`, border: `3px solid ${color.red}`, opacity: a, borderRadius: 12}} />
      <svg style={{position: 'absolute', left: 0, top: 0, width: 1080, height: 1920, overflow: 'visible', opacity: a}}>
        <line x1={ex} y1={ey} x2={ex + (lx - ex) * draw} y2={ey + (ly - ey) * draw} stroke={color.red} strokeWidth={3} />
      </svg>
      <div
        style={{
          position: 'absolute', top: ly - 36, ...(side === 'right' ? {right: 1080 - lx} : {left: lx}), textAlign: side === 'right' ? 'right' : 'left',
          opacity: a, ...popIn(f, at + 18), transformOrigin: side === 'right' ? 'right center' : 'left center',
        }}
      >
        <div style={{fontFamily: font.family, ...font.label, fontSize: 36, color: color.text, textShadow: '0 2px 12px #000'}}>{label}</div>
        <div style={{fontFamily: font.family, ...font.label, fontSize: 30, color: color.red, textShadow: '0 2px 12px #000'}}>{sub}</div>
      </div>
    </>
  );
};

/** RGB-split shake for a few frames over whatever it wraps. */
export const Glitch: React.FC<{f: number; at: number; strength?: number; children: React.ReactNode; style?: React.CSSProperties}> = ({
  f, at, strength = 1, children, style,
}) => {
  const g = glitch(f, at, strength);
  return (
    <div
      style={{
        ...style,
        transform: g.on ? `translateX(${g.dx}px) skewX(${g.skew}deg)` : undefined,
        filter: g.on ? `drop-shadow(${g.dx * 0.6}px 0 0 rgba(255,0,60,0.9)) drop-shadow(${-g.dx * 0.6}px 0 0 rgba(0,255,255,0.8))` : undefined,
      }}
    >
      {children}
    </div>
  );
};
