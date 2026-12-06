// Writes the sample episodes of src/episodes.ts (EPISODES and the ten TEMPLATES) as JSON on stdout. The api's test
// (api/tests/test_sansale.py) checks every one against sansale.check_episode, so a change to the template's `Episode`
// type that the api does not know fails there. Needs Node 22.6+:
//   node --experimental-strip-types export-episodes.ts > episodes.json     (Node 23.6+ needs no flag)
import {EPISODES, TEMPLATES, REVIEWS, FEATURE_SAMPLES} from './src/episodes.ts';

process.stdout.write(JSON.stringify([...EPISODES, ...TEMPLATES, ...REVIEWS, ...FEATURE_SAMPLES], null, 2) + '\n');
