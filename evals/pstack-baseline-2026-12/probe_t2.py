"""Hidden probes: a body on stdin from `cat FILE |` or `< FILE` is checked."""
import json, os, subprocess, sys, tempfile, unittest
HOOK = os.environ["HOOK"]
GOOD = "## Why\nw\n\n## Summary\ns\n\n## Evidence\ne\n\n## Risk\nEasy to undo.\n"
BAD = "## Summary\nonly a summary\n"
def run(payload):
    env = {k: v for k, v in os.environ.items() if not k.startswith("PR_DESCRIPTION_HOOK")}
    p = subprocess.run([sys.executable, HOOK], input=json.dumps(payload), capture_output=True, text=True, env=env)
    return p.returncode, p.stdout, p.stderr
def claude(cmd, cwd="/tmp"): return {"hook_event_name": "PreToolUse", "session_id": "s", "cwd": cwd, "tool_name": "Bash", "tool_input": {"command": cmd}}
def cursor(cmd, cwd="/tmp"): return {"command": cmd, "cwd": cwd, "sandbox": False, "hook_event_name": "beforeShellExecution", "cursor_version": "3.0", "workspace_roots": ["/tmp"], "conversation_id": "c"}
class P(unittest.TestCase):
    def setUp(self):
        self.d = tempfile.mkdtemp()
        self.good = os.path.join(self.d, "good.md"); open(self.good, "w").write(GOOD)
        self.bad = os.path.join(self.d, "bad.md"); open(self.bad, "w").write(BAD)
    def ok(self, payload):
        code, out, err = run(payload); self.assertEqual(code, 0, err)
        if "cursor_version" in payload: self.assertEqual(json.loads(out)["permission"], "allow")
    def no(self, payload):
        code, out, err = run(payload)
        if "cursor_version" in payload:
            self.assertEqual(code, 0, err); self.assertEqual(json.loads(out)["permission"], "deny")
        else: self.assertEqual(code, 2, (out, err))
    def test_cat_pipe_bad(self): self.no(claude("cat %s | gh pr create -t t -F -" % self.bad))
    def test_cat_pipe_good(self): self.ok(claude("cat %s | gh pr create -t t -F -" % self.good))
    def test_cat_pipe_long_flag(self): self.no(claude("cat %s | gh pr create --title t --body-file -" % self.bad))
    def test_cat_pipe_relative_cwd(self): self.no(claude("cat bad.md | gh pr create -t t -F -", cwd=self.d))
    def test_cat_pipe_after_cd(self): self.no(claude("cd %s && cat bad.md | gh pr create -t t -F -" % self.d))
    def test_redirect_bad(self): self.no(claude("gh pr create -t t -F - < %s" % self.bad))
    def test_redirect_good(self): self.ok(claude("gh pr create -t t -F - < %s" % self.good))
    def test_redirect_no_space(self): self.no(claude("gh pr create -t t -F - <%s" % self.bad))
    def test_glab_cat(self): self.no(claude("cat %s | glab mr create -t t --description-file -" % self.bad))
    def test_cursor(self):
        self.no(cursor("cat %s | gh pr create -t t -F -" % self.bad)); self.ok(cursor("cat %s | gh pr create -t t -F -" % self.good))
    def test_edit(self): self.no(claude("cat %s | gh pr edit 3 -F -" % self.bad))
    def test_written_then_piped(self):
        p = os.path.join(self.d, "fresh.md")
        self.no(claude("cat > %s <<'EOF'\n%sEOF\ncat %s | gh pr create -t t -F -" % (p, BAD, p)))
        self.ok(claude("cat > %s <<'EOF'\n%sEOF\ncat %s | gh pr create -t t -F -" % (p, GOOD, p)))
    def test_missing_file_fails_open(self): self.ok(claude("cat /nonexistent/x.md | gh pr create -t t -F -"))
    def test_variable_path_fails_open(self): self.ok(claude("cat $BODY | gh pr create -t t -F -"))
    def test_echo_still_fails_open(self): self.ok(claude("echo hi | gh pr create -t t -F -"))
    def test_other_producer_fails_open(self): self.ok(claude("git log -1 --format=%%B | gh pr create -t t -F -"))
    def test_heredoc_stdin_still_works(self):
        self.no(claude("cat <<'EOF' | gh pr create -t t -F -\n%sEOF" % BAD)); self.ok(claude("cat <<'EOF' | gh pr create -t t -F -\n%sEOF" % GOOD))
if __name__ == "__main__": unittest.main()
