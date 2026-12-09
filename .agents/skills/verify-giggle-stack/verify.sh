#!/usr/bin/env bash
# Drive giggle-stack the way a user does: a real Claude Code session, headless,
# with only this checkout's plugin loaded, in a scratch git repo, and a `gh`
# stub on PATH so nothing reaches GitHub. See SKILL.md next to this file.
set -euo pipefail

HERE="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
REPO="$(cd "$HERE/../../.." && pwd)"
PLUGIN="$REPO/giggle-stack"
ROOT="${TMPDIR:-/tmp}/verify-giggle-stack"
RUN_ID="${RUN_ID:-}"

die() { echo "verify-giggle-stack: $*" >&2; exit 1; }
need_run() {
  [ -n "$RUN_ID" ] || die "set RUN_ID (launch prints it)"
  RUN="$ROOT/run-$RUN_ID"
  EVIDENCE="${VERIFY_EVIDENCE:-$ROOT/evidence-$RUN_ID}"
}

cmd_launch() {
  RUN_ID="${RUN_ID:-$(date +%Y%m%d-%H%M%S)-$$}"
  need_run
  [ -e "$RUN" ] && die "$RUN already exists; pick another RUN_ID"
  mkdir -p "$RUN/bin" "$RUN/work" "$EVIDENCE"
  cat > "$RUN/bin/gh" <<'EOF'
#!/bin/sh
# Verification stub: records the call instead of talking to GitHub.
printf '%s\n' "$*" >> "$GH_SHIM_LOG"
echo "gh stub: recorded"
EOF
  chmod +x "$RUN/bin/gh"
  git -C "$RUN/work" init -q
  git -C "$RUN/work" -c user.name=verify -c user.email=verify@invalid commit -q --allow-empty -m init
  cp "$HERE/fixtures/"*.md "$RUN/work/"
  echo "RUN_ID=$RUN_ID"
  echo "run dir:  $RUN"
  echo "evidence: $EVIDENCE"
}

cmd_doctor() {
  need_run
  local ok=1
  check() { if eval "$2" >/dev/null 2>&1; then echo "ok   $1"; else echo "FAIL $1"; ok=0; fi; }
  check "claude on PATH ($(claude --version 2>/dev/null || echo none))" "command -v claude"
  check "python3 on PATH (the hook needs it)" "command -v python3"
  check "jq on PATH" "command -v jq"
  check "run dir exists: $RUN" "test -d '$RUN/work/.git'"
  check "gh stub is first on PATH inside the run" "test \"\$(PATH='$RUN/bin':\$PATH command -v gh)\" = '$RUN/bin/gh'"
  check "plugin manifest parses: $PLUGIN/plugin.json" "jq -e .version '$PLUGIN/plugin.json'"
  check "claude plugin validate passes on the checkout" "claude plugin validate '$REPO'"
  echo "plugin version: $(jq -r .version "$PLUGIN/plugin.json" 2>/dev/null)"
  echo "checkout: $(git -C "$REPO" rev-parse --short HEAD) $(git -C "$REPO" status --porcelain | wc -l | tr -d ' ') dirty files"
  [ "$ok" = 1 ] || die "doctor failed"
}

# claude NAME PROMPT [ALLOWED_TOOLS] - one headless turn, evidence under NAME.
cmd_claude() {
  need_run
  local name="${1:?name}" prompt="${2:?prompt}" allowed="${3:-Bash(gh:*)}"
  local out="$EVIDENCE/$name"
  : > "$out.gh.log"
  (cd "$RUN/work" && PATH="$RUN/bin:$PATH" GH_SHIM_LOG="$out.gh.log" \
    timeout "${VERIFY_TIMEOUT:-300}" claude -p \
      --setting-sources project,local \
      --plugin-dir "$PLUGIN" \
      --output-format stream-json --verbose \
      --allowedTools "$allowed" \
      --max-turns "${VERIFY_MAX_TURNS:-4}" \
      --debug-file "$out.debug.log" \
      "$prompt" < /dev/null > "$out.jsonl" 2> "$out.stderr") || echo "claude exited $? (see $out.stderr)" >&2
  {
    echo "## prompt"; echo "$prompt"
    echo "## plugins loaded"
    jq -r 'select(.type=="system" and .subtype=="init") | .plugins[] | "\(.source) \(.path)"' "$out.jsonl"
    echo "## giggle-stack slash commands"
    jq -r 'select(.type=="system" and .subtype=="init") | .slash_commands[] | select(startswith("giggle-stack:"))' "$out.jsonl"
    echo "## Bash calls the model made"
    jq -r 'select(.type=="assistant") | .message.content[]? | select(.type=="tool_use") | "\(.name): \(.input.command // .input | tostring)"' "$out.jsonl"
    echo "## tool results"
    jq -r 'select(.type=="user") | .message.content[]? | select(.type=="tool_result") | .content | if type=="array" then map(.text // "") | join("") else . end' "$out.jsonl"
    echo "## pr-description hook runs (from the debug log)"
    grep -o 'check-pr-body.py"\] (plugin [^)]*) finished with status [0-9]*' "$out.debug.log" || echo "(none)"
    echo "## gh stub calls (what actually executed)"
    cat "$out.gh.log"; [ -s "$out.gh.log" ] || echo "(none)"
    echo "## final reply"
    jq -r 'select(.type=="result") | .result' "$out.jsonl"
  } > "$out.summary.txt"
  cat "$out.summary.txt"
}

cmd_cleanup() {
  need_run
  case "$RUN" in "$ROOT"/run-*) ;; *) die "refusing to remove $RUN";; esac
  rm -rf "$RUN"
  echo "removed $RUN"
  echo "evidence kept: $EVIDENCE"
}

case "${1:-}" in
  launch) shift; cmd_launch "$@";;
  doctor) shift; cmd_doctor "$@";;
  claude) shift; cmd_claude "$@";;
  cleanup) shift; cmd_cleanup "$@";;
  *) echo "usage: RUN_ID=<id> $0 launch|doctor|claude NAME PROMPT [ALLOWED_TOOLS]|cleanup" >&2; exit 2;;
esac
