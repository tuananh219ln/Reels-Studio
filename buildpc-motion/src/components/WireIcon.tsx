import React from 'react';
import {color} from '../theme';

// Each shape is a path with pathLength 100 so one dashoffset draws it. Coordinates are in a 100x100 box.
const SHAPES: Record<string, string[]> = {
  mainboard: [
    'M8 8H92V92H8Z', 'M22 22H48V48H22Z', 'M62 14V58', 'M70 14V58', 'M78 14V58', 'M16 78H64', 'M16 66H40',
    'M70 72H84V84H70Z',
  ],
  cart: ['M6 14H20L30 62H78L88 28H24', 'M36 62L32 74H80', 'M31 80a5 5 0 1 0 10 0a5 5 0 1 0 -10 0', 'M67 80a5 5 0 1 0 10 0a5 5 0 1 0 -10 0'],
  cpu: ['M24 24H76V76H24Z', 'M38 38H62V62H38Z', 'M34 8V24M50 8V24M66 8V24', 'M34 76V92M50 76V92M66 76V92', 'M8 34H24M8 50H24M8 66H24', 'M76 34H92M76 50H92M76 66H92'],
  gpu: ['M6 30H94V70H6Z', 'M20 50a12 12 0 1 0 24 0a12 12 0 1 0 -24 0', 'M56 50a12 12 0 1 0 24 0a12 12 0 1 0 -24 0', 'M6 78H60', 'M10 30V22H30'],
  ram: ['M6 34H94V66H6Z', 'M16 42H30V58H16Z', 'M38 42H52V58H38Z', 'M60 42H74V58H60Z', 'M10 72V80M20 72V80M30 72V80M40 72V80M50 72V80M60 72V80M70 72V80M80 72V80'],
  ssd: ['M20 10H80V90H20Z', 'M30 22H70', 'M30 32H70', 'M34 62H66V78H34Z', 'M50 44a4 4 0 1 0 0.1 0'],
  psu: ['M10 24H90V76H10Z', 'M32 50a18 18 0 1 0 36 0a18 18 0 1 0 -36 0', 'M50 32V68M32 50H68', 'M78 34H84M78 44H84'],
  cooler: ['M14 50a36 36 0 1 0 72 0a36 36 0 1 0 -72 0', 'M42 50a8 8 0 1 0 16 0a8 8 0 1 0 -16 0', 'M50 42Q50 20 66 22', 'M58 50Q80 50 78 66', 'M50 58Q50 80 34 78', 'M42 50Q20 50 22 34'],
  case: ['M24 6H76V94H24Z', 'M34 18H66', 'M34 26H66', 'M38 66a12 12 0 1 0 24 0a12 12 0 1 0 -24 0', 'M44 84H56'],
};

/** Red 3 px outline shape. `draw` runs 0 -> 1 (the drawStroke motion). */
export const WireIcon: React.FC<{name: string; draw?: number; size: number; stroke?: string; opacity?: number}> = ({
  name,
  draw = 1,
  size,
  stroke = color.red,
  opacity = 1,
}) => (
  <svg width={size} height={size} viewBox="0 0 100 100" fill="none" style={{opacity, overflow: 'visible'}}>
    {(SHAPES[name] ?? SHAPES.mainboard!).map((d, i) => (
      <path
        key={i}
        d={d}
        pathLength={100}
        stroke={stroke}
        strokeWidth={3}
        strokeLinecap="round"
        strokeLinejoin="round"
        vectorEffect="non-scaling-stroke"
        strokeDasharray={100}
        strokeDashoffset={100 * (1 - Math.min(1, Math.max(0, draw)))}
        style={{filter: `drop-shadow(0 0 6px ${stroke})`}}
      />
    ))}
  </svg>
);
