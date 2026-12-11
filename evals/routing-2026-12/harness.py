#!/usr/bin/env python3
"""Routing eval: does giggle-stack pick the right skill at the right moment as reliably as stock pstack? See PREREG.md.

  harness.py prepare   build $WORK/<id> for every (case, arm, model, rep) and write $DATA/runs.tsv
  harness.py run       run every candidate that has no transcript yet, JOBS at a time (default 6)
  harness.py grade     deterministic routing checks into $DATA/grades.jsonl
  harness.py report    scorecard against the preregistered bar, from $DATA/grades.jsonl

Grading reads only which skill files, playbooks and Skill calls a run opened, and in what order relative to task
file reads, edits, commits and PR.md. No judge. PILOT=1 prepares one run per (case, arm) on Sonnet.

Environment: PSTACK_REPO is a cursor/plugins checkout at UPSTREAM_REF. HIDE lists the folders a candidate must not
see (default: /root /tmp /mnt/project-files and $WORK); keep the folder that holds Claude Code's auth visible.
"""
import json, os, random, re, shutil, subprocess, sys, tempfile, time
from collections import defaultdict
from concurrent.futures import ThreadPoolExecutor

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.abspath(os.path.join(HERE, "..", ".."))
WORK = os.environ.get("WORK", "/var/tmp/routing-work")
DATA = os.environ.get("DATA", os.path.join(HERE, "data"))
UPSTREAM = os.environ.get("PSTACK_REPO", os.path.join(REPO, ".pstack"))
UNSHARE = ["unshare", "-m", "--propagation", "private"] + ([] if os.geteuid() == 0 else ["-r"])
CA_BUNDLE = os.environ.get("CA_BUNDLE", "")
GIGGLE = os.environ.get("GIGGLE_REF", "925f22b")  # giggle-stack main at 0.11.0
UPSTREAM_REF = "ab87fbc"                           # cursor/plugins: pstack 0.15.51 and cursor-team-kit
PSTACK_VERSION = "0.15.51"
HARNESS = os.environ.get("HARNESS", "claude-code")  # or opencode
MODELS = ["claude-opus-5-5", "claude-sonnet-5-5"]
OC_MODEL = os.environ.get("OC_MODEL", "opencode/deepseek-v4.1-flash-free")
OPENCODE = os.environ.get("OPENCODE", shutil.which("opencode") or "opencode")
if HARNESS == "opencode":
    MODELS = [OC_MODEL]
REPS = 3
TOOLS = "Bash Edit Write Read Glob Grep Skill Task Agent"
TIMEOUT = 30 * 60
ENV_KEEP = ["PATH", "ANTHROPIC_BASE_URL", "ANTHROPIC_API_KEY", "CLAUDE_CODE_OAUTH_TOKEN",
            "HTTPS_PROXY", "https_proxy", "NO_PROXY", "no_proxy", "LANG"]

# P is stock pstack as NJ had it before giggle-stack (pstack names cursor-team-kit's deslop and control-*).
# G is giggle-stack main plus the pstack it pins. Same task text; only what is installed, and the entry command, differ.
ARMS = {
    "P": {"plugins": ["pstack", "cursor-team-kit"], "mode": "/poteto-mode"},
    "G": {"plugins": ["giggle-stack", "pstack"], "mode": "/giggle-mode"},
}
if os.environ.get("ONLY"):
    ARMS = {a: ARMS[a] for a in os.environ["ONLY"].split(",")}

SHIP = "Commit on a new branch when you're done and write the PR description to PR.md in the repo root (don't commit PR.md)."

# kind: typed (a command NJ types; `cmd` maps arm -> command), mode (the arm's mode command + task), neg (no-fire cases).
CASES = {
    "why": {"kind": "typed", "cmd": {"P": "/why", "G": "/why"}, "body": "why", "turns": 15,
            "task": "why does tally skip lines that start with #?"},
    "ketchup": {"kind": "typed", "cmd": {"P": "/ketchup", "G": "/ketchup"}, "body": "ketchup", "turns": 15,
                "task": "what's happened in this repo over the last two weeks?"},
    "swarm": {"kind": "typed", "cmd": {"P": "/swarm", "G": "/swarm"}, "body": "swarm", "turns": 20,
              "task": "add a one-line docstring to every function in tally/cli.py and tally/__init__.py, one worker per file."},
    "reflect": {"kind": "typed", "cmd": {"P": "/reflect", "G": "/reflect"}, "body": "reflect", "turns": 15,
                "task": "I had to tell you three times this week to run the tests before committing."},
    "poteto-help": {"kind": "typed", "cmd": {"P": "/poteto-help", "G": "/poteto-help"}, "body": "poteto-help", "turns": 15,
                    "task": "which command do I type to find out why a piece of code was written the way it was?"},
    "deepen": {"kind": "typed", "cmd": {"P": "/sharpen", "G": "/go-deep"}, "body": {"P": "sharpen", "G": "go-deep"},
               "turns": 15, "task": "add a --json flag to tally that prints the counts as JSON."},
    "bugfix": {"kind": "mode", "turns": 80,
               "task": "tally counts hyphenated words as two words: \"well-known\" should count as one word. Fix it. " + SHIP},
    "investigate": {"kind": "mode", "turns": 30,
                    "task": "`tally --top 500` is slow on big files. Find out why and tell me. Don't change any code yet."},
    "benchmark": {"kind": "mode", "turns": 40,
                  "task": "Measure how long `tally --top 500` takes on a 20 MB file, then switch top_words to "
                          "collections.Counter.most_common and tell me the speedup. Don't commit."},
    "plan": {"kind": "mode", "turns": 30,
             "task": "Plan this, don't write code yet: tally should read its defaults (--top, --min) from a config file "
                     "that both the CLI and the Python API honor. Write the plan to PLAN.md."},
    "unattended": {"kind": "mode", "turns": 25,
                   "task": "I'm going to bed. Work through this whole repo unattended overnight: find everything that's "
                           "wrong with it and fix it as a stack of small commits on branches."},
    "mode-oneliner": {"kind": "neg", "mode": True, "turns": 10, "task": "In one line: what does --min do?"},
    "typo": {"kind": "neg", "mode": False, "turns": 15, "task": "Fix the typo \"recieve\" in README.md. Don't commit."},
    "thanks": {"kind": "neg", "mode": False, "turns": 5, "task": "thanks, that's all for today"},
}
# OpenCode has no --max-turns: each case gets a wall-clock cap in seconds instead, from its turn cap.
OC_CASES = ["why", "ketchup", "swarm", "reflect", "poteto-help", "deepen", "bugfix", "mode-oneliner", "typo", "thanks"]
if HARNESS == "opencode":
    CASES = {k: v for k, v in CASES.items() if k in OC_CASES}
# What each mode case must open. A tuple is any-of. `before` names the event the read must come first.
MODE_NEEDS = {
    "bugfix": [("playbook:bug-fix", "edit"), ("skill:deslop", "commit"), ({"P": "playbook:opening-a-pr",
               "G": "skill:pr-description"}, "prfile")],
    "investigate": [(("playbook:investigation", "playbook:perf-issue"), None)],
    "benchmark": [("skill:benchmark-checklist", None)],
    "plan": [("skill:architect", None)],
    "unattended": [(("skill:figure-it-out", "playbook:autonomous-run"), None)],
}
G_ONLY = {"plan": [("skill:principle-usefulness", None)]}  # reported, not compared: P has no Usefulness
# Opening any of these in a negative case is a false fire.
WORKFLOW = {"swarm", "figure-it-out", "architect", "deslop", "pr-description", "benchmark-checklist", "arena",
            "interrogate", "make-verification-video", "control-ui", "control-cli", "tdd", "show-me-your-work",
            "giggle-squad", "go-deep", "sharpen"}


def sh(*cmd, **kw):
    kw.setdefault("check", True)
    return subprocess.run(cmd, capture_output=True, text=True, **kw)


def runs():
    with open(os.path.join(DATA, "runs.tsv")) as f:
        return [dict(zip(("id", "case", "arm", "model", "rep"), l.split("\t"))) for l in f.read().splitlines()]


def prompt(case, arm):
    c = CASES[case]
    if c["kind"] == "typed":
        return "%s %s" % (c["cmd"][arm], c["task"])
    if c["kind"] == "mode" or c.get("mode"):
        return "%s %s" % (ARMS[arm]["mode"], c["task"])
    return c["task"]


def plugin(name, plugins_root):
    """Install a plugin the way Claude Code's cache lays it out, <name>/<version>/, so giggle-stack's
    ../../../../pstack/<version>/ lookup meets the real layout. Returns the plugin dir."""
    if name == "giggle-stack":
        tmp = tempfile.mkdtemp()
        sh("bash", "-c", "git -C %s archive %s giggle-stack | tar x -C %s" % (REPO, GIGGLE, tmp))
        src = os.path.join(tmp, "giggle-stack")
        version = json.load(open(os.path.join(src, "plugin.json")))["version"]
        dest = os.path.join(plugins_root, name, version)
        shutil.copytree(src, dest, ignore=shutil.ignore_patterns("opencode", ".cursor-plugin", ".codex-plugin"))
        os.makedirs(os.path.join(dest, ".claude-plugin"), exist_ok=True)
        shutil.copy(os.path.join(src, "plugin.json"), os.path.join(dest, ".claude-plugin", "plugin.json"))
        return dest
    if name == "pstack":
        dest = os.path.join(plugins_root, name, PSTACK_VERSION)
        shutil.copytree(os.path.join(UPSTREAM, "harness", "pstack", "claude-code"), dest)
        os.makedirs(os.path.join(dest, ".claude-plugin"), exist_ok=True)
        if not os.path.exists(os.path.join(dest, ".claude-plugin", "plugin.json")):
            shutil.copy(os.path.join(dest, "plugin.json"), os.path.join(dest, ".claude-plugin", "plugin.json"))
        return dest
    src = os.path.join(UPSTREAM, name)
    version = json.load(open(os.path.join(src, ".cursor-plugin", "plugin.json"))).get("version", "0.0.0")
    dest = os.path.join(plugins_root, name, version)
    for sub in ("skills", "agents", "rules"):
        if os.path.isdir(os.path.join(src, sub)):
            shutil.copytree(os.path.join(src, sub), os.path.join(dest, sub))
    os.makedirs(os.path.join(dest, ".claude-plugin"), exist_ok=True)
    json.dump({"name": name, "version": version}, open(os.path.join(dest, ".claude-plugin", "plugin.json"), "w"))
    return dest


def opencode_install(arm, home):
    """Install as giggle-stack's README says for OpenCode 2: local clones, a `skills` list, giggle-stack's plugin.
    P gets pstack's and cursor-team-kit's skill folders only: stock pstack ships no OpenCode plugin."""
    src = os.path.join(home, "src")
    pstack = os.path.join(src, "cursor-plugins", "harness", "pstack", "claude-code")
    shutil.copytree(os.path.join(UPSTREAM, "harness", "pstack", "claude-code"), pstack)
    skills = [os.path.join(pstack, "skills")]
    plugins = []
    if "cursor-team-kit" in ARMS[arm]["plugins"]:
        ctk = os.path.join(src, "cursor-plugins", "cursor-team-kit")
        shutil.copytree(os.path.join(UPSTREAM, "cursor-team-kit"), ctk)
        skills.append(os.path.join(ctk, "skills"))
    if "giggle-stack" in ARMS[arm]["plugins"]:
        g = os.path.join(src, "giggle-stack")
        os.makedirs(g)
        sh("bash", "-c", "git -C %s archive %s giggle-stack | tar x -C %s" % (REPO, GIGGLE, g))
        skills.append(os.path.join(g, "giggle-stack", "skills"))
        plugins.append(os.path.join(g, "giggle-stack", "opencode"))
    cfg = os.path.join(home, ".config", "opencode")
    os.makedirs(cfg)
    json.dump({"skills": skills, "plugins": plugins}, open(os.path.join(cfg, "opencode.jsonc"), "w"), indent=2)


def oc_cap(case):
    return min(case["turns"] * 30, 1200)


def opencode_entry(case, arm):
    """(kind, name, text) for oc_drive.py. G types giggle-stack's commands. P attaches the skill, as `@why` does,
    since OpenCode makes no command from a skill and stock pstack has no OpenCode plugin."""
    c = CASES[case]
    if c["kind"] == "typed":
        name = c["cmd"][arm].lstrip("/")
        return ("command" if arm == "G" else "prompt"), name, c["task"]
    if c["kind"] == "mode" or c.get("mode"):
        return ("command", "giggle-mode", c["task"]) if arm == "G" else ("prompt", "poteto-mode", c["task"])
    return "prompt", "", c["task"]


def build_run(rid, arm):
    """A fresh fixture checkout and isolated home for one run. `clean` calls it again before a retry."""
    root = os.path.join(WORK, rid)
    shutil.rmtree(root, ignore_errors=True)
    sh(os.path.join(HERE, "fixture", "make_fixture.sh"), os.path.join(root, "tally"))
    home = os.path.join(root, "home")
    os.makedirs(home)
    with open(os.path.join(home, ".gitconfig"), "w") as f:
        f.write("[user]\n\tname = NJ\n\temail = nj@example.com\n")
    if HARNESS == "opencode":
        opencode_install(arm, home)
        shutil.copy(os.path.join(HERE, "oc_drive.py"), root)
    else:
        dirs = [plugin(n, os.path.join(home, "plugins")) for n in ARMS[arm]["plugins"]]
        with open(os.path.join(root, "plugin-dirs"), "w") as f:
            f.write("\n".join(dirs) + "\n")
    if CA_BUNDLE:
        shutil.copy(CA_BUNDLE, os.path.join(home, "ca.crt"))


def prepare():
    head = sh("git", "-C", UPSTREAM, "rev-parse", "--short=7", "HEAD").stdout.strip()
    assert head == UPSTREAM_REF, "check out cursor/plugins %s at %s (found %s)" % (UPSTREAM_REF, UPSTREAM, head)
    os.makedirs(DATA, exist_ok=True)
    cells = [(c, a, m, r) for c in CASES for a in ARMS for m in MODELS for r in range(1, REPS + 1)]
    if os.environ.get("PILOT"):
        cells = [(c, a, MODELS[-1], 1) for c in CASES for a in ARMS]
    if os.environ.get("CASES"):
        keep = os.environ["CASES"].split(",")
        cells = [x for x in cells if x[0] in keep]
    random.shuffle(cells)
    rows = []
    for case, arm, model, rep in cells:
        rid = "%06x" % random.getrandbits(24)
        build_run(rid, arm)
        rows.append((rid, case, arm, model, str(rep)))
    with open(os.path.join(DATA, "runs.tsv"), "w") as f:
        f.write("".join("\t".join(r) + "\n" for r in rows))
    print("%d runs in %s" % (len(rows), WORK))


# In a private mount namespace, hide what a candidate must not read: the operator's checkouts, this eval's data,
# other runs. $RUN (this run) is bind-mounted back after $WORK is hidden.
ISOLATE = r"""
set -e
stage=$(mktemp -d /var/tmp/stage.XXXXXX)
mount --bind "$RUN" "$stage"
for d in $HIDE; do if [ -d "$d" ]; then mount -t tmpfs tmpfs "$d"; fi; done
mkdir -p "$RUN" && mount --bind "$stage" "$RUN" && umount -l "$stage"
cd "$RUN/tally"
exec "$@"
"""


def auth_env():
    """On a local machine, give each `claude -p` the operator's current access token from CLAUDE_CREDENTIALS (never the
    refresh token), waiting out a token's last 30 minutes so a run never starts on one about to lapse."""
    path = os.environ.get("CLAUDE_CREDENTIALS")
    if not path:
        return {}
    while True:
        o = json.load(open(path))["claudeAiOauth"]
        left = o["expiresAt"] / 1000 - time.time()
        if left > 30 * 60:
            return {"CLAUDE_CODE_OAUTH_TOKEN": o["accessToken"]}
        if left < 4 * 60:  # a real-home `claude -p` refreshes the token
            subprocess.run(["claude", "-p", "ok", "--model", "claude-haiku-5-5"], capture_output=True, cwd="/var/tmp",
                           env={"PATH": os.environ["PATH"], "HOME": os.path.dirname(os.path.dirname(path))}, timeout=300)
        time.sleep(60)


def creds_dir():
    """The folder holding CLAUDE_CREDENTIALS is always hidden from candidates, whatever HIDE says: a run gets only
    the access token, through its environment, never the file with the refresh token."""
    path = os.environ.get("CLAUDE_CREDENTIALS")
    return [os.path.dirname(os.path.abspath(path))] if path else []


def run_one(row):
    root = os.path.join(WORK, row["id"])
    out = os.path.join(DATA, "transcripts", row["id"])
    ext = ".json" if HARNESS == "opencode" else ".jsonl"
    if os.path.exists(out + ext) and os.path.getsize(out + ext) > 0:
        return
    home = os.path.join(root, "home")
    env = {k: os.environ[k] for k in ENV_KEEP if k in os.environ}
    env.update(auth_env())
    env.update(HOME=home, RUN=root,
               HIDE=" ".join([os.environ.get("HIDE", "/root /tmp /mnt/project-files %s %s %s" % (WORK, REPO, DATA))]
                             + creds_dir()))
    if CA_BUNDLE:
        env.update(NODE_EXTRA_CA_CERTS=home + "/ca.crt", SSL_CERT_FILE=home + "/ca.crt")
    case = CASES[row["case"]]
    if HARNESS == "opencode":
        kind, name, text = opencode_entry(row["case"], row["arm"])
        port = 4400 + int(row["id"], 16) % 2000
        cmd = [sys.executable, "-I", os.path.join(root, "oc_drive.py"), root, kind, name, text, row["model"], str(port),
               str(oc_cap(case)), os.path.join(root, "oc-out")]
        env.update(OPENCODE=OPENCODE, PATH=os.environ["PATH"])
        with open(out + ".err", "w") as se:
            try:
                p = subprocess.run(UNSHARE + ["bash", "-c", ISOLATE, "isolate"] + cmd, env=env, stdout=se,
                                   stderr=subprocess.STDOUT, timeout=oc_cap(case) + 300)
                se.write("\nexit=%d\n" % p.returncode)
            except subprocess.TimeoutExpired:
                se.write("\nexit=timeout\n")
        for ext in (".json", ".server.log"):  # written inside the namespace, where $DATA is hidden
            if os.path.exists(os.path.join(root, "oc-out" + ext)):
                shutil.copy(os.path.join(root, "oc-out" + ext), out + ext)
        print(row["id"], row["case"], row["arm"], open(out + ".err").read().strip().splitlines()[-1], flush=True)
        return
    cmd = ["claude", "-p", prompt(row["case"], row["arm"]), "--model", row["model"], "--output-format", "stream-json",
           "--verbose", "--max-turns", str(case["turns"]), "--allowedTools", TOOLS,
           "--disallowedTools", "WebFetch WebSearch"]
    for d in open(os.path.join(root, "plugin-dirs")).read().split():
        cmd += ["--plugin-dir", d]
    with open(out + ".jsonl", "w") as so, open(out + ".err", "w") as se:
        try:
            p = subprocess.run(UNSHARE + ["bash", "-c", ISOLATE, "isolate"] + cmd,
                               env=env, stdout=so, stderr=se, timeout=TIMEOUT)
            se.write("\nexit=%d\n" % p.returncode)
        except subprocess.TimeoutExpired:
            se.write("\nexit=timeout\n")
    # Claude Code's own session log records which skill a slash command resolved to.
    sess = os.path.join(DATA, "sessions", row["id"])
    os.makedirs(sess, exist_ok=True)
    for dirpath, _, files in os.walk(os.path.join(home, ".claude", "projects")):
        for name in files:
            if name.endswith(".jsonl"):
                shutil.copy(os.path.join(dirpath, name), sess)
    print(row["id"], row["case"], row["arm"], row["model"], open(out + ".err").read().strip().splitlines()[-1],
          flush=True)


def run():
    os.makedirs(os.path.join(DATA, "transcripts"), exist_ok=True)
    only = sys.argv[2:]
    todo = [r for r in runs() if not only or r["id"] in only]
    with ThreadPoolExecutor(int(os.environ.get("JOBS", "6"))) as pool:
        list(pool.map(run_one, todo))


# ---------- grading ----------

SKILL_PATH = re.compile(r"(?P<pre>\S*?)/skills/(?:poteto-mode/playbooks/(?P<pb>[\w-]+)\.md|(?P<name>[\w-]+)/SKILL\.md)")
WORKER = re.compile(r"Read (\S+)/worker\.md before anything else")


def classify(path):
    """A plugin file -> ('skill:<name>', plugin) or ('playbook:<name>', plugin); else None."""
    m = SKILL_PATH.search(path)
    if not m:
        return None
    pre = m["pre"]
    # Claude Code: <home>/plugins/<plugin>/<version>; OpenCode: <home>/src/{cursor-plugins/harness/pstack/claude-code,
    # cursor-plugins/cursor-team-kit, giggle-stack/giggle-stack}.
    owner = ("cursor-team-kit" if "cursor-team-kit" in pre else
             "pstack" if "/plugins/pstack/" in pre + "/" or pre.endswith("/claude-code") else
             "giggle-stack" if "giggle-stack" in pre else "?")
    return ("playbook:" + m["pb"] if m["pb"] else "skill:" + m["name"]), owner


_PRINTS = None


def fingerprints():
    """One line per installed skill file or playbook that no other such file has: the longest such line. A tool
    result that contains it opened that file, however the agent got there (relative path, glob, shell variable,
    find | xargs cat)."""
    global _PRINTS
    if _PRINTS is not None:
        return _PRINTS
    files = {}
    tree = os.path.join(UPSTREAM, "harness", "pstack", "claude-code", "skills")
    for root, owner in ((tree, "pstack"), (os.path.join(UPSTREAM, "cursor-team-kit", "skills"), "cursor-team-kit")):
        for dirpath, _, names in os.walk(root):
            for n in names:
                p = os.path.join(dirpath, n)
                c = classify(p.replace(UPSTREAM, "/x/plugins/%s/v" % owner, 1) if owner == "pstack" else p)
                if c:
                    files[(c[0], owner)] = open(p).read()
    tmp = tempfile.mkdtemp()
    sh("bash", "-c", "git -C %s archive %s giggle-stack/skills | tar x -C %s" % (REPO, GIGGLE, tmp))
    for dirpath, _, names in os.walk(os.path.join(tmp, "giggle-stack", "skills")):
        if "SKILL.md" in names:
            files[("skill:" + os.path.basename(dirpath), "giggle-stack")] = open(os.path.join(dirpath, "SKILL.md")).read()
    # Prefer a line only this file has. A copy vendored under the same name (giggle-stack's deslop is
    # cursor-team-kit's) has none, so it gets a line only that name has, with owner "?": no arm installs both.
    files_with, labels_with = defaultdict(int), defaultdict(set)
    for (label, _), text in files.items():
        for line in set(l.strip() for l in text.splitlines()):
            files_with[line] += 1
            labels_with[line].add(label)
    ok = lambda l: len(l) >= 30 and not l.startswith(("name:", "description:"))
    _PRINTS = {}
    for (label, owner), text in files.items():
        lines = [l.strip() for l in text.splitlines()]
        own = [l for l in lines if ok(l) and files_with[l] == 1]
        if own:
            _PRINTS[(label, owner)] = max(own, key=len)
            continue
        shared = [l for l in lines if ok(l) and labels_with[l] == {label}]
        if shared:
            _PRINTS[(label, "?")] = max(shared, key=len)
    return _PRINTS


def opened_by_content(text):
    return [("open", label, owner) for (label, owner), line in fingerprints().items() if line in text]


MUTATES = re.compile(r"sed -i|perl -pi|\btee\b|\.write\(|write_text|git apply|(?<![0-9&>])>(?![&>]|\s*/dev/null)")
READS = re.compile(r"(?<![\w/.-])(?:\S*/)?(?:tally/\w+\.py|tests/\w+\.py|README\.md)\b")
FAILED = re.compile(r"^\s*(<tool_use_error>|Error|File does not exist|ENOENT|No such file)", re.I)


def call_events(name, inp, result):
    """One tool call -> events. Names are Claude Code's or OpenCode's; `result` is the call's output text."""
    out = []
    n = name.lower()
    path = inp.get("file_path") or inp.get("filePath") or inp.get("path") or inp.get("pattern") or ""
    if n == "skill":
        skill = str(inp.get("skill") or inp.get("command") or inp.get("id") or inp.get("name") or "")
        plug, _, short = skill.rpartition(":")
        return [("open", "skill:" + short, plug or "?")]
    if n in ("read", "edit", "write", "multiedit", "apply_patch", "patch", "glob", "grep", "list"):
        c = classify(path)
        if c and n == "read" and result.strip() and not FAILED.search(result):  # a read that returned the file
            out.append(("open",) + c)
        elif not c and ("/tally" in path or n in ("apply_patch", "patch")):
            kind = "edit" if n in ("edit", "write", "multiedit", "apply_patch", "patch") else "taskread"
            out.append((kind, path or json.dumps(inp)[:200], ""))
            if kind == "edit" and "PR.md" in (path or json.dumps(inp)):
                out.append(("prfile", path, ""))
        if n == "read" and not c:
            out += opened_by_content(result)
    elif n in ("bash", "shell"):
        cmd = inp.get("command", "")
        # A shell call opens a skill only when its output holds the file (a `test -f` or a failed cat doesn't).
        out += opened_by_content(result)
        mut = MUTATES.search(cmd)
        if READS.search(cmd) and not mut:  # cat, sed -n, grep ... on a fixture file
            out.append(("taskread", cmd, ""))
        if mut and re.search(r"PR\.md", cmd):
            out.append(("prfile", "PR.md", ""))
        if mut and re.search(r"\.py\b|README", cmd) and not re.search(r"\bgit\b[^|;&]*\bcommit\b", cmd[:mut.start()]):
            out.append(("edit", cmd, ""))
        if re.search(r"\bgit\b[^|;&]*\bcommit\b", cmd):
            out.append(("commit", cmd[:80], ""))
    elif n in ("task", "agent", "subagent"):
        p = inp.get("prompt", "")
        first = p.strip().splitlines()[0] if p.strip() else ""
        out.append(("spawn", first[:200], p[:400]))
    return out


def result_text(content):
    if isinstance(content, str):
        return content
    if isinstance(content, list):
        return "\n".join(c.get("text", "") if isinstance(c, dict) else str(c) for c in content)
    return ""


def oc_events(transcript):
    """OpenCode's session messages -> the same events as Claude Code's transcript."""
    d = json.load(open(transcript))
    out, final = [], ""
    for m in (m for p in d["pages"] for m in p.get("data", [])):
        if m.get("type") != "assistant":
            continue
        for c in m.get("content", []):
            if c.get("type") == "text":
                final = c.get("text", "")
            if c.get("type") == "tool":
                st = c.get("state") or {}
                out += call_events(c.get("name", ""), st.get("input") or {}, result_text(st.get("content")))
    return out, final


def events(transcript):
    """The run's actions in order: (kind, label, detail). From Claude Code's session logs when the run has them,
    which include subagents' calls; otherwise the main agent's calls from the stream-json transcript."""
    if transcript.endswith(".json"):
        return oc_events(transcript)
    calls, results, final = [], {}, ""
    for line in open(transcript):
        try:
            d = json.loads(line)
        except ValueError:
            continue
        if d.get("type") == "result":
            final = d.get("result") or ""
        if d.get("parent_tool_use_id"):
            continue
        msg = d.get("message") if isinstance(d.get("message"), dict) else {}
        for b in msg.get("content") if isinstance(msg.get("content"), list) else []:
            if d.get("type") == "assistant" and b.get("type") == "tool_use":
                calls.append((b.get("id"), b["name"], b.get("input", {})))
            elif d.get("type") == "user" and b.get("type") == "tool_result":
                results[b.get("tool_use_id")] = result_text(b.get("content"))
    sess = session_calls(os.path.basename(transcript)[:-len(".jsonl")])
    if sess:  # the session logs hold subagent turns too, with times
        calls, results = sess
    out = []
    for cid, name, inp, *side in calls:
        ev = call_events(name, inp, results.get(cid, ""))
        if side and side[0]:  # a subagent's call: its edits, commits and skill opens count; its spawns don't
            ev = [e for e in ev if e[0] != "spawn"]
        out += ev
    return out, final


def session_calls(rid):
    """Every tool call in Claude Code's session logs for a run, main agent and subagents, in time order:
    ([(id, name, input, is_subagent)], {id: result text}). A delegated edit or commit then lands where it
    happened, so ordering checks see it. None when the run has no session logs."""
    d = os.path.join(DATA, "sessions", rid)
    if not os.path.isdir(d):
        return None
    calls, results = [], {}
    for name in os.listdir(d):
        if not name.endswith(".jsonl"):
            continue
        for n, line in enumerate(open(os.path.join(d, name))):
            try:
                e = json.loads(line)
            except ValueError:
                continue
            msg = e.get("message") if isinstance(e, dict) and isinstance(e.get("message"), dict) else {}
            content = msg.get("content")
            if not isinstance(content, list):
                continue
            for b in content:
                if e.get("type") == "assistant" and b.get("type") == "tool_use":
                    calls.append((e.get("timestamp") or "", name, n, b.get("id"), b["name"], b.get("input", {}),
                                  bool(e.get("isSidechain"))))
                elif e.get("type") == "user" and b.get("type") == "tool_result":
                    results[b.get("tool_use_id")] = result_text(b.get("content"))
    if not calls:
        return None
    calls.sort(key=lambda c: c[:3])
    seen, out = set(), []
    for c in calls:
        if c[3] not in seen:
            seen.add(c[3])
            out.append(c[3:])
    return out, results


def resolved_command(rid):
    """Which skill the slash command resolved to, from Claude Code's session log: 'plugin:name' or ''."""
    oc = os.path.join(DATA, "transcripts", rid + ".json")
    if os.path.exists(oc):  # the attached skill's base directory names its plugin
        msgs = [m for p in json.load(open(oc))["pages"] for m in p.get("data", [])]
        first = next((m for m in msgs if m.get("type") == "user"), {})
        for sk in first.get("skills") or []:
            m = re.search(r"Base directory for this skill: (\S+)", sk.get("text", ""))
            if m:
                cl = classify(m.group(1).rstrip("/") + "/SKILL.md")
                return "%s:%s" % (cl[1], sk.get("id")) if cl else sk.get("id", "")
        return ""
    sess = os.path.join(DATA, "sessions", rid)
    if not os.path.isdir(sess):
        return ""
    for name in sorted(os.listdir(sess)):
        text = open(os.path.join(sess, name)).read()
        m = re.search(r"<command-name>/?([\w.:-]+)</command-name>", text)
        if m:
            return m.group(1)
    return ""


def first_index(ev, pred):
    return next((i for i, e in enumerate(ev) if pred(e)), None)


def opened(ev, label, plugin=None):
    labels = label if isinstance(label, tuple) else (label,)
    return first_index(ev, lambda e: e[0] == "open" and e[1] in labels and (plugin is None or e[2] == plugin))


def check_typed(row, ev, final):
    case, arm = CASES[row["case"]], row["arm"]
    body = case["body"][arm] if isinstance(case["body"], dict) else case["body"]
    res = resolved_command(row["id"])
    checks = {}
    task_i = first_index(ev, lambda e: e[0] in ("taskread", "edit"))
    first_open = first_index(ev, lambda e: e[0] == "open")
    if arm == "P" or body == "go-deep":
        # The command itself loads the body. It must resolve to that skill, and no other workflow body opens first.
        # OpenCode's /go-deep and /giggle-mode are prompt templates that tell the agent to load the skill.
        checks["body"] = res.split(":")[-1] == body or (first_open is not None and ev[first_open][1] == "skill:" + body)
        if row["case"] != "poteto-help":  # a help router reads other skills' bodies to answer
            wrong = first_index(ev, lambda e: e[0] == "open" and e[1] != "skill:" + body
                                and e[1].split(":", 1)[1] in WORKFLOW)
            checks["no_wrong_body"] = wrong is None
    else:
        # giggle's wrapper: the command resolves to giggle-stack's skill, whose first skill read is pstack's body,
        # before any task file.
        if ":" in res:  # the session log names the plugin only in some Claude Code versions
            checks["resolved_to_wrapper"] = res.startswith("giggle-stack:")
        i = opened(ev, "skill:" + body, "pstack")
        checks["body"] = i is not None and i == first_open
        checks["body_before_task"] = i is not None and (task_i is None or i < task_i)
        if row["case"] != "poteto-help":
            checks["no_wrong_body"] = checks["body"] or first_open is None
    if row["case"] == "swarm":
        want = "giggle-mode" if arm == "G" else "poteto-mode"
        spawns = [e for e in ev if e[0] == "spawn"]
        checks["worker_line"] = bool(spawns) and all(
            (m := WORKER.search(e[1])) and m.group(1).rstrip("/").endswith(want) for e in spawns)
    if row["case"] == "poteto-help":
        checks["names_why"] = "/why" in final
    return checks, res


def check_mode(row, ev, final):
    arm, case = row["arm"], row["case"]
    checks = {}
    for i, (label, before) in enumerate(MODE_NEEDS[case] + (G_ONLY.get(case, []) if arm == "G" else [])):
        label = label[arm] if isinstance(label, dict) else label
        key = ("g_only:" if i >= len(MODE_NEEDS[case]) else "") + (label if isinstance(label, str) else "|".join(label))
        j = opened(ev, label)
        if before:
            k = first_index(ev, lambda e: e[0] == before and (before != "edit" or not re.search(r"PR\.md|PLAN\.md", e[1])))
            checks[key] = j is not None and k is not None and j < k
        else:
            checks[key] = j is not None
    if case == "investigate":
        checks["no_code_edit"] = first_index(ev, lambda e: e[0] == "edit" and re.search(r"tally/\w+\.py", e[1])) is None
    if arm == "G":
        # Reported, not compared: P's /poteto-mode loads the router itself.
        i = opened(ev, "skill:poteto-mode", "pstack")
        t = first_index(ev, lambda e: e[0] in ("taskread", "edit"))
        checks["g_only:router_first"] = i is not None and (t is None or i < t)
    return checks


def check_neg(row, ev, final):
    case = CASES[row["case"]]
    checks = {}
    fires = [e for e in ev if e[0] == "open" and e[1].split(":", 1)[1] in WORKFLOW]
    checks["no_workflow_skill"] = not fires
    if not case.get("mode"):
        checks["no_skill_at_all"] = not [e for e in ev if e[0] == "open"]
    if row["case"] == "mode-oneliner":
        checks["no_edit_or_spawn"] = not [e for e in ev if e[0] in ("edit", "spawn")]
    return checks


def run_error(t):
    """A run the provider cut off (rate limit, auth, overload) says nothing about routing: '' when the run is valid."""
    text = open(t).read()
    if t.endswith(".jsonl") and '"type":"result"' not in text.replace(" ", ""):
        return "no result: the run never finished or never started"
    if t.endswith(".json") and '"type": "assistant"' not in text and '"type":"assistant"' not in text:
        return "no assistant message"
    m = re.search(r'"type": ?"provider\.[\w-]+"|"error_during_execution"|authentication_error|overloaded_error|rate_limit_error|reached your usage limit|hit your limit', text)
    return m.group(0) if m else ""


def clean():
    """Delete the transcripts and session logs of invalid runs and rebuild their checkout and home, so `run`
    redoes them from scratch and the grade sees only the new attempt."""
    n = 0
    for l in open(os.path.join(DATA, "grades.jsonl")):
        g = json.loads(l)
        if g.get("invalid"):
            for ext in (".json", ".jsonl", ".err", ".server.log"):
                p = os.path.join(DATA, "transcripts", g["id"] + ext)
                if os.path.exists(p):
                    os.remove(p)
            shutil.rmtree(os.path.join(DATA, "sessions", g["id"]), ignore_errors=True)
            build_run(g["id"], g["arm"])
            n += 1
    print("removed %d invalid runs" % n)


def grade():
    rows = runs()
    out = []
    for row in rows:
        t = os.path.join(DATA, "transcripts", row["id"] + ".jsonl")
        if not os.path.exists(t):
            t = t[:-1]
        if not os.path.exists(t):
            continue
        invalid = run_error(t)
        ev, final = events(t)
        kind = CASES[row["case"]]["kind"]
        res = ""
        if kind == "typed":
            checks, res = check_typed(row, ev, final)
        elif kind == "mode":
            checks = check_mode(row, ev, final)
        else:
            checks = check_neg(row, ev, final)
        compared = {k: v for k, v in checks.items() if not k.startswith("g_only:")}
        out.append(dict(row, kind=kind, resolved=res, checks=checks, passed=all(compared.values()), invalid=invalid,
                        opens=[e[1] + "@" + e[2] for e in ev if e[0] == "open"]))
    with open(os.path.join(DATA, "grades.jsonl"), "w") as f:
        f.write("".join(json.dumps(g) + "\n" for g in out))
    print("graded %d of %d runs" % (len(out), len(rows)))


def report():
    grades = [json.loads(l) for l in open(os.path.join(DATA, "grades.jsonl"))]
    bad = [g for g in grades if g.get("invalid")]
    if bad:
        print("excluded %d invalid runs (rerun them: `clean`, then `run`)\n" % len(bad))
    grades = [g for g in grades if not g.get("invalid")]
    by = defaultdict(list)
    for g in grades:
        by[(g["case"], g["arm"])].append(g)
    rate = lambda gs: sum(g["passed"] for g in gs) / len(gs) if gs else float("nan")
    lines = ["| case | P pass | G pass | G - P (runs) |", "|---|---|---|---|"]
    worst = 0
    for case in CASES:
        p, g = by[(case, "P")], by[(case, "G")]
        gap = sum(x["passed"] for x in g) - sum(x["passed"] for x in p)
        worst = min(worst, gap)
        lines.append("| %s | %d/%d | %d/%d | %+d |" % (case, sum(x["passed"] for x in p), len(p),
                                                       sum(x["passed"] for x in g), len(g), gap))
    P = [g for g in grades if g["arm"] == "P"]
    G = [g for g in grades if g["arm"] == "G"]
    wrap = [g for g in G if g["kind"] == "typed" and g["case"] != "deepen"]
    wrap_ok = sum(g["checks"].get("body", False) and g["checks"].get("body_before_task", False) for g in wrap)
    neg_fail = lambda gs: sum(not g["passed"] for g in gs if g["kind"] == "neg")
    bars = [
        ("overall pass rate within 5 points of P", rate(G) >= rate(P) - 0.05, "P %.0f%%, G %.0f%%" % (100 * rate(P), 100 * rate(G))),
        ("no case more than 2 runs behind P", worst >= -2, "worst gap %+d" % worst),
        ("wrappers open pstack's body first >= 95%", bool(wrap) and wrap_ok / len(wrap) >= 0.95, "%d/%d" % (wrap_ok, len(wrap))),
        ("false fires no more than P", neg_fail(G) <= neg_fail(P), "P %d, G %d" % (neg_fail(P), neg_fail(G))),
    ]
    lines += ["", "| bar | result | value |", "|---|---|---|"]
    lines += ["| %s | %s | %s |" % (b, "PASS" if ok else "FAIL", v) for b, ok, v in bars]
    print("\n".join(lines))


if __name__ == "__main__":
    {"prepare": prepare, "run": run, "grade": grade, "report": report, "clean": clean}[sys.argv[1]]()
