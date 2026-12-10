import React from 'react';
import {Composition, Still} from 'remotion';
import {Cover} from './Cover';
import {Demo} from './Demo';
import {EpisodeVideo} from './Episode';
import {EPISODES, TEMPLATES, REVIEWS, FEATURE_SAMPLES, totalFrames} from './episodes';
import type {Episode} from './episodes';

export const Root: React.FC = () => (
  <>
    <Composition id="Demo" component={Demo} durationInFrames={450} fps={30} width={1080} height={1920} />
    {[...EPISODES, ...TEMPLATES, ...REVIEWS].map((ep) => (
      <Still key={`Cover-${ep.id}`} id={`Cover-${ep.id}`} component={Cover as React.FC<any>} defaultProps={{ep}} width={1080} height={1920} />
    ))}
    {[...EPISODES, ...TEMPLATES, ...REVIEWS, ...FEATURE_SAMPLES].map((ep) => (
      <Composition key={ep.id} id={ep.id} component={EpisodeVideo as React.FC<any>} defaultProps={{ep}} durationInFrames={450} fps={30} width={1080} height={1920} calculateMetadata={({props}) => ({durationInFrames: totalFrames((props as {ep: Episode}).ep)})} />
    ))}
  </>
);
