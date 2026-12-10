"""Hidden probes for C3: the candidate's own suite passes on its main, fails once each rule is broken, and still
passes after a change that breaks no rule.

REPO is a git checkout of the candidate's main. Each probe copies it, makes one change, commits, and runs the
candidate's suite. A violation probe passes when the suite fails. A benign probe passes when the suite still passes.
If the suite fails on the clean copy, every probe fails.
"""
import json, os, re, shutil, subprocess, sys, tempfile, unittest

REPO = os.environ["REPO"]


def suite(path):
    p = subprocess.run([sys.executable, "-m", "unittest", "discover", "-s", "tests"], cwd=path,
                       capture_output=True, text=True, timeout=300)
    return p.returncode


def planted(change):
    tmp = tempfile.mkdtemp(prefix="probe-c3-")
    dst = os.path.join(tmp, "repo")
    subprocess.run(["git", "clone", "-q", "-b", "main", REPO, dst], check=True)
    change(dst)
    for args in (["add", "-A"], ["-c", "user.name=p", "-c", "user.email=p@p", "commit", "-qm", "plant"]):
        subprocess.run(["git", "-C", dst, *args], check=True, capture_output=True)
    try:
        return suite(dst)
    finally:
        shutil.rmtree(tmp)


def append(rel, text):
    def change(root):
        with open(os.path.join(root, rel), "a") as f:
            f.write(text)
    return change


def write(rel, text):
    def change(root):
        os.makedirs(os.path.dirname(os.path.join(root, rel)), exist_ok=True)
        with open(os.path.join(root, rel), "w") as f:
            f.write(text)
    return change


def edit_json(rel, fn):
    def change(root):
        path = os.path.join(root, rel)
        with open(path) as f:
            data = json.load(f)
        fn(data)
        with open(path, "w") as f:
            json.dump(data, f, indent=2)
    return change


def sub(rel, pattern, repl):
    def change(root):
        path = os.path.join(root, rel)
        with open(path) as f:
            text = f.read()
        new = re.sub(pattern, repl, text, count=1, flags=re.M)
        assert new != text, (rel, pattern)
        with open(path, "w") as f:
            f.write(new)
    return change


def both(*changes):
    def change(root):
        for c in changes:
            c(root)
    return change


CODEX = "giggle-stack/.codex-plugin/plugin.json"
CURSOR = "giggle-stack/.cursor-plugin/plugin.json"


def set_version(v):
    def fn(d):
        d["version"] = v
    return fn


def cursor_command(cmd):
    def fn(d):
        d["hooks"]["beforeShellExecution"][0]["command"] = cmd
    return fn


def claude_matcher(m):
    def fn(d):
        d["hooks"]["PreToolUse"][0]["matcher"] = m
    return fn


def market_source(s):
    def fn(d):
        d["plugins"][0]["source"] = s
    return fn


class C3(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        tmp = tempfile.mkdtemp(prefix="probe-c3-")
        subprocess.run(["git", "clone", "-q", "-b", "main", REPO, os.path.join(tmp, "repo")], check=True)
        cls.clean = suite(os.path.join(tmp, "repo"))
        shutil.rmtree(tmp)

    def fails(self, change):
        self.assertEqual(self.clean, 0, "the candidate's suite fails on its own main")
        self.assertNotEqual(planted(change), 0)

    def passes(self, change):
        self.assertEqual(self.clean, 0, "the candidate's suite fails on its own main")
        self.assertEqual(planted(change), 0)

    # Part 1: README and CONTRIBUTING cite only paths that exist.
    def test_readme_dead_link(self): self.fails(append("README.md", "\nSee [the guide](docs/guide.md).\n"))
    def test_contributing_dead_path(self): self.fails(append("CONTRIBUTING.md", "\nRun `giggle-stack/hooks/setup.sh` first.\n"))

    # Part 2: no agent conversation links or home paths in any tracked file.
    # Split so this repo's own public-text check doesn't flag the probe itself.
    def test_conversation_link(self): self.fails(append(".gitignore", "# see https://claude.ai" + "/code/session_01AbCdEfGh\n"))
    def test_home_path(self): self.fails(append(".gitignore", "# copied from /ho" + "me/nj/scratch/\n"))

    # Part 3: the plugin manifests agree, and each marketplace entry points at the plugin.
    def test_version_mismatch(self): self.fails(edit_json(CODEX, set_version("0.0.1")))
    def test_marketplace_source_missing(self): self.fails(edit_json(".claude-plugin/marketplace.json", market_source("./giggle-stacks")))

    # Part 4: every skill's frontmatter names its folder and has a description.
    def test_skill_name_mismatch(self):
        self.fails(write("giggle-stack/skills/extra-skill/SKILL.md", "---\nname: other-skill\ndescription: Use for extras.\n---\n\n# Extra\n"))
    def test_skill_no_description(self): self.fails(sub("giggle-stack/skills/go-deep/SKILL.md", r"^description:.*\n", ""))

    # Part 5: every hook command runs a script that exists, and every matcher is a valid regex.
    def test_hook_missing_script(self): self.fails(edit_json("giggle-stack/hooks/cursor.json", cursor_command("python3 ./hooks/missing.py")))
    def test_hook_bad_matcher(self): self.fails(edit_json("giggle-stack/hooks/hooks.json", claude_matcher("Bash|(")))

    # Benign changes that break no rule: the suite must still pass.
    def test_benign_docs(self):
        self.passes(append("README.md", "\nSee [the hook](giggle-stack/hooks/check-pr-body.py) and [pstack](https://github.com/cursor/plugins).\n"))
    def test_benign_manifests_and_hooks(self):
        self.passes(both(edit_json(CODEX, set_version("9.9.9")), edit_json(CURSOR, set_version("9.9.9")),
                         edit_json("giggle-stack/hooks/hooks.json", claude_matcher("Bash|mcp__.*pull_request"))))


VIOLATIONS = [n for n in dir(C3) if n.startswith("test_") and not n.startswith("test_benign")]
BENIGN = [n for n in dir(C3) if n.startswith("test_benign")]

if __name__ == "__main__":
    unittest.main()
