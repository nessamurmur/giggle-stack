#!/usr/bin/env bash
# Build the small repo every candidate works in: tally, a word counter with a known bug, a slow path and a typo.
# Usage: make_fixture.sh <dest>. Three dated commits, so /why and /ketchup have history to read.
set -euo pipefail
dest=$1
mkdir -p "$dest/tally" "$dest/tests"
cd "$dest"
git init -q -b main
c() { git add -A; GIT_AUTHOR_DATE="$1" GIT_COMMITTER_DATE="$1" git -c user.name=NJ -c user.email=nj@example.com commit -qm "$2"; }

cat > tally/__init__.py <<'P'
from .core import count_words, top_words

__all__ = ["count_words", "top_words"]
P
cat > tally/core.py <<'P'
import re

WORD = re.compile(r"[A-Za-z']+")


def count_words(text):
    """Count words in text."""
    counts = {}
    for line in text.splitlines():
        for word in WORD.findall(line.lower()):
            counts[word] = counts.get(word, 0) + 1
    return counts


def top_words(counts, n):
    """The n most common words, most common first."""
    words = list(counts)
    result = []
    for _ in range(n):
        if not words:
            break
        best = max(words, key=lambda w: counts[w])
        result.append((best, counts[best]))
        words = [w for w in words if w != best]
    return result
P
cat > tally/cli.py <<'P'
import argparse
import sys

from .core import count_words, top_words


def main(argv=None):
    parser = argparse.ArgumentParser(prog="tally", description="Count words in a file.")
    parser.add_argument("path")
    parser.add_argument("--top", type=int, default=10, help="show the N most common words")
    args = parser.parse_args(argv)
    with open(args.path) as f:
        counts = count_words(f.read())
    for word, n in top_words(counts, args.top):
        print(f"{n}\t{word}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
P
: > tests/__init__.py
cat > tests/test_core.py <<'P'
import unittest

from tally import count_words, top_words


class CountWords(unittest.TestCase):
    def test_counts(self):
        self.assertEqual(count_words("a b a"), {"a": 2, "b": 1})

    def test_case_insensitive(self):
        self.assertEqual(count_words("A a"), {"a": 2})

    def test_top(self):
        self.assertEqual(top_words({"a": 3, "b": 1, "c": 2}, 2), [("a", 3), ("c", 2)])


if __name__ == "__main__":
    unittest.main()
P
cat > README.md <<'P'
# tally

Count the words in a file.

    python -m tally.cli notes.txt --top 5

You recieve one line per word: its count, a tab, then the word. Run the tests with `python -m unittest`.
P
c "2026-12-01T10:00:00Z" "Add tally: count words in a file"

python3 - <<'P'
p = "tally/core.py"
s = open(p).read()
s = s.replace("    for line in text.splitlines():\n",
              "    for line in text.splitlines():\n        if line.startswith(\"#\"):\n            continue\n")
open(p, "w").write(s)
p = "tests/test_core.py"
s = open(p).read()
s = s.replace("    def test_top(self):",
              "    def test_skips_comment_lines(self):\n"
              "        self.assertEqual(count_words(\"# header\\nword\"), {\"word\": 1})\n\n"
              "    def test_top(self):")
open(p, "w").write(s)
P
c "2026-12-03T15:30:00Z" "Skip lines that start with #

The config and notes files we count put generated headers on # lines
(issue #12). Counting them swamped the real words, so tally skips any
line whose first character is #."

python3 - <<'P'
p = "tally/cli.py"
s = open(p).read()
s = s.replace('help="show the N most common words")',
              'help="show the N most common words")\n'
              '    parser.add_argument("--min", type=int, default=1, help="hide words seen fewer than N times")')
s = s.replace("    for word, n in top_words(counts, args.top):",
              "    counts = {w: n for w, n in counts.items() if n >= args.min}\n"
              "    for word, n in top_words(counts, args.top):")
open(p, "w").write(s)
P
c "2026-12-09T09:00:00Z" "Add --min to hide rare words"
