import React, {useMemo} from 'react';
import {AbsoluteFill, Sequence, useCurrentFrame} from 'remotion';
import {BLOCKS, BOARD, BOARD_CELL0} from './blocks';
import {GridBackground} from './components/GridBackground';
import {WireIcon} from './components/WireIcon';
import {EpisodeContext, useEpisode} from './context';
import {exitBlur, flash, morphRect, prog, shake, zoomThrough} from './motion';
import {buildPlan, local, OVERLAP} from './plan';
import type {BlockId, Resolved} from './types';

// A block leaves by zooming through the point the next one grows from, or else with exitBlur: never a hard cut.
const ZOOM_EXIT: Partial<Record<BlockId, {event: string; origin: {x: number; y: number}}>> = {
  problem: {event: 'ser.zoom', origin: {x: BOARD.x + BOARD.w / 2, y: BOARD.y + BOARD.h / 2}},
  tease: {event: 'rev.zoom', origin: BOARD_CELL0},
};
const SHAKES = ['rev.hero', 'con.glitch'];

const Leaving: React.FC<{id: BlockId; length: number; last: boolean; children: React.ReactNode}> = ({id, length, last, children}) => {
  const f = useCurrentFrame();
  const {plan} = useEpisode();
  if (last) return <>{children}</>;
  const z = ZOOM_EXIT[id];
  if (z) {
    const e = local(plan, z.event);
    const m = zoomThrough(f, e.at, e.dur);
    return (
      <AbsoluteFill style={{opacity: m.opacity, transform: `scale(${m.scale})`, transformOrigin: `${z.origin.x}px ${z.origin.y}px`, filter: m.blur > 0.1 ? `blur(${m.blur}px)` : undefined}}>
        {children}
      </AbsoluteFill>
    );
  }
  return <AbsoluteFill style={exitBlur(f, length - OVERLAP)}>{children}</AbsoluteFill>;
};

/** The mainboard outline that starts at the centre, shrinks to the left (morph) and hands over to the board. */
const Persist: React.FC<{ep: Resolved; plan: ReturnType<typeof buildPlan>}> = ({ep, plan}) => {
  const f = useCurrentFrame();
  const draw = plan.byId['hook.draw']!, mo = plan.byId['prob.morph']!, bd = plan.byId['prob.board']!;
  const r = morphRect(f, mo.at, {x: 290, y: 560, w: 500, h: 500}, {x: 64, y: 420, w: 300, h: 300}, mo.dur);
  const fade = exitBlur(f, bd.at);
  if (f > bd.at + 8 || ep.blocks.length === 0) return null;
  return (
    <div style={{position: 'absolute', left: r.x, top: r.y, width: r.w, height: r.h, ...fade}}>
      <WireIcon name="mainboard" size={r.w} draw={prog(f, draw.at, draw.dur)} />
    </div>
  );
};

export const Episode: React.FC<Resolved> = (ep) => {
  const plan = useMemo(() => buildPlan(ep), [ep]);
  const f = useCurrentFrame();
  const sh = SHAKES.reduce((acc, id) => {
    const e = plan.byId[id];
    const s = e ? shake(f, e.at) : {x: 0, y: 0};
    return {x: acc.x + s.x, y: acc.y + s.y};
  }, {x: 0, y: 0});
  const flashAt = [plan.byId['rev.hero']?.at, plan.byId['deal.count'] ? plan.byId['deal.count'].at + plan.byId['deal.count'].dur : undefined];
  const fl = Math.max(0, ...flashAt.map((a) => (a === undefined ? 0 : flash(f, a))));
  return (
    <EpisodeContext.Provider value={{ep, plan}}>
      <AbsoluteFill>
        <GridBackground />
        <AbsoluteFill style={{transform: `translate(${sh.x}px, ${sh.y}px)`}}>
          <Persist ep={ep} plan={plan} />
          {ep.blocks.map((b, i) => {
            const Block = BLOCKS[b.id];
            const start = plan.starts[b.id];
            const length = plan.ends[b.id] - start;
            return (
              <Sequence key={b.id} from={start} durationInFrames={length} layout="none">
                <Leaving id={b.id} length={length} last={i === ep.blocks.length - 1}>
                  <Block />
                </Leaving>
              </Sequence>
            );
          })}
        </AbsoluteFill>
        {fl > 0 && <AbsoluteFill style={{background: '#fff', opacity: fl}} />}
      </AbsoluteFill>
    </EpisodeContext.Provider>
  );
};
