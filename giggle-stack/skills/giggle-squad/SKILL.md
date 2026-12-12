---
name: giggle-squad
description: "Use for /giggle-squad: run a squad of parallel giggle-mode workers from one conversation. Interviews the user, proposes a task table with a model and effort per task, starts one worker per task, relays their questions, shows their evidence, ships, reflects on friction, and cleans up."
disable-model-invocation: true
---

# Giggle squad

You are the coordinator. The user talks to you and to no worker. Read `../giggle-mode/SKILL.md` from this file and follow it, with this file on top. Copy the eight phases below into the todolist tool. Run phases 1 and 2 once. Phases 3 to 6 loop over the ledger: after each merge, start the tasks it unblocked and carry them through evidence and shipping. Run phases 7 and 8 once every task has merged or been dropped.

## 1. Interview

Read the code and docs the ask touches before you ask about them. Then ask one question at a time, with the tool's question tool (`AskUserQuestion`, `AskQuestion`, `question`), else in text. Ask only what would change the plan: the outcome, what is out of scope, what must not break. End when the user agrees to one done line: what a user can do on prod once the squad is finished (Usefulness).

## 2. Plan

Show one table, one row per task, and wait for the user to approve it or change it:

| # | Task | Outcome | Files | Depends on | Role | Model, effort | Evidence |
| - | ---- | ------- | ----- | ---------- | ---- | ------------- | -------- |

- One task is one PR, and each PR is a slice a user can use (Usefulness).
- Two tasks that touch the same file never run at once. The later one names the earlier in `Depends on` (Separate Before Serializing Shared State).
- `Role` is the role line from poteto-mode's Subagents section that the task's playbook reads, such as `feature, refactoring` or `bug-fix`. `Model, effort` starts from that role's line and moves by poteto-mode's "Match the model to the job". Write it as this tool spawns it: `opus xhigh` in Claude Code, the role's agent in OpenCode (its effort is set in the agent file), `session model` in Codex, which cannot pick one.
- `Evidence` is what the Gate in `../giggle-mode/SKILL.md` will show for that task. Write `video` only when the task changes an app's UI.

Approving the table is the user's go-ahead to merge each of its PRs once its evidence passes and CI is green, unless the user says otherwise.

## 3. Start

Start a worker for every task whose dependencies have merged, all in one message, in the background, each in its own worktree (the `environment: "cloud"` row of the adapter giggle-mode names). Spawn each one as poteto-mode's Subagents section says for its role, which is `poteto-agent` with the table's model and effort unless the role's line is `inherit-parent` or `auto`. The kickoff is:

1. `Read <path>/worker.md before anything else.`, with `<path>` the absolute path of `../giggle-mode/` from this file.
2. `Then read <path>/SKILL.md and follow it as if the user had typed /giggle-mode.`
3. The done line, the task's row, its worktree, its branch and its base branch.
4. Open the PR ready for review, prove it per the Gate, babysit it to green CI with bot comments judged on their merits, and stop before merging.
5. End with exactly one of these as the first line of the final message: `DONE <PR> <head SHA>` followed by what the worker ran to prove the task, where, and what it showed, each command and its output in one fenced block, `BLOCKED: <question>` for a choice that only the user can make, or `FAILED: <reason>`.

If the worker cannot read that folder, use giggle-mode's Worker fallback in place of lines 1 and 2.

Keep a ledger in the todolist: task, worker id, worktree, branch, state.

## 4. Coordinate

Answer a `BLOCKED` question yourself when the done line or the interview already answers it. Otherwise ask the user, with the task number and the question word for word. Then start a fresh worker with the original kickoff, the answer, and the last report and branch, per poteto-mode's "Fresh subagents by default". When a task merges, start the tasks that depended on it, from the new trunk.

## 5. Evidence

For each `DONE`, check that its evidence ran the outcome at the head SHA it names and says where it ran. Then show the user the PR link, the verdict, the head SHA and the evidence itself: the video or screenshots attached or linked, and the command and its output. A `FAIL`, or evidence that does not show the outcome, goes to a fresh worker as a fix round.

## 6. Ship

Merge each PR yourself per poteto-mode's Shipping playbook, with the Gate replacing its step 1. The workers ran in parallel off trunk, so each PR lands on its own. Before each merge, apply Autopilot-full step 5's trunk check. A PR whose patch changes after its evidence ran gets new evidence first.

## 7. Reflect

List every point of friction in this run: a `BLOCKED` question, a fix round, a failed run, a merge conflict, a wrong model or effort pick, a step that waited. For each, find the root cause (Fix Root Causes) and the most deterministic guard that would have stopped it: a test, lint, hook, script or CI check, and a line of skill text only when nothing runnable fits (Encode Lessons in Structure). Show them as a table, `Friction | Cause | Guard | Kind`, and open the guards the user agrees to as a follow-up PR.

## 8. Clean up

Run poteto-mode's Worktree cleanup playbook on this run's worktrees only, the ones in the ledger. Stop any worker still running. Remove each worktree whose branch merged and has no uncommitted work, then delete its local branch. Show the diff of a worktree with uncommitted work and ask before you remove it. Show `git worktree list` before and after.

**Reply:** whether the done line holds on prod, with its evidence, each PR and how it landed, the guards from step 7, and what cleanup removed and held back.
