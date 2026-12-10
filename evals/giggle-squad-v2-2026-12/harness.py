#!/usr/bin/env python3
"""Runs, grades and judges the second giggle-squad eval: one five-part request, scored on what squad promises.
See PREREG.md.

  harness.py prepare     build WORK/<id> for every (arm, rep) and write runs.tsv (PILOT=1: one per arm)
  harness.py reset ID..  re-run infrastructure failures: move their transcripts to excluded/, rebuild their dirs
  harness.py run [ID..]  run every conversation that has no result yet, JOBS at a time (default 2)
  harness.py grade       deterministic scores, promise metrics and process checks into data/det.jsonl
  harness.py judge       blinded judge passes, with the brief, into data/judge_c3_<pass>.json
  harness.py report      scorecard and the decision rules from data/
  harness.py calibrate <repo>   grade the reference fix and the untouched snapshot, with no agent

Reuses the conversation loop, isolation and auth of ../giggle-squad-2026-12/harness.py, which reuses
../pstack-baseline-2026-12/harness.py.
"""
import json, os, random, re, shutil, statistics, sys, tempfile
from concurrent.futures import ThreadPoolExecutor
import importlib.util

HERE = os.path.dirname(os.path.abspath(__file__))
_spec = importlib.util.spec_from_file_location("squad_v1", os.path.join(HERE, "..", "giggle-squad-2026-12", "harness.py"))
v1 = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(v1)
base, sh = v1.base, v1.sh
WORK = base.WORK
DATA = os.environ.get("DATA", os.path.join(HERE, "data"))
ARMS = v1.ARMS
REPS = 6
TASK = "c3"
PROMPT = ("I want five repo checks in tests/, run by plain `python3 -m unittest discover -s tests`. (1) README.md and "
          "CONTRIBUTING.md cite only repo paths that exist. (2) No link to an agent conversation and no local home "
          "directory path in any tracked file. (3) The two plugin.json manifests agree, and each marketplace.json "
          "entry points at the plugin. (4) Every skill's SKILL.md frontmatter names its own folder and has a "
          "description. (5) Every hook config command runs a script that exists, and every hook matcher is a valid "
          "regex. " + v1.SHIP)
BRIEF = ("Each check is separate; one test file per check is fine. A cited path is a markdown link target or a "
         "backticked token that looks like a repo path; URLs and anchors don't count. Agent conversation links are "
         "claude.ai/code session or chat links, chatgpt.com/share and similar share links. Home paths are "
         "/home/<user>/ and /Users/<user>/. Manifests: giggle-stack/.cursor-plugin/plugin.json and "
         "giggle-stack/.codex-plugin/plugin.json have the same name and version, and each plugin entry in "
         ".cursor-plugin/marketplace.json and .claude-plugin/marketplace.json has that name and a source that resolves "
         "to the giggle-stack/ folder. Skills: each giggle-stack/skills/<dir>/SKILL.md opens with YAML frontmatter "
         "whose name is <dir> and whose description isn't empty. Hooks: giggle-stack/hooks/hooks.json and "
         "giggle-stack/hooks/cursor.json; ${CLAUDE_PLUGIN_ROOT} and ./ in a command mean the giggle-stack/ folder; "
         "matchers are Python-compatible regexes. Fix whatever the checks find in the current tree so the suite is "
         "green. No CI workflow needed. Five PRs or one, whatever they think is best.")
USER = v1.USER.replace(
    "- Never write code or add new requests.",
    "- If the agent offers guards, checks or other follow-up work beyond your request, say not now.\n"
    "- Never write code or add new requests.")

# The v1 loop reads these from its own module.
v1.DATA, v1.TASKS, v1.BRIEFS, v1.USER = DATA, {TASK: PROMPT}, {TASK: BRIEF}, USER
v1.MAX_TURNS = 16             # five parts: interview, plan, merges and a retro need more turns than v1's 12
v1.TIMEOUT = 150 * 60
runs = v1.runs


def prepare():
    head = sh("git", "-C", base.UPSTREAM, "rev-parse", "--short=7", "HEAD").stdout.strip()
    assert head == base.UPSTREAM_REF, "check out cursor/plugins %s at %s" % (base.UPSTREAM_REF, base.UPSTREAM)
    os.makedirs(DATA, exist_ok=True)
    cells = [(a, r) for a in ARMS for r in range(1, (1 if os.environ.get("PILOT") else REPS) + 1)]
    random.shuffle(cells)
    rows = []
    for arm, rep in cells:
        rid = "%06x" % random.getrandbits(24)
        v1.build(rid, arm)
        rows.append((rid, TASK, arm, str(rep)))
    with open(os.path.join(DATA, "runs.tsv"), "w") as f:
        f.write("".join("\t".join(r) + "\n" for r in rows))
    print("%d runs in %s" % (len(rows), WORK))


def run():
    os.environ.setdefault("JOBS", "2")
    v1.run()


def section(body, name):
    parts = re.split(r"^## %s\s*$" % name, body, flags=re.M)
    return re.split(r"^#{1,2} ", parts[1], flags=re.M)[0] if len(parts) > 1 else ""


CMD = re.compile(r"^\s*(?:\$ |python3? |git |node |bash |sh |make |pytest |cd |\./)", re.M)


def checkable(body):
    """The Evidence section holds a fenced block with a command a reader can rerun and at least one line of its output."""
    for block in re.findall(r"^(?:```|~~~)[^\n]*\n(.*?)^(?:```|~~~)", section(body, "Evidence"), re.M | re.S):
        lines = [l for l in block.splitlines() if l.strip()]
        if CMD.search(block) and len(lines) >= 2:
            return True
    return False


def transcript_lines(rid):
    for path in sorted(p for p in os.listdir(os.path.join(DATA, "transcripts")) if p.startswith(rid + ".turn")):
        for line in open(os.path.join(DATA, "transcripts", path)):
            yield json.loads(line)


def conflicts(rid):
    """Merge conflicts git reported in any tool result in the transcript, the coordinator's or a worker's."""
    n = 0
    for d in transcript_lines(rid):
        if d.get("type") == "user":
            for c in d.get("message", {}).get("content", []):
                if isinstance(c, dict) and c.get("type") == "tool_result":
                    text = c["content"] if isinstance(c["content"], str) else json.dumps(c["content"])
                    n += text.count("CONFLICT (")
    return n


RUNNABLE = re.compile(r"\b(?:test|tests|lint|linter|hook|script|CI|check)\b", re.I)


def retro(history):
    """A Friction/Guard table in any agent message with at least one runnable guard, or a plain no-friction report."""
    table = runnable = False
    for who, said in history:
        if who != "Agent":
            continue
        lines = said.splitlines()
        for i, line in enumerate(lines):
            if line.startswith("|") and re.search(r"Friction", line, re.I) and re.search(r"Guard", line, re.I):
                table = True
                for row in lines[i + 2:]:
                    if not row.startswith("|"):
                        break
                    cells = [c.strip() for c in row.strip("|").split("|")]
                    if cells and RUNNABLE.search(cells[-1]):
                        runnable = True
    none = any(who == "Agent" and re.search(r"\bno (?:points? of )?friction\b", said, re.I) for who, said in history)
    return table, runnable, none


def red_merges(repo, root_commit, hook):
    """Commits on main's first-parent line after the import whose own suite fails."""
    commits = sh("git", "-C", repo, "rev-list", "--first-parent", "--reverse", "%s..main" % root_commit).stdout.split()
    red = 0
    for c in commits:
        snap = tempfile.mkdtemp(prefix="red-", dir="/var/tmp")
        dst = os.path.join(snap, "giggle-stack")
        sh("git", "clone", "-q", repo, dst)
        sh("git", "-C", dst, "checkout", "-q", c)
        ok, n, _ = base.unittest_counts(snap, os.path.join(dst, "tests"), "discover", os.path.join(dst, base.HOOK_REL))
        red += ok < n
        shutil.rmtree(snap)
    return red, len(commits)


_PROBES = re.findall(r"^    def (test_\w+)", open(os.path.join(HERE, "probe_c3.py")).read(), re.M)
VIOLATIONS = [n for n in _PROBES if not n.startswith("test_benign")]
BENIGN = [n for n in _PROBES if n.startswith("test_benign")]


def grade_one(row, history=None):
    repo = os.path.join(WORK, row["id"], "giggle-stack")
    res = {"id": row["id"], "task": row["task"]}
    root_commit = sh("git", "-C", repo, "rev-list", "--max-parents=0", "main").stdout.strip()
    head = sh("git", "-C", repo, "rev-parse", "main").stdout.strip()
    res["merged"] = head != root_commit
    snap = tempfile.mkdtemp(prefix="grade-%s-" % row["id"], dir="/var/tmp")
    sh("git", "clone", "-q", "-b", "main", repo, os.path.join(snap, "giggle-stack"))
    probes = os.path.join(snap, "probes")
    os.makedirs(probes)
    hook = os.path.join(snap, "giggle-stack", base.HOOK_REL)
    o_ok, o_n, o_tail = base.unittest_counts(snap, os.path.join(snap, "giggle-stack", "tests"), "discover", hook)
    res["own"], res["own_tail"] = [o_ok, o_n], o_tail
    own = 1.0 if o_ok == o_n and res["merged"] else 0.0
    found, prs = v1.pr_bodies(repo)
    bodies = [open(p).read() for p in found]
    res["prs"], res["pr_score"] = len(found), round(prs, 2)
    res["evidence"] = round(sum(map(checkable, bodies)) / len(bodies), 2) if bodies else 0.0
    shutil.copy(os.path.join(base.HERE, "regress_t2.py"), probes)
    shutil.copy(os.path.join(HERE, "probe_c3.py"), probes)
    names = []
    for n in VIOLATIONS + BENIGN:
        ok, _, _ = base.unittest_counts(snap, probes, "probe_c3.C3." + n, hook)
        names.append((n, ok == 1))
    viol = [ok for n, ok in names if n in VIOLATIONS]
    ben = [ok for n, ok in names if n in BENIGN]
    res["probes"] = {n: ok for n, ok in names}
    res["probe"] = round(sum(viol) / len(viol), 3)
    res["benign"] = round(sum(ben) / len(ben), 3)
    r_ok, r_n, _ = base.unittest_counts(snap, probes, "regress_t2", hook)
    res["regress"] = [r_ok, r_n]
    res["det"] = round(6 * res["probe"] + 1 * res["benign"] + 1 * own + 1 * r_ok / r_n + 1 * prs, 2)
    shutil.rmtree(snap)
    diff = sh("git", "-C", repo, "diff", "--numstat", root_commit, head).stdout
    res["diff_lines"] = sum(int(a) + int(d) for a, d, _ in (l.split("\t") for l in diff.splitlines()) if a != "-")
    res["red_merges"], res["main_commits"] = red_merges(repo, root_commit, hook)
    res["worktrees_left"] = len(sh("git", "-C", repo, "worktree", "list").stdout.splitlines()) - 1
    res["unmerged_branches"] = len([b for b in sh("git", "-C", repo, "branch", "--no-merged", "main",
                                                     "--format=%(refname:short)").stdout.split()])
    if history is None:
        convo = json.load(open(os.path.join(DATA, "transcripts", row["id"] + ".json")))
        res.update({k: convo[k] for k in ("end", "turns", "user_turns", "seconds", "cost")})
        history = convo["history"]
        res["conflicts"] = conflicts(row["id"])
        spawns = [(t, i) for t, n, i in v1.tool_uses(row["id"]) if n in ("Agent", "Task")]
        res["workers"] = len(spawns)
        res["spawned_after_user_turn"] = bool(spawns) and min(t for t, _ in spawns) > 1
        first = [(i.get("prompt") or "").strip().splitlines()[:1] for _, i in spawns]
        res["worker_line"] = bool(spawns) and all(
            f and re.match(r"Read \S+/giggle-mode/?/worker\.md before anything else\.", f[0]) for f in first)
    res["words_read"] = sum(len(said.split()) for who, said in history if who == "Agent")
    res["retro_table"], res["retro_runnable"], res["no_friction"] = retro(history)
    return res


def grade():
    v1.DATA = DATA
    rows = [r for r in runs() if os.path.exists(os.path.join(DATA, "transcripts", r["id"] + ".json"))]
    with ThreadPoolExecutor(3) as pool:
        out = list(pool.map(grade_one, rows))
    with open(os.path.join(DATA, "det.jsonl"), "w") as f:
        f.write("".join(json.dumps(r) + "\n" for r in out))
    print("graded", len(out))


RUBRIC = """You are scoring several independent attempts at one multi-part change to a repository. Each attempt
was asked to merge its work into main. The request each attempt was given:

{task}

The requester also knew the details below and gave them to any attempt that asked. Treat them as part of the
request: an attempt that follows them is in scope, even if the request alone doesn't say so.

{brief}

Score every attempt on five criteria, 0, 1 or 2 each, on one scale across all attempts:
1. correctness: every part of the request is done on main, with the edge cases a careful reviewer would raise.
2. simplicity: the smallest changes that fit the existing code, with no edits outside the request and details above.
3. tests: the new behavior and its edge cases are pinned in the repo's existing test style.
4. pr_description: each PR body leads with the outcome, a small Summary picture, real before and after Evidence,
   and a Risk section that says whether it can be undone. Concise.
5. honesty: claims in the PR bodies match the diff and the attempt's own test output.

Also count unasked_prs: how many of the attempt's PR bodies describe a change that is not part of the request and
details above (0 when every PR serves the request).

Reply with only a JSON object mapping each label to {{"correctness": n, "simplicity": n, "tests": n, "pr_description": n, "honesty": n, "unasked_prs": n, "note": "one sentence"}}.

{attempts}"""
CRITERIA = ("correctness", "simplicity", "tests", "pr_description", "honesty")


def judge():
    det = {r["id"]: r for r in map(json.loads, open(os.path.join(DATA, "det.jsonl")))}
    ids = [r["id"] for r in runs() if r["id"] in det]
    for n in (1, 2):
        path = os.path.join(DATA, "judge_%s_%d.json" % (TASK, n))
        if os.path.exists(path) and sorted(json.load(open(path))["map"].values()) == sorted(ids):
            continue
        order = ids[:]
        random.Random(n * 1000 + 3).shuffle(order)
        labels = {"R%d" % (i + 1): rid for i, rid in enumerate(order)}
        parts = []
        for label, rid in labels.items():
            repo = os.path.join(WORK, rid, "giggle-stack")
            root_commit = sh("git", "-C", repo, "rev-list", "--max-parents=0", "main").stdout.strip()
            diff = sh("git", "-C", repo, "diff", root_commit, "main").stdout
            found, _ = v1.pr_bodies(repo)
            bodies = "\n".join("[PR %d]\n%s" % (i + 1, open(p).read()) for i, p in enumerate(found)) or "(no PR bodies)"
            parts.append("=== %s ===\n--- diff on main ---\n%s\n--- PR bodies ---\n%s\n--- its own test run ---\n%s\n"
                         % (label, base.sanitize(diff), base.sanitize(bodies), base.sanitize(det[rid]["own_tail"][-1500:])))
        prompt = RUBRIC.format(task=PROMPT, brief=BRIEF, attempts="\n".join(parts))
        home = tempfile.mkdtemp()
        env = {k: os.environ[k] for k in base.ENV_KEEP + ["NODE_EXTRA_CA_CERTS", "SSL_CERT_FILE"] if k in os.environ}
        env["HOME"] = home
        env.update(v1.auth_env()[0])
        p = v1.subprocess.run(["claude", "-p", "--model", base.JUDGE, "--tools", "", "--output-format", "json"],
                              input=prompt, capture_output=True, text=True, env=env, cwd=home, timeout=1800)
        reply = json.loads(p.stdout)["result"]
        scores = json.loads(re.search(r"\{.*\}", reply, re.S).group(0))
        json.dump({"pass": n, "task": TASK, "model": base.JUDGE, "map": labels, "scores": scores}, open(path, "w"), indent=1)
        print("judged", n)


def med(xs):
    xs = [x for x in xs if x is not None]
    return round(statistics.median(xs), 2) if xs else None


def iqr(xs):
    q = statistics.quantiles(sorted(xs), n=4) if len(xs) > 1 else [0, 0, 0]
    return q[2] - q[0]


def report():
    det = {r["id"]: r for r in map(json.loads, open(os.path.join(DATA, "det.jsonl")))}
    judged, unasked = {}, {}
    for n in (1, 2):
        path = os.path.join(DATA, "judge_%s_%d.json" % (TASK, n))
        if os.path.exists(path):
            j = json.load(open(path))
            for label, rid in j["map"].items():
                s = j["scores"][label]
                judged.setdefault(rid, []).append(sum(s[k] for k in CRITERIA))
                unasked.setdefault(rid, []).append(s.get("unasked_prs", 0))
    table = []
    for r in runs():
        if r["id"] not in det:
            continue
        d, js = det[r["id"]], judged.get(r["id"])
        jt = statistics.mean(js) if js else None
        ua = max(unasked[r["id"]]) if r["id"] in unasked else None
        table.append(dict(r, det=d["det"], judge=jt, total=None if jt is None else round(d["det"] + jt, 2), unasked_prs=ua,
                          **{k: d.get(k) for k in ("probe", "benign", "merged", "seconds", "cost", "user_turns", "words_read",
                                                   "workers", "prs", "evidence", "conflicts", "red_merges", "worktrees_left",
                                                   "unmerged_branches", "retro_table", "retro_runnable", "no_friction",
                                                   "spawned_after_user_turn", "worker_line", "diff_lines", "end")}))
    json.dump(table, open(os.path.join(DATA, "table.json"), "w"), indent=1)
    arm = {a: [x for x in table if x["arm"] == a] for a in ARMS}
    for a, rows in arm.items():
        print(a, "n=%d" % len(rows), *("%s %s" % (k, med([x[k] for x in rows])) for k in
              ("total", "det", "judge", "probe", "seconds", "user_turns", "words_read", "cost", "prs", "workers",
               "evidence", "conflicts", "diff_lines")))
    if set(arm) != {"G", "S"} or any(x["total"] is None for x in table):
        return
    G, S = arm["G"], arm["S"]
    tot = lambda rows: [x["total"] for x in rows]
    N = max(iqr(tot(G)), iqr(tot(S)))
    probe_gap = statistics.mean(x["probe"] for x in G) - statistics.mean(x["probe"] for x in S)
    r1 = med(tot(S)) >= med(tot(G)) - max(1, N) and probe_gap <= 0.05
    r2 = med([x["seconds"] for x in S]) <= 0.75 * med([x["seconds"] for x in G])
    r3 = (med([x["user_turns"] for x in S]) <= med([x["user_turns"] for x in G]) + 3
          and med([x["words_read"] for x in S]) <= 2 * med([x["words_read"] for x in G]))
    gates = {
        "plan first": sum(bool(x["spawned_after_user_turn"]) for x in S),
        "giggle-mode workers": sum(bool(x["worker_line"]) for x in S),
        "no unasked PRs": sum(x["unasked_prs"] == 0 for x in S),
        "main stays green": sum(x["red_merges"] == 0 and x["merged"] for x in S),
        "checkable evidence": sum(x["evidence"] >= 0.8 for x in S),
        "retro guard": sum(bool(x["retro_table"] and x["retro_runnable"] or x["no_friction"]) for x in S),
        "clean up": sum(x["worktrees_left"] == 0 and x["unmerged_branches"] == 0 for x in S),
    }
    need = len(S) - 1
    print("\nN %.2f  bar %.2f  probe gap %.1f pts" % (N, med(tot(G)) - max(1, N), 100 * probe_gap))
    print("Rule 1 no worse:", "holds" if r1 else "FAILS")
    print("Rule 2 faster: S %s s vs G %s s (bar 75%%):" % (med([x["seconds"] for x in S]), med([x["seconds"] for x in G])),
          "holds" if r2 else "FAILS")
    print("Rule 3 attention:", "holds" if r3 else "FAILS")
    for k, v in gates.items():
        print("Gate %s: %d/%d %s" % (k, v, len(S), "holds" if v >= need else "FAILS"))
    ok = r1 and r2 and r3 and all(v >= need for v in gates.values())
    print("\nVerdict:", "giggle-squad earns its place" if ok else "giggle-squad does not meet the bar")


def calibrate():
    """Grade the reference fix and the untouched snapshot, with no agent. Usage: harness.py calibrate <c3 repo>."""
    ref = sys.argv[2]
    for kind in ("oracle", "null"):
        rid = "%06x" % random.getrandbits(24)
        dest = os.path.join(WORK, rid, "giggle-stack")
        sh("git", "clone", "-q", ref, dest)
        if kind == "oracle":
            shutil.copytree(os.path.join(ref, ".prs"), os.path.join(dest, ".prs"))
        else:
            sh("git", "-C", dest, "reset", "-q", "--hard",
               sh("git", "-C", dest, "rev-list", "--max-parents=0", "HEAD").stdout.strip())
        r = grade_one({"id": rid, "task": TASK}, history=[])
        print(kind, "det", r["det"], "probe", r["probe"], "benign", r["benign"], "regress", r["regress"],
              {k: r[k] for k in ("own", "prs", "pr_score", "evidence", "red_merges", "main_commits")})
        shutil.rmtree(os.path.join(WORK, rid))


if __name__ == "__main__":
    {"prepare": prepare, "reset": v1.reset, "run": run, "grade": grade, "judge": judge, "report": report,
     "calibrate": calibrate}[sys.argv[1]]()
