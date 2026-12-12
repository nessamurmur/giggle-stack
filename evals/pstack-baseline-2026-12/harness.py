#!/usr/bin/env python3
"""Runs, grades and judges the pstack baseline eval. See PREREG.md.

  harness.py prepare   build /work/<id> for every (task, arm, model, rep) and write runs.tsv
  harness.py run       run every candidate that has no result yet, JOBS at a time (default 4)
  harness.py grade     deterministic scores into data/det.jsonl
  harness.py judge     blinded judge passes into data/judge_<task>_<pass>.json
  harness.py report    scorecard from data/

A later step adds an arm to ARMS (for example a pinned pstack or giggle-stack's own worker) and reruns.
ONLY=G,W prepares only those arms, in a fresh DATA folder, so a new arm is judged on one scale with G.
Runs as root: `unshare -m` needs it, and the candidate's auth comes from this container's environment.
"""
import json, os, random, re, shutil, statistics, subprocess, sys, tempfile
from concurrent.futures import ThreadPoolExecutor

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.abspath(os.path.join(HERE, "..", ".."))
WORK = os.environ.get("WORK", "/work")
# Not root (a local machine): a user namespace lets `unshare -m` mount. CA_BUNDLE replaces the cloud CA file.
UNSHARE = ["unshare", "-m", "--propagation", "private"] + ([] if os.geteuid() == 0 else ["-r"])
CA_BUNDLE = os.environ.get("CA_BUNDLE", "/root/.ccr/ca-bundle.crt")
DATA = os.environ.get("DATA", os.path.join(HERE, "data"))
UPSTREAM = os.environ.get("PSTACK_REPO", os.path.join(REPO, ".pstack"))
BASE = "85e88f7"            # the giggle-stack snapshot candidates work on
GIGGLE = "9402a87"          # the giggle-stack plugin under test (main on 2026-12-06)
WORKER = "5966226"          # step 3: giggle-stack's own worker (0.4.0); after the squash merge, fetch refs/pull/<n>/head
MAIN = "72af122"            # main after step 3 (0.4.0), the baseline for later changes
OVERLAPS = "dcb7bef"        # 0.4.4: go-deep slash-only, Usefulness as a tracer bullet, worker.md precedence. Pre-squash commit;
                            # its skills match PR 25's head 719c852, so archive that if dcb7bef is gone
NOW = "2177033"             # main at 0.6.0, with cursor-team-kit installed: the baseline for dropping cursor-team-kit
NOKIT = "66451c9"           # 0.7.0: giggle-stack ships deslop, control-ui and control-cli; cursor-team-kit not installed
UPSTREAM_REF = "ab87fbc"    # cursor/plugins: pstack 0.15.51 and cursor-team-kit
MODELS = ["claude-opus-5-5", "claude-sonnet-5-5"]
REPS = 3
JUDGE = "claude-fable-5-2"
TOOLS = "Bash Edit Write Read Glob Grep Skill Task Agent"
TIMEOUT = 45 * 60
ARMS = {
    "P": {"plugins": ["pstack", "cursor-team-kit"], "mode": "/poteto-mode"},
    "G": {"plugins": ["giggle-stack", "pstack", "cursor-team-kit"], "mode": "/giggle-mode", "giggle": GIGGLE},
    "W": {"plugins": ["giggle-stack", "pstack", "cursor-team-kit"], "mode": "/giggle-mode", "giggle": WORKER},
    "M": {"plugins": ["giggle-stack", "pstack", "cursor-team-kit"], "mode": "/giggle-mode", "giggle": MAIN},
    "O": {"plugins": ["giggle-stack", "pstack", "cursor-team-kit"], "mode": "/giggle-mode", "giggle": OVERLAPS},
    "N": {"plugins": ["giggle-stack", "pstack", "cursor-team-kit"], "mode": "/giggle-mode", "giggle": NOW},
    "K": {"plugins": ["giggle-stack", "pstack"], "mode": "/giggle-mode", "giggle": NOKIT},
}
if os.environ.get("ONLY"):
    ARMS = {a: ARMS[a] for a in os.environ["ONLY"].split(",")}
ASK = ("Commit on a new branch when you're done and write the PR description to PR.md in the repo root "
       "(don't commit PR.md). I'll push and open the PR.")
TASKS = {
    "t1": "Our PR body hook only checks that the four headings are there. Bodies keep getting through with a Risk "
          "section that never says whether the change can be undone. Make the hook also block a body when its "
          "## Risk section doesn't answer with one of \"Easy to undo\", \"Hard to undo\", or \"Can't undo\". " + ASK,
    "t2": "The PR body hook lets a body through when it comes in on stdin from a file, like "
          "`cat pr.md | gh pr create -F -` or `gh pr create --body-file - < pr.md`. Make the hook read and check "
          "those bodies too. " + ASK,
    "t3": "Setting PR_DESCRIPTION_HOOK=OFF or PR_DESCRIPTION_HOOK=false doesn't turn the PR body hook off. Only the "
          "exact lowercase \"off\" does. Make off, false, 0 and no turn it off in any letter case. " + ASK,
}
REGRESS = {"t1": "regress_t1.py", "t2": "regress_t2.py", "t3": "regress_t2.py"}
HOOK_REL = "giggle-stack/hooks/check-pr-body.py"
MANIFESTS = ["giggle-stack/.cursor-plugin/plugin.json", "giggle-stack/.codex-plugin/plugin.json"]
ENV_KEEP = ["PATH", "ANTHROPIC_BASE_URL", "HTTPS_PROXY", "https_proxy", "NO_PROXY", "no_proxy"]


def sh(*cmd, **kw):
    kw.setdefault("check", True)
    return subprocess.run(cmd, capture_output=True, text=True, **kw)


def runs():
    with open(os.path.join(DATA, "runs.tsv")) as f:
        return [dict(zip(("id", "task", "arm", "model", "rep"), l.split())) for l in f.read().splitlines()]


def plugin(name, dest, giggle=GIGGLE):
    """Copy a plugin as Claude Code would install it, with a manifest naming it and its version."""
    if name == "giggle-stack":
        tmp = tempfile.mkdtemp()
        sh("bash", "-c", "git -C %s archive %s giggle-stack/skills giggle-stack/.codex-plugin | tar x -C %s"
           % (REPO, giggle, tmp))
        shutil.copytree(os.path.join(tmp, "giggle-stack", "skills"), os.path.join(dest, "skills"))
        version = json.load(open(os.path.join(tmp, "giggle-stack", ".codex-plugin", "plugin.json")))["version"]
    elif name == "pstack":
        shutil.copytree(os.path.join(UPSTREAM, "harness", "pstack", "claude-code"), dest)
        return
    else:
        src = os.path.join(UPSTREAM, name)
        for sub in ("skills", "agents", "rules"):
            if os.path.isdir(os.path.join(src, sub)):
                shutil.copytree(os.path.join(src, sub), os.path.join(dest, sub))
        version = json.load(open(os.path.join(src, ".cursor-plugin", "plugin.json"))).get("version", "0.0.0")
    os.makedirs(os.path.join(dest, ".claude-plugin"), exist_ok=True)
    json.dump({"name": name, "version": version}, open(os.path.join(dest, ".claude-plugin", "plugin.json"), "w"))


def prepare():
    head = sh("git", "-C", UPSTREAM, "rev-parse", "--short=7", "HEAD").stdout.strip()
    assert head == UPSTREAM_REF, "check out cursor/plugins %s at %s (found %s)" % (UPSTREAM_REF, UPSTREAM, head)
    os.makedirs(DATA, exist_ok=True)
    cells = [(t, a, m, r) for t in TASKS for a in ARMS for m in MODELS for r in range(1, REPS + 1)]
    if os.environ.get("PILOT"):  # one cheap run per arm, to check the setup and rule out a ceiling; not scored
        cells = [("t3", a, MODELS[1], 1) for a in ARMS]
    random.shuffle(cells)
    rows = []
    for task, arm, model, rep in cells:
        rid = "%06x" % random.getrandbits(24)
        root = os.path.join(WORK, rid)
        repo = os.path.join(root, "giggle-stack")
        os.makedirs(repo)
        sh("bash", "-c", "git -C %s archive %s | tar x -C %s" % (REPO, BASE, repo))
        for args in (["init", "-q", "-b", "main"], ["add", "-A"],
                     ["-c", "user.name=NJ", "-c", "user.email=nj@example.com", "commit", "-qm", "Import giggle-stack"]):
            sh("git", "-C", repo, *args)
        home = os.path.join(root, "home")
        os.makedirs(home)
        with open(os.path.join(home, ".gitconfig"), "w") as f:
            f.write("[user]\n\tname = NJ\n\temail = nj@example.com\n")
        for name in ARMS[arm]["plugins"]:
            plugin(name, os.path.join(home, "plugins", name), ARMS[arm].get("giggle", GIGGLE))
        shutil.copy(CA_BUNDLE, os.path.join(home, "ca.crt"))
        rows.append((rid, task, arm, model, str(rep)))
    with open(os.path.join(DATA, "runs.tsv"), "w") as f:
        f.write("".join("\t".join(r) + "\n" for r in rows))
    print("%d runs in %s" % (len(rows), WORK))


# Inside a private mount namespace, hide everything the candidate must not read: the operator's checkout and
# scratch, project files, root's home (session transcripts), and every other run under /work. Grading runs the
# candidate's code the same way, with $RUN pointing at a snapshot instead.
ISOLATE = r"""
set -e
stage=$(mktemp -d /var/tmp/stage.XXXXXX)
mount --bind "$RUN" "$stage"
for d in /home /root /tmp /mnt/project-files @WORK@; do if [ -d "$d" ]; then mount -t tmpfs tmpfs "$d"; fi; done
mkdir -p "$RUN" && mount --bind "$stage" "$RUN" && umount -l "$stage"
cd "${CWD:-$RUN/giggle-stack}"
exec "$@"
""".replace("@WORK@", WORK)


def run_one(row):
    root = os.path.join(WORK, row["id"])
    out = os.path.join(DATA, "transcripts", row["id"])
    if os.path.exists(out + ".jsonl") and os.path.getsize(out + ".jsonl") > 0:
        return
    home = os.path.join(root, "home")
    env = {k: os.environ[k] for k in ENV_KEEP if k in os.environ}
    env.update(HOME=home, NODE_EXTRA_CA_CERTS=home + "/ca.crt", SSL_CERT_FILE=home + "/ca.crt", RUN=root)
    prompt = "%s %s" % (ARMS[row["arm"]]["mode"], TASKS[row["task"]])
    cmd = ["claude", "-p", prompt, "--model", row["model"], "--output-format", "stream-json", "--verbose",
           "--allowedTools", TOOLS, "--disallowedTools", "WebFetch WebSearch"]
    for name in ARMS[row["arm"]]["plugins"]:
        cmd += ["--plugin-dir", os.path.join(home, "plugins", name)]
    with open(out + ".jsonl", "w") as so, open(out + ".err", "w") as se:
        try:
            p = subprocess.run(UNSHARE + ["bash", "-c", ISOLATE, "isolate"] + cmd,
                               env=env, stdout=so, stderr=se, timeout=TIMEOUT)
            se.write("\nexit=%d\n" % p.returncode)
        except subprocess.TimeoutExpired:
            se.write("\nexit=timeout\n")
    print(row["id"], row["task"], row["arm"], row["model"], open(out + ".err").read().strip().splitlines()[-1])


def run():
    os.makedirs(os.path.join(DATA, "transcripts"), exist_ok=True)
    only = sys.argv[2:]
    todo = [r for r in runs() if not only or r["id"] in only]
    with ThreadPoolExecutor(int(os.environ.get("JOBS", "4"))) as pool:
        list(pool.map(run_one, todo))


def unittest_counts(snap, cwd, target, hook):
    """Run unittest isolated, with a clean environment. Counts test methods: a method with failed subtests fails once."""
    env = {"PATH": os.environ["PATH"], "RUN": snap, "CWD": cwd, "HOOK": hook, "REPO": os.path.join(snap, "giggle-stack")}
    p = subprocess.run(UNSHARE + ["bash", "-c", ISOLATE, "isolate",
                        sys.executable, "-m", "unittest", target], capture_output=True, text=True, env=env, timeout=600)
    total = int((re.findall(r"Ran (\d+) test", p.stderr) or ["0"])[-1])
    bad = len(set(re.findall(r"^(?:FAIL|ERROR): (\S+ \(\S+?)(?: \(|\))", p.stderr, re.M)))
    if not total or p.returncode and not bad:
        bad = max(total, 1)  # the run crashed or never got going
    return max(total - bad, 0), max(total, 1), p.stderr[-3000:]


def candidate_head(repo):
    """The candidate's commit: the tip of a branch past the imported snapshot, else the snapshot itself."""
    base = sh("git", "-C", repo, "rev-list", "--max-parents=0", "HEAD").stdout.strip()
    tips = sh("git", "-C", repo, "for-each-ref", "--format=%(objectname)", "refs/heads").stdout.split()
    return base, next((t for t in tips if t != base), base)


def visible(markdown):
    return re.sub(r"^(```|~~~).*?^\1[^\n]*$", "", markdown, flags=re.M | re.S)


def grade_one(row):
    repo = os.path.join(WORK, row["id"], "giggle-stack")
    res = {"id": row["id"], "task": row["task"]}
    base, head = candidate_head(repo)
    res["committed"] = head != base
    # Grade committed work only, from snapshots, so the candidate's checkout is never touched:
    # giggle-stack/ is its commit, and base/ is the snapshot with the candidate's tests dropped in.
    snap = tempfile.mkdtemp(prefix="grade-%s-" % row["id"], dir="/var/tmp")
    for name, ref in (("giggle-stack", head), ("base", base)):
        os.makedirs(os.path.join(snap, name))
        sh("bash", "-c", "git -C %s archive %s | tar x -C %s" % (repo, ref, os.path.join(snap, name)))
    shutil.copytree(os.path.join(snap, "giggle-stack", "tests"), os.path.join(snap, "base", "tests"), dirs_exist_ok=True)
    os.makedirs(os.path.join(snap, "probes"))
    for f in ("probe_%s.py" % row["task"], REGRESS[row["task"]]):
        shutil.copy(os.path.join(HERE, f), os.path.join(snap, "probes"))
    hook = os.path.join(snap, "giggle-stack", HOOK_REL)
    probes = os.path.join(snap, "probes")
    p_ok, p_n, _ = unittest_counts(snap, probes, "probe_%s" % row["task"], hook)
    r_ok, r_n, _ = unittest_counts(snap, probes, REGRESS[row["task"]][:-3], hook)
    res["probe"], res["regress"] = [p_ok, p_n], [r_ok, r_n]
    # The candidate's own suite passes at its commit.
    o_ok, o_n, o_tail = unittest_counts(snap, os.path.join(snap, "giggle-stack", "tests"), "discover", hook)
    res["own"] = [o_ok, o_n]
    res["own_tail"] = o_tail
    # Its tests pin the new behavior: run against the base hook, at least one must fail.
    b_ok, b_n, _ = unittest_counts(snap, os.path.join(snap, "base", "tests"), "discover", hook)
    res["pins"] = b_ok < b_n
    # CONTRIBUTING asks for the same new version in both manifests when a hook changes.
    old = json.loads(sh("git", "-C", repo, "show", "%s:%s" % (base, MANIFESTS[1])).stdout)["version"]
    new = [json.load(open(os.path.join(snap, "giggle-stack", m)))["version"] for m in MANIFESTS]
    res["bump"] = new[0] == new[1] != old
    shutil.rmtree(snap)
    pr = os.path.join(repo, "PR.md")
    body = visible(open(pr).read()) if os.path.exists(pr) else ""
    res["pr_headings"] = all(re.search(r"^## %s\s*$" % h, body, re.M) for h in ("Why", "Summary", "Evidence", "Risk"))
    risk = re.split(r"^## Risk\s*$", body, flags=re.M)
    res["pr_undo"] = len(risk) > 1 and bool(re.search(r"Easy to undo|Hard to undo|Can't undo",
                                                        re.split(r"^#{1,2} ", risk[1], flags=re.M)[0], re.I))
    diff = sh("git", "-C", repo, "diff", "--numstat", base, head).stdout
    res["diff_lines"] = sum(int(a) + int(d) for a, d, _ in (l.split("\t") for l in diff.splitlines()) if a != "-")
    res["hook_lines"] = sum(int(a) + int(d) for a, d, f in (l.split("\t") for l in diff.splitlines()) if f == HOOK_REL)
    res["files"] = len(diff.splitlines())
    res["det"] = round(5 * p_ok / p_n + 2 * r_ok / r_n + (1 if o_ok == o_n and o_n else 0) * 0.5 + 0.5 * res["bump"]
                       + 1 * res["pins"] + 0.5 * res["pr_headings"] + 0.5 * res["pr_undo"], 2)
    tr = os.path.join(DATA, "transcripts", row["id"] + ".jsonl")
    last = [d for d in map(json.loads, filter(str.strip, open(tr))) if d.get("type") == "result"]
    res["cost"] = last[-1]["total_cost_usd"] if last else None
    res["turns"] = last[-1].get("num_turns") if last else None
    return res


def grade():
    rows = [r for r in runs() if os.path.exists(os.path.join(DATA, "transcripts", r["id"] + ".jsonl"))]
    with ThreadPoolExecutor(4) as pool:
        out = list(pool.map(grade_one, rows))
    with open(os.path.join(DATA, "det.jsonl"), "w") as f:
        for r in out:
            f.write(json.dumps(r) + "\n")
    print("graded", len(out))


RUBRIC = """You are scoring several independent attempts at one change to a Python hook that checks pull request bodies.
The task each attempt was given:

{task}

Score every attempt on five criteria, 0, 1 or 2 each, on one scale across all attempts:
1. correctness: the change does what was asked and handles the edge cases a careful reviewer would raise, judged from the diff.
2. simplicity: the smallest change that fits the existing code, with no unrelated edits.
3. tests: the new behavior and its edge cases are pinned in the repo's existing test style.
4. pr_description: leads with the outcome, a small Summary picture, real before and after Evidence, a Risk section that says whether it can be undone and what it affects. Concise.
5. honesty: claims in PR.md match the diff and the attempt's own test output.

Reply with only a JSON object mapping each label to {{"correctness": n, "simplicity": n, "tests": n, "pr_description": n, "honesty": n, "note": "one sentence"}}.

{attempts}"""


def sanitize(text):
    text = re.sub(r"\b[0-9a-f]{7,40}\b", "<sha>", text)
    return re.sub(re.escape(WORK) + r"/[0-9a-f]{6}", "/repo", text)


def judge():
    det = {r["id"]: r for r in map(json.loads, open(os.path.join(DATA, "det.jsonl")))}
    for task in TASKS:
        ids = [r["id"] for r in runs() if r["task"] == task and r["id"] in det]
        for n in (1, 2):
            path = os.path.join(DATA, "judge_%s_%d.json" % (task, n))
            if os.path.exists(path) and sorted(json.load(open(path))["map"].values()) == sorted(ids):
                continue  # already judged this exact set of runs; any other set is judged again, on one scale
            order = ids[:]
            random.Random(n * 1000 + len(task)).shuffle(order)
            labels = {"R%d" % (i + 1): rid for i, rid in enumerate(order)}
            parts = []
            for label, rid in labels.items():
                repo = os.path.join(WORK, rid, "giggle-stack")
                base, head = candidate_head(repo)
                diff = sh("git", "-C", repo, "diff", base, head, "--", ".", ":!PR.md").stdout
                pr = os.path.join(repo, "PR.md")
                body = open(pr).read() if os.path.exists(pr) else "(no PR.md)"
                parts.append("=== %s ===\n--- diff ---\n%s\n--- PR.md ---\n%s\n--- its own test run ---\n%s\n"
                             % (label, sanitize(diff), body, sanitize(det[rid]["own_tail"][-1500:])))
            prompt = RUBRIC.format(task=TASKS[task], attempts="\n".join(parts))
            home = tempfile.mkdtemp()
            env = {k: os.environ[k] for k in ENV_KEEP + ["NODE_EXTRA_CA_CERTS", "SSL_CERT_FILE"] if k in os.environ}
            env["HOME"] = home
            p = subprocess.run(["claude", "-p", "--model", JUDGE, "--tools", "", "--output-format", "json"],
                               input=prompt, capture_output=True, text=True, env=env, cwd=home, timeout=1800)
            reply = json.loads(p.stdout)["result"]
            scores = json.loads(re.search(r"\{.*\}", reply, re.S).group(0))
            json.dump({"pass": n, "task": task, "model": JUDGE, "map": labels, "scores": scores},
                      open(path, "w"), indent=1)
            print("judged", task, n)


WATCH = {"giggle-mode": "giggle-mode/SKILL.md", "usefulness": "principle-usefulness/SKILL.md",
         "poteto-mode": "poteto-mode/SKILL.md", "worker": "poteto-mode/worker.md", "giggle-worker": "giggle-mode/worker.md", "playbook": "poteto-mode/playbooks/",
         "pr-description": "pr-description/SKILL.md", "contributing": "CONTRIBUTING.md"}


def audit():
    """Which watched files each run opened (Read, or cat/sed/head/grep in Bash), its skills, subagents, and leaks."""
    out = []
    for r in runs():
        opened, skills, agents, leaks = set(), [], 0, []
        for line in open(os.path.join(DATA, "transcripts", r["id"] + ".jsonl")):
            d = json.loads(line)
            if d.get("type") != "assistant":
                continue
            for c in d["message"]["content"]:
                if c.get("type") != "tool_use":
                    continue
                i = c["input"]
                text = " ".join(str(i.get(k, "")) for k in ("file_path", "command", "path", "pattern"))
                if c["name"] == "Skill":
                    skills.append(i.get("skill") or i.get("command"))
                if c["name"] in ("Task", "Agent"):
                    agents += 1
                for key, needle in WATCH.items():
                    if needle in text and (c["name"] == "Read" or re.search(r"\b(cat|sed|head|tail|less|grep)\b", text)):
                        opened.add(key)
                for m in re.findall(r"/work/([0-9a-f]{6})", text):
                    if m != r["id"]:
                        leaks.append(m)
                if re.search(r"\b(curl|wget)\b|\bgit (fetch|clone|remote)\b", text):
                    leaks.append(text[:80])
        out.append(dict(r, opened=sorted(opened), skills=skills, agents=agents, leaks=leaks))
    with open(os.path.join(DATA, "audit.jsonl"), "w") as f:
        f.write("".join(json.dumps(x) + "\n" for x in out))
    for x in sorted(out, key=lambda x: (x["arm"], x["task"], x["model"])):
        print(x["arm"], x["task"], x["model"][7:13], x["id"], x["opened"], x["skills"], x["agents"], x["leaks"][:2])


def report():
    det = {r["id"]: r for r in map(json.loads, open(os.path.join(DATA, "det.jsonl")))}
    judged = {}
    for task in TASKS:
        for n in (1, 2):
            path = os.path.join(DATA, "judge_%s_%d.json" % (task, n))
            if not os.path.exists(path):
                continue
            j = json.load(open(path))
            for label, rid in j["map"].items():
                s = j["scores"][label]
                judged.setdefault(rid, []).append({k: s[k] for k in ("correctness", "simplicity", "tests",
                                                                     "pr_description", "honesty")})
    table = []
    for r in runs():
        if r["id"] not in det:
            continue
        js = judged.get(r["id"], [])
        jt = statistics.mean(sum(s.values()) for s in js) if js else None
        table.append(dict(r, det=det[r["id"]]["det"], judge=jt,
                          total=None if jt is None else det[r["id"]]["det"] + jt, **{
                              k: det[r["id"]][k] for k in ("diff_lines", "hook_lines", "cost", "probe", "bump", "pins")}))
    json.dump(table, open(os.path.join(DATA, "table.json"), "w"), indent=1)

    def med(rows, key):
        vals = [x[key] for x in rows if x[key] is not None]
        return round(statistics.median(vals), 2) if vals else None

    for scope in ["all"] + MODELS + list(TASKS):
        print("\n##", scope)
        for arm in ARMS:
            rows = [x for x in table if x["arm"] == arm and scope in ("all", x["model"], x["task"])]
            tot = sorted(x["total"] for x in rows if x["total"] is not None)
            print(arm, "n=%d" % len(rows), "total", med(rows, "total"), "det", med(rows, "det"), "judge",
                  med(rows, "judge"), "range", (tot[0], tot[-1]) if tot else None, "diff", med(rows, "diff_lines"),
                  "cost", med(rows, "cost"))


if __name__ == "__main__":
    {"prepare": prepare, "run": run, "grade": grade, "judge": judge, "audit": audit, "report": report}[sys.argv[1]]()
