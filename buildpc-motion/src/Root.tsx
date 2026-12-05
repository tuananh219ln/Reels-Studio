import React from 'react';
import {Composition} from 'remotion';
import {Episode} from './Episode';
import {FPS} from './plan';
import {H, W} from './theme';
import type {Resolved} from './types';

// Props always come from `npm run resolve` (out/resolved.json, passed with --props).
// The length is the narration + the 0.8 s logo tail, so calculateMetadata reads it from the props.
export const Root: React.FC = () => (
  <Composition
    id="Episode"
    component={Episode}
    width={W}
    height={H}
    fps={FPS}
    durationInFrames={FPS}
    defaultProps={{} as Resolved}
    calculateMetadata={({props}) => ({durationInFrames: props.durationInFrames, props})}
  />
);
