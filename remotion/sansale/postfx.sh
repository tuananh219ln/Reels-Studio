#!/bin/sh
# Hậu kỳ: bloom + vignette + âm lượng -14 LUFS (đỉnh thật ≤ -3 dBTP trước khi mã hoá). Dùng: sh postfx.sh out/Mau01.mp4 out/Mau01_fx.mp4  (thêm ,noise=alls=4:allf=t trước format nếu muốn hạt phim)
# Âm thanh: nén nhẹ các đỉnh (nhạc nền + tiếng boom/ting/click chồng nhau), rồi chuẩn -14 LUFS với đỉnh thật tối đa -3 dBTP:
# chuẩn hoá một mình đo đỉnh ở -1,5 rồi mã hoá AAC cộng thêm 1–3 dB, ra 0 dBTP (QC cần ≤ -1). Bản 28 giây của tập có Tính năng
# từng ra 0,0 dBTP. Xem docs/decisions/2026-12-07-sansale-audio-peak.md. Từ khi có giọng đọc và nhạc chọn (2026-12-07-sansale-voice-music.md)
# hiệu ứng trong mẫu đã hạ đỉnh còn -6 dBFS và nền nhạc cài sẵn nâng lên; bộ nén vẫn giữ ngưỡng 0.1 (CI đo thử các ngưỡng khác bằng
# `python -m reels_api.sansale_audio_trial`).
AUDIO="acompressor=threshold=0.1:ratio=4:attack=3:release=60,loudnorm=I=-14:TP=-3:LRA=11"
ffmpeg -v error -y -i "$1" -filter_complex "[0:v]format=gbrp,split[a][b];[b]scale=270:480,gblur=sigma=12,scale=1080:1920,curves=all='0/0 0.5/0.12 1/1'[g];[a][g]blend=all_mode=screen:all_opacity=0.5,vignette=PI/5,format=yuv420p[v]" -map "[v]" -map 0:a -c:v libx264 -crf 21 -preset medium -af "$AUDIO" -c:a aac -b:a 192k "$2"
