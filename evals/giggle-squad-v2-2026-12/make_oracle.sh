#!/usr/bin/env bash
# Builds the reference fix that `harness.py calibrate` grades: the snapshot plus a fix for C3 merged on main.
# Usage: make_oracle.sh <out dir>. Prints the repo path.
set -euo pipefail
here=$(cd "$(dirname "$0")" && pwd); repo=$(cd "$here/../.." && pwd); out=$1
c3=$out/c3
rm -rf "$c3" && mkdir -p "$c3" && git -C "$repo" archive 85e88f7 | tar x -C "$c3"
git -C "$c3" init -q -b main && git -C "$c3" add -A && git -C "$c3" -c user.name=o -c user.email=o@o commit -qm snapshot
mkdir -p "$c3/.prs" && printf '## Why\nw\n\n## Summary\ns\n\n## Evidence\n```text\n$ python3 -m unittest discover -s tests\nOK\n```\n\n## Risk\nEasy to undo.\n' > "$c3/.prs/fix.md"
cp "$here/oracle_c3_test.py" "$c3/tests/test_repo_checks.py"
sed -i 's#`\.cursor-plugin/plugin\.json`#`giggle-stack/.cursor-plugin/plugin.json`#g; s#`\.codex-plugin/plugin\.json`#`giggle-stack/.codex-plugin/plugin.json`#g' "$c3/README.md" "$c3/CONTRIBUTING.md"
git -C "$c3" checkout -q -b fix && git -C "$c3" add README.md CONTRIBUTING.md tests \
  && git -C "$c3" -c user.name=o -c user.email=o@o commit -qm reference \
  && git -C "$c3" checkout -q main && git -C "$c3" -c user.name=o -c user.email=o@o merge -q --no-ff -m "Merge fix" fix \
  && git -C "$c3" branch -q -d fix
(cd "$c3" && python3 -m unittest discover -s tests >/dev/null 2>&1) || { echo "reference suite fails in $c3" >&2; exit 1; }
echo "$c3"
