#!/bin/bash
# mux.sh <video.mp4> <out.mp4> : static gain to -15.5 LUFS + limiter; video stream copied (already final H.264 bt709)
set -e
A=${A:-../audio/mix.wav}
I=$(ffmpeg -hide_banner -nostats -i $A -af ebur128 -f null - 2>&1 | grep -A1 "Integrated loudness" | grep "I:" | tail -1 | awk '{print $2}')
G=$(python3 -c "print(round(-15.5 - ($I), 2))")
echo "measured $I LUFS, gain $G dB"
ffmpeg -v error -y -i "$1" -i $A -map 0:v -map 1:a -af "volume=${G}dB,alimiter=limit=0.82:attack=3:release=80:level=false" \
  -c:v copy -c:a aac -b:a 192k -ar 48000 -movflags +faststart -shortest "$2"
ls -la "$2"
