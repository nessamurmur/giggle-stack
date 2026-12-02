#!/usr/bin/env python3
"""Block a PR or MR body that skips the pr-description template.

One script for Claude Code, Codex, and Cursor. It reads the hook JSON on stdin,
finds the body of a `gh pr create|edit`, `glab mr create|update`, or a GitHub or
GitLab MCP create or update call, and checks for the headings Why, Summary,
Evidence, and Risk. A bad body is blocked: Cursor gets a JSON deny, Claude Code
and Codex get exit code 2 with the message on stderr. Anything the script
cannot read is allowed, and the reason goes to stderr and to the file named by
PR_DESCRIPTION_HOOK_LOG. Set PR_DESCRIPTION_HOOK=off to turn the check off.
"""
import json
import os
import re
import shlex
import sys

HEADINGS = ("Why", "Summary", "Evidence", "Risk")
MCP_TOOLS = {"create_pull_request", "update_pull_request",
             "create_merge_request", "update_merge_request"}
# gh: -b body, -F file. glab: -d description, --description-file.
FLAGS = {
    "gh": {"body": ("-b", "--body"), "file": ("-F", "--body-file"),
           "fill": ("-f", "--fill", "--fill-first", "--fill-verbose"),
           "other": ("-e", "--editor", "-w", "--web", "-T", "--template")},
    "glab": {"body": ("-d", "--description"), "file": ("--description-file",),
             "fill": ("-f", "--fill", "--fill-commit-body"),
             "other": ("-w", "--web", "--template")},
}
SUBCOMMANDS = {"gh": ("pr", {"create", "new", "edit"}),
               "glab": ("mr", {"create", "new", "update"})}
HEREDOC = re.compile(r"(<<-?[ \t]*(['\"]?)(\w+)\2[^\n]*\n)(.*?)^[ \t]*\3[ \t]*$",
                     re.S | re.M)
STOP = {"&&", "||", ";", "|", "&"}


class Undeterminable(Exception):
    """The body is not readable from the hook input."""


def note(msg):
    line = "pr-description hook: " + msg
    sys.stderr.write(line + "\n")
    path = os.environ.get("PR_DESCRIPTION_HOOK_LOG")
    if path:
        with open(path, "a") as f:
            f.write(line + "\n")


def split_heredocs(command):
    """Cut heredoc bodies out so shlex sees balanced quotes. Returns the new
    command and a list of (body, line that opens the heredoc)."""
    found = []

    def cut(m):
        start = command.rfind("\n", 0, m.start()) + 1
        found.append((m.group(4), command[start:m.start()] + m.group(1)))
        return m.group(1) + "__HEREDOC_%d__\n" % (len(found) - 1) + m.group(3)

    return HEREDOC.sub(cut, command), found


def body_from_value(value, heredocs):
    """A flag value is literal text, or a `$(cat <<EOF ...)` substitution."""
    if not value.startswith(("$", "`")):
        return value
    m = re.match(r"\$\(\s*cat\s+<<-?\s*['\"]?\w+['\"]?[^\n]*\n__HEREDOC_(\d+)__\n", value)
    if m:
        return heredocs[int(m.group(1))][0]
    raise Undeterminable("body is a command substitution or variable")


def body_from_file(path, heredocs, cwd):
    if path == "-":
        if len(heredocs) == 1:
            return heredocs[0][0]
        raise Undeterminable("body comes from stdin, not a heredoc")
    full = os.path.join(cwd, os.path.expanduser(path))
    if os.path.isfile(full):
        with open(full, errors="replace") as f:
            return f.read()
    for body, opener in heredocs:  # `cat > path <<'EOF'` earlier in the command
        if ">" in opener and path in opener:
            return body
    raise Undeterminable("body file %s does not exist yet" % path)


def flag_value(tokens, i, names):
    """Return (value, tokens used) if tokens[i] is one of the flags."""
    t = tokens[i]
    for n in names:
        if t == n and i + 1 < len(tokens):
            return tokens[i + 1], 2
        if n.startswith("--") and t.startswith(n + "="):
            return t[len(n) + 1:], 1
        if not n.startswith("--") and t.startswith(n) and len(t) > 2:
            return t[2:].lstrip("="), 1
    return None, 0


def shell_bodies(command, cwd):
    """Yield (what, body or None) for each PR or MR command in a shell string."""
    text, heredocs = split_heredocs(command)
    lex = shlex.shlex(text, posix=True, punctuation_chars=True)
    lex.whitespace_split, lex.commenters = True, ""
    tokens = list(lex)
    for i, tok in enumerate(tokens):
        if tok == "cd" and i + 1 < len(tokens):
            cwd = os.path.join(cwd, tokens[i + 1])
        cli = os.path.basename(tok)
        if cli not in SUBCOMMANDS or i + 2 >= len(tokens):
            if i and tokens[i - 1] in ("-c", "-lc") and re.search(r"\b(gh pr|glab mr)\b", tok):
                yield from shell_bodies(tok, cwd)  # bash -c '...'
            continue
        group, verbs = SUBCOMMANDS[cli]
        if tokens[i + 1] != group or tokens[i + 2] not in verbs:
            continue
        creating = tokens[i + 2] in ("create", "new")
        what = "%s %s %s" % (cli, group, tokens[i + 2])
        flags, body, file_, fill, other = FLAGS[cli], None, None, False, False
        j = i + 3
        while j < len(tokens) and tokens[j] not in STOP | {"gh", "glab"}:
            for key in ("body", "file"):
                v, used = flag_value(tokens, j, flags[key])
                if used:
                    if key == "body":
                        body, file_ = v, None
                    else:
                        file_, body = v, None
                    j += used - 1
                    break
            else:
                fill = fill or tokens[j] in flags["fill"]
                other = other or tokens[j] in flags["other"]
            j += 1
        try:
            if body is not None:
                yield what, body_from_value(body, heredocs)
            elif file_ is not None:
                yield what, body_from_file(file_, heredocs, cwd)
            elif creating and fill:
                yield what, ""  # --fill builds the body from commit messages
            elif creating:
                note("allowed %s: no body flag%s" % (what, ", editor or template" if other else ""))
        except Undeterminable as e:
            note("allowed %s: %s" % (what, e))


def mcp_body(name, args):
    """Return (what, body or None), or None when the tool is not a PR tool."""
    short = re.split(r"__|:", name)[-1].lower()
    if short not in MCP_TOOLS:
        return None
    if isinstance(args, str):
        args = json.loads(args)
    value = next((args[k] for k in ("body", "description") if k in args), None)
    if value is None and short.startswith("update"):
        return None  # an update that leaves the body alone
    return short, value or ""


def check(data):
    """Return the names of the bodies that fail, as (what, missing headings)."""
    name = data.get("tool_name") or ""
    args = data.get("tool_input") or {}
    cwd = data.get("cwd") or os.getcwd()
    if isinstance(args, dict) and "command" in args and not name.startswith(("mcp", "MCP")):
        bodies = shell_bodies(args["command"], cwd)
    elif data.get("command") and not name:  # Cursor beforeShellExecution
        bodies = shell_bodies(data["command"], cwd)
    else:
        found = mcp_body(name, args) if name else None
        bodies = [found] if found else []
    failures = []
    for what, body in bodies:
        if body is None:
            continue
        missing = [h for h in HEADINGS
                   if not re.search(r"^[ \t]{0,3}#{1,6}[ \t]+%s\b" % h, body, re.I | re.M)]
        if missing:
            failures.append((what, missing))
    return failures


def main():
    data = json.load(sys.stdin)
    cursor = ("cursor_version" in data or "workspace_roots" in data
              or (data.get("hook_event_name") or "P")[:1].islower()
              or ("command" in data and "tool_name" not in data))
    failures = [] if os.environ.get("PR_DESCRIPTION_HOOK") == "off" else check(data)
    if not failures:
        if cursor:
            print(json.dumps({"permission": "allow"}))
        return 0
    what, missing = failures[0]
    msg = ("The body for `%s` does not follow the pr-description skill. Missing "
           "headings: %s. Load the pr-description skill, write the body with the "
           "headings Why, Summary, Evidence, and Risk (keep any sections the repo "
           "template requires), then run the command again."
           % (what, ", ".join(missing) if missing != list(HEADINGS) else "all four"))
    if cursor:
        print(json.dumps({"permission": "deny", "user_message": msg, "agent_message": msg}))
        return 0
    sys.stderr.write(msg + "\n")
    return 2


if __name__ == "__main__":
    try:
        sys.exit(main())
    except Exception as e:  # fail open: a broken hook must not stop the agent
        note("allowed, hook error: %s: %s" % (type(e).__name__, e))
        sys.exit(1)
