#!/bin/sh
# v2 (15 Dec, Bob: "no words audible at the start"): the VOICE leads. Voice: high-pass, presence lift, gentle compression.
# Music -8 dB vs v1 + a dip at 1-4 kHz + hard ducking; effects ducked under the voice as well. Loudness -14 LUFS.
cd "$(dirname "$0")"
ffmpeg -y -v error -i ../vo/vo_s04.wav -i sfx.wav -i music.wav -filter_complex \
"[0:a]aformat=sample_fmts=fltp:sample_rates=48000:channel_layouts=stereo,highpass=f=85,equalizer=f=250:t=q:w=1:g=-2,equalizer=f=3200:t=q:w=1.2:g=3,\
acompressor=threshold=0.1:ratio=3:attack=5:release=90:makeup=1.6,apad=whole_dur=64.2[vo];\
[vo]asplit=3[vo1][vo2][vo3];\
[1:a]aformat=sample_fmts=fltp:sample_rates=48000:channel_layouts=stereo,volume=0.45[sfx];\
[2:a]aformat=sample_fmts=fltp:sample_rates=48000:channel_layouts=stereo,volume=0.14,equalizer=f=2200:t=o:w=1.6:g=-6[mus];\
[sfx][vo1]sidechaincompress=threshold=0.03:ratio=5:attack=10:release=250[sfxd];\
[mus][vo2]sidechaincompress=threshold=0.02:ratio=12:attack=15:release=400[musd];\
[vo3][sfxd][musd]amix=inputs=3:normalize=0,loudnorm=I=-14:TP=-1.5:LRA=11" -t 64 -ar 48000 -c:a aac -b:a 192k mix.m4a
ffmpeg -v info -i mix.m4a -af ebur128 -f null - 2>&1 | grep -E "^\s+I:" | tail -1
