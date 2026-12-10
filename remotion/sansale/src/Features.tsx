// Đoạn "Tính năng" và cảnh "Hợp với ai" của Build PC (docs/decisions/2026-12-06-sansale-features.md).
// Frame cục bộ: 0 = frame đầu của cảnh (Sequence do Episode.tsx đặt). Mỗi cảnh dài FEATURE_FRAMES / FIT_FRAMES (episodes.ts).
import React from 'react';
import {AbsoluteFill, Img, Loop, OffthreadVideo, staticFile, useCurrentFrame, useVideoConfig, interpolate, spring, Easing} from 'remotion';
import {FONT, HF, hk} from './font';
import {Theme, rgba} from './themes';
import type {Episode as Ep, Feature, FeatureIcon} from './episodes';
import {Art, bare, SOFT_SHADOW} from './Art';
import {PointerLine, onPicture} from './Pointer';

const clamp = {extrapolateLeft: 'clamp', extrapolateRight: 'clamp'} as const;
const vnd = (n: number) => n.toLocaleString('vi-VN').replace(/,/g, '.') + '₫';
const ease = Easing.inOut(Easing.cubic);

// Biểu tượng nhỏ cạnh chữ lớn (nét đơn giản, vẽ bằng SVG để Chrome của worker không cần font ký hiệu).
const ICONS: Record<Exclude<FeatureIcon, 'none'>, React.ReactNode> = {
  wifi: <><path d="M6 24 Q32 -2 58 24" /><path d="M16 34 Q32 18 48 34" /><path d="M25 43 Q32 36 39 43" /><circle cx={32} cy={52} r={3} fill="currentColor" /></>,
  ram: <><rect x={4} y={18} width={56} height={26} rx={3} /><path d="M12 44 V54 M22 44 V54 M32 44 V54 M42 44 V54 M52 44 V54" /><path d="M14 26 H24 M30 26 H40 M46 26 H52" /></>,
  vrm: <><rect x={14} y={14} width={36} height={36} rx={4} /><path d="M22 6 V14 M32 6 V14 M42 6 V14 M22 50 V58 M32 50 V58 M42 50 V58 M6 22 H14 M6 32 H14 M6 42 H14 M50 22 H58 M50 32 H58 M50 42 H58" /></>,
  m2: <><rect x={4} y={22} width={56} height={20} rx={3} /><path d="M52 22 V42" /><rect x={12} y={28} width={10} height={8} /><rect x={26} y={28} width={10} height={8} /></>,
  pcie: <><rect x={4} y={26} width={56} height={12} rx={2} /><path d="M12 26 V38 M20 26 V38 M28 26 V38 M44 26 V38" /></>,
  fan: <><circle cx={32} cy={32} r={26} /><circle cx={32} cy={32} r={4} /><path d="M32 28 Q30 14 38 10 M36 32 Q50 30 54 38 M32 36 Q34 50 26 54 M28 32 Q14 34 10 26" /></>,
  size: <><path d="M8 52 H56 M8 52 V44 M56 52 V44 M8 52 L16 46 M8 52 L16 58 M56 52 L48 46 M56 52 L48 58" /><rect x={16} y={10} width={32} height={28} rx={3} /></>,
  power: <path d="M36 4 L16 36 H30 L26 60 L48 26 H34 Z" />,
};
const Icon: React.FC<{kind: FeatureIcon; color: string; size: number}> = ({kind, color, size}) =>
  kind === 'none' ? null : (
    <svg width={size} height={size} viewBox="0 0 64 64" fill="none" stroke={color} strokeWidth={4} strokeLinecap="round" strokeLinejoin="round" style={{color, flexShrink: 0}}>
      {ICONS[kind]}
    </svg>
  );

// Vùng nhấn trên ảnh: zoom về tâm vùng (z ≈ 60% bề ngang khung), phủ màu nhấn rồi nháy một lần.
const STAGE_W = 900;
export const FeatureScene: React.FC<{ep: Ep; feat: Feature; t: Theme; frames: number; index: number}> = ({ep, feat, t, frames, index}) => {
  const f = useCurrentFrame();
  const {fps} = useVideoConfig();
  const variant = ep.variants.features ?? 'zoom';
  const stageH = variant === 'split' ? 640 : 900;
  const top = variant === 'split' ? 300 : 270;
  const art = <Art kind={ep.art} slot={ep.slot} photo={ep.photo} accent={t.primary} size={variant === 'split' ? 900 : STAGE_W} />;
  const focus = feat.focus;
  // Không có vùng nhấn: ba cảnh liền nhau không được giống hệt nhau, nên chuyển động đổi theo thứ tự (0 lia sang trái, 1 lia sang
  // phải, 2 zoom vào giữa), chậm suốt cả cảnh. `callout` đứng yên, chỉ có lớp phủ.
  const slow = !focus && variant !== 'callout';
  const pan = slow && index % 3 !== 2;
  const zoomTo = variant === 'callout' ? 1 : focus ? Math.min(3, Math.max(1, 0.6 / Math.max(focus.w, 0.05))) : pan ? 1.14 : 1.12;
  const enter = interpolate(f, [0, 12], [0.92, 1], {...clamp, easing: Easing.out(Easing.cubic)});
  const p = slow ? interpolate(f, [0, frames], [0, 1], {...clamp, easing: Easing.inOut(Easing.quad)}) : interpolate(f, [9, 33], [0, 1], {...clamp, easing: ease});
  const z = pan ? enter * zoomTo : enter * (1 + (zoomTo - 1) * p);
  const cx = focus ? focus.x + focus.w / 2 : 0.5;
  const cy = focus ? focus.y + focus.h / 2 : 0.5;
  // Dời để tâm vùng nhấn nằm giữa khung, không để lộ mép ngoài ảnh.
  const W = STAGE_W, H = stageH;
  const reach = W - W * z; // dời tối đa sang trái (âm): mép phải của ảnh chạm mép khung
  const tx = pan ? reach * (index % 3 === 0 ? p : 1 - p) : Math.min(0, Math.max(reach, (W / 2 - cx * W * z) * p));
  const ty = pan ? (H - H * z) / 2 : Math.min(0, Math.max(H - H * z, (H / 2 - cy * H * z) * p));
  const wash = interpolate(f, [24, 36], [0, 0.45], clamp) * (f > 60 && f < 66 ? 0.4 : 1);
  const labelTop = top + stageH + 70;
  const inK = spring({frame: f - 34, fps, config: {damping: 14}});
  const subK = interpolate(f, [39, 51], [0, 1], clamp);
  const out = interpolate(f, [frames - 4, frames], [1, 0], clamp);
  const size = Math.min(feat.star ? 150 : 124, Math.round((1560 / Math.max(feat.label.length, 6)) * (feat.star ? 1.2 : 1)));
  return (
    <AbsoluteFill style={{opacity: out}}>
      <div style={{position: 'absolute', left: (1080 - W) / 2, top, width: W, height: stageH, borderRadius: 36, overflow: 'hidden', border: `5px solid ${rgba(t.primary, 0.9)}`, boxShadow: `0 0 50px ${rgba(t.primary, 0.45)}`, background: '#0c0d10'}}>
        <div style={{position: 'absolute', left: 0, top: 0, width: W, height: variant === 'split' ? 900 : H, transformOrigin: '0 0', transform: `translate(${tx}px, ${ty}px) scale(${z})`}}>
          {art}
          {focus && (
            <div style={{position: 'absolute', left: `${focus.x * 100}%`, top: `${focus.y * 100}%`, width: `${focus.w * 100}%`, height: `${focus.h * 100}%`, background: rgba(t.primary, wash), border: `${3 / z}px solid ${t.primary}`, borderRadius: 8 / z}} />
          )}
        </div>
      </div>
      {focus && (
        <svg width={1080} height={1920} style={{position: 'absolute', left: 0, top: 0}}>
          <circle cx={540} cy={top + stageH / 2} r={interpolate(f, [30, 40], [0, 11], clamp)} fill={t.highlight} />
          <line x1={540} y1={top + stageH / 2} x2={540} y2={top + stageH / 2 + (stageH / 2 + 50) * interpolate(f, [30, 42], [0, 1], clamp)} stroke={t.highlight} strokeWidth={4} />
        </svg>
      )}
      <div style={{position: 'absolute', left: 60, right: 60, top: labelTop, display: 'flex', justifyContent: 'center', alignItems: 'center', gap: 28, opacity: f < 34 ? 0 : 1, transform: `translateY(${(1 - inK) * 40}px)`}}>
        <Icon kind={feat.icon} color={t.secondary} size={size * 0.9} />
        <div style={{fontFamily: HF, fontWeight: 900, fontSize: hk(size), color: '#fff', lineHeight: 1.05, textAlign: 'center', textShadow: `0 0 30px ${rgba(t.primary, 0.7)}`}}>{feat.label}</div>
      </div>
      {feat.sub && (
        <div style={{position: 'absolute', left: 60, right: 60, top: labelTop + size * 1.25, textAlign: 'center', fontFamily: FONT, fontWeight: 800, fontSize: 38, letterSpacing: 8, color: t.highlight, opacity: subK}}>{feat.sub}</div>
      )}
    </AbsoluteFill>
  );
};

// Cảnh tính năng của tập 'own_photo' (docs/decisions/2026-12-07-sansale-scene-photos.md): ảnh riêng hiện trọn, không cắt; không có
// ảnh thì chỉ chữ, to gấp rưỡi, giữa màn. Không lớp phủ, đường chỉ hay biểu tượng.
export const OWN_LABEL_AT = 10; // frame chữ lớn vào, cũng là lúc "ting"
const ZOOM = 1.08;
export const OwnFeatureScene: React.FC<{feat: Feature; t: Theme; frames: number; index: number}> = ({feat, t, frames, index}) => {
  const f = useCurrentFrame();
  const {fps} = useVideoConfig();
  const out = interpolate(f, [frames - 4, frames], [1, 0], clamp);
  const inK = spring({frame: f - OWN_LABEL_AT, fps, config: {damping: 14}});
  const subK = interpolate(f, [OWN_LABEL_AT + 5, OWN_LABEL_AT + 17], [0, 1], clamp);
  const shown = f < OWN_LABEL_AT ? 0 : 1;
  const base = Math.min(feat.star ? 150 : 124, Math.round((1560 / Math.max(feat.label.length, 6)) * (feat.star ? 1.2 : 1)));
  // Chỉ chữ: to gấp rưỡi, được xuống dòng; từ dài nhất vẫn phải vừa bề ngang.
  const longest = Math.max(6, ...feat.label.split(/\s+/).map((word) => word.length));
  const size = feat.photo ? base : Math.min(186, Math.floor(1360 / longest), Math.round(base * 1.5));
  const label = (
    <div style={{fontFamily: HF, fontWeight: 900, fontSize: hk(size), color: '#fff', lineHeight: 1.1, textAlign: 'center', textWrap: 'balance', textShadow: `0 0 30px ${rgba(t.primary, 0.7)}`}}>{feat.label}</div>
  );
  const sub = feat.sub ? (
    <div style={{marginTop: 26, textAlign: 'center', fontFamily: FONT, fontWeight: 800, fontSize: feat.photo ? 38 : 48, letterSpacing: 8, color: t.highlight, opacity: subK}}>{feat.sub}</div>
  ) : null;
  if (!feat.photo) {
    return (
      <AbsoluteFill style={{opacity: out}}>
        <div style={{position: 'absolute', left: 60, right: 60, top: 820, opacity: shown, transform: `translateY(-50%) translateY(${(1 - inK) * 70}px) scale(${interpolate(inK, [0, 1], [0.82, 1])})`}}>
          {label}
          {sub}
        </div>
      </AbsoluteFill>
    );
  }
  const W = STAGE_W, H = 900, top = 270;
  const p = interpolate(f, [0, frames], [0, 1], {...clamp, easing: Easing.inOut(Easing.quad)});
  const enter = interpolate(f, [0, 12], [0.92, 1], {...clamp, easing: Easing.out(Easing.cubic)});
  // Ảnh nằm trong khung nhỏ hơn 1,08 lần nên lia hay zoom cũng không chạm mép: 0 lia sang trái, 1 lia sang phải, 2 zoom vào.
  const room = (W - W / ZOOM) / 2;
  const zooms = index % 3 === 2;
  const x = zooms ? 0 : (index % 3 === 0 ? 1 - 2 * p : 2 * p - 1) * room;
  const scale = enter * (zooms ? 1 + (ZOOM - 1) * p : 1);
  // Điểm chỉ đi theo ảnh khi lia/zoom. Tâm ảnh trên màn: khung bắt đầu sau viền 5 px (PNG trong suốt thì không viền).
  const edge = feat.transparent ? 0 : 5;
  const spot = feat.point && feat.aspect ? onPicture(feat.point, feat.aspect, W / ZOOM, H / ZOOM) : null;
  const drawn = interpolate(f, [OWN_LABEL_AT + 6, OWN_LABEL_AT + 20], [0, 1], clamp);
  return (
    <AbsoluteFill style={{opacity: out}}>
      <div style={bare(feat.transparent, {position: 'absolute', left: (1080 - W) / 2, top, width: W, height: H, borderRadius: 36, overflow: 'hidden', border: `5px solid ${rgba(t.primary, 0.9)}`, boxShadow: `0 0 50px ${rgba(t.primary, 0.45)}`, background: '#0c0d10'})}>
        {feat.transparent && <div style={{position: 'absolute', left: W * 0.15, right: W * 0.15, bottom: 10, height: 70, borderRadius: '50%', background: rgba(t.primary, 0.35), filter: 'blur(34px)'}} />}
        <div style={{position: 'absolute', left: room, right: room, top: (H - H / ZOOM) / 2, bottom: (H - H / ZOOM) / 2, transform: `translateX(${x}px) scale(${scale})`}}>
          {feat.video
            ? <Loop durationInFrames={Math.max(1, Math.round((feat.videoSeconds ?? 3) * fps))}><OffthreadVideo src={staticFile(feat.photo)} muted style={{width: '100%', height: '100%', objectFit: 'contain', display: 'block'}} /></Loop>
            : <Img src={staticFile(feat.photo)} style={{width: '100%', height: '100%', objectFit: 'contain', display: 'block', filter: feat.transparent ? SOFT_SHADOW : undefined}} />}
        </div>
      </div>
      <div style={{position: 'absolute', left: 60, right: 60, top: top + H + 70, opacity: shown, transform: `translateY(${(1 - inK) * 40}px)`}}>
        {label}
        {sub}
      </div>
      {spot && <PointerLine path={[{x: (1080 - W) / 2 + edge + W / 2 + x + scale * spot.x, y: top + edge + H / 2 + scale * spot.y}, {x: 540, y: top + H + 55}]} progress={drawn} color={t.secondary} />}
    </AbsoluteFill>
  );
};

// "Hợp với ai": ảnh nhỏ, các chip hiện lần lượt, dòng giá deal, dòng lưu ý.
export const FitScene: React.FC<{ep: Ep; t: Theme; frames: number}> = ({ep, t, frames}) => {
  const f = useCurrentFrame();
  const {fps} = useVideoConfig();
  const fit = ep.fit!;
  const k = spring({frame: f, fps, config: {damping: 14}});
  const out = interpolate(f, [frames - 4, frames], [1, 0], clamp);
  const lastChip = 14 + 8 * (fit.tags.length - 1);
  const tight = fit.tags.length > 2; // 3 chip cỡ thường dài tới y 1380, đè dòng DEAL (1240): thu chip lại
  return (
    <AbsoluteFill style={{opacity: out}}>
      <div style={bare(ep.photoTransparent, {position: 'absolute', left: 540 - 243, top: 250, width: 486, height: 486, borderRadius: 30, overflow: 'hidden', border: `5px solid ${rgba(t.primary, 0.9)}`, boxShadow: `0 0 40px ${rgba(t.primary, 0.4)}`, transform: `scale(${interpolate(k, [0, 1], [0.8, 1])})`})}>
        <Art kind={ep.art} slot={ep.slot} photo={ep.photo} transparent={ep.photoTransparent} accent={t.primary} size={486} />
      </div>
      <div style={{position: 'absolute', left: 60, right: 60, top: 800, textAlign: 'center', fontFamily: FONT, fontWeight: 800, fontSize: 40, letterSpacing: 8, color: rgba('#ffffff', 0.7)}}>HỢP VỚI</div>
      <div style={{position: 'absolute', left: 60, right: 60, top: 880, display: 'flex', flexDirection: 'column', alignItems: 'center', gap: tight ? 14 : 22}}>
        {fit.tags.map((tag, i) => {
          const s = spring({frame: f - 14 - i * 8, fps, config: {damping: 13}});
          const c = i % 2 ? t.secondary : t.primary;
          return (
            <div key={tag} style={{opacity: f < 14 + i * 8 ? 0 : 1, transform: `translateX(${(1 - s) * 420}px)`, padding: tight ? '4px 40px' : '18px 44px', lineHeight: tight ? 1.25 : undefined, borderRadius: 999, border: `4px solid ${c}`, background: rgba(c, 0.16), fontFamily: HF, fontWeight: 900, fontSize: hk(tight ? 54 : 64), color: '#fff'}}>{tag}</div>
          );
        })}
      </div>
      <div style={{position: 'absolute', left: 0, right: 0, top: 1240, textAlign: 'center', fontFamily: FONT, fontWeight: 800, fontSize: 44, color: '#fff', opacity: interpolate(f, [lastChip + 4, lastChip + 12], [0, 1], clamp)}}>
        <span style={{fontSize: 34, letterSpacing: 6, color: t.highlight, marginRight: 18}}>DEAL</span>
        <span style={{color: t.secondary, fontWeight: 900}}>{vnd(ep.dealPrice)}</span>
      </div>
      {fit.note && (
        <div style={{position: 'absolute', left: 80, right: 80, top: 1330, textAlign: 'center', fontFamily: FONT, fontWeight: 700, fontSize: 34, letterSpacing: 3, color: '#ffb627', opacity: interpolate(f, [lastChip + 10, lastChip + 18], [0, 1], clamp)}}>LƯU Ý: {fit.note}</div>
      )}
    </AbsoluteFill>
  );
};
