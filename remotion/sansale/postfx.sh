#!/bin/sh
# Hậu kỳ: bloom + vignette + âm lượng -14 LUFS. Dùng: sh postfx.sh out/Mau01.mp4 out/Mau01_fx.mp4  (thêm ,noise=alls=4:allf=t trước format nếu muốn hạt phim)
ffmpeg -v error -y -i "$1" -filter_complex "[0:v]format=gbrp,split[a][b];[b]scale=270:480,gblur=sigma=12,scale=1080:1920,curves=all='0/0 0.5/0.12 1/1'[g];[a][g]blend=all_mode=screen:all_opacity=0.5,vignette=PI/5,format=yuv420p[v]" -map "[v]" -map 0:a -c:v libx264 -crf 21 -preset medium -af "loudnorm=I=-13:TP=-1.5:LRA=11" -c:a aac -b:a 192k "$2"
