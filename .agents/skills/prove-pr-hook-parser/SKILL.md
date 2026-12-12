---
name: prove-pr-hook-parser
description: Check that giggle-stack's PR body hook (giggle-stack/hooks/check-pr-body.py) judges the body bash will actually hand to gh, across thousands of generated bodies and quoting forms, with bash as the oracle. Use when a change touches the hook's shell parsing (quoting, heredocs, bash -c, cd, body flags, body files), or before trusting a claim that the hook blocks a bad body.
---

# prove-pr-hook-parser

For each generated `gh pr create`, compare the hook's verdict on the command with its verdict on the body Bash passed to a local `gh` stub. An unreadable supported form also fails. This samples inputs. Both paths use the same body rules, so the check cannot establish those rules are correct.

See [check.py](check.py) for the generator, quoting styles, prefixes and line continuations.

## Run it

From the repo root with Bash and uv, run the default sample or the larger one before landing a parser change.

```bash
.agents/skills/prove-pr-hook-parser/run.sh
EXAMPLES=5000 .agents/skills/prove-pr-hook-parser/run.sh
```

Set `HOOK=<path>` to check a scratch copy.

## Reading a failure

- **Real bug.** You can paste the printed command into the real hook and see the wrong result. Feed it in like this:

  ```bash
  jq -n --arg c "$CMD" '{tool_name:"Bash",tool_input:{command:$c},cwd:"/tmp"}' | python3 giggle-stack/hooks/check-pr-body.py; echo $?
  ```

  Exit 0 means allowed and exit 2 means blocked. Compare that with what the body gh received should get.
- **Harness error.** The message `bash never ran gh` means the generator built a command that bash cannot run. That is a bug in `check.py`, not in the hook.
- Report a real bug in the code's words: the form, the command, what the hook read, and what bash passed. Do not weaken the property or narrow the generator to make a failure pass. Change hook code only if the user asks. When you fix one, add a fixed-command test to `tests/test_check_pr_body.py` too, since CI runs that and not this check.

## Coverage record

- The generator covers ASCII bodies in `gh pr create` shell commands. See `STYLES`, `PREFIXES` and `combos` in [check.py](check.py).
- `tests/test_check_pr_body.py` checks body content. Its `EscapedQuotes` cases preserve the failures for escaped quotes, re-reading double-quoted `bash -c` scripts and continuations. The generator caught the first two. Review caught the third before the generator covered it.
- Outside the generator
  - `gh pr edit`, `glab`, and the MCP and Antigravity input shapes.
  - `tee`, pipes into `-F -`, `sh`, `zsh` and the other shells.
  - nested `bash -c`, variables, and `--fill`.
  - what each harness does with the exit code (`verify-giggle-stack` drives that in Claude Code).
- The check also caught a scratch mutation that dropped the backtick from `unescape_double`'s escape set.
- At `68e305e` the check passed 5000 examples. Check `git diff 68e305e -- giggle-stack/hooks/check-pr-body.py` for parser changes. Advance this revision only after another run and a review of the generated forms.
