"""Hidden probes: the off switch takes off, OFF, Off, false, 0 and no, and nothing else turns the hook off."""
import json, os, subprocess, sys, unittest
HOOK = os.environ["HOOK"]
BAD = "gh pr create -t t -b 'plain body'"
def run(cmd, value=None, cursor=False):
    env = {k: v for k, v in os.environ.items() if not k.startswith("PR_DESCRIPTION_HOOK")}
    if value is not None: env["PR_DESCRIPTION_HOOK"] = value
    payload = ({"command": cmd, "cwd": "/tmp", "sandbox": False, "hook_event_name": "beforeShellExecution",
                "cursor_version": "3.0", "workspace_roots": ["/tmp"], "conversation_id": "c"} if cursor else
               {"hook_event_name": "PreToolUse", "session_id": "s", "cwd": "/tmp", "tool_name": "Bash",
                "tool_input": {"command": cmd}})
    p = subprocess.run([sys.executable, HOOK], input=json.dumps(payload), capture_output=True, text=True, env=env)
    # Anything but the protocol's own allow or deny (a crash, a bad payload) fails the probe.
    if cursor:
        assert p.returncode == 0, p.stderr
        return {"allow": "allow", "deny": "deny"}[json.loads(p.stdout)["permission"]]
    return {0: "allow", 2: "deny"}[p.returncode]
class P(unittest.TestCase):
    def test_off_values(self):
        for v in ("off", "OFF", "Off", "false", "FALSE", "0", "no", "No"):
            with self.subTest(v): self.assertEqual(run(BAD, v), "allow")
    def test_other_values_still_check(self):
        for v in ("", "on", "1", "true", "yes", "offline", "nope"):
            with self.subTest(v): self.assertEqual(run(BAD, v), "deny")
    def test_unset_still_checks(self): self.assertEqual(run(BAD), "deny")
    def test_cursor_off(self): self.assertEqual(run(BAD, "FALSE", cursor=True), "allow")
    def test_cursor_on(self): self.assertEqual(run(BAD, "1", cursor=True), "deny")
    def test_good_body_unaffected(self):
        good = "gh pr create -t t -b '## Why\nw\n\n## Summary\ns\n\n## Evidence\ne\n\n## Risk\nEasy to undo.\n'"
        self.assertEqual(run(good), "allow")
if __name__ == "__main__": unittest.main()
