// Nạp font từ public/fonts (không cần mạng, không cần cài vào máy). Tất cả đều có dấu tiếng Việt, giấy phép OFL.
//  - FONT: font thân bài (phụ đề, nhãn nhỏ) = Montserrat, dùng chung mọi mẫu.
//  - HF / hk(): font TIÊU ĐỀ (hook, giá, tiêu đề, tem, kết) — đổi theo bộ màu qua biến CSS --hf và --hk.
import {continueRender, delayRender, staticFile} from 'remotion';
import {HEAD_FONT_FILES} from './fontFiles';

type Face = {family: string; url: string; weight: string; unicodeRange?: string};

const FACES: Face[] = [
  {family: 'MontserratVN', url: 'fonts/Montserrat.ttf', weight: '100 900'},
  ...Object.values(HEAD_FONT_FILES).flatMap((f) =>
    f.faces.map((x) => ({family: f.family, url: x.file, weight: x.weight, unicodeRange: x.unicodeRange})),
  ),
];

if (typeof document !== 'undefined' && typeof FontFace !== 'undefined') {
  const handle = delayRender('Nạp font');
  Promise.all(
    FACES.map((x) => {
      const ff = new FontFace(x.family, `url('${staticFile(x.url)}')`, {weight: x.weight, style: 'normal', ...(x.unicodeRange ? {unicodeRange: x.unicodeRange} : {})});
      return ff.load().then((l) => document.fonts.add(l));
    }),
  )
    .catch((err) => console.error('Không nạp được font', err))
    .finally(() => continueRender(handle));
}

export const FONT = `MontserratVN, Montserrat, Inter, sans-serif`;

// Font tiêu đề: khoá → {họ font, hệ số cỡ chữ}. Hệ số bù độ rộng (Bungee rất rộng nên nhỏ lại, Oswald hẹp nên to lên).
export const HEAD_FONTS: Record<string, {family: string; k: number}> = {
  montserrat: {family: 'MontserratVN', k: 1},
  ...Object.fromEntries(Object.entries(HEAD_FONT_FILES).map(([key, v]) => [key, {family: v.family, k: v.k}])),
};

export const headVars = (key: string | undefined): React.CSSProperties => {
  const h = HEAD_FONTS[key ?? 'montserrat'] ?? HEAD_FONTS.montserrat;
  return {['--hf' as string]: `${h.family}, MontserratVN, sans-serif`, ['--hk' as string]: String(h.k)} as React.CSSProperties;
};

export const HF = 'var(--hf, MontserratVN), MontserratVN, sans-serif';
export const hk = (px: number) => `calc(${px}px * var(--hk, 1))`;
