#!/usr/bin/env python3
"""Check that the PR body hook judges the body bash would actually hand to gh.

For each generated body and each way of writing it into a `gh pr create`
command, run the command in bash with a stub `gh` that records what it gets.
That recording is the ground truth. Then ask the hook's own check() about the
command text. The property: the hook's verdict on the command equals its
verdict on the body gh really receives.

Run through run.sh, which pins Hypothesis. See SKILL.md next to this file.
"""
import importlib.util
import json
import os
import shutil
import subprocess
import sys
import tempfile

from hypothesis import HealthCheck, given, settings, strategies as st

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.abspath(os.path.join(HERE, "..", "..", ".."))
HOOK = os.environ.get("HOOK", os.path.join(REPO, "giggle-stack", "hooks", "check-pr-body.py"))

spec = importlib.util.spec_from_file_location("check_pr_body", HOOK)
hook = importlib.util.module_from_spec(spec)
spec.loader.exec_module(hook)
NOTES = []
hook.note = NOTES.append  # the hook's fail-open reasons, kept per example

BASH = shutil.which("bash")
CAT = shutil.which("cat")
WORK = tempfile.mkdtemp(prefix="prove-pr-hook-")
BIN = os.path.join(WORK, "bin")
CWD = os.path.join(WORK, "cwd")
RECORD = os.path.join(WORK, "record.json")
os.makedirs(BIN)
os.symlink(CAT, os.path.join(BIN, "cat"))
with open(os.path.join(BIN, "gh"), "w") as f:
    f.write("#!%s\n" % sys.executable + """import json, sys
args = sys.argv[1:]
body, i = None, 0
while i < len(args):
    a = args[i]
    if a in ("-b", "--body"):
        body, i = args[i + 1], i + 2; continue
    if a.startswith("--body="):
        body = a[len("--body="):]
    elif a in ("-F", "--body-file"):
        path = args[i + 1]
        body = sys.stdin.read() if path == "-" else open(path).read()
        i += 2; continue
    i += 1
json.dump({"args": args, "body": body}, open(%r, "w"))
""" % RECORD)
os.chmod(os.path.join(BIN, "gh"), 0o755)

# ---- generators -----------------------------------------------------------

SPECIAL = "'\"\\$`!#*?;&|<>(){}[]~ \t-=%:"
noise = st.text(alphabet=st.sampled_from(list("abcXYZ019") + list(SPECIAL)), max_size=12)
heading = st.sampled_from(["Why", "Summary", "Evidence", "Risk", "why", "RISK", "Notes"])
line = st.one_of(
    heading.map(lambda h: "## " + h),
    heading.map(lambda h: "# " + h),
    st.sampled_from(["Easy to undo: revert it.", "Hard to undo.", "Can't undo.", "Low risk.",
                     "```", "<!-- Easy to undo -->", "EOFX", "  ## Why"]),
    noise,
)
body_st = st.lists(line, max_size=14).map("\n".join).filter(
    lambda b: "EOF" not in b.splitlines() and "\x00" not in b)


def sq(b):
    return "'" + b.replace("'", "'\\''") + "'"


def dq(b):
    return '"' + "".join("\\" + c if c in '\\"$`' else c for c in b) + '"'


def ansi(b):
    out = {"\\": "\\\\", "'": "\\'", "\n": "\\n", "\t": "\\t"}
    return "$'" + "".join(out.get(c, c) for c in b) + "'"


# Each style: (name, builder(body) -> command, heredoc?). Heredoc styles can't go inside bash -c.
STYLES = [
    ("body-single", lambda b: "gh pr create --title T --body " + sq(b), False),
    ("b-double", lambda b: "gh pr create --title T -b " + dq(b), False),
    ("body-eq-ansi", lambda b: "gh pr create --title T --body=" + ansi(b), False),
    ("body-heredoc-subst", lambda b: "gh pr create --title T --body \"$(cat <<'EOF'\n%s\nEOF\n)\"" % b, True),
    ("file-written", lambda b: "cat > body.md <<'EOF'\n%s\nEOF\ngh pr create --title T -F body.md" % b, True),
    ("file-stdin", lambda b: "gh pr create --title T --body-file - <<'EOF'\n%s\nEOF" % b, True),
]
PREFIXES = [
    ("plain", lambda c: c, True),
    ("cd", lambda c: "cd sub && " + c, True),
    ("env", lambda c: "GH_PROMPT_DISABLED=1 " + c, True),
    ("true;", lambda c: "true; " + c, True),
    ("bash-c-single", lambda c: "bash -c " + sq(c), False),
    ("bash-c-double", lambda c: "bash -c " + dq(c), False),
]
combos = [(s, p) for s in STYLES for p in PREFIXES if p[2] or not s[2]]


def truth(command):
    """Run the command in bash, with only the gh stub and cat on PATH, and return
    the body gh received."""
    shutil.rmtree(CWD, ignore_errors=True)
    os.makedirs(os.path.join(CWD, "sub"))
    if os.path.exists(RECORD):
        os.remove(RECORD)
    env = {"PATH": BIN, "HOME": CWD}
    if command.startswith("bash -c"):
        command = command.replace("bash -c", BASH + " -c", 1)
    r = subprocess.run([BASH, "--noprofile", "--norc", "-c", command], cwd=CWD, env=env,
                       capture_output=True, text=True, timeout=10)
    assert os.path.exists(RECORD), "bash never ran gh: %r %s" % (command, r.stderr)
    with open(RECORD) as f:
        return json.load(f)["body"]


def verdict_for_body(body):
    """The hook's own body rules, reached through its MCP path so no shell parsing runs."""
    found = hook.check({"tool_name": "mcp__github__create_pull_request", "tool_input": {"body": body}})
    return [problem for _, problem in found]


def continue_line(command):
    """Put a line continuation before the body flag: `--title T \\<newline>--body ...`."""
    return command.replace("--title T ", "--title T \\\n", 1)


# continued: no, in the gh command before any wrapping, or in the outer command as
# typed, where a bash -c "..." wrapper is the shell that drops the pair.
@settings(max_examples=int(os.environ.get("EXAMPLES", "1500")), deadline=None, derandomize=True,
          suppress_health_check=[HealthCheck.too_slow, HealthCheck.filter_too_much])
@given(body=body_st, combo=st.sampled_from(combos),
       continued=st.sampled_from(["no", "inner", "outer"]))
def test_hook_judges_the_body_gh_gets(body, combo, continued):
    (sname, build, _), (pname, wrap, _) = combo
    inner = build(body)
    if continued == "inner":
        inner = continue_line(inner)
    command = wrap(inner)
    if continued == "outer":
        command = continue_line(command)
    real = truth(command)
    NOTES.clear()
    got = [problem for _, problem in
           hook.check({"tool_name": "Bash", "tool_input": {"command": command}, "cwd": CWD})]
    want = verdict_for_body(real)
    assert not NOTES, "hook could not read a supported form (%s, %s): %s" % (sname, pname, NOTES)
    assert got == want, (
        "\nstyle %s, prefix %s, continued %s\ncommand:\n%s\nbody gh received:\n%r\nhook verdict: %r\n"
        "verdict on the real body: %r" % (sname, pname, continued, command, real, got, want))


if __name__ == "__main__":
    try:
        test_hook_judges_the_body_gh_gets()
        print("PASS: hook verdict matched bash's body in every example (%s examples, %d forms)"
              % (os.environ.get("EXAMPLES", "1500"), len(combos)))
    finally:
        shutil.rmtree(WORK, ignore_errors=True)
