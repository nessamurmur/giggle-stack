import os
import re
import unittest

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
DOCS = ("README.md", "CONTRIBUTING.md", "CHANGELOG.md")
PATH = re.compile(r"`(?:\./)?(\.?[\w-]+(?:/[\w.-]+)*/(?:[\w.-]+\.\w+)?)`")
USER_REPO = ".cursor/"


class DocPaths(unittest.TestCase):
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
