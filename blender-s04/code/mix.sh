#!/bin/sh
# VO + synthesized SFX + score; score ducks under the voice; loudness -16 LUFS
cd "$(dirname "$0")"
ffmpeg -y -v error -i ../vo/vo_s04.wav -i sfx.wav -i music.wav -filter_complex \
"[0:a]aformat=sample_fmts=fltp:sample_rates=48000:channel_layouts=stereo,apad=whole_dur=64[vo];\
[1:a]aformat=sample_fmts=fltp:sample_rates=48000:channel_layouts=stereo,volume=0.6[sfx];\
[2:a]aformat=sample_fmts=fltp:sample_rates=48000:channel_layouts=stereo,volume=0.34[mus];\
[vo]asplit=2[vo1][vo2];[mus][vo1]sidechaincompress=threshold=0.04:ratio=8:attack=20:release=350[musd];\
[vo2][sfx][musd]amix=inputs=3:normalize=0,loudnorm=I=-16:TP=-1.5:LRA=11" -t 64 -ar 48000 -c:a aac -b:a 192k mix.m4a
ffmpeg -v info -i mix.m4a -af ebur128 -f null - 2>&1 | grep -E "^\s+I:" | tail -1
