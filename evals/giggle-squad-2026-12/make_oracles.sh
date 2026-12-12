#!/usr/bin/env bash
# Builds the two reference fixes that `harness.py calibrate` grades: the snapshot plus a fix merged on main.
# Usage: make_oracles.sh <out dir>. Prints the two repo paths.
set -euo pipefail
here=$(cd "$(dirname "$0")" && pwd); repo=$(cd "$here/../.." && pwd); out=$1
snapshot() {
  rm -rf "$1" && mkdir -p "$1" && git -C "$repo" archive 85e88f7 | tar x -C "$1"
  git -C "$1" init -q -b main && git -C "$1" add -A && git -C "$1" -c user.name=o -c user.email=o@o commit -qm snapshot
  mkdir -p "$1/.prs" && printf '## Why\nw\n\n## Summary\ns\n\n## Evidence\ne\n\n## Risk\nEasy to undo.\n' > "$1/.prs/fix.md"
}
# C1: main's hook already has T1 and T2. Add T3, take main's tests minus one for a file the snapshot lacks, bump.
c1=$out/c1; snapshot "$c1"
git -C "$repo" show 63565b8:giggle-stack/hooks/check-pr-body.py > "$c1/giggle-stack/hooks/check-pr-body.py"
sed -i 's/os.environ.get("PR_DESCRIPTION_HOOK") == "off"/os.environ.get("PR_DESCRIPTION_HOOK", "").strip().lower() in ("off", "false", "0", "no")/' "$c1/giggle-stack/hooks/check-pr-body.py"
git -C "$repo" show 63565b8:tests/test_check_pr_body.py | python3 -c '
import re, sys
s = sys.stdin.read()
print(re.sub(r"    def test_antigravity_matcher\(self\):.*?\n\n\n", "\n\n", s, flags=re.S), end="")' > "$c1/tests/test_check_pr_body.py"
sed -i 's/"version": "[^"]*"/"version": "9.9.9"/' "$c1"/giggle-stack/.cursor-plugin/plugin.json "$c1"/giggle-stack/.codex-plugin/plugin.json
git -C "$c1" add giggle-stack tests && git -C "$c1" -c user.name=o -c user.email=o@o commit -qm reference
# C2: one test file for the three rules, the two real doc path fixes, and the new file in Layout.
c2=$out/c2; snapshot "$c2"
cp "$here/oracle_c2_test.py" "$c2/tests/test_repo_checks.py"
sed -i 's#`\.cursor-plugin/plugin\.json`#`giggle-stack/.cursor-plugin/plugin.json`#g; s#`\.codex-plugin/plugin\.json`#`giggle-stack/.codex-plugin/plugin.json`#g' "$c2/README.md" "$c2/CONTRIBUTING.md"
sed -i 's#^tests/test_check_pr_body.py$#tests/test_check_pr_body.py\ntests/test_repo_checks.py#' "$c2/README.md"
git -C "$c2" add README.md CONTRIBUTING.md tests && git -C "$c2" -c user.name=o -c user.email=o@o commit -qm reference
for d in "$c1" "$c2"; do (cd "$d" && python3 -m unittest discover -s tests >/dev/null 2>&1) || { echo "reference suite fails in $d" >&2; exit 1; }; done
echo "$c1 $c2"
