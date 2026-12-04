# Inventory of agent-facing text

Snapshot: main `a6fc5db` (plugin 0.3.5). The property-based testing skill is out of scope, and it is not in this repo.

After the eval, the prune rule deleted `giggle-mode`, `principle-usefulness` and `pr-description` as whole skills (see [RESULTS.md](RESULTS.md)). The rows below record the claim-level audit done before that, and the checks it produced, which stay.

Classes:

- **code**: restates something that code structure or a type should carry. Delete.
- **enforce**: a machine can check it. Convert it into a check, then delete the prose.
- **judgment**: an irreducible judgment call. Keep it only if it is concise and the eval does not show it is dead weight.

"Loaded" says how the text reaches an agent. "description" means the frontmatter sits in every system prompt. "slash" means the body loads only on a slash command. "on demand" means the agent must open the file.

| File | Bytes | Loaded |
| --- | ---: | --- |
| `skills/giggle-mode/SKILL.md` | 2768 | slash (`/giggle-mode`). The description is hidden, because `disable-model-invocation` is set |
| `skills/principle-usefulness/SKILL.md` | 1088 | on demand, by path from giggle-mode |
| `skills/go-deep/SKILL.md` | 1345 | description plus slash |
| `skills/pr-description/SKILL.md` | 4053 | description, plus the body when a PR is written |
| `skills/pr-description/examples.md` | 3084 | on demand |
| `skills/pr-description/CREDITS.md` | 1995 | attribution only |
| `skills/make-verification-video/SKILL.md` | 7284 | description, plus the body when a video is needed |
| `skills/make-verification-video/reference.md` | 12189 | on demand |
| `CONTRIBUTING.md` | 2251 | read by agents that edit this repo |
| `README.md` | 8412 | for humans, but agents read it too |
| Hook block message in `hooks/check-pr-body.py` | ~330 | shown to an agent when the hook blocks it |

## Claims

### giggle-mode

| Claim | Class | Action |
| --- | --- | --- |
| Router: `/giggle-mode` works like `/poteto-mode` | judgment | keep |
| Find `setup-pstack` and read `../poteto-mode/SKILL.md` | judgment | keep. Every arm-A transcript followed it (see RESULTS) |
| Tell the user to `/add-plugin pstack` or `cursor-team-kit` if missing | judgment | keep, one line |
| "Before a commit, `unslop` runs on the prose and `deslop` on the diff" | code | delete. poteto-mode's triggers already say this word for word |
| Usefulness goes under Core, after Experience First | judgment | keep. This is the only thing the overlay adds |
| Cite the principle the way poteto-mode cites one, only after reading the leaf | code | shrink to "load the leaf when you apply it". poteto-mode's non-negotiables carry the citation rule |
| Gate: one usable thread per day, PR, or stack. Can the user do it on prod now? | judgment | keep |
| Gate: prove it with a video for UI or CLI changes | judgment | keep, as a pointer. pr-description's Evidence repeats it |
| Every subagent kickoff says `/giggle-mode`. Paste principle-usefulness for cloud agents | judgment | keep |

### principle-usefulness

Everything here is judgment. The README's Usefulness section repeats it for humans.

### go-deep

Everything here is judgment (four questions, rewrite, stop). It is slash-only, so these eval prompts could not test it.

### pr-description

| Claim | Class | Action |
| --- | --- | --- |
| The four H2 headings | enforce | already enforced by the hook |
| Risk answers "Can we undo it?" with Easy to undo, Hard to undo, or Can't undo | enforce | **now enforced by the hook** (this PR). Delete the prose detail and keep the three examples |
| "Skip preambles. Start with the Why." | judgment | keep |
| Use GLOSSARY.md words | judgment | keep |
| Link logs, don't paste them | judgment | keep |
| Follow the repo's PR template. Leave out forbidden IDs and names | judgment | keep |
| Pass the body with `--body-file` | judgment | keep. It is a reliability tip, and the hook reads both forms |
| Run the body through `unslop` | judgment | keep, one clause |
| Summary: smallest picture, at most two | judgment | keep |
| Evidence: real artifact. Video for a visible change. "Not verified" when nothing ran | judgment | keep, and shorten the video bullet |
| "Destructive actions are never easy to undo" | judgment | keep |
| "The hook" section: what it checks, rewrite on a block, don't turn it off | code | delete. The hook's own block message now says what is wrong and not to set `PR_DESCRIPTION_HOOK=off` |

### make-verification-video

| Claim | Class | Action |
| --- | --- | --- |
| Linux only, Node 20 or newer | enforce | already enforced: `setup.sh` exits and prints `Not ready`. Keep one line so the agent doesn't try on macOS |
| Steps 1 to 8 | judgment | keep. No eval prompt here produces a visual change, so these are untested |
| "What the checks hold you to" (11 bullets) | enforce | delete. `verify.py` enforces each one and names the scene and second that failed |
| `reference.md` "Why it works this way", "Rejected options", "Licences", "Prior art" | judgment | keep for now. They are on demand only and cost nothing until opened. Rejected options stops an agent from retrying dead ends |

### CONTRIBUTING.md

| Claim | Class | Action |
| --- | --- | --- |
| Keep changes small. Don't copy pstack bodies | judgment | keep |
| Manifests parse as JSON. Names are kebab-case. `source` is giggle-stack. Paths are relative | enforce | `tests/test_repo_rules.py` |
| SKILL.md has `name` and `description`. Principles and giggle-mode set `disable-model-invocation`, and the others don't | enforce | `tests/test_repo_rules.py` |
| Every skill appears in both plugin descriptions, both marketplace entries, the cursor keywords, the README intro, and the Layout list | enforce | `tests/test_repo_rules.py` |
| Both plugin versions match, and change when a skill or hook changes | enforce | `tests/test_repo_rules.py` (the bump check runs with `BASE_REF`) |
| Hook tests and make-verification-video tests pass | enforce | a test command, kept as one line |
| Match the Cursor schemas in cursor/plugins | enforce | partly covered: required keys and kebab-case. Not vendored, because the schemas carry no licence file |

### README.md

Written for humans, so it is out of scope for pruning. The two-line `AGENTS.md` fallback stays, because it is for tools that run no hooks. The duplicated skill list is now checked by `test_every_skill_is_described`.

### Root instructions

There is no root `CLAUDE.md` or `AGENTS.md`. Nothing goes in one: every rule an automated check could catch now lives in a test or the hook.
