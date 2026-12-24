"""What giggle-stack needs from pstack, checked against a cursor/plugins checkout.

Run from the repo root: PSTACK_REPO=.pstack python3 -m unittest tests/test_pstack_contract.py -v
PSTACK_REPO is a cursor/plugins checkout at the pinned commit. CI checks it out at .pstack.
The pin is the pstack entry in .claude-plugin/marketplace.json.
"""
import json
import os
import re
import shlex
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

    def test_setup_owns_role_model_defaults(self):
        """setup-giggle-stack owns its own role defaults covering every role poteto-mode names, without scraping setup-pstack."""
        setup = read(SKILLS, "setup-giggle-stack", "SKILL.md")
        self.assertIsNone(re.search(r"`grep [^`]+`", setup), "setup-giggle-stack should own its defaults instead of grepping setup-pstack")
        block = setup.split("```text\n", 1)[1].split("```", 1)[0]
        m = re.search(r"(?m)^# defaults: (giggle-\d+)$", block)
        self.assertIsNotNone(m)
        marker = "# defaults: %s" % m.group(1)
        for name in ("SKILL.md", "worker.md"):
            with self.subTest(file=name):
                self.assertIn(marker, read(SKILLS, "giggle-mode", name))
        for role in ("feature, refactoring", "bug-fix", "perf-issue", "hillclimb",
                     "judgment and prose", "arena runners", "arena cross-judge pool",
                     "swarm workers", "interrogate reviewers"):
            with self.subTest(role=role):
                self.assertIn("%s:" % role, block)

    def test_usefulness_has_its_anchor(self):
        """giggle-mode adds Usefulness under Core, after Experience First."""
        text = read(UPSTREAM, "pstack", "skills", "poteto-mode", "SKILL.md")
        core = text.split("**Core**", 1)[1].split("\n**", 1)[0]
        self.assertIn("**Experience First.**", core)

    def test_named_upstream_skills_exist(self):
        """The README says which skills pstack holds."""
        claim = re.search(r"pstack holds ([^.]+)\.", read(ROOT, "README.md")).group(1)
        for name in re.findall(r"`/?([a-z-]+)`", claim):
            with self.subTest(skill=name):
                self.assertTrue(os.path.isfile(os.path.join(UPSTREAM, "pstack", "skills", name, "SKILL.md")))

    def test_giggle_stack_ships_every_cursor_team_kit_skill_pstack_names(self):
        """pstack names some cursor-team-kit skills (`/deslop` before commit, `control-ui` and `control-cli` to ship).
        giggle-stack ships a skill of each name, so giggle-mode runs without cursor-team-kit. Fails when pstack starts
        naming another one, until giggle-stack ships it too."""
        kit = os.listdir(os.path.join(UPSTREAM, "cursor-team-kit", "skills"))
        named = set()
        for tree in TREES.values():
            for d, _, fs in os.walk(os.path.join(UPSTREAM, tree)):
                for f in fs:
                    if f.endswith(".md"):
                        text = read(d, f)
                        named.update(n for n in kit if re.search(r"`/?%s`" % re.escape(n), text))
        self.assertIn("deslop", named, "pstack no longer names deslop; recheck what giggle-stack ships")
        giggle = read(SKILLS, "giggle-mode", "SKILL.md")
        worker = read(SKILLS, "giggle-mode", "worker.md")
        for name in sorted(named):
            with self.subTest(skill=name):
                self.assertTrue(os.path.isfile(os.path.join(SKILLS, name, "SKILL.md")), "giggle-stack must ship it")
                self.assertIn("`%s`" % name, giggle, "giggle-mode must say giggle-stack ships it")
                self.assertIn("`%s`" % name, worker, "worker.md must say giggle-stack ships it")

    def test_giggle_mode_overrides_every_pstack_source_of_pr_headings(self):
        """pstack's PR headings fail giggle's hook, so giggle-mode replaces each poteto-mode file that prescribes them.

        A new pstack file that lists `##` headings fails here until giggle-mode overrides it too.
        """
        giggle = read(SKILLS, "giggle-mode", "SKILL.md")
        overrides = {"worker.md": "giggle-stack's `worker.md` replaces poteto-mode's",
                     "playbooks/opening-a-pr.md": "replaces the Body rule in poteto-mode's Opening a PR playbook"}
        poteto = os.path.join(UPSTREAM, "pstack", "skills", "poteto-mode")
        sources = sorted(os.path.relpath(os.path.join(d, f), poteto) for d, _, fs in os.walk(poteto) for f in fs
                         if f.endswith(".md") and "`##` headings" in read(d, f))
        self.assertTrue(sources, "poteto-mode no longer lists PR headings; drop giggle-mode's overrides")
        self.assertIn("do not drop empty ones", giggle)
        self.assertIn("do not drop empty ones", read(SKILLS, "giggle-mode", "worker.md"))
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

    def test_worker_lists_every_poteto_mode_rule_it_replaces(self):
        """A delegate runs as poteto-agent, which reads poteto-mode's SKILL.md after giggle's worker.md. So worker.md
        lists, in one place, each poteto-mode rule giggle replaces: the kickoff path, the Opening a PR headings, the
        cursor-team-kit skills, Usefulness, and the OpenCode adapter. Fails when one goes missing from that list."""
        for harness, tree in TREES.items():
            with self.subTest(harness=harness):
                agent = read(UPSTREAM, tree, "agents", "poteto-agent.md")
                self.assertIn("`poteto-mode` skill's `SKILL.md`", agent,
                              "poteto-agent no longer reads poteto-mode; recheck worker.md's override list")
        worker = read(SKILLS, "giggle-mode", "worker.md")
        head = next(l for l in worker.splitlines() if "This list wins over poteto-mode" in l)
        block = worker.split(head, 1)[1].split("\n- ", 1)[0]
        poteto = read(UPSTREAM, "pstack", "skills", "poteto-mode", "SKILL.md")
        replaced = {"poteto-mode's `worker.md`": "`Read <path>/worker.md before anything else.`",
                    "Opening a PR": "Opening a PR",
                    "principle-usefulness": "**Experience First.**",
                    "harness/opencode.md": None,
                    "non-author": None}
        replaced.update({"`%s`" % n: "`%s`" % n for n in ("control-ui", "control-cli")})
        replaced["`deslop`"] = "`/deslop`"
        for ours, theirs in replaced.items():
            with self.subTest(rule=ours):
                self.assertIn(ours, block)
                if theirs:
                    self.assertIn(theirs, poteto, "poteto-mode dropped this rule; drop the override")

    def test_gate_replaces_the_non_author_verdict(self):
        """giggle's Gate takes the author's own evidence. pstack's Shipping and Autopilot-full playbooks count only a
        verdict from an agent that did not write the code. giggle-mode and worker.md say the Gate replaces it."""
        playbooks = os.path.join(UPSTREAM, "pstack", "skills", "poteto-mode", "playbooks")
        self.assertIn("did not write the code", read(playbooks, "shipping.md"), "Shipping dropped the rule; drop ours")
        self.assertIn("swarm", read(playbooks, "autopilot-full.md"))
        for name in ("SKILL.md", "worker.md"):
            with self.subTest(file=name):
                text = read(SKILLS, "giggle-mode", name)
                self.assertIn("non-author", text)
                self.assertIn("Shipping and Autopilot-full", text)

    def test_giggle_squad_names_what_pstack_has(self):
        """giggle-squad routes to pstack's playbooks, its playbook steps and its role lines by name. Fails when pstack
        renames or drops one, so the squad never points a coordinator at nothing."""
        squad = read(SKILLS, "giggle-squad", "SKILL.md")
        poteto = read(UPSTREAM, "pstack", "skills", "poteto-mode", "SKILL.md")
        playbooks = os.path.join(UPSTREAM, "pstack", "skills", "poteto-mode", "playbooks")
        self.assertIn("Shipping playbook", squad)
        self.assertTrue(os.path.isfile(os.path.join(playbooks, "shipping.md")))
        self.assertIn("trunk", read(playbooks, "autopilot-full.md").split("\n5. ", 1)[1].split("\n6. ", 1)[0])
        for quote in ("Match the model to the job", "Fresh subagents by default"):
            with self.subTest(quote=quote):
                self.assertIn('"%s"' % quote, squad)
                self.assertIn(quote, poteto)
        for role in re.findall(r"such as `([\w, -]+)` or `([\w-]+)`", squad)[0]:
            with self.subTest(role=role):
                self.assertIn("`%s`" % role, poteto)
        self.assertIn("poteto-agent", squad)
        self.assertTrue(os.path.exists(os.path.join(UPSTREAM, "pstack", "agents", "poteto-agent.md")))

    def test_opencode_adapter_maps_every_cursor_name_pstack_maps(self):
        """giggle-mode's OpenCode adapter maps Cursor names straight to OpenCode, in place of pstack's Claude Code
        adapter. Every Cursor name that adapter maps has a row in ours, so a new pstack term fails here."""
        def cursor_cells(text):
            # Ours writes `/<name>` for pstack's `/name`, which the docs check would read as a slash command.
            return {row.split("|")[1].strip().replace("`/name`", "`/<name>`") for row in text.splitlines()
                    if row.startswith("| ") and not row.startswith("| Cursor |") and not row.startswith("| ---")}
        theirs = cursor_cells(read(UPSTREAM, TREES["claude code"], "docs", "harness", "claude-code.md"))
        ours = cursor_cells(read(SKILLS, "giggle-mode", "harness", "opencode.md"))
        self.assertTrue(theirs)
        self.assertEqual(sorted(theirs - ours), [])

    def test_cleanup_holds_untracked_and_ignored_work(self):
        for path in (("giggle-squad", "SKILL.md"), ("giggle-mode", "worker.md"), ("giggle-mode", "SKILL.md")):
            with self.subTest(path=path):
                self.assertIn("cleanup.md)", read(SKILLS, *path))
        cleanup = read(SKILLS, "giggle-mode", "cleanup.md")
        command = shlex.split(re.search(r"`(git status [^`]+)`", cleanup)[1])
        with tempfile.TemporaryDirectory() as repo:
            subprocess.run(["git", "init", "-q"], cwd=repo, check=True)
            self.assertEqual(subprocess.check_output(command, cwd=repo), b"")
            with open(os.path.join(repo, ".gitignore"), "w") as f:
                f.write("private\n")
            for name in ("notes", "private"):
                with open(os.path.join(repo, name), "w") as f:
                    f.write("keep")
            status = subprocess.check_output(command, cwd=repo, text=True)
            self.assertIn("?? notes", status)
            self.assertIn("!! private", status)

    def test_every_pstack_command_is_classified(self):
        """giggle-stack/pstack-commands.json sorts every pstack skill but the principles: `own` (giggle-stack has its
        replacement), `wrap` (the user may type it, so giggle-stack offers it), `agent-only` or `drop`. Fails when a
        pin bump brings a skill the table doesn't name, so a new pstack command never reaches the user unsorted."""
        table = json.loads(read(ROOT, "giggle-stack", "pstack-commands.json"))
        rows = [name for group in table.values() for name in group]
        self.assertEqual(len(rows), len(set(rows)), "a skill is in two groups")
        for harness, tree in TREES.items():
            skills = {n for n in os.listdir(os.path.join(UPSTREAM, tree, "skills")) if not n.startswith("principle-")}
            with self.subTest(harness=harness):
                self.assertEqual(sorted(skills - set(rows)), [], "classify these in pstack-commands.json")
                self.assertEqual(sorted(set(rows) - skills), [], "pstack no longer has these")
        for theirs, ours in table["own"].items():
            with self.subTest(own=theirs):
                self.assertTrue(os.path.isfile(os.path.join(SKILLS, ours, "SKILL.md")))

    def test_help_uses_the_local_catalogue(self):
        table = json.loads(read(ROOT, "giggle-stack", "pstack-commands.json"))
        self.assertEqual(table["own"].get("poteto-help"), "giggle-help")
        help_text = read(SKILLS, "giggle-help", "SKILL.md")
        for path in ("../../pstack-commands.json", "../setup-giggle-stack/SKILL.md", "../giggle-mode/SKILL.md"):
            self.assertIn(path, help_text)
        for local_skill in ("/giggle-squad", "/walk-me-through", "/try-it-out", "principle-usefulness"):
            with self.subTest(local_skill=local_skill):
                self.assertIn(local_skill, help_text)
        for entry in ("SKILL.md", "worker.md", "pstack-command.md"):
            with self.subTest(entry=entry):
                self.assertIn("../giggle-help/SKILL.md", read(SKILLS, "giggle-mode", entry))

    def test_wrapped_commands_run_pstacks_copy(self):
        """Same-name replacements stay local. Only wrappers dispatch to pstack."""
        table = json.loads(read(ROOT, "giggle-stack", "pstack-commands.json"))
        upstream = set(os.listdir(os.path.join(UPSTREAM, "pstack", "skills")))
        shared = upstream.intersection(os.listdir(SKILLS))
        local = {name for name, target in table["own"].items() if name == target}
        self.assertEqual(shared, set(table["wrap"]) | local)
        for name in local:
            with self.subTest(replacement=name):
                self.assertNotIn("pstack-command.md", read(SKILLS, name, "SKILL.md"))
        for name in table["wrap"]:
            with self.subTest(skill=name):
                body = read(SKILLS, name, "SKILL.md")
                self.assertIn("Run pstack's `%s` skill as `../giggle-mode/pstack-command.md`" % name, body)
        rules = read(SKILLS, "giggle-mode", "pstack-command.md")
        self.assertIn("read `../<name>/SKILL.md` relative to its directory", rules)
        self.assertIn("`setup-pstack`", rules)
        # Claude Code installs a plugin to <cache>/<marketplace>/<plugin>/<version>/, so from
        # <cache>/giggle-stack/giggle-stack/<version>/skills/giggle-mode/ the pinned pstack is four folders up.
        self.assertEqual(pin()["name"], "pstack")
        self.assertIn("`../../../../pstack/%s/skills/<name>/SKILL.md`" % pin()["version"], rules,
                      "pstack-command.md must name the Claude Code path of the pinned pstack")

    def test_create_voice_skill_delegates_to_pstack_technical_writing(self):
        """create-voice-skill delegates writing quality to pstack's technical-writing and unslop skills."""
        voice = read(SKILLS, "create-voice-skill", "SKILL.md")
        self.assertIn("../giggle-mode/pstack-command.md", voice)
        self.assertIn("`technical-writing`", voice)
        self.assertIn("`unslop`", voice)
        self.assertIn("scripts/stylometry.py", voice)
        for harness, tree in TREES.items():
            for upstream_skill in ("technical-writing", "unslop"):
                with self.subTest(harness=harness, skill=upstream_skill):
                    self.assertTrue(
                        os.path.isfile(os.path.join(UPSTREAM, tree, "skills", upstream_skill, "SKILL.md"))
                    )


class Worker(unittest.TestCase):
    def test_worker_pr_body_passes_the_hook(self):
        """A worker that writes the PR body its worker.md names gets past giggle's hook."""
        worker = read(SKILLS, "giggle-mode", "worker.md")
        target = "../pr-description/SKILL.md"
        self.assertIn(target, worker)
        skill = read(os.path.normpath(os.path.join(SKILLS, "giggle-mode", target)))
        template = re.search(r"```markdown\n(.*?)```", skill, re.S).group(1)
        self.assertTrue(hook_allows(template))
        summary = template.split("## Summary", 1)[1].split("## Evidence", 1)[0]
        self.assertRegex(summary, r"(?m)^- .+\n\+ .+", "Give the writer a before/after diff to fill in")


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
