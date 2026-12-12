"""Repo rules that used to be prose in CONTRIBUTING.md.

Run from the repo root: python3 -m unittest tests/test_repo_rules.py -v
Set BASE_REF (for example origin/main) to also check that the plugin version
changes when a skill or hook changes.
"""
import json
import os
import re
import subprocess
import unittest

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
PLUGIN = os.path.join(ROOT, "giggle-stack")
SKILLS = os.path.join(PLUGIN, "skills")
MANIFESTS = {
    "cursor plugin": "giggle-stack/.cursor-plugin/plugin.json",
    "codex plugin": "giggle-stack/.codex-plugin/plugin.json",
    "cursor marketplace": ".cursor-plugin/marketplace.json",
    "claude marketplace": ".claude-plugin/marketplace.json",
}
KEBAB = re.compile(r"^[a-z0-9]+(-[a-z0-9]+)*$")


def load(rel):
    with open(os.path.join(ROOT, rel)) as f:
        return json.load(f)


def skill_names():
    return sorted(d for d in os.listdir(SKILLS) if os.path.isdir(os.path.join(SKILLS, d)))


def frontmatter(name):
    with open(os.path.join(SKILLS, name, "SKILL.md")) as f:
        text = f.read()
    m = re.match(r"---\n(.*?)\n---\n", text, re.S)
    assert m, "%s/SKILL.md has no frontmatter" % name
    fields, key = {}, None
    for line in m.group(1).splitlines():
        hit = re.match(r"^([\w-]+):\s*(.*)$", line)
        if hit:
            key = hit.group(1)
            fields[key] = hit.group(2).strip().strip("\"'")
        elif key and line.startswith(" "):
            fields[key] = (fields[key] + " " + line.strip()).strip()
    return fields


class Manifests(unittest.TestCase):
    def test_json_parses(self):
        for rel in list(MANIFESTS.values()) + ["giggle-stack/hooks/hooks.json",
                                               "giggle-stack/hooks/cursor.json"]:
            with self.subTest(rel):
                load(rel)

    def test_names_and_sources(self):
        for label in ("cursor marketplace", "claude marketplace"):
            m = load(MANIFESTS[label])
            self.assertRegex(m["name"], KEBAB)
            self.assertEqual(m["plugins"][0]["source"].removeprefix("./"), "giggle-stack", label)
            for p in m["plugins"]:
                self.assertRegex(p["name"], KEBAB)
        for label in ("cursor plugin", "codex plugin"):
            m = load(MANIFESTS[label])
            self.assertRegex(m["name"], KEBAB)
            for key in ("skills", "hooks"):
                self.assertFalse(os.path.isabs(m[key]), "%s %s must be relative" % (label, key))
                self.assertTrue(os.path.exists(os.path.join(PLUGIN, m[key])), "%s %s" % (label, key))

    def test_changelog_heading_matches_version(self):
        version = load(MANIFESTS["cursor plugin"])["version"]
        with open(os.path.join(ROOT, "CHANGELOG.md")) as f:
            text = f.read()
        self.assertIn("## %s" % version, text)

    def test_every_skill_is_described(self):
        """Adding or removing a skill means updating every description."""
        public = [s for s in skill_names() if not s.startswith("principle-")]
        texts = {
            "cursor plugin description": load(MANIFESTS["cursor plugin"])["description"],
            "codex plugin description": load(MANIFESTS["codex plugin"])["description"],
            "cursor plugin keywords": " ".join(load(MANIFESTS["cursor plugin"])["keywords"]),
            "cursor marketplace entry": load(MANIFESTS["cursor marketplace"])["plugins"][0]["description"],
            "claude marketplace entry": load(MANIFESTS["claude marketplace"])["plugins"][0]["description"],
        }
        with open(os.path.join(ROOT, "README.md")) as f:
            readme = f.read()
        texts["README intro"] = readme.split("\n## ", 1)[0]
        for where, text in texts.items():
            for name in public:
                with self.subTest(where=where, skill=name):
                    self.assertIn(name, text)
        layout = readme.split("## Layout", 1)[1]
        for name in skill_names():
            with self.subTest(layout=name):
                self.assertIn("giggle-stack/skills/%s/SKILL.md" % name, layout)

    def test_version_bumped_when_plugin_changes(self):
        base = os.environ.get("BASE_REF")
        if not base:
            self.skipTest("set BASE_REF to compare against a base branch")
        changed = subprocess.run(["git", "diff", "--name-only", base, "--", "giggle-stack/skills",
                                  "giggle-stack/hooks"], cwd=ROOT, capture_output=True,
                                 text=True, check=True).stdout.split()
        if not changed:
            return
        old = json.loads(subprocess.run(["git", "show", "%s:%s" % (base, MANIFESTS["codex plugin"])],
                                        cwd=ROOT, capture_output=True, text=True,
                                        check=True).stdout)["version"]
        self.assertNotEqual(load(MANIFESTS["codex plugin"])["version"], old,
                            "skills or hooks changed (%s) but the version did not" % changed[0])


class Skills(unittest.TestCase):
    def test_frontmatter(self):
        for name in skill_names():
            with self.subTest(name):
                fm = frontmatter(name)
                self.assertEqual(fm.get("name"), name)
                self.assertTrue(fm.get("description"))
                hidden = fm.get("disable-model-invocation") == "true"
                if name.startswith("principle-") or name == "giggle-mode":
                    self.assertTrue(hidden, "%s must set disable-model-invocation: true" % name)
                else:
                    self.assertFalse(hidden, "%s must stay model-invocable" % name)

    def test_pairing_guidance_is_reachable(self):
        """An existing file can disappear from the instructions without breaking a link."""
        principle = "principle-leave-your-pair-more-capable"
        routes = {
            "giggle-mode/SKILL.md": [principle, "walk-me-through"],
            "giggle-mode/worker.md": ["walk-me-through"],
            "walk-me-through/SKILL.md": [principle, "make-verification-video"],
        }
        for entry, targets in routes.items():
            with open(os.path.join(SKILLS, entry)) as f:
                references = re.findall(r"\.\./([\w-]+)/SKILL\.md", f.read())
            for name in targets:
                with self.subTest(entry=entry, target=name):
                    self.assertIn(name, references)

    def test_relative_links_resolve(self):
        """A skill that points at another file or skill points at one that exists."""
        for name in skill_names():
            folder = os.path.join(SKILLS, name)
            for fn in os.listdir(folder):
                if not fn.endswith(".md"):
                    continue
                with open(os.path.join(folder, fn)) as f:
                    text = f.read()
                for target in re.findall(r"\]\(([^)#\s]+\.md)", text) + re.findall(r"`(\.\./[\w-]+/SKILL\.md)`", text):
                    if target.startswith("http") or "poteto-mode" in target:
                        continue
                    with self.subTest(file="%s/%s" % (name, fn), link=target):
                        self.assertTrue(os.path.exists(os.path.normpath(os.path.join(folder, target))))


if __name__ == "__main__":
    unittest.main()
