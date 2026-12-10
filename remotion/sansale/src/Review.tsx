// Khuôn REVIEW ĐƠN: thay cảnh tiến độ Build PC bằng cảnh "Đánh giá nhanh" + kết kêu gọi xem link.
// Frame cục bộ: 0 = frame 300 toàn cục. Mốc: tiêu đề 0, ưu điểm 10/20/30, nhược 42, hợp với 50, điểm chốt 55 (=355), kết 118 (=418).
import React from 'react';
import {AbsoluteFill, useCurrentFrame, useVideoConfig, interpolate, spring, Easing} from 'remotion';
import {Theme, rgba} from './themes';
import type {Episode as Ep} from './episodes';
import {FONT, HF, hk} from './font';
import {Sparks} from './Fx';

const clamp = {extrapolateLeft: 'clamp', extrapolateRight: 'clamp'} as const;

const LEVEL_COLOR: Record<string, string> = {'nhẹ': '#ffb627', 'vừa': '#ff8a3d', 'đáng cân nhắc': '#ff4d5e'};

const Row: React.FC<{at: number; icon: 'ok' | 'no'; text: string; t: Theme; level?: string}> = ({at, icon, text, t, level}) => {
  const f = useCurrentFrame();
  const {fps} = useVideoConfig();
  const p = spring({frame: f - at, fps, config: {damping: 13}});
  const c = icon === 'ok' ? t.secondary : '#ff4d5e'; // nhược điểm luôn màu đỏ để không bị hiểu là ưu điểm
  return (
    <div style={{display: 'flex', alignItems: 'center', gap: 22, opacity: f < at ? 0 : 1, transform: `translateX(${(1 - p) * -500}px)`, marginBottom: 18}}>
      <div style={{width: 58, height: 58, flexShrink: 0, borderRadius: 16, background: rgba(c, 0.18), border: `3px solid ${c}`, display: 'flex', alignItems: 'center', justifyContent: 'center', boxShadow: `0 0 18px ${rgba(c, 0.5)}`, transform: `scale(${interpolate(p, [0, 1], [0.3, 1])})`}}>
        <svg width={30} height={30} viewBox="0 0 30 30">
          {icon === 'ok'
            ? <path d="M6 16 L12 22 L24 8" fill="none" stroke={c} strokeWidth={5} strokeLinecap="round" strokeLinejoin="round" />
            : <path d="M8 8 L22 22 M22 8 L8 22" fill="none" stroke={c} strokeWidth={5} strokeLinecap="round" />}
        </svg>
      </div>
      <div style={{fontFamily: FONT, fontWeight: 800, fontSize: 40, color: '#fff'}}>{text}</div>
      {level && <div style={{padding: '4px 16px', borderRadius: 30, border: `3px solid ${LEVEL_COLOR[level] ?? c}`, fontFamily: FONT, fontWeight: 800, fontSize: 26, color: LEVEL_COLOR[level] ?? c, whiteSpace: 'nowrap'}}>{level}</div>}
    </div>
  );
};

const ScoreRing: React.FC<{score: number; at: number; t: Theme}> = ({score, at, t}) => {
  const f = useCurrentFrame();
  const R = 118, C = 2 * Math.PI * R;
  const k = interpolate(f, [at - 22, at], [0, 1], {...clamp, easing: Easing.out(Easing.cubic)});
  const pulse = f >= at ? 1 + 0.06 * Math.exp(-(f - at) / 6) * Math.sin((f - at) * 1.4) : 1;
  return (
    <div style={{position: 'relative', width: 300, height: 300, transform: `scale(${pulse})`}}>
      <svg width={300} height={300} style={{position: 'absolute', transform: 'rotate(-90deg)'}}>
        <defs>
          <linearGradient id="sg" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stopColor={t.primary} /><stop offset="1" stopColor={t.secondary} /></linearGradient>
        </defs>
        <circle cx={150} cy={150} r={R} fill="none" stroke="rgba(255,255,255,0.1)" strokeWidth={22} />
        <circle cx={150} cy={150} r={R} fill="none" stroke="url(#sg)" strokeWidth={22} strokeLinecap="round" strokeDasharray={C} strokeDashoffset={C * (1 - (k * score) / 10)} style={{filter: `drop-shadow(0 0 14px ${rgba(t.secondary, 0.7)})`}} />
      </svg>
      <div style={{position: 'absolute', inset: 0, display: 'flex', flexDirection: 'column', alignItems: 'center', justifyContent: 'center'}}>
        <div style={{fontFamily: HF, fontWeight: 900, fontSize: hk(110), color: '#fff', lineHeight: 1}}>{(k * score).toFixed(1).replace('.', ',')}</div>
        <div style={{fontFamily: FONT, fontWeight: 700, fontSize: 28, color: 'rgba(255,255,255,0.6)', letterSpacing: 4, marginTop: 8}}>/ 10</div>
      </div>
    </div>
  );
};

// `at`: frame cục bộ nơi cảnh kết bắt đầu (cảnh Đánh giá dài bấy nhiêu frame, mặc định 118). Mọi mốc hiện ra của phần đánh giá
// giãn theo at/118 để khớp câu đọc dài hơn; at = 118 thì giữ nguyên như trước.
export const ReviewVerdict: React.FC<{ep: Ep; t: Theme; fx: {sparks?: boolean}; at?: number}> = ({ep, t, fx, at = 118}) => {
  const f = useCurrentFrame();
  const {fps} = useVideoConfig();
  const r = ep.review!;
  const k = at / 118;
  const m = (x: number) => Math.round(x * k);
  const outro = f >= at;
  const dim = outro ? interpolate(f, [at, at + 8], [1, 0.08], clamp) : 1;
  return (
    <AbsoluteFill>
      <div style={{opacity: dim}}>
        <div style={{position: 'absolute', top: 220, width: '100%', textAlign: 'center', opacity: interpolate(f, [0, 8], [0, 1], clamp)}}>
          <div style={{fontFamily: FONT, fontWeight: 700, fontSize: 30, letterSpacing: 10, color: 'rgba(255,255,255,0.6)'}}>REVIEW NHANH</div>
          <div style={{fontFamily: HF, fontWeight: 900, fontSize: hk(76), color: '#fff'}}>ĐÁNG MUA KHÔNG?</div>
        </div>
        <div style={{position: 'absolute', top: 420, left: 90, right: 90}}>
          {r.pros.map((p, i) => <Row key={i} at={m(10 + i * 10)} icon="ok" text={p} t={t} />)}
          {r.cons.map((p, i) => <Row key={`c${i}`} at={m(42 + i * 6)} icon="no" text={p} t={t} level={r.conLevels?.[i]} />)}
        </div>
        <div style={{position: 'absolute', top: 870, left: 90, right: 90, display: 'flex', alignItems: 'center', justifyContent: 'space-between'}}>
          <div>
            <div style={{fontFamily: FONT, fontWeight: 800, fontSize: 30, letterSpacing: 6, color: t.highlight, marginBottom: 16, opacity: interpolate(f, [m(48), m(54)], [0, 1], clamp)}}>DÀNH CHO</div>
            <div style={{display: 'flex', flexDirection: 'column', gap: 14}}>
              {r.fit.map((x, i) => {
                const p = spring({frame: f - m(50 + i * 5), fps, config: {damping: 12}});
                return <div key={x} style={{alignSelf: 'flex-start', padding: '10px 24px', borderRadius: 40, border: `3px solid ${i % 2 ? t.secondary : t.primary}`, background: rgba(i % 2 ? t.secondary : t.primary, 0.14), fontFamily: FONT, fontWeight: 800, fontSize: 34, color: '#fff', transform: `scale(${p})`, opacity: f < m(50 + i * 5) ? 0 : 1}}>{x}</div>;
              })}
            </div>
          </div>
          <div style={{width: 320, display: 'flex', flexDirection: 'column', alignItems: 'center'}}>
            <ScoreRing score={r.score} at={m(55)} t={t} />
            <div style={{fontFamily: FONT, fontWeight: 800, fontSize: 24, letterSpacing: 4, color: 'rgba(255,255,255,0.6)', marginTop: 10, whiteSpace: 'nowrap'}}>ĐIỂM CỦA MÌNH</div>
          </div>
        </div>
        {!!r.notFit?.length && (
          <div style={{position: 'absolute', top: 1215, left: 90}}>
            <div style={{fontFamily: FONT, fontWeight: 800, fontSize: 30, letterSpacing: 6, color: '#ff4d5e', marginBottom: 14, opacity: interpolate(f, [m(60), m(66)], [0, 1], clamp)}}>KHÔNG HỢP VỚI</div>
            <div style={{display: 'flex', flexDirection: 'column', gap: 14}}>
              {r.notFit.map((x, i) => {
                const p = spring({frame: f - m(64 + i * 5), fps, config: {damping: 12}});
                return <div key={x} style={{alignSelf: 'flex-start', padding: '10px 24px', borderRadius: 40, border: '3px solid #ff4d5e', background: rgba('#ff4d5e', 0.14), fontFamily: FONT, fontWeight: 800, fontSize: 34, color: '#fff', transform: `scale(${p})`, opacity: f < m(64 + i * 5) ? 0 : 1}}>{x}</div>;
              })}
            </div>
          </div>
        )}
        {fx.sparks && <Sparks at={m(55)} x={830} y={1020} colors={[t.secondary, t.primary, t.highlight]} n={50} />}
      </div>
      {outro && <OutroCta ep={ep} t={t} at={at} />}
    </AbsoluteFill>
  );
};

export const OutroCta: React.FC<{ep: Ep; t: Theme; at?: number}> = ({ep, t, at = 118}) => {
  const f = useCurrentFrame();
  const {fps} = useVideoConfig();
  const p = spring({frame: f - (at + 2), fps, config: {damping: 11, stiffness: 160}});
  const bob = Math.sin((f - (at + 2)) / 3) * 16;
  return (
    <AbsoluteFill style={{justifyContent: 'center', alignItems: 'center'}}>
      <div style={{transform: `scale(${interpolate(p, [0, 1], [2.6, 1])})`, opacity: Math.min(1, p * 2), textAlign: 'center'}}>
        <div style={{fontFamily: HF, fontWeight: 900, fontSize: hk(84), color: '#fff', lineHeight: 1.05}}>{ep.cta?.[0] ?? 'LINK DEAL'}</div>
        <div style={{fontFamily: HF, fontWeight: 900, fontSize: hk(120), lineHeight: 1.1, color: t.secondary, textShadow: `0 0 40px ${rgba(t.secondary, 0.7)}`}}>{ep.cta?.[1] ?? 'Ở BÌNH LUẬN'}</div>
        <svg width={140} height={140} viewBox="0 0 140 140" style={{marginTop: 30, transform: `translateY(${bob}px)`, filter: `drop-shadow(0 0 18px ${t.highlight})`}}>
          <path d="M70 15 L70 110 M30 72 L70 115 L110 72" fill="none" stroke={t.highlight} strokeWidth={14} strokeLinecap="round" strokeLinejoin="round" />
        </svg>
      </div>
    </AbsoluteFill>
  );
};
