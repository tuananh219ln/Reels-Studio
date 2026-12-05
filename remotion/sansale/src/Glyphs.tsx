import React from 'react';

// ---------- ký hiệu vẽ bằng SVG/CSS (KHÔNG dùng ký tự ★ ✓ ▌: image worker không có font chứa chúng → hiện ô vuông) ----------
export const Star: React.FC<{size: number; color: string}> = ({size, color}) => (
  <svg width={size} height={size} viewBox="0 0 24 24" aria-hidden="true" style={{display: 'inline-block', verticalAlign: 'middle'}}>
    <path d="M12 2.5 L14.9 8.6 L21.5 9.4 L16.6 14 L17.9 20.6 L12 17.3 L6.1 20.6 L7.4 14 L2.5 9.4 L9.1 8.6 Z" fill={color} />
  </svg>
);
export const Tick: React.FC<{size: number; color: string}> = ({size, color}) => (
  <svg width={size} height={size} viewBox="0 0 24 24" aria-hidden="true" style={{display: 'inline-block', verticalAlign: 'middle', marginLeft: 6}}>
    <path d="M4 12.5 L9.5 18 L20 6" fill="none" stroke={color} strokeWidth={3.5} strokeLinecap="round" strokeLinejoin="round" />
  </svg>
);
export const Caret: React.FC<{color: string; on: boolean}> = ({color, on}) => (
  <span style={{display: 'inline-block', width: '0.45em', height: '0.95em', marginLeft: 6, verticalAlign: '-0.12em', background: color, opacity: on ? 1 : 0}} />
);
