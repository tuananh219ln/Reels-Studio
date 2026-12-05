import {createContext, useContext} from 'react';
import type {Plan} from './plan';
import type {Resolved} from './types';

export type Ctx = {ep: Resolved; plan: Plan};
export const EpisodeContext = createContext<Ctx | null>(null);

export const useEpisode = (): Ctx => {
  const c = useContext(EpisodeContext);
  if (!c) throw new Error('EpisodeContext missing');
  return c;
};

/** public/episodes/ep01/<file> */
export const assetPath = (episode: number, file: string) => `episodes/ep${String(episode).padStart(2, '0')}/${file}`;
