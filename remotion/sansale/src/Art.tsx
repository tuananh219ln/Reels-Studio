import React from 'react';
import {Img, staticFile} from 'remotion';
import {FONT} from './font';
import type {Art as ArtKind} from './episodes';

// Tên linh kiện ghi trên khung trung tính của 'none' (khoá ô → chữ trên hình).
const SLOT_NAME: Record<string, string> = {MAINBOARD: 'MAINBOARD', CPU: 'CPU', RAM: 'RAM', SSD: 'SSD', CASE: 'CASE', GPU: 'VGA', PSU: 'NGUỒN', COOLER: 'TẢN NHIỆT'};

// Minh hoạ linh kiện vẽ bằng SVG (chung chung, không thương hiệu). Có ảnh PNG thật thì thay bằng <Img>.
// 'none' (chưa có hình vẽ cho linh kiện này): khung trung tính ghi tên linh kiện (`slot`), không mượn hình của món khác.
// `photo` (tên file trong public/, ảnh thật của sản phẩm từ kho Shopee) được ưu tiên hơn hình vẽ: ảnh nằm gọn trong khung vuông,
// không cắt, trên nền tối của khung.
export const Art: React.FC<{kind: ArtKind; accent: string; size: number; slot?: string; photo?: string}> = ({kind, accent, size, slot, photo}) => {
  if (photo) {
    return (
      <div style={{width: size, height: size, background: '#0c0d10', display: 'flex', alignItems: 'center', justifyContent: 'center'}}>
        <Img src={staticFile(photo)} style={{width: '100%', height: '100%', objectFit: 'contain', display: 'block'}} />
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
