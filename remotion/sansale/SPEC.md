# SPEC — Khuôn video "Săn Sale" (Remotion): Build PC + Review đơn

Tài liệu mô tả toàn bộ khuôn video: cài đặt, cấu trúc, dữ liệu, màu, kiểu chuyển động, hiệu ứng, âm thanh, render. Đọc từ trên xuống là dựng lại được từ đầu.

---

## 1. Mục tiêu

- Video dọc ngắn (TikTok / Reels / Shorts), 2 dạng dùng chung khuôn:
  - **Build PC** (`series: 'buildpc'`): mỗi tập săn 1 linh kiện giá tốt, cuối cùng ráp thành 1 bộ PC.
  - **Review đơn** (`series: 'review'`): 1 sản phẩm lẻ (linh kiện rời, bàn phím, chuột…). Cảnh tiến độ được thay bằng cảnh **Đánh giá nhanh**, phần kết là **kêu gọi xem link**.
- **Mỗi tập chỉ điền 1 object dữ liệu** → render ra video.
- **Đa dạng:** 10 bộ màu × 4 kiểu mở đầu × 4 kiểu sản phẩm × 3 kiểu giá × 2 kiểu kết × 4 kiểu chuyển cảnh, phối tự do.
- Giữ nhận diện chung: nền lưới, neon, chữ đậm, tag "SĂN SALE BUILD PC · TẬP xx".

## 2. Thông số video

| Mục | Giá trị |
|---|---|
| Kích thước | 1080 × 1920 (9:16) |
| FPS | 30 |
| Độ dài | 450 frame = 15 giây |
| Font | Thân bài: Montserrat. Tiêu đề: đổi theo bộ màu (Montserrat, Chakra Petch, Bai Jamjuree, Be Vietnam Pro, Oswald, Lexend, Bungee). Tất cả nằm trong `public/fonts/`, đủ dấu tiếng Việt, giấy phép OFL |
| Codec xuất | H.264 + AAC (`.mp4`) |

## 3. Cài đặt

Yêu cầu: **Node.js ≥ 18**, **ffmpeg** (chỉ cần cho tạo SFX và hậu kỳ). Font đã kèm sẵn trong `public/fonts/`, không cần cài.

```bash
npm install          # cài remotion 4.0.300, @remotion/cli, react 18.3.1
npm run sfx          # tạo âm thanh mẫu vào public/ (cần ffmpeg)
npm run studio       # mở Remotion Studio để xem trước, sửa dữ liệu thấy ngay
```

- Remotion tự tải Chrome Headless lần render đầu. Nếu mạng chặn, trỏ tới Chrome có sẵn: `--browser-executable=/đường/dẫn/chrome`.
- Font: `src/font.ts` nạp `public/fonts/Montserrat.ttf` bằng `FontFace` + `delayRender`, không cần mạng. Mọi component (kể cả chữ trong SVG ở `Art.tsx`) dùng hằng `FONT` từ file này. **Font tiêu đề đổi theo bộ màu (mục 7.1). Nếu đổi sang `@remotion/google-fonts` thì bắt buộc thêm `subsets: ['latin','latin-ext','vietnamese']`**, thiếu là các chữ Ệ, Ế, ỉ, ệ bị rơi sang font khác.
- **Giấy phép Remotion:** miễn phí cho cá nhân và công ty ≤ 3 người; công ty lớn hơn cần mua license (xem remotion.dev).

## 4. Cấu trúc thư mục

```
sansale/
├─ package.json
├─ SPEC.md               ← tài liệu này
├─ make-sfx.sh           ← tạo âm thanh mẫu bằng ffmpeg
├─ postfx.sh             ← hậu kỳ bloom + vignette
├─ public/               ← ảnh + âm thanh (gọi bằng staticFile('ten.file'))
│  ├─ main.png           ← ảnh main TUF (800×800)
│  ├─ fonts/Montserrat.ttf, fonts/OFL.txt
│  ├─ fonts/chakra|bai|bevn|oswald|lexend|bungee/  ← woff2 (latin, latin-ext, vietnamese) + LICENSE.txt
│  └─ beat.wav, boom.wav, whoosh.wav, ting.wav, click.wav, kaching.wav, ticks.wav
└─ src/
   ├─ index.ts           ← registerRoot
   ├─ Root.tsx           ← đăng ký composition: Demo, các tập (EPISODES), 10 mẫu (TEMPLATES)
   ├─ episodes.ts        ← ★ DỮ LIỆU: kiểu Episode, các tập, 10 mẫu
   ├─ themes.ts          ← ★ 10 BỘ MÀU + hàm rgba()
   ├─ Episode.tsx        ← khung video: nền, phụ đề, timeline, âm thanh, cảnh gốc
   ├─ Review.tsx         ← cảnh "Đánh giá nhanh" (ReviewVerdict) + phần kết OutroCta
   ├─ Variants.tsx       ← kiểu bổ sung: scramble, depth, orbit, blueprint, tag, blinds
   ├─ Fx.tsx             ← hiệu ứng kiểu After Effects: Rays, Sparks, Flare, StripeWipe, IrisWipe, chroma
   ├─ Art.tsx            ← minh hoạ linh kiện (ảnh thật hoặc SVG vẽ tay)
   └─ Demo.tsx           ← bản demo đầu tiên (giữ để tham khảo)
```

## 5. Timeline (frame toàn cục, 30fps)

| Cảnh | Frame | Giây | Nội dung |
|---|---|---|---|
| 1. Hook | 0 – 77 | 0 – 2,6 | 3 dòng chữ hook, xuất hiện ở frame **5 / 22 / 38** |
| 2. Sản phẩm | 77 – 180 | 2,6 – 6 | Ảnh linh kiện + tên gõ chữ + thông số |
| 3. Giá | 180 – 300 | 6 – 10 | Giá cũ → giá deal → tiết kiệm → tem |
| 3b. Tính năng (buildpc, tuỳ chọn) | 300 – … | +3,2 s mỗi cảnh | 0–3 cảnh một tính năng (4,0 s nếu phụ đề dài hơn 12 từ), rồi cảnh "Hợp với ai" 3,0 s |
| 4. Tiến độ (buildpc) | 300 – 418 | 10 – 14 | Bảng 8 ô, mở khoá ô của tập, thanh nhiệm vụ |
| 4. Đánh giá (review) | 300 – 418 | 10 – 14 | Ưu điểm, nhược điểm, "hợp với", vòng điểm /10 |
| 5. Kết | 418 – 450 | 14 – 15 | Teaser tập sau hoặc bình chọn |

**Mốc dùng chung (đừng đổi lệch nhau, âm thanh và hiệu ứng bám vào đây):**

- `IMPACTS = [5, 22, 38, 256, 272, 355, 422]` → rung màn hình + tách màu.
- `GLITCHES = [72, 177, 297, 418]` → chuyển cảnh + tiếng whoosh (whoosh đặt sớm 4 frame).
- Trong cảnh Giá (frame cục bộ, 0 = frame 180): gạch giá cũ 28–38, giá deal vào 42, **giá chốt 76** (= 256 toàn cục), thanh tiết kiệm 82–112, tem **92** (= 272).
- Trong cảnh Tiến độ (0 = frame 300): ổ khoá rung 33–55, **mở khoá 55** (= 355), thanh nhiệm vụ 68–92, kết bắt đầu 118 (= 418).
- Trong cảnh Đánh giá (0 = frame 300): ưu điểm vào ở 10/20/30, nhược điểm 42, "hợp với" 50–60, **điểm chốt 55** (= 355, vòng điểm chạy từ 33), kết 118.
- Có cảnh chèn (tổng `E` frame, `extraFrames` trong `episodes.ts`): mọi mốc từ frame 300 trở đi dời `E` frame, `GLITCHES` thêm một mốc trước mỗi cảnh chèn, độ dài video = 450 + `E` (`calculateMetadata` trong `Root.tsx`), nhạc nền lặp.
- Phụ đề karaoke: 4 khung `[2–74] [80–176] [184–296] [304–446]`, mỗi khung 1 câu, chữ sáng lần lượt chia đều thời gian.

> Lưu ý: trong `<Sequence from={X}>`, `useCurrentFrame()` trả về frame **cục bộ** (bắt đầu từ 0).

## 6. Dữ liệu một tập (`src/episodes.ts`)

```ts
{
  id: 'Tap02-CPU',              // tên composition (không dấu, không khoảng trắng)
  tap: 2,                       // số tập → "TẬP 02"
  theme: 'cyberTim',            // khoá trong THEMES
  variants: {hook: 'slide', product: 'specs', price: 'bars', outro: 'poll'},
  fx: {transition: 'iris', rays: true, sparks: true, flare: true, chroma: true},
  slot: 'CPU',                  // ô mở khoá: MAINBOARD | CPU | GPU | RAM | SSD | PSU | COOLER | CASE
  art: 'cpu',                   // 'main' (ảnh public/main.png) | 'cpu' | 'ram' | 'ssd' (SVG)
  hook: ['CPU 6 NHÂN', 'GIẢM', '550K?!'],      // 3 dòng hook, dòng 3 là dòng nhấn
  brand: 'INTEL CORE *I5-12400F*',             // *...* = tô màu phụ
  shortName: 'i5-12400F',                      // tên ngắn trong ô tiến độ
  callout: {label: 'LGA1700', sub: 'KHỚP MAIN TUF B760M'},  // nhãn chỉ vào sản phẩm
  specs: ['6 NHÂN / 12 LUỒNG', 'BOOST 4.4 GHZ', 'SOCKET LGA1700'], // đúng 3 dòng
  dims: ['244 MM', '244 MM'],   // (tuỳ chọn) kích thước cho kiểu 'blueprint'
  oldPrice: 2900000,            // giá sàn khác (VND)
  dealPrice: 2350000,           // giá deal (VND)
  stamp: 'GIÁ SỐC',             // chữ trên tem
  owned: [MAIN],                // các món đã săn ở tập trước (hiện sáng trong bảng)
  next: 'RAM',                  // teaser tập sau (outro 'teaser')
  poll: ['RAM', 'SSD'],         // 2 lựa chọn (outro 'poll')
  captions: [ '...hook...', '...sản phẩm...', '...giá...', '...kết...' ],  // 4 câu phụ đề
}
```

**Thêm cho Review đơn:**

```ts
{
  id: 'Review-AulaAU75', tap: 0, series: 'review', theme: 'aurora',
  variants: {hook: 'depth', product: 'orbit', price: 'tag', outro: 'cta'},
  slot: '', art: 'keyboard',                    // slot, owned, next, poll để trống
  review: {
    pros: ['Gõ êm, đầm nhờ gasket', 'Hot-swap, thay switch dễ', '3 mode, pin 4000mAh'],  // tối đa 3
    cons: ['Bật LED pin chỉ ~22 giờ'],                                                   // 1 (tối đa 2)
    fit: ['Chơi game', 'Văn phòng', 'Mới chơi phím cơ'],                                 // 2–3 nhãn ngắn
    score: 8.5,                                                                          // thang 10, ý kiến kênh
  },
  cta: ['LINK DEAL', 'Ở BÌNH LUẬN'],            // 2 dòng phần kết
  ...các trường còn lại như Build PC
}
```

- Nhãn đầu video tự đổi thành "SĂN DEAL · REVIEW NHANH" (thay cho "SĂN SALE BUILD PC · TẬP xx").
- Nhược điểm luôn màu đỏ cố định, không theo bộ màu, để không bị hiểu nhầm là ưu điểm.
- Mỗi dòng ưu/nhược nên ≤ 26 ký tự để nằm trên 1 dòng.

Tự tính, không cần điền: tiết kiệm = `oldPrice − dealPrice`, % giảm, `+xxxK`, tổng đã tiết kiệm (cộng `owned[].saved`), số món `n/8`.

Món đã săn (`Owned`): `{slot, name, price, saved, art}` — khai báo 1 lần (ví dụ `MAIN`, `CPU`, `RAM`) rồi đưa vào `owned` của các tập sau.

⚠️ **Giá trong các tập 02–04 hiện là số mẫu**, thay bằng giá thật trước khi đăng.

## 7. Bộ màu (`src/themes.ts`)

Mỗi bộ có 4 vai trò:

- `bg`: nền.
- `primary`: màu chủ đạo — neon, vòng, gạch giá, ô đã săn.
- `secondary`: màu phối — giá deal, mở khoá, thanh tiết kiệm.
- `highlight`: điểm nhấn — chữ karaoke đang đọc, tem, `+xxxK`.

Chữ chính luôn trắng; dòng nhấn dùng gradient `primary → secondary`.

| Khoá | Tên | bg | primary | secondary | highlight | Font tiêu đề |
|---|---|---|---|---|---|---|
| `doNeon` | Đỏ Neon | #050505 | #ff2a3d | #3dff8a | #ffb627 | Montserrat |
| `cyberTim` | Cyber Tím–Xanh | #06040d | #9b5cff | #22e3ff | #ff4fd8 | Chakra Petch |
| `hoPhach` | Hổ Phách | #0a0603 | #ff7a1a | #ffe14d | #ff3d6e | Bungee |
| `bangLanh` | Băng Lạnh | #020810 | #2ea8ff | #b6ff3b | #ffffff | Bai Jamjuree |
| `synthwave` | Synthwave | #0b0310 | #ff2d95 | #ffd23f | #2de2ff | Lexend |
| `matrix` | Ma Trận | #020803 | #00ff66 | #d4ff00 | #ffffff | Chakra Petch |
| `vangDen` | Vàng Đen | #070605 | #d4a64a | #fff3d1 | #ff5a3c | Oswald |
| `hoangHon` | Hoàng Hôn | #0d0508 | #ff5e5b | #ffb86b | #c77dff | Be Vietnam Pro |
| `aurora` | Cực Quang | #02080a | #00e5c7 | #8f7cff | #ffe066 | Lexend |
| `tokyo` | Tokyo Night | #07030a | #ff3fa4 | #3ff0ff | #fff200 | Bungee |

Thêm màu mới: thêm 1 dòng vào `THEMES`, giữ tương phản cao giữa `primary` và `secondary`.

### 7.1 Font tiêu đề

Mỗi bộ màu có trường `font` (khoá font tiêu đề). Font tiêu đề áp cho hook, giá, tiêu đề cảnh, tem, phần kết; phụ đề và nhãn nhỏ luôn là Montserrat cho dễ đọc.

| Khoá | Font | Hệ số cỡ `k` | Cảm giác |
|---|---|---|---|
| `montserrat` | Montserrat | 1 | Mặc định, đậm, tròn |
| `chakra` | Chakra Petch | 0.95 | Góc cạnh, gaming |
| `bai` | Bai Jamjuree | 1 | Hiện đại, công nghệ |
| `bevn` | Be Vietnam Pro | 0.95 | Font Việt, rõ ràng |
| `oswald` | Oswald | 1.15 | Cao, hẹp, mạnh |
| `lexend` | Lexend | 0.9 | Tròn, rộng |
| `bungee` | Bungee | 0.74 | Chữ khối kiểu biển hiệu, rất rộng |

Cách hoạt động:

- `EpisodeVideo` gắn biến CSS `--hf` (họ font) và `--hk` (hệ số) theo `theme.font` (hàm `headVars`).
- Chữ tiêu đề dùng `fontFamily: HF` và `fontSize: hk(140)` (= `calc(140px * var(--hk))`). Font rộng có `k` nhỏ để không tràn khung.
- Thêm font mới:
  1. Chọn font có subset `vietnamese` (ví dụ trên Fontsource hoặc Google Fonts).
  2. Bỏ các file woff2 (latin, latin-ext, vietnamese) vào `public/fonts/<khoá>/`.
  3. Thêm 1 mục vào `src/fontFiles.ts`, mỗi file kèm `weight` và `unicodeRange` lấy từ file CSS của font.
  4. Đặt `font: '<khoá>'` cho bộ màu.
  5. Chỉnh `k` sao cho dòng hook dài nhất không chạm mép.
- Font chỉ có 1 độ đậm (như Bungee) thì đăng ký dải `100 900`. Font nhiều độ đậm thì dùng 2 file: dải `100 749` (đậm vừa) và `750 900` (đậm nhất).

## 8. Kiểu chuyển động (`variants`)

### 8.1 Hook (`hook`)

| Kiểu | Mô tả |
|---|---|
| `slam` | 3 dòng phóng từ to → vừa, nảy spring; dòng 3 gradient phát sáng |
| `slide` | Dòng 1 trượt từ trái (nghiêng), thanh gradient quét ngang làm nền dòng 2, dòng 3 trượt từ phải |
| `scramble` | Ký tự ngẫu nhiên "giải mã" dần thành chữ thật; khung HUD 4 góc thu vào; đường quét ngang |
| `depth` | Chữ bay từ xa (scale 0.05 → 1, mờ → nét); vệt tốc độ toả từ tâm |

### 8.2 Sản phẩm (`product`)

| Kiểu | Mô tả |
|---|---|
| `tilt` | Ảnh bay lên, nghiêng 3D xoay chậm, tia sáng quét, vòng neon dưới chân, đường chỉ + nhãn `callout` |
| `specs` | Ảnh zoom từ cận cảnh ra; 3 thẻ `specs` lật vào ở frame 40/50/60 (cục bộ) |
| `orbit` | Ảnh ở giữa lắc nhẹ; 3 thẻ `specs` bay vòng elip quanh ảnh (thẻ ở sau thì mờ/nhỏ hơn) |
| `blueprint` | Lưới bản vẽ; ảnh hiện dần từ trên xuống theo đường quét; đường đo `dims` ngang/dọc; nhãn `callout` |

Mọi kiểu đều có tên sản phẩm `brand` gõ chữ (frame cục bộ 15–45).

### 8.3 Giá (`price`)

| Kiểu | Mô tả |
|---|---|
| `slot` | Giá cũ bị gạch rồi rơi xuống; từng chữ số giá deal quay như máy đánh bạc, dừng lần lượt; vòng nổ |
| `bars` | Hai cột "Sàn khác" và "Deal này" mọc lên theo tỉ lệ giá; huy hiệu `-xx%` bật ra |
| `tag` | Thẻ giá treo dây rơi xuống, đung đưa; mặt trước giá cũ bị gạch, lật 3D ra mặt sau giá deal + `-xx%` |

Cả 3 kiểu đều kết thúc bằng thanh **TIẾT KIỆM**, chữ `+xxxK` bay lên và **tem** `stamp`.

### 8.4 Kết (`outro`)

Build PC: phần kết nằm trong cảnh Tiến độ. Review đơn: nằm trong cảnh Đánh giá. Cả hai đều bắt đầu ở frame 418.

| Kiểu | Mô tả |
|---|---|
| `teaser` | "TẬP xx SĂN / `next`?" đập vào giữa màn hình |
| `cta` | 2 dòng `cta` (ví dụ "LINK DEAL / Ở BÌNH LUẬN") + mũi tên nhún chỉ xuống. Hợp cho Review đơn, dùng được cả Build PC |
| `poll` | "TẬP SAU SĂN GÌ?" + 2 thẻ `poll` (1/2) + "BÌNH LUẬN 1 HOẶC 2 NHÉ!" |

### 8.5 Chuyển cảnh (`fx.transition`)

| Kiểu | Mô tả |
|---|---|
| `glitch` | Chớp trắng + dải RGB lệch ngang (7 frame) |
| `stripes` | 4 dải chéo nhiều màu quét qua màn hình |
| `iris` | 3 vòng tròn màu nở từ tâm |
| `blinds` | 10 rèm ngang chạy xen kẽ trái/phải |

## 9. Hiệu ứng kiểu After Effects (`fx`, file `Fx.tsx`)

Tất cả viết bằng code, không cần After Effects.

| Cờ | Hiệu ứng | Khi nào |
|---|---|---|
| `rays` | Tia sáng thể tích xoay sau sản phẩm (2 lớp conic gradient, mask tròn) | Cảnh sản phẩm |
| `sparks` | Tia lửa bung ra có trọng lực + vệt kéo | Giá chốt (256), mở khoá (355) |
| `flare` | Lens flare anamorphic quét ngang + bóng mờ | Frame 38, 160, 256, 355 |
| `chroma` | Tách màu đỏ/xanh lúc va chạm | Các mốc `IMPACTS` |

Luôn bật (không cần cờ):

- Nền lưới trôi, quầng màu đập theo nhịp (mỗi 15 frame).
- Đường quét ngang, 45 hạt sáng bay lên.
- Camera zoom thở + rung ở các mốc `IMPACTS`.

**Hậu kỳ** (`postfx.sh`, ffmpeg): bloom (làm mờ bản thu nhỏ rồi trộn screen 50%) + vignette + chuẩn hoá âm lượng về −14 LUFS (mức TikTok/Reels/YouTube). Muốn thêm hạt phim thì thêm `noise`, nhưng file sẽ nặng gấp ~8 lần.

**Ghép tài nguyên After Effects thật (tuỳ chọn):** xuất từ AE ra video nền trong suốt (`.webm` VP9 alpha hoặc ProRes 4444), bỏ vào `public/`, rồi chèn `<Sequence from={mốc}><OffthreadVideo src={staticFile('x.webm')} transparent /></Sequence>` lên trên cùng.

### 9.1 Lưu ý kỹ thuật (đã gặp lỗi thật)

- **Chữ gradient** (`background-clip: text`): KHÔNG đặt `filter`, `transform` hay `blur` trên cùng phần tử có `background-clip: text`. Khi render video, Chrome sẽ vẽ thành **khối màu đặc** (ảnh tĩnh `remotion still` thì vẫn đúng nên khó phát hiện). Luôn dùng 2 lớp: lớp ngoài giữ glow/transform, lớp trong chỉ có gradient + `WebkitTextFillColor: transparent` (xem `GradText` trong `Episode.tsx` và `G` trong `Variants.tsx`).
- **Không dùng ký tự ngoài bảng chữ của font** (★ ✓ ▌ emoji…): image worker không có font chứa chúng nên Chrome vẽ ô vuông. Ký hiệu nào cũng vẽ bằng SVG/CSS (`src/Glyphs.tsx`: `Star`, `Tick`, `Caret`). `api/tests/test_sansale_glyphs.py` quét `src/*.tsx` và báo lỗi nếu có ký tự ngoài Latin, Latin mở rộng, tiếng Việt và dấu câu thông thường.
- Kiểm tra hiệu ứng bằng `remotion render --frames=a-b` (render đoạn ngắn), đừng chỉ dùng `remotion still`.

## 10. Âm thanh

| File | Dùng ở |
|---|---|
| `beat.wav` | Nhạc nền 120 BPM, chạy suốt, volume 0.45 |
| `boom.wav` | Hook 5/22/38, tem 272, mở khoá 355, kết 422 |
| `whoosh.wav` | Trước mỗi chuyển cảnh (GLITCHES − 4) |
| `ting.wav` | Nhãn/thông số xuất hiện (127, hoặc 117/127/137 với `specs`), thanh nhiệm vụ 390 |
| `ticks.wav` | Số đang quay (222 với `slot`, 190 với `bars`) |
| `kaching.wav` | Giá chốt 256, mở khoá 357 |
| `click.wav` | Ổ khoá rung 335/343/350 |

Âm thanh hiện tại do `make-sfx.sh` tự tạo để thử. Khi đăng thật, thay bằng nhạc/SFX có quyền sử dụng (giữ nguyên tên file là xong).

**Giọng đọc (tuỳ chọn):** thêm `public/voice-tapXX.mp3`, chèn `<Audio src={staticFile(...)} />` và hạ `beat.wav` xuống ~0.2. Chỉnh 4 câu `captions` cho khớp lời đọc.

## 11. Render

```bash
# xem trước
npm run studio

# render 1 tập / 1 mẫu
npx remotion render src/index.ts Tap02-CPU out/Tap02-CPU.mp4 --crf=18
npx remotion render src/index.ts Mau07 out/Mau07.mp4 --crf=18

# chụp 1 khung để kiểm tra nhanh
npx remotion still src/index.ts Mau07 out/check.png --frame=265

# hậu kỳ bloom + vignette
sh postfx.sh out/Mau07.mp4 out/Mau07_fx.mp4
```

Tuỳ chọn hay dùng: `--concurrency=N` (số luồng, tối đa = số nhân CPU), `--scale=0.5` (render nhỏ để duyệt nhanh), `--frames=180-300` (chỉ render một đoạn).

## 12. Quy trình làm tập mới (Review đơn làm tương tự, thêm vào mảng `REVIEWS`)

1. Chuẩn bị ảnh sản phẩm PNG tách nền, vuông (≥ 800×800), bỏ vào `public/`.
   - Với ảnh mới, thêm 1 nhánh trong `Art.tsx`, ví dụ `kind === 'gpu'` → `<Img src={staticFile('gpu.png')} …/>`, và thêm `'gpu'` vào type `Art`.
2. Khai báo món vừa săn của tập trước dạng `Owned` (để tập này hiện trong bảng tiến độ).
3. Thêm 1 object vào `EPISODES`:
   - Chọn `theme` và `variants` **khác tập trước** để không lặp.
   - Điền giá thật, `hook`, `captions`.
4. Chạy `npm run studio` để xem, rồi render và chạy `postfx.sh`.
5. Kiểm tra lại chính tả, giá và tên sản phẩm trước khi đăng.

## 13. Danh sách composition có sẵn

- `Demo`: bản demo đầu tiên.
- `Tap02-CPU`, `Tap03-RAM`, `Tap04-SSD`: các tập mẫu (giá mẫu).
- `Mau01` … `Mau10`: 10 mẫu, cùng dữ liệu main TUF.
- `Review-AulaAU75`: mẫu Review đơn bàn phím Aula AU75 (giá lấy từ các shop VN đầu 12/2026: 1.119.000–1.399.000đ; điểm 8,5 là ví dụ, sửa trước khi đăng). Ảnh bàn phím là SVG vẽ chung chung (`art: 'keyboard'`), nên thay bằng ảnh PNG thật.

| Mẫu | Màu | Hook | Sản phẩm | Giá | Kết | Chuyển cảnh |
|---|---|---|---|---|---|---|
| 01 | doNeon | slam | tilt | slot | teaser | glitch |
| 02 | cyberTim | slide | specs | bars | poll | iris |
| 03 | hoPhach | scramble | orbit | tag | teaser | stripes |
| 04 | bangLanh | depth | blueprint | slot | poll | blinds |
| 05 | synthwave | slam | orbit | bars | teaser | stripes |
| 06 | matrix | scramble | blueprint | slot | poll | glitch |
| 07 | vangDen | depth | tilt | tag | teaser | iris |
| 08 | hoangHon | slide | orbit | slot | poll | blinds |
| 09 | aurora | scramble | specs | tag | teaser | iris |
| 10 | tokyo | depth | blueprint | bars | poll | stripes |

## 14. Mở rộng

- **Thêm kiểu cảnh mới:**
  1. Viết component trong `Variants.tsx`, nhận `{ep, t, fx}`.
  2. Giữ các mốc thời gian ở mục 5.
  3. Thêm tên kiểu vào type `variants` trong `episodes.ts`.
  4. Thêm nhánh chọn trong `EpisodeVideo` (`Episode.tsx`).
- **Đổi độ dài video:** sửa `durationInFrames` trong `Root.tsx`, đồng thời dời `IMPACTS`, `GLITCHES`, khung phụ đề `WIN` và các `<Sequence>`.
- **Khổ ngang 16:9:** đổi `width/height` trong `Root.tsx`, rồi chỉnh lại các toạ độ `top/left` (đang tính cho 1080×1920).
