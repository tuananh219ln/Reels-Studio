// Mỗi tập chỉ cần điền 1 object ở đây. GIÁ DƯỚI ĐÂY LÀ DỮ LIỆU MẪU — thay bằng giá thật trước khi đăng.
export type Art = 'main' | 'cpu' | 'ram' | 'ssd' | 'none' | 'keyboard'; // 'none': linh kiện chưa có hình vẽ, khung trung tính ghi tên linh kiện
export type FeatureIcon = 'wifi' | 'ram' | 'vrm' | 'm2' | 'pcie' | 'fan' | 'size' | 'power' | 'none';
// Đoạn "Tính năng" (docs/decisions/2026-12-06-sansale-features.md): 0–3 cảnh giữa cảnh giá và cảnh tiến độ, mỗi cảnh một tính năng.
// `photo`/`transparent`: ảnh riêng của cảnh (tên file trong public/, worker điền), chỉ dùng khi `feature_mode` là 'own_photo'.
export type Feature = {label: string; sub: string; caption: string; focus: {x: number; y: number; w: number; h: number} | null; icon: FeatureIcon; photo?: string; transparent?: boolean; point?: {x: number; y: number}; aspect?: number; star?: boolean; video?: boolean; videoSeconds?: number};
export type Fit = {tags: string[]; note: string; caption: string};
export type Owned = {slot: string; name: string; price: number; saved: number; art: Art};

// Cảnh Intro trước Hook, chỉ tập 1 Build PC (docs/decisions/2026-12-08-sansale-intro.md): 'long' ba nhịp, 'short' một nhịp.
// api/src/reels_api/sansale_intro.py giữ cùng các khoá và số frame.
export type IntroKey = 'intro1' | 'intro2' | 'intro3' | 'intro';
export type Intro = {on: boolean; variant: 'long' | 'short'; header: string; captions: Record<IntroKey, string>};
export type IntroBeat = {key: IntroKey; from: number; frames: number};
export const INTRO_FRAMES: Record<IntroKey, number> = {intro1: 90, intro2: 96, intro3: 108, intro: 90};

export type Episode = {
  id: string;
  tap: number;
  theme: string;
  variants: {hook: 'slam' | 'slide' | 'scramble' | 'depth'; product: 'tilt' | 'specs' | 'orbit' | 'blueprint'; price: 'slot' | 'bars' | 'tag'; outro: 'teaser' | 'poll' | 'cta'; features?: 'zoom' | 'callout' | 'split'};
  series?: 'buildpc' | 'review';   // mặc định 'buildpc'. 'review' = review đơn: thay cảnh tiến độ bằng cảnh đánh giá
  review?: {pros: string[]; cons: string[]; fit: string[]; score: number; conLevels?: string[]; notFit?: string[]}; // dùng khi series = 'review'
  cta?: [string, string];          // 2 dòng phần kết 'cta', ví dụ ['LINK DEAL', 'Ở BÌNH LUẬN']
  dims?: [string, string]; // kích thước cho kiểu 'blueprint'
  fx?: {transition: 'glitch' | 'stripes' | 'iris' | 'blinds'; rays?: boolean; sparks?: boolean; flare?: boolean; chroma?: boolean};
  slot: string;            // ô linh kiện được mở trong tập này
  art: Art;
  photo?: string;          // ảnh thật của sản phẩm (tên file trong public/); có thì dùng thay hình vẽ `art`. Worker điền khi render
  hook: [string, string, string];
  brand: string;           // dòng tên sản phẩm (từ được bọc *...* sẽ tô màu)
  shortName: string;       // tên ngắn hiện trong ô tiến độ
  callout: {label: string; sub: string};
  specs: string[];         // 3 thông số cho kiểu 'specs'
  oldPrice: number;
  dealPrice: number;
  stamp: string;
  owned: Owned[];          // các món đã săn ở tập trước
  next: string;            // tập sau săn gì (teaser)
  poll: [string, string];  // 2 lựa chọn bình chọn (poll)
  captions: [string, string, string, string];
  features?: Feature[];    // chỉ Build PC; không có thì video y hệt trước khi có đoạn này
  // docs/decisions/2026-12-07-sansale-scene-photos.md. 'own_photo': mỗi cảnh tính năng một ảnh riêng, không có ảnh thì chỉ chữ;
  // 'legacy' hoặc không có: như trước (zoom trên ảnh sản phẩm).
  feature_mode?: 'own_photo' | 'legacy';
  photoTransparent?: boolean; // ảnh chính là PNG trong suốt: không khung chữ nhật
  // Điểm đường chỉ trỏ tới trên ảnh chính (tỉ lệ 0–1 của ảnh) và rộng/cao của ảnh đó, worker điền. docs/decisions/2026-12-07-sansale-pointer.md
  point?: {x: number; y: number};
  photoAspect?: number;
  boardPhoto?: boolean;       // ô của tập này trên bảng tiến độ dùng ảnh chính thay hình vẽ
  fit?: Fit;               // cảnh "Hợp với ai" (1–3 chip); tags rỗng thì bỏ cảnh
  // Lời đọc và nhạc (docs/decisions/2026-12-07-sansale-voice-music.md). `voice` là dữ liệu của api (câu nào đọc, đọc gì); mẫu không đọc nó.
  // Ba trường sau do api điền khi render, từ giọng đã tạo: không có thì video y hệt trước khi có giọng.
  intro?: Intro;
  voice?: {on: boolean; lines: Partial<Record<IntroKey | 'hook' | 'product' | 'price' | 'f1' | 'f2' | 'f3' | 'fit' | 'outro', string>>};
  timing?: Timing;
  voiceClips?: VoiceClip[];
  music?: MusicSpec;
};
// Mỗi cảnh dài bao nhiêu frame khi có giọng: max(độ dài tối thiểu của cảnh, giọng + 0,4 s). `extras` theo thứ tự cảnh Tính năng rồi "Hợp với ai".
// `verdict`: só frame cảnh Đánh giá của Review (`outro` khi đó chỉ là cảnh kết kêu gọi); Build PC không có.
export type Timing = {intro?: number[]; hook: number; product: number; price: number; extras: number[]; outro: number; verdict?: number};
// Một câu đọc: file trong public/, frame bắt đầu, số frame, phụ đề hiện trong lúc đó và giây [bắt đầu, kết thúc] của từng từ phụ đề (so với đầu câu).
export type VoiceClip = {key: string; file: string; from: number; frames: number; caption: string; times: number[][]};
// Nhạc nền: file trong public/, âm lượng 0–1, có lặp không (bài cài sẵn lặp; nhạc chọn đã được api ghép lặp đủ dài) và âm lượng khi đang có giọng.
export type MusicSpec = {file: string; volume: number; loop: boolean; duck?: number};

// Các cảnh chèn giữa cảnh giá (kết thúc ở frame 300) và cảnh tiến độ: mỗi cảnh bao nhiêu frame (30 fps). Mọi thứ từ frame 300
// trở đi (tiến độ, kết, âm thanh, phụ đề) dời đúng bằng tổng này. api/src/reels_api/sansale.py giữ cùng các con số.
// Độ dài CỐ ĐỊNH của ba cảnh đầu (không phụ thuộc nội dung): cảnh chèn bắt đầu đúng ở PRICE_END nên không thể đè lên cảnh giá.
// Đổi độ dài ba cảnh này thì mọi mốc từ PRICE_END trở đi (Episode.tsx, Review.tsx) phải dời theo.
export const HOOK_FRAMES = 77;      // 0–77
export const PRODUCT_FRAMES = 103;  // 77–180
export const PRICE_FRAMES = 120;    // 180–300
export const PRICE_END = HOOK_FRAMES + PRODUCT_FRAMES + PRICE_FRAMES; // 300
export const FEATURE_FRAMES = 96;       // 3,2 s
export const FEATURE_LONG_FRAMES = 120; // 4,0 s: phụ đề dài hơn 12 từ
export const FIT_FRAMES = 90;           // 3,0 s
export type Extra = {kind: 'feature'; index: number; from: number; frames: number} | {kind: 'fit'; from: number; frames: number};
export const OUTRO_FRAMES = 150;        // 300–450: tiến độ hoặc kết
// Review: 150 frame cuối gồm cảnh Đánh giá (118) rồi cảnh kết (32), mỗi cảnh một câu đọc; api/src/reels_api/sansale_voice.py giữ cùng số.
export const VERDICT_FRAMES = 118;
export const CTA_FRAMES = 32;
export const extraScenes = (ep: Episode): Extra[] => {
  const out: Extra[] = [];
  const t = ep.timing;
  let at = t ? t.hook + t.product + t.price : PRICE_END;
  let n = 0;
  (ep.features ?? []).slice(0, 5).forEach((f, index) => {
    const own = f.star || f.caption.trim().split(/\s+/).filter(Boolean).length > 12 ? FEATURE_LONG_FRAMES : FEATURE_FRAMES;
    const frames = t?.extras[n++] ?? own;
    out.push({kind: 'feature', index, from: at, frames});
    at += frames;
  });
  if (ep.fit && ep.fit.tags.length > 0) {
    const frames = t?.extras[n++] ?? FIT_FRAMES;
    out.push({kind: 'fit', from: at, frames});
    at += frames;
  }
  return out;
};
export const extraFrames = (ep: Episode) => extraScenes(ep).reduce((sum, x) => sum + x.frames, 0);
// Mốc từng cảnh của tập: không có `timing` thì là 0–77–180–300 cố định như trước khi có giọng.
export const layout = (ep: Episode) => {
  const t = ep.timing;
  const hook = t?.hook ?? HOOK_FRAMES, product = t?.product ?? PRODUCT_FRAMES, price = t?.price ?? PRICE_FRAMES;
  const productFrom = hook, priceFrom = hook + product, priceEnd = priceFrom + price;
  const outroFrom = priceEnd + extraFrames(ep);
  // Review: `outro` là cả cảnh Đánh giá lẫn cảnh kết (một Sequence), `verdict` là phần đầu của nó; Build PC giữ cảnh tiến độ nguyên khối.
  const review = ep.series === 'review';
  const verdict = review ? t?.verdict ?? VERDICT_FRAMES : VERDICT_FRAMES;
  const outro = review ? verdict + (t?.outro ?? CTA_FRAMES) : t?.outro ?? OUTRO_FRAMES;
  return {hook, product, price, productFrom, priceFrom, priceEnd, outroFrom, outro, verdict, total: outroFrom + outro};
};
// Các nhịp intro mà video thật sự có: không khối `intro`, tắt, tập khác tập 1 hay Review thì không có gì.
export const introBeats = (ep: Episode): IntroBeat[] => {
  if (!ep.intro?.on || ep.tap !== 1 || ep.series === 'review') return [];
  const keys: IntroKey[] = ep.intro.variant === 'short' ? ['intro'] : ['intro1', 'intro2', 'intro3'];
  let from = 0;
  return keys.map((key, i) => {
    const beat = {key, from, frames: ep.timing?.intro?.[i] ?? INTRO_FRAMES[key]};
    from += beat.frames;
    return beat;
  });
};
export const introFrames = (ep: Episode) => introBeats(ep).reduce((sum, b) => sum + b.frames, 0);
// `layout` là các mốc kể từ Hook; intro nằm trước nó.
export const totalFrames = (ep: Episode) => introFrames(ep) + layout(ep).total;

const MAIN: Owned = {slot: 'MAINBOARD', name: 'TUF B760M', price: 2700000, saved: 700000, art: 'main'};
const CPU: Owned = {slot: 'CPU', name: 'i5-12400F', price: 2350000, saved: 550000, art: 'cpu'};
const RAM: Owned = {slot: 'RAM', name: 'DDR4 16GB', price: 790000, saved: 310000, art: 'ram'};

export const EPISODES: Episode[] = [
  {
    id: 'Tap02-CPU', tap: 2, theme: 'cyberTim',
    variants: {hook: 'slide', product: 'specs', price: 'bars', outro: 'poll'},
    slot: 'CPU', art: 'cpu',
    hook: ['CPU 6 NHÂN', 'GIẢM', '550K?!'],
    brand: 'INTEL CORE *I5-12400F*',
    shortName: 'i5-12400F',
    callout: {label: 'LGA1700', sub: 'KHỚP MAIN TUF B760M'},
    specs: ['6 NHÂN / 12 LUỒNG', 'BOOST 4.4 GHZ', 'SOCKET LGA1700'],
    oldPrice: 2900000, dealPrice: 2350000, stamp: 'GIÁ SỐC',
    owned: [MAIN], next: 'RAM', poll: ['RAM', 'SSD'],
    captions: [
      'CPU sáu nhân mà giảm tận 550 nghìn?',
      'Core i5 12400F, sáu nhân mười hai luồng, khớp luôn main TUF',
      'Sàn khác 2,9 triệu, deal này chỉ 2,35 triệu',
      'Mở khoá món thứ hai. Tập sau săn RAM hay SSD? Bình luận nhé!',
    ],
  },
  {
    id: 'Tap03-RAM', tap: 3, theme: 'hoPhach',
    variants: {hook: 'slam', product: 'tilt', price: 'slot', outro: 'teaser'},
    fx: {transition: 'stripes', rays: true, sparks: true, flare: true, chroma: true},
    slot: 'RAM', art: 'ram',
    hook: ['RAM 16GB', 'DƯỚI', '800K?!'],
    brand: 'RAM *DDR4 16GB* 3200MHZ',
    shortName: 'DDR4 16GB',
    callout: {label: '2 x 8GB', sub: 'CHẠY KÊNH ĐÔI'},
    specs: ['16GB (2X8GB)', 'DDR4 3200MHZ', 'TẢN NHIỆT NHÔM'],
    oldPrice: 1100000, dealPrice: 790000, stamp: 'DEAL HIẾM',
    owned: [MAIN, CPU], next: 'SSD', poll: ['SSD', 'GPU'],
    captions: [
      'RAM 16GB mà dưới 800 nghìn?',
      'DDR4 16GB bus 3200, hai thanh chạy kênh đôi',
      'Sàn khác 1,1 triệu, deal này rẻ hơn 310 nghìn',
      'Đã có ba món. Tập sau săn SSD!',
    ],
  },
  {
    id: 'Tap04-SSD', tap: 4, theme: 'bangLanh',
    variants: {hook: 'slide', product: 'specs', price: 'slot', outro: 'poll'},
    fx: {transition: 'iris', rays: true, sparks: true, flare: true, chroma: true},
    slot: 'SSD', art: 'ssd',
    hook: ['SSD 1TB', 'GEN4 CHỈ', '1,45 TRIỆU'],
    brand: 'SSD *NVME 1TB* GEN4',
    shortName: 'NVMe 1TB',
    callout: {label: 'M.2 2280', sub: 'PCIE GEN4 X4'},
    specs: ['ĐỌC 5000 MB/S', 'GHI 4200 MB/S', 'M.2 NVME GEN4'],
    oldPrice: 1900000, dealPrice: 1450000, stamp: 'HÀNG HOT',
    owned: [MAIN, CPU, RAM], next: 'GPU', poll: ['GPU', 'PSU'],
    captions: [
      'SSD 1TB Gen4 chỉ 1,45 triệu?',
      'Đọc 5000 MB mỗi giây, khe M.2 có sẵn trên main',
      'Sàn khác 1,9 triệu, deal này rẻ hơn 450 nghìn',
      'Bốn trên tám món. Tập sau săn GPU hay PSU?',
    ],
  },
];

// ===== 10 MẪU: cùng dữ liệu tập 01 (main TUF), khác màu + chuyển động =====
const BASE01: Omit<Episode, 'id' | 'theme' | 'variants' | 'fx'> = {
  tap: 1, slot: 'MAINBOARD', art: 'main',
  hook: ['MAIN TUF', 'CHỈ', '2,7 TRIỆU?!'],
  brand: 'ASUS *TUF* GAMING B760M-PLUS',
  shortName: 'TUF B760M',
  callout: {label: 'INTEL LGA1700', sub: 'GEN 12 / 13 / 14'},
  specs: ['SOCKET LGA1700', '4 KHE RAM DDR4', 'WIFI 6 + BLUETOOTH'],
  dims: ['244 MM', '244 MM'],
  oldPrice: 3400000, dealPrice: 2700000, stamp: 'DEAL HIẾM',
  owned: [], next: 'CPU', poll: ['CPU', 'RAM'],
  captions: [
    'Main TUF chỉ 2,7 triệu?',
    'Asus TUF Gaming B760M, socket LGA1700',
    'Sàn khác bán 3,4 triệu, deal này rẻ hơn 700 nghìn',
    'Mở khoá món đầu tiên. Tập sau săn gì?',
  ],
};
type V = Episode['variants'];
const ALLFX = {rays: true, sparks: true, flare: true, chroma: true};
const mk = (n: number, theme: string, v: V, transition: NonNullable<Episode['fx']>['transition']): Episode =>
  ({...BASE01, id: `Mau${String(n).padStart(2, '0')}`, theme, variants: v, fx: {transition, ...ALLFX}});

export const TEMPLATES: Episode[] = [
  mk(1, 'doNeon',    {hook: 'slam',     product: 'tilt',      price: 'slot', outro: 'teaser'}, 'glitch'),
  mk(2, 'cyberTim',  {hook: 'slide',    product: 'specs',     price: 'bars', outro: 'poll'},   'iris'),
  mk(3, 'hoPhach',   {hook: 'scramble', product: 'orbit',     price: 'tag',  outro: 'teaser'}, 'stripes'),
  mk(4, 'bangLanh',  {hook: 'depth',    product: 'blueprint', price: 'slot', outro: 'poll'},   'blinds'),
  mk(5, 'synthwave', {hook: 'slam',     product: 'orbit',     price: 'bars', outro: 'teaser'}, 'stripes'),
  mk(6, 'matrix',    {hook: 'scramble', product: 'blueprint', price: 'slot', outro: 'poll'},   'glitch'),
  mk(7, 'vangDen',   {hook: 'depth',    product: 'tilt',      price: 'tag',  outro: 'teaser'}, 'iris'),
  mk(8, 'hoangHon',  {hook: 'slide',    product: 'orbit',     price: 'slot', outro: 'poll'},   'blinds'),
  mk(9, 'aurora',    {hook: 'scramble', product: 'specs',     price: 'tag',  outro: 'teaser'}, 'iris'),
  mk(10, 'tokyo',    {hook: 'depth',    product: 'blueprint', price: 'bars', outro: 'poll'},   'stripes'),
];

// ===== REVIEW ĐƠN =====
// GIÁ / ĐIỂM BÊN DƯỚI LÀ DỮ LIỆU MẪU: giá lấy từ các shop VN đầu 12/2026 (1.119.000–1.399.000đ), điểm là ý kiến kênh — sửa trước khi đăng.
export const REVIEWS: Episode[] = [
  {
    id: 'Review-AulaAU75', tap: 0, theme: 'aurora', series: 'review',
    variants: {hook: 'depth', product: 'orbit', price: 'tag', outro: 'cta'},
    fx: {transition: 'iris', rays: true, sparks: true, flare: true, chroma: true},
    slot: '', art: 'keyboard',
    hook: ['PHÍM CƠ 75%', 'CHỈ', '1,1 TRIỆU?!'],
    brand: 'AULA *AU75*',
    shortName: 'Aula AU75',
    callout: {label: '75% · 81 PHÍM', sub: 'CÓ NÚM XOAY'},
    specs: ['GASKET + HOT-SWAP', '3 MODE · PIN 4000MAH', '81 PHÍM + NÚM XOAY'],
    oldPrice: 1399000, dealPrice: 1119000, stamp: 'GIÁ NGON',
    owned: [], next: '', poll: ['', ''],
    review: {
      pros: ['Gõ êm, đầm nhờ gasket', 'Hot-swap, thay switch dễ', '3 mode, pin 4000mAh'],
      cons: ['Bật LED pin chỉ ~22 giờ'],
      fit: ['Chơi game', 'Văn phòng', 'Mới chơi phím cơ'],
      score: 8.5,
    },
    cta: ['LINK DEAL', 'Ở BÌNH LUẬN'],
    captions: [
      'Phím cơ 75% mà chỉ 1,1 triệu?',
      'Aula AU75, gasket, hot-swap, kết nối ba chế độ',
      'Chỗ khác 1,4 triệu, deal này còn 1,12 triệu',
      'Gõ êm, pin trâu, hợp cả game lẫn làm việc. Link ở bình luận ghim!',
    ],
  },
];

// ===== ĐOẠN TÍNH NĂNG (Build PC) =====
// Mẫu 03 (Hổ Phách, tem giá) với 3 cảnh Tính năng và cảnh "Hợp với ai": video khoảng 27 giây. `focus: null` vì vùng nhấn chọn trên ảnh
// thật; một mẫu có vùng nhấn (Features-Focus) để người xem MP4 thấy cả zoom lẫn lớp phủ.
const FEATURES_03: Episode = {
  ...mk(3, 'hoPhach', {hook: 'scramble', product: 'orbit', price: 'tag', outro: 'teaser'}, 'stripes'),
  id: 'Features-TufB760M',
  features: [
    {label: 'WI-FI 6', sub: 'KẾT NỐI KHÔNG DÂY', caption: 'Có sẵn wifi, khỏi phải kéo dây mạng hay mua card rời.', focus: null, icon: 'wifi'},
    {label: '4 KHE RAM DDR4', sub: 'NÂNG CẤP THOẢI MÁI', caption: 'Bốn khe RAM, sau này lên thêm RAM không phải bỏ thanh cũ.', focus: null, icon: 'ram'},
    {label: 'TẢN NHIỆT VRM', sub: 'KHỐI TẢN ĐẦY ĐẶN', caption: 'Tản VRM đầy đặn, CPU chạy nặng lâu vẫn ổn định.', focus: null, icon: 'vrm'},
  ],
  fit: {tags: ['BUILD PC MỚI', 'NÂNG CẤP MAIN'], note: 'KIỂM TRA CPU VÀ RAM TƯƠNG THÍCH', caption: ''},
};
// Mẫu có giọng đọc (CI tạo giọng bằng "vieneu:Trí Phương" và bằng ElevenLabs để so): cùng nội dung Features-TufB760M, mọi cảnh có câu trừ "Hợp với ai" (7 câu: hook, sản phẩm, giá, tính năng 1–3, kết), lời đọc
// viết số và tên tiếng Anh theo cách đọc, phụ đề viết chuẩn.
const FEATURES_VOICE: Episode = {
  ...FEATURES_03,
  id: 'Features-TufB760M-voice',
  fit: {tags: ['BUILD PC MỚI', 'NÂNG CẤP MAIN'], note: 'KIỂM TRA CPU VÀ RAM TƯƠNG THÍCH', caption: ''},
  voice: {
    on: true,
    lines: {
      hook: 'Main tắp chỉ hai củ bảy?',
      product: 'Asus tắp gêming, bê bảy sáu không em, socket eo gê ây một bảy không không',
      price: 'Sàn khác ba củ bốn, deal này chỉ hai củ bảy, rẻ hơn bảy trăm nghìn',
      f2: 'Bốn khe RAM đê đê rê bốn, sau này lên thêm RAM không phải bỏ thanh cũ.',
      f1: 'Có sẵn wifi sáu, khỏi phải kéo dây mạng hay mua card rời.',
    },
  },
};
// Review đơn có 3 cảnh Tính năng (sau cảnh giá, trước Đánh giá nhanh): kiểm tra ở CI rằng Review dựng được đoạn này.
const REVIEW_FEATURES: Episode = {
  ...REVIEWS[0],
  id: 'Review-Features',
  features: [
    {label: 'GASKET MOUNT', sub: 'GÕ ÊM, ĐẦM TAY', caption: 'Gasket giúp gõ êm và đầm tay, không bị cứng.', focus: null, icon: 'none'},
    {label: 'HOT-SWAP', sub: 'THAY SWITCH DỄ', caption: 'Hot-swap, muốn đổi switch thì rút ra cắm vào, khỏi hàn.', focus: null, icon: 'none'},
    {label: '3 MODE KẾT NỐI', sub: 'PIN 4000MAH', caption: 'Ba chế độ kết nối, pin 4000mAh dùng cả tuần.', focus: null, icon: 'none'},
  ],
};
// Intro của tập 1: bản dài với Tokyo Night (mẫu đã duyệt theo demo) và bản ngắn với Hổ Phách (đổi màu theo mẫu).
const INTRO_CAPTIONS: Record<IntroKey, string> = {
  intro1: 'Dạo này đang có một kiểu build PC khá hot anh em ạ.',
  intro2: 'Thay vì bỏ một cục tiền mua nguyên bộ, mình săn sale từng món, góp dần rồi tự ráp.',
  intro3: '8 món, 8 tập, xem cuối cùng tiết kiệm được bao nhiêu nhé!',
  intro: 'Săn sale từng món, build PC giá rẻ, 8 món 8 tập!',
};
const INTRO_LONG: Episode = {
  ...mk(10, 'tokyo', {hook: 'depth', product: 'blueprint', price: 'bars', outro: 'poll'}, 'stripes'),
  id: 'Intro-Long',
  intro: {on: true, variant: 'long', header: 'SERIES MỚI · KÊNH PC', captions: INTRO_CAPTIONS},
};
const INTRO_SHORT: Episode = {
  ...mk(3, 'hoPhach', {hook: 'scramble', product: 'orbit', price: 'tag', outro: 'teaser'}, 'stripes'),
  id: 'Intro-Short',
  intro: {on: true, variant: 'short', header: 'SERIES MỚI · KÊNH PC', captions: INTRO_CAPTIONS},
};
export const FEATURE_SAMPLES: Episode[] = [
  INTRO_LONG,
  INTRO_SHORT,
  FEATURES_03,
  REVIEW_FEATURES,
  FEATURES_VOICE,
  // Ảnh thật nhỏ + vùng nhấn hẹp để ép zoom mạnh (w 0,25 → 2,4 lần): lộ lỗi vỡ ảnh ngay ở CI. Ảnh là main.png của mẫu (800×800,
  // đúng cỡ ảnh shop nhỏ), không phải ảnh shop của sản phẩm 515. Vùng nhấn khớp ảnh: khe RAM bên phải, khối tản VRM bên trái, tản M.2 dưới. (ảnh đó nằm ở production, không đưa vào repo).
  {
    ...FEATURES_03,
    id: 'Features-ShopPhoto',
    photo: 'main.png',
    variants: {...FEATURES_03.variants, features: 'zoom'},
    features: [
      {label: 'KHE RAM', sub: 'BỐN KHE DDR4', caption: 'Bốn khe RAM ngay đây.', focus: {x: 0.72, y: 0.07, w: 0.25, h: 0.62}, icon: 'ram'},
      {label: 'KHỐI TẢN VRM', sub: 'ĐẦY ĐẶN', caption: 'Tản VRM đầy đặn.', focus: {x: 0.12, y: 0.08, w: 0.25, h: 0.45}, icon: 'vrm'},
      {label: 'KHE M.2', sub: 'GẮN SSD NVME', caption: 'Một khe M.2 cho SSD.', focus: {x: 0.3, y: 0.78, w: 0.4, h: 0.14}, icon: 'm2'},
    ],
  },
  {
    ...FEATURES_03,
    id: 'Features-Focus',
    variants: {...FEATURES_03.variants, features: 'split'},
    features: [{label: 'KHE RAM', sub: 'BỐN KHE DDR4', caption: 'Bốn khe RAM ngay đây.', focus: {x: 0.55, y: 0.15, w: 0.35, h: 0.45}, icon: 'ram'}],
    fit: undefined,
  },
];
