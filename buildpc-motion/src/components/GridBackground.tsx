import React from 'react';
import {AbsoluteFill, random, useCurrentFrame} from 'remotion';
import {color, H, W} from '../theme';
import {FPS} from '../motion';

const DUST = 26;

/** L0: drifting grid, pulsing glow from the bottom, rising dust. Runs for the whole video. */
export const GridBackground: React.FC<{drift?: number; pulse?: boolean}> = ({drift = 12, pulse = true}) => {
  const t = useCurrentFrame() / FPS;
  const d = t * drift * 0.7; // 12 px/s along the diagonal, up and to the right
  const glowA = pulse ? 0.18 + 0.1 * (0.5 + 0.5 * Math.sin((t / 4) * 2 * Math.PI - Math.PI / 2)) : 0.2;
  const line = (c: string) => `linear-gradient(to right, ${c} 1px, transparent 1px), linear-gradient(to bottom, ${c} 1px, transparent 1px)`;
  return (
    <AbsoluteFill style={{background: color.bg}}>
      <AbsoluteFill
        style={{
          backgroundImage: `${line(color.gridMajor)}, ${line(color.gridMinor)}`,
          backgroundSize: '108px 98px, 54px 49px',
          backgroundPosition: `${d}px ${-d}px, ${d}px ${-d}px`,
        }}
      />
      <AbsoluteFill
        style={{background: `radial-gradient(circle 900px at 50% 100%, rgba(245,38,61,${glowA}) 0%, rgba(245,38,61,0) 70%)`}}
      />
      {Array.from({length: DUST}, (_, i) => {
        const speed = 20 + random(`sp${i}`) * 20;
        const y = (((random(`dy${i}`) * H - t * speed) % H) + H) % H;
        const size = 2 + random(`ds${i}`) * 3;
        return (
          <div
            key={i}
            style={{
              position: 'absolute',
              left: random(`dx${i}`) * W,
              top: y,
              width: size,
              height: size,
              borderRadius: size,
              background: i % 3 === 0 ? color.red : '#fff',
              opacity: 0.25 + random(`do${i}`) * 0.3,
            }}
          />
        );
      })}
    </AbsoluteFill>
  );
};
