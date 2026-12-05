// npx tsx scripts/resolve-cues.ts episodes/ep01 [--estimate]
// Reads episodes/<ep>/episode.json + words.json, writes out/resolved.json (the Remotion props)
// and out/sfx_cues.json (what mix.py lays under the video).
import {mkdirSync, readFileSync, writeFileSync} from 'node:fs';
import {join} from 'node:path';
import {buildPlan} from '../src/plan';
import {sfxCues} from '../src/sfx';
import type {EpisodeInput, WordsFile} from '../src/types';
import {resolveEpisode} from './resolve-lib';

const args = process.argv.slice(2);
const dir = args.find((a) => !a.startsWith('--'));
if (!dir) {
  console.error('usage: tsx scripts/resolve-cues.ts <episode dir> [--estimate]');
  process.exit(2);
}
const read = <T>(f: string): T => JSON.parse(readFileSync(join(dir, f), 'utf8')) as T;

const ep = read<EpisodeInput>('episode.json');
const voice = read<WordsFile>(ep.voice);
try {
  const resolved = resolveEpisode(ep, voice, {estimate: args.includes('--estimate')});
  const cues = sfxCues(buildPlan(resolved));
  mkdirSync('out', {recursive: true});
  writeFileSync('out/resolved.json', JSON.stringify(resolved, null, 2));
  writeFileSync('out/sfx_cues.json', JSON.stringify({duration: resolved.durationInFrames / resolved.fps, cues}, null, 2));
  console.log(`${resolved.durationInFrames} frames (${(resolved.durationInFrames / resolved.fps).toFixed(1)} s), ${cues.length} sound cues`);
} catch (e) {
  console.error((e as Error).message);
  process.exit(1);
}
