// Ảnh bìa 9:16 của video Săn Sale (docs/decisions/2026-12-10-sansale-cover-still.md): một khung tĩnh, ảnh sản phẩm lớn,
// dòng hook và giá deal nổi bật, nhãn Review / Build PC. Chữ nằm trong vùng an toàn của Reels / TikTok / Shorts (cách mép
// trên ~250 px, mép dưới ~420 px, hai bên 70 px). Render bằng `remotion still`, không có chuyển động.
import React from 'react';
import {AbsoluteFill, Img, staticFile} from 'remotion';
import {FONT, HF, hk, headVars} from './font';
import {THEMES, rgba} from './themes';
import type {Episode as Ep} from './episodes';
import {Art, SOFT_SHADOW} from './Art';

const vnd = (n: number) => n.toLocaleString('vi-VN').replace(/,/g, '.') + '₫';
const SAFE = {top: 250, bottom: 420, side: 70};

// Chữ gradient: lớp ngoài giữ glow, lớp trong cắt gradient (không gộp, xem Variants.G).
const Grad: React.FC<{a: string; b: string; children: React.ReactNode}> = ({a, b, children}) => (
  <span style={{display: 'inline-block', filter: `drop-shadow(0 0 28px ${rgba(a, 0.6)})`}}>
    <span style={{display: 'inline-block', backgroundImage: `linear-gradient(100deg, ${a} 15%, ${b} 90%)`, WebkitBackgroundClip: 'text', backgroundClip: 'text', WebkitTextFillColor: 'transparent', color: 'transparent', isolation: 'isolate'}}>{children}</span>
  </span>
);

export const Cover: React.FC<{ep: Ep}> = ({ep}) => {
  const t = THEMES[ep.theme] ?? THEMES.doNeon;
  const review = ep.series === 'review';
  const save = ep.oldPrice > ep.dealPrice ? Math.round((1 - ep.dealPrice / ep.oldPrice) * 100) : 0;
  // Linh kiện nhỏ (CPU, RAM, SSD, tản...) trông bé trong khung vuông nên khung to hơn; case, VGA, main vốn đã lớn thì giữ 700.
  const SMALL = ['CPU', 'RAM', 'SSD', 'COOLER', 'PSU'];
  const small = SMALL.includes((ep.slot || '').toUpperCase());
  const size = small ? 840 : 700;
  // Dòng lớn là tên sản phẩm (giá deal và % giảm đã nằm ở dưới); thiếu tên ngắn thì dùng dòng hook như trước.
  const name = (ep.shortName || '').trim().toUpperCase();
  const big = name || ep.hook[2];
  const bigSize = Math.min(150, Math.max(64, Math.floor((150 * 7) / Math.max(big.length, 1))));
  return (
    <AbsoluteFill style={{background: t.bg, overflow: 'hidden', ...headVars(t.font)}}>
      <AbsoluteFill style={{backgroundImage: 'linear-gradient(rgba(255,255,255,0.05) 2px, transparent 2px), linear-gradient(90deg, rgba(255,255,255,0.05) 2px, transparent 2px)', backgroundSize: '72px 72px'}} />
      <AbsoluteFill style={{background: `radial-gradient(ellipse 80% 38% at 50% 52%, ${rgba(t.primary, 0.42)} 0%, ${rgba(t.primary, 0.12)} 55%, transparent 80%)`}} />
      <AbsoluteFill style={{background: `radial-gradient(ellipse 70% 30% at 100% 0%, ${rgba(t.secondary, 0.18)} 0%, transparent 70%)`}} />

      <div style={{position: 'absolute', top: SAFE.top, left: SAFE.side, right: SAFE.side, display: 'flex', justifyContent: 'space-between', alignItems: 'center', fontFamily: FONT, fontWeight: 900}}>
        <div style={{fontSize: 38, letterSpacing: 6, color: t.primary}}>SĂN SALE</div>
        <div style={{fontSize: 36, letterSpacing: 4, color: t.bg, background: t.secondary, padding: '10px 28px', borderRadius: 999}}>{review ? 'REVIEW' : 'BUILD PC'}</div>
      </div>

      <div style={{position: 'absolute', top: SAFE.top + 90, left: SAFE.side, right: SAFE.side, textAlign: 'center', fontFamily: HF, fontWeight: 900, color: '#fff', lineHeight: 1.02}}>
        <div style={{fontSize: hk(104)}}>{ep.hook[0]}</div>
        <div style={{fontSize: hk(bigSize), marginTop: 10}}><Grad a={t.primary} b={t.secondary}>{big}</Grad></div>
      </div>

      <div style={{position: 'absolute', top: small ? 590 : 630, left: (1080 - size) / 2, width: size, height: size, borderRadius: ep.photoTransparent ? 0 : 36, overflow: ep.photoTransparent ? 'visible' : 'hidden', boxShadow: ep.photoTransparent ? 'none' : `0 0 70px ${rgba(t.primary, 0.35)}`}}>
        <Art kind={ep.art} accent={t.primary} size={size} slot={ep.slot} photo={ep.photo} transparent={ep.photoTransparent} />
      </div>

      {save > 0 && (
        <div style={{position: 'absolute', right: SAFE.side - 20, top: 600, background: t.highlight, color: t.bg, borderRadius: 28, padding: '10px 28px 14px', textAlign: 'center', lineHeight: 1, fontFamily: HF, fontWeight: 900, transform: 'rotate(5deg)', boxShadow: `0 0 60px ${rgba(t.highlight, 0.55)}`}}>
          <div style={{fontSize: hk(110)}}>-{save}%</div>
          <div style={{fontFamily: FONT, fontSize: 30, marginTop: 6, textDecoration: 'line-through', opacity: 0.75}}>{vnd(ep.oldPrice)}</div>
        </div>
      )}

      <div style={{position: 'absolute', left: SAFE.side, right: SAFE.side, bottom: SAFE.bottom, display: 'flex', justifyContent: 'center', fontFamily: HF, fontWeight: 900}}>
        <div style={{background: t.secondary, color: t.bg, borderRadius: 32, padding: '18px 48px 22px', textAlign: 'center', boxShadow: `0 0 70px ${rgba(t.secondary, 0.55)}`, transform: 'rotate(-2deg)'}}>
          <div style={{fontFamily: FONT, fontSize: 36, letterSpacing: 5}}>GIÁ DEAL</div>
          <div style={{fontSize: hk(138), lineHeight: 1, whiteSpace: 'nowrap'}}>{vnd(ep.dealPrice)}</div>
        </div>
      </div>
    </AbsoluteFill>
  );
};
export default Cover;
