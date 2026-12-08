export type FootageList = { name: string; items: string[] };

const LISTS: { match: RegExp; list: FootageList }[] = [
  {
    match: /(bàn phím|ban phim|keyboard|switch)/i,
    list: {
      name: "bàn phím cơ",
      items: [
        "Gõ thử có tiếng switch",
        "Rút/cắm switch",
        "Vặn núm",
        "Đèn RGB trong phòng tối",
        "Mặt sau và đầu thu 2.4G",
        "Đặt trên bàn làm việc thật",
      ],
    },
  },
];

/** The footage worth shooting for the product's category, from its name; null when no category is known. A hint only. */
export function footageFor(text: string): FootageList | null {
  return LISTS.find((entry) => entry.match.test(text))?.list ?? null;
}
