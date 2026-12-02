"""Fixture tests for giggle-stack/hooks/check-pr-body.py.

Run from the repo root: python3 -m unittest tests/test_check_pr_body.py -v
"""
import json
import os
import subprocess
import sys
import tempfile
import unittest

HOOK = os.path.join(os.path.dirname(__file__), "..", "giggle-stack", "hooks", "check-pr-body.py")
GOOD = "## Why\nUsers can undo a save.\n\n## Summary\n```text\non(save)\n```\n\n## Evidence\nNot verified.\n\n## Risk\nEasy to undo. Revert.\n"
BAD = "## Summary\nIt's a \"fix\" for the save bug.\n"
CURSOR_EXTRA = {"cursor_version": "3.0", "workspace_roots": ["/tmp"], "conversation_id": "c"}


def run(payload, raw=None, env=None):
    full_env = dict(os.environ, **(env or {}))
    p = subprocess.run([sys.executable, HOOK], input=raw if raw is not None else json.dumps(payload),
                       capture_output=True, text=True, env=full_env)
    return p.returncode, p.stdout, p.stderr


def claude(command, cwd="/tmp"):
    return {"hook_event_name": "PreToolUse", "session_id": "s", "cwd": cwd,
            "tool_name": "Bash", "tool_input": {"command": command}}


def codex(command, cwd="/tmp"):
    return dict(claude(command, cwd), turn_id="t", tool_use_id="u", model="m")


def cursor_shell(command, cwd="/tmp"):
    return dict({"command": command, "cwd": cwd, "sandbox": False,
                 "hook_event_name": "beforeShellExecution"}, **CURSOR_EXTRA)


def cursor_pre(command, cwd="/tmp"):
    return dict({"hook_event_name": "preToolUse", "tool_name": "Shell", "cwd": cwd,
                 "tool_input": {"command": command, "working_directory": cwd}}, **CURSOR_EXTRA)


class Base(unittest.TestCase):
    def blocked(self, payload, env=None):
        code, out, err = run(payload, env=env)
        if "cursor_version" in payload or payload.get("sandbox") is False:
            self.assertEqual(code, 0, err)
            self.assertEqual(json.loads(out)["permission"], "deny")
            self.assertIn("pr-description", json.loads(out)["agent_message"])
        else:
            self.assertEqual(code, 2, (out, err))
            self.assertIn("pr-description", err)

    def allowed(self, payload, env=None):
        code, out, err = run(payload, env=env)
        self.assertEqual(code, 0, err)
        if "cursor_version" in payload or payload.get("sandbox") is False:
            self.assertEqual(json.loads(out)["permission"], "allow")
        return err


class Shell(Base):
    def each(self, command, good):
        for make in (claude, codex, cursor_shell, cursor_pre):
            (self.allowed if good else self.blocked)(make(command))

    def test_body_flag(self):
        self.each("gh pr create --title t --body '%s'" % GOOD, True)
        self.each("gh pr create --title t --body 'No headings'", False)
        self.each('gh pr create -t t -b "x"', False)
        self.each("gh pr create --body='%s'" % GOOD.replace("'", ""), True)

    def test_body_file(self):
        d = tempfile.mkdtemp()
        for name, text in (("good.md", GOOD), ("bad.md", BAD)):
            with open(os.path.join(d, name), "w") as f:
                f.write(text)
        self.each("gh pr create -t t --body-file %s/good.md" % d, True)
        self.each("gh pr create -t t -F %s/bad.md" % d, False)
        self.allowed(claude("gh pr create -t t -F good.md", cwd=d))
        self.allowed(claude("cd %s && gh pr create -t t -F good.md" % d))
        self.blocked(claude("glab mr create -t t --description-file bad.md", cwd=d))

    def test_heredoc_in_substitution(self):
        fmt = "gh pr create --title t --body \"$(cat <<'EOF'\n%s\nEOF\n)\""
        self.each(fmt % GOOD, True)
        self.each(fmt % BAD, False)  # the body has an apostrophe and double quotes
        self.each(fmt.replace("'EOF'", "EOF") % GOOD, True)

    def test_stdin(self):
        self.each("gh pr create -t t -F - <<'EOF'\n%s\nEOF" % GOOD, True)
        self.each("gh pr create -t t --body-file - <<'EOF'\n%s\nEOF" % BAD, False)
        self.each("cat <<'EOF' | gh pr create -t t -F -\n%s\nEOF" % GOOD, True)
        self.each("cat <<'EOF' | gh pr create -t t -F -\n%s\nEOF" % BAD, False)

    def test_file_written_in_same_command(self):
        cmd = "cat > /tmp/nope-%d.md <<'EOF'\n%s\nEOF\ngh pr create -t t -F /tmp/nope-%d.md"
        pid = os.getpid()
        self.each(cmd % (pid, GOOD, pid), True)
        self.each(cmd % (pid, BAD, pid), False)

    def test_glab(self):
        self.each("glab mr create -t t --description '%s'" % GOOD, True)
        self.each("glab mr create -t t -d 'plain'", False)
        self.each("glab mr update 3 --description 'plain'", False)
        self.each("glab mr update 3 --ready", True)

    def test_edit_and_other_commands(self):
        self.each("gh pr edit 3 --body 'plain'", False)
        self.each("gh pr edit 3 --add-label bug", True)
        self.each("gh pr view 3 --json body", True)
        self.each("gh pr comment 3 --body 'plain'", True)
        self.each("git commit -m 'gh pr create --body x'", True)
        self.each("/usr/local/bin/gh pr create -t t -b plain", False)

    def test_fill_and_web(self):
        self.each("gh pr create --fill", False)
        self.each("gh pr create --fill --body '%s'" % GOOD, True)
        self.each("gh pr create --web", True)
        self.each("glab mr create --fill --yes", False)

    def test_chains(self):
        self.each("git push -u origin x && gh pr create -t t -b '%s'" % GOOD, True)
        self.each("git push && gh pr create -t t -b '%s' && gh pr edit 2 -b plain" % GOOD, False)
        self.each("bash -c 'gh pr create -t t -b plain'", False)

    def test_undeterminable_is_allowed_and_logged(self):
        log = os.path.join(tempfile.mkdtemp(), "hook.log")
        env = {"PR_DESCRIPTION_HOOK_LOG": log}
        for cmd in ('gh pr create -t t --body "$(cat body.md)"', 'gh pr create -t t --body "$BODY"',
                    "gh pr create -t t -F <(echo hi)", "gh pr create -t t -F /nonexistent/body.md",
                    "echo hi | gh pr create -t t -F -"):
            err = self.allowed(claude(cmd), env=env)
            self.assertIn("allowed", err, cmd)
        with open(log) as f:
            self.assertGreaterEqual(len(f.read().splitlines()), 5)

    def test_off_switch(self):
        self.allowed(claude("gh pr create -t t -b plain"), env={"PR_DESCRIPTION_HOOK": "off"})


class CursorDocShape(Base):
    def test_bare_before_shell_execution_payload(self):
        """The payload exactly as the Cursor docs list it, with no common fields."""
        self.blocked({"command": "gh pr create -t t -b plain", "cwd": "/tmp", "sandbox": False})
        self.allowed({"command": "git status", "cwd": "/tmp", "sandbox": False})


class Mcp(Base):
    def call(self, harness, tool, args):
        if harness == "claude":
            return dict(claude(""), tool_name="mcp__github__" + tool, tool_input=args)
        if harness == "codex":
            return dict(codex(""), tool_name="mcp__plugin_g_github__" + tool, tool_input=args)
        if harness == "cursor_pre":
            return dict(cursor_pre(""), tool_name="MCP:" + tool, tool_input=args)
        return dict({"hook_event_name": "beforeMCPExecution", "tool_name": tool, "mcp_server_name": "github",
                     "tool_input": json.dumps(args)}, **CURSOR_EXTRA)

    def each(self, tool, args, good):
        for h in ("claude", "codex", "cursor_pre", "cursor_mcp"):
            (self.allowed if good else self.blocked)(self.call(h, tool, args))

    def test_create(self):
        self.each("create_pull_request", {"title": "t", "body": GOOD}, True)
        self.each("create_pull_request", {"title": "t", "body": BAD}, False)
        self.each("create_pull_request", {"title": "t"}, False)
        self.each("create_merge_request", {"title": "t", "description": BAD}, False)
        self.each("create_merge_request", {"title": "t", "description": GOOD}, True)

    def test_update(self):
        self.each("update_pull_request", {"pull_number": 1, "state": "closed"}, True)
        self.each("update_pull_request", {"pull_number": 1, "body": BAD}, False)

    def test_other_tools(self):
        self.each("create_pull_request_review", {"body": "LGTM"}, True)
        self.each("list_pull_requests", {}, True)


class Failures(Base):
    def test_bad_input_fails_open(self):
        for raw in ("", "not json", "[1,2]"):
            code, _, err = run(None, raw=raw)
            self.assertNotEqual(code, 2)
            self.assertIn("allowed", err)

    def test_unknown_shape_is_allowed(self):
        self.allowed({"hook_event_name": "PreToolUse", "tool_name": "Read", "tool_input": {"file_path": "x"}})
        self.allowed({})


if __name__ == "__main__":
    unittest.main()
