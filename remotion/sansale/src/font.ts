// Nạp font Montserrat từ public/fonts (bản variable, đủ dấu tiếng Việt, giấy phép OFL).
// Không phụ thuộc mạng hay font cài trong máy → máy nào render cũng ra đúng chữ.
import {continueRender, delayRender, staticFile} from 'remotion';

const FAMILY = 'MontserratVN';

if (typeof document !== 'undefined' && typeof FontFace !== 'undefined') {
  const handle = delayRender('Nạp font Montserrat');
  const face = new FontFace(FAMILY, `url('${staticFile('fonts/Montserrat.ttf')}') format('truetype')`, {weight: '100 900', style: 'normal'});
  face
    .load()
    .then((f) => {
      document.fonts.add(f);
      continueRender(handle);
    })
    .catch((err) => {
      console.error('Không nạp được font', err);
      continueRender(handle);
    });
}

export const FONT = `${FAMILY}, Montserrat, Inter, sans-serif`;
