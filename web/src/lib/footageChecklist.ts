export type FootageList = { name: string; items: string[] };

// Order matters: the first match wins, so a narrower category goes before a wider one.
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
  {
    match: /(chuột|chuot|mouse)/i,
    list: {
      name: "chuột",
      items: [
        "Cầm trên tay để thấy kích cỡ",
        "Click và cuộn chuột có tiếng",
        "Rê chuột trên mặt bàn hoặc pad",
        "Mặt dưới: cảm biến và chân chuột",
        "Đầu thu 2.4G, nút đổi DPI",
        "Đèn RGB trong phòng tối",
      ],
    },
  },
  {
    match: /(tai nghe|headphone|headset|earbud|airpods)/i,
    list: {
      name: "tai nghe",
      items: [
        "Đeo thử lên đầu hoặc vào tai",
        "Mở hộp và hộp sạc",
        "Nút bấm, núm chỉnh âm lượng",
        "Ghép nối bluetooth trên điện thoại",
        "Micro và dây cáp",
        "Gấp gọn, bỏ vào túi",
      ],
    },
  },
  {
    match: /(màn hình|man hinh|monitor)/i,
    list: {
      name: "màn hình",
      items: [
        "Bật màn hình, nội dung sáng rõ",
        "Mặt sau và các cổng kết nối",
        "Chân đế, xoay và chỉnh độ cao",
        "Chơi game hoặc xem phim trên màn hình",
        "Viền mỏng nhìn nghiêng",
        "Đặt trên bàn làm việc thật",
      ],
    },
  },
  {
    match: /(\bloa\b|speaker|soundbar)/i,
    list: {
      name: "loa",
      items: [
        "Mở hộp và dáng loa từ nhiều góc",
        "Phát nhạc có tiếng thật",
        "Núm hoặc nút bấm, đèn trạng thái",
        "Cổng kết nối, bluetooth",
        "Đặt trên bàn hoặc kệ thật",
        "Cầm trên tay để thấy kích cỡ",
      ],
    },
  },
  {
    match: /(webcam|micro|mic\b)/i,
    list: {
      name: "webcam / micro",
      items: [
        "Gắn lên màn hình hoặc chân đế",
        "Hình ảnh hoặc tiếng thu thử",
        "Cổng kết nối, dây cáp",
        "Nút bấm và đèn báo",
        "Đặt trên bàn làm việc thật",
      ],
    },
  },
  {
    match: /(ssd|ổ cứng|o cung|hdd|nvme)/i,
    list: {
      name: "ổ cứng / SSD",
      items: [
        "Mở hộp, cầm trên tay",
        "Cắm vào máy hoặc hộp ổ cứng",
        "Màn hình đo tốc độ đọc ghi",
        "Mặt trước và mặt sau, nhãn dung lượng",
        "So sánh kích cỡ với bàn tay",
      ],
    },
  },
  {
    match: /(sạc|sac\b|pin dự phòng|power bank|cáp)/i,
    list: {
      name: "sạc / pin dự phòng / cáp",
      items: [
        "Mở hộp, cầm trên tay",
        "Cắm sạc cho điện thoại, màn hình báo sạc",
        "Cổng cắm và đầu ra",
        "Màn hình hoặc đèn báo phần trăm pin",
        "So sánh kích cỡ với bàn tay",
      ],
    },
  },
];

/** The footage worth shooting for the product's category, from its name; null when no category is known. A hint only. */
export function footageFor(text: string): FootageList | null {
  return LISTS.find((entry) => entry.match.test(text))?.list ?? null;
}
