---
name: prove-pr-hook-parser
description: Check that giggle-stack's PR body hook (giggle-stack/hooks/check-pr-body.py) judges the body bash will actually hand to gh, across thousands of generated bodies and quoting forms, with bash as the oracle. Use when a change touches the hook's shell parsing (quoting, heredocs, bash -c, cd, body flags, body files), or before trusting a claim that the hook blocks a bad body.
---

# prove-pr-hook-parser

**Property.** For every `gh pr create` command in the forms below, the hook's verdict on the command text matches its verdict on the body that bash really passes to `gh`.

**Harm if it breaks.** If the hook misreads a body, it either lets a PR body with missing headings through without a word, or it blocks a good body and leaves the agent stuck in a retry loop.

## How it checks

This is not a proof. No verifier runs on Python that can reason about this much quoting and regex code. So `check.py` tests the real code with generated inputs, using the real shell as the oracle:

1. Hypothesis generates a body. It mixes heading lines (some missing, some miscased, some H1), undo answers, code fences, HTML comments, and noise built from shell-special characters: `' " \ $ ` ! # * ? ; & | < > ( ) { } [ ] ~`, tab, `-`, `=`, `%` and `:`.
2. The check writes that body into a `gh pr create` command in one of 6 forms:
   - `--body '…'`;
   - `-b "…"`;
   - `--body=$'…'`;
   - `--body "$(cat <<'EOF' … EOF)"`;
   - `cat > body.md <<'EOF' … EOF` then `-F body.md`;
   - `--body-file - <<'EOF' … EOF`.

   It adds one of 6 prefixes: none, `cd sub &&`, `VAR=1`, `true;`, `bash -c '…'` or `bash -c "…"`. The heredoc forms skip the `bash -c` prefixes, because the hook documents heredocs inside `-c` as unreadable. That leaves 30 combinations. Each example also puts a line continuation (`--title T \⏎--body …`) in one of three places: nowhere, in the `gh` command before any wrapping, or in the command as typed, where a `bash -c "…"` wrapper is the shell that drops the pair.
3. Bash runs the command in a temp dir. PATH holds only a `gh` stub and `cat`, so the stub records the body gh received and nothing else can run.
4. The hook's `check()` judges the command text. The hook's own body rules, reached through its MCP path where no shell parsing runs, judge the real body. The two verdicts must match. If the hook gives up on a form it should read (it logs a "could not read" note), that counts as a failure too.

Bounds: 1500 examples per run by default, derandomized, so the same tree gives the same result. Bodies are ASCII, at most 14 lines, and contain no line that is exactly `EOF`.

## Run it

Run from the repo root. It needs `bash`, and `uv`, which fetches the pinned `hypothesis==6.170.35` and runs on the system `python3`.

```bash
.agents/skills/prove-pr-hook-parser/run.sh
```

- It takes about 23 s at the default 1500 examples. `EXAMPLES=5000` takes about 75 s. Use 5000 before you land a change to the parser.
- `HOOK=<path>` checks another copy of the hook, such as a scratch variant.

A pass prints `PASS: hook verdict matched bash's body in every example (...)`. A failure prints the shrunk counterexample: the style, the prefix, the exact command, the body gh received, and both verdicts.

## Reading a failure

- **Real bug.** You can paste the printed command into the real hook and see the wrong result. Feed it in like this:

  ```bash
  jq -n --arg c "$CMD" '{tool_name:"Bash",tool_input:{command:$c},cwd:"/tmp"}' | python3 giggle-stack/hooks/check-pr-body.py; echo $?
  ```

  Exit 0 means allowed and exit 2 means blocked. Compare that with what the body gh received should get.
- **Harness error.** The message `bash never ran gh` means the generator built a command that bash cannot run. That is a bug in `check.py`, not in the hook.
- Report a real bug in the code's words: the form, the command, what the hook read, and what bash passed. Do not weaken the property or narrow the generator to make a failure pass. Change hook code only if the user asks. When you fix one, add a fixed-command test to `tests/test_check_pr_body.py` too, since CI runs that and not this check.

## Past findings

All three were fixed in 0.9.2. The `EscapedQuotes` tests in `tests/test_check_pr_body.py` pin them. This check found A and B. A code review found C, a regression from the B fix that this check missed until it learned to put a continuation in the command as typed.

- **A. A backslash-escaped quote derailed the parser.** That covered the `'\''` idiom agents use for an apostrophe (`--body 'can'\''t'`), and `\'` inside `$'…'`. `--body=$'Can\'t undo.'`, a body with no headings, got through with no note, and some good bodies with an apostrophe were blocked.
- **B. `bash -c "…"` scripts were not unescaped before re-reading.** `\$`, `` \` `` and `\"` stayed escaped. A good `$'…'` body inside one was blocked, and fenced headings were read as real ones.
- **C. A continuation inside `"…"` kept its newline.** `unescape_double` dropped the backslash of a backslash-newline pair but kept the newline. So in `bash -c "gh pr create --title T \⏎--body plain"`, the re-read script split before `--body`, and the hook allowed the call with `no body flag`. Bash drops both characters, and now so does the hook.

The fix gave the hook one quote-aware scanner (`quoted_end`, `word_end`) and one word decoder (`decode_word`), shared by every splitter. It also added `posix_quotes`, which rewrites `$'…'` and substitution-free `"…"` before `shlex` reads them.

## Coverage record

- **Covered:** the shell path of `check()` in `giggle-stack/hooks/check-pr-body.py`. That is `quoted_end`, `word_end`, `quoted_piece`, `decode_word`, `posix_quotes`, `split_heredocs`, `split_statements`, `split_pipes`, `read_word`, `scan_segment`, `tokenize`, `skip_globals`, `verb_index`, `iter_shell_words`, `decode_ansi_c`, `unescape_double`, `classify_attached`, `attached_body`, `last_body_source`, `live_substitution`, `body_from_value`, `flag_value`, `register_writes`, `register_plain_redirects`, `stdin_file`, `body_from_file`, `shell_bodies`, `c_script` and `statement_bodies`, for `gh pr create` in the 30 combinations above.
- **Not covered:**
  - the body rules themselves (`missing_headings`, `risk_answers_undo`, `CONVERSATION_LINK`), because both sides of the comparison use them, and `tests/test_check_pr_body.py` covers them;
  - `gh pr edit`, `glab`, and the MCP and Antigravity input shapes;
  - `tee`, pipes into `-F -`, `sh`, `zsh` and the other shells;
  - nested `bash -c`, variables, and `--fill`;
  - non-ASCII bodies;
  - what each harness does with the exit code (`verify-giggle-stack` drives that in Claude Code).
- **Able to fail:** it caught findings A and B in the 0.8.0 hook, and C in the hook at `e3c0ee7`. On the fixed hook, a scratch copy with `` ` `` dropped from `unescape_double`'s escape set also failed `HOOK=<copy> run.sh`, with 2 distinct counterexamples.
- **Sync commit:** `68e305e`, which landed the last 0.9.2 hook fix (finding C). The check was last confirmed to describe the hook at this commit, where it passed 5000 examples. If `git diff 68e305e -- giggle-stack/hooks/check-pr-body.py` shows changes to a covered function, rerun the check. Move this commit forward only after you have rerun it and confirmed that the forms and the covered list still match the code.
