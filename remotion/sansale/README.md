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

Nhạc thử cho mẫu có giọng không nằm trong git: `samples/make-test-music.sh` tạo bằng ffmpeg đoạn 22 giây (120 BPM, trống nền mỗi nhịp, hợp âm Am – F – C – G mỗi ô nhịp 2 giây) để nghe chỗ nối vòng lặp và mức hạ nhạc khi có giọng. Không có nhạc của bên thứ ba trong repo (repo công khai); nhạc thật của kênh chọn từ thư viện trong app.
