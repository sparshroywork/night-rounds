#!/bin/sh
# contact sheet of spectrograms (linear to 12 kHz): sheet.sh out.png name name ...
o=$1;shift;t=$(mktemp -d);i=0;cd "$(dirname "$0")/work"
for f in "$@";do ffmpeg -v error -y -i $f.mp3 -filter_complex "aformat=channel_layouts=mono,showspectrumpic=s=250x200:legend=0:scale=log:fscale=lin:start=0:stop=10000:drange=80,pad=254:204:2:2:white" $t/$(printf %02d $i).png;i=$((i+1));done
ffmpeg -v error -y -i $t/%02d.png -vf tile=8x5 "$o"
