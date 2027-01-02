#!/bin/bash
# The copy of the forecast film for sharing: full HD, about 80 MB instead of 380 (Freegrass, 2 January 2027: "Immediately I wanted to download it so I could share it").
#   bash tools/film/small.sh film.mp4   makes film_small.mp4 beside it, in about five minutes
set -e; O="${1%.mp4}_small.mp4"; T="/tmp/half_made.mp4"; ffmpeg -y -loglevel error -i "$1" -vf "scale=-2:1080:flags=lanczos" -c:v libx264 -preset slow -crf 31 -maxrate 3800k -bufsize 7600k -pix_fmt yuv420p -g 60 -movflags +faststart -map_metadata 0 "$T"; mv "$T" "$O"; ls -la "$O"
