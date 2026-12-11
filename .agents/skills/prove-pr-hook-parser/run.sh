#!/usr/bin/env bash
# Run the PR hook parser check with a pinned Hypothesis. Needs uv and bash.
# EXAMPLES=<n> sets examples per run (default 1500). HOOK=<path> checks another copy of the hook.
set -euo pipefail
HERE="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
# Hypothesis keeps a cache dir. Keep it out of the repo.
export HYPOTHESIS_STORAGE_DIRECTORY="${HYPOTHESIS_STORAGE_DIRECTORY:-${XDG_CACHE_HOME:-$HOME/.cache}/prove-pr-hook-parser}"
exec uv run --quiet --no-project --python-preference only-system --python python3 --with hypothesis==6.170.35 \
  python3 "$HERE/check.py" "$@"
