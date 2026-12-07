// Đường chỉ vào một điểm trên ảnh (docs/decisions/2026-12-07-sansale-pointer.md). Điểm là tỉ lệ 0–1 của chính tấm ảnh;
// ảnh nằm 'contain' trong khung nên phải biết tỉ lệ rộng/cao của nó mới tìm đúng chỗ.
import React from 'react';

export type Point = {x: number; y: number};

// Điểm tính từ TÂM khung (bw x bh) chứa ảnh tỉ lệ `aspect`.
export const onPicture = (point: Point, aspect: number, bw: number, bh: number): Point => {
  const w = aspect > bw / bh ? bw : bh * aspect;
  const h = aspect > bw / bh ? bw / aspect : bh;
  return {x: (point.x - 0.5) * w, y: (point.y - 0.5) * h};
};

// Chấm ở đầu `path[0]`, đường vẽ dần tới các điểm sau; `progress` 0–1.
export const PointerLine: React.FC<{path: Point[]; progress: number; color: string}> = ({path, progress, color}) => (
  <svg width={1080} height={1920} style={{position: 'absolute', top: 0, left: 0}}>
    <circle cx={path[0].x} cy={path[0].y} r={30 * progress} fill="none" stroke={color} strokeWidth={4} opacity={0.75} />
    <circle cx={path[0].x} cy={path[0].y} r={14 * progress} fill={color} style={{filter: `drop-shadow(0 0 10px ${color})`}} />
    <polyline points={path.map((p) => `${p.x},${p.y}`).join(' ')} fill="none" stroke="#fff" strokeWidth={4} pathLength={1} strokeDasharray={1} strokeDashoffset={1 - progress} opacity={progress > 0 ? 1 : 0} style={{filter: 'drop-shadow(0 0 6px rgba(0,0,0,0.9))'}} />
  </svg>
);
