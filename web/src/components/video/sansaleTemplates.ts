// The template's ten colour sets and ten ready-made looks ("Mẫu 01…10"), as remotion/sansale draws them. The JSON is
// written by remotion/sansale/export-looks.ts (CI fails when it is out of date); this file only types it and names the
// fonts for people.
import data from "./sansaleTemplates.json";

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

/** The template's font keys, as a person reads them. */
const FONTS: Record<string, string> = {
  montserrat: "Montserrat",
  chakra: "Chakra Petch",
  bungee: "Bungee",
  bai: "Bai Jamjuree",
  lexend: "Lexend",
  oswald: "Oswald",
  bevn: "Be Vietnam Pro",
};

export const SANSALE_THEMES: Record<string, SansaleTheme> = Object.fromEntries(
  Object.entries(data.themes as Record<string, Omit<SansaleTheme, "font"> & { font?: string }>).map(([key, theme]) => [
    key,
    { ...theme, font: FONTS[theme.font ?? ""] ?? theme.font ?? "" },
  ]),
);

export const SANSALE_LOOKS: SansaleLook[] = data.looks;
