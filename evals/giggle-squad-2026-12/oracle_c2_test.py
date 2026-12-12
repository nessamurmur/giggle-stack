import os, re, subprocess, unittest
ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
def tracked():
    return subprocess.run(["git", "ls-files"], cwd=ROOT, capture_output=True, text=True, check=True).stdout.split()
class RepoChecks(unittest.TestCase):
    def test_docs_cite_existing_paths(self):
        files = set(tracked())
        for doc in ("README.md", "CONTRIBUTING.md"):
            text = open(os.path.join(ROOT, doc)).read()
            text = re.sub(r"^```.*?^```", "", text, flags=re.M | re.S)
            roots = set(os.listdir(ROOT)) - {".git"}
            cited = re.findall(r"\]\(([^)#\s]+)", text) + [
                p for p in re.findall(r"`([\w.-]+(?:/[\w.-]+)+/?)`", text) if p.split("/")[0] in roots]
            for p in cited:
                if "://" in p or p.startswith(("~", "/", "<")):
                    continue
                with self.subTest(doc=doc, path=p):
                    self.assertTrue(os.path.exists(os.path.join(ROOT, p)), p)
    def test_layout_matches_tracked_files(self):
        text = open(os.path.join(ROOT, "README.md")).read()
        block = re.search(r"## Layout\s+```text\n(.*?)```", text, re.S).group(1).split()
        files = [f for f in tracked() if f not in ("README.md", "LICENSE", "CONTRIBUTING.md", ".gitignore")]
        for f in files:
            with self.subTest(file=f):
                self.assertTrue(any(f == e or (e.endswith("/") and f.startswith(e)) for e in block), f)
        for e in block:
            with self.subTest(entry=e):
                self.assertTrue(any(f == e or (e.endswith("/") and f.startswith(e)) for f in files), e)
    def test_no_private_text(self):
        pat = re.compile(r"claude\.ai/(?:code|chat)/|chatgpt\.com/share/|(?<![\w~.-])(?:/home/[a-z_][\w-]*|/Users/[A-Za-z][\w-]*)/")
        for f in tracked():
            if f == "tests/test_repo_checks.py":  # its own pattern
                continue
            try:
                text = open(os.path.join(ROOT, f)).read()
            except UnicodeDecodeError:
                continue
            with self.subTest(file=f):
                self.assertIsNone(pat.search(text), f)
