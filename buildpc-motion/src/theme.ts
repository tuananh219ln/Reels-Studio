// Design tokens (spec section 3). Components read colours and sizes from here, never hold a literal.
import {loadFont} from '@remotion/google-fonts/BeVietnamPro';

const {fontFamily} = loadFont('normal', {
  weights: ['600', '700', '800', '900'],
  subsets: ['vietnamese', 'latin', 'latin-ext'],
});

export const W = 1080;
export const H = 1920;

export const color = {
  bg: '#050000',
  red: '#F5263D',
  redDim: '#D93346',
  deal: '#8FF1BF',
  text: '#FFFFFF',
  text2: 'rgba(255,255,255,0.55)',
  panel: '#0E0E10',
  panelLine: 'rgba(255,255,255,0.12)',
  gridMajor: 'rgba(255,255,255,0.10)',
  gridMinor: 'rgba(255,45,74,0.06)',
};

/** Safe area: main content inside y 220-1500 (below it: captions and the apps' own UI), 64 px side margins. */
export const safe = {top: 220, bottom: 1500, side: 64};

export const font = {
  family: fontFamily,
  title: {fontWeight: 800, textTransform: 'uppercase', letterSpacing: '-0.01em'} as const,
  price: {fontWeight: 900, fontVariantNumeric: 'tabular-nums'} as const,
  label: {fontWeight: 700, textTransform: 'uppercase'} as const,
  small: {fontWeight: 600, textTransform: 'uppercase', letterSpacing: '0.3em'} as const,
};

export const glow = (c: string, blur = 24) => `0 0 ${blur}px ${c}`;

export const vnd = (n: number) => `${Math.round(n).toLocaleString('de-DE')}đ`;

/** The 8 parts of the board, in the order of the series. */
export const PARTS = ['MAINBOARD', 'CPU', 'RAM', 'SSD', 'CASE', 'VGA', 'NGUỒN', 'TẢN NHIỆT'] as const;
export const PART_ICON: Record<string, string> = {
  MAINBOARD: 'mainboard', CPU: 'cpu', RAM: 'ram', SSD: 'ssd', CASE: 'case', VGA: 'gpu', 'NGUỒN': 'psu', 'TẢN NHIỆT': 'cooler',
};
