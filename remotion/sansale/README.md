# sansale: khuôn video "Săn Sale Build PC"

Project gốc (spec trong `SPEC.md`), dùng chung gói Remotion của `remotion/` (4.0.548). Không có package.json riêng,
chạy từ thư mục `remotion/`:

```bash
cd remotion && npm install
sh sansale/make-sfx.sh                                   # âm thanh mẫu vào sansale/public/ (cần ffmpeg)
npx remotion studio sansale/src/index.ts --public-dir=sansale/public
npx remotion render sansale/src/index.ts Mau02 out/Mau02.mp4 --crf=18 --public-dir=sansale/public
sh sansale/postfx.sh out/Mau02.mp4 out/Mau02_fx.mp4   # bloom + vignette + -14 LUFS
```

`.wav` và `public/main.png` nằm trong git (`make-sfx.sh` tạo lại được âm thanh); font Montserrat ở `public/fonts/` (OFL). Giá trong tập mẫu là số mẫu.

## Nhạc mẫu

`samples/minimal-techno-01.mp3` là 22 giây của "Minimal Techno 01" (Alejandro Magaña, Mixkit, giấy phép Mixkit Free Music, dùng thương mại được: https://mixkit.co/license/#musicFree), chỉ để CI thử nhạc chọn từ thư viện (ngắn hơn video nên thử luôn chỗ lặp nối). Không phải nhạc của kênh.
