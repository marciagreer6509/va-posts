#!/bin/sh
# VO + synthesized SFX + score; score ducks under the voice; loudness -16 LUFS (Reels/Shorts)
cd "$(dirname "$0")"
ffmpeg -y -v error -i ../vo_s03.mp3 -i sfx.wav -i music.wav -filter_complex \
"[0:a]aformat=sample_fmts=fltp:sample_rates=48000:channel_layouts=stereo,adelay=0|0,apad=whole_dur=60[vo];\
[1:a]aformat=sample_fmts=fltp:sample_rates=48000:channel_layouts=stereo,volume=0.62[sfx];\
[2:a]aformat=sample_fmts=fltp:sample_rates=48000:channel_layouts=stereo,volume=0.36[mus];\
[vo]asplit=2[vo1][vo2];[mus][vo1]sidechaincompress=threshold=0.04:ratio=8:attack=20:release=350[musd];\
[vo2][sfx][musd]amix=inputs=3:normalize=0,loudnorm=I=-16:TP=-1.5:LRA=11" -t 60 -ar 48000 -c:a aac -b:a 192k mix.m4a
ffmpeg -v info -i mix.m4a -af ebur128 -f null - 2>&1 | grep -E "^\s+I:" | tail -1
