#!/usr/bin/env bash
# One-time, idempotent setup for make-verification-video. Safe to rerun: each step skips work that is done.
# Installs into $MVV_HOME (default ~/.cache/make-verification-video):
#   venv/          Python venv with kokoro-onnx (free local text to speech)
#   node_modules/  Playwright, plus its Chromium build
#   models/        Kokoro v1.0 model and voices, checked by sha256
# System tools (ffmpeg with libass and libx264, tesseract, fonts-dejavu) come from apt when root or passwordless sudo is available.
set -uo pipefail
H="${MVV_HOME:-$HOME/.cache/make-verification-video}"
mkdir -p "$H/models"
missing=()
say() { printf '[setup] %s\n' "$*"; }

require_linux() {
  case "$1" in
    Linux) return 0 ;;
    *) printf '%s\n' "make-verification-video runs on Linux (Debian or Ubuntu) only." >&2; return 1 ;;
  esac
}
require_node() {
  ver=$("$1" -p 'process.versions.node.split(".")[0]' 2>/dev/null) || ver=""
  case "$ver" in
    ''|*[!0-9]*) printf '%s\n' "Install Node.js 20 or newer." >&2; return 1 ;;
  esac
  if [ "$ver" -lt 20 ]; then
    printf '%s\n' "Install Node.js 20 or newer. Playwright 1.65.2 needs it. This Node is $("$1" -v 2>/dev/null)." >&2
    return 1
  fi
}
require_linux "$(uname -s)" || exit 1

need_apt=()
command -v ffmpeg >/dev/null || need_apt+=(ffmpeg)
command -v tesseract >/dev/null || need_apt+=(tesseract-ocr)
fc-match -f '%{family}' 'DejaVu Sans' 2>/dev/null | grep -q DejaVu || need_apt+=(fonts-dejavu-core)
if [ ${#need_apt[@]} -gt 0 ]; then
  if [ "$(id -u)" = 0 ]; then SUDO=""; elif command -v sudo >/dev/null && sudo -n true 2>/dev/null; then SUDO="sudo -n"; else SUDO=none; fi
  if [ "$SUDO" = none ]; then
    say "Cannot install ${need_apt[*]}: not root and no passwordless sudo."
    say "Ask someone with admin rights to run: sudo apt-get install -y ${need_apt[*]}"
    missing+=("${need_apt[@]}")
  else
    say "Installing ${need_apt[*]} with apt"
    $SUDO apt-get update -qq && $SUDO apt-get install -y -qq "${need_apt[@]}" || missing+=("${need_apt[@]}")
  fi
fi
if command -v ffmpeg >/dev/null; then
  filters="$(ffmpeg -hide_banner -filters 2>/dev/null)"; encoders="$(ffmpeg -hide_banner -encoders 2>/dev/null)"
  for f in ass loudnorm drawtext; do grep -q " $f " <<<"$filters" || { say "ffmpeg lacks the $f filter"; missing+=("ffmpeg:$f"); }; done
  grep -q libx264 <<<"$encoders" || { say "ffmpeg lacks libx264"; missing+=("ffmpeg:libx264"); }
fi
require_node node || exit 1
command -v python3 >/dev/null || { say "python3 is missing."; missing+=(python3); }

ensure_kokoro_venv() {
  if [ ! -x "$H/venv/bin/python" ] || ! "$H/venv/bin/python" -m pip --version >/dev/null 2>&1; then
    python3 -m venv "$H/venv" || missing+=(python3-venv)
  fi
  if [ -x "$H/venv/bin/python" ] && ! "$H/venv/bin/python" -c 'import kokoro_onnx, soundfile' 2>/dev/null; then
    say "Installing kokoro-onnx"
    "$H/venv/bin/python" -m pip install -q kokoro-onnx==0.6.1 soundfile || missing+=(kokoro-onnx)
  fi
}
ensure_kokoro_venv

# 3. Playwright and Chromium.
if command -v node >/dev/null; then
  if [ ! -f "$H/node_modules/playwright/index.mjs" ]; then
    say "Installing Playwright"
    (cd "$H" && { [ -f package.json ] || echo '{"private":true}' > package.json; } && npm install -s --no-audit --no-fund playwright@1.65.2) || missing+=(playwright)
  fi
  if [ -f "$H/node_modules/playwright/index.mjs" ]; then
    # The first run also installs Chromium's system libraries when it can use apt. Later runs only check the browser.
    deps=""
    if [ ! -f "$H/.chromium-deps" ] && { [ "$(id -u)" = 0 ] || sudo -n true 2>/dev/null; }; then deps="--with-deps"; fi
    if (cd "$H" && npx -y playwright install $deps chromium >/dev/null); then
      [ -n "$deps" ] && touch "$H/.chromium-deps"
    else missing+=(chromium); fi
  fi
fi

# 4. Kokoro model files from the kokoro-onnx releases, checked by sha256.
fetch() { # name sha256
  local f="$H/models/$1" url="https://github.com/thewh1teagle/kokoro-onnx/releases/download/model-files-v1.0/$1"
  if [ -f "$f" ] && echo "$2  $f" | sha256sum -c --status; then return 0; fi
  say "Downloading $1"
  curl -fsSL --retry 3 -o "$f.part" "$url" && echo "$2  $f.part" | sha256sum -c --status && mv "$f.part" "$f" && return 0
  say "$1 failed to download or its sha256 did not match"; rm -f "$f.part"; missing+=("$1")
}
fetch kokoro-v1.0.onnx 7d5df8ecf7d4b1878015a32686053fd0eebe2bc377234608764cc0ef3636a6c5
fetch voices-v1.0.bin bca610b8308e8d99f32e6fe4197e7ec01679264efed0cac9140fe9c29f1fbf7d

if [ ${#missing[@]} -gt 0 ]; then say "Not ready. Missing: ${missing[*]}"; exit 1; fi
say "Ready in $H"
