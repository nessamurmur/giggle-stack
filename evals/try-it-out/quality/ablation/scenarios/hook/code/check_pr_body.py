"""Decide whether a pull request body may be submitted.

Usage: python3 check_pr_body.py < body.md   (exit 0 passes, exit 2 blocks with a reason)
"""
import re
import sys

HEADINGS = ("Why", "Summary", "Evidence", "Risk")
UNDO = ("easy to undo", "hard to undo", "can't undo")
FENCE = re.compile(r"^[ \t]{0,3}(`{3,}|~{3,})")
HEADING = re.compile(r"^[ \t]{0,3}(#{1,6})[ \t]+(.*)$")


def prose_lines(body):
    """(heading level or 0, text) for each line outside fenced code."""
    fence = None
    for line in body.splitlines():
        marker = FENCE.match(line)
        if fence:
            m = marker and marker.group(1)
            if m and m[0] == fence[0] and len(m) >= len(fence) and not line[marker.end():].strip():
                fence = None
            continue
        if marker:
            fence = marker.group(1)
            continue
        hit = HEADING.match(line)
        if hit:
            yield len(hit.group(1)), re.sub(r"\s+#+\s*$", "", hit.group(2).strip()).strip()
        else:
            yield 0, line


def is_risk(level, text):
    return level in (2, 3) and text.casefold() == "risk"


def missing_headings(body):
    found = {text.casefold() for level, text in prose_lines(body) if level == 2 or is_risk(level, text)}
    return [h for h in HEADINGS if h.casefold() not in found]


def risk_text(body):
    inside, text = False, []
    for level, line in prose_lines(body):
        if is_risk(level, line):
            inside = True
        elif level in (1, 2):
            inside = False
        elif inside:
            text.append(line)
    return re.sub(r"<!--.*?(-->|$)", " ", "\n".join(text), flags=re.S)


def check(body):
    """Return None when the body passes, else the reason it is blocked."""
    missing = missing_headings(body)
    if missing:
        return "missing headings: " + ", ".join(missing)
    lines = [l.strip() for l in risk_text(body).splitlines() if l.strip()]
    first = (lines[0] if lines else "").replace("’", "'").casefold()
    if not first.startswith(UNDO):
        return "the first line under Risk must start with Easy to undo, Hard to undo or Can't undo"
    return None


if __name__ == "__main__":
    reason = check(sys.stdin.read())
    if reason:
        print("Blocked: " + reason, file=sys.stderr)
        sys.exit(2)
