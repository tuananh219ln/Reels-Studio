// The template's ten colour sets and ten ready-made looks ("Mẫu 01…10"), as remotion/sansale draws them. A copy, not an
// import: the web build cannot read outside web/. The colours are THEMES in remotion/sansale/src/themes.ts and the looks
// are TEMPLATES in remotion/sansale/src/episodes.ts (`episodes.json` holds the same ten); a change there is copied here.

export type SansaleTheme = {
  name: string;
  bg: string;
  primary: string;
  secondary: string;
  highlight: string;
  font: string;
};
export type SansaleVariants = { hook: string; product: string; price: string; outro: string };
export type SansaleLook = { id: string; number: number; theme: string; variants: SansaleVariants; transition: string };

export const SANSALE_THEMES: Record<string, SansaleTheme> = {
  doNeon: {
    name: "Đỏ Neon",
    bg: "#050505",
    primary: "#ff2a3d",
    secondary: "#3dff8a",
    highlight: "#ffb627",
    font: "Montserrat",
  },
  cyberTim: {
    name: "Cyber Tím–Xanh",
    bg: "#06040d",
    primary: "#9b5cff",
    secondary: "#22e3ff",
    highlight: "#ff4fd8",
    font: "Chakra Petch",
  },
  hoPhach: {
    name: "Hổ Phách",
    bg: "#0a0603",
    primary: "#ff7a1a",
    secondary: "#ffe14d",
    highlight: "#ff3d6e",
    font: "Bungee",
  },
  bangLanh: {
    name: "Băng Lạnh",
    bg: "#020810",
    primary: "#2ea8ff",
    secondary: "#b6ff3b",
    highlight: "#ffffff",
    font: "Bai Jamjuree",
  },
  synthwave: {
    name: "Synthwave",
    bg: "#0b0310",
    primary: "#ff2d95",
    secondary: "#ffd23f",
    highlight: "#2de2ff",
    font: "Lexend",
  },
  matrix: {
    name: "Ma Trận",
    bg: "#020803",
    primary: "#00ff66",
    secondary: "#d4ff00",
    highlight: "#ffffff",
    font: "Chakra Petch",
  },
  vangDen: {
    name: "Vàng Đen",
    bg: "#070605",
    primary: "#d4a64a",
    secondary: "#fff3d1",
    highlight: "#ff5a3c",
    font: "Oswald",
  },
  hoangHon: {
    name: "Hoàng Hôn",
    bg: "#0d0508",
    primary: "#ff5e5b",
    secondary: "#ffb86b",
    highlight: "#c77dff",
    font: "Be Vietnam Pro",
  },
  aurora: {
    name: "Cực Quang",
    bg: "#02080a",
    primary: "#00e5c7",
    secondary: "#8f7cff",
    highlight: "#ffe066",
    font: "Lexend",
  },
  tokyo: {
    name: "Tokyo Night",
    bg: "#07030a",
    primary: "#ff3fa4",
    secondary: "#3ff0ff",
    highlight: "#fff200",
    font: "Bungee",
  },
};

export const SANSALE_LOOKS: SansaleLook[] = [
  {
    id: "Mau01",
    number: 1,
    theme: "doNeon",
    variants: {
      hook: "slam",
      product: "tilt",
      price: "slot",
      outro: "teaser",
    },
    transition: "glitch",
  },
  {
    id: "Mau02",
    number: 2,
    theme: "cyberTim",
    variants: {
      hook: "slide",
      product: "specs",
      price: "bars",
      outro: "poll",
    },
    transition: "iris",
  },
  {
    id: "Mau03",
    number: 3,
    theme: "hoPhach",
    variants: {
      hook: "scramble",
      product: "orbit",
      price: "tag",
      outro: "teaser",
    },
    transition: "stripes",
  },
  {
    id: "Mau04",
    number: 4,
    theme: "bangLanh",
    variants: {
      hook: "depth",
      product: "blueprint",
      price: "slot",
      outro: "poll",
    },
    transition: "blinds",
  },
  {
    id: "Mau05",
    number: 5,
    theme: "synthwave",
    variants: {
      hook: "slam",
      product: "orbit",
      price: "bars",
      outro: "teaser",
    },
    transition: "stripes",
  },
  {
    id: "Mau06",
    number: 6,
    theme: "matrix",
    variants: {
      hook: "scramble",
      product: "blueprint",
      price: "slot",
      outro: "poll",
    },
    transition: "glitch",
  },
  {
    id: "Mau07",
    number: 7,
    theme: "vangDen",
    variants: {
      hook: "depth",
      product: "tilt",
      price: "tag",
      outro: "teaser",
    },
    transition: "iris",
  },
  {
    id: "Mau08",
    number: 8,
    theme: "hoangHon",
    variants: {
      hook: "slide",
      product: "orbit",
      price: "slot",
      outro: "poll",
    },
    transition: "blinds",
  },
  {
    id: "Mau09",
    number: 9,
    theme: "aurora",
    variants: {
      hook: "scramble",
      product: "specs",
      price: "tag",
      outro: "teaser",
    },
    transition: "iris",
  },
  {
    id: "Mau10",
    number: 10,
    theme: "tokyo",
    variants: {
      hook: "depth",
      product: "blueprint",
      price: "bars",
      outro: "poll",
    },
    transition: "stripes",
  },
];
