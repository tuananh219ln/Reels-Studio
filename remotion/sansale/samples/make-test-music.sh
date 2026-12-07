#!/bin/sh
# Makes the 22 s test track CI lays under the voice samples: 120 BPM, a kick on every beat, a hat off the beat and an
# Am - F - C - G chord stab, one chord per 2 s bar. 22 s is 11 bars, so the loop join falls on a chord change (C to Am):
# easy to hear, which is what the sample is for (the loop join and the ducking under the voice). Made by ffmpeg, so the
# repository holds no third-party music. Usage: make-test-music.sh <out.mp3>
out="${1:?usage: make-test-music.sh <out.mp3>}"
kick='0.7*sin(2*PI*(48+70*exp(-25*mod(t,0.5)))*mod(t,0.5))*exp(-7*mod(t,0.5))'
hat='0.12*(random(0)*2-1)*exp(-45*mod(t+0.25,0.5))'
# bar k = floor(t/2) mod 4 picks the chord; notes in Hz: Am (A3 C4 E4), F (F3 A3 C4), C (C4 E4 G4), G (G3 B3 D4)
chord() { echo "eq(mod(floor(t/2),4),$1)*(sin(2*PI*$2*t)+sin(2*PI*$3*t)+sin(2*PI*$4*t))"; }
stab="0.1*exp(-3*mod(t,1))*($(chord 0 220 261.63 329.63)+$(chord 1 174.61 220 261.63)+$(chord 2 261.63 329.63 392)+$(chord 3 196 246.94 293.66))"
ffmpeg -v error -y -f lavfi -i "aevalsrc='$kick+$hat+$stab':d=22:s=44100" -af "highpass=f=30,alimiter=limit=0.7" -c:a libmp3lame -b:a 128k "$out"
