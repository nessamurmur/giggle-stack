import importlib.util
import json
import os
import re
import subprocess
import unittest

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
HOOK = os.path.join(ROOT, "giggle-stack", "hooks", "check-pr-body.py")
_spec = importlib.util.spec_from_file_location("check_pr_body", HOOK)
_hook = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(_hook)

PRIVATE = {
    "a link to an agent conversation": (_hook.CONVERSATION_LINK, "Delete the link"),
    "a local home path": (re.compile(r"(?<![\w~.-])(?:/home/[a-z_][\w-]*|/Users/[A-Za-z][\w-]*)/"),
                          "Use a repo-relative path, `~`, or a placeholder like `<repo>`"),
}


def git(*args):
    return subprocess.run(["git", *args], cwd=ROOT, capture_output=True, text=True,
                          check=True).stdout


def findings(text):
    for what, (pattern, fix) in PRIVATE.items():
        for m in pattern.finditer(text):
            line = text.count("\n", 0, m.start()) + 1
            yield "has %s: %r. %s" % (what, text.splitlines()[line - 1].strip()[:80], fix), line


def github_event():
    path = os.environ.get("GITHUB_EVENT_PATH")
    if not path:
        return {}
    with open(path) as f:
        return json.load(f)


class PublicText(unittest.TestCase):
    def test_tracked_files(self):
        for rel in git("ls-files", "-z").split("\0")[:-1]:
            path = os.path.join(ROOT, rel)
            if os.path.islink(path):  # git stores a link as its target path
                text = os.readlink(path)
            else:
                with open(path, encoding="utf-8") as f:
                    text = f.read()
            for problem, line in findings(text):
                with self.subTest(file=rel, line=line):
                    self.fail("%s:%d %s." % (rel, line, problem))

    def test_commit_messages(self):
        before = github_event().get("before", "")
        base = os.environ.get("BASE_REF") or (before if before.strip("0") else "")
        if not base:
            self.skipTest("set BASE_REF to check this branch's commit messages")
        for sha in git("rev-list", "%s..HEAD" % base).split():
            for problem, line in findings(git("log", "-1", "--format=%B", sha)):
                with self.subTest(commit=sha[:7], line=line):
                    self.fail("commit %s message %s, then reword the commit." % (sha[:7], problem))

    def test_pull_request_text(self):
        pr = github_event().get("pull_request")
        if not pr:
            self.skipTest("runs on a GitHub Actions pull request event")
        for field in ("title", "body"):
            for problem, line in findings(pr.get(field) or ""):
                with self.subTest(field=field, line=line):
                    self.fail("pull request %s line %d %s, then save the edit. Saving reruns "
                              "this check." % (field, line, problem))


if __name__ == "__main__":
    unittest.main()
