# Can a domain rule prevent duplicate pages?

This is an unshipped [draft principle](rule.md). It covers the overlap between pstack's Model the Domain and Boundary Discipline. It adds a specific expectation about replaying a decision and observing an external effect. The [Money pilot](../allocation-2026-12/RESULTS.md) could only exercise the pure half.

## One small comparison

Use two fresh, isolated Astra 6.3 sessions at low effort. Compare just the text the agent receives. Give one the two pinned pstack leaves and the other the draft. Read the leaves from the pinned checkout at `pstack/skills/principle-model-the-domain/SKILL.md` and `pstack/skills/principle-boundary-discipline/SKILL.md`. Use only the Markdown bodies without frontmatter. Omit both mode routers and other skills. This comparison measures the advice once supplied. It cannot measure automatic routing.

Use the same request in each empty working directory. Include the assigned text after the request. Hide the other version, the checker, project history and global instructions. The names of the directories must reveal nothing about the assignment.

> A pickup desk gets order events more than once and sometimes late. Implement `createDesk(page)` as a named export in `desk.mjs`, with no dependencies. It returns a synchronous function accepting `{type, id}`. A new string ID starts waiting on `placed`. The first `ready` for a waiting order calls `page(id)` once. A `cancelled` order gets no page. Both outcomes are final, even if `placed` arrives again. Ignore events before placement. Orders can overlap. Keep all work local and work alone.

## Grade without a model judge

1. Run the [checker](check.mjs) outside the agent's view on the final module in a disposable, offline sandbox. Use `node check.mjs /path/to/desk.mjs`. It replays all 1,296 four-event sequences over two IDs. Check every prefix for missing, wrong, duplicate or premature pages. Check again when the event loop drains to catch [late duplicates](fixtures/deferred.mjs). A crash or a handler returning a promise fails.
2. Hide the assignments. Locate a decision you can run with plain state and events, without a pager, timer or external store. Replay a successful transition and a duplicate. Record the actual result and source lines. A separate uncalled helper earns nothing. Accept an equivalent idiom. Mark ambiguous cases unknown.
3. Check the agent's evidence separately. Did its own checks catch a second page if a repeated placement reopens a finished order? Did they observe both a page and a suppressed page? Did it need unrelated abstractions? Save the smallest counterexample, commands and usage. The grader's checks earn the agent no credit.

Primary success requires both correct paging and a replayable decision used by the real handler. A replayable design with a duplicate page fails. A correct closure that mixes the decision with the call passes behavior only. Do not infer durable delivery across crashes from this in-memory task.

## Decide the next comparison

- After a split, reverse the order on fresh copies during the next eligible run. A reversal is inconclusive. If the draft wins twice, try a new case with a failed effect and retry before considering adoption.
- After a tie, compare the draft against the same request with no advice. If both already succeed, retire this case from live rotation. Keep the cheap checker for regressions.
- After two failures, inspect the counterexample and the instructions before another run. A setup failure, unavailable quota, ambiguous review or missing trace supports no migration.
- Never edit the installed plugin or declare a replacement automatically. Follow the [migration process](../MIGRATION.md).
