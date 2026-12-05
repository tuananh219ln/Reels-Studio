import React from 'react';
import {Composition} from 'remotion';
import {Demo} from './Demo';
import {EpisodeVideo} from './Episode';
import {EPISODES, TEMPLATES, REVIEWS} from './episodes';

export const Root: React.FC = () => (
  <>
    <Composition id="Demo" component={Demo} durationInFrames={450} fps={30} width={1080} height={1920} />
    {[...EPISODES, ...TEMPLATES, ...REVIEWS].map((ep) => (
      <Composition key={ep.id} id={ep.id} component={EpisodeVideo as React.FC<any>} defaultProps={{ep}} durationInFrames={450} fps={30} width={1080} height={1920} />
    ))}
  </>
);
