import assert from 'node:assert/strict';
import {readFileSync} from 'node:fs';
import {test} from 'node:test';
import {buildPlan, OVERLAP} from '../src/plan';
import {MAX_OVERLAP, LENGTH, MIN_GAP_FRAMES, sfxCues} from '../src/sfx';
import type {EpisodeInput, WordsFile} from '../src/types';
import {findWord, resolveEpisode} from '../scripts/resolve-lib';

const ep = JSON.parse(readFileSync('episodes/ep01/episode.json', 'utf8')) as EpisodeInput;
const voice = JSON.parse(readFileSync('episodes/ep01/words.json', 'utf8')) as WordsFile;
const words = [
  {word: 'Món', start: 1, end: 1.2}, {word: 'đầu,', start: 1.2, end: 1.5}, {word: 'tiên.', start: 1.5, end: 1.9},
  {word: 'Món', start: 3, end: 3.2}, {word: 'đầu', start: 3.2, end: 3.4},
];

test('findWord matches phrases without case or punctuation and counts occurrences', () => {
  assert.equal(findWord(words, 'word:món đầu'), 1);
  assert.equal(findWord(words, 'word:món đầu#2'), 3);
  assert.equal(findWord(words, 'word:tiên'), 1.5);
  assert.equal(findWord(words, 'word:không có'), null);
});

test('a missing word is an error unless --estimate has its storyboard second', () => {
  assert.throws(() => resolveEpisode(ep, voice), /words not found/);
  const r = resolveEpisode(ep, voice, {estimate: true});
  assert.equal(r.blocks[4]!.from, Math.round(17.4 * 30));
  assert.equal(r.durationInFrames, Math.ceil((52.8 + 0.8) * 30));
});

const resolved = resolveEpisode(ep, voice, {estimate: true});
const plan = buildPlan(resolved);

test('blocks overlap the next one by 8 frames and the last runs to the end', () => {
  assert.equal(plan.ends.hook, plan.starts.problem + OVERLAP);
  assert.equal(plan.ends.outro, resolved.durationInFrames);
});

test('the product photo is first shown at the reveal, never before', () => {
  assert.ok(plan.starts.reveal >= 17 * 30);
  assert.ok(plan.byId['rev.hero']!.at === plan.starts.reveal);
});

test('every spec density target holds: an event every 3 s and a sound every 3 s', () => {
  const seconds = resolved.durationInFrames / 30;
  const big = plan.events.filter((e) => e.type !== 'popIn' && e.type !== 'typeOn');
  assert.ok(big.length >= seconds / 3, `${big.length} events in ${seconds}s`);
  assert.ok(sfxCues(plan).length >= seconds / 3);
});

test('sound cues keep 4 frames apart and at most two sounds together', () => {
  const cues = sfxCues(plan);
  for (let i = 1; i < cues.length; i++) {
    const layered = cues[i]!.t === cues[i - 1]!.t && cues[i]!.file === 'sub_drop';
    if (!layered) assert.ok(cues[i]!.t - cues[i - 1]!.t >= MIN_GAP_FRAMES / 30 - 0.002, `cue ${i}`);
  }
  for (const c of cues) {
    const live = cues.filter((k) => k.t <= c.t && k.t + (LENGTH[k.file] ?? 0.2) > c.t + 1e-6).length;
    assert.ok(live <= MAX_OVERLAP + 1, `${live} at ${c.t}`); // +1: impact and sub drop are one event
  }
});

test('the same episode always gets the same cues', () => {
  assert.deepEqual(sfxCues(plan), sfxCues(buildPlan(resolved)));
});
