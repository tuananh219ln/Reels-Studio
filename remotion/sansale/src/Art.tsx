import React from 'react';
import {Img, staticFile} from 'remotion';
import {FONT} from './font';
import type {Art as ArtKind} from './episodes';

// Tên linh kiện ghi trên khung trung tính của 'none' (khoá ô → chữ trên hình).
const SLOT_NAME: Record<string, string> = {MAINBOARD: 'MAINBOARD', CPU: 'CPU', RAM: 'RAM', SSD: 'SSD', CASE: 'CASE', GPU: 'VGA', PSU: 'NGUỒN', COOLER: 'TẢN NHIỆT'};

// PNG trong suốt đặt thẳng lên nền: bóng đổ mềm thay cho khung chữ nhật.
export const SOFT_SHADOW = 'drop-shadow(0 34px 30px rgba(0,0,0,0.65))';
export const bare = (transparent: boolean | undefined, style: React.CSSProperties): React.CSSProperties =>
  transparent ? {...style, boxShadow: 'none', border: 'none', background: 'transparent', overflow: 'visible'} : style;

// Minh hoạ linh kiện vẽ bằng SVG (chung chung, không thương hiệu). Có ảnh PNG thật thì thay bằng <Img>.
// 'none' (chưa có hình vẽ cho linh kiện này): khung trung tính ghi tên linh kiện (`slot`), không mượn hình của món khác.
// `photo` (tên file trong public/, ảnh thật của sản phẩm từ kho Shopee) được ưu tiên hơn hình vẽ: ảnh nằm gọn trong khung vuông,
// không cắt, trên nền tối của khung.
export const Art: React.FC<{kind: ArtKind; accent: string; size: number; slot?: string; photo?: string; transparent?: boolean}> = ({kind, accent, size, slot, photo, transparent}) => {
  if (photo) {
    return (
      <div style={{width: size, height: size, background: transparent ? 'transparent' : '#0c0d10', display: 'flex', alignItems: 'center', justifyContent: 'center'}}>
        <Img src={staticFile(photo)} style={{width: '100%', height: '100%', objectFit: 'contain', display: 'block', filter: transparent ? SOFT_SHADOW : undefined}} />
      </div>
    );
  }
  if (kind === 'none') {
    const name = SLOT_NAME[slot ?? ''] ?? (slot ?? '').toUpperCase();
    return (
      <svg width={size} height={size} viewBox="0 0 400 400" style={{display: 'block'}}>
        <rect x={0} y={0} width={400} height={400} fill="#0c0d10" />
        <rect x={40} y={40} width={320} height={320} rx={24} fill="none" stroke={accent} strokeWidth={4} strokeDasharray="18 12" opacity={0.7} />
        <text x={200} y={name.length > 6 ? 212 : 224} textAnchor="middle" fontFamily={FONT} fontWeight={900} fontSize={name.length > 6 ? 56 : 88} fill={accent}>{name}</text>
      </svg>
    );
  }
  if (kind === 'main') return <Img src={staticFile('main.png')} style={{width: size, height: size, display: 'block'}} />;
  const common = {width: size, height: size, viewBox: '0 0 400 400', style: {display: 'block'}};
  if (kind === 'cpu') {
    return (
      <svg {...common}>
        <defs>
          <linearGradient id="ihs" x1="0" y1="0" x2="1" y2="1">
            <stop offset="0" stopColor="#e8ecf2" /><stop offset="0.5" stopColor="#9aa3ad" /><stop offset="1" stopColor="#d4d9df" />
          </linearGradient>
        </defs>
        <rect x={0} y={0} width={400} height={400} fill="#0c0d10" />
        <rect x={40} y={40} width={320} height={320} rx={14} fill="#1c3a2a" stroke="#2e5a40" strokeWidth={4} />
        {new Array(18).fill(0).map((_, i) => (
          <g key={i}>
            <rect x={56 + i * 16} y={46} width={6} height={10} fill="#d4a63a" />
            <rect x={56 + i * 16} y={344} width={6} height={10} fill="#d4a63a" />
          </g>
        ))}
        <rect x={80} y={70} width={240} height={260} rx={18} fill="url(#ihs)" />
        <rect x={80} y={70} width={240} height={260} rx={18} fill="none" stroke={accent} strokeWidth={3} opacity={0.6} />
        <text x={200} y={190} textAnchor="middle" fontFamily={FONT} fontWeight={900} fontSize={54} fill="#5d6570">CORE</text>
        <text x={200} y={240} textAnchor="middle" fontFamily={FONT} fontWeight={800} fontSize={34} fill="#6d7580">i5 · 6C/12T</text>
        <path d="M92 318 L112 318 L92 298 Z" fill="#6d7580" />
      </svg>
    );
  }
  if (kind === 'ram') {
    return (
      <svg {...common}>
        <rect x={0} y={0} width={400} height={400} fill="#0c0d10" />
        {[0, 1].map((k) => (
          <g key={k} transform={`translate(${k * 22}, ${100 + k * 110}) rotate(-8 200 60)`}>
            <rect x={20} y={20} width={340} height={22} rx={6} fill={accent} opacity={0.9} />
            <rect x={20} y={38} width={340} height={70} rx={4} fill="#22252b" stroke="#3a3f47" strokeWidth={3} />
            <path d="M30 60 L120 60 L140 80 L350 80" stroke="#4a5059" strokeWidth={4} fill="none" />
            <text x={190} y={100} textAnchor="middle" fontFamily={FONT} fontWeight={900} fontSize={18} fill="#8a919b">DDR4 · 8GB · 3200</text>
            {new Array(30).fill(0).map((_, i) => <rect key={i} x={28 + i * 11} y={108} width={6} height={12} fill="#d4a63a" />)}
          </g>
        ))}
      </svg>
    );
  }
  if (kind === 'keyboard') {
    // Bàn phím 75% (16 đơn vị ngang, 6 hàng) + núm xoay. Vẽ chung chung, không logo.
    const U = 21;
    const rows: number[][] = [
      [1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1],
      [1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 2, 1],
      [1.5, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1.5, 1],
      [1.75, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 2.25, 1],
      [2.25, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1.75, 1, 1],
      [1.25, 1.25, 1.25, 6.25, 1, 1, 1, 1, 1, 1],
    ];
    const keys: React.ReactNode[] = [];
    rows.forEach((row, r) => {
      let x = 0;
      row.forEach((w, i) => {
        const isAccent = (r === 0 && i === 0) || (r === 3 && w === 2.25) || (r === 5 && w === 6.25);
        const isArrow = (r === 4 && i === 12) || (r === 5 && i >= 7);
        const top = isAccent ? accent : isArrow ? '#4a4f5a' : '#363a44';
        const kx = 12 + x * U, ky = 12 + r * U;
        keys.push(
          <g key={`${r}-${i}`}>
            <rect x={kx + 1} y={ky + 3} width={w * U - 3} height={U - 3} rx={3} fill="#15171b" />
            <rect x={kx + 1} y={ky + 1} width={w * U - 3} height={U - 4} rx={3} fill={top} />
            <rect x={kx + 3} y={ky + 2} width={w * U - 7} height={U - 9} rx={2} fill="rgba(255,255,255,0.06)" />
          </g>,
        );
        x += w;
      });
    });
    return (
      <svg {...common}>
        <defs>
          <linearGradient id="kbglow" x1="0" x2="1"><stop offset="0" stopColor={accent} /><stop offset="0.5" stopColor="#ffffff" stopOpacity="0.6" /><stop offset="1" stopColor={accent} /></linearGradient>
        </defs>
        <rect x={0} y={0} width={400} height={400} fill="#0c0d10" />
        <g transform="translate(200 205) rotate(-9) translate(-183 -78)">
          <rect x={-4} y={150} width={374} height={10} rx={5} fill="url(#kbglow)" opacity={0.55} style={{filter: 'blur(6px)'}} />
          <rect x={0} y={0} width={366} height={152} rx={12} fill="#1e2026" stroke="#2f333b" strokeWidth={3} />
          {keys}
          <circle cx={12 + 15 * U - 2 + 10} cy={12 + U / 2} r={9} fill="#5a606b" stroke={accent} strokeWidth={2} />
          <circle cx={12 + 15 * U - 2 + 10} cy={12 + U / 2} r={4} fill="#2a2d34" />
        </g>
      </svg>
    );
  }
  // ssd
  return (
    <svg {...common}>
      <rect x={0} y={0} width={400} height={400} fill="#0c0d10" />
      <g transform="rotate(-20 200 200)">
        <rect x={30} y={160} width={340} height={80} rx={6} fill="#14171c" stroke="#2c323a" strokeWidth={3} />
        <rect x={80} y={172} width={70} height={56} rx={3} fill="#2a2e35" />
        <rect x={160} y={172} width={70} height={56} rx={3} fill="#2a2e35" />
        <rect x={240} y={172} width={50} height={56} rx={3} fill="#2a2e35" />
        <rect x={60} y={166} width={250} height={68} rx={4} fill="none" stroke={accent} strokeWidth={2} opacity={0.7} />
        <text x={185} y={207} textAnchor="middle" fontFamily={FONT} fontWeight={900} fontSize={22} fill={accent}>NVMe 1TB</text>
        {new Array(12).fill(0).map((_, i) => <rect key={i} x={32} y={168 + i * 6} width={14} height={3} fill="#d4a63a" />)}
        <circle cx={355} cy={200} r={10} fill="none" stroke="#5a616b" strokeWidth={3} />
      </g>
    </svg>
  );
};
