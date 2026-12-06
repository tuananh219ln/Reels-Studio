import React from 'react';
import {Composition} from 'remotion';
import {Demo} from './Demo';
import {EpisodeVideo} from './Episode';
import {EPISODES, TEMPLATES, REVIEWS, FEATURE_SAMPLES, extraFrames} from './episodes';
import type {Episode} from './episodes';

export const Root: React.FC = () => (
  <>
    <Composition id="Demo" component={Demo} durationInFrames={450} fps={30} width={1080} height={1920} />
    {[...EPISODES, ...TEMPLATES, ...REVIEWS, ...FEATURE_SAMPLES].map((ep) => (
      <Composition key={ep.id} id={ep.id} component={EpisodeVideo as React.FC<any>} defaultProps={{ep}} durationInFrames={450} fps={30} width={1080} height={1920} calculateMetadata={({props}) => ({durationInFrames: 450 + extraFrames((props as {ep: Episode}).ep)})} />
    ))}
  </>
);
