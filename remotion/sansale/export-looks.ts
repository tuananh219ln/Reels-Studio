// Writes the template's ten colour sets (THEMES) and ten ready-made looks (TEMPLATES, "Mẫu 01…10") as JSON on stdout, for
// the web app's "Mẫu đang dùng" card (web/src/components/video/sansaleTemplates.ts reads the file). CI runs this and fails
// when the committed JSON differs. Needs Node 22.6+:
//   node --experimental-strip-types export-looks.ts > ../../web/src/components/video/sansaleTemplates.json
import {TEMPLATES} from './src/episodes.ts';
import {THEMES} from './src/themes.ts';

const looks = TEMPLATES.map((episode, index) => ({
  id: episode.id,
  number: index + 1,
  theme: episode.theme,
  variants: episode.variants,
  transition: episode.fx?.transition ?? '',
}));

process.stdout.write(JSON.stringify({themes: THEMES, looks}, null, 2) + '\n');
