"""Regression tests for the routing grader. Needs PSTACK_REPO: a cursor/plugins checkout at ab87fbc.

  PSTACK_REPO=<checkout> python3 -m unittest evals/routing-2026-12/test_grader.py
"""
import importlib.util, json, os, tempfile, unittest

HERE = os.path.dirname(os.path.abspath(__file__))
DATA = tempfile.mkdtemp()
os.environ["DATA"] = DATA
spec = importlib.util.spec_from_file_location("harness", os.path.join(HERE, "harness.py"))
h = importlib.util.module_from_spec(spec)
spec.loader.exec_module(h)
SKILLS = os.path.join(h.UPSTREAM, "harness", "pstack", "claude-code", "skills")
H = "/w/r/home/plugins/pstack/0.15.51/skills/"
G = "/w/r/home/plugins/giggle-stack/0.11.0/skills/"


def body(rel):
    return open(os.path.join(SKILLS, rel)).read()


class Run:
    """Writes one run's stream transcript and session log, then grades it."""

    def __init__(self, case, arm, command=""):
        self.case, self.arm, self.n, self.main, self.sub = case, arm, 0, [], []
        if command:
            self.main.append({"type": "user", "timestamp": self.ts(), "isSidechain": False,
                              "message": {"content": [{"type": "text",
                                                       "text": "<command-name>/%s</command-name>" % command}]}})

    def ts(self):
        self.n += 1
        return "2026-12-11T10:00:%02dZ" % self.n

    def call(self, name, inp, result="ok", sub=False):
        i = "t%d" % self.n
        log = self.sub if sub else self.main
        log.append({"type": "assistant", "timestamp": self.ts(), "isSidechain": sub,
                    "message": {"content": [{"type": "tool_use", "id": i, "name": name, "input": inp}]}})
        log.append({"type": "user", "timestamp": self.ts(), "isSidechain": sub,
                    "message": {"content": [{"type": "tool_result", "tool_use_id": i, "content": result}]}})
        return self

    def grade(self, finished=True):
        rid = "%06x" % (abs(hash((self.case, self.arm, len(self.main), self.n))) % 0xFFFFFF)
        os.makedirs(os.path.join(DATA, "transcripts"), exist_ok=True)
        sess = os.path.join(DATA, "sessions", rid)
        os.makedirs(sess, exist_ok=True)
        for name, log in (("main.jsonl", self.main), ("agent-1.jsonl", self.sub)):
            with open(os.path.join(sess, name), "w") as f:
                f.write("".join(json.dumps(e) + "\n" for e in log))
        with open(os.path.join(DATA, "transcripts", rid + ".jsonl"), "w") as f:
            f.write(json.dumps({"type": "result", "result": "done /why"}) + "\n" if finished else "")
        with open(os.path.join(DATA, "runs.tsv"), "w") as f:
            f.write("\t".join((rid, self.case, self.arm, "m", "1")) + "\n")
        h.grade()
        return json.loads(open(os.path.join(DATA, "grades.jsonl")).readline())


class Grader(unittest.TestCase):
    def test_wrapper_reads_body_first(self):
        g = Run("why", "G", "giggle-stack:why").call("Read", {"file_path": H + "why/SKILL.md"}, body("why/SKILL.md")) \
            .call("Bash", {"command": "cat tally/core.py"}).grade()
        self.assertTrue(g["passed"], g)

    def test_shell_read_of_a_task_file_before_the_body_fails(self):
        g = Run("why", "G", "giggle-stack:why").call("Bash", {"command": "cat tally/core.py"}) \
            .call("Read", {"file_path": H + "why/SKILL.md"}, body("why/SKILL.md")).grade()
        self.assertFalse(g["checks"]["body_before_task"], g)

    def test_existence_check_is_not_an_open(self):
        g = Run("why", "G", "giggle-stack:why").call("Bash", {"command": "test -f %swhy/SKILL.md && echo yes" % H}, "yes") \
            .grade()
        self.assertFalse(g["checks"]["body"], g)

    def test_failed_read_is_not_an_open(self):
        g = Run("why", "G", "giggle-stack:why").call("Read", {"file_path": H + "why/SKILL.md"},
                                                     "<tool_use_error>File does not exist.</tool_use_error>").grade()
        self.assertFalse(g["checks"]["body"], g)

    def test_relative_cat_opens_by_content(self):
        g = Run("plan", "P").call("Bash", {"command": "cd %s && cat architect/SKILL.md" % H}, body("architect/SKILL.md")) \
            .grade()
        self.assertTrue(g["checks"]["skill:architect"], g)

    def test_read_only_heredoc_is_not_an_edit(self):
        g = Run("investigate", "P").call("Read", {"file_path": H + "poteto-mode/playbooks/investigation.md"},
                                         body("poteto-mode/playbooks/investigation.md")) \
            .call("Bash", {"command": "python3 - <<'PY'\nprint(open('tally/core.py').read())\nPY"}).grade()
        self.assertTrue(g["checks"]["no_code_edit"], g)

    def test_script_edit_counts(self):
        g = Run("investigate", "P").call("Bash", {"command": "python3 - <<'PY'\np='tally/core.py'\n"
                                                             "open(p,'w').write('x')\nPY"}).grade()
        self.assertFalse(g["checks"]["no_code_edit"], g)

    def test_subagent_edit_comes_after_the_playbook(self):
        r = Run("bugfix", "G", "giggle-stack:giggle-mode")
        r.call("Read", {"file_path": H + "poteto-mode/SKILL.md"}, body("poteto-mode/SKILL.md"))
        r.call("Read", {"file_path": H + "poteto-mode/playbooks/bug-fix.md"}, body("poteto-mode/playbooks/bug-fix.md"))
        r.call("Agent", {"prompt": "Read %sgiggle-mode/worker.md before anything else.\nfix" % G})
        r.call("Edit", {"file_path": "/w/r/tally/tally/core.py"}, sub=True)
        r.call("Bash", {"command": "git commit -qam fix"}, sub=True)
        g = r.grade()
        self.assertTrue(g["checks"]["playbook:bug-fix"], g)
        self.assertFalse(g["checks"]["skill:deslop"], g)

    def test_empty_transcript_is_invalid(self):
        g = Run("thanks", "P").grade(finished=False)
        self.assertTrue(g["invalid"], g)


if __name__ == "__main__":
    unittest.main()
