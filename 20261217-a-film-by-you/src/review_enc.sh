#!/bin/bash
# quick 720p review copy with sound: review_enc.sh <video> <out>
ffmpeg -v error -y -i "$1" -i ../audio/mix.wav -map 0:v -map 1:a -vf "scale=1280:720:in_range=full:out_range=tv:out_color_matrix=bt709,format=yuv420p" -c:v libx264 -preset veryfast -crf 20 -c:a aac -b:a 160k -shortest -movflags +faststart "$2"; ls -la "$2"
