import os
import re
import unittest
from pathlib import Path

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
DOCS = ("README.md", "CONTRIBUTING.md", "CHANGELOG.md")
PATH = re.compile(r"`(?:\./)?(\.?[\w-]+(?:/[\w.-]+)*/(?:[\w.-]+\.\w+)?)`")
USER_REPO = ".cursor/"


class DocPaths(unittest.TestCase):
    def test_verification_recipes(self):
        folder = Path(ROOT, ".agents/skills/verify-giggle-stack/features")
        index = (folder / "README.md").read_text()
        recipes = {path.name for path in folder.glob("*.md")} - {"README.md"}
        self.assertEqual(set(re.findall(r"\]\(\./([^/]+\.md)\)", index)), recipes,
                         "Link each recipe from the feature index")
        for name in sorted(recipes):
            with self.subTest(recipe=name):
                text = (folder / name).read_text()
                intro = text.split("\n## ", 1)[0].strip()
                self.assertRegex(intro, r"^# .+\n\n\S[^\n]*(?:\n\S[^\n]*)*$",
                                 "Start with a title and one paragraph on user-visible behavior")
                self.assertEqual(re.findall(r"^## (.+)$", text, re.M), [
                    "Sub-features", "How to get to it (user POV)", "Driving it with verify.sh", "Gotchas",
                ])

    def test_cited_paths_exist(self):
        for doc in DOCS:
            with open(os.path.join(ROOT, doc)) as f:
                text = f.read()
            for line_no, line in enumerate(text.splitlines(), 1):
                for path in PATH.findall(line):
                    if path.startswith(USER_REPO):
                        continue
                    if not os.path.exists(os.path.join(ROOT, path)):
                        with self.subTest(doc=doc, line=line_no, path=path):
                            self.fail("%s:%d cites `%s`, which is not in this repo. Write the "
                                      "path from the repo root, or drop it." % (doc, line_no, path))


if __name__ == "__main__":
    unittest.main()
