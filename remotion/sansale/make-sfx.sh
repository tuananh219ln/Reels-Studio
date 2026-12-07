#!/bin/sh
# Tạo âm thanh mẫu bằng ffmpeg vào thư mục public/ (thay bằng âm thanh có bản quyền khi đăng thật)
cd "$(dirname "$0")/public" || exit 1
ffmpeg -v error -y -f lavfi -i "anoisesrc=d=0.5:c=pink:a=0.6" -af "highpass=f=300,lowpass=f=4000,afade=t=in:d=0.25,afade=t=out:st=0.25:d=0.25" whoosh.wav
ffmpeg -v error -y -f lavfi -i "aevalsrc='0.4*(sin(2*PI*1760*t)+0.6*sin(2*PI*2640*t))*exp(-6*t)':d=0.7" ting.wav
ffmpeg -v error -y -f lavfi -i "aevalsrc='0.9*sin(2*PI*(45+80*exp(-20*t))*t)*exp(-5*t)+0.3*(random(0)*2-1)*exp(-30*t)':d=0.8" boom.wav
ffmpeg -v error -y -f lavfi -i "aevalsrc='0.5*(random(0)*2-1)*exp(-40*t)+0.3*sin(2*PI*3200*t)*exp(-25*t)':d=0.25" click.wav
ffmpeg -v error -y -f lavfi -i "aevalsrc='0.35*(sin(2*PI*2093*t)*exp(-5*t)+sin(2*PI*2637*max(t-0.09,0))*exp(-5*max(t-0.09,0))*gte(t,0.09))+0.2*(random(0)*2-1)*exp(-35*t)':d=0.9" kaching.wav
ffmpeg -v error -y -f lavfi -i "aevalsrc='0.08*sin(2*PI*900*t)*exp(-60*mod(t,0.06))':d=1.2" ticks.wav
ffmpeg -v error -y -f lavfi -i "aevalsrc='0.7*sin(2*PI*(48+70*exp(-25*mod(t,0.5)))*mod(t,0.5))*exp(-7*mod(t,0.5))+0.12*(random(0)*2-1)*exp(-45*mod(t+0.25,0.5))+0.06*(random(0)*2-1)*exp(-60*mod(t,0.125))':d=16" -af "highpass=f=30" beat.wav
echo "Đã tạo SFX trong public/"
# Đỉnh của mỗi hiệu ứng tối đa -6 dBFS (nhạc nền beat.wav không đụng tới): các tiếng boom/ting/click chồng lên nhau và lên giọng đọc
# không đẩy đỉnh cả video lên, nên bộ nén ở hậu kỳ ít phải ép. Chạy lại được: file đã dưới -6 dBFS thì giữ nguyên.
for name in whoosh ting boom click kaching ticks; do
  peak=$(ffmpeg -hide_banner -nostats -i "$name.wav" -af volumedetect -f null - 2>&1 | sed -n 's/.*max_volume: \(-\{0,1\}[0-9.]*\) dB.*/\1/p')
  gain=$(awk "BEGIN{ if ($peak > -6) print -6 - ($peak); else print 0 }")
  if [ "$gain" != "0" ]; then
    ffmpeg -v error -y -i "$name.wav" -af "volume=${gain}dB" "$name.tmp.wav" && mv "$name.tmp.wav" "$name.wav"
  fi
done
