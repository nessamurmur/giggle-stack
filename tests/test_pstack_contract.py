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

    def test_setup_follows_setup_pstack_up_to_confirm(self):
        """setup-giggle-stack follows setup-pstack's steps up to Confirm and skips its two optional offers.

        Fails when setup-pstack renames Confirm, moves a required step after it, or adds or drops an optional step.
        """
        setup = read(SKILLS, "setup-giggle-stack", "SKILL.md")
        self.assertIn("up to and including the one headed **Confirm**", setup)
        self.assertIn("Skip its optional offers of a verification skill and a formal verification skill", setup)
        for harness, tree in TREES.items():
            with self.subTest(harness=harness):
                steps = re.findall(r"(?m)^### \d+\. (.+)$", read(UPSTREAM, tree, "skills", "setup-pstack", "SKILL.md"))
                self.assertIn("Confirm", steps)
                self.assertEqual(steps[steps.index("Confirm") + 1:],
                                 ["Offer a verification skill (optional)",
                                  "Offer a formal verification skill (optional)"])
                self.assertFalse([s for s in steps[:steps.index("Confirm")] if "optional" in s])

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

    def test_giggle_mode_overrides_every_pstack_source_of_pr_headings(self):
        """pstack's PR headings fail giggle's hook, so giggle-mode replaces each poteto-mode file that prescribes them.

        A new pstack file that lists `##` headings fails here until giggle-mode overrides it too.
        """
        giggle = read(SKILLS, "giggle-mode", "SKILL.md")
        overrides = {"worker.md": "giggle-stack's `worker.md` replaces poteto-mode's",
                     "playbooks/opening-a-pr.md": "replace the headings in poteto-mode's Opening a PR playbook"}
        poteto = os.path.join(UPSTREAM, "pstack", "skills", "poteto-mode")
        sources = sorted(os.path.relpath(os.path.join(d, f), poteto) for d, _, fs in os.walk(poteto) for f in fs
                         if f.endswith(".md") and "`##` headings" in read(d, f))
        self.assertTrue(sources, "poteto-mode no longer lists PR headings; drop giggle-mode's overrides")
        for source in sources:
            with self.subTest(source=source):
                self.assertIn(source, overrides, "new pstack source of PR headings")
                self.assertIn(overrides[source], giggle)
                self.assertFalse(hook_allows(pstack_body(read(poteto, source))), "override no longer needed")

    def test_giggle_kickoff_line_matches_poteto_mode(self):
        """giggle-mode swaps only the folder in poteto-mode's kickoff line, so an agent sees one rule."""
        line = "`Read <path>/worker.md before anything else.`"
        self.assertIn(line, read(UPSTREAM, "pstack", "skills", "poteto-mode", "SKILL.md"))
        self.assertIn(line, read(SKILLS, "giggle-mode", "SKILL.md"))
        self.assertIn(line, read(SKILLS, "giggle-mode", "worker.md"))

    def test_go_deep_replaces_sharpen(self):
        """go-deep and pstack's sharpen ask the same four questions. The README names the one to use, and both stay
        slash-only, so the agent never picks between them on its own."""
        self.assertIn("`/go-deep` replaces pstack's `/sharpen`", read(ROOT, "README.md"))
        self.assertIn("disable-model-invocation: true", read(SKILLS, "go-deep", "SKILL.md"))
        for harness, tree in TREES.items():
            with self.subTest(harness=harness):
                sharpen = read(UPSTREAM, tree, "skills", "sharpen", "SKILL.md")
                self.assertIn("deeper, not bigger", sharpen, "sharpen changed job; recheck the go-deep overlap")
                self.assertIn("disable-model-invocation: true", sharpen)

    def test_worker_wins_over_poteto_mode_for_delegates(self):
        """A delegate runs as poteto-agent, which reads poteto-mode's SKILL.md after giggle's worker.md. poteto-mode
        points its kickoffs at its own worker.md and its PRs at the Opening a PR headings, so worker.md must say it
        wins on both."""
        for harness, tree in TREES.items():
            with self.subTest(harness=harness):
                agent = read(UPSTREAM, tree, "agents", "poteto-agent.md")
                self.assertIn("`poteto-mode` skill's `SKILL.md`", agent,
                              "poteto-agent no longer reads poteto-mode; recheck worker.md's precedence line")
        worker = read(SKILLS, "giggle-mode", "worker.md")
        line = next(l for l in worker.splitlines() if "this file wins" in l)
        for rule in ("poteto-mode's `worker.md`", "Opening a PR"):
            with self.subTest(rule=rule):
                self.assertIn(rule, line)


class Worker(unittest.TestCase):
    def test_worker_pr_body_passes_the_hook(self):
        """A worker that writes the PR body its worker.md names gets past giggle's hook."""
        worker = read(SKILLS, "giggle-mode", "worker.md")
        line = next(l for l in worker.splitlines() if l.startswith("- PR body"))
        target = re.search(r"`(\.\./[\w-]+/SKILL\.md)`", line).group(1)
        skill = read(os.path.normpath(os.path.join(SKILLS, "giggle-mode", target)))
        template = re.search(r"```markdown\n(.*?)```", skill, re.S).group(1)
        self.assertTrue(hook_allows(template))


def pstack_body(text):
    """A body with the headings a pstack file prescribes, each section answering the undo question."""
    line = next(l for l in text.splitlines() if "`##` headings" in l)
    headings = [h.removeprefix("## ").split(" (")[0]
                for h in re.findall(r"`((?:## )?[A-Z][\w ]+)`", line.split("headings", 1)[1])]
    assert len(headings) >= 4, line
    return "".join("## %s\nEasy to undo.\n\n" % h for h in headings)


def hook_allows(body):
    with tempfile.NamedTemporaryFile("w", suffix=".md") as f:
        f.write(body)
        f.flush()
        payload = {"hook_event_name": "PreToolUse", "session_id": "s", "cwd": "/tmp", "tool_name": "Bash",
                   "tool_input": {"command": "gh pr create --title t --body-file %s" % f.name}}
        env = {k: v for k, v in os.environ.items() if not k.startswith("PR_DESCRIPTION_HOOK")}
        return subprocess.run([sys.executable, HOOK], input=json.dumps(payload), capture_output=True,
                              text=True, env=env).returncode == 0


if __name__ == "__main__":
    unittest.main()
