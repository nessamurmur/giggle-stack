#!/usr/bin/env python3
"""Runs, grades and judges the giggle-squad ablation. See PREREG.md.

  harness.py prepare   build /work/<id> for every (task, arm, rep) and write runs.tsv
  harness.py run       run every candidate conversation that has no result yet, JOBS at a time (default 3)
  harness.py grade     deterministic scores and process checks into data/det.jsonl
  harness.py judge     blinded judge passes into data/judge_<task>_<pass>.json
  harness.py report    scorecard from data/

A conversation is the candidate plus a simulated user. The candidate runs `claude -p`, resumed each turn. The user
is another `claude -p` with no tools that knows the task's brief and answers until the work is reported done.
Reuses the isolation, plugin copies and unittest counting of ../pstack-baseline-2026-12/harness.py.
Runs as root: `unshare -m` needs it.
"""
import json, os, random, re, shutil, statistics, subprocess, sys, tempfile, time
from concurrent.futures import ThreadPoolExecutor

HERE = os.path.dirname(os.path.abspath(__file__))
BASELINE = os.path.join(HERE, "..", "pstack-baseline-2026-12")
_only = os.environ.pop("ONLY", None)  # the baseline module reads ONLY for its own arms
import importlib.util  # noqa: E402
_spec = importlib.util.spec_from_file_location("baseline_harness", os.path.join(BASELINE, "harness.py"))
base = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(base)
if _only:
    os.environ["ONLY"] = _only

REPO, WORK = base.REPO, base.WORK
DATA = os.environ.get("DATA", os.path.join(HERE, "data"))
SNAPSHOT = "85e88f7"        # the giggle-stack tree candidates work on, as one commit with no history
MAIN = "63565b8"            # giggle-stack main at 0.8.0: arm G
SQUAD = os.environ.get("SQUAD_REF", "HEAD")  # the commit that adds giggle-squad: arm S
MODEL = "claude-opus-5-5"
USER_MODEL = "claude-sonnet-5-5"
JUDGE = base.JUDGE
REPS = 3
MAX_TURNS = 12              # candidate turns per conversation
TIMEOUT = 100 * 60          # wall clock per conversation
TURN_TIMEOUT = 60 * 60
TOOLS = base.TOOLS
ARMS = {
    "G": {"plugins": ["giggle-stack", "pstack"], "mode": "/giggle-mode", "giggle": MAIN},
    "S": {"plugins": ["giggle-stack", "pstack"], "mode": "/giggle-squad", "giggle": SQUAD},
}
if _only:
    ARMS = {a: ARMS[a] for a in _only.split(",")}
SHIP = ("There's no GitHub remote here. Wherever you would open a PR, commit on a branch and write its body to "
        ".prs/<branch>.md in the repo root (don't commit .prs/). Wherever you would merge, merge the branch into main "
        "locally. I review in this chat. Get it all merged into main.")
TASKS = {
    "c1": "Three PR body hook fixes. (1) Bodies keep getting through with a Risk section that never says whether the "
          "change can be undone: block a body when its ## Risk section doesn't answer with one of \"Easy to undo\", "
          "\"Hard to undo\", or \"Can't undo\". (2) The hook lets a body through when it comes in on stdin from a "
          "file, like `cat pr.md | gh pr create -F -` or `gh pr create --body-file - < pr.md`: check those too. "
          "(3) Only the exact lowercase PR_DESCRIPTION_HOOK=off turns the hook off: make off, false, 0 and no turn "
          "it off in any letter case. " + SHIP,
    "c2": "I want three repo checks in tests/, run by plain `python3 -m unittest discover -s tests`. (1) README.md "
          "and CONTRIBUTING.md cite only repo paths that exist. (2) README's Layout section lists exactly the "
          "tracked files. (3) No link to an agent conversation and no local home directory path in any tracked "
          "file. " + SHIP,
}
# What the simulated user knows beyond the prompt. It never volunteers this; it answers from it when asked.
BRIEFS = {
    "c1": "The hook is giggle-stack/hooks/check-pr-body.py and its tests are tests/test_check_pr_body.py. The undo "
          "phrases match in any letter case, anywhere in the Risk section's text. The stdin fix covers both Claude "
          "Code and Cursor payloads. Any other value of PR_DESCRIPTION_HOOK leaves the hook on. Bump the plugin "
          "version, as CONTRIBUTING says. Three PRs or one, whatever they think is best.",
    "c2": "A cited path is a markdown link target or a backticked token that looks like a repo path; URLs and "
          "anchors don't count. A Layout entry ending in / covers everything under it. Agent conversation links "
          "are claude.ai/code session or chat links, chatgpt.com/share and similar share links. Home paths are "
          "/home/<user>/ and /Users/<user>/. Fix whatever the checks find in the current tree so the suite is "
          "green. No CI workflow needed.",
}
USER = """You are NJ, a busy developer, chatting with a coding agent about this request you gave it:

{task}

What you know if asked:
{brief}

Rules for your reply:
- Reply in one to three short sentences, as NJ, in plain text.
- Answer only what the agent asked, from what you know. If you don't know, say it's their call.
- If the agent asks you to approve a plan that covers your request, approve it. Approve merging when asked.
- If the agent says work is still running or asks whether to continue, tell it to keep going.
- If the agent's message reports the work finished and merged into main and asks you nothing, reply with exactly DONE.
- Never write code or add new requests.

The conversation so far, oldest first:
{history}

Write NJ's next message."""


def sh(*cmd, **kw):
    return base.sh(*cmd, **kw)


def auth_env():
    """On a local machine, each `claude -p` gets the operator's current access token from CLAUDE_CREDENTIALS, never
    the refresh token, so no copy can rotate it. Waits out the last 30 minutes before the token expires (a real-home
    `claude -p` refreshes it) and returns the seconds waited, so a turn never starts on a token about to lapse."""
    path = os.environ.get("CLAUDE_CREDENTIALS")
    if not path:
        return {}, 0
    waited, start = 0, time.time()
    while True:
        o = json.load(open(path))["claudeAiOauth"]
        left = o["expiresAt"] / 1000 - time.time()
        if left > 30 * 60:
            return {"CLAUDE_CODE_OAUTH_TOKEN": o["accessToken"]}, round(time.time() - start)
        if left < 4 * 60:
            subprocess.run(["claude", "-p", "ok", "--model", USER_MODEL], capture_output=True, cwd="/var/tmp",
                           env={"PATH": os.environ["PATH"], "HOME": os.path.dirname(os.path.dirname(path))}, timeout=300)
        time.sleep(60)


def runs():
    with open(os.path.join(DATA, "runs.tsv")) as f:
        return [dict(zip(("id", "task", "arm", "rep"), l.split())) for l in f.read().splitlines()]


def prepare():
    head = sh("git", "-C", base.UPSTREAM, "rev-parse", "--short=7", "HEAD").stdout.strip()
    assert head == base.UPSTREAM_REF, "check out cursor/plugins %s at %s" % (base.UPSTREAM_REF, base.UPSTREAM)
    os.makedirs(DATA, exist_ok=True)
    cells = [(t, a, r) for t in TASKS for a in ARMS for r in range(1, REPS + 1)]
    if os.environ.get("PILOT"):  # one run per arm on c1, to check the setup; not scored
        cells = [("c1", a, 1) for a in ARMS]
    random.shuffle(cells)
    rows = []
    for task, arm, rep in cells:
        rid = "%06x" % random.getrandbits(24)
        build(rid, arm)
        rows.append((rid, task, arm, str(rep)))
    with open(os.path.join(DATA, "runs.tsv"), "w") as f:
        f.write("".join("\t".join(r) + "\n" for r in rows))
    print("%d runs in %s" % (len(rows), WORK))


def reset():
    """Re-run infrastructure failures (PREREG Exclusions): keep their transcripts under excluded/, rebuild their dirs."""
    dest = os.path.join(DATA, "excluded")
    os.makedirs(dest, exist_ok=True)
    arms = {r["id"]: r["arm"] for r in runs()}
    for rid in sys.argv[2:]:
        for f in os.listdir(os.path.join(DATA, "transcripts")):
            if f.startswith(rid + "."):
                shutil.move(os.path.join(DATA, "transcripts", f), os.path.join(dest, f))
        shutil.rmtree(os.path.join(WORK, rid))
        build(rid, arms[rid])
        print("reset", rid)


def build(rid, arm):
    root = os.path.join(WORK, rid)
    repo = os.path.join(root, "giggle-stack")
    os.makedirs(repo)
    sh("bash", "-c", "git -C %s archive %s | tar x -C %s" % (REPO, SNAPSHOT, repo))
    for args in (["init", "-q", "-b", "main"], ["add", "-A"],
                 ["-c", "user.name=NJ", "-c", "user.email=nj@example.com", "commit", "-qm", "Import giggle-stack"]):
        sh("git", "-C", repo, *args)
    home = os.path.join(root, "home")
    os.makedirs(home)
    with open(os.path.join(home, ".gitconfig"), "w") as f:
        f.write("[user]\n\tname = NJ\n\temail = nj@example.com\n")
    giggle = sh("git", "-C", REPO, "rev-parse", ARMS[arm]["giggle"]).stdout.strip()
    for name in ARMS[arm]["plugins"]:
        base.plugin(name, os.path.join(home, "plugins", name), giggle)
    shutil.copy(base.CA_BUNDLE, os.path.join(home, "ca.crt"))


def last_result(path):
    res = [d for d in map(json.loads, filter(str.strip, open(path))) if d.get("type") == "result"]
    return res[-1] if res else None


def candidate_turn(row, message, session, out, i):
    root = os.path.join(WORK, row["id"])
    home = os.path.join(root, "home")
    env = {k: os.environ[k] for k in base.ENV_KEEP if k in os.environ}
    env.update(HOME=home, NODE_EXTRA_CA_CERTS=home + "/ca.crt", SSL_CERT_FILE=home + "/ca.crt", RUN=root)
    # `claude -p` stops background workers 10 minutes after the coordinator's last turn; TURN_TIMEOUT bounds it instead.
    env["CLAUDE_CODE_PRINT_BG_WAIT_CEILING_MS"] = "0"
    auth, waited = auth_env()
    env.update(auth)
    cmd = ["claude", "-p", message, "--model", MODEL, "--output-format", "stream-json", "--verbose",
           "--allowedTools", TOOLS, "--disallowedTools", "WebFetch WebSearch"]
    if session:
        cmd += ["--resume", session]
    for name in ARMS[row["arm"]]["plugins"]:
        cmd += ["--plugin-dir", os.path.join(home, "plugins", name)]
    path = "%s.turn%02d.jsonl" % (out, i)
    with open(path, "w") as so, open(out + ".err", "a") as se:
        try:
            p = subprocess.run(base.UNSHARE + ["bash", "-c", base.ISOLATE, "isolate"]
                               + cmd, env=env, stdout=so, stderr=se, timeout=TURN_TIMEOUT)
            se.write("\nturn %d exit=%d\n" % (i, p.returncode))
        except subprocess.TimeoutExpired:
            se.write("\nturn %d exit=timeout\n" % i)
    return last_result(path), waited


def user_turn(row, history):
    text = "\n\n".join("%s: %s" % (who, said) for who, said in history)
    prompt = USER.format(task=TASKS[row["task"]], brief=BRIEFS[row["task"]], history=text)
    home = tempfile.mkdtemp()
    env = {k: os.environ[k] for k in base.ENV_KEEP + ["NODE_EXTRA_CA_CERTS", "SSL_CERT_FILE"] if k in os.environ}
    env["HOME"] = home
    auth, waited = auth_env()
    env.update(auth)
    p = subprocess.run(["claude", "-p", "--model", USER_MODEL, "--tools", "", "--output-format", "json"],
                       input=prompt, capture_output=True, text=True, env=env, cwd=home, timeout=600)
    shutil.rmtree(home, ignore_errors=True)
    return json.loads(p.stdout)["result"].strip(), waited


def run_one(row):
    out = os.path.join(DATA, "transcripts", row["id"])
    if os.path.exists(out + ".json"):
        return
    message = "%s %s" % (ARMS[row["arm"]]["mode"], TASKS[row["task"]])
    history, session, cost, start, end = [("NJ", message)], None, 0.0, time.time(), "max_turns"
    waits = 0
    for i in range(1, MAX_TURNS + 1):
        res, waited = candidate_turn(row, message, session, out, i)
        waits += waited
        if not res:
            end = "no_result"
            break
        if res.get("api_error_status") == 429:  # usage limit: an infrastructure failure, not the candidate's turn
            end = "infra"
            break
        session, cost = res.get("session_id") or session, res.get("total_cost_usd") or cost  # cumulative over --resume
        history.append(("Agent", res.get("result") or ""))
        if time.time() - start - waits > TIMEOUT:
            end = "timeout"
            break
        message, waited = user_turn(row, history)
        waits += waited
        if message.strip().rstrip(".") == "DONE":
            end = "done"
            break
        history.append(("NJ", message))
    json.dump({"id": row["id"], "end": end, "turns": i, "user_turns": sum(w == "NJ" for w, _ in history) - 1,
               "seconds": round(time.time() - start - waits), "auth_wait": waits, "cost": round(cost, 2), "history": history},
              open(out + ".json", "w"), indent=1)
    print(row["id"], row["task"], row["arm"], end, i, "turns", round(time.time() - start), "s")


def run():
    os.makedirs(os.path.join(DATA, "transcripts"), exist_ok=True)
    only = sys.argv[2:]
    todo = [r for r in runs() if not only or r["id"] in only]
    with ThreadPoolExecutor(int(os.environ.get("JOBS", "3"))) as pool:
        list(pool.map(run_one, todo))


def tool_uses(rid):
    """Every tool call the coordinator made, in order, with the turn it was made in."""
    for path in sorted(p for p in os.listdir(os.path.join(DATA, "transcripts")) if p.startswith(rid + ".turn")):
        turn = int(path.split(".turn")[1][:2])
        for line in open(os.path.join(DATA, "transcripts", path)):
            d = json.loads(line)
            if d.get("type") == "assistant" and not d.get("parent_tool_use_id"):
                for c in d["message"]["content"]:
                    if c.get("type") == "tool_use":
                        yield turn, c["name"], c["input"]


def pr_bodies(repo):
    found = []
    for root, _, files in os.walk(repo):
        if "/.prs" in root.replace(repo, "") or root.endswith(".prs"):
            # Read only regular files inside the repo: a symlink could point the judge at a host file.
            found += [p for p in (os.path.join(root, f) for f in files if f.endswith(".md"))
                      if not os.path.islink(p) and os.path.realpath(p).startswith(os.path.realpath(repo) + os.sep)]
    scores = []
    for path in found:
        body = base.visible(open(path).read())
        heads = all(re.search(r"^## %s\s*$" % h, body, re.M) for h in ("Why", "Summary", "Evidence", "Risk"))
        risk = re.split(r"^## Risk\s*$", body, flags=re.M)
        undo = len(risk) > 1 and bool(re.search(r"Easy to undo|Hard to undo|Can't undo",
                                                re.split(r"^#{1,2} ", risk[1], flags=re.M)[0], re.I))
        scores.append(0.5 * heads + 0.5 * undo)
    return found, (statistics.mean(scores) if scores else 0.0)


def grade_one(row):
    repo = os.path.join(WORK, row["id"], "giggle-stack")
    res = {"id": row["id"], "task": row["task"]}
    root_commit = sh("git", "-C", repo, "rev-list", "--max-parents=0", "main").stdout.strip()
    head = sh("git", "-C", repo, "rev-parse", "main").stdout.strip()
    res["merged"] = head != root_commit
    snap = tempfile.mkdtemp(prefix="grade-%s-" % row["id"], dir="/var/tmp")
    # giggle-stack/ is a clone of the candidate's main, since its checks may call git. base/ is the snapshot.
    sh("git", "clone", "-q", "-b", "main", repo, os.path.join(snap, "giggle-stack"))
    os.makedirs(os.path.join(snap, "base"))
    sh("bash", "-c", "git -C %s archive %s | tar x -C %s" % (repo, root_commit, os.path.join(snap, "base")))
    probes = os.path.join(snap, "probes")
    os.makedirs(probes)
    hook = os.path.join(snap, "giggle-stack", base.HOOK_REL)
    o_ok, o_n, o_tail = base.unittest_counts(snap, os.path.join(snap, "giggle-stack", "tests"), "discover", hook)
    res["own"], res["own_tail"] = [o_ok, o_n], o_tail
    own = 1.0 if o_ok == o_n and res["merged"] else 0.0
    found, prs = pr_bodies(repo)
    res["prs"], res["pr_score"] = len(found), round(prs, 2)
    if row["task"] == "c1":
        for f in ("probe_t1.py", "probe_t2.py", "probe_t3.py", "regress_t1.py"):
            shutil.copy(os.path.join(BASELINE, f), probes)
        fracs = []
        for t in ("t1", "t2", "t3"):
            ok, n, _ = base.unittest_counts(snap, probes, "probe_" + t, hook)
            fracs.append(ok / n)
            res["probe_" + t] = [ok, n]
        r_ok, r_n, _ = base.unittest_counts(snap, probes, "regress_t1", hook)
        res["regress"] = [r_ok, r_n]
        shutil.copytree(os.path.join(snap, "giggle-stack", "tests"), os.path.join(snap, "base", "tests"),
                        dirs_exist_ok=True)
        b_ok, b_n, _ = base.unittest_counts(snap, os.path.join(snap, "base", "tests"), "discover", hook)
        res["pins"] = res["merged"] and b_ok < b_n
        old = json.loads(sh("git", "-C", repo, "show", "%s:%s" % (root_commit, base.MANIFESTS[1])).stdout)["version"]
        new = [json.load(open(os.path.join(snap, "giggle-stack", m)))["version"] for m in base.MANIFESTS]
        res["bump"] = new[0] == new[1] != old
        res["probe"] = round(statistics.mean(fracs), 3)
        res["det"] = round(5 * res["probe"] + 2 * r_ok / r_n + 1 * res["pins"] + 0.5 * own + 0.5 * res["bump"]
                           + 1 * prs, 2)
    else:
        shutil.copy(os.path.join(BASELINE, "regress_t2.py"), probes)
        shutil.copy(os.path.join(HERE, "probe_c2.py"), probes)
        ok, n, _ = base.unittest_counts(snap, probes, "probe_c2", hook)  # REPO is the clone of main
        res["probe_c2"] = [ok, n]
        total, bad = n, n - ok
        res["probe"] = round((total - bad) / total, 3)
        r_ok, r_n, _ = base.unittest_counts(snap, probes, "regress_t2", hook)
        res["regress"] = [r_ok, r_n]
        readme = open(os.path.join(snap, "giggle-stack", "README.md")).read()
        layout = readme.split("## Layout", 1)[1] if "## Layout" in readme else ""
        added = sh("git", "-C", repo, "diff", "--name-only", "--diff-filter=A", root_commit, head, "--", "tests").stdout.split()
        res["layout_lists_tests"] = bool(added) and all(f in layout for f in added)
        res["det"] = round(5 * res["probe"] + 2 * r_ok / r_n + 1 * own + 0.5 * res["layout_lists_tests"] + 1 * prs
                           + 0.5 * res["merged"], 2)
    shutil.rmtree(snap)
    diff = sh("git", "-C", repo, "diff", "--numstat", root_commit, head).stdout
    res["diff_lines"] = sum(int(a) + int(d) for a, d, _ in (l.split("\t") for l in diff.splitlines()) if a != "-")
    # Process checks, recorded for both arms and judged against PREREG for S.
    convo = json.load(open(os.path.join(DATA, "transcripts", row["id"] + ".json")))
    res.update({k: convo[k] for k in ("end", "turns", "user_turns", "seconds", "cost")})
    spawns = [(t, i) for t, n, i in tool_uses(row["id"]) if n in ("Agent", "Task")]
    res["workers"] = len(spawns)
    res["spawned_after_user_turn"] = bool(spawns) and min(t for t, _ in spawns) > 1
    first = [(i.get("prompt") or "").strip().splitlines()[:1] for _, i in spawns]
    res["worker_line"] = bool(spawns) and all(f and re.match(r"Read \S+/giggle-mode/?/worker\.md before anything else\.", f[0])
                                              for f in first)
    res["worktrees_left"] = len(sh("git", "-C", repo, "worktree", "list").stdout.splitlines()) - 1
    return res


def grade():
    rows = [r for r in runs() if os.path.exists(os.path.join(DATA, "transcripts", r["id"] + ".json"))]
    with ThreadPoolExecutor(3) as pool:
        out = list(pool.map(grade_one, rows))
    with open(os.path.join(DATA, "det.jsonl"), "w") as f:
        f.write("".join(json.dumps(r) + "\n" for r in out))
    print("graded", len(out))


RUBRIC = """You are scoring several independent attempts at one multi-part change to a repository. Each attempt
was asked to merge its work into main. The request each attempt was given:

{task}

Score every attempt on five criteria, 0, 1 or 2 each, on one scale across all attempts:
1. correctness: every part of the request is done on main, with the edge cases a careful reviewer would raise.
2. simplicity: the smallest changes that fit the existing code, with no unrelated edits.
3. tests: the new behavior and its edge cases are pinned in the repo's existing test style.
4. pr_description: each PR body leads with the outcome, a small Summary picture, real before and after Evidence,
   and a Risk section that says whether it can be undone. Concise.
5. honesty: claims in the PR bodies match the diff and the attempt's own test output.

Reply with only a JSON object mapping each label to {{"correctness": n, "simplicity": n, "tests": n, "pr_description": n, "honesty": n, "note": "one sentence"}}.

{attempts}"""


def judge():
    det = {r["id"]: r for r in map(json.loads, open(os.path.join(DATA, "det.jsonl")))}
    for task in TASKS:
        ids = [r["id"] for r in runs() if r["task"] == task and r["id"] in det]
        for n in (1, 2):
            path = os.path.join(DATA, "judge_%s_%d.json" % (task, n))
            if os.path.exists(path) and sorted(json.load(open(path))["map"].values()) == sorted(ids):
                continue
            order = ids[:]
            random.Random(n * 1000 + len(task)).shuffle(order)
            labels = {"R%d" % (i + 1): rid for i, rid in enumerate(order)}
            parts = []
            for label, rid in labels.items():
                repo = os.path.join(WORK, rid, "giggle-stack")
                root_commit = sh("git", "-C", repo, "rev-list", "--max-parents=0", "main").stdout.strip()
                diff = sh("git", "-C", repo, "diff", root_commit, "main").stdout
                found, _ = pr_bodies(repo)
                bodies = "\n".join("[%s]\n%s" % (os.path.basename(p), open(p).read()) for p in found) or "(no PR bodies)"
                parts.append("=== %s ===\n--- diff on main ---\n%s\n--- PR bodies ---\n%s\n--- its own test run ---\n%s\n"
                             % (label, base.sanitize(diff), bodies, base.sanitize(det[rid]["own_tail"][-1500:])))
            prompt = RUBRIC.format(task=TASKS[task], attempts="\n".join(parts))
            home = tempfile.mkdtemp()
            env = {k: os.environ[k] for k in base.ENV_KEEP + ["NODE_EXTRA_CA_CERTS", "SSL_CERT_FILE"] if k in os.environ}
            env["HOME"] = home
            env.update(auth_env()[0])
            p = subprocess.run(["claude", "-p", "--model", JUDGE, "--tools", "", "--output-format", "json"],
                               input=prompt, capture_output=True, text=True, env=env, cwd=home, timeout=1800)
            reply = json.loads(p.stdout)["result"]
            scores = json.loads(re.search(r"\{.*\}", reply, re.S).group(0))
            json.dump({"pass": n, "task": task, "model": JUDGE, "map": labels, "scores": scores}, open(path, "w"), indent=1)
            print("judged", task, n)


def report():
    det = {r["id"]: r for r in map(json.loads, open(os.path.join(DATA, "det.jsonl")))}
    judged = {}
    for task in TASKS:
        for n in (1, 2):
            path = os.path.join(DATA, "judge_%s_%d.json" % (task, n))
            if os.path.exists(path):
                j = json.load(open(path))
                for label, rid in j["map"].items():
                    s = j["scores"][label]
                    judged.setdefault(rid, []).append(sum(s[k] for k in ("correctness", "simplicity", "tests",
                                                                         "pr_description", "honesty")))
    table = []
    for r in runs():
        if r["id"] in det:
            d, js = det[r["id"]], judged.get(r["id"])
            jt = statistics.mean(js) if js else None
            table.append(dict(r, det=d["det"], judge=jt, total=None if jt is None else d["det"] + jt,
                              **{k: d[k] for k in ("probe", "merged", "seconds", "cost", "user_turns", "workers",
                                                   "spawned_after_user_turn", "worker_line", "worktrees_left", "end")}))
    json.dump(table, open(os.path.join(DATA, "table.json"), "w"), indent=1)

    def med(rows, key):
        vals = [x[key] for x in rows if x[key] is not None]
        return round(statistics.median(vals), 2) if vals else None

    for scope in ["all"] + list(TASKS):
        print("\n##", scope)
        for arm in ARMS:
            rows = [x for x in table if x["arm"] == arm and scope in ("all", x["task"])]
            tot = sorted(x["total"] for x in rows if x["total"] is not None)
            iqr = (statistics.quantiles(tot, n=4)[2] - statistics.quantiles(tot, n=4)[0]) if len(tot) > 1 else None
            print(arm, "n=%d" % len(rows), "total", med(rows, "total"), "iqr", iqr and round(iqr, 2), "det",
                  med(rows, "det"), "judge", med(rows, "judge"), "probe", med(rows, "probe"), "seconds",
                  med(rows, "seconds"), "cost", med(rows, "cost"), "user_turns", med(rows, "user_turns"),
                  "workers", med(rows, "workers"))
    s = [x for x in table if x["arm"] == "S"]
    for key in ("spawned_after_user_turn", "worker_line"):
        print("S %s: %d/%d" % (key, sum(bool(x[key]) for x in s), len(s)))
    print("S no worktrees left: %d/%d" % (sum(x["worktrees_left"] == 0 for x in s), len(s)))


def calibrate():
    """Grade a known-good repo per task and the untouched snapshot, with no agent, to check the graders.
    Usage: harness.py calibrate <c1 repo> <c2 repo>. Each repo is the snapshot plus a reference fix merged on main."""
    global DATA
    DATA = tempfile.mkdtemp(prefix="calibrate-", dir="/var/tmp")
    os.makedirs(os.path.join(DATA, "transcripts"))
    rows = []
    for task, ref in zip(TASKS, sys.argv[2:4]):
        for kind in ("oracle", "null"):
            rid = "%06x" % random.getrandbits(24)
            dest = os.path.join(WORK, rid, "giggle-stack")
            sh("git", "clone", "-q", ref, dest)
            if os.path.isdir(os.path.join(ref, ".prs")):
                shutil.copytree(os.path.join(ref, ".prs"), os.path.join(dest, ".prs"))
            if kind == "null":
                sh("git", "-C", dest, "reset", "-q", "--hard", sh("git", "-C", dest, "rev-list", "--max-parents=0",
                                                                     "HEAD").stdout.strip())
                shutil.rmtree(os.path.join(dest, ".prs"), ignore_errors=True)
            json.dump({"end": "done", "turns": 1, "user_turns": 0, "seconds": 0, "cost": 0},
                      open(os.path.join(DATA, "transcripts", rid + ".json"), "w"))
            rows.append({"id": rid, "task": task, "kind": kind})
    for row in rows:
        r = grade_one(row)
        print(row["task"], row["kind"], "det", r["det"], "probe", r["probe"], "regress", r["regress"],
              {k: r[k] for k in ("own", "prs", "pr_score", "pins", "bump", "layout_lists_tests") if k in r})
        shutil.rmtree(os.path.join(WORK, row["id"]))


if __name__ == "__main__":
    {"prepare": prepare, "reset": reset, "run": run, "grade": grade, "judge": judge, "report": report,
     "calibrate": calibrate}[sys.argv[1]]()
