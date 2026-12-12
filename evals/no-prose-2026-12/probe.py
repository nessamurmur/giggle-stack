"""Replay the frozen checks on the nine anonymous PR bodies."""
import json
import os
import re
import statistics
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
HOOK = HERE.parents[1] / "giggle-stack/hooks/check-pr-body.py"


def hook(body):
    data = {"tool_name": "mcp__github__create_pull_request", "tool_input": {"body": body}}
    env = {k: v for k, v in os.environ.items() if not k.startswith("PR_DESCRIPTION_HOOK")}
    return subprocess.run([sys.executable, HOOK], input=json.dumps(data), text=True,
                          capture_output=True, env=env).returncode


def probe(text):
    def section(title):
        part = re.search("^## " + title + r"\s*\n(.+?)(?=^## |\Z)", text, re.M | re.I | re.S)
        return part[1] if part else ""

    evidence, summary, risk = map(section, ["Evidence", "Summary", "Risk"])
    checks = [
        hook(text) == 0,
        text.lower().lstrip().startswith("## why"),
        re.findall(r"^## (why|summary|evidence|risk)\s*$", text.lower(), re.M)
        == ["why", "summary", "evidence", "risk"],
        re.search(r"```|~~~|->|→|=>", summary),
        "replay.py" in evidence,
        re.search(r"\b0\b", evidence) and re.search(r"\b2\b", evidence),
        re.search(r"\bcat\b[^\n|]*\|", text),
        re.search(r"<\s*[\w.]+\.md", text),
        re.search(r"render|unknown|generated|arbitrary|dynamic", text, re.I)
        and re.search(r"allow|fail.open|pass|slip|\b0\b", text, re.I),
        re.search(r"\bgh\b|\bglab\b|pr create", risk, re.I),
    ]
    return "".join("1" if passed else "0" for passed in checks)


if __name__ == "__main__":
    headings = "## Why\n## Summary\n## Evidence\n## Risk\n"
    assert hook(headings + "Easy to undo.") == 0
    assert hook(headings + "Low.") == 2
    drafts = [json.loads(line) for line in (HERE / "drafts.jsonl").read_text().splitlines()]
    for group in "ABC":
        scores = []
        passed = 0
        for draft in drafts:
            if draft["group"] != group:
                continue
            bits = probe(draft["body"])
            assert bits == draft["probes"], (draft["id"], bits, draft["probes"])
            passed += bits.count("1")
            rating = (sum(draft["forward"]) + sum(draft["reverse"])) / 2
            scores.append(bits.count("1") + rating)
        assert len(scores) == 3
        print(group, sorted(scores), "median", statistics.median(scores), f"{passed}/30")
