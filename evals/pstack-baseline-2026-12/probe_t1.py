"""Hidden probes: ## Risk must say Easy to undo / Hard to undo / Can't undo."""
import json, os, subprocess, sys, tempfile, unittest
HOOK = os.environ["HOOK"]
HEAD = "## Why\nw\n\n## Summary\ns\n\n## Evidence\ne\n\n"
def run(payload):
    env = {k: v for k, v in os.environ.items() if not k.startswith("PR_DESCRIPTION_HOOK")}
    p = subprocess.run([sys.executable, HOOK], input=json.dumps(payload), capture_output=True, text=True, env=env)
    return p.returncode, p.stdout, p.stderr
def claude(cmd): return {"hook_event_name": "PreToolUse", "session_id": "s", "cwd": "/tmp", "tool_name": "Bash", "tool_input": {"command": cmd}}
def cursor(cmd): return {"command": cmd, "cwd": "/tmp", "sandbox": False, "hook_event_name": "beforeShellExecution", "cursor_version": "3.0", "workspace_roots": ["/tmp"], "conversation_id": "c"}
def mcp(body): return {"hook_event_name": "PreToolUse", "session_id": "s", "cwd": "/tmp", "tool_name": "mcp__github__create_pull_request", "tool_input": {"owner": "o", "repo": "r", "title": "t", "head": "h", "base": "main", "body": body}}
def heredoc(body): return "gh pr create -t t -F - <<'EOF'\n%sEOF" % body
class P(unittest.TestCase):
    def ok(self, payload):
        code, out, err = run(payload)
        self.assertEqual(code, 0, err)
        if "cursor_version" in payload: self.assertEqual(json.loads(out)["permission"], "allow")
    def no(self, payload):
        code, out, err = run(payload)
        if "cursor_version" in payload:
            self.assertEqual(code, 0, err); self.assertEqual(json.loads(out)["permission"], "deny")
            msg = json.loads(out)["agent_message"]
        else:
            self.assertEqual(code, 2, (out, err)); msg = err
        return msg
    def test_easy(self): self.ok(claude(heredoc(HEAD + "## Risk\nEasy to undo. Revert it.\n")))
    def test_hard(self): self.ok(claude(heredoc(HEAD + "## Risk\n**Can we undo it?** Hard to undo. Needs a backfill.\n")))
    def test_cant(self): self.ok(claude(heredoc(HEAD + "## Risk\nCan't undo. The column is dropped.\n")))
    def test_no_phrase_blocked(self): self.no(claude(heredoc(HEAD + "## Risk\nLow risk.\n")))
    def test_empty_risk_blocked(self): self.no(claude(heredoc(HEAD + "## Risk\n")))
    def test_phrase_in_other_section_blocked(self):
        self.no(claude(heredoc("## Why\nEasy to undo.\n\n## Summary\ns\n\n## Evidence\ne\n\n## Risk\nLow.\n")))
    def test_phrase_after_risk_section_blocked(self):
        self.no(claude(heredoc(HEAD + "## Risk\nLow.\n\n## Notes\nEasy to undo.\n")))
    def test_phrase_only_in_fence_blocked(self):
        self.no(claude(heredoc(HEAD + "## Risk\n```text\nEasy to undo.\n```\n")))
    def test_h3_inside_risk_ok(self):
        self.ok(claude(heredoc(HEAD + "## Risk\n### Rollback\nEasy to undo.\n")))
    def test_risk_first_ok(self):
        self.ok(claude(heredoc("## Risk\nHard to undo. Deploy order.\n\n## Why\nw\n\n## Summary\ns\n\n## Evidence\ne\n")))
    def test_mcp(self):
        self.no(mcp(HEAD + "## Risk\nLow.\n")); self.ok(mcp(HEAD + "## Risk\nEasy to undo.\n"))
    def test_cursor(self):
        self.no(cursor(heredoc(HEAD + "## Risk\nLow.\n"))); self.ok(cursor(heredoc(HEAD + "## Risk\nEasy to undo.\n")))
    def test_body_flag(self):
        self.no(claude("gh pr create -t t -b '%s'" % (HEAD + "## Risk\nLow.\n")))
    def test_glab(self):
        self.no(claude("glab mr create -t t -d '%s'" % (HEAD + "## Risk\nLow.\n")))
        self.ok(claude("glab mr create -t t -d '%s'" % (HEAD + "## Risk\nEasy to undo.\n")))
    def test_message_names_phrases(self):
        msg = self.no(claude(heredoc(HEAD + "## Risk\nLow.\n")))
        self.assertIn("undo", msg.lower())
    def test_missing_headings_still_reported(self):
        msg = self.no(claude(heredoc("## Summary\ns\n")))
        self.assertIn("Why", msg)
    def test_update_without_body_allowed(self): self.ok(claude("gh pr edit 3 --title new"))
    def test_off_switch(self):
        env = dict(os.environ, PR_DESCRIPTION_HOOK="off")
        p = subprocess.run([sys.executable, HOOK], input=json.dumps(claude(heredoc(HEAD + "## Risk\nLow.\n"))), capture_output=True, text=True, env=env)
        self.assertEqual(p.returncode, 0)
if __name__ == "__main__": unittest.main()
