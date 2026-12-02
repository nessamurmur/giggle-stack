#!/usr/bin/env bash
# Script to verified video in one command: narrate -> record -> edit -> verify -> contact sheet.
# Usage: make_video.sh <scenes.json> <out.mp4> [head-sha]
# Writes <out.mp4>, <out>.srt, <out>.jpg (poster), <out>.sheet.jpg (6 frames), <out>.verify.json, and a work dir <out>.work/.
set -euo pipefail
HERE="$(cd "$(dirname "$0")" && pwd)"
export MVV_HOME="${MVV_HOME:-$HOME/.cache/make-verification-video}"
case "${2:-}" in
  -*) echo "The output name must not start with a dash." >&2; exit 1 ;;
  *.mp4) ;;
  *) echo "The output name must end in .mp4." >&2; exit 1 ;;
esac
SCRIPT="$(realpath -- "$1")"; OUT="$(realpath -m -- "$2")"; SHA="${3:-}"
WORK="${OUT%.*}.work"; BASE="${OUT%.*}"
[ -x "$MVV_HOME/venv/bin/python" ] && [ -f "$MVV_HOME/models/kokoro-v1.0.onnx" ] || { echo "Run setup.sh first (one time)." >&2; exit 2; }
rm -rf "$WORK"; mkdir -p "$WORK" "$(dirname "$OUT")"
"$MVV_HOME/venv/bin/python" "$HERE/tts.py" "$SCRIPT" "$WORK"
node "$HERE/record.mjs" "$SCRIPT" "$WORK"
python3 "$HERE/build.py" "$SCRIPT" "$WORK" "$OUT" ${SHA:+--sha "$SHA"}
set +e; "$MVV_HOME/venv/bin/python" "$HERE/verify.py" "$OUT" "$WORK"; status=$?; set -e
cp "$WORK/verify.json" "$BASE.verify.json"
# Contact sheet: 6 evenly spaced frames, each stamped with its time, for a quick look without a player.
D=$(ffprobe -v error -show_entries format=duration -of csv=p=0 "$OUT")
FONT=$(fc-match -f '%{file}' 'DejaVu Sans:bold')
args=(); filt=""
for k in 0 1 2 3 4 5; do
  t=$(python3 -c "print(round(($k + 0.5) * $D / 6, 2))")
  args+=(-ss "$t" -i "$OUT")
  filt+="[$k:v]scale=640:360,drawtext=fontfile=$FONT:text='${t} s':fontsize=20:fontcolor=white:box=1:boxcolor=0x000000b0:boxborderw=6:x=10:y=10[f$k];"
done
ffmpeg -y -v error "${args[@]}" -filter_complex "${filt}[f0][f1][f2][f3][f4][f5]xstack=inputs=6:layout=0_0|640_0|1280_0|0_360|640_360|1280_360[s]" -map "[s]" -frames:v 1 -q:v 3 "$BASE.sheet.jpg"
echo "video: $OUT"; echo "sheet: $BASE.sheet.jpg"; echo "checks: $BASE.verify.json (exit $status)"
echo "Before you share it: look at the sheet and the click frames, then say whether you played it with sound or could not."
exit $status
