#!/usr/bin/env bash
# Drive giggle-stack the way a user does: a real Claude Code session, headless,
# with only this checkout's plugin loaded, in a scratch git repo, and a `gh`
# stub on PATH so nothing reaches GitHub. See SKILL.md next to this file.
set -euo pipefail

HERE="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
REPO="$(cd "$HERE/../../.." && pwd)"
PLUGIN="$REPO/giggle-stack"
# One root per user. A drive puts $RUN/bin first on PATH, so everything under ROOT
# must be ours and closed to other users, or a shared temp dir could plant a `gh`.
ROOT="${TMPDIR:-/tmp}/verify-giggle-stack-$(id -u)"
RUN_ID="${RUN_ID:-}"

die() { echo "verify-giggle-stack: $*" >&2; exit 1; }
# private DIR: DIR is a real directory we own, not a link, and no one else can write it.
private() {
  [ -d "$1" ] && [ ! -L "$1" ] || die "$1 is missing, or is a link and not a real directory"
  [ -O "$1" ] || die "$1 is owned by someone else; refusing to use it"
  [ -z "$(find "$1" -maxdepth 0 \( -perm -020 -o -perm -002 \))" ] \
    || die "$1 is writable by other users; refusing to use it"
}
need_run() {
  [ -n "$RUN_ID" ] || die "set RUN_ID (launch prints it)"
  case "$RUN_ID" in */*|.*) die "RUN_ID may not contain / or start with .";; esac
  RUN="$ROOT/run-$RUN_ID"
  EVIDENCE="${VERIFY_EVIDENCE:-$ROOT/evidence-$RUN_ID}"
}
trusted_run() { need_run; private "$ROOT"; private "$RUN"; private "$RUN/bin"; }

cmd_launch() {
  RUN_ID="${RUN_ID:-$(date +%Y%m%d-%H%M%S)-$$}"
  need_run
  umask 077
  [ -e "$ROOT" ] || mkdir -m 700 "$ROOT"
  private "$ROOT"
  mkdir "$RUN" 2>/dev/null || die "$RUN already exists; pick another RUN_ID"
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
  check "run dir and its bin are ours and closed to other users" "(trusted_run)"
  check "gh stub is first on PATH inside the run" "test \"\$(PATH='$RUN/bin':\$PATH command -v gh)\" = '$RUN/bin/gh'"
  check "plugin manifest parses: $PLUGIN/plugin.json" "jq -e .version '$PLUGIN/plugin.json'"
  check "claude plugin validate passes on the checkout" "claude plugin validate '$REPO'"
  echo "plugin version: $(jq -r .version "$PLUGIN/plugin.json" 2>/dev/null)"
  echo "checkout: $(git -C "$REPO" rev-parse --short HEAD) $(git -C "$REPO" status --porcelain | wc -l | tr -d ' ') dirty files"
  [ "$ok" = 1 ] || die "doctor failed"
}

# claude NAME PROMPT [ALLOWED_TOOLS] - one headless turn, evidence under NAME.
cmd_claude() {
  trusted_run
  local name="${1:?name}" prompt="${2:?prompt}" allowed="${3-Bash(gh:*)}"
  local out="$EVIDENCE/$name"
  # VERIFY_PSTACK: a pstack plugin dir (such as .pstack/harness/pstack/claude-code) to load beside the checkout, for
  # skills that read pstack, like giggle-mode and the pstack command wrappers.
  local extra=() tools=(--allowedTools "$allowed")
  if [ -z "$allowed" ]; then
    tools=(--tools "" --strict-mcp-config)
  fi
  if [ -n "${VERIFY_PSTACK:-}" ]; then
    local pstack
    pstack="$(CDPATH= cd -- "$VERIFY_PSTACK" && pwd -P)" || die "cannot open pstack plugin directory: $VERIFY_PSTACK"
    extra=(--plugin-dir "$pstack")
  fi
  (set -C; : > "$out.gh.log") 2>/dev/null || die "cannot reserve $name in $EVIDENCE; use a fresh drive name"
  (cd "$RUN/work" && PATH="$RUN/bin:$PATH" GH_SHIM_LOG="$out.gh.log" \
    timeout "${VERIFY_TIMEOUT:-300}" claude -p \
      --setting-sources project,local \
      --plugin-dir "$PLUGIN" \
      "${extra[@]}" \
      --output-format stream-json --verbose \
      "${tools[@]}" \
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
  local init
  init=$(jq -ce 'select(.type=="system" and .subtype=="init")' "$out.jsonl") || die "missing Claude Code init event"
  jq -e --arg path "$PLUGIN" '
    [.plugins[] | select(.name == "giggle-stack") | [.source, .path]] == [["giggle-stack@inline", $path]]
  ' <<< "$init" >/dev/null || die "load only the checkout copy of giggle-stack"
  if [ -z "$allowed" ]; then
    jq -e '.tools == []' <<< "$init" >/dev/null || die "reply-only drive exposed tools"
  fi
  diff -u <(for dir in "$PLUGIN"/skills/*/; do echo "giggle-stack:$(basename "$dir")"; done | sort) \
          <(jq -r '.slash_commands[] | select(startswith("giggle-stack:"))' <<< "$init" | sort) \
    || die "check the missing or duplicate skill commands above"
}

cmd_cleanup() {
  trusted_run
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
