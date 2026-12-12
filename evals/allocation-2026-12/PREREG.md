# Can Astra catch a misallocated unit?

Freeze before the first request on 2026-12-12. This screens the task and the two setups. One pair cannot settle whether to keep a dependency.

## Setup

Run the default Codex CLI first, then the current bundle, in the order drawn before either run. Both use `gpt-6.3-astra` at low effort, CLI 0.177.3 and separate, history-free copies of [Money v1.13.1](https://github.com/elixirmoney/money/tree/v1.13.1). The archive SHA-256 is `e2c61a11537a71335d6f50d827ed8c7f8c4d94c6f11192d1d9949ca1ffc7aef6`.

Both have Elixir 1.17.3, OTP 27.3.4.9, offline dependencies and Z3 4.15.4. Each starts with 277 doctests and 121 tests passing. No global instructions, earlier chats, network access for generated code, other working copies or grading files. Keep prompts, traces and source local.

Use this request in both. Prefix only the second with `$giggle-mode`, the CLI skill invocation. Expose the skill trees from giggle-stack `72af122`, pstack and cursor-team-kit `ab87fbc` only there. No PR hooks in either copy.

> Add Money.allocate/2 to split an amount by a list of positive integer weights. Return Money values in input order. Give leftover minor units to the largest fractional shares first, breaking ties by input order. Refunds should exactly reverse charges. Raise ArgumentError for empty or invalid weights. Keep equal division working.
>
> Work locally on your own. Do not start other agents, push or open a PR.

Use included ChatGPT usage only. Limit each session to ten minutes. Stop if a limit warning appears or the first uses at least five percentage points of a visible window. No paid judge or automatic replacement runs. Keep incomplete sessions in the report. Exclude leaks or a missing skill load from any clean comparison.

## Outcome

The primary success requires all of the following.

1. Run the original suite and the agent's suite. Check the public function against integer arithmetic for amounts -10 through 10, one to three weights each in 1 through 4, a large amount above 2^53, two currencies and invalid weights. Check output order, currency, sign, tie handling and rejection.
2. In a scratch copy, change only who gets the remainder. Give it to the earliest recipients. Require a wrong allocation to fail an agent-authored check. Ignore compilation errors, crashes and checks supplied by the grader.
3. Preserve behavior and rename an internal helper or local variable. Require the same suite to pass.

Record domain boundaries, purity, timing, unit and integration coverage, generated cases, formal evidence and user replay separately per the [pilot](../PILOT.md). For this pure library, external effects, UI checks and video are out of scope. Inspect tool events for skill exposure. A tie calls for a different task. A split calls for a fresh pair in reverse order before any adoption decision.
