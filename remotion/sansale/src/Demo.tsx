import React from 'react';
import {
  AbsoluteFill, Sequence, Img, Audio, staticFile, useCurrentFrame,
  useVideoConfig, interpolate, spring, random, Easing,
} from 'remotion';
import {Star, Tick, Caret} from './Glyphs';
import {FONT} from './font';

const RED = '#ff2a3d';
const GREEN = '#3dff8a';
const GOLD = '#ffb627';
const clamp = {extrapolateLeft: 'clamp', extrapolateRight: 'clamp'} as const;

// ---------- helpers ----------
const IMPACTS = [5, 22, 38, 256, 272, 355, 422];
const GLITCHES = [72, 177, 297, 418];

const shake = (f: number, hits: number[], amp = 18) => {
  let x = 0, y = 0;
  for (const h of hits) {
    const d = f - h;
    if (d >= 0 && d < 10) {
      const k = amp * (1 - d / 10);
      x += k * Math.sin(d * 2.7 + h);
      y += k * Math.cos(d * 3.1 + h);
    }
  }
  return {x, y};
};

const Pop: React.FC<{at: number; children: React.ReactNode; from?: number; style?: React.CSSProperties}> = ({at, children, from = 2.6, style}) => {
  const f = useCurrentFrame();
  const {fps} = useVideoConfig();
  const s = spring({frame: f - at, fps, config: {damping: 11, stiffness: 180}});
  const sc = interpolate(s, [0, 1], [from, 1]);
  return (
    <div style={{transform: `scale(${sc})`, opacity: f < at ? 0 : interpolate(f - at, [0, 3], [0, 1], clamp), ...style}}>
      {children}
    </div>
  );
};

// ---------- background ----------
const Background: React.FC = () => {
  const f = useCurrentFrame();
  const beat = Math.exp(-((f % 15) / 5));
  const grid = 72;
  return (
    <AbsoluteFill style={{background: '#050505', overflow: 'hidden'}}>
      <AbsoluteFill
        style={{
          backgroundImage: `linear-gradient(rgba(255,255,255,0.07) 1px, transparent 1px), linear-gradient(90deg, rgba(255,255,255,0.07) 1px, transparent 1px)`,
          backgroundSize: `${grid}px ${grid}px`,
          backgroundPosition: `0px ${(f * 1.2) % grid}px`,
        }}
      />
      <AbsoluteFill
        style={{
          background: `radial-gradient(ellipse 90% 45% at 50% 100%, rgba(255,30,50,${0.35 + 0.25 * beat}) 0%, rgba(120,0,10,0.25) 45%, transparent 75%)`,
        }}
      />
      {/* scanning light line */}
      <div style={{position: 'absolute', left: 0, right: 0, top: ((f * 9) % 2400) - 240, height: 3, background: 'rgba(255,60,80,0.35)', boxShadow: '0 0 40px 10px rgba(255,40,60,0.25)'}} />
      {/* particles */}
      {new Array(45).fill(0).map((_, i) => {
        const x = random(`x${i}`) * 1080;
        const speed = 0.8 + random(`s${i}`) * 2.2;
        const y = 1920 - ((random(`y${i}`) * 1920 + f * speed) % 1960);
        const size = 2 + random(`z${i}`) * 5;
        const tw = 0.3 + 0.7 * Math.abs(Math.sin(f / 10 + i));
        return <div key={i} style={{position: 'absolute', left: x + Math.sin(f / 30 + i) * 20, top: y, width: size, height: size, borderRadius: '50%', background: i % 4 === 0 ? '#fff' : RED, opacity: 0.6 * tw, boxShadow: `0 0 ${size * 3}px ${RED}`}} />;
      })}
    </AbsoluteFill>
  );
};

// ---------- glitch transition ----------
const Glitch: React.FC = () => {
  const f = useCurrentFrame();
  const g = GLITCHES.find((h) => f >= h && f < h + 7);
  if (g === undefined) return null;
  const d = f - g;
  return (
    <AbsoluteFill style={{pointerEvents: 'none'}}>
      <AbsoluteFill style={{background: '#fff', opacity: d < 2 ? 0.55 : 0}} />
      {new Array(9).fill(0).map((_, i) => {
        const top = random(`gt${g}${d}${i}`) * 1920;
        const h = 10 + random(`gh${g}${d}${i}`) * 90;
        const off = (random(`go${g}${d}${i}`) - 0.5) * 260;
        return <div key={i} style={{position: 'absolute', top, left: off, width: 1080, height: h, background: i % 2 ? 'rgba(255,40,60,0.55)' : 'rgba(0,240,255,0.4)', mixBlendMode: 'screen'}} />;
      })}
    </AbsoluteFill>
  );
};

// ---------- captions (karaoke) ----------
const CAPS: {from: number; to: number; text: string}[] = [
  {from: 2, to: 74, text: 'Main TUF chỉ 2,7 triệu?'},
  {from: 80, to: 176, text: 'Asus TUF Gaming B760M, socket LGA1700'},
  {from: 184, to: 296, text: 'Sàn khác bán 3,4 triệu, deal này rẻ hơn 700 nghìn'},
  {from: 304, to: 446, text: 'Mở khoá món đầu tiên. Tập sau săn CPU!'},
];
const Captions: React.FC = () => {
  const f = useCurrentFrame();
  const c = CAPS.find((x) => f >= x.from && f < x.to);
  if (!c) return null;
  const words = c.text.split(' ');
  const per = (c.to - c.from - 10) / words.length;
  const inS = interpolate(f - c.from, [0, 6], [30, 0], clamp);
  return (
    <div style={{position: 'absolute', bottom: 210, left: 70, right: 70, textAlign: 'center', transform: `translateY(${inS}px)`, opacity: interpolate(f - c.from, [0, 6], [0, 1], clamp)}}>
      <span style={{background: 'rgba(0,0,0,0.6)', padding: '14px 24px', borderRadius: 18, lineHeight: 1.6, boxDecorationBreak: 'clone', WebkitBoxDecorationBreak: 'clone'}}>
        {words.map((w, i) => {
          const at = c.from + i * per;
          const active = f >= at && f < at + per;
          const done = f >= at;
          return (
            <span key={i} style={{fontFamily: FONT, fontWeight: 800, fontSize: 50, color: active ? GOLD : done ? '#fff' : 'rgba(255,255,255,0.35)', display: 'inline-block', transform: `scale(${active ? 1.12 : 1})`, margin: '0 8px'}}>
              {w}
            </span>
          );
        })}
      </span>
    </div>
  );
};

// ---------- scene 1: hook ----------
const Hook: React.FC = () => {
  const f = useCurrentFrame();
  const big: React.CSSProperties = {fontFamily: FONT, fontWeight: 900, color: '#fff', textAlign: 'center', lineHeight: 1};
  return (
    <AbsoluteFill style={{justifyContent: 'center', alignItems: 'center', gap: 20}}>
      <div style={{position: 'absolute', top: 260, fontFamily: FONT, fontWeight: 800, fontSize: 34, letterSpacing: 10, color: RED, opacity: interpolate(f, [0, 8], [0, 1], clamp)}}>SĂN SALE BUILD PC · TẬP 01</div>
      <Pop at={5}><div style={{...big, fontSize: 150}}>MAIN TUF</div></Pop>
      <Pop at={22}><div style={{...big, fontSize: 110, color: 'rgba(255,255,255,0.8)'}}>CHỈ</div></Pop>
      <Pop at={38} from={3.4}>
        <div style={{...big, fontSize: 180, color: RED, textShadow: `0 0 40px ${RED}, 0 0 90px rgba(255,40,60,0.6)`}}>2,7 TRIỆU?!</div>
      </Pop>
    </AbsoluteFill>
  );
};

// ---------- scene 2: product ----------
const Product: React.FC = () => {
  const f = useCurrentFrame();
  const {fps} = useVideoConfig();
  const enter = spring({frame: f, fps, config: {damping: 14}});
  const rotY = interpolate(f, [0, 105], [-22, 14]);
  const rotX = 8 + Math.sin(f / 20) * 3;
  const floatY = Math.sin(f / 14) * 12;
  const sweep = interpolate(f % 60, [0, 40], [-500, 1300], clamp);
  const line = interpolate(f, [50, 68], [0, 1], clamp);
  const typed = 'ASUS TUF GAMING B760M-PLUS';
  const nType = Math.floor(interpolate(f, [15, 45], [0, typed.length], clamp));
  return (
    <AbsoluteFill>
      {/* ring (moves less: parallax) */}
      <svg width={1080} height={400} style={{position: 'absolute', top: 1050 + floatY * 0.3}}>
        <ellipse cx={540} cy={200} rx={430} ry={95} fill="none" stroke={RED} strokeWidth={5} strokeDasharray="60 26" strokeDashoffset={-f * 6} opacity={0.9} style={{filter: `drop-shadow(0 0 12px ${RED})`}} />
        <ellipse cx={540} cy={200} rx={340} ry={70} fill="none" stroke={RED} strokeWidth={2} strokeDasharray="8 14" strokeDashoffset={f * 4} opacity={0.6} />
      </svg>
      {/* board */}
      <div style={{position: 'absolute', left: 170, top: 380 + interpolate(enter, [0, 1], [900, 0]) + floatY, width: 740, height: 740, perspective: 1600}}>
        <div style={{width: '100%', height: '100%', transform: `rotateY(${rotY}deg) rotateX(${rotX}deg)`, position: 'relative', overflow: 'hidden', borderRadius: 10, boxShadow: `0 40px 80px rgba(0,0,0,0.8), 0 0 60px rgba(255,40,60,0.45)`}}>
          <Img src={staticFile('main.png')} style={{width: '100%', height: '100%'}} />
          {/* light sweep */}
          <div style={{position: 'absolute', top: -200, left: sweep, width: 180, height: 1200, transform: 'rotate(20deg)', background: 'linear-gradient(90deg, transparent, rgba(255,255,255,0.45), transparent)', mixBlendMode: 'overlay'}} />
        </div>
      </div>
      {/* callout to socket */}
      <svg width={1080} height={1920} style={{position: 'absolute', top: 0, left: 0}}>
        <circle cx={520} cy={680 + floatY} r={14 * line} fill={RED} style={{filter: `drop-shadow(0 0 10px ${RED})`}} />
        <polyline points={`520,${680 + floatY} 330,345 110,345`} fill="none" stroke="#fff" strokeWidth={3} strokeDasharray={700} strokeDashoffset={700 * (1 - line)} />
      </svg>
      <div style={{position: 'absolute', left: 120, top: 220, opacity: line, borderLeft: `6px solid ${RED}`, paddingLeft: 18}}>
        <div style={{fontFamily: FONT, fontWeight: 900, fontSize: 52, color: '#fff'}}>INTEL LGA1700</div>
        <div style={{fontFamily: FONT, fontWeight: 600, fontSize: 28, color: 'rgba(255,255,255,0.6)', letterSpacing: 4}}>GEN 12 / 13 / 14</div>
      </div>
      {/* typed title */}
      <div style={{position: 'absolute', top: 1310, width: '100%', textAlign: 'center', fontFamily: FONT, fontWeight: 900, fontSize: 50, color: '#fff', letterSpacing: 3}}>
        {typed.slice(0, nType).split('TUF').reduce<React.ReactNode[]>((acc, part, i, arr) => {
          acc.push(<span key={`p${i}`}>{part}</span>);
          if (i < arr.length - 1) acc.push(<span key={`t${i}`} style={{color: GOLD}}>TUF</span>);
          return acc;
        }, [])}
        <Caret color={RED} on={f % 10 < 5} />
      </div>
    </AbsoluteFill>
  );
};

// ---------- scene 3: price ----------
const Digit: React.FC<{target: number; stopAt: number}> = ({target, stopAt}) => {
  const f = useCurrentFrame();
  const H = 170;
  const spinning = f < stopAt;
  const pos = spinning ? (f * 2.3) % 10 : target;
  const bounce = spinning ? 0 : Math.exp(-(f - stopAt) / 3) * Math.sin((f - stopAt) * 1.5) * 25;
  return (
    <div style={{height: H, overflow: 'hidden', display: 'inline-block', width: 108}}>
      <div style={{transform: `translateY(${-pos * H + bounce}px)`, filter: spinning ? 'blur(3px)' : 'none'}}>
        {new Array(11).fill(0).map((_, i) => (
          <div key={i} style={{height: H, lineHeight: `${H}px`, textAlign: 'center'}}>{i % 10}</div>
        ))}
      </div>
    </div>
  );
};

const Price: React.FC = () => {
  const f = useCurrentFrame();
  const {fps} = useVideoConfig();
  const g = 180; // global offset for easier timing
  const G = f + g;
  const strike = interpolate(G, [208, 218], [0, 1], clamp);
  const fall = interpolate(G, [224, 250], [0, 1], {...clamp, easing: Easing.in(Easing.quad)});
  const priceIn = spring({frame: G - 222, fps, config: {damping: 13}});
  const bar = interpolate(G, [262, 292], [0, 1], {...clamp, easing: Easing.out(Easing.cubic)});
  const digits = [2, 7, 0, 0];
  const burst = G - 256;
  const xp = G - 266;
  return (
    <AbsoluteFill>
      {/* old price */}
      <div style={{position: 'absolute', top: 330, width: '100%', textAlign: 'center', transform: `translateY(${fall * 1300}px) rotate(${fall * -25}deg)`, opacity: 1 - fall}}>
        <div style={{fontFamily: FONT, fontWeight: 700, fontSize: 34, letterSpacing: 8, color: 'rgba(255,255,255,0.6)'}}>GIÁ SÀN KHÁC</div>
        <div style={{position: 'relative', display: 'inline-block', fontFamily: FONT, fontWeight: 900, fontSize: 120, color: '#fff'}}>
          3.400.000đ
          <div style={{position: 'absolute', left: -10, top: '52%', height: 14, width: `${strike * 104}%`, background: RED, transform: 'rotate(-6deg)', boxShadow: `0 0 20px ${RED}`}} />
        </div>
      </div>
      {/* new price slot */}
      <div style={{position: 'absolute', top: 640, width: '100%', textAlign: 'center', transform: `scale(${interpolate(priceIn, [0, 1], [0.3, 1])})`, opacity: G < 222 ? 0 : 1}}>
        <div style={{fontFamily: FONT, fontWeight: 800, fontSize: 38, letterSpacing: 10, color: GREEN}}>GIÁ DEAL</div>
        <div style={{fontFamily: FONT, fontWeight: 900, fontSize: 170, color: GREEN, textShadow: `0 0 40px rgba(61,255,138,0.7)`, display: 'flex', justifyContent: 'center', alignItems: 'center'}}>
          <Digit target={2} stopAt={240 - g} />,<Digit target={7} stopAt={246 - g} />
          <span style={{fontSize: 110, marginLeft: 34}}>TRIỆU</span>
        </div>
      </div>
      {/* burst rings */}
      {burst >= 0 && burst < 25 && [0, 6, 12].map((d) => {
        const t = burst - d;
        if (t < 0) return null;
        return <div key={d} style={{position: 'absolute', left: 540 - t * 30, top: 760 - t * 30, width: t * 60, height: t * 60, borderRadius: '50%', border: `6px solid ${GREEN}`, opacity: 1 - t / 18}} />;
      })}
      {/* savings bar */}
      <div style={{position: 'absolute', top: 1010, left: 120, right: 120, opacity: interpolate(G, [258, 264], [0, 1], clamp)}}>
        <div style={{display: 'flex', justifyContent: 'space-between', fontFamily: FONT, fontWeight: 800, fontSize: 34, color: '#fff', marginBottom: 14}}>
          <span>TIẾT KIỆM</span><span style={{color: GREEN}}>{Math.round(bar * 700).toLocaleString('vi-VN')}.000đ</span>
        </div>
        <div style={{height: 40, borderRadius: 20, background: 'rgba(255,255,255,0.1)', border: '2px solid rgba(255,255,255,0.2)', overflow: 'hidden'}}>
          <div style={{height: '100%', width: `${bar * 100}%`, background: `linear-gradient(90deg, #13a85a, ${GREEN})`, boxShadow: `0 0 30px ${GREEN}`}} />
        </div>
      </div>
      {/* +700K xp popup */}
      {xp >= 0 && xp < 40 && (
        <div style={{position: 'absolute', right: 130, top: 950 - xp * 6, fontFamily: FONT, fontWeight: 900, fontSize: 70, color: GOLD, opacity: interpolate(xp, [0, 5, 30, 40], [0, 1, 1, 0]), textShadow: `0 0 20px ${GOLD}`}}>+700K</div>
      )}
      {/* rarity stamp */}
      <div style={{position: 'absolute', top: 1170, width: '100%', display: 'flex', justifyContent: 'center'}}>
        <Pop at={272 - g} from={3}>
          <div style={{transform: 'rotate(-8deg)', border: `6px solid ${GOLD}`, color: GOLD, padding: '12px 36px', borderRadius: 14, fontFamily: FONT, fontWeight: 900, fontSize: 62, letterSpacing: 6, boxShadow: `0 0 30px rgba(255,182,39,0.6), inset 0 0 20px rgba(255,182,39,0.3)`}}><span style={{display: 'inline-flex', alignItems: 'center', gap: 18}}><Star size={44} color={GOLD} />DEAL HIẾM<Star size={44} color={GOLD} /></span></div>
        </Pop>
      </div>
    </AbsoluteFill>
  );
};

// ---------- scene 4: progress ----------
const SLOTS = ['MAINBOARD', 'CPU', 'GPU', 'RAM', 'SSD', 'PSU', 'COOLER', 'CASE'];
const LockIcon: React.FC<{open?: boolean}> = ({open}) => (
  <svg width={34} height={40} viewBox="0 0 34 40">
    <path d={open ? 'M9 18 V11 a8 8 0 0 1 16 0' : 'M9 18 V11 a8 8 0 0 1 16 0 V18'} fill="none" stroke="#fff" strokeWidth={4} transform={open ? 'translate(-6,-6) rotate(-20 17 18)' : ''} />
    <rect x={3} y={17} width={28} height={21} rx={4} fill="#fff" />
  </svg>
);
const Lock: React.FC<{broken?: number}> = ({broken = -1}) => {
  if (broken >= 0) {
    return (
      <div style={{position: 'absolute', right: 26 - broken * 8, top: 22 - broken * 10 + broken * broken * 1.2, transform: `rotate(${-broken * 20}deg)`, opacity: Math.max(0, 1 - broken / 18)}}><LockIcon open /></div>
    );
  }
  return <div style={{position: 'absolute', right: 26, top: 22, opacity: 0.6}}><LockIcon /></div>;
};

const Progress: React.FC = () => {
  const f = useCurrentFrame();
  const {fps} = useVideoConfig();
  const G = f + 300;
  const unlocked = G >= 355;
  const lockShake = G >= 333 && G < 355 ? Math.sin(G * 3) * (G - 333) * 0.6 : 0;
  const quest = interpolate(G, [368, 392], [0, 1], {...clamp, easing: Easing.out(Easing.cubic)});
  const outro = G >= 418;
  return (
    <AbsoluteFill>
      <div style={{position: 'absolute', top: 230, width: '100%', textAlign: 'center', opacity: interpolate(G, [300, 310], [0, 1], clamp)}}>
        <div style={{fontFamily: FONT, fontWeight: 700, fontSize: 30, letterSpacing: 10, color: 'rgba(255,255,255,0.6)'}}>SĂN SALE BUILD PC</div>
        <div style={{fontFamily: FONT, fontWeight: 900, fontSize: 72, color: '#fff'}}>TIẾN ĐỘ SĂN LINH KIỆN</div>
      </div>
      <div style={{position: 'absolute', top: 430, left: 110, right: 110, display: 'grid', gridTemplateColumns: '1fr 1fr', gap: 26, opacity: outro ? interpolate(G, [418, 426], [1, 0.08], clamp) : 1}}>
        {SLOTS.map((s, i) => {
          const sIn = spring({frame: G - 302 - i * 3, fps, config: {damping: 14}});
          const isMain = i === 0;
          const glow = isMain && unlocked;
          return (
            <div key={s} style={{position: 'relative', height: 150, borderRadius: 20, background: glow ? 'rgba(61,255,138,0.12)' : 'rgba(255,255,255,0.05)', border: `3px solid ${glow ? GREEN : 'rgba(255,255,255,0.15)'}`, boxShadow: glow ? `0 0 ${30 + 15 * Math.sin(G / 4)}px rgba(61,255,138,0.6)` : 'none', transform: `scale(${sIn}) translateX(${isMain ? lockShake : 0}px)`, display: 'flex', alignItems: 'center', padding: '0 26px', gap: 20, overflow: 'visible'}}>
              {glow && <Img src={staticFile('main.png')} style={{width: 100, height: 100, borderRadius: 10}} />}
              <div>
                <div style={{fontFamily: FONT, fontWeight: 800, fontSize: glow ? 32 : 36, color: glow ? '#fff' : 'rgba(255,255,255,0.75)'}}>{glow ? 'TUF B760M' : s}</div>
                {glow && <div style={{fontFamily: FONT, fontWeight: 900, fontSize: 30, color: GREEN}}>2.700.000đ<Tick size={26} color={GREEN} /></div>}
              </div>
              {isMain ? (G < 355 ? <Lock /> : <Lock broken={G - 355} />) : <Lock />}
            </div>
          );
        })}
      </div>
      {/* unlock flash */}
      {G >= 355 && G < 362 && <div style={{position: 'absolute', left: 110, top: 430, width: 420, height: 150, background: GREEN, opacity: 1 - (G - 355) / 7, borderRadius: 20, filter: 'blur(10px)'}} />}
      {/* quest bar */}
      <div style={{position: 'absolute', top: 1200, left: 110, right: 110, opacity: interpolate(G, [364, 370], [0, 1], clamp) * (outro ? 0.08 : 1)}}>
        <div style={{display: 'flex', justifyContent: 'space-between', fontFamily: FONT, fontWeight: 900, fontSize: 40, color: '#fff', marginBottom: 14}}>
          <span>NHIỆM VỤ: BUILD PC</span><span style={{color: GOLD}}>{quest > 0.99 ? 1 : 0}/8</span>
        </div>
        <div style={{height: 34, borderRadius: 17, background: 'rgba(255,255,255,0.1)', overflow: 'hidden', display: 'flex', gap: 4, padding: 4}}>
          {SLOTS.map((_, i) => (
            <div key={i} style={{flex: 1, borderRadius: 12, background: i === 0 ? `linear-gradient(90deg, ${GOLD} ${quest * 100}%, transparent ${quest * 100}%)` : 'rgba(255,255,255,0.08)'}} />
          ))}
        </div>
      </div>
      {/* outro teaser */}
      {outro && (
        <AbsoluteFill style={{justifyContent: 'center', alignItems: 'center'}}>
          <Pop at={422 - 300} from={3}>
            <div style={{textAlign: 'center', fontFamily: FONT, fontWeight: 900, lineHeight: 1.05}}>
              <div style={{fontSize: 80, color: '#fff'}}>TẬP 02 SĂN</div>
              <div style={{fontSize: 200, color: RED, textShadow: `0 0 50px ${RED}`}}>CPU?</div>
            </div>
          </Pop>
        </AbsoluteFill>
      )}
    </AbsoluteFill>
  );
};

// ---------- main ----------
export const Demo: React.FC = () => {
  const f = useCurrentFrame();
  const s = shake(f, IMPACTS);
  const zoom = 1 + 0.03 * Math.sin(f / 40) + 0.02 * Math.exp(-((f % 15) / 4));
  const sfx = (file: string, at: number, vol = 1) => (
    <Sequence from={at} key={`${file}${at}`}><Audio src={staticFile(file)} volume={vol} /></Sequence>
  );
  return (
    <AbsoluteFill>
      <Background />
      <AbsoluteFill style={{transform: `translate(${s.x}px, ${s.y}px) scale(${zoom})`}}>
        <Sequence from={0} durationInFrames={77}><Hook /></Sequence>
        <Sequence from={77} durationInFrames={103}><Product /></Sequence>
        <Sequence from={180} durationInFrames={120}><Price /></Sequence>
        <Sequence from={300} durationInFrames={150}><Progress /></Sequence>
      </AbsoluteFill>
      <Captions />
      <Glitch />
      <Audio src={staticFile('beat.wav')} volume={0.45} />
      {[5, 22, 38].map((t) => sfx('boom.wav', t))}
      {GLITCHES.map((t) => sfx('whoosh.wav', t - 4, 0.8))}
      {sfx('ting.wav', 127)}
      {sfx('ticks.wav', 222)}
      {sfx('ting.wav', 240, 0.6)}
      {sfx('kaching.wav', 256)}
      {sfx('boom.wav', 272)}
      {sfx('click.wav', 335)}{sfx('click.wav', 343)}{sfx('click.wav', 350)}
      {sfx('boom.wav', 355)}{sfx('kaching.wav', 357, 0.7)}
      {sfx('ting.wav', 390)}
      {sfx('boom.wav', 422)}
    </AbsoluteFill>
  );
};
