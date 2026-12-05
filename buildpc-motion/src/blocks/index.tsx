// The ten blocks A-J of the storyboard (spec section 6). Each reads its own timeline from plan.ts with
// useCurrentFrame() (frame 0 = the block's start) and keeps every coordinate inside the safe area.
import React from 'react';
import {useCurrentFrame} from 'remotion';
import {Callout, Chip, Glitch, LogoCard, PartsBoard, Photo, ProgressBar, ScanLine, abs} from '../components/ui';
import {PriceTag, ProductHero} from '../components/product';
import {WireIcon} from '../components/WireIcon';
import {useEpisode} from '../context';
import {
  countUp, easeInOutCubic, holdScale, lerp, morphRect, popIn, prog, slideIn, strike, typeOn, type Rect,
} from '../motion';
import {local} from '../plan';
import {color, font, glow, vnd, W} from '../theme';

export const BOARD: Rect = {x: 64, y: 520, w: 952, h: 820};
export const BOARD_CELL0 = {x: 296, y: 613}; // centre of the MAINBOARD cell, where the tease zooms through
const HERO: Rect = {x: 140, y: 300, w: 800, h: 760};

const center: React.CSSProperties = {position: 'absolute', left: 0, width: W, textAlign: 'center', fontFamily: font.family};
const useB = () => {
  const {ep, plan} = useEpisode();
  return {ep, plan, f: useCurrentFrame(), L: (id: string) => local(plan, id)};
};

export const Hook: React.FC = () => {
  const {f, L} = useB();
  const title = L('hook.title'), parts = L('hook.parts'), type = L('hook.type');
  const t = typeOn('THEO KIỂU SĂN SALE', f, type.at);
  const bits: [number, number][] = [[-380, -260], [380, -300], [-420, 180], [420, 240], [-120, 420], [160, -440]];
  return (
    <>
      {bits.map(([dx, dy], i) => {
        const p = prog(f, parts.at + i * 3, 12, easeInOutCubic);
        return (
          <div
            key={i}
            style={{
              position: 'absolute', left: 540 - 36 + dx * (1 - p), top: 810 - 24 + dy * (1 - p), width: 72, height: 48,
              border: `3px solid ${color.red}`, borderRadius: 8, opacity: p * (1 - prog(f, parts.at + 40, 8)), boxShadow: glow(color.red, 10),
            }}
          />
        );
      })}
      <div style={{...center, top: 1130, fontSize: 110, color: color.text, ...font.title, ...slideIn(f, title.at)}}>BUILD PC</div>
      <div style={{...center, top: 1290, fontSize: 44, color: color.red, ...font.small, textTransform: 'uppercase'}}>
        {t.text}
        {t.cursor && <span>|</span>}
      </div>
    </>
  );
};

export const Problem: React.FC = () => {
  const {f, L} = useB();
  const cart = L('prob.cart'), q = L('prob.q'), st = L('prob.strike'), bd = L('prob.board'), cells = L('prob.cells');
  const cartR: Rect = {x: 720, y: 420, w: 300, h: 300};
  const s = strike(f, st.at);
  const t = prog(f, bd.at, bd.dur, easeInOutCubic);
  const dx = cartR.x + cartR.w / 2 - (BOARD.x + BOARD.w / 2);
  const dy = cartR.y + cartR.h / 2 - (BOARD.y + BOARD.h / 2);
  const words = ['SĂN SALE', 'TÍCH GÓP', 'TỰ RÁP'];
  return (
    <>
      <div style={{...abs(cartR), ...popIn(f, cart.at), opacity: Number(popIn(f, cart.at).opacity) * (1 - t)}}>
        <WireIcon name="cart" size={cartR.w} draw={prog(f, cart.at, 20)} />
      </div>
      <div style={{...center, top: 800, fontSize: 88, color: color.text, ...font.title, ...popIn(f, q.at), ...(f > st.at ? s.old : {}), opacity: Number(popIn(f, q.at).opacity) * (1 - t) * (f > st.at ? 0.6 : 1)}}>
        <span style={{position: 'relative'}}>
          MUA CẢ BỘ?
          <span style={{position: 'absolute', left: 0, top: '52%', width: `${s.line * 100}%`, height: 8, background: color.red, boxShadow: glow(color.red, 12)}} />
        </span>
      </div>
      <div style={{position: 'absolute', inset: 0, opacity: t, transform: `translate(${dx * (1 - t)}px, ${dy * (1 - t)}px) scale(${lerp(0.3, 1, t)})`}}>
        <PartsBoard f={f} r={BOARD} popAt={cells.at} />
      </div>
      <div style={{position: 'absolute', left: 64, width: 952, top: 1390, display: 'flex', justifyContent: 'space-between'}}>
        {words.map((w, i) => (
          <div key={w} style={{...popIn(f, L(`prob.pw${i + 1}`).at), fontFamily: font.family, ...font.label, fontSize: 36, color: i === 1 ? color.text : color.red}}>
            {w}{i < 2 ? '  →' : ''}
          </div>
        ))}
      </div>
    </>
  );
};

export const Series: React.FC = () => {
  const {ep, f, L} = useB();
  const logo = L('ser.logo'), bar = L('ser.bar'), bud = L('ser.budget');
  return (
    <>
      <LogoCard r={{x: 90, y: 330, w: 900, h: 520}} style={popIn(f, logo.at)} />
      <div style={popIn(f, bar.at)}>
        <ProgressBar r={{x: 100, y: 960, w: 880, h: 60}} value={0} total={ep.progress.total} />
      </div>
      <div style={{...center, top: 1110, ...popIn(f, bar.at + 6)}}>
        <Chip tone="red" size={38} text={`NGÂN SÁCH ${vnd(countUp(f, bud.at, 0, ep.budget, bud.dur))}`} />
      </div>
    </>
  );
};

export const Tease: React.FC = () => {
  const {f, L, plan} = useB();
  const len = plan.ends.tease - plan.starts.tease;
  return (
    <>
      <PartsBoard f={f} r={BOARD} popAt={-100} active={0} dim={0.3} activeScale={lerp(1, 1.15, prog(f, L('tea.morph').at, len))} />
      <div style={{...center, top: 1400, ...popIn(f, 6)}}>
        <Chip tone="red" text="MÓN ĐẦU TIÊN: MAINBOARD" />
      </div>
    </>
  );
};

export const Reveal: React.FC = () => {
  const {ep, f, L} = useB();
  const model = L('rev.model');
  const p = ep.product;
  return (
    <>
      <ProductHero f={f} r={HERO} file={p.images.hero} label="CHÍNH DIỆN" style={popIn(f, 0)} />
      <div style={{...center, top: 1130, fontSize: 32, color: color.redDim, ...font.small, ...slideIn(f, model.at - 3, -1)}}>{p.brand}</div>
      <div style={{...center, top: 1190, fontSize: 90, color: color.text, ...font.title, ...slideIn(f, model.at)}}>{p.model}</div>
      <div style={{...center, top: 1320, fontSize: 70, color: color.red, ...font.title, ...slideIn(f, model.at + 4)}}>{p.sub}</div>
    </>
  );
};

export const RefPrice: React.FC = () => {
  const {ep, f, L} = useB();
  const sh = L('ref.shrink'), cards = L('ref.cards'), mg = L('ref.merge');
  const p = ep.product;
  const r = morphRect(f, sh.at, HERO, {x: 290, y: 260, w: 500, h: 440}, sh.dur);
  const m = prog(f, mg.at, mg.dur, easeInOutCubic);
  return (
    <>
      <ProductHero f={f} r={r} file={p.images.hero} label="CHÍNH DIỆN" />
      <div style={{...center, top: 760, fontSize: 30, color: color.text2, ...font.small, ...popIn(f, cards.at - 4)}}>GIÁ THAM KHẢO</div>
      {p.refSources.slice(0, 3).map((s, i) => (
        <div
          key={i}
          style={{
            position: 'absolute', top: 860, left: 64 + i * 324 + (540 - (64 + i * 324 + 152)) * m, width: 304, height: 190, background: color.panel,
            border: `3px solid ${color.panelLine}`, borderRadius: 20, textAlign: 'center', fontFamily: font.family, padding: 20, boxSizing: 'border-box',
            ...popIn(f, cards.at + i * 3), opacity: Number(popIn(f, cards.at + i * 3).opacity) * (1 - m),
          }}
        >
          <div style={{...font.small, fontSize: 22, color: color.text2, letterSpacing: '0.15em'}}>{s.name}</div>
          <div style={{...font.price, fontSize: 38, color: color.text, marginTop: 28}}>{vnd(s.price)}</div>
        </div>
      ))}
      <div style={{...center, top: 940, fontSize: 130, color: color.text, ...font.price, ...popIn(f, mg.at + mg.dur - 4), opacity: m}}>{vnd(p.refPrice)}</div>
    </>
  );
};

export const Deal: React.FC = () => {
  const {ep, f, L} = useB();
  const st = L('deal.strike'), cnt = L('deal.count'), sv = L('deal.save');
  const p = ep.product;
  const saving = Math.round((p.refPrice - p.dealPrice) / 1000);
  return (
    <>
      <ProductHero f={f} r={{x: 340, y: 230, w: 400, h: 300}} file={p.images.hero} label="CHÍNH DIỆN" />
      <PriceTag f={f} cx={540} y={580} from={p.refPrice} to={p.dealPrice} strikeAt={st.at} countAt={cnt.at} size={130} />
      <div style={{...center, top: 900, ...popIn(f, sv.at)}}>
        <Chip tone="deal" size={40} text={`TIẾT KIỆM ${saving}K`} />
      </div>
      <div style={{position: 'absolute', left: 0, width: W, top: 1030, display: 'flex', flexDirection: 'column', alignItems: 'center', gap: 26}}>
        {p.chips.map((c, i) => (
          <div key={c} style={popIn(f, L(`deal.chip${i + 1}`).at)}>
            <Chip tone="deal" text={c} />
          </div>
        ))}
      </div>
    </>
  );
};

const AREA: Rect = {x: 0, y: 160, w: 1080, h: 1360};

export const Specs: React.FC = () => {
  const {ep, f, L} = useB();
  const p = ep.product;
  const cs = p.callouts;
  // The camera moves to each callout in turn: zoom 1.3x toward the zone being described.
  const centres = cs.map((c) => ({x: AREA.x + (c.box[0] + c.box[2] / 2) * AREA.w, y: AREA.y + (c.box[1] + c.box[3] / 2) * AREA.h}));
  const idx = cs.reduce((k, c, i) => (f >= L(`spec.c${i}`).at - 6 ? i : k), -1);
  const prev = centres[Math.max(0, idx - 1)] ?? {x: 540, y: 840};
  const cur = centres[Math.max(0, idx)] ?? {x: 540, y: 840};
  const t = idx < 0 ? 0 : prog(f, L(`spec.c${idx}`).at - 6, 14, easeInOutCubic);
  const o = {x: lerp(idx <= 0 ? 540 : prev.x, cur.x, t), y: lerp(idx <= 0 ? 840 : prev.y, cur.y, t)};
  const scan = L('spec.scan');
  return (
    <div style={{position: 'absolute', inset: 0, transformOrigin: `${o.x}px ${o.y}px`, transform: `scale(${lerp(1.0, 1.3, idx < 0 ? prog(f, 0, 20) : 1)})`}}>
      <div style={{...abs(AREA), transform: `scale(${holdScale(f, 0, 300)})`}}>
        <Photo file={p.images.close} label="CẬN CẢNH" fit="cover" />
      </div>
      <ScanLine f={f} at={scan.at} area={AREA} />
      {cs.map((c, i) => {
        const e = L(`spec.c${i}`);
        const next = cs[i + 1] ? L(`spec.c${i + 1}`).at : e.at + 70;
        return <Callout key={i} f={f} at={e.at} hold={Math.max(10, next - e.at - 18)} area={AREA} box={c.box} label={c.label} sub={c.sub} side={i % 2 ? 'left' : 'right'} />;
      })}
    </div>
  );
};

export const Cons: React.FC = () => {
  const {ep, f, L} = useB();
  const p = ep.product;
  const io = L('con.io'), wifi = L('con.wifi'), gl = L('con.glitch'), st = L('con.strike'), clk = L('con.clock');
  const s = strike(f, st.at);
  const blink = Math.floor(f / 10) % 2 === 0 ? 1 : 0.45;
  return (
    <>
      <div style={{...abs({x: 100, y: 300, w: 880, h: 560}), ...slideIn(f, io.at)}}>
        <Photo file={p.images.io} label="CỤM I/O" />
      </div>
      <Glitch f={f} at={gl.at} strength={1.4} style={{...center, top: 930, ...popIn(f, wifi.at)}}>
        <span style={{position: 'relative', fontSize: 120, color: color.text, ...font.title}}>
          {p.cons[0]?.text ?? 'WI-FI'}
          <span style={{position: 'absolute', left: -10, top: '52%', width: `${s.line * 110}%`, height: 10, background: color.red, boxShadow: glow(color.red, 14)}} />
        </span>
      </Glitch>
      <div style={{...center, top: 1130, fontSize: 90, color: color.deal, textShadow: glow(color.deal), ...font.price, ...popIn(f, clk.at)}}>{vnd(p.dealPrice)}</div>
      <div style={{...center, top: 1280, ...popIn(f, clk.at + 4)}}>
        <Chip tone="red" text="⏱ DEAL CÓ HẠN" style={{opacity: blink}} />
      </div>
    </>
  );
};

export const Outro: React.FC = () => {
  const {ep, f, L} = useB();
  const mo = L('out.morph'), tick = L('out.tick'), bar = L('out.bar'), link = L('out.link'), nxt = L('out.next'), logo = L('out.logo');
  const p = ep.product;
  const cw = (BOARD.w - 24) / 2;
  const board: Rect = {x: 64, y: 420, w: 952, h: 640};
  const ch = (board.h - 72) / 4;
  const r = morphRect(f, mo.at, {x: 240, y: 300, w: 600, h: 560}, {x: board.x, y: board.y, w: cw, h: ch}, mo.dur);
  const done = f >= tick.at;
  const tail = prog(f, logo.at, 8);
  const val = done ? Math.min(ep.progress.done.length + (ep.progress.done.length ? 0 : 1), ep.progress.total) : 0;
  return (
    <>
      <div style={{opacity: 1 - tail}}>
        <PartsBoard f={f} r={board} popAt={-100} done={done ? ['MAINBOARD'] : []} prices={{MAINBOARD: p.dealPrice}} />
        {!done && <ProductHero f={f} r={r} file={p.images.hero} />}
        <div style={popIn(f, bar.at)}>
          <ProgressBar r={{x: 100, y: 1130, w: 880, h: 60}} value={done ? val : 0} total={ep.progress.total} />
        </div>
        <div style={{...center, top: 1240, ...popIn(f, link.at)}}><Chip tone="deal" text="LINK Ở BÌNH LUẬN GHIM" /></div>
        <div style={{...center, top: 1330, fontSize: 60, color: color.text, ...font.title, ...popIn(f, nxt.at)}}>TẬP {String(ep.episode + 1).padStart(2, '0')} SĂN GÌ?</div>
        <div style={{...center, top: 1420, display: 'flex', justifyContent: 'center', gap: 20, ...popIn(f, nxt.at + 4)}}>
          {ep.next.map((n) => <Chip key={n} text={n} size={30} />)}
        </div>
      </div>
      <div style={{position: 'absolute', inset: 0, opacity: tail, transform: `scale(${lerp(0.9, 1, tail)})`}}>
        <LogoCard r={{x: 90, y: 600, w: 900, h: 520}} />
      </div>
    </>
  );
};

export const BLOCKS = {
  hook: Hook, problem: Problem, series: Series, tease: Tease, reveal: Reveal,
  refprice: RefPrice, deal: Deal, specs: Specs, cons: Cons, outro: Outro,
} as const;
