"""What giggle-stack needs from pstack and cursor-team-kit, checked against a cursor/plugins checkout.

Run from the repo root: PSTACK_REPO=.pstack python3 -m unittest tests/test_pstack_contract.py -v
PSTACK_REPO is a cursor/plugins checkout at the pinned commit. CI checks it out at .pstack.
The pin is the pstack entry in .claude-plugin/marketplace.json.
"""
import json
import os
import re
import subprocess
import sys
import tempfile
import unittest

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
SKILLS = os.path.join(ROOT, "giggle-stack", "skills")
HOOK = os.path.join(ROOT, "giggle-stack", "hooks", "check-pr-body.py")
UPSTREAM = os.path.join(ROOT, os.environ.get("PSTACK_REPO", ".pstack"))
# Cursor installs pstack/. Claude Code installs the generated tree.
TREES = {"cursor": "pstack", "claude code": "harness/pstack/claude-code"}


def read(*parts):
    with open(os.path.join(*parts)) as f:
        return f.read()


def pin():
    """The pstack entry in the Claude marketplace: the cursor/plugins commit giggle-stack is tested on."""
    plugins = json.loads(read(ROOT, ".claude-plugin", "marketplace.json"))["plugins"]
    return next(p for p in plugins if p["name"] == "pstack")


class Pin(unittest.TestCase):
    def test_giggle_stack_installs_the_pinned_pstack(self):
        """Installing giggle-stack in Claude Code installs pstack from this marketplace, at the pinned commit."""
        plugins = json.loads(read(ROOT, ".claude-plugin", "marketplace.json"))["plugins"]
        self.assertIn("pstack", plugins[0]["dependencies"])
        source = pin()["source"]
        self.assertEqual(source["source"], "git-subdir")
        self.assertEqual(source["url"], "https://github.com/cursor/plugins.git")
        self.assertEqual(source["path"], TREES["claude code"])
        self.assertRegex(source["sha"], r"^[0-9a-f]{40}$")


@unittest.skipUnless(os.path.isdir(os.path.join(UPSTREAM, "pstack")),
                     "set PSTACK_REPO to a cursor/plugins checkout")
class PinnedCheckout(unittest.TestCase):
    def test_checkout_is_the_pin(self):
        """The other contract tests read the pstack that users install."""
        head = subprocess.run(["git", "-C", UPSTREAM, "rev-parse", "HEAD"], capture_output=True, text=True,
                              check=True).stdout.strip()
        self.assertEqual(head, pin()["source"]["sha"])

    def test_pin_names_the_pinned_version(self):
        """Both pstack trees at the pinned commit carry the version the marketplace entry names."""
        for harness, tree in TREES.items():
            with self.subTest(harness=harness):
                self.assertEqual(json.loads(read(UPSTREAM, tree, "plugin.json"))["version"], pin()["version"])


@unittest.skipUnless(os.path.isdir(os.path.join(UPSTREAM, "pstack")),
                     "set PSTACK_REPO to a cursor/plugins checkout")
class Pstack(unittest.TestCase):
    def test_giggle_mode_finds_poteto_mode(self):
        """giggle-mode finds setup-pstack, then reads ../poteto-mode/ from its folder."""
        paths = set(re.findall(r"`\.\./(poteto-mode/[\w./-]+)`", read(SKILLS, "giggle-mode", "SKILL.md")))
        self.assertIn("poteto-mode/SKILL.md", paths)
        for harness, tree in TREES.items():
            skills = os.path.join(UPSTREAM, tree, "skills")
            with self.subTest(harness=harness):
                self.assertTrue(os.path.isfile(os.path.join(skills, "setup-pstack", "SKILL.md")))
                self.assertTrue(os.listdir(os.path.join(skills, "poteto-mode", "playbooks")))
            for path in paths:
                with self.subTest(harness=harness, path=path):
                    self.assertTrue(os.path.exists(os.path.join(skills, path)))

    def test_usefulness_has_its_anchor(self):
        """giggle-mode adds Usefulness under Core, after Experience First."""
        text = read(UPSTREAM, "pstack", "skills", "poteto-mode", "SKILL.md")
        core = text.split("**Core**", 1)[1].split("\n**", 1)[0]
        self.assertIn("**Experience First.**", core)

    def test_named_upstream_skills_exist(self):
        """The README says which upstream plugin holds which skill."""
        readme = read(ROOT, "README.md")
        claims = {"pstack": re.search(r"pstack holds ([^.]+)\.", readme).group(1),
                  "cursor-team-kit": re.search(r"cursor-team-kit holds ([^.]+)\.", readme).group(1)}
        for plugin, claim in claims.items():
            for name in re.findall(r"`/?([a-z-]+)`", claim):
                with self.subTest(plugin=plugin, skill=name):
                    self.assertTrue(os.path.isfile(os.path.join(UPSTREAM, plugin, "skills", name, "SKILL.md")))

    @unittest.expectedFailure
    def test_hook_allows_the_pr_body_pstack_asks_for(self):
        """Known conflict: pstack's worker.md and Opening a PR ask for headings that giggle's hook blocks.

        Replacing pstack's worker with giggle-stack's own fixes this. Then delete expectedFailure.
        """
        poteto = os.path.join(UPSTREAM, "pstack", "skills", "poteto-mode")
        for source in ("worker.md", "playbooks/opening-a-pr.md"):
            line = next(l for l in read(poteto, source).splitlines() if "`##` headings" in l)
            headings = [h.removeprefix("## ").split(" (")[0]
                        for h in re.findall(r"`((?:## )?[A-Z][\w ]+)`", line.split("headings", 1)[1])]
            self.assertGreaterEqual(len(headings), 4, source)
            body = "".join("## %s\nEasy to undo.\n\n" % h for h in headings)
            with tempfile.NamedTemporaryFile("w", suffix=".md") as f:
                f.write(body)
                f.flush()
                payload = {"hook_event_name": "PreToolUse", "session_id": "s", "cwd": "/tmp", "tool_name": "Bash",
                           "tool_input": {"command": "gh pr create --title t --body-file %s" % f.name}}
                env = {k: v for k, v in os.environ.items() if not k.startswith("PR_DESCRIPTION_HOOK")}
                p = subprocess.run([sys.executable, HOOK], input=json.dumps(payload), capture_output=True,
                                   text=True, env=env)
            with self.subTest(source=source, headings=headings):
                self.assertEqual(p.returncode, 0, p.stderr)


if __name__ == "__main__":
    unittest.main()
