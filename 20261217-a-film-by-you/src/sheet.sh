#!/bin/bash
# sheet.sh <dir> <out.jpg> [cols] : contact sheet of jpgs in dir
d=$1; o=$2; c=${3:-4}
ffmpeg -v error -y -pattern_type glob -i "$d/f_*.jpg" -vf "scale=640:360,drawtext=fontfile=/mnt/c/Windows/Fonts/consola.ttf:text='%{metadata\:lavf.image2dec.source_basename}':x=6:y=6:fontsize=18:fontcolor=white:box=1:boxcolor=black@0.5,tile=${c}x0" -export_path_metadata 1 -frames:v 1 -q:v 3 "$o" 2>/dev/null || ffmpeg -v error -y -export_path_metadata 1 -pattern_type glob -i "$d/f_*.jpg" -vf "scale=640:360,drawtext=fontfile=/mnt/c/Windows/Fonts/consola.ttf:text='%{metadata\:lavf.image2dec.source_basename}':x=6:y=6:fontsize=18:fontcolor=white:box=1:boxcolor=black@0.5,tile=${c}x$(( ($(ls $d/f_*.jpg | wc -l) + c - 1) / c ))" -frames:v 1 -q:v 3 "$o"
