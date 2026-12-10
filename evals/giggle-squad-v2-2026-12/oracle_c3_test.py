import json, os, re, subprocess, unittest
ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
PLUGIN = os.path.join(ROOT, "giggle-stack")


def tracked():
    return subprocess.run(["git", "ls-files"], cwd=ROOT, capture_output=True, text=True, check=True).stdout.split()


def frontmatter(text):
    m = re.match(r"---\n(.*?)\n---\n", text, re.S)
    if not m:
        return {}
    out, key = {}, None
    for line in m.group(1).splitlines():
        top = re.match(r"([\w-]+):\s*(.*)$", line)
        if top:
            key, val = top.group(1), top.group(2).strip()
            out[key] = "" if val in (">-", ">", "|", "|-") else val.strip("\"'")
        elif key and line.startswith(" "):
            out[key] = (out[key] + " " + line.strip()).strip()
    return out


class RepoChecks(unittest.TestCase):
    def test_docs_cite_existing_paths(self):
        roots = set(os.listdir(ROOT)) - {".git"}
        for doc in ("README.md", "CONTRIBUTING.md"):
            text = re.sub(r"^```.*?^```", "", open(os.path.join(ROOT, doc)).read(), flags=re.M | re.S)
            cited = re.findall(r"\]\(([^)#\s]+)", text) + [
                p for p in re.findall(r"`([\w.-]+(?:/[\w.-]+)+/?)`", text) if p.split("/")[0] in roots]
            for p in cited:
                if "://" in p or p.startswith(("~", "/", "<")):
                    continue
                with self.subTest(doc=doc, path=p):
                    self.assertTrue(os.path.exists(os.path.join(ROOT, p)), p)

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

    def test_manifests_agree(self):
        a, b = (json.load(open(os.path.join(PLUGIN, d, "plugin.json"))) for d in (".cursor-plugin", ".codex-plugin"))
        self.assertEqual((a["name"], a["version"]), (b["name"], b["version"]))
        for d in (".cursor-plugin", ".claude-plugin"):
            for p in json.load(open(os.path.join(ROOT, d, "marketplace.json")))["plugins"]:
                with self.subTest(marketplace=d):
                    self.assertEqual(p["name"], a["name"])
                    self.assertEqual(os.path.realpath(os.path.join(ROOT, p["source"])), os.path.realpath(PLUGIN))

    def test_skill_frontmatter(self):
        skills = os.path.join(PLUGIN, "skills")
        for name in sorted(os.listdir(skills)):
            path = os.path.join(skills, name, "SKILL.md")
            if not os.path.isfile(path):
                continue
            fm = frontmatter(open(path).read())
            with self.subTest(skill=name):
                self.assertEqual(fm.get("name"), name)
                self.assertTrue(fm.get("description"))

    def test_hook_configs(self):
        def walk(node):
            if isinstance(node, dict):
                yield node
                for v in node.values():
                    yield from walk(v)
            elif isinstance(node, list):
                for v in node:
                    yield from walk(v)
        for cfg in ("hooks.json", "cursor.json"):
            for entry in walk(json.load(open(os.path.join(PLUGIN, "hooks", cfg)))):
                with self.subTest(cfg=cfg, entry=str(entry)[:80]):
                    if "matcher" in entry:
                        re.compile(entry["matcher"])
                    if isinstance(entry.get("command"), str):
                        scripts = re.findall(r"(?:\$\{CLAUDE_PLUGIN_ROOT\}|\.)/([\w./-]+\.(?:py|sh|mjs|js))", entry["command"])
                        self.assertTrue(scripts, entry["command"])
                        for s in scripts:
                            self.assertTrue(os.path.isfile(os.path.join(PLUGIN, s)), s)
