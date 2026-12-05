#!/usr/bin/env bash
# يشغّل Luanti بلا واجهة على شاشة وهمية ويسجّلها بـ ffmpeg x11grab في MP4.
# الاستعمال: ./scripts/render_stage.sh <world_name> <seconds> <out.mp4>
set -euo pipefail

WORLD="${1:?world name}"
SECONDS="${2:?seconds}"
OUT="${3:?output mp4}"

: "${LUANTI:=luanti}"
: "${XVFB:=Xvfb}"
SCREEN="1920x1080x24"
DISPLAY_NUM="${DISPLAY_NUM:-:99}"

command -v "$LUANTI" >/dev/null || { echo "لم أجد $LUANTI؛ ثبّت luanti" >&2; exit 1; }
command -v "$XVFB"   >/dev/null || { echo "لم أجد $XVFB؛ ثبّت xvfb" >&2; exit 1; }
command -v ffmpeg    >/dev/null || { echo "لم أجد ffmpeg" >&2; exit 1; }

"$XVFB" "$DISPLAY_NUM" -screen 0 "$SCREEN" &
XVFB_PID=$!
trap 'kill "$XVFB_PID" 2>/dev/null || true' EXIT
sleep 1

export DISPLAY="$DISPLAY_NUM"
"$LUANTI" --gameid voxelibre --worldname "$WORLD" --go --noecd &
GAME_PID=$!
trap 'kill "$XVFB_PID" "$GAME_PID" 2>/dev/null || true' EXIT

sleep 5   # نمنح المحرّك وقتًا ليُنشئ المشهد قبل بدء التسجيل
ffmpeg -y -f x11grab -video_size "$SCREEN" -i "$DISPLAY_NUM" -r 24 -t "$SECONDS" \
  -c:v libx264 -preset veryfast -pix_fmt yuv420p "$OUT"

kill "$GAME_PID" 2>/dev/null || true
echo "تم: $OUT"
