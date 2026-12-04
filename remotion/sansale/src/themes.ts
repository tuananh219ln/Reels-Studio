export type Theme = {
  name: string;
  bg: string;        // nền
  primary: string;   // màu chủ đạo (neon, vòng, tiêu đề nhấn)
  secondary: string; // màu phối thứ 2 (giá deal, mở khoá, thanh tiết kiệm)
  highlight: string; // màu điểm nhấn (karaoke, tem, +K)
  font?: string;     // font tiêu đề: montserrat | chakra | bai | bevn | oswald | lexend | bungee
};

export const THEMES: Record<string, Theme> = {
  doNeon:   {name: 'Đỏ Neon',        bg: '#050505', primary: '#ff2a3d', secondary: '#3dff8a', highlight: '#ffb627', font: 'montserrat'},
  cyberTim: {name: 'Cyber Tím–Xanh', bg: '#06040d', primary: '#9b5cff', secondary: '#22e3ff', highlight: '#ff4fd8', font: 'chakra'},
  hoPhach:  {name: 'Hổ Phách',       bg: '#0a0603', primary: '#ff7a1a', secondary: '#ffe14d', highlight: '#ff3d6e', font: 'bungee'},
  bangLanh: {name: 'Băng Lạnh',      bg: '#020810', primary: '#2ea8ff', secondary: '#b6ff3b', highlight: '#ffffff', font: 'bai'},
  synthwave:{name: 'Synthwave',      bg: '#0b0310', primary: '#ff2d95', secondary: '#ffd23f', highlight: '#2de2ff', font: 'lexend'},
  matrix:   {name: 'Ma Trận',        bg: '#020803', primary: '#00ff66', secondary: '#d4ff00', highlight: '#ffffff', font: 'chakra'},
  vangDen:  {name: 'Vàng Đen',       bg: '#070605', primary: '#d4a64a', secondary: '#fff3d1', highlight: '#ff5a3c', font: 'oswald'},
  hoangHon: {name: 'Hoàng Hôn',      bg: '#0d0508', primary: '#ff5e5b', secondary: '#ffb86b', highlight: '#c77dff', font: 'bevn'},
  aurora:   {name: 'Cực Quang',      bg: '#02080a', primary: '#00e5c7', secondary: '#8f7cff', highlight: '#ffe066', font: 'lexend'},
  tokyo:    {name: 'Tokyo Night',    bg: '#07030a', primary: '#ff3fa4', secondary: '#3ff0ff', highlight: '#fff200', font: 'bungee'},
};

export const rgba = (hex: string, a: number) => {
  const h = hex.replace('#', '');
  const n = parseInt(h, 16);
  return `rgba(${(n >> 16) & 255},${(n >> 8) & 255},${n & 255},${a})`;
};
