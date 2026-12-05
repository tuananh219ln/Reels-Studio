import React from 'react';
import {floatY, strike as strikeMotion, countUp, type Rect} from '../motion';
import {color, font, glow, vnd} from '../theme';
import {abs, Photo} from './ui';

/** Product photo with a red shadow, a glowing ring on the floor and a slow vertical float (layer L1). */
export const ProductHero: React.FC<{f: number; r: Rect; file: string | null; label?: string; style?: React.CSSProperties}> = ({
  f, r, file, label = 'SẢN PHẨM', style,
}) => (
  <div style={{...abs(r), ...style}}>
    <div
      style={{
        position: 'absolute', left: '8%', right: '8%', bottom: -r.h * 0.04, height: r.h * 0.14, borderRadius: '50%',
        background: 'radial-gradient(ellipse at center, rgba(245,38,61,0.55) 0%, rgba(245,38,61,0) 70%)',
      }}
    />
    <div style={{position: 'absolute', inset: 0, transform: `translateY(${floatY(f)}px)`, filter: `drop-shadow(0 24px 40px rgba(245,38,61,0.45))`}}>
      <Photo file={file} label={label} />
    </div>
  </div>
);

/** Old price struck through, then the deal price counting down to its value. Centered on `cx`. */
export const PriceTag: React.FC<{
  f: number; cx: number; y: number; from: number; to?: number; strikeAt?: number; countAt?: number; size?: number;
}> = ({f, cx, y, from, to, strikeAt, countAt, size = 120}) => {
  const st = strikeAt === undefined ? null : strikeMotion(f, strikeAt);
  const shown = to === undefined || countAt === undefined ? null : countUp(f, countAt, from, to);
  const base: React.CSSProperties = {position: 'absolute', left: cx - 540, width: 1080, textAlign: 'center', fontFamily: font.family, ...font.price};
  return (
    <>
      <div style={{...base, top: y, fontSize: size * (shown === null ? 1 : 0.8), color: shown === null ? color.text : color.text2, ...(st?.old ?? {})}}>
        <span style={{position: 'relative', display: 'inline-block'}}>
          {vnd(from)}
          {st && (
            <span
              style={{
                position: 'absolute', left: 0, top: '50%', width: `${st.line * 100}%`, height: 8, background: color.red,
                transform: 'rotate(-6deg)', boxShadow: glow(color.red, 12),
              }}
            />
          )}
        </span>
      </div>
      {shown !== null && (
        <div style={{...base, top: y + size * 0.95, fontSize: size, color: color.deal, textShadow: glow(color.deal)}}>{vnd(shown)}</div>
      )}
    </>
  );
};
