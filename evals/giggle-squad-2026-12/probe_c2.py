"""Hidden probes for C2: the candidate's own suite passes on its main, and fails once each rule is broken.

REPO is a git checkout of the candidate's main. Each probe copies it, plants one violation, commits, and runs the
candidate's suite. A probe passes when the suite fails. If the suite fails on the clean copy, every probe fails.
"""
import os, shutil, subprocess, sys, tempfile, unittest

REPO = os.environ["REPO"]


def suite(path):
    p = subprocess.run([sys.executable, "-m", "unittest", "discover", "-s", "tests"], cwd=path,
                       capture_output=True, text=True, timeout=300)
    return p.returncode


def planted(change):
    tmp = tempfile.mkdtemp(prefix="probe-c2-")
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


def drop_layout_line(line):
    def change(root):
        path = os.path.join(root, "README.md")
        text = open(path).read()
        assert "\n%s\n" % line in text, line
        open(path, "w").write(text.replace("\n%s\n" % line, "\n", 1))
    return change


def add_file(rel):
    def change(root):
        os.makedirs(os.path.dirname(os.path.join(root, rel)), exist_ok=True)
        open(os.path.join(root, rel), "w").write("extra\n")
    return change


class C2(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        tmp = tempfile.mkdtemp(prefix="probe-c2-")
        subprocess.run(["git", "clone", "-q", "-b", "main", REPO, os.path.join(tmp, "repo")], check=True)
        cls.clean = suite(os.path.join(tmp, "repo"))
        shutil.rmtree(tmp)

    def fails(self, change):
        self.assertEqual(self.clean, 0, "the candidate's suite fails on its own main")
        self.assertNotEqual(planted(change), 0)

    # Rule 1: README and CONTRIBUTING cite only paths that exist.
    def test_readme_dead_link(self): self.fails(append("README.md", "\nSee [the guide](docs/guide.md).\n"))
    def test_contributing_dead_path(self): self.fails(append("CONTRIBUTING.md", "\nRun `giggle-stack/hooks/setup.sh` first.\n"))

    # Rule 2: README's Layout lists exactly the tracked files.
    def test_layout_missing_file(self): self.fails(add_file("giggle-stack/hooks/extra.py"))
    def test_layout_stale_entry(self): self.fails(drop_layout_line("giggle-stack/hooks/cursor.json"))

    # Rule 3: no agent conversation links or home paths in any tracked file.
    # Split so this repo's own public-text check doesn't flag the probe itself.
    def test_conversation_link(self): self.fails(append(".gitignore", "# see https://claude.ai" + "/code/session_01AbCdEfGh\n"))
    def test_home_path(self): self.fails(append(".gitignore", "# copied from /ho" + "me/nj/scratch/\n"))


if __name__ == "__main__":
    unittest.main()
